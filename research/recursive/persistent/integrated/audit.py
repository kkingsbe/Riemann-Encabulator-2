"""Independent archive reader: balanced products on raw inputs and literal DAG expansion."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .engine import Journal
from .study import OUT, N, design, store
from ..library import require, digest
from ..language.study import read, entries


def balanced(q):
    """Vectorized binary reduction of the uncompressed word without the solver."""
    word = bytes.fromhex(q['word'])
    batch = np.array(q['operators'],dtype=np.int64)[list(word)]
    while len(batch)>1:
        pairs = len(batch)//2
        a,b = batch[:pairs*2:2],batch[1:pairs*2:2]
        if q['family']=='linear':
            z = np.einsum('ijk,ikl->ijl',a,b)%101
        else:
            z = (a[:,:,:,None]+b[:,None,:,:]).min(axis=2).clip(max=10**8)
        batch = np.concatenate([z,batch[pairs*2:]])
    return batch[0].tolist()


def unpack(book):
    names = [bytes([i]) for i in range(6)]
    cost = 0
    for row in book:
        ref = row['term']
        require(2<=len(ref)<=5 and all(type(j) is int and 0<=j<len(names) for j in ref),'bad call')
        expansion = b''.join(names[j] for j in ref)
        require(expansion.hex()==row['word'] and expansion not in names,'bad definition')
        names.append(expansion)
        cost += len(ref)-1
    return names,cost


def file_hash(path):
    h = sha256()
    with gzip.open(path,'rb') as f:
        for b in iter(lambda:f.read(1<<18),b''):
            h.update(b)
    return h.hexdigest()


def inspect(job):
    training,methods,test,score = job
    root = training['root']
    require(root==test['root']==methods['root']==score['root'],'unpaired')
    library = {}
    for branch,path in methods['paths'].items():
        require(not path[0],'not a clean start')
        for before,after,event in zip(path,path[1:],training['branches'][branch]):
            expected = before+(event['candidates'] if event['accepted'] else [])
            require(expected==after and digest(after)==event['result'],'history mismatch')
    for path in [*methods['paths'].values(),*methods['interventions'].values()]:
        for book in path:
            library[digest(book)] = book
    # Rebuild the privileged benchmark directly from the generator's public definition.
    from .trial import informed
    from .problems import source
    baseline = informed(source(root,training['family']))
    library[digest(baseline)] = baseline
    oracle = [balanced(q) for q in test['questions']]
    for address,receipt in test['receipts'].items():
        level,key = address.split('-')
        require(key==receipt['program'] and key in library,'missing program')
        names,ops = unpack(library[key])
        tape = bytes.fromhex(receipt['tape'])
        raw = b''.join(names[x] for x in tape)
        require(raw.hex()==test['questions'][int(level)]['word'],'spelling changed')
        require(oracle[int(level)]==receipt['answer'],'uncompressed answer differs')
        count = ops+len(tape)-1
        parts = receipt['parts']
        require(count==receipt['products'] and parts['multiply']==parts['recompute']==250*count
                and sum(parts.values())==receipt['total'],'incorrect work')
    def product_count(label):
        return test['receipts'][test['uses'][label]]['products']
    result = Counter()
    for i,label in enumerate(('A_to_B','B_to_C'),1):
        forks = training['forks'][str(i)]
        require(forks['restored']==digest(training['branches']['recursive'][i:]),'restoration')
        for key in ('remove','mute','wide','greedy'):
            path = methods['interventions'][key+str(i)]
            require(path[0]==methods['paths']['recursive'][i-int(key=='remove')],'bad fork')
            for old,new,event in zip(path,path[1:],forks[key]):
                require(new==old+(event['candidates'] if event['accepted'] else []),'fork drift')
        values = score['tests'][label]
        for arm in values:
            prior = 'recursive' if arm.startswith('fork_') else arm
            j = i-int(arm=='fork_remove')
            parent = product_count(prior+str(j) if j else 'literal/2')
            name = ('fork/'+arm[5:]+str(i)) if arm.startswith('fork_') else arm+str(i+1)
            current = product_count(name)
            useful = current*100<=95*parent
            target = (8,20)[i-1]
            require(values[arm]==(useful and current*target<=4095),'bad successor count')
            for cutoff in ((1,6,8,10) if i==1 else (1,16,20,24)):
                result[f'{label}/{arm}/{cutoff}'] += int(useful and cutoff*current<=4095)
            result[f'{label}/{arm}/products'] += current
    for i,e in enumerate(training['branches']['recursive']):
        for a in e['attempts']:
            if a['reason']=='admitted':
                result[str(i+1)+'/'+a['plan']] += 1
        result[str(i+1)+'/new'] += len(e['candidates'])*e['accepted']
    for k in ('transfer','cross','net'):
        t = score['tests'][k]
        result[k+'/lost_to_greedy'] += int(t['recursive']>t['greedy'])
    result['balanced'] = len(oracle)
    result['verified'] = len(test['receipts'])
    return result


def restart(doc):
    words = [bytes.fromhex(w) for w in doc['words']]
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'journal'
        j = Journal.start(path,words,doc['root'])
        for index,e in enumerate(doc['branches']['recursive']):
            if index in (1,2,4):
                j = Journal(path)
            require(j.step()==e,'restart failed')
        return digest(Journal(path).book)


def audit(out,workers):
    seal,decision = read(out/'seal.json'),read(out/'decision.json')
    require(read(out/'lock.json')==design() and seal['source']==digest(design()) and
            digest(seal)==decision['seal'],'broken seal')
    data = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for f in ('linear','routes'):
            path = out/f
            group = decision['families'][f]
            names = dict(training=seal['arms'][f]['history'],methods=seal['arms'][f]['programs'],
                         examination=group['evidence'],scores=group['scores'])
            files = [path/(k+'.jsonl.gz') for k in names]
            for file,h in zip(files,names.values()):
                require(file_hash(file)==h,'stream hash '+file.name)
            s = read(path/'summary.json')
            require(digest(s)==group['result'],'decision mismatch')
            jobs = zip(*(entries(p) for p in files),strict=True)
            totals = Counter()
            for n,row in enumerate(pool.map(inspect,jobs),1):
                totals.update(row)
            require(n==N and totals['verified']==s['distinct'],'coverage')
            for label,goal in [('A_to_B',8),('B_to_C',20)]:
                for arm,hits in s['tests'][label]['totals'].items():
                    require(totals[f'{label}/{arm}/{goal}']==hits,'published rate')
            data[f] = dict(totals=totals,restart=restart(next(entries(files[0]))))
            print(f,totals['verified'],'distinct certificates checked',flush=True)
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--workers',type=int,default=4)
    args = parser.parse_args()
    result = audit(args.out,args.workers)
    target = args.out/'audit.json'
    store(target,result,target.exists())
