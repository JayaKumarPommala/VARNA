"""Detached full-frame integrity. No changes to RC2 bytes or status registry."""
from dataclasses import dataclass
import hashlib
import hmac
import logging
import struct

from .diagnostics import event, traced
from reference.codec import decode

MAX_FRAME_BYTES = 16_000_000
_DOMAIN = b'VARNA-RC2-frame-receipt-v1\0'


class IntegrityError(ValueError):
    """External receipt failure, distinct from the codec's statuses 0–22."""


@dataclass(frozen=True)
class FrameReceipt:
    length: int
    sha256: str
    # HMAC authenticates the digest, length and caller's external context.
    hmac_sha256: str | None = None


def _raw(raw):
    if type(raw) is not bytes:
        raise TypeError('immutable frame bytes required')
    if len(raw) > MAX_FRAME_BYTES:
        raise IntegrityError('frame exceeds receipt byte budget')
    return raw


def _context(context, key):
    if type(context) is not bytes or len(context) > 4096:
        raise ValueError('context must be bytes of at most 4096 bytes')
    if key is not None and (type(key) is not bytes or len(key) < 32):
        raise ValueError('HMAC key must contain at least 32 bytes of secret key material')
    if context and key is None:
        raise ValueError('context binding requires HMAC')


def _tag(length, digest, context, key):
    msg = _DOMAIN + struct.pack('>QI', length, len(context)) + context + digest
    return hmac.digest(key, msg, 'sha256')


def _hex(value):
    if type(value) is not str or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
        raise IntegrityError('invalid receipt digest')
    return bytes.fromhex(value)


def _reject(reason):
    event('integrity_rejected', logging.WARNING, reason=reason)
    raise IntegrityError(reason)


@traced
def seal_frame(raw, *, key=None, context=b''):
    """Seal a validated RC2 frame at a trusted producer.

    An intact archive can remain linguistically ambiguous. A plain SHA-256 receipt must be obtained from trusted storage. Use HMAC
    with a secret key and unique caller-defined context for untrusted storage.
    """
    raw = _raw(raw)
    _context(context, key)
    decode(raw, require_unique=False)
    digest = hashlib.sha256(raw).digest()
    tag = _tag(len(raw), digest, context, key).hex() if key is not None else None
    event('integrity_sealed', length=len(raw), authenticated=key is not None)
    return FrameReceipt(len(raw), digest.hex(), tag)


@traced
def verify_frame(raw, receipt, *, key=None, context=b''):
    """Verify before semantic parsing; return the unchanged immutable bytes.

    With a key, an HMAC is required (no downgrade to an unsigned receipt).
    Replay prevention is the caller's responsibility: bind an expected unique
    record/version identifier in context and independently track freshness.
    """
    raw = _raw(raw)
    _context(context, key)
    if type(receipt) is not FrameReceipt or type(receipt.length) is not int or not 0 <= receipt.length <= MAX_FRAME_BYTES:
        _reject('invalid receipt length/type')
    if len(raw) != receipt.length:
        _reject('frame length mismatch')
    expected = _hex(receipt.sha256)
    if key is not None:
        if receipt.hmac_sha256 is None:
            _reject('authenticated receipt required')
        if not hmac.compare_digest(_hex(receipt.hmac_sha256), _tag(receipt.length, expected, context, key)):
            _reject('receipt authentication mismatch')
    elif receipt.hmac_sha256 is not None:
        _reject('authentication key required')
    if not hmac.compare_digest(hashlib.sha256(raw).digest(), expected):
        _reject('frame digest mismatch')
    decode(raw, require_unique=False)
    event('integrity_verified', length=len(raw), authenticated=key is not None)
    return raw
