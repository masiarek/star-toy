"""AT13: range proofs (R-PRF-01). TC-U17-19 use the numbers on the range-proof study page."""
import copy
import json
import tomllib
import unittest
from pathlib import Path

from star_toy import audit as auditor
from star_toy.audit import audit_record
from star_toy.election import run_election
from star_toy.fixture import FixtureError, load_fixture, validate
from star_toy.proofs import problem, prove, recompute
from star_toy.record import canonical, proof_challenge
from star_toy.report import public_text

ROOT = Path(__file__).resolve().parent.parent
EG = dict(p=59183, q=127, g=32616, h=16191)  # toy-eg group, K = 16191


def doc(name):
    return tomllib.loads((ROOT / "scenarios" / name).read_text(encoding="utf-8"))


def run(name, **changes):
    d = doc(name)
    d.update(changes)
    d.pop("expect", None)
    return run_election(validate(d, str(ROOT / "scenarios" / name)))


def statuses(audit, cid="A10"):
    return {c["subject"]: c["status"] for c in audit["checks"] if c["id"] == cid}


def fixed(c):
    return lambda _commitments: c


class StudyPage(unittest.TestCase):
    """TC-U17, TC-U18: the toy example and the exercises of the range-proof page."""

    def test_tc_u17_zero_or_one_proof(self):
        p, q, g, h = EG["p"], EG["q"], EG["g"], EG["h"]
        pair = (9104, 17792)  # Enc(1, 20)
        self.assertEqual(pair, (pow(g, 20, p), pow(h, 21, p)))
        proof, commitments, c = prove(pair, 1, 20, 1, us=[17, 88], cs=[30, None], challenge=fixed(77),
                                      p=p, q=q, g=g, h=h, base=h)
        self.assertEqual(commitments, [(53680, 55199), (14837, 16862)])
        self.assertEqual(proof, {"c": [30, 47], "v": [52, 37]})
        self.assertEqual(recompute(pair, proof, p, q, g, h, h), commitments)
        self.assertIsNone(problem(pair, 1, proof, fixed(77), p, q, g, h, h))
        self.assertIn("add up to 77", problem(pair, 1, proof, fixed(76), p, q, g, h, h))

    def test_tc_u18_simulation_and_contest_total(self):
        p, q, g, h = EG["p"], EG["q"], EG["g"], EG["h"]
        # Exercise 3: knowing c = 40 in advance, anyone can "prove" that (9104, 17792) encrypts 0.
        fake = {"c": [40], "v": [5]}
        self.assertEqual(recompute((9104, 17792), fake, p, q, g, h, h), [(57029, 51259)])
        self.assertIsNone(problem((9104, 17792), 0, fake, fixed(40), p, q, g, h, h))
        # The contest total of Enc(1, 20) and Enc(0, 33) is Enc(1, 53); its proof uses the summed nonce.
        total = (9104 * 6461 % p, 17792 * 23442 % p)
        self.assertEqual(total, (52225, 17463))
        self.assertEqual(total, (pow(g, 53, p), pow(h, 54, p)))
        proof, _, _ = prove(total, 1, 53, 1, us=[3, 4], cs=[5, None], challenge=fixed(99), p=p, q=q, g=g, h=h, base=h)
        self.assertIsNone(problem(total, 1, proof, fixed(99), p, q, g, h, h))


