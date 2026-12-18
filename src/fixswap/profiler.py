"""Bounded aggregation of measured recovery timings (no extra polling)."""
import math

PHASES = ('safety', 'recheck', 'read', 'verify', 'throttle')

class Profile:
    def __init__(self):
        self.seconds = dict.fromkeys(PHASES, 0.0)
        self.samples = 0
        self.wall = 0.0

    def add(self, result):
        timing = result.get('timing_seconds')
        wall = result.get('elapsed_seconds')
        if not isinstance(timing, dict):
            return
        values = [timing.get(k) for k in PHASES] + [wall]
        if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in values):
            return
        if sum(values[:-1]) > wall + 1e-6:
            return
        for k in PHASES:
            self.seconds[k] += timing[k]
        self.wall += wall
        self.samples += 1

    def report(self):
        seconds = dict(self.seconds, other=max(0.0, self.wall-sum(self.seconds.values())))
        return dict(samples=self.samples, measured_seconds=self.wall, seconds=seconds,
                    dominant=max(seconds, key=seconds.get) if self.wall else None)


def detail(profile):
    if not profile or not profile.get('measured_seconds'):
        return 'Profile unavailable'
    key = profile['dominant']
    return f"Profile: {key} {100*profile['seconds'][key]/profile['measured_seconds']:.0f}%"
