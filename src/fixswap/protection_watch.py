"""Bounded advisory state machine; never executes snapshots."""
import math

class ProtectionWatch:
    def __init__(self, reserve=20, cooldown=120):
        if not 20 <= reserve <= 80 or not 10 <= cooldown <= 3600:
            raise ValueError('invalid protection configuration')
        self.reserve, self.cooldown = reserve, cooldown
        self.state = None
        self.last_request = -math.inf

    def update(self, sample, plan, now):
        ram = sample.get('ram')
        action = plan.get('action')
        if action == 'defer' or type(ram) not in (int,float) or not math.isfinite(ram):
            state = 'deferred'
        elif action == 'request-lightweight-snapshot':
            state = 'warning'
        elif self.state in ('warning','deferred') and ram < self.reserve + 5:
            state = 'warning'
        else:
            state = 'normal'
        changed = state != self.state
        self.state = state
        request = state == 'warning' and action == 'request-lightweight-snapshot' and now-self.last_request >= self.cooldown
        if request:
            self.last_request = now
        if changed or request:
            return dict(state=state, recommendation=action if request else None, apply=False)
        return None