class Algebra(unittest.TestCase):
    def test_every_honest_proof_verifies_in_both_forms(self):
        p, q, g = 23, 11, 4
        h = pow(g, 3, p)
        for base in (g, h):
            for m in range(6):
                for r in range(1, q):
                    pair = (pow(g, r, p), pow(base, m, p) * pow(h, r, p) % p)

                    def challenge(commitments, m=m, r=r, pair=pair):
                        return proof_challenge("toy", 1, f"m{m}r{r}", 5, pair, commitments, q)
                    proof, _, _ = prove(pair, m, r, 5, [m + r + j for j in range(6)], [2 * j + 1 for j in range(6)],
                                        challenge, p, q, g, h, base)
                    self.assertIsNone(problem(pair, 5, proof, challenge, p, q, g, h, base))
                    man = {"p": p, "q": q, "g": g, "joint_h": h}
                    self.assertIsNone(auditor._proof_problem(man, "toy", 1, f"m{m}r{r}", 5, list(pair), proof, base))

    def test_tc_u19_forgery_in_a_tiny_group(self):
        """L-01: with q = 127 a cheater who simply tries again forges a proof that 2 is 0 or 1."""
        p, q, g, h = EG["p"], EG["q"], EG["g"], EG["h"]
        pair = [pow(g, 7, p), pow(h, 2 + 7, p)]  # Enc(2, 7) in the ElectionGuard form
        man = {"p": p, "q": q, "g": g, "joint_h": h}

        def challenge(commitments):
            return proof_challenge("toy", 1, "A>B", 1, pair, commitments, q)
        tries, forged = 0, None
        for c1 in range(q):
            for c0 in range(q):
                tries += 1
                proof = {"c": [c0, c1], "v": [11, 22]}
                if (c0 + c1) % q == challenge(recompute(pair, proof, p, q, g, h, h)):
                    forged = proof
                    break
            if forged:
                break
        self.assertIsNotNone(forged)
        self.assertLess(tries, 20 * q)
        self.assertIsNone(problem(pair, 1, forged, challenge, p, q, g, h, h))
        self.assertIsNone(auditor._proof_problem(man, "toy", 1, "A>B", 1, pair, forged, h))


class Scenarios(unittest.TestCase):
    def test_s11a_every_proof_verifies(self):
        r = run_election(load_fixture(ROOT / "scenarios" / "S11a.toml"))
        self.assertEqual(r.audit["overall"], "CONSISTENT")
        self.assertEqual(set(statuses(r.audit).values()), {"PASS"})
        b = r.record["ballots"][0]["proofs"]
        self.assertEqual([len(pf["c"]) for pf in b["slots"]], [6, 6, 6, 2, 2, 2, 2, 2, 2])
        self.assertEqual(len(b["pairs"]), 3)
        self.assertIs(r.record["manifest"]["proofs"], True)
        ids = [i["id"] for i in r.audit["limitations"]]
        self.assertNotIn("L-05", ids)
        self.assertIn("L-15", ids)
        self.assertNotIn("L-05 •", r.trace.render("steps", False))
        self.assertIn("comparison consistency", statuses(r.audit, "A09"))
        self.assertNotIn("ballot validity", statuses(r.audit, "A09"))

    def test_s2_record_unchanged_without_proofs(self):
        r = run_election(load_fixture(ROOT / "scenarios" / "S2.toml"))
        self.assertNotIn("proofs", r.record["manifest"])
        self.assertFalse(any("proofs" in b for b in r.record["ballots"]))
        self.assertEqual(statuses(r.audit), {})

    def test_s11b_box_refuses_in_public(self):
        r = run_election(load_fixture(ROOT / "scenarios" / "S11b.toml"))
        self.assertEqual(r.record["ballots"][2]["state"], "REJECTED")
        lesson = r.trace.render("summary", False)
        self.assertIn("cast refused, LOCKED → REJECTED: the range proof for A>C fails", lesson)
        self.assertNotIn("PLAINTEXT SIMULATION", r.trace.render("full", True))
        self.assertEqual(statuses(r.audit)["ballot 3 proofs"], "PASS")
        text = public_text(r.record, r.audit)
        self.assertIn("REJECTED  (The box was right to refuse it: the range proof for A>C fails", text)
        self.assertIn("range proofs on", text)

    def test_s11c_plausible_flip_passes_the_proofs(self):
        r = run_election(load_fixture(ROOT / "scenarios" / "S11c.toml"))
        self.assertEqual(r.record["result"]["winner"], "B")
        self.assertEqual(set(statuses(r.audit).values()), {"PASS"})
        self.assertEqual(statuses(r.audit, "A09")["comparison consistency"], "NOT_VERIFIED")
        # The privileged check still sees the flip, but the public learns only that every proof verified.
        r = run("S11c.toml", rule_check=True)
        self.assertEqual(r.record["ballots"][0]["state"], "REJECTED")
        self.assertEqual(statuses(r.audit)["ballot 1 proofs"], "NOT_VERIFIED")

    def test_score_fault_is_refused(self):
        d = doc("S11a.toml")
        d["ballots"][0]["cheat"] = "score:A:50"
        del d["expect"]
        r = run_election(validate(d))
        self.assertEqual(r.record["ballots"][0]["state"], "REJECTED")
        self.assertEqual(r.record["result"]["totals"], [0, 0, 6])
        self.assertIn("range proof for A fails", r.trace.render("summary", False))

    def test_electionguard_form_and_scores_mode(self):
        r = run("S2-EG.toml", proofs=True)
        self.assertEqual(r.audit["overall"], "CONSISTENT")
        self.assertEqual(set(statuses(r.audit).values()), {"PASS"})
        r = run("S1.toml", proofs=True)
        self.assertEqual(r.audit["overall"], "CONSISTENT")
        self.assertEqual(r.record["ballots"][0]["proofs"]["pairs"], [])
        a09 = statuses(r.audit, "A09")
        self.assertNotIn("ballot validity", a09)
        self.assertNotIn("comparison consistency", a09)

    def test_challenged_ballot_with_bad_proof_is_a_finding(self):
        d = doc("S11b.toml")
        d["ballots"][2]["decision"] = "challenge"
        del d["expect"]
        r = run_election(validate(d))
        self.assertEqual(statuses(r.audit)["ballot 3 proofs"], "FINDING")

    def test_deterministic(self):
        a = run_election(load_fixture(ROOT / "scenarios" / "S11b.toml"))
        b = run_election(load_fixture(ROOT / "scenarios" / "S11b.toml"))
        self.assertEqual(canonical(a.record), canonical(b.record))
        self.assertEqual(a.trace.jsonl(), b.trace.jsonl())

    def test_fixture_field(self):
        d = doc("S11a.toml")
        d["proofs"] = "yes"
        with self.assertRaises(FixtureError) as e:
            validate(d)
        self.assertIn("proofs: expected true or false", str(e.exception))


