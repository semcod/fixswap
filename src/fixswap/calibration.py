"""Passive, bounded recovery recommendations; never authorizes page reads."""
import math
import time
from .auto import sample
from .kernel_guard import snapshot, decision


def recommend(samples, kernel, reserve=20):
    if type(reserve) is not int or not 20 <= reserve <= 80 or not 2 <= len(samples) <= 10:
        raise ValueError('invalid calibration settings')
    def valid(v, lo, hi):
        return type(v) in (int,float) and math.isfinite(v) and lo <= v <= hi
    trace = dict(thresholds=dict(ram_min_pct=reserve+7, memory_full_max_pct=1, io_full_max_pct=1, cpu_some_max_pct=80, swap_out_max_mib_s=4), blockers=[])
    def result(mode, reason, rate=0, batch=0):
        return dict(schema='fixswap.calibration/v1', mode=mode, reason=reason,
                    rate_mib=rate, batch_mib=batch, reserve=reserve, apply=False,
                    authorized=False, samples=len(samples), decision_trace=trace)
    for s in samples:
        if any(not valid(s.get(k),0,100) for k in ('ram','mempsi','iopsi','cpupsi','swap')) or not valid(s.get('oom'),0,2**64):
            return result('protect','invalid metrics')
    trace.update(ram_min_pct=min(s['ram'] for s in samples), memory_full_max_pct=max(s['mempsi'] for s in samples), io_full_max_pct=max(s['iopsi'] for s in samples), cpu_some_max_pct=max(s['cpupsi'] for s in samples))
    if any(b['oom'] != a['oom'] for a,b in zip(samples,samples[1:])):
        return result('protect','OOM counter changed')
    if min(s['ram'] for s in samples)<=reserve+7:
        trace['blockers'].append('ram_min_pct')
        return result('protect','RAM headroom')
    for key in ('memory_full_max_pct','io_full_max_pct','cpu_some_max_pct'):
        if trace[key]>=trace['thresholds'][key]: trace['blockers'].append(key)
    if trace['blockers']: return result('defer','pressure')
    if samples[-1]['swap']==0: return result('observe','no swap used')
    if kernel.get('mode') not in ('observe','defer','recover') or not valid(kernel.get('swap_out_mib_s'),0,1e9):
        return result('protect','invalid kernel metrics')
    if kernel['swap_out_mib_s']>=4 or kernel['mode']=='defer': return result('defer','kernel swap-out')
    if kernel['mode']=='observe': return result('observe','natural recovery')
    cpu=max(s['cpupsi'] for s in samples)
    if cpu>=50: return result('recover','high CPU pressure',1,4)
    if cpu>=30: return result('recover','moderate CPU pressure',2,8)
    return result('recover','low pressure',4,16)


def assess(reserve=20, windows=3, interval=2):
    if type(windows) is not int or not 2<=windows<=10 or type(interval) is not int or not 1<=interval<=5 or type(reserve) is not int or not 20<=reserve<=80:
        raise ValueError('invalid calibration settings')
    cpu=time.process_time(); start=time.monotonic(); a=snapshot(); rows=[sample()]
    for _ in range(windows-1):
        time.sleep(interval); rows.append(sample())
    kernel=decision(a,snapshot()); out=recommend(rows,kernel,reserve)
    out.update(kernel=kernel, elapsed_s=time.monotonic()-start, controller_cpu_s=time.process_time()-cpu)
    return out
