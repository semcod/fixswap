# Cooperative cancellation

X requests cancellation of a campaign at batch boundaries. Q also requests cancellation before worker shutdown. No process is killed. A blocking kernel read cannot be interrupted by this mechanism.
