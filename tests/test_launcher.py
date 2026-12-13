"""First run on an old interpreter: ./star-toy finds a newer Python, or explains in one line."""
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD = next(filter(None, (shutil.which(f"python3.{m}") for m in (9, 10))), None)


@unittest.skipUnless(OLD, "no Python 3.9 or 3.10 on this machine")
class OldPython(unittest.TestCase):
    def run_with(self, path_env, *args):
        env = {k: v for k, v in os.environ.items() if k != "STAR_TOY_REEXEC"}
        env["PATH"] = path_env
        return subprocess.run([OLD, str(ROOT / "star-toy"), *args], capture_output=True, text=True, env=env,
                              cwd=ROOT, timeout=60)

    def test_one_line_remedy(self):
        done = self.run_with("", "demo")  # no newer Python to switch to
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout, "")
        lines = done.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, done.stderr)
        self.assertIn("needs Python 3.11 or newer", lines[0])

    def test_switches_to_a_newer_python(self):
        here = str(Path(sys.executable).parent)
        done = self.run_with(os.pathsep.join([here, os.environ.get("PATH", "")]), "demo", "--trace", "summary")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("S2: counted 3, DECIDED, winner C", done.stdout)


if __name__ == "__main__":
    unittest.main()
