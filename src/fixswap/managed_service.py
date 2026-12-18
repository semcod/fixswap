"""User-level diagnostic systemd units; no active recovery or automatic restart."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

UNITS = ('fixswap-autonomous.service', 'fixswap-telemetry.service')

def quote(value):
    value = str(value)
    if any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError('control character in unit argument')
    return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('%','%%').replace('$','$$')+'"'

def render(executable, identities):
    exe=quote(executable)
    ids=quote(identities)
    common='''Type=exec
Restart=no
NoNewPrivileges=yes
UMask=0077
MemoryMax=256M
CPUQuota=10%
TasksMax=32
TimeoutStopSec=30
KillMode=control-group
'''
    return {
        UNITS[0]: '[Unit]\nDescription=Fixswap bounded diagnostic controller\n[Service]\n'+common+
        'StateDirectory=fixswap-autonomous\nWorkingDirectory=%S/fixswap-autonomous\nExecStart='+exe+' autonomous --identities-file '+ids+' --cycles 10000 --interval 5 --reserve 20 --total-mib 64 --adaptive\n[Install]\nWantedBy=default.target\n',
        UNITS[1]: '[Unit]\nDescription=Fixswap diagnostic telemetry\n[Service]\n'+common+
        'StateDirectory=fixswap-telemetry\nWorkingDirectory=%S/fixswap-telemetry\nExecStart='+exe+' telemetry listen\n[Install]\nWantedBy=default.target\n'}

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['install','start','stop','status','logs'])
    p.add_argument('--identities-file',default='identities.json')
    p.add_argument('--target',choices=['autonomous','telemetry'],default='autonomous')
    a=p.parse_args(argv)
    if os.geteuid()==0: p.error('run as desktop user, not root')
    unit=UNITS[0 if a.target=='autonomous' else 1]
    if a.action=='install':
        ids=Path(a.identities_file).resolve(strict=True)
        exe=Path(sys.executable).parent/'fixswap'
        if not exe.is_file(): p.error('fixswap entrypoint missing')
        directory=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'systemd/user'
        directory.mkdir(parents=True,exist_ok=True)
        units=render(exe,ids)
        if any((directory/name).exists() or (directory/name).is_symlink() for name in units): p.error('unit already exists; review manually')
        for name,body in units.items():
            with (directory/name).open('x') as f: f.write(body)
        return subprocess.call(['systemctl','--user','daemon-reload'])
    if a.action=='logs': return subprocess.call(['journalctl','--user','-u',unit,'-n','100','--no-pager'])
    return subprocess.call(['systemctl','--user',a.action,unit])
