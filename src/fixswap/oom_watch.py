"""Cross-cycle OOM monitoring; advisory only, no snapshot execution."""
from .session_protection import oom_events

class OOMWatch:
    def __init__(self):
        self.previous = None

    def update(self, current):
        valid = isinstance(current, dict) and all(isinstance(current.get(s), dict) and all(type(current[s].get(k)) is int and current[s][k]>=0 for k in ('oom','oom_kill')) for s in ('user.slice','system.slice'))
        if not valid:
            self.previous = None
            return {'state':'unknown','snapshot_verified':False}
        values = {s:{k:current[s][k] for k in ('oom','oom_kill')} for s in ('user.slice','system.slice')}
        previous, self.previous = self.previous, values
        if previous is None:
            return {'state':'baseline','snapshot_verified':False}
        delta = {s:{k:values[s][k]-previous[s][k] for k in values[s]} for s in values}
        numbers = [v for group in delta.values() for v in group.values()]
        state = 'reset' if min(numbers)<0 else 'increased' if max(numbers)>0 else 'stable'
        return {'state':state,'delta':delta,'snapshot_verified':False}
