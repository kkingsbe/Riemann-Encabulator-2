"""Independently audit the fresh replacement comparison using the swap verifier."""
from collections import Counter
import json
import check_rewrite as A
import supply as S
from rewrite import load, digest, canonical, require

fit=load(S.ROOT/'fit.json.gz')
trial=load(S.ROOT/'holdout.json.gz')
require(digest(canonical(fit))==trial['fit'],'wrong models')
count=Counter()
for run,record in zip(fit['runs'],trial['runs'],strict=True):
    S.check(run,fit['seed'])
    A.check(run,record,count)
require(S.report(fit['runs'],trial['runs'])==load(S.ROOT/'summary.json'),'statistics')
print(json.dumps(dict(count),sort_keys=True))
