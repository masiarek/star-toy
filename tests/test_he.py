"""Exercise the offline lesson in a local Chromium browser when available."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CHROME = (shutil.which("google-chrome") or shutil.which("chromium") or
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


@unittest.skipUnless(Path(CHROME).is_file(), "requires a local Chromium browser")
class LessonTests(unittest.TestCase):
    def test_browser_lesson(self):
        page = (Path(__file__).resolve().parents[1] / "he.html").read_text()
        checks = """
        <script>
        function check(ok) { if (!ok) throw Error("lesson check failed"); }
        check(el('product').textContent.endsWith('= (4, 9)'));
        for (let a=0; a<=5; a++) for (let b=0; b<=5; b++) {
          el('left').value=a;
          el('right').value=b;
          el('right').dispatchEvent(new Event('input'));
          for (let i=0; i<8; i++) {
            check(el('answer').hidden);
            const pair = el('product').textContent;
            el('openTotal').click();
            check(!el('answer').hidden);
            check(el('result').querySelector('mark').textContent === 'Total = '+(a+b));
            el('change').click();
            check(el('product').textContent !== pair);
          }
        }
        el('reset').click();
        check(el('product').textContent.endsWith('= (4, 9)'));
        document.body.dataset.test = 'passed';
        </script>
        """
        with tempfile.TemporaryDirectory() as folder:
            test = Path(folder) / "lesson.html"
            test.write_text(page.replace("</html>", checks + "</html>"))
            run = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-first-run",
                                  "--user-data-dir=" + folder, "--dump-dom", test.as_uri()],
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('data-test="passed"', run.stdout)
