"""Optional kernel PSI wakeups; periodic sampling remains authoritative."""
import os
import select
import time

class PressureWait:
    def __init__(self):
        self.poller = select.poll()
        self.fds = {}
        self.errors = {}
        for kind, trigger in [('memory', b'full 50000 1000000'), ('io', b'full 50000 1000000'), ('cpu', b'some 250000 1000000')]:
            fd = None
            try:
                fd = os.open('/proc/pressure/' + kind, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
                if os.write(fd, trigger) != len(trigger):
                    raise OSError('short PSI trigger write')
                self.poller.register(fd, select.POLLPRI)
                self.fds[fd] = kind
            except OSError as exc:
                self.errors[kind] = str(exc)
                if fd is not None: os.close(fd)

    def wait(self, delay, stopped):
        deadline = time.monotonic() + delay
        while not stopped():
            remaining = deadline - time.monotonic()
            if remaining <= 0: return 'timer'
            # Bound shutdown latency even when Python restarts interrupted syscalls.
            timeout = min(remaining, 1.0)
            if not self.fds:
                time.sleep(timeout)
                continue
            for fd, flags in self.poller.poll(max(1, int(timeout * 1000))):
                if flags & (select.POLLERR | select.POLLHUP | select.POLLNVAL):
                    self.poller.unregister(fd)
                    os.close(fd)
                    self.errors[self.fds.pop(fd)] = 'PSI descriptor failed'
                elif flags & select.POLLPRI:
                    return self.fds[fd]
        return 'stop'

    def close(self):
        for fd in list(self.fds):
            self.poller.unregister(fd)
            os.close(fd)
            del self.fds[fd]
