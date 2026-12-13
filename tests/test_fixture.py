"""AT01, AT02, AT05: fixture validation, capacity, nonce budget and the ballot life cycle."""
import copy
import tomllib
import unittest
from pathlib import Path

from star_toy.election import Attempt, BallotBox, CapacityError, LifecycleError, run_election
from star_toy.fixture import FixtureError, validate

ROOT = Path(__file__).resolve().parent.parent
S2 = tomllib.loads((ROOT / "scenarios" / "S2.toml").read_text(encoding="utf-8"))


def s2(**changes):
    doc = copy.deepcopy(S2)
    doc.update(changes)
    return doc


def scores_doc(p, q, g, n_ballots, challenge_last=False):
    """Two candidates, scores mode: 2 nonces per attempt."""
    ballots = []
    for i in range(n_ballots):
        decision = "challenge" if challenge_last and i == n_ballots - 1 else "cast"
        ballots.append({"label": f"v{i}", "scores": [5, 0], "nonces": [2 * i + 1, 2 * i + 2], "decision": decision})
    return {"version": 1, "id": "cap", "title": "capacity", "p": p, "q": q, "g": g, "candidates": ["A", "B"],
            "mode": "scores", "rule_check": False, "tie_policy": "toy-v1", "trustee_count": 1,
            "trustees": [{"id": "T1", "x": 3, "expected_h": pow(g, 3, p)}], "ballots": ballots}


class Rejects(unittest.TestCase):
    def assertRejected(self, doc, fragment):
        with self.assertRaises(FixtureError) as cm:
            validate(doc)
        self.assertTrue(any(fragment in p for p in cm.exception.problems), cm.exception.problems)

    def test_accepts_s2(self):
        fx = validate(copy.deepcopy(S2))
        self.assertEqual(fx.slots, ["A", "B", "C", "A>B", "B>A", "A>C", "C>A", "B>C", "C>B"])

    def test_misspelled_field(self):
        doc = s2()
        doc["candidate"] = doc.pop("candidates")
        self.assertRejected(doc, "candidate: expected no such field")

    def test_missing_key(self):
        doc = s2()
        del doc["g"]
        self.assertRejected(doc, "g: expected a value")

    def test_duplicate_labels(self):
        doc = s2()
        doc["ballots"][1]["label"] = "v1"
        self.assertRejected(doc, "ballots[1].label")

    def test_duplicate_candidates(self):
        self.assertRejected(s2(candidates=["A", "A", "C"]), "distinct")

    def test_six_candidates(self):
        self.assertRejected(s2(candidates=list("ABCDEF")), "2 to 5")

    def test_score_six(self):
        doc = s2()
        doc["ballots"][0]["scores"] = [6, 1, 3]
        self.assertRejected(doc, "integers from 0 to 5")

    def test_wrong_nonce_length(self):
        doc = s2()
        doc["ballots"][0]["nonces"] = [101, 102, 103]
        self.assertRejected(doc, "a list of 9 nonces")

    def test_malformed_fault(self):
        doc = s2()
        doc["ballots"][0]["cheat"] = "swap:A"
        self.assertRejected(doc, "ballots[0].cheat")
        doc["ballots"][0]["cheat"] = "swap:A:Z"
        self.assertRejected(doc, "existing candidate names")

    def test_nonce_zero_and_repeated(self):
        doc = s2()
        doc["ballots"][0]["nonces"][0] = 0
        self.assertRejected(doc, "1 <= r < q")
        doc = s2()
        doc["ballots"][1]["nonces"][0] = 101
        self.assertRejected(doc, "not used anywhere else")

    def test_secret_values_hidden(self):
        doc = s2()
        doc["ballots"][1]["nonces"][0] = 101
        with self.assertRaises(FixtureError) as cm:
            validate(doc)
        self.assertNotIn("101", " ".join(cm.exception.problems))

    def test_x_equal_q(self):
        doc = s2()
        doc["trustees"][0]["x"] = 1019
        self.assertRejected(doc, "trustees[0].x")

    def test_wrong_expected_key(self):
        doc = s2()
        doc["trustees"][0]["expected_h"] = 501
        self.assertRejected(doc, "g^x mod p = 500")

    def test_joint_key_one(self):
        doc = s2(trustee_count=2, trustees=[{"id": "T1", "x": 1, "expected_h": 4},
                                            {"id": "T2", "x": 1018, "expected_h": 510}])
        self.assertRejected(doc, "joint key")

    def test_nonce_space(self):
        """With q = 11 there are only ten nonces; two three-candidate pairwise ballots need 18."""
        doc = s2(p=23, q=11, g=4, trustees=[{"id": "T1", "x": 3, "expected_h": 18}], trustee_count=1)
        doc["ballots"] = doc["ballots"][:2]
        self.assertRejected(doc, "need 18 distinct nonces")

    def test_unknown_form(self):
        self.assertRejected(s2(form="paillier"), "form")


class Capacity(unittest.TestCase):
    """TC-U07: 5M < q."""

    def test_q11(self):
        with self.assertRaises(CapacityError):
            run_election(validate(scores_doc(23, 11, 4, 3)))
        run = run_election(validate(scores_doc(23, 11, 4, 3, challenge_last=True)))
        self.assertEqual(run.record["result"]["counted"], 2)

    def test_q1019(self):
        with self.assertRaises(CapacityError):
            run_election(validate(scores_doc(2039, 1019, 4, 204)))
        self.assertEqual(run_election(validate(scores_doc(2039, 1019, 4, 203))).record["result"]["counted"], 203)


class LifeCycle(unittest.TestCase):
    """AT05."""

    def locked(self):
        a = Attempt(1, None)
        a.lock([[1, 1]], "00", "0000")
        return a

    def test_refusals(self):
        a = self.locked()
        a.challenge({}, {})
        with self.assertRaises(LifecycleError):
            a.cast(True)  # cast after challenge
        b = self.locked()
        b.cast(True)
        with self.assertRaises(LifecycleError):
            b.challenge({}, {})  # challenge after cast
        with self.assertRaises(LifecycleError):
            b.cast(True)  # double cast
        box = BallotBox()
        box.close()
        with self.assertRaises(LifecycleError):
            box.new_attempt(None)  # new lock after close
        with self.assertRaises(LifecycleError):
            box.close()

    def test_pending_and_abandon(self):
        doc = s2()
        doc["ballots"][0]["decision"] = "pending"
        doc["ballots"][1]["decision"] = "abandon"
        del doc["expect"]
        run = run_election(validate(doc))
        states = [b["state"] for b in run.record["ballots"]]
        self.assertEqual(states, ["ABANDONED", "ABANDONED", "COUNTED"])
        self.assertEqual(run.attempts[0].warning, "still pending at close")
        self.assertEqual(run.record["result"]["totals"], [0, 0, 5])

    def test_replacement_must_follow_a_challenge(self):
        doc = s2()
        doc["ballots"][1]["replacement_of"] = "v1"
        with self.assertRaises(FixtureError):
            validate(doc)


if __name__ == "__main__":
    unittest.main()