class Tampering(unittest.TestCase):
    """AT13: each change below makes the audit INCONSISTENT."""

    def setUp(self):
        self.rec = json.loads(canonical(run_election(load_fixture(ROOT / "scenarios" / "S11a.toml")).record))

    def inconsistent(self, rec, cid):
        audit = audit_record(json.loads(canonical(rec)))
        self.assertEqual(audit["overall"], "INCONSISTENT")
        self.assertIn(cid, [c["id"] for c in audit["checks"] if c["status"] == "FAIL"])

    def test_change_a_response(self):
        rec = copy.deepcopy(self.rec)
        v = rec["ballots"][0]["proofs"]["slots"][0]["v"]
        v[0] = (v[0] + 1) % rec["manifest"]["q"]
        self.inconsistent(rec, "A10")

    def test_swap_proofs_between_ballots(self):
        rec = copy.deepcopy(self.rec)
        b = rec["ballots"]
        b[0]["proofs"], b[1]["proofs"] = b[1]["proofs"], b[0]["proofs"]
        self.inconsistent(rec, "A10")

    def test_move_a_proof_to_another_slot(self):
        rec = copy.deepcopy(self.rec)
        s = rec["ballots"][0]["proofs"]["slots"]
        s[0], s[2] = s[2], s[0]  # A and C are both 0..5 proofs: only the subject in the hash tells them apart
        self.inconsistent(rec, "A10")

    def test_shape(self):
        rec = copy.deepcopy(self.rec)
        del rec["ballots"][1]["proofs"]
        self.inconsistent(rec, "A01")
        rec = copy.deepcopy(self.rec)
        rec["ballots"][1]["proofs"]["slots"][3]["c"][0] = rec["manifest"]["q"]
        self.inconsistent(rec, "A01")
        rec = copy.deepcopy(self.rec)
        rec["manifest"]["proofs"] = False
        self.inconsistent(rec, "A01")

    def test_rejecting_a_proved_ballot_without_reason(self):
        rec = copy.deepcopy(self.rec)
        rec["ballots"][0]["state"] = "REJECTED"
        audit = audit_record(json.loads(canonical(rec)))
        self.assertEqual(statuses(audit)["ballot 1 proofs"], "FAIL")


if __name__ == "__main__":
    unittest.main()
