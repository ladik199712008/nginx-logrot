import gzip
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from logrot.model import LogFile, RotationPolicy
from logrot.rotate import compress, discover, plan_rotation, prune, run, timestamp


class PolicyTest(unittest.TestCase):
    def test_rejects_zero_max_bytes(self):
        with self.assertRaises(ValueError):
            RotationPolicy(max_bytes=0)

    def test_rejects_negative_keep(self):
        with self.assertRaises(ValueError):
            RotationPolicy(keep=-1)


class PlanTest(unittest.TestCase):
    def test_splits_targets_and_skips(self):
        policy = RotationPolicy(max_bytes=10, keep=3)
        files = [LogFile(Path("a.log"), 4), LogFile(Path("b.log"), 12)]
        plan = plan_rotation(files, policy)
        self.assertEqual([item.name for item in plan.targets], ["b.log"])
        self.assertEqual([item.name for item in plan.skipped], ["a.log"])
        self.assertTrue(plan.should_rotate)

    def test_rotated_name_uses_stamp_and_suffix(self):
        item = LogFile(Path("access.log"), 1)
        expected = "access.log.20240101T000000Z.gz"
        self.assertEqual(item.rotated_name("20240101T000000Z", ".gz"), expected)


class TimestampTest(unittest.TestCase):
    def test_formats_utc(self):
        moment = datetime(2024, 5, 1, 12, 30, tzinfo=timezone.utc)
        self.assertEqual(timestamp(moment), "20240501T123000Z")


class RotateTest(unittest.TestCase):
    def test_compress_writes_gzip_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "access.log"
            source.write_text("line one\n")
            archive = compress(source)
            with gzip.open(archive, "rt") as handle:
                self.assertEqual(handle.read(), "line one\n")

    def test_run_rotates_oversized_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "access.log").write_text("x" * 32)
            policy = RotationPolicy(max_bytes=16, keep=1)
            report = run(root, policy, stamp="20240101T000000Z")
            self.assertEqual(report["rotated"], ["access.log.20240101T000000Z.gz"])
            self.assertEqual((root / "access.log").read_text(), "")
            self.assertEqual(report["pruned"], [])

    def test_dry_run_leaves_files_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "access.log").write_text("x" * 32)
            policy = RotationPolicy(max_bytes=16, keep=1)
            report = run(root, policy, dry_run=True)
            self.assertTrue(report["dry_run"])
            self.assertEqual(report["rotated"], ["access.log"])
            self.assertEqual((root / "access.log").read_text(), "x" * 32)


class DiscoveryTest(unittest.TestCase):
    def test_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(NotADirectoryError):
                discover(Path(tmp) / "missing")

    def test_only_matching_files_are_returned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "access.log").write_text("a")
            (root / "notes.txt").write_text("b")
            names = [item.name for item in discover(root)]
            self.assertEqual(names, ["access.log"])


class PruneTest(unittest.TestCase):
    def test_keeps_newest_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for stamp in ("20240101T000000Z", "20240102T000000Z", "20240103T000000Z"):
                (root / f"access.log.{stamp}.gz").write_bytes(b"")
            removed = prune(root, keep=2)
            self.assertEqual(len(removed), 1)
            self.assertFalse(removed[0].exists())
