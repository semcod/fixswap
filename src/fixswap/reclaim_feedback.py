"""Bounded observations of page-in outcomes; not causal attribution."""
from pathlib import Path
from .identity import verify

def observe(pid, expected_identity):
    verify(pid, expected_identity)
    values = {}
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        if line.startswith(('VmSwap:', 'VmRSS:')):
            key, value, unit = line.split()
            if unit != 'kB': raise ValueError('unexpected memory unit')
            values[key[:-1]] = int(value)
    verify(pid, expected_identity)
    return dict(identity=expected_identity, swap_kib=values['VmSwap'], rss_kib=values['VmRSS'])

def evaluate(before, after, system_before, system_after, advised_bytes, reserve=20, psi_max=5, cooldown=60):
    if before['identity'] != after['identity'] or advised_bytes <= 0:
        return dict(outcome='invalid', cooldown=300, observed_swap_reduction_kib=None)
    delta=before['swap_kib']-after['swap_kib']
    unsafe=(system_after['ram'] < reserve+5 or system_after['mempsi'] >= min(5,psi_max) or system_after['iopsi'] >= 5 or system_after['cpupsi'] >= 50 or system_after['oom'] != system_before['oom'] or system_after['mempsi']-system_before['mempsi'] >= 2 or system_after['iopsi']-system_before['iopsi'] >= 2)
    outcome='pressure' if unsafe else 'effective' if delta>=max(64,advised_bytes//1024//10) else 'ineffective'
    delay=300 if unsafe else max(60,cooldown//2) if outcome=='effective' else min(900,max(120,cooldown*2))
    return dict(outcome=outcome,cooldown=delay,observed_swap_reduction_kib=delta,rss_delta_kib=after['rss_kib']-before['rss_kib'],advised_bytes=advised_bytes)
