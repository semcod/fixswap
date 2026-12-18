"""Run each Compose service sequentially, retain failures and evidence."""
import json, subprocess, shutil, sys, time
from pathlib import Path
SERVICES='ubuntu24 debian13 fedora43 alpine python311 python313 small'.split()
def main():
    out=Path('reports/matrix'); out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for service in SERVICES:
        start=time.monotonic()
        if not shutil.which('docker'):
            rows.append({'service':service,'status':'BLOCKED','reason':'Docker executable missing'}); continue
        try:
            with (out/f'{service}.log').open('w') as f:
                p=subprocess.run(['docker','compose','-f','compose.matrix.yaml','run','--build','--rm',service],stdout=f,stderr=subprocess.STDOUT,timeout=900)
            rows.append({'service':service,'status':'PASS' if p.returncode==0 else 'FAIL','exit_code':p.returncode,'seconds':round(time.monotonic()-start,2)})
        except (OSError,subprocess.TimeoutExpired) as e: rows.append({'service':service,'status':'BLOCKED','reason':str(e)})
    (out/'summary.json').write_text(json.dumps(rows,indent=2)); print(json.dumps(rows,indent=2))
    return int(any(r['status']!='PASS' for r in rows))
if __name__=='__main__': sys.exit(main())
