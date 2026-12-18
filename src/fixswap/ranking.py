"""Read-only candidate ranking; discovery never grants reclaim permission."""
from pathlib import Path
from .identity import identity

def rank_processes(limit=20, min_swap_mib=16, root=Path('/proc'), identify=identity):
    if type(limit) is not int or not 1<=limit<=100 or type(min_swap_mib) is not int or not 1<=min_swap_mib<=1048576:
        raise ValueError('invalid ranking limits')
    rows=[]
    for path in root.glob('[0-9]*/status'):
        try:
            pid=int(path.parent.name)
            if pid<=1: continue
            before=identify(pid)
            d=dict(line.split(':',1) for line in path.read_text().splitlines() if ':' in line)
            swap=int(d.get('VmSwap','0').split()[0]); rss=int(d.get('VmRSS','0').split()[0])
            if swap<min_swap_mib*1024 or rss<0: continue
            if identify(pid)!=before: continue
            rows.append(dict(pid=pid,name=d['Name'].strip(),swap_kib=swap,rss_kib=rss,identity=before,authorized=False))
        except (OSError,ValueError,KeyError,IndexError): continue
    rows.sort(key=lambda r:(-r['swap_kib'],r['pid']))
    return rows[:limit]
