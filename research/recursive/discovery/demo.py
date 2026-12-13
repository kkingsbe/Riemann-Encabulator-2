"""Run any archived solver with only the Python standard library."""
import argparse
import gzip
import json
from pathlib import Path
import independent as I

ROOT=Path(__file__).resolve().parent/'results'
guards=['always','probability 1/2','probability 1/4','probability 1/8','stalled','recent','second half','off']
ops=['flip a bit','flip a sparse mask','copy','uniform crossover with','intersect with','union with','xor with','splice with']
sources=['best','another elite','any elite','random bits']


def decode(p):
    for j,v in enumerate(p.to_bytes(8,'little'),1):
        if v>>5==7:
            continue
        op=v&7
        yield f'  {j}  {guards[v>>5]:18} {ops[op]}'+(' '+sources[(v>>3)&3] if op>=2 else '')


def read(name):
    return json.loads(gzip.decompress((ROOT/name).read_bytes()))


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--run',type=int,default=0)
    args.add_argument('--width',type=int,choices=[4,5],default=5)
    args.add_argument('--episode',type=int,default=5)
    args.add_argument('--rules',nargs=2,type=int,metavar=('SOURCE','TARGET'))
    args.add_argument('--seed',type=int,default=1,help='only for custom rule pairs')
    a=args.parse_args()
    if not 0<=a.run<192:
        args.error('run must be from 0 to 191')
    record=read('programs.json.gz')['runs'][a.run]
    steps=record['direct']['recursive']
    print('The winning search programs in run',a.run)
    print(f"  G0  {steps[0]['editor']:016x}")
    for g,v in enumerate(steps,1):
        print(f"  G{g}  {v['pool'][0]:016x}")
    if a.rules:
        if not all(0<=x<=255 and x not in (0,15,51,85,170,204,240,255) for x in a.rules):
            args.error('choose nonconstant, nonunary elementary rules')
        def orbit(x):
            rev=sum((x>>int(f'{i:03b}'[::-1],2)&1)<<i for i in range(8))
            return {q for r in (x,rev) for q in (r,255-int(f'{r:08b}'[::-1],2))}
        if a.rules[0] in orbit(a.rules[1]):
            args.error('choose two distinct rule families')
        row=[a.width,*a.rules,a.seed,96 if a.width==4 else 256]
    else:
        rows=read('tests.json.gz')['records'][a.run]['rows'][a.width-4]
        if not 0<=a.episode<len(rows):
            args.error(f'choose an episode between 0 and {len(rows)-1}')
        row=rows[a.episode]
    print(f'\nWidth {row[0]}, rule {row[1]} to {row[2]}, seed {row[3]}, {row[4]} attempts')
    for label,p in [('Start',steps[0]['editor']),('Self-edited',steps[-1]['pool'][0]),
                    ('Frozen editor',record['direct']['frozen'][-1]['pool'][0]),
                    ('Hand-written crossover',int.from_bytes(bytes([11,0,64]+[224]*5),'little'))]:
        print('\n'+label)
        print('\n'.join(decode(p)))
        loss,w,h=I.solve(p,row)
        if h:
            print(f'  Exact law at evaluation {h}, encoding {2*w:#x}.')
            print(f'  Verified all {4<<row[0]} local words and all eight target contexts.')
        else:
            print(f'  No proof within budget. Best residual score {loss}.')
    print('\nOne example is not a comparison of average performance.')


if __name__=='__main__':
    main()
