"""Exercise the browser course and compare encrypted results to plaintext STAR."""
import json
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from star_toy.election import plain_star
from tests.test_he import CHROME

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(Path(CHROME).is_file(), "requires a local Chromium browser")
class CourseTests(unittest.TestCase):
    def test_course(self):
        rng = random.Random(41)
        trials = []
        for n in (3, 4):
            for _ in range(50):
                rows = [[rng.randrange(6) for _ in range(n)] for _ in range(3)]
                totals, result = plain_star(rows, n)
                trials.append([rows, totals, result["winner"], result["runoff"]])
        checks = """
        addEventListener('load', () => {
          function check(ok, name) { if(!ok) throw Error(name); }
          function visit(i){ history.replaceState(null,'','#'+i); render(); }
          try {
            visit("basics");
            check(el("page").querySelectorAll("a[href*='mathsisfun.com']").length===6,"math guide");
            visit("course");
            check(el("page").querySelectorAll("section a").length===13,"course map");
            for(const [rows,totals,winner,runoff] of TRIALS){
              const r=election(rows);
              check(JSON.stringify(r.totals)===JSON.stringify(totals) && r.winner===winner &&
                    JSON.stringify(r.runoff??null)===JSON.stringify(runoff),JSON.stringify(rows));
            }
            for(let a=0;a<6;a++)for(let b=0;b<6;b++){
              const c=combine([encodePair(a,5,tiny),encodePair(b,7,tiny)],23);
              check(opening(c,tiny,10).total===a+b,'hidden sum');
            }
            for(const [i,l] of lessons.entries()){
              visit(i);
              const buttons=document.querySelectorAll('.answers button');
              check(buttons.length>0 && Number.isInteger(l[7]),"lesson "+i+" "+buttons.length+" "+l[7]+" "+location.hash);
              buttons[(l[7]+1)%buttons.length].click();
              check(!done.has(i),'premature completion '+i);
              buttons[l[7]].click();
              check(done.has(i),'missing completion '+i);
              if(i===0){
                check(el('reset').hidden,'reset before start');
                el('seal').click();el('combine').click();el('open').click();
                check(el('result').textContent.includes('recovered 5'),'first sum');
                el('reset').click();check(!el('inputs').hidden,'reset');
              }
              if(i===2){
                const before=el('result').textContent;
                el('nonce').click();
                check(el('result').textContent!==before,'nonce');
              }
              if(i===3){
                el('open').click();check(el('opened').textContent.includes('sum 5'),'unmask');
              }
              if(i===8){
                for(let k=0;k<3;k++)el('t'+k).click();
                check(el('result').textContent.includes('Total 10'),'shares');
                el('t1').click();check(!el('result').textContent.includes('Total 10'),'absent');
              }
              if(i===9){
                ['Cello','Bob','Strawberry','A'].forEach((name,k)=>{
                  ballot(k);el('count').click();
                  check(el('result').textContent.includes(name+' wins'),name);
                  const input=document.querySelector('.rating');
                  input.value=0;input.dispatchEvent(new Event('input',{bubbles:true}));
                  check(!el('result').textContent,'stale winner');
                });
              }
              if(i===11)check(el('lab').textContent.includes('B 2, A 1'),'fault');
              check(document.documentElement.scrollWidth<=innerWidth,'overflow '+i);
            }
            check(JSON.parse(localStorage.getItem(key)).done.length===13,'saved progress');
            el('terms').click();check(el('dictionary').open,'glossary');
            el('dictionary').close();
            document.body.dataset.status='passed';
          } catch(e) {document.body.dataset.status=e.message;}
        });
        """.replace("TRIALS", json.dumps(trials))
        with tempfile.TemporaryDirectory() as folder:
            for asset in ['course-math.js', 'learn.js', 'learn.css']:
                shutil.copy(ROOT / asset, folder)
            path = Path(folder) / "learn.html"
            path.write_text((ROOT / path.name).read_text().replace(
                "</body>", "<script>" + checks + "</script></body>"))
            run = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-first-run",
                                  "--user-data-dir=" + folder, "--window-size=390,844",
                                  "--dump-dom", path.as_uri()], capture_output=True,
                                 text=True, timeout=35, check=True)
            body = run.stdout.partition("<body")[2][:180]
            self.assertIn('data-status="passed"', body, run.stderr[-300:] + body)
