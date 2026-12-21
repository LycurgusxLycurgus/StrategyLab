"""Run with assertions enabled on the frozen local archive."""
import subprocess, concurrent.futures, time
from decision import *

def run(s):
    for p in ['dev','val','confirm']:
        for i in range(1,6):batch(s,p,i)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    start=time.monotonic()
    for f in ['baseline.json','locked.json']:check(f)
    for f,h in read('seal.json')['files'].items():assert sha(f)==h
    with concurrent.futures.ProcessPoolExecutor(max_workers=6) as workers:
        list(workers.map(run,markets))
    for args in [['decision.py','pick'],['audit.py']]:
        subprocess.run([sys.executable,'-B',*args],check=True)
    print('Reproduced',len(markets)*15*3,'candidate windows in',round(time.monotonic()-start,2),'seconds')