"""Describe the proposed edits while keeping the held-out outcomes out of the calculation."""
from collections import Counter
import json
from editor import HERE, load, slate, key, require

LABELS = ('single flip','sparse flip','copy','crossover','intersection','union','xor','splice','off')


def group(v):
    return LABELS[8 if v>=224 else v%8]


def profiles():
    data = load(HERE/'results/holdout.json.gz')
    result = {}
    for a in ('random','active1','active8','passive8','shuffled','heuristic'):
        counts = Counter()
        for r in data['runs']:
            for c in r['classrooms']:
                start = c['selected']['unedited']
                finish = c['selected'][a]
                deck = slate(start,key(c['seed'],'slate'))
                counts['groups']+=1
                counts['accepted']+=int(start!=finish)
                for j in c['picks'][a]:
                    pos,value = deck[j]
                    old = (start>>(pos*8))&255
                    counts['add '+group(value)]+=1
                    counts['remove '+group(old)]+=1
                    if value<224 and value%8==0 and old%8!=0:
                        counts['gain flip from other']+=1
                    if value<224 and value%8==0 and old>=224:
                        counts['activate flip']+=1
                    if old<224 and old%8==0 and (value>=224 or value%8!=0):
                        counts['lose flip']+=1
                    counts['edits']+=1
                if start!=finish:
                    j = next(j for j in range(8) if ((start^finish)>>(8*j))&255)
                    counts['retained '+group((finish>>(8*j))&255)]+=1
        require(counts['edits']==192*12*8,'edit count')
        result[a]=dict(counts)
    return result


if __name__=='__main__':
    print(json.dumps(profiles(),sort_keys=True,indent=2))
