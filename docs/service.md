# Privileged worker (experimental)
Install only from reviewed sources into a root-owned /opt/fixswap virtual environment. Never run the web server as root. The fixswap group authorizes real global swappiness changes; grant membership only to trusted operators. Socket activation supplies the listener; filesystem permissions enforce access. URI lifecycle envelopes are routed by a fixed broker allowlist; the child controller uses actual UriBus. No arbitrary commands, reclaim, or swapoff are exposed. Start acknowledges process creation, not successful optimization. Inspect status and journal for failures. Stop sends SIGTERM and waits for normal rollback; crash or SIGKILL may leave settings changed. Closing the browser does not stop the worker.

Installation (on a disposable Linux VM first):
```
sudo groupadd -f fixswap
sudo python3 -m venv /opt/fixswap
sudo /opt/fixswap/bin/pip install .
sudo install -m 644 systemd/fixswap.{service,socket} /etc/systemd/system/
sudo usermod -aG fixswap "$USER"
sudo systemctl daemon-reload
sudo systemctl enable --now fixswap.socket
```
Log out and back in. Run `fixswap serve` as ordinary user. CLI: `fixswap service status`, `fixswap service start --profile ai --reserve 20`, `fixswap service stop`. Inspect `journalctl -u fixswap.service`. Persistent controller events: `/var/lib/fixswap/events.jsonl` (root only). Uninstall: stop controller, disable socket and stop service, remove units, reload systemd. Verify original swappiness manually.

Tests use mocked subprocesses; no actual privileged operations, systemd activation, Docker or QEMU tested. Upstream WellManifest and UriBus integration not verified. Service hardening requires validation on target distro. Do not install on production yet.
