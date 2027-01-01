"""Opt-in structured diagnostics. Never log source text, frame bytes or arguments."""
import functools
import json
import logging
from contextvars import ContextVar
from time import perf_counter_ns
from uuid import uuid4
from reference.codec import CodecError

LOGGER = logging.getLogger('varna.vrc')
LOGGER.addHandler(logging.NullHandler())
LOGGER.propagate = False
LOGGER.setLevel(logging.CRITICAL + 1)
_scope = ContextVar('vrc_diagnostic_scope', default=None)

class JSONFormatter(logging.Formatter):
    """One JSON object per event; standard Python handler/rotation compatible."""
    def format(self, record):
        return json.dumps({'level':record.levelname, 'logger':record.name,
                           **getattr(record,'vrc',{})}, ensure_ascii=False, sort_keys=True)

def event(kind, level=logging.DEBUG, **fields):
    if LOGGER.isEnabledFor(level):
        scope=_scope.get()
        LOGGER.log(level, kind, extra={'vrc':{'event':kind,
            'trace_id':scope[0] if scope else None,
            'operation':scope[1] if scope else None, **fields}})

def traced(fn):
    """Trace outer/nested operations, typed expected rejections and unexpected faults."""
    @functools.wraps(fn)
    def call(*args, **kwargs):
        # No UUID, timing or argument serialization on disabled logging.
        if LOGGER.getEffectiveLevel()>logging.ERROR or LOGGER.disabled:
            return fn(*args, **kwargs)
        parent=_scope.get()
        token=_scope.set((parent[0] if parent else uuid4().hex,fn.__name__))
        start=perf_counter_ns()
        try:
            event('start')
            result=fn(*args, **kwargs)
            event('complete', elapsed_ns=perf_counter_ns()-start)
            return result
        except CodecError as exc:
            event('rejected',logging.WARNING,status=int(exc.status),status_name=exc.status.name,
                  validation_level=exc.level,offset=exc.offset,index=exc.index,
                  reason=exc.detail,elapsed_ns=perf_counter_ns()-start)
            raise
        except (ValueError, TypeError, IndexError) as exc:
            event('invalid_input',logging.WARNING,error_type=type(exc).__name__,
                  elapsed_ns=perf_counter_ns()-start)
            raise
        except Exception as exc:
            # Location/type, not exception text or traceback locals containing source.
            tb=exc.__traceback__
            while tb and tb.tb_next: tb=tb.tb_next
            event('unexpected_error',logging.ERROR,error_type=type(exc).__name__,
                  function=tb.tb_frame.f_code.co_name if tb else None,
                  line=tb.tb_lineno if tb else None,elapsed_ns=perf_counter_ns()-start)
            raise
        finally:
            _scope.reset(token)
    return call
