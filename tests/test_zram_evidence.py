import unittest
from pathlib import Path
import tempfile

from fixswap.calibration import recommend
from fixswap.zram_evidence import (
    SCHEMA,
    assess_swap_evidence,
    read_cgroup_swap_events,
    read_psi,
    read_swap_devices,
)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _seed_host(
    root: Path,
    *,
    disk_used_kib: int = 0,
    zram_used_kib: int = 145844,
    zram_size_kib: int = 16777212,
    mem_psi_some_avg10: float = 0.6,
    ancestor_high_events: int = 0,
) -> tuple[Path, Path, Path, str]:
    proc = root / "proc"
    sys_block = root / "sys_block"
    cg_root = root / "cgroup"
    _write(
        proc / "swaps",
        "Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority\n"
        f"/swap.img\t\t\t\tfile\t\t8388604\t\t{disk_used_kib}\t\t-2\n"
        "/swapfile\t\t\t\tfile\t\t33554428\t\t0\t\t-3\n"
        f"/dev/zram0\t\t\t\tpartition\t{zram_size_kib}\t{zram_used_kib}\t\t100\n",
    )
    _write(proc / "pressure" / "cpu", "some avg10=45.00 avg60=50.00 avg300=40.00 total=100000\n")
    _write(
        proc / "pressure" / "memory",
        f"some avg10={mem_psi_some_avg10:.2f} avg60=0.20 avg300=0.05 total=20000\nfull avg10=0.10 avg60=0.02 avg300=0.00 total=10000\n",
    )
    _write(proc / "pressure" / "io", "some avg10=3.50 avg60=4.00 avg300=5.00 total=50000\n")
    zram0 = sys_block / "zram0"
    _write(zram0 / "disksize", f"{zram_size_kib * 1024}\n")
    _write(zram0 / "comp_algorithm", "lzo-rle lzo [lz4] zstd\n")
    _write(zram0 / "mm_stat", "147353600 71500367 74895360 0 99459072 0 9003 6801 6836\n")

    slice_dir = cg_root / "user.slice/user-1000.slice/background-agents.slice"
    svc_dir = slice_dir / "uritime-d1-2b.service"
    _write(slice_dir / "memory.events", f"low 0\nhigh {ancestor_high_events}\nmax 0\noom 0\noom_kill 0\n")
    _write(svc_dir / "memory.current", "2077507584\n")
    _write(svc_dir / "memory.swap.current", "0\n")
    _write(svc_dir / "memory.swap.max", "max\n")
    _write(svc_dir / "memory.events", "low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\n")
    return proc, sys_block, cg_root, "user.slice/user-1000.slice/background-agents.slice/uritime-d1-2b.service"


class ZramEvidenceTests(unittest.TestCase):
    def test_reads_devices_priority_zram_mm_stat_psi_and_cgroups(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, sys_block, cg_root, rel = _seed_host(Path(tmp), ancestor_high_events=499)
            swap = read_swap_devices(proc=proc, sys_block=sys_block)
            self.assertEqual(swap["status"], "observed")
            self.assertEqual(swap["disk_swap_used_bytes"], 0)
            self.assertEqual(swap["zram_used_bytes"], 145844 * 1024)
            self.assertEqual(swap["devices"][2]["priority"], 100)
            self.assertEqual(swap["zram"][0]["orig_data_bytes"], 147353600)
            self.assertEqual(swap["zram"][0]["compr_data_bytes"], 71500367)
            self.assertEqual(swap["zram"][0]["mem_used_total_bytes"], 74895360)
            self.assertAlmostEqual(swap["zram"][0]["compression_ratio"], 2.061, places=3)

            psi = read_psi(proc=proc)
            self.assertEqual(psi["status"], "observed")
            self.assertAlmostEqual(psi["memory"]["some"]["avg10"], 0.6, places=2)

            cg = read_cgroup_swap_events(rel, cgroup_root=cg_root)
            self.assertEqual(cg["status"], "observed")
            self.assertEqual(cg["ancestor_high_events"], 499)
            self.assertEqual(cg["memory_swap_current_bytes"], 0)

    def test_zram_denominator_growth_without_occupancy_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1, b1, c1, _ = _seed_host(root / "before", disk_used_kib=0, zram_used_kib=145844, zram_size_kib=16777212)
            p2, b2, c2, _ = _seed_host(root / "after", disk_used_kib=0, zram_used_kib=145844, zram_size_kib=33554424)
            prev = read_swap_devices(proc=p1, sys_block=b1)
            report = assess_swap_evidence(
                proc=p2,
                sys_block=b2,
                cgroup_root=c2,
                prev_swap_summary=prev,
            )
            self.assertEqual(report["schema"], SCHEMA)
            self.assertLess(report["swap"]["used_pct"], prev["used_pct"])
            self.assertEqual(report["swap"]["total_swap_used_bytes"], prev["total_swap_used_bytes"])
            self.assertIn("ZRAM_DENOMINATOR_GROWTH_ONLY", report["signals"])
            self.assertIn("ZRAM_ONLY_OCCUPANCY", report["signals"])
            self.assertNotIn("DISK_SWAP_ACTIVE", report["signals"])

    def test_active_disk_swap_and_active_swap_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, sys_block, cg_root, rel = _seed_host(
                Path(tmp),
                disk_used_kib=8192,
                mem_psi_some_avg10=6.5,
                ancestor_high_events=12,
            )
            report = assess_swap_evidence(
                proc=proc,
                sys_block=sys_block,
                cgroup_root=cg_root,
                cgroups=[rel],
                kernel_swap_out_mib_s=1.5,
            )
            self.assertEqual(report["status"], "observed")
            self.assertIn("DISK_SWAP_ACTIVE", report["signals"])
            self.assertIn("ACTIVE_SWAP_OUT", report["signals"])
            self.assertIn("MEMORY_PSI_PRESSURE", report["signals"])
            self.assertIn("CGROUP_MEMORY_HIGH_EVENTS", report["signals"])
            self.assertFalse(report["swapoff_allowed"])
            self.assertFalse(report["forced_reclaim_allowed"])
            self.assertFalse(report["execution_authority"])

    def test_calibration_recover_and_defer_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, sys_block, cg_root, _ = _seed_host(Path(tmp))
            base = dict(ram=55, mempsi=0, iopsi=0, cpupsi=10, swap=53, oom=0)
            recover = recommend([base, base], dict(mode="recover", swap_out_mib_s=0))
            defer = recommend([base, dict(base, iopsi=1)], dict(mode="recover", swap_out_mib_s=0))

            r_rec = assess_swap_evidence(proc=proc, sys_block=sys_block, cgroup_root=cg_root, calibration_result=recover)
            r_def = assess_swap_evidence(proc=proc, sys_block=sys_block, cgroup_root=cg_root, calibration_result=defer)
            self.assertEqual(r_rec["calibration_mode"], "recover")
            self.assertIn("CALIBRATION_RECOVER", r_rec["signals"])
            self.assertEqual(r_def["calibration_mode"], "defer")
            self.assertIn("CALIBRATION_DEFER", r_def["signals"])
            self.assertFalse(r_rec["swapoff_allowed"])
            self.assertFalse(r_def["forced_reclaim_allowed"])

    def test_missing_sensors_and_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = assess_swap_evidence(
                proc=root / "no_proc",
                sys_block=root / "no_sys",
                cgroup_root=root / "no_cg",
                cgroups=["system.slice/missing.service"],
            )
            self.assertEqual(report["status"], "unknown")
            with self.assertRaises(ValueError):
                read_cgroup_swap_events("../escape", cgroup_root=root)


if __name__ == "__main__":
    unittest.main()
