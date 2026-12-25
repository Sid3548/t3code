import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).with_name("fastscan.py")


def scan(*args):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


class FastScan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "root"
        self.other = Path(temp.name) / "other"
        for path, size in ((self.root / "a" / "deep" / "x.PY", 100), (self.root / "top.txt", 20),
                           (self.root / "skip" / "y.py", 7), (self.other / "z.py", 5000)):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"0" * size)

    def test_size_counts_every_file(self):
        self.assertIn("127B        3 files", scan("size", self.root).stdout)

    def test_find_filters(self):
        os.utime(self.root / "skip" / "y.py", (0, 0))
        out = scan("find", self.root, "--name", "*.py", "--newer", "2020-01-01").stdout
        self.assertIn("x.PY", out)
        self.assertNotIn("y.py", out)
        self.assertNotIn("skip", scan("find", self.root, "--exclude", "skip").stdout)

    def test_missing_folder_fails(self):
        self.assertEqual(scan("size", self.root / "nope").returncode, 1)

    @unittest.skipUnless(os.name == "nt", "junctions are Windows only")
    def test_junction_is_not_followed(self):
        subprocess.run(["cmd", "/c", "mklink", "/J", str(self.root / "link"), str(self.other)], check=True, capture_output=True)
        self.assertIn("127B        3 files", scan("size", self.root).stdout)


if __name__ == "__main__":
    unittest.main()
