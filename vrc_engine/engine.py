"""Connect word-order scheduling with scoped boundary overlays."""
from dataclasses import dataclass
from reference.codec import CodecError
from .recitation import _document, schedule
from .sandhi import project_join

@dataclass(frozen=True)
class Boundary:
    group: int
    offset: int
    positions: tuple
    projection: object | None
    blocked_status: int | None

def audit_schedule(padas, method, *, eligible_edges=(), accent_basis='unresolved', **options):
    """Return (plan, ordered boundary audit); never concatenate projections.

    eligible_edges is an explicit set of oriented source word-index pairs.
    The reversed edge requires independent eligibility. In a three-word
    group adjacent joins can interact; this is a pairwise audit only.
    """
    padas=tuple(padas)
    for raw in padas:
        if not _document(raw).tokens or any(t>52 for t in _document(raw).tokens):
            raise CodecError(11,9,'single-pada inputs required')
    plan=schedule(method,len(padas),**options)
    eligible=frozenset(eligible_edges)
    out=[]
    for g,group in enumerate(plan.groups):
        for offset,(a,b) in enumerate(zip(group,group[1:])):
            try:
                result=project_join(padas[a],padas[b],eligibility='attested-clear' if (a,b) in eligible else 'unknown',accent_basis=accent_basis)
                out.append(Boundary(g,offset,(a,b),result,None))
            except CodecError as e:
                out.append(Boundary(g,offset,(a,b),None,e.status))
    return plan,tuple(out)
