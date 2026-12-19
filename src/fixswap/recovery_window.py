"""Read-only short-window PSI probe; never grants recovery authorization."""
import time
from pathlib import Path

def io_total():
    for line in Path('/proc/pressure/io').read_text().splitlines():
        if line.startswith('full '):
            return int(dict(x.split('=') for x in line.split()[1:])['total'])
    raise ValueError('missing full PSI counter')

def assess(seconds=10, *, read=io_total, clock=time.monotonic, sleep=time.sleep):
    if type(seconds) is not int or not 1<=seconds<=60:
        raise ValueError('invalid window duration')
    start=clock(); prev_t=start; prev=read(); streak=0; samples=0; peak=0.0
    while clock()-start<seconds:
        sleep(min(.25,max(0,seconds-(clock()-start))))
        now=clock(); value=read(); dt=now-prev_t
        if dt<=0 or value<prev: raise ValueError('invalid PSI counter delta')
        pct=100*(value-prev)/(dt*1e6)
        peak=max(peak,pct); samples+=1
        streak=streak+1 if pct<1 else 0
        prev_t,prev=now,value
        if streak>=4: break
    return dict(schema='fixswap.recovery.window/v1',ready=streak>=4,samples=samples,peak_io_full_pct=peak,elapsed_s=clock()-start,authorized=False)
