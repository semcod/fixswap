"""Bounded, identity-aware activity ranking for authorized candidates."""
import time
from pathlib import Path

class ActivityRanker:
    def __init__(self, root=Path('/proc'), clock=time.monotonic):
        self.root=root; self.clock=clock; self.previous={}

    def order(self, rows):
        now=self.clock(); current={}; scored=[]
        for row in rows:
            ident=row['identity']; pid=row['pid']; key=(pid,ident['start_ticks'],ident['boot_id'])
            score=0.0
            try:
                fields=(self.root/str(pid)/'stat').read_text().rsplit(')',1)[1].split()
                if int(fields[19])!=ident['start_ticks']: raise ValueError('identity changed')
                faults=int(fields[9]); cpu=int(fields[11])+int(fields[12]); current[key]=(now,faults,cpu)
                old=self.previous.get(key)
                if old and now>old[0] and faults>=old[1] and cpu>=old[2]:
                    dt=now-old[0]
                    score=min(100,(faults-old[1])/dt)*4+min(100,(cpu-old[2])/dt)
            except (OSError,ValueError,IndexError): pass
            scored.append((score,row))
        self.previous=current
        return [r for _,r in sorted(scored,key=lambda x:(-x[0],-x[1]['swap_kib'],x[1]['pid']))]
