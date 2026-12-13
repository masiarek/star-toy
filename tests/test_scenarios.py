"""AT04, AT06-AT11: every scenario, the byte-exact references, determinism, faults and leaks."""
import copy
import json
import tomllib
import unittest
from itertools import product as all_pairs
from pathlib import Path

from star_toy.election import comparisons, run_election
from star_toy.fixture import load_fixture, slot_names, validate
from star_toy.record import canonical

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = sorted((ROOT / "scenarios").glob("*.toml"))


def run_file(name):
    return run_election(load_fixture(ROOT / "scenarios" / name))


def doc(name):
    return tomllib.loads((ROOT / "scenarios" / name).read_text(encoding="utf-8"))


class EveryScenario(unittest.TestCase):
    """AT06, AT08, AT09: the expect table of every fixture holds."""

    def test_all(self):
        self.assertGreaterEqual(len(SCENARIOS), 14)
        for path in SCENARIOS:
            with self.subTest(path.name):
                run = run_election(load_fixture(path))
                bad = [e for e in run.expectations if not e["ok"]]
                self.assertEqual(bad, [])
                self.assertEqual(run.exit_code, 0)


class References(unittest.TestCase):
    """AT11: byte-exact public records and determinism."""

    def test_s2_bytes(self):
        expected = (ROOT / "expected" / "S2.public.json").read_bytes()
        self.assertEqual((canonical(run_file("S2.toml").record) + "\n").encode(), expected)

    def test_s2_receipts(self):
        codes = [b["code"] for b in run_file("S2.toml").record["ballots"]]
        self.assertEqual(codes, ["D7FC-F762-1D72-41E8", "8B68-104F-CAA7-8AF4", "F283-D547-B491-05F4"])

    def test_s2_eg_checkpoints(self):
        rec = run_file("S2-EG.toml").record
        self.assertEqual((ROOT / "expected" / "S2-EG.public.json").read_text(), canonical(rec) + "\n")
        self.assertEqual(rec["manifest"]["joint_h"], 16191)
        self.assertEqual(rec["ballots"][0]["pairs"][0], [9104, 6461])
        self.assertEqual([b["code"] for b in rec["ballots"]],
                         ["889B-0319-A706-F30D", "A862-688D-F7E5-FE03", "9350-E37D-AD55-8AE1"])
        table = {o["slot"]: (rec["aggregates"][rec["manifest"]["slots"].index(o["slot"])], o["shares"], o["value"])
                 for o in rec["openings"]}
        self.assertEqual(table["A"], ([58278, 14233], [24677, 14953, 49281], 3))
        self.assertEqual(table["C>A"], ([24529, 14953], [53680, 21029, 45553], 2))

    def test_deterministic(self):
        a, b = run_file("S5.toml"), run_file("S5.toml")
        self.assertEqual(canonical(a.record), canonical(b.record))
        self.assertEqual(a.trace.render("full", True), b.trace.render("full", True))
        self.assertEqual(a.trace.jsonl(), b.trace.jsonl())
        self.assertEqual(canonical(a.audit), canonical(b.audit))

    def test_wrong_winner_assertion_exits_1(self):
        d = doc("S2.toml")
        d["expect"]["winner"] = "A"
        run = run_election(validate(d, str(ROOT / "scenarios" / "S2.toml")))
        self.assertEqual(run.exit_code, 1)
        same = run_file("S2.toml")
        self.assertEqual(canonical(run.record), canonical(same.record))
        # Expectations belong to the harness: the lesson the learner reads does not change.
        self.assertEqual(run.trace.render("full", True), same.trace.render("full", True))

    def test_predict_stage_gives_nothing_away(self):
        """Codex review 1: the ballots come first, then the question, and no answer before stage 10."""
        for name in ("S2.toml", "S3.toml", "S9.toml"):
            lesson = run_file(name).trace.render("full", True)
            predict = lesson[lesson.index("== 01 Predict"):lesson.index("== 02 Configure")]
            for word in ("winner", "Expected", "DECIDED", "totals", "Plain count"):
                self.assertNotIn(word, predict, (name, word))
            self.assertNotRegex(predict, r"\b[A-E] wins|finalists [A-E]")
            self.assertLess(predict.index("intends"), predict.index("Predict before you read on"))


class Slots(unittest.TestCase):
    """AT04."""

    def test_36_score_pairs(self):
        for x, y in all_pairs(range(6), repeat=2):
            self.assertEqual(comparisons([x, y]), [int(x > y), int(y > x)])

    def test_slot_counts(self):
        for n, want in ((2, 4), (3, 9), (4, 16), (5, 25)):
            self.assertEqual(len(slot_names("ABCDE"[:n], "pairwise")), want)

    def test_one_nonce_changes_one_lock(self):
        base = run_file("S2.toml").record
        d = doc("S2.toml")
        d["ballots"][1]["nonces"][4] = 900  # a spare nonce for v2's B>A slot
        rec = run_election(validate(d)).record
        for k in range(9):
            same = rec["ballots"][1]["pairs"][k] == base["ballots"][1]["pairs"][k]
            self.assertEqual(same, k != 4)
        self.assertNotEqual(rec["ballots"][1]["hash"], base["ballots"][1]["hash"])
        self.assertEqual(rec["ballots"][0], base["ballots"][0])
        self.assertNotEqual(rec["aggregates"][4], base["aggregates"][4])
        self.assertEqual(rec["result"], base["result"])


