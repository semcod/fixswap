"""Conservative metadata-only exclusion; not a security sandbox."""
from pathlib import Path
from .identity import verify
from .workload_classifier import classify


def assess(pid, expected_identity, root=Path('/proc'), check=verify):
    try:
        check(pid, expected_identity)
        base=root/str(pid)
        comm=(base/'comm').read_text().strip()
        exe=(base/'exe').readlink().name.removesuffix(' (deleted)')
        group=(base/'cgroup').read_text()
        check(pid, expected_identity)
        if not comm or not exe or not group:
            raise ValueError('missing metadata')
        names=[comm,exe]+[x.removesuffix('.service').removesuffix('.scope') for x in group.replace('\n','/').split('/') if x]
        for name in names:
            n=name.lower()
            if classify(n)['suggested_priority']=='exclude' or n.startswith(('gnome-keyring','gpg-agent','ssh-agent','keepass','kwallet','sshd','sudo','polkit','systemd-','dbus-','secret-service','1password','bitwarden')):
                return {'allowed':False,'reason':'protected workload'}
        return {'allowed':True,'reason':'no protected metadata match'}
    except (OSError,ValueError,IndexError,RuntimeError):
        return {'allowed':False,'reason':'identity or metadata unavailable'}


def require(pid, expected_identity):
    result=assess(pid,expected_identity)
    if not result['allowed']:
        raise PermissionError('sensitive process guard: '+result['reason'])
