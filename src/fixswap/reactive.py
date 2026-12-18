"""Bounded reactive planning; effects dispatched via URI Bus."""
import math

def plan(sample, decision, pids, reserve=20, hysteresis=5, batch_max_mib=64, psi_max=5):
    if not 1 <= batch_max_mib <= 64 or not 1 <= psi_max <= 100:
        raise ValueError('invalid policy limits')
    if decision['mode'] != 'NORMAL' or decision['anomalies'] != ['MEM-001']:
        return {'action': None, 'reason': 'unsafe or unnecessary'}
    ram=sample['ram']
    if not math.isfinite(ram) or ram < reserve+hysteresis or not pids:
        return {'action': None, 'reason': 'reserve or allowlist'}
    # Missing metrics retain legacy small planning budget, never increase it.
    metrics=[sample.get(k) for k in ('mempsi','iopsi','cpupsi')]
    if any(v is not None and (not math.isfinite(v) or v<0) for v in metrics):
        return {'action':None,'reason':'invalid metrics'}
    batch=4
    if all(v is not None for v in metrics):
        mem,io,cpu=metrics
        if mem>=min(5,psi_max) or io>=5 or cpu>=50:
            return {'action':None,'reason':'pressure'}
        margin=ram-reserve
        if mem<1 and io<1 and cpu<10:
            batch=64 if margin>=30 else 32 if margin>=20 else 16 if margin>=10 else 4
        elif mem<2 and io<2 and cpu<25 and margin>=10:
            batch=8
    batch=min(batch,batch_max_mib)
    return {'action':'swap/reclaim','args':{'pid':pids[0],'reserve':reserve,'batch':batch,'limit':batch,'interval':1}}
