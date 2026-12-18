"""Read-only integration probe; fails if real URI transport is unavailable."""
import json, platform, tempfile, subprocess, sys
from pathlib import Path
from fixswap.bus import Session
from fixswap.setup import inventory, recommend

def main():
    hw=inventory()
    result={'os':Path('/etc/os-release').read_text(), 'kernel':platform.release(), 'python':platform.python_version(), 'hardware':hw, 'recommendation':recommend(hw,20,'ai')}
    with tempfile.TemporaryDirectory() as d:
        with Session(d) as bus:
            result['uri_status']=bus.call('memory/status',{})
            result['uri_setup']=bus.call('setup/recommend',{'reserve':20,'profile':'ai'})
    print(json.dumps(result,default=str),flush=True)
    return subprocess.call([sys.executable,'-m','unittest','discover','-s','tests','-v'])
if __name__=='__main__': sys.exit(main())
