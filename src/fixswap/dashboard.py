"""Shared, bounded read-only diagnostic views for local interfaces."""
VIEWS = {
    'kernel': ('kernel/assess', {'seconds': 1}),
    'slab': ('slab/analyze', {'limit': 10}),
    'workloads': ('workload/score', {'limit': 20, 'min_swap_mib': 16}),
    'sessions': ('protection/sessions', {'limit': 20, 'min_swap_mib': 16}),
    'cgroup': ('cgroup/assess', {'required_bytes': 0}),
}


TTL = {"kernel": 2, "slab": 60, "workloads": 10, "sessions": 0, "cgroup": 0}

def read(call, view, pid=None, cache=None):
    if view not in VIEWS:
        raise ValueError('unknown diagnostic view')
    name, defaults = VIEWS[view]
    args = dict(defaults)
    if view == 'cgroup':
        if type(pid) is not int or not 1 <= pid <= 4194304:
            raise ValueError('valid PID required')
        args['pid'] = pid
    elif pid is not None:
        raise ValueError('unexpected PID')
    import os
    if cache is not None and TTL[view] > 0 and os.environ.get("FIXSWAP_SHARED_TELEMETRY") == "1":
        from .telemetry_service import query
        return query(view)
    def load():
        response = call(name, args)
        if response.get('ok') is False: raise RuntimeError('diagnostic failed')
        return response['result']
    return load() if cache is None else cache.read(view, TTL[view], load)
