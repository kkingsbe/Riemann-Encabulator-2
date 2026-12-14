"""Post-run synthesis of the least complete guard vector and a work lower bound."""
from collections import Counter
import gzip
import json
from pathlib import Path

from ..economy.domain import lemmas, row
from ..economy.native import HERE as OLD
from ..scaling.policy import digest, require
from .development import original
from .reference import candidates, GROUPS, screen
from .run import HERE, load, save, validate


def constraints(laws, records):
    result = []
    for a,b,mask,_ in records:
        if not mask:
            continue
        args = row(laws,(a,b))
        if screen(args,mask)<16384:
            continue
        # Each failing event is an alternative way to refute this join.
        clauses = [(g,len(candidates(args,e)),e) for g,group in enumerate(GROUPS)
                   for e in group if mask & (1<<e)]
        require(clauses and min(c for g,c,e in clauses)>0, 'empty disjunction')
        result.append((a,b,clauses))
    return result


def missed(clauses, limits):
    return sum(all(n>limits[j] for j,n,e in terms) for a,b,terms in clauses)


def least(clauses):
    lower = [0]*4
    evidence = {}
    for a,b,terms in clauses:
        if len(terms)==1:
            j,n,e = terms[0]
            if n>lower[j]:
                lower[j] = n
                evidence[str(j)] = dict(recipe=[a,b],event=e,required=n)
    require(not missed(clauses,lower), 'no least vector certified by singleton constraints')
    return lower, evidence


def costs(out):
    observed = load(out/'summary.json')
    audit = load(out/'audit.json')
    result = {}
    for p,c in audit['panels'].items():
        b = observed[p]
        base = b['compact']['total_work']
        start = b['learned']['fit_work']
        optimistic = base+start-c['avoidable']
        learned = base+start+b['learned']['extension']-c['learned_saved']
        require(learned==b['learned']['total_work'], 'cost identity')
        result[p] = dict(minimum=optimistic,relative_to_bound=1-optimistic/b['bounded']['total_work'],
                         recovered=base-learned)
    return result


def derive(out):
    validate(out,'test')
    old = OLD/'results'
    banks = [('ten',out,'held',original()[0]),
             ('eleven',out,'transfer',load(out/'transfer.json')['laws']),
             ('eight',old,'held',lemmas()),
             ('earlier_eleven',old,'transfer',load(old/'transfer.json')['laws'])]
    summary = dict(work=costs(out),panels={})
    programs = load(out/'audit.json')['programs']
    for name,archive,tag,laws in banks:
        with gzip.open(archive/'witnesses.json.gz') as stream:
            entries = json.load(stream)[tag]
        require(digest(entries)==load(archive/'inventory.json')[tag]['digest'], 'census changed')
        obligations = constraints(laws,entries)
        limits, witnesses = least(obligations)
        if name=='ten':
            summary['derived'] = limits
        by_program = Counter()
        for program,n in programs:
            v = [0]*4
            for g,limit in program:
                v[g] = limit
            by_program[missed(obligations,v)] += n
        summary['panels'][name] = dict(joins=len(entries),residual=len(obligations),
            minimum=limits,proof=witnesses,missed=missed(obligations,summary['derived']),
            learned_misses=[[m,n] for m,n in sorted(by_program.items())])
    return summary


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=HERE/'results')
    result = derive(dest := parser.parse_args().out)
    path = dest/'bound.json'
    if path.exists():
        require(result==load(path), 'bound drift')
    else:
        save(path,result)
    print(result)
