"""Check the power dial against Python's integer arithmetic."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_he import CHROME

PAGE = Path(__file__).resolve().parents[1] / "explorer.html"


def exercise(page):
    cases = [(p, g, m, q, pow(g, m, p))
             for p, g, q in [(23, 4, 11), (23, 5, 22), (2039, 4, 1019), (59183, 32616, 127)]
             for m in [0, 5, q - 1, q, q + 1, 1015, 1020]]
    checks = """
    <script>
    const find = selector => document.querySelector(selector);
    function check(ok, label) {
      if (!ok) { document.body.dataset.failure = label; throw Error(label); }
    }
    check(find('#startup').hidden, 'startup');
    for (const button of document.querySelectorAll('[data-p]')) {
      button.click();
      check(!find('#err').textContent && find('#dial circle'), button.textContent);
    }
    find('#t-power').click();
    function setInput(id, value) {
      find(id).value = value;
      find(id).dispatchEvent(new Event('input', {bubbles:true}));
    }
    for (const [p,g,m,q,v] of CASES) {
      setInput('#prime',p);
      setInput('#base',g);
      setInput('#exponent',m);
      check(+find('#order').textContent===q && +find('.big').textContent===v, [p,g,m]);
      find('[data-power=turn]').click();
      check(+find('#exponent').value===m+q && +find('.big').textContent===v, 'turn');
    }
    setInput('#prime',21);
    check(find('#err').textContent.includes('divisible') && !find('#dial circle'), 'composite');
    find('[data-p="0"]').click();
    find('#dial').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}));
    check(+find('.big').textContent===2,'keyboard');
    check(getComputedStyle(find('#f-common')).display==='none','hidden inputs');
    document.body.dataset.passed='yes';
    </script>
    """.replace("CASES", json.dumps(cases))
    with tempfile.TemporaryDirectory() as folder:
        test = Path(folder) / "dial.html"
        test.write_text(page.replace("</html>", checks + "</html>"))
        run = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-first-run",
                              "--user-data-dir=" + folder, "--dump-dom", test.as_uri() + "#powers"],
                             capture_output=True, text=True, timeout=30)
        return run.stdout.partition("<body")[2][:140], run.stderr[-300:]


@unittest.skipUnless(Path(CHROME).is_file(), "requires a local Chromium browser")
class ExplorerTests(unittest.TestCase):
    def test_explorer(self):
        body, log = exercise(PAGE.read_text())
        self.assertIn('data-passed="yes"', body, log + body)
