"""Read-only baseline versus calibration monitoring, no memory migration."""
import argparse
import json
import os
import resource
import statistics
import time
from pathlib import Path
from fixswap.calibration import assess


def rss_kib():
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith('VmRSS:'):
            return int(line.split()[1])
    return None


def trial(mode, seconds):
    start = time.monotonic(); cpu = time.process_time(); before = rss_kib()
    decisions = []
    if mode == 'baseline':
        time.sleep(seconds)
    else:
        while time.monotonic() - start + 1 <= seconds:
            decisions.append(assess(windows=2, interval=1)['mode'])
        time.sleep(max(0, seconds - (time.monotonic()-start)))
    elapsed = time.monotonic()-start; used = time.process_time()-cpu
    return dict(mode=mode, elapsed_s=elapsed, cpu_s=used, cpu_one_core_pct=100*used/elapsed,
                rss_before_kib=before, rss_after_kib=rss_kib(), peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                decisions=decisions)


def summarize(rows):
    return {mode: {'trials': len(group), 'median_cpu_one_core_pct': statistics.median(r['cpu_one_core_pct'] for r in group)}
            for mode in ('baseline','monitor') if (group := [r for r in rows if r['mode']==mode])}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seconds',type=int,choices=range(2,61),default=5)
    p.add_argument('--repeats',type=int,choices=range(1,11),default=3)
    a=p.parse_args(); rows=[]
    for i in range(a.repeats):
        for mode in (('baseline','monitor') if i%2==0 else ('monitor','baseline')):
            rows.append(trial(mode,a.seconds))
    print(json.dumps(dict(schema='fixswap.monitor-benchmark/v1',apply=False,summary=summarize(rows),runs=rows),indent=2,allow_nan=False))

if __name__=='__main__': main()