class Modes(unittest.TestCase):
    """AT07: scores mode opens ballots, pairwise mode never does."""

    def test_s1_against_s2(self):
        s1, s2 = run_file("S1.toml").record, run_file("S2.toml").record
        self.assertEqual(s1["result"]["opened"], [3, 0, 3])
        self.assertEqual(s2["result"]["opened"], [3, 2, 0])
        self.assertTrue(all(o["target"] == 0 for o in s2["openings"]))
        self.assertIn("SECRECY BROKEN", run_file("S1.toml").trace.render("summary", False))


class Faults(unittest.TestCase):
    """AT08, AT09."""

    def test_s5_counts(self):
        run = run_file("S5.toml")
        self.assertEqual(run.counts, {"counted": 3, "challenged": 3, "rejected": 0, "public_findings": 1,
                                      "private_failures": 2})
        c2 = run.attempts[3].challenge_result
        self.assertTrue(c2["reencryption_ok"])
        self.assertFalse(c2["intent_ok"])  # valid disclosure, wrong intent: only the voter can tell
        c3 = run.attempts[4].challenge_result
        self.assertFalse(c3["reencryption_ok"])  # false disclosure: anyone can tell
        self.assertEqual(c3["first_bad_slot"], "A")

    def test_s6a_no_invented_counts(self):
        rec = run_file("S6a.toml").record
        self.assertEqual(rec["result"]["runoff"], [1, None, None])
        self.assertIsNone(rec["result"]["winner"])
        lesson = run_file("S6a.toml").trace.render("summary", True)
        self.assertIn("decodes to 50", lesson)

    def test_score_fault_variant(self):
        d = doc("S2.toml")
        d["ballots"][0]["cheat"] = "score:A:50"
        del d["expect"]
        run = run_election(validate(d))
        self.assertEqual(run.record["result"]["outcome"], "INVALID_TALLY")
        self.assertEqual(run.record["result"]["totals"], [None, 1, 9])
        self.assertEqual(run.record["result"]["opened"], [3, 0, 0])  # stop after the score stage
        self.assertEqual(run.audit["overall"], "INCONSISTENT")
        self.assertEqual(run.exit_code, 3)
        d["rule_check"] = True
        run = run_election(validate(d))
        self.assertEqual(run.record["ballots"][0]["state"], "REJECTED")
        self.assertEqual(run.record["result"]["totals"], [0, 0, 6])

    def test_rule_check_rejects_s6c_flip(self):
        d = doc("S6c.toml")
        d["rule_check"] = True
        del d["expect"]
        rec = run_election(validate(d)).record
        self.assertEqual(rec["ballots"][0]["state"], "REJECTED")

    def test_validly_encoded_swap_passes_rule_check(self):
        d = doc("S2.toml")
        d["ballots"][2]["cheat"] = "swap:A:C"
        d["rule_check"] = True
        del d["expect"]
        rec = run_election(validate(d)).record
        self.assertEqual(rec["ballots"][2]["state"], "COUNTED")
        self.assertEqual(rec["result"]["totals"], [8, 1, 4])


class NoLeaks(unittest.TestCase):
    """AT10: no private fields in public outputs; shortcuts at their point of use and in the audit."""

    def test_public_record(self):
        for name in ("S2.toml", "S5.toml", "S6b.toml"):
            run = run_file(name)
            text = canonical(run.record)
            for word in ('"x"', '"label"', '"cheat"', '"scores"', '"expect"', '"lesson"', "swap", '"v1"', '"c3"'):
                self.assertNotIn(word, text, (name, word))
            self.assertEqual(text.count('"nonces"'), run.counts["challenged"])

    def test_shortcuts_everywhere(self):
        run = run_file("S2.toml")
        lesson = run.trace.render("steps", False)
        for sid in ("L-01", "L-02", "L-04", "L-05", "L-06", "L-07", "L-08", "L-10", "L-11", "L-12", "L-13", "L-15"):
            self.assertIn(sid + " •", lesson)
        ids = [item["id"] for item in run.audit["limitations"]]
        self.assertIn("L-15", ids)
        self.assertNotIn("L-14", ids)
        self.assertIn("L-16", [i["id"] for i in run_file("S2-EG.toml").audit["limitations"]])
        events = [json.loads(line) for line in run.trace.jsonl().splitlines()]
        sc = [e for e in events if e["operation"] == "shortcut"]
        self.assertTrue(all(e["normal_practice"] and e["consequence"] for e in sc))

    def test_redaction(self):
        hidden = run_file("S2.toml").trace.render("full", False)
        self.assertNotIn("private x = 211", hidden)
        self.assertNotIn("m = 3, r = 101", hidden)
        shown = run_file("S2.toml").trace.render("full", True)
        self.assertIn("private x = 211", shown)
        self.assertIn("m = 3, r = 101", shown)


if __name__ == "__main__":
    unittest.main()
