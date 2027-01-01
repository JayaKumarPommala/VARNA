"""Connect word-order scheduling with scoped boundary overlays."""
from dataclasses import dataclass
from collections import Counter
import logging
from reference.codec import CodecError
from .diagnostics import event, traced
from .recitation import _document, schedule, MAX_POSITIONS
from .sandhi import _project_documents

@dataclass(frozen=True)
class Boundary:
    group: int
    offset: int
    positions: tuple
    projection: object | None
    blocked_status: int | None

@traced
def audit_schedule(padas, method, *, eligible_edges=(), accent_basis='unresolved',
                   max_input_tokens=MAX_POSITIONS, max_projected_tokens=MAX_POSITIONS,
                   max_input_bytes=16_000_000, **options):
    """Return (plan, ordered boundary audit); never concatenate projections.

    Each input is decoded once. Cache directed pair results; both input volume
    and estimated output volume are bounded, independent of word count.
    """
    for budget in (max_input_tokens,max_projected_tokens,max_input_bytes):
        if type(budget) is not int or budget<1: raise ValueError('positive token budget required')
    if accent_basis not in ('lexical','unresolved','rigvedic-bars'):
        raise ValueError('unknown accent basis')
    docs=[]; total=0; total_bytes=0
    for raw in padas:
        total_bytes+=len(raw)
        if total_bytes>min(max_input_bytes,16_000_000):
            raise CodecError(22,4,'audit input byte budget exceeded')
        d=_document(raw)
        if not d.tokens or any(t>52 for t in d.tokens):
            raise CodecError(11,9,'single-pada inputs required')
        total+=len(d.tokens)
        if total>min(max_input_tokens,MAX_POSITIONS):
            raise CodecError(22,4,'audit input token budget exceeded')
        docs.append(d)
    plan=schedule(method,len(docs),**options)
    eligible=set()
    for count,edge in enumerate(eligible_edges,1):
        if count>MAX_POSITIONS: raise CodecError(22,4,'eligibility edge budget exceeded')
        if (not isinstance(edge,(list,tuple)) or len(edge)!=2 or
                any(type(i) is not int or not 0<=i<len(docs) for i in edge)):
            raise ValueError('invalid directed eligibility edge')
        eligible.add(tuple(edge))
    # Preflight conservative token work bound; no partial rows escape on limit.
    projected=sum(len(docs[a].tokens)+len(docs[b].tokens)
                  for group in plan.groups for a,b in zip(group,group[1:]))
    if projected>min(max_projected_tokens,MAX_POSITIONS):
        raise CodecError(22,4,'audit projected token budget exceeded')
    out=[]; cache={}; blocked=Counter()
    for g,group in enumerate(plan.groups):
        for offset,(a,b) in enumerate(zip(group,group[1:])):
            edge=(a,b)
            if edge not in cache:
                try:
                    result=_project_documents(docs[a],docs[b],'attested-clear' if edge in eligible else 'unknown',accent_basis)
                    cache[edge]=(result,None)
                except CodecError as e:
                    cache[edge]=(None,int(e.status))
                    event('boundary_blocked',logging.DEBUG,positions=edge,status=int(e.status),
                          validation_level=e.level,reason=e.detail)
            result,status=cache[edge]
            if status is not None: blocked[status]+=1
            out.append(Boundary(g,offset,edge,result,status))
    event('boundary_summary',groups=len(plan.groups),boundaries=len(out),
          distinct_edges=len(cache),blocked=dict(blocked),input_tokens=total,input_bytes=total_bytes,
          projected_token_budget_used=projected)
    return plan,tuple(out)
