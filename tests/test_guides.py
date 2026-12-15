"""Exercise the three interactive companion guides in a clean browser."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_he import CHROME

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(Path(CHROME).is_file(), "requires a local Chromium browser")
class GuideTests(unittest.TestCase):
    def test_companion_guides(self):
        examples = {
            "stepping-stones": """
                document.querySelector('[data-v="18,1,23"]').click();
                check(get('o5').textContent==='9','inverse');
                document.querySelector('[data-v="4,12,23"]').click();
                check(get('o7').textContent==='5','log');
                const mark=document.querySelector('.mark');
                mark.click();
                check(mark.getAttribute('aria-pressed')==='true','progress');
            """,
            "capacity-limits": """
                const capacity=()=>get('ctab').rows[5].cells[1].textContent;
                check(capacity()==='113','default');
                change('cc',13); check(capacity()==='100','challenge');
                change('cc',114); check(get('cnote').textContent.includes('enough'),'overspent');
                change('cc',0); change('cm','scores'); check(capacity()==='203','scores');
                change('tot',11); check(get('ringout').textContent.includes('total 0'),'wrap');
            """,
            "star-tutorial": """
                check(get('bt').querySelectorAll('select').length===12,'ballot grid');
                check(get('res').textContent.includes('A wins'),'reversal');
                get('lie').click();
                check(!get('liemsg').hidden && get('devstat').textContent.includes('fails'),'fault');
                get('reset').click();
                check(get('liemsg').hidden && !get('lie').checked,'reset');
            """,
        }
        with tempfile.TemporaryDirectory() as folder:
            for name, code in examples.items():
                with self.subTest(page=name):
                    page = (ROOT / (name + ".html")).read_text()
                    script = """<script>
                    (()=>{
                      const get=id=>document.getElementById(id);
                      const change=(id,v)=>{get(id).value=v;get(id).dispatchEvent(new Event('input'));};
                      const check=(ok,step)=>{if(!ok)throw Error(step)};
                      try {
                    """ + code + """
                        document.body.dataset.check='passed';
                      } catch(e) {document.body.dataset.check=e.message}
                    })();
                    </script>"""
                    path = Path(folder) / (name + ".html")
                    path.write_text(page.replace("</body>", script + "</body>"))
                    result = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-first-run",
                                             "--user-data-dir=" + folder, "--dump-dom", path.as_uri()],
                                            capture_output=True, text=True, timeout=35, check=True)
                    self.assertIn('data-check="passed"', result.stdout.partition("<body")[2][:180])
