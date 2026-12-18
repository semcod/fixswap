"""Read-only kernel telemetry and conservative optional recovery gate."""
import os
import time
from pathlib import Path


def snapshot(root=Path('/proc')):
    def fields(name):
        return {p[0].rstrip(':'): int(p[1]) for line in (root/name).read_text().splitlines() if len(p:=line.split())>=2 and p[1].isdigit()}
    v=fields('vmstat'); m=fields('meminfo')
    return dict(timestamp=time.monotonic(), page_size=os.sysconf('SC_PAGE_SIZE'), pswpin=v['pswpin'], pswpout=v['pswpout'], swap_used_kib=m['SwapTotal']-m['SwapFree'], slab_kib=m.get('Slab'), reclaimable_kib=m.get('SReclaimable'))


def decision(a,b):
    dt=b['timestamp']-a['timestamp']; page=b['page_size']
    if dt<=0 or page<=0 or page!=a['page_size'] or any(b[k]<a[k] for k in ('pswpin','pswpout')):
        raise ValueError('invalid kernel counter interval')
    si=(b['pswpin']-a['pswpin'])*page/1048576/dt
    so=(b['pswpout']-a['pswpout'])*page/1048576/dt
    net=(a['swap_used_kib']-b['swap_used_kib'])/1024/dt
    mode='observe' if net>=4 else 'defer' if net< -1 or so>=4 else 'recover'
    return dict(mode=mode,swap_in_mib_s=si,swap_out_mib_s=so,net_decrease_mib_s=net,seconds=dt,slab_kib=b['slab_kib'],reclaimable_kib=b['reclaimable_kib'])


def assess(seconds=2):
    if not 1<=seconds<=5: raise ValueError('invalid sample duration')
    a=snapshot(); time.sleep(seconds); return decision(a,snapshot())
