"""Read-only cgroup v2 ancestor headroom checks; fail closed on unknown data."""
from pathlib import Path


def assess(pid, required_bytes=0, *, proc=Path('/proc'), root=Path('/sys/fs/cgroup'), margin_bytes=16*1024**2):
    if type(pid) is not int or pid < 1 or type(required_bytes) is not int or required_bytes < 0:
        raise ValueError('invalid cgroup request')
    rows=[]
    try:
        def membership():
            lines=(proc/str(pid)/'cgroup').read_text().splitlines()
            paths=[line[3:] for line in lines if line.startswith('0::')]
            if len(paths)!=1 or not paths[0].startswith('/') or '..' in Path(paths[0]).parts:
                raise ValueError('unsupported cgroup membership')
            return paths[0]
        if not (root/'cgroup.controllers').is_file():
            raise ValueError('cgroup v2 unavailable')
        path=membership(); group=root/path.lstrip('/')
        if not group.is_dir() or not group.resolve().is_relative_to(root.resolve()):
            raise ValueError('unresolved cgroup')
        headroom=None
        while group != root:
            def number(name, unlimited=False):
                value=(group/name).read_text().strip()
                if unlimited and value=='max': return None
                if not value.isdecimal(): raise ValueError('invalid '+name)
                return int(value)
            current=number('memory.current')
            high=number('memory.high',True); maximum=number('memory.max',True)
            limits=[v for v in (high,maximum) if v is not None]
            room=max(0,min(limits)-current) if limits else None
            if room is not None: headroom=room if headroom is None else min(headroom,room)
            rows.append(dict(path='/'+str(group.relative_to(root)),current_bytes=current,high_bytes=high,max_bytes=maximum,headroom_bytes=room))
            group=group.parent
        if membership()!=path: raise ValueError('cgroup changed during assessment')
        allowed=headroom is None or headroom>=required_bytes+margin_bytes
        return dict(status='ok',allowed=allowed,headroom_bytes=headroom,required_bytes=required_bytes,margin_bytes=margin_bytes,ancestors=rows,reason='sufficient headroom' if allowed else 'cgroup headroom insufficient')
    except (OSError,ValueError) as exc:
        return dict(status='unknown',allowed=False,reason=str(exc),ancestors=rows)
