"""Build a local reusable proof graph from audited hits. Never send it externally."""
import gzip
import json
from pathlib import Path

from ..codes.truth import REPS
from ..routing.catalogue import lemmas
from ..scaling.policy import digest, require
from .domain import restore
from .graph import Library, exhaustive
from .run import HERE, load, save, validate


def persist(lib,path,only=None):
    if path.exists():
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = lib.save(Path(tmp)/'new.gz',only)
        Library.load(path,root,full=True)
    else:
        root = lib.save(path,only)
    return root


def next_proof(lib,children):
    """A deterministic search for one valid second composition with a smaller law."""
    small = sorted(x for x in lemmas() if 2<=x[0]<=4)
    attempts = 0
    for child in children:
        claim = lib[child]
        for k,f,r,t in small:
            for left in (False,True):
                if left:
                    eligible = t==claim.r and REPS[r]!=REPS[claim.t]
                else:
                    eligible = r==claim.t and REPS[t]!=REPS[claim.r]
                if not eligible:
                    continue
                small_id = lib.admit(k,f,r,t)
                attempts += 1
                try:
                    descendant = lib.compose(small_id,child) if left else lib.compose(child,small_id)
                except ValueError as e:
                    if str(e) not in ('inactive endpoint','missing output triple'):
                        raise
                    continue
                exhaustive(lib[descendant])
                return child,descendant,attempts
    raise ValueError('no second composition')


def export(out):
    bank = validate(out)['bank']
    lib,ids = restore(out,bank)
    audit = load(out/'audit.json')
    with gzip.open(out/'witnesses.json.gz') as f:
        evidence = json.load(f)
    inventory = load(out/'inventory.json')
    children = {}
    for panel,records in audit['children'].items():
        require(digest(evidence[panel])==inventory[panel]['digest'],'census seal')
        tables = {(i,j):table for i,j,_,_,table in evidence[panel] if table}
        for i,j,n in records:
            key = lib.compose(ids[i],ids[j])
            require(lib[key].table.hex()==tables[i,j] and key not in children,'child mismatch')
            children[key] = [panel,i,j,n]
    dest = out/'library.jsonl.gz'
    root = persist(lib,dest)
    # Reopen from persisted objects. Do not forward in-memory acceptance flags.
    restored = Library.load(dest,root,full=True)
    require(len(lib)==len(restored) and list(lib)==list(restored),'graph restoration')
    candidates = sorted(children,key=lambda x:(-children[x][-1],x))
    child,descendant,attempts = next_proof(restored,candidates)
    blocked = restored[child].parents[0]
    reduced = restored.without([blocked])
    require(child not in reduced and descendant not in reduced,'dependent remained')
    example = out/'chain.jsonl.gz'
    chain = persist(restored,example,descendant)
    again = Library.load(example,chain,full=True)
    require(again.compose(*again[descendant].parents)==descendant,'restoration mismatch')
    return dict(library=root,premises=bank['root'],base_count=len(ids),
                nodes=len(lib),children=len(children),uses=sum(c[3] for c in children.values()),
                use_index=digest(audit['children']),example=dict(root=chain,child=child,
                    descendant=descendant,removed=blocked,attempts=attempts,
                    closure=again.ancestors(descendant)))


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    result = export(dest := parser.parse_args().out)
    path = dest/'library.json'
    if path.exists():
        require(result==load(path),'publication drift')
    else:
        save(path,result)
    print('PASS',result)
