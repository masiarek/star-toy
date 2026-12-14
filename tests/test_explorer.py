"""Check the power dial against Python's integer arithmetic."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_he import CHROME

PAGE = Path(__file__).resolve().parents[1] / "explorer.html"


def exercise(page, fragment="#powers"):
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
    if(location.hash==='#bulletin'){
      check(!find('#f-he').hidden && +find('.big').textContent===11,'bulletin deep link');
      for(const p of [47,23,467]){
        setInput('#hp',p);
        const q=(p-1)/2;
        for(const key of [1,3,q-1]){
          setInput('#sk',key);
          for(const values of [[2,5,4],[0,0,0],[q-1,q-1,q-1]]){
            values.forEach((v,i)=>setInput('[data-r="'+i+'"]',v));
            const product=()=>find('tr.sum .mono').textContent;
            const before=product();
            const expected=values.reduce((a,b)=>a+b)%q;
            for(const action of ['shuffle','nonce']){
              find('[data-he="'+action+'"]').click();
              check(+find('.big').textContent===expected, [p,key,values,action]);
              if(action==='shuffle')check(product()===before,'product order');
            }
          }
        }
      }
      setInput('#sk',0);
      check(find('#err').textContent && !find('#dial circle'),'invalid key');
    }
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
                              "--user-data-dir=" + folder, "--dump-dom", test.as_uri() + fragment],
                             capture_output=True, text=True, timeout=30)
        return run.stdout.partition("<body")[2][:140], run.stderr[-300:]


@unittest.skipUnless(Path(CHROME).is_file(), "requires a local Chromium browser")
class ExplorerTests(unittest.TestCase):
    def test_explorer(self):
        body, log = exercise(PAGE.read_text())
        self.assertIn('data-passed="yes"', body, log + body)

    def test_bulletin(self):
        body, log = exercise(PAGE.read_text(), "#bulletin")
        self.assertIn('data-passed="yes"', body, log + body)
