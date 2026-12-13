"""Regenerate all development and evaluation decisions in an empty directory."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from panel import HERE, certify


def replay(script, folder, jobs):
    archive=HERE/folder
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)
        for stage in ['fit','test']:
            cmd=[sys.executable,'-B',script+'.py',stage,tmp,'--jobs',str(jobs)]
            if stage=='test':
                cmd.extend(['--seed',(archive/'seed').read_text().strip()])
            subprocess.run(cmd,cwd=HERE,check=True)
            if (dest/'archive.json').read_bytes()!=(archive/'archive.json').read_bytes():
                raise ValueError('development replay mismatch')
        if script=='experiment':
            subprocess.run([sys.executable,'-B','report.py',tmp],cwd=HERE,check=True)
        def pairs(path):
            return gzip.decompress((path/'pairs.json.gz').read_bytes())
        if pairs(dest)!=pairs(archive):
            raise ValueError('held-out replay mismatch')
        if json.loads((dest/'report.json').read_text())!=json.loads((archive/'report.json').read_text()):
            raise ValueError('summary mismatch')
    print(folder,'PASS',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,default=6)
    a=p.parse_args()
    print(certify(json.loads((HERE/'panel.json').read_text())))
    for study,location in [('experiment','run'),('portfolio','reuse'),('formula','algebra')]:
        replay(study,location,a.jobs)
