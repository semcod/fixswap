"""Select a backend from explicit comparative benchmark evidence."""
import json
import math
import statistics
from pathlib import Path

BACKENDS = ('pread', 'process-vm-readv')


def choose(report):
    if not isinstance(report, dict) or not isinstance(report.get('runs'), list):
        raise ValueError('benchmark report requires runs')
    rows = report['runs']
    scores = {}
    for backend in BACKENDS:
        trials = [r for r in rows if isinstance(r, dict) and r.get('backend') == backend]
        if not 3 <= len(trials) <= 5:
            continue
        speeds = []
        for trial in trials:
            raw = trial.get('report', {})
            if not isinstance(raw, dict): break
            result = raw.get('result', {})
            if not isinstance(result, dict): break
            before, after = result.get('vm_swap_before_kib'), result.get('vm_swap_after_kib')
            present = result.get('observed_present_bytes')
            elapsed = trial.get('elapsed_seconds')
            if not (trial.get('confirmed') is True and trial.get('exit_code') == 0
                    and raw.get('integrity') is True and raw.get('verdict') == 'observed-recovery'
                    and result.get('stop') == 'scan complete' and result.get('errors') == 0
                    and all(type(v) is int and v >= 0 for v in (before, after, present))
                    and before-after >= 1024 and present >= 1048576
                    and type(elapsed) in (int,float) and math.isfinite(elapsed) and elapsed > 0):
                break
            speed = min((before-after)/1024, present/1048576)/elapsed
            if not math.isfinite(speed): break
            speeds.append(speed)
        if len(speeds) == len(trials):
            scores[backend] = statistics.median(speeds)
    if not scores:
        raise ValueError('no backend with three or more successful benchmark trials')
    return max(scores, key=scores.get)


def resolve(backend, report_path=None):
    if backend in BACKENDS:
        if report_path: raise ValueError('--benchmark-report requires --backend auto')
        return backend
    if backend != 'auto' or not report_path:
        raise ValueError('--backend auto requires --benchmark-report')
    with Path(report_path).open('rb') as f:
        data = f.read(2*1024*1024+1)
    if len(data)>2*1024*1024: raise ValueError('benchmark report too large')
    return choose(json.loads(data))
