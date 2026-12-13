"""Generate a portable HTML explorer for the 6A primary experiment using just Python."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def bundle():
    data = json.loads(gzip.decompress((HERE/'results/holdout.json.gz').read_bytes()))
    stats = json.loads((HERE/'results/summary.json').read_text())['means']
    labels = ['unedited','random']+[f'active{j}' for j in range(1,9)]+[f'passive{j}' for j in range(1,9)]
    cases = []
    for r in data['runs']:
        hist = [Counter(u for u,v,w,h in wins) for wins in r['wins'][:2]]
        count = [len(b) for b in r['rows'][:2]]
        programs = {p:i for i,p in enumerate(r['programs'])}
        records = []
        for group in r['classrooms']:
            chosen = group['selected']
            target = chosen['unedited']
            row = []
            for tag in labels:
                p = chosen[tag]
                changed = [(i,v) for i,v in enumerate(p.to_bytes(8,'little'))
                           if v!=(target>>(8*i))&255]
                assert len(changed)<=1
                patch = 256*changed[0][0]+changed[0][1] if changed else -1
                row.append([patch,*[h[programs[p]] for h in hist]])
            records.append([list(target.to_bytes(8,'little')),row])
        cases.append([count,records])
    return dict(mean=[stats[k]['mean'] for k in labels],cases=cases)


if __name__=='__main__':
    data = json.dumps(bundle(),separators=(',',':'))
    html = (HERE/'viewer.html.in').read_text().replace('__DATA__',data)
    Path(sys.argv[1] if len(sys.argv)>1 else 'Encabulator-06.html').write_text(html)
