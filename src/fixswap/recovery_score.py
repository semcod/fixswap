"""Advisory workload score, with bounded identity-aware activity samples."""
import math
import time
from pathlib import Path
from .workload_classifier import classify, inventory

WEIGHTS = {'high': 2.0, 'medium': 1.0, 'low': .25, 'review': .1, 'exclude': 0.0}

class RecoveryRanker:
    def __init__(self, root=Path('/proc'), clock=time.monotonic):
        self.root, self.clock, self.previous = root, clock, {}

    def assess(self, rows):
        now=self.clock(); current={}; output=[]
        for row in rows:
            ident=row['identity']; pid=row['pid']; key=(pid,ident['start_ticks'],ident['boot_id'])
            hint=classify(row['name']); faults=cpu=None
            try:
                p=self.root/str(pid)
                fields=(p/'stat').read_text().rsplit(')',1)[1].split()
                if int(fields[19])!=ident['start_ticks']: continue
                hint=classify(row['name'],(p/'cgroup').read_text())
                f=int(fields[9]); c=int(fields[11])+int(fields[12]); current[key]=(now,f,c)
                old=self.previous.get(key)
                if old and now>old[0] and f>=old[1] and c>=old[2]:
                    faults=(f-old[1])/(now-old[0]); cpu=(c-old[2])/(now-old[0])
            except (OSError,ValueError,IndexError): continue
            weight=WEIGHTS[hint['suggested_priority']]
            activity=1+min(4,(faults or 0)/10)+min(2,(cpu or 0)/50)
            score=weight*activity*math.log2(1+max(0,row['swap_kib'])/1024)
            output.append({**row,**hint,'score':score,'major_faults_s':faults,'cpu_ticks_s':cpu,'activity_measured':faults is not None})
        self.previous=current
        return sorted(output,key=lambda r:(-r['score'],r['pid']))

    def order(self, rows):
        return [r for r in self.assess(rows) if r['score']>0]

def report(limit=20,min_swap_mib=16):
    ranker=RecoveryRanker(); rows=inventory(limit,min_swap_mib)['rows']; ranker.assess(rows)
    time.sleep(1)
    return {'schema':'fixswap.recovery-score/v1','rows':ranker.assess(inventory(limit,min_swap_mib)['rows']),'advisory':True}
