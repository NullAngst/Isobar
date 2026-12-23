"""The script that puts the release tag's version into a build."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = "packaging/stamp_version.sh"
FILES = ("isobar/__init__.py", "Server/relay/isobar_relay/__init__.py")


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "needs bash")
class StampVersion(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="isobar stamp "))  # a space, as in a home folder
        self.addCleanup(shutil.rmtree, self.root)
        for name in (SCRIPT, *FILES):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / name, self.root / name)

    def stamp(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
        return subprocess.run(["bash", str(self.root / SCRIPT), *args], capture_output=True, text=True, env=env, check=False)

    def versions(self):
        found = []
        for name in FILES:
            scope = {}
            exec((self.root / name).read_text(encoding="utf-8"), scope)
            found.append(scope["__version__"])
        return found

    def test_both_files_get_the_tag(self):
        for tag, version in (("v2.1.0", "2.1.0"), ("V10.0.3", "10.0.3"), ("v2.1.0-dev", "2.1.0-dev")):
            with self.subTest(tag):
                done = self.stamp(tag)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.versions(), [version, version])

    def test_only_the_version_line_changes(self):
        before = [(self.root / name).read_text(encoding="utf-8").splitlines() for name in FILES]
        self.stamp("v7.8.9")
        for name, old in zip(FILES, before):
            new = (self.root / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual([a for a, b in zip(old, new) if a != b], [a for a in old if a.startswith("__version__")])
            self.assertEqual(len(old), len(new))

    def test_windows_line_endings_survive(self):
        path = self.root / FILES[0]
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.stamp("v7.8.9").returncode, 0)
        self.assertIn(b'__version__ = "7.8.9"\r\n', path.read_bytes())

    def test_anything_else_is_refused_and_nothing_changes(self):
        before = self.versions()
        for tag in ("", "main", "v2.1", "v2.1.0.1", "v2.100.0", "2.1.0-beta", "v2.1.0\nx", 'v2.1.0"; x', "v2.1.0/../x"):
            with self.subTest(tag):
                done = self.stamp(tag)
                self.assertNotEqual(done.returncode, 0)
                self.assertTrue(done.stderr.strip())
                self.assertEqual(self.versions(), before)


if __name__ == "__main__":
    unittest.main()
