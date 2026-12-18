"""Read-only storage topology and interval telemetry; no device writes."""
import os
import time
from pathlib import Path


def capacity(path='/'):
    s=os.statvfs(path)
    if not s.f_blocks: raise ValueError('empty filesystem capacity')
    pct=100*s.f_bavail/s.f_blocks
    return dict(path=str(path),total_bytes=s.f_blocks*s.f_frsize,available_bytes=s.f_bavail*s.f_frsize,available_pct=pct,state='critical' if pct<2 else 'congested' if pct<5 else 'warning' if pct<10 else 'normal' if pct<20 else 'optimal')


def topology(proc=Path('/proc'), sys=Path('/sys')):
    def leaves(dev, seen):
        if dev in seen: raise ValueError('device topology cycle')
        p=(sys/'dev/block'/dev).resolve(strict=True)
        slaves=list((p/'slaves').glob('*'))
        if slaves:
            return sorted(set(x for child in slaves for x in leaves((child/'dev').read_text().strip(),seen|{dev})))
        if (p/'partition').exists(): p=p.parent
        return [p.name]
    rows=[]
    for line in (proc/'swaps').read_text().splitlines()[1:]:
        name,kind,size,used,priority=line.split()
        name=name.replace('\\040',' ')
        row=dict(path=name,kind=kind,size_kib=int(size),used_kib=int(used),priority=int(priority))
        try:
            st=os.stat(name); d=st.st_rdev if kind=='partition' else st.st_dev
            row['devices']=leaves(f'{os.major(d)}:{os.minor(d)}',set())
            if kind=='file': row['capacity']=capacity(name)
        except (OSError,ValueError) as e: row['error']=type(e).__name__
        rows.append(row)
    return dict(schema='fixswap.storage.topology/v1',swap=rows,root=capacity())


def snapshot(path=Path('/proc/diskstats')):
    rows={}
    for line in path.read_text().splitlines():
        p=line.split()
        if len(p)>=14: rows[p[2]]=tuple(map(int,p[3:14]))
    return time.monotonic(),rows


def delta(a,b,devices):
    dt=b[0]-a[0]
    if dt<=0: raise ValueError('invalid interval')
    out={}
    for name in sorted(set(devices)):
        x,y=a[1][name],b[1][name]; d=[v-u for u,v in zip(x,y)]
        if any(v<0 for i,v in enumerate(d) if i!=8): raise ValueError('counter reset')
        out[name]=dict(read_iops=d[0]/dt,write_iops=d[4]/dt,read_mib_s=d[2]/2048/dt,write_mib_s=d[6]/2048/dt,read_await_ms=d[3]/d[0] if d[0] else None,write_await_ms=d[7]/d[4] if d[4] else None,queue=d[10]/1000/dt,util_pct=d[9]/10/dt)
    return out


def assess(seconds=2):
    if type(seconds) is not int or not 1<=seconds<=5: raise ValueError('invalid interval')
    t=topology(); devices=sorted({d for r in t['swap'] for d in r.get('devices',[])})
    a=snapshot(); time.sleep(seconds); b=snapshot()
    metrics=delta(a,b,devices)
    warnings=[]
    if t['root']['available_pct']<5: warnings.append('root_low_space')
    if any('error' in r for r in t['swap']): warnings.append('unresolved_swap_device')
    if any((v['write_await_ms'] or 0)>=50 for v in metrics.values()): warnings.append('high_write_latency')
    return dict(schema='fixswap.storage.assess/v1',topology=t,devices=metrics,warnings=warnings,advisory_only=True)
