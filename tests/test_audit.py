"""AT12: the auditor works from public.json alone and catches tampering; CLI exit codes; replay."""
import copy
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from star_toy.audit import audit_record
from star_toy.cli import main
from star_toy.election import run_election
from star_toy.fixture import load_fixture
from star_toy.record import canonical, write_json

ROOT = Path(__file__).resolve().parent.parent


def record(name):
    return run_election(load_fixture(ROOT / "scenarios" / name)).record


def cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = main(list(args))
    return code, out.getvalue()


class Tampering(unittest.TestCase):
    def assertInconsistent(self, rec):
        audit = audit_record(json.loads(canonical(rec)))
        self.assertEqual(audit["overall"], "INCONSISTENT", [c for c in audit["checks"] if c["status"] == "FAIL"][:1])
        return audit

    def test_clean_records(self):
        for name, want in (("S2.toml", "CONSISTENT"), ("S1.toml", "CONSISTENT"), ("S5.toml", "CONSISTENT_WITH_FINDINGS"),
                           ("S9.toml", "CONSISTENT"), ("S10c.toml", "CONSISTENT"), ("S2-EG.toml", "CONSISTENT")):
            audit = audit_record(record(name))
            self.assertEqual(audit["overall"], want, name)
            self.assertTrue(any(c["status"] == "NOT_VERIFIED" for c in audit["checks"]))

    def test_alter_ciphertext(self):
        rec = record("S2.toml")
        rec["ballots"][0]["pairs"][0][1] = rec["ballots"][0]["pairs"][0][1] * 4 % 2039
        self.assertInconsistent(rec)

    def test_remove_counted_row(self):
        rec = record("S2.toml")
        del rec["ballots"][2]
        self.assertInconsistent(rec)

    def test_change_product(self):
        rec = record("S2.toml")
        rec["aggregates"][7][0] = rec["aggregates"][7][0] * 4 % 2039  # an unopened column
        audit = self.assertInconsistent(rec)
        self.assertTrue(any(c["id"] == "A05" and c["status"] == "FAIL" for c in audit["checks"]))

    def test_omit_contribution(self):
        rec = record("S2.toml")
        rec["openings"][0]["shares"].pop()
        self.assertInconsistent(rec)

    def test_change_winner(self):
        rec = record("S2.toml")
        rec["result"]["winner"] = "A"
        self.assertInconsistent(rec)

    def test_forbidden_field(self):
        rec = record("S2.toml")
        rec["ballots"][0]["label"] = "v1"
        audit = self.assertInconsistent(rec)
        self.assertTrue(any("Private fields" in c["explanation"] for c in audit["checks"]))

    def test_remove_disclosure(self):
        rec = record("S5.toml")
        del rec["ballots"][0]["reveal"]
        self.assertInconsistent(rec)

    def test_extra_individual_opening_in_pairwise(self):
        """AT07: the arithmetic of the extra opening is right, the policy is not."""
        rec = record("S2.toml")
        A = rec["ballots"][0]["pairs"][0][0]
        shares = [pow(A, x, 2039) for x in (211, 457, 890)]
        rec["openings"].append({"target": 1, "slot": "A", "reason": "runoff", "shares": shares, "value": 3})
        audit = self.assertInconsistent(rec)
        self.assertTrue(any(c["id"] == "A06" and c["status"] == "FAIL" for c in audit["checks"]))

    def test_coherent_fabrication_still_not_verified(self):
        """An internally coherent record passes, but the unproved claims stay NOT_VERIFIED."""
        audit = audit_record(record("S6c.toml"))  # a flipped comparison changed the winner
        self.assertEqual(audit["overall"], "CONSISTENT")
        subjects = {c["subject"] for c in audit["checks"] if c["status"] == "NOT_VERIFIED"}
        self.assertIn("ballot validity", subjects)

    def test_garbage_never_crashes(self):
        for junk in (None, [], {"manifest": 3}, {"manifest": {}, "ballots": 1, "aggregates": [], "openings": [],
                                                 "result": {}, "manifest_hash": ""}):
            self.assertEqual(audit_record(junk)["overall"], "INCONSISTENT")


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_run_then_audit_without_fixture(self):
        code, _ = cli("run", str(ROOT / "scenarios" / "S2.toml"), "--out", str(self.tmp / "S2"), "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual((self.tmp / "S2" / "public.json").read_bytes(), (ROOT / "expected" / "S2.public.json").read_bytes())
        self.assertTrue((self.tmp / "S2" / "private" / "lesson.txt").exists())
        self.assertFalse((self.tmp / "S2" / "private" / "private-trace.jsonl").exists())
        alone = self.tmp / "empty"
        alone.mkdir()
        shutil.copy(self.tmp / "S2" / "public.json", alone / "public.json")
        code, out = cli("audit", str(alone / "public.json"))
        self.assertEqual(code, 0)
        self.assertIn("Audit: CONSISTENT", out)

    def test_show_secrets_writes_private_trace(self):
        cli("run", str(ROOT / "scenarios" / "S2.toml"), "--out", str(self.tmp / "S2"), "--quiet", "--show-secrets")
        lesson = (self.tmp / "S2" / "private" / "lesson.txt").read_text()
        self.assertTrue(lesson.startswith("SECRET • SYNTHETIC DATA"))
        self.assertTrue((self.tmp / "S2" / "private" / "private-trace.jsonl").exists())

    def test_exit_codes(self):
        bad = self.tmp / "bad.json"
        bad.write_text('{"a": 1.5}')
        self.assertEqual(cli("audit", str(bad))[0], 3)
        self.assertEqual(cli("audit", str(self.tmp / "missing.json"))[0], 2)
        broken = self.tmp / "broken.toml"
        broken.write_text("version = 1\nid = \n")
        self.assertEqual(cli("run", str(broken), "--out", str(self.tmp / "x"), "--quiet")[0], 2)
        code, _ = cli("run", str(ROOT / "scenarios" / "S2.toml"), "--out", str(self.tmp / "abs"), "--quiet",
                      "--absent", "T3")
        self.assertEqual(code, 2)  # TC-U11: a missing trustee blocks every opening
        self.assertFalse((self.tmp / "abs" / "public.json").exists())
        tampered = record("S2.toml")
        tampered["result"]["winner"] = "A"
        write_json(self.tmp / "t.json", tampered)
        self.assertEqual(cli("audit", str(self.tmp / "t.json"))[0], 3)
        self.assertEqual(cli("params", "check", "2039", "1019", "4")[0], 0)
        self.assertEqual(cli("params", "check", "23", "11", "5")[0], 2)

    def test_parameter_lesson(self):
        for p, q, g in [(2039, 1019, 4), (23, 11, 4), (59183, 127, 32616)]:
            with self.subTest(q=q):
                code, text = cli("params", "check", str(p), str(q), str(g))
                self.assertEqual(code, 0)
                rows = text.split("Max counted\n", 1)[1].splitlines()[:8]
                table = [row.split() for row in rows]
                expected = []
                for n in range(2, 6):
                    for mode, cost in [("scores", n), ("pairwise", n*n)]:
                        attempts = (q - 1) // cost
                        counted = min(attempts, (q - 1) // 5)
                        expected.append(list(map(str, [n, mode, cost, attempts, counted])))
                self.assertEqual(table, expected)
                self.assertIn("LESSONS.md#l-02", text)
                self.assertIn("LESSONS.md#l-10", text)
        _, text = cli("params", "check", "2039", "1019", "4")
        self.assertIn("1018 ÷ 9 gives 113 complete attempts", text)
        self.assertIn("203 × 5 = 1015  OK", text)
        self.assertIn("204 × 5 = 1020  WRAPS to 1", text)

    def test_missing_record_says_how_to_make_it(self):
        out, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
            code = main(["audit", str(self.tmp / "S5" / "public.json")])
        self.assertEqual(code, 2)
        self.assertIn(f"./star-toy run scenarios/S5.toml --out {self.tmp / 'S5'}", errors.getvalue())

    def test_never_overwrite_reference(self):
        code, _ = cli("run", str(ROOT / "scenarios" / "S2.toml"), "--out", str(ROOT / "expected"), "--quiet")
        self.assertEqual(code, 2)

    def test_run_all(self):
        code, out = cli("run", "--all", str(ROOT / "scenarios"), "--out", str(self.tmp / "all"), "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("test PASS"), len(list((ROOT / "scenarios").glob("*.toml"))))

    def test_replay(self):
        code, out = cli("replay", str(ROOT / "scenarios" / "S2.toml"), str(ROOT / "expected" / "S2.public.json"))
        self.assertEqual(code, 0)
        self.assertIn("reproducibility     PASS", out)
        code, out = cli("replay", str(ROOT / "scenarios" / "S3.toml"), str(ROOT / "expected" / "S2.public.json"))
        self.assertEqual(code, 1)  # fixture mismatch
        cli("run", str(ROOT / "scenarios" / "S6c.toml"), "--out", str(self.tmp / "S6c"), "--quiet")
        code, out = cli("replay", str(ROOT / "scenarios" / "S6c.toml"), str(self.tmp / "S6c" / "public.json"))
        self.assertEqual(code, 0)  # an intentionally faulty scenario replays exactly...
        self.assertIn("voter intent        FAIL", out)  # ...and the privileged replay sees the changed winner
        self.assertIn("ballot validity     FAIL", out)


if __name__ == "__main__":
    unittest.main()
