# Guest page recovery benchmark

Use a disposable Linux VM (Linux 5.4+, Python 3, configured swap, PSI). The existing `make vm` starts a QEMU snapshot of `lab/guest.qcow2`; supply a bootable image with SSH and mount support. Inside the guest mount the project read-only: `sudo mount -t 9p -o trans=virtio,version=9p2000.L project /mnt/project` (create the mountpoint first). From `/mnt/project` run:

```sh
sudo env PYTHONPATH=src python3 lab/page_benchmark.py --confirm-disposable-vm --backend pread
sudo env PYTHONPATH=src python3 lab/page_benchmark.py --confirm-disposable-vm --backend process-vm-readv
```

Each run creates a fresh 32 MiB private anonymous mapping, touches it, requests MADV_PAGEOUT and checks actual VmSwap before recovery. No swapoff, sysctl writes or global stress. The parent invokes the recovery implementation directly for isolation from URI runtime availability; this is not an end-to-end URI test. The existing terminal dashboard animates global measurements on stderr. JSON on stdout includes page observations, VmSwap and a post-operation integrity check. Exit 2 means no confirmed recovery or failed integrity. A blocked kernel read may still delay completion. MADV_PAGEOUT is advisory; no swapped pages means inconclusive, not success. Do not run on production hosts.
