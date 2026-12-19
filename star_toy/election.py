"""The producer: devices lock ballots, the box records decisions, trustees open totals, STAR decides.

This module sees private inputs (scores, nonces, trustee exponents) and writes the lesson.
The public record it builds holds only what an observer would see. The auditor
(audit.py) re-checks that record with its own, separately written code.
"""
from dataclasses import dataclass, field
from pathlib import Path
from itertools import combinations

from .arith import decode, inverse, lock, product
from .fixture import Fixture, slot_names
from .proofs import ballot_problem, prove_ballot
from .record import BALLOT_DOMAIN, ballot_hash, canonical, receipt_code, sha256_hex
from .trace import Trace

RESULT_FIELDS = ("counted", "totals", "finalists", "runoff", "winner", "outcome", "opened", "tiebreaks")


class LifecycleError(Exception):
    """An action that the ballot life cycle does not allow (cast after challenge, ...)."""


class OpeningUnavailable(Exception):
    """A trustee did not contribute, so a total cannot be opened (shortcut L-07)."""


class CapacityError(Exception):
    """Too many counted ballots for the group: 5M must stay below q."""


# ---------------------------------------------------------------------------------------------
# Ballot contents
# ---------------------------------------------------------------------------------------------

def comparisons(scores) -> list[int]:
    """For each pair i < j: [s_i > s_j, s_j > s_i] as 1 or 0. Equal scores give two zeros."""
    out = []
    for i, j in combinations(range(len(scores)), 2):
        out += [int(scores[i] > scores[j]), int(scores[j] > scores[i])]
    return out


def plain_vector(scores, mode) -> list[int]:
    return list(scores) + (comparisons(scores) if mode == "pairwise" else [])


def encoded_vector(scores, mode, cheat, candidates) -> list[int]:
    """What the device actually encrypts: the honest vector, or the scripted fault."""
    if cheat is None:
        return plain_vector(scores, mode)
    i = candidates.index(cheat.first)
    s = list(scores)
    if cheat.kind in ("swap", "swap-and-lie"):
        j = candidates.index(cheat.second)
        s[i], s[j] = s[j], s[i]
        return plain_vector(s, mode)
    if cheat.kind == "score":
        s[i] = cheat.value
        return plain_vector(s, mode)
    vector = plain_vector(scores, mode)  # counter: one direction set, the reverse set to zero
    names = slot_names(candidates, mode)
    vector[names.index(f"{cheat.first}>{cheat.second}")] = cheat.value
    vector[names.index(f"{cheat.second}>{cheat.first}")] = 0
    return vector


def semantic_problem(values, candidates, mode):
    """None if the vector is a valid ballot: scores 0..5 and counters that match the scores."""
    n = len(candidates)
    names = slot_names(candidates, mode)
    for k in range(n):
        if not 0 <= values[k] <= 5:
            return f"{names[k]} = {values[k]} is not a score from 0 to 5"
    if mode == "pairwise":
        for k, want in enumerate(comparisons(values[:n]), start=n):
            if values[k] != want:
                return f"{names[k]} = {values[k]} does not match the scores (should be {want})"
    return None


# ---------------------------------------------------------------------------------------------
# Life cycle
# ---------------------------------------------------------------------------------------------

class Attempt:
    """One ballot attempt: NEW -> LOCKED -> CAST | REJECTED | CHALLENGED | ABANDONED, and CAST -> COUNTED."""

    def __init__(self, seq: int, spec):
        self.seq, self.spec, self.state = seq, spec, "NEW"
        self.intended = self.encoded = self.pairs = self.digest = self.code = None
        self.reveal = self.challenge_result = self.rejection = self.warning = None
        self.proofs = None

    def _move(self, action, allowed, new):
        if self.state not in allowed:
            raise LifecycleError(f"attempt {self.seq}: cannot {action} in state {self.state}")
        self.state = new

    def lock(self, pairs, digest, code):
        self._move("lock", ("NEW",), "LOCKED")
        self.pairs, self.digest, self.code = pairs, digest, code

    def cast(self, accepted: bool, reason=None):
        self._move("cast", ("LOCKED",), "CAST" if accepted else "REJECTED")
        self.rejection = reason

    def challenge(self, reveal, result):
        self._move("challenge", ("LOCKED",), "CHALLENGED")
        self.reveal, self.challenge_result = reveal, result

    def abandon(self, warning=None):
        self._move("abandon", ("LOCKED",), "ABANDONED")
        self.warning = warning

    def count(self):
        self._move("count", ("CAST",), "COUNTED")


class BallotBox:
    """Holds the attempts in order. Closing turns CAST into COUNTED and pending attempts into ABANDONED."""

    def __init__(self):
        self.attempts, self.closed = [], False

    def new_attempt(self, spec) -> Attempt:
        if self.closed:
            raise LifecycleError("cannot lock a new attempt after close")
        attempt = Attempt(len(self.attempts) + 1, spec)
        self.attempts.append(attempt)
        return attempt

    def close(self) -> list[Attempt]:
        if self.closed:
            raise LifecycleError("the box is already closed")
        self.closed = True
        for a in self.attempts:
            if a.state == "LOCKED":
                a.abandon(warning="still pending at close")
            elif a.state == "CAST":
                a.count()
        return [a for a in self.attempts if a.state == "COUNTED"]


class TrusteeService:
    """The only object that holds private exponents. The counter sees public keys and asks for contributions."""

    def __init__(self, trustees, p, g, absent=()):
        self._x = {t.id: t.x for t in trustees}
        self.roster = [t.id for t in trustees]
        self.public = [(t.id, pow(g, t.x, p)) for t in trustees]
        self.p = p
        self.absent = set(absent)

    def contribute(self, A, trace=None, what=""):
        missing = [tid for tid in self.roster if tid in self.absent]
        if missing:
            raise OpeningUnavailable(f"trustee {', '.join(missing)} did not contribute, so {what} cannot be opened (L-07)")
        shares = []
        for tid in self.roster:
            d = pow(A, self._x[tid], self.p)
            if trace:
                trace.secret(f"trustee {tid}", f"{what}: {A}^x = {A}^{self._x[tid]} mod {self.p} = {d}", level=3)
            shares.append(d)
        return shares


# ---------------------------------------------------------------------------------------------
# STAR rules, toy-v1 tie policy
# ---------------------------------------------------------------------------------------------

def star_decide(totals, M, compare):
    """Scoring round, then automatic runoff, with the toy-v1 tie policy.

    compare(i, j, reason) returns (preferences for i, preferences for j); either may be None
    when that total could not be opened. Returns finalists and winner as candidate indices.
    """
    out = {"finalists": None, "runoff": None, "winner": None, "outcome": None, "tiebreaks": []}
    order = sorted(range(len(totals)), key=lambda i: (-totals[i], i))  # display order
    top = [i for i in order if totals[i] == totals[order[0]]]
    if len(top) >= 3:
        out["outcome"] = "UNSUPPORTED_TIE"
        return out
    if len(top) == 2:
        finalists = top
    else:
        second = [i for i in order[1:] if totals[i] == totals[order[1]]]
        if len(second) >= 3:
            out["outcome"] = "UNSUPPORTED_TIE"
            return out
        if len(second) == 2:
            i, j = second
            out["tiebreaks"].append("finalist-head-to-head")
            pi, pj = compare(i, j, "cutoff")
            if pi is None or pj is None or pi + pj > M:
                out["outcome"] = "INVALID_TALLY"
                return out
            if pi == pj:
                out["outcome"] = "UNRESOLVED_TIE"
                return out
            finalists = [order[0], i if pi > pj else j]
        else:
            finalists = [order[0], order[1]]
    out["finalists"] = finalists
    f0, f1 = finalists
    a, b = compare(f0, f1, "runoff")
    valid = a is not None and b is not None and a + b <= M
    out["runoff"] = [a, b, M - a - b if valid else None]
    if not valid:
        out["outcome"] = "INVALID_TALLY"
        return out
    if a != b:
        out["winner"] = f0 if a > b else f1
    else:
        out["tiebreaks"].append("runoff-score-total")
        if totals[f0] != totals[f1]:
            out["winner"] = f0 if totals[f0] > totals[f1] else f1
        else:
            out["outcome"] = "UNRESOLVED_TIE"
            return out
    out["outcome"] = "DECIDED"
    return out


def plain_star(score_rows, n):
    """STAR on plaintext scores (the lesson's oracle and the private replay)."""
    M = len(score_rows)
    if M == 0:
        return None, {"outcome": "NO_BALLOTS", "finalists": None, "runoff": None, "winner": None, "tiebreaks": []}
    totals = [sum(r[i] for r in score_rows) for i in range(n)]

    def compare(i, j, _reason):
        return sum(r[i] > r[j] for r in score_rows), sum(r[j] > r[i] for r in score_rows)
    return totals, star_decide(totals, M, compare)


def describe(candidates, totals, decision) -> str:
    def name(i):
        return candidates[i]
    parts = []
    if totals is not None:
        parts.append("totals " + ", ".join(f"{c} {t}" for c, t in zip(candidates, totals)))
    if decision["finalists"]:
        f0, f1 = decision["finalists"]
        parts.append(f"finalists {name(f0)}, {name(f1)}")
        if decision["runoff"]:
            a, b, none = decision["runoff"]
            parts.append(f"runoff {name(f0)} {a}, {name(f1)} {b}, no preference {none}")
    if decision["tiebreaks"]:
        parts.append("tiebreaks " + ", ".join(decision["tiebreaks"]))
    if decision["winner"] is not None:
        parts.append(f"{name(decision['winner'])} wins")
    parts.append(decision["outcome"])
    return "; ".join(parts)


# ---------------------------------------------------------------------------------------------
# Counting on locked ballots
# ---------------------------------------------------------------------------------------------

class Count:
    def __init__(self, fx: Fixture, h, base, counted, aggregates, service, trace):
        self.fx, self.h, self.base = fx, h, base
        self.base_name = "h" if fx.form == "electionguard" else "g"
        self.slots = fx.slots
        self.counted, self.M = counted, len(counted)
        self.aggregates, self.service, self.trace = aggregates, service, trace
        self.openings, self.cache, self.individual = [], {}, None

    def open(self, target, slot, pair, reason, bound):
        """Ask every trustee for A^x, remove the mask and decode. Each (target, slot) is opened once."""
        p, tr = self.fx.p, self.trace
        name = self.slots[slot]
        what = name if target == 0 else f"ballot {target} slot {name}"
        if (target, slot) in self.cache:
            tr.say("counter", f"{what} was already opened ({self.cache[(target, slot)]}); reuse it.", level=3)
            return self.cache[(target, slot)]
        if not self.openings:
            tr.shortcut("L-07", "trustee request")
            tr.shortcut("L-06", "opening")
            tr.shortcut("L-10", "decode")
        A, B = pair
        tr.say("counter", f"Open {what} ({reason}): ask each trustee for {A}^x.", level=2)
        shares = self.service.contribute(A, tr, what)
        D = product(shares, p)
        Dinv = inverse(D, p)
        Y = B * Dinv % p
        value, tried = decode(Y, self.base, p, bound)
        tr.say("trustees", f"{what} contributions = {','.join(map(str, shares))}. Product D = {D}.", level=2)
        tr.say("counter", f"D^-1 = {D}^(p-2) mod {p} = {Dinv}. Unmask: {B} × {Dinv} mod {p} = {Y}.", level=2)
        if value is not None:
            tr.say("counter", f"Powers of {self.base_name}: {','.join(map(str, tried))} → {value}.", level=3)
            tr.say("counter", f"{what} = {value}.", level=1 if target == 0 else 2)
        else:
            tr.say("counter", f"No power {self.base_name}^0..{self.base_name}^{bound} equals {Y}: "
                              f"{what} is out of range, published as null.", level=1)
            if self.fx.q <= 1019:
                dval, _ = decode(Y, self.base, p, self.fx.q - 1)
                tr.secret("counter", f"Private diagnostic, searching up to q - 1: {what} decodes to {dval}. "
                                     f"Never a valid tally.", level=1)
        self.openings.append({"target": target, "slot": name, "reason": reason, "shares": shares, "value": value})
        self.cache[(target, slot)] = value
        return value

    def compare(self, i, j, reason):
        cands = self.fx.candidates
        if self.fx.mode == "pairwise":
            ij = self.slots.index(f"{cands[i]}>{cands[j]}")
            ji = self.slots.index(f"{cands[j]}>{cands[i]}")
            got = {k: self.open(0, k, self.aggregates[k], reason, self.M) for k in sorted((ij, ji))}
            return got[ij], got[ji]
        if self.individual is None:
            self.trace.shortcut("L-14", "scores-mode comparison")
            n = len(cands)
            self.trace.say("counter", f"SECRECY BROKEN: to compare {cands[i]} and {cands[j]} the count opens all "
                                      f"{self.M} counted ballots × {n} score slots.", level=1)
            self.individual = []
            for a in self.counted:
                self.individual.append([self.open(a.seq, k, a.pairs[k], reason, 5) for k in range(n)])
            if all(v is not None for row in self.individual for v in row):
                sums = [sum(row[k] for row in self.individual) for k in range(n)]
                ok = sums == [self.cache[(0, k)] for k in range(n)]
                self.trace.say("counter", f"Check: the opened scores add up to the totals {sums}: "
                                          f"{'yes' if ok else 'NO'}.", level=2)
        rows = self.individual
        if any(r[i] is None or r[j] is None for r in rows):
            return None, None
        return sum(r[i] > r[j] for r in rows), sum(r[j] > r[i] for r in rows)

    def run(self) -> dict:
        fx, tr, n, M = self.fx, self.trace, len(self.fx.candidates), self.M
        result = {"counted": M, "totals": None, "finalists": None, "runoff": None, "winner": None,
                  "outcome": None, "opened": [0, 0, 0]}
        if M == 0:
            result["outcome"] = "NO_BALLOTS"
            tr.say("counter", "No counted ballots: nothing to open, no winner (NO_BALLOTS).", level=1)
            return result
        totals = [self.open(0, k, self.aggregates[k], "score", 5 * M) for k in range(n)]
        result["totals"] = totals
        tr.stage("09 Decide")
        if any(t is None for t in totals):
            result["outcome"] = "INVALID_TALLY"
            tr.say("counter", "A score total is out of range: stop after the score stage (INVALID_TALLY).", level=1)
        else:
            tr.shortcut("L-11", "finalist selection")
            decision = star_decide(totals, M, self.compare)
            if decision["finalists"] is not None:
                result["finalists"] = [fx.candidates[i] for i in decision["finalists"]]
            result["runoff"] = decision["runoff"]
            if decision["winner"] is not None:
                result["winner"] = fx.candidates[decision["winner"]]
            result["outcome"] = decision["outcome"]
            if decision["tiebreaks"]:
                result["tiebreaks"] = decision["tiebreaks"]
            tr.say("counter", "Result: " + describe(fx.candidates, totals, decision) + ".", level=1)
            if result["outcome"] == "INVALID_TALLY":
                tr.say("counter", "A comparison total is impossible (more than M, or out of range): "
                                  "no winner is certified and no negative no-preference count is published.", level=1)
        scores_opened = sum(1 for o in self.openings if o["target"] == 0 and o["slot"] in fx.candidates)
        dirs_opened = sum(1 for o in self.openings if o["target"] == 0 and o["slot"] not in fx.candidates)
        ballots_opened = len({o["target"] for o in self.openings if o["target"] != 0})
        result["opened"] = [scores_opened, dirs_opened, ballots_opened]
        opened_list = ", ".join(f"{o['slot']}" + (f" of ballot {o['target']}" if o["target"] else "")
                                for o in self.openings)
        tr.say("counter", f"Opened: {opened_list}. Individual cast ballots opened: {ballots_opened}.", level=2)
        return result


# ---------------------------------------------------------------------------------------------
# A whole run
# ---------------------------------------------------------------------------------------------

@dataclass
class Run:
    fixture: Fixture
    trace: Trace
    attempts: list
    record: dict | None = None
    incomplete: str | None = None
    counts: dict = field(default_factory=dict)
    audit: dict | None = None
    expectations: list = field(default_factory=list)
    exit_code: int = 0


def manifest_of(fx: Fixture, public_keys, h) -> dict:
    manifest = {"version": 1, "id": fx.id, "title": fx.title, "p": fx.p, "q": fx.q, "g": fx.g,
                "candidates": fx.candidates, "mode": fx.mode, "rule_check": fx.rule_check,
                "tie_policy": fx.tie_policy, "trustee_count": fx.trustee_count,
                "trustees": [[tid, hi] for tid, hi in public_keys], "joint_h": h, "slots": fx.slots}
    if fx.form == "electionguard":
        manifest["form"] = "electionguard"
    if fx.proofs:
        manifest["proofs"] = True
    return manifest


def run_election(fx: Fixture, absent=()) -> Run:
    from .audit import audit_record  # the auditor is separate code; we only hand it the public bytes
    from .record import parse_strict

    tr = Trace()
    p, q, g, cands, mode = fx.p, fx.q, fx.g, fx.candidates, fx.mode
    slots, n = fx.slots, len(fx.candidates)
    eg = fx.form == "electionguard"
    run = Run(fixture=fx, trace=tr, attempts=[])

    # 01 Predict -------------------------------------------------------------------------
    tr.stage("01 Predict")
    tr.say("lesson", f"Scenario {fx.id}: {fx.title}.", level=1)
    if fx.lesson:
        tr.say("lesson", f"Question: {fx.lesson}", level=1)
    tr.say("lesson", "PUBLIC lines are what anyone sees on the board. SECRET lines are known only to one "
                     "voter's device, one trustee or the test harness.", level=2)
    tr.shortcut("L-03", "private trace")
    for b in fx.ballots:
        tr.secret(f"voter {b.label}", f"intends {', '.join(f'{c} {s}' for c, s in zip(cands, b.scores))} "
                                      f"and will {b.decision}" + (f" (device fault: {b.cheat.text})" if b.cheat else "") + ".",
                  level=1)  # the prediction question needs the ballots at every trace level
    tr.say("lesson", "Predict before you read on: which two candidates reach the runoff, who wins it, and which "
                     "voters have no preference between the finalists? Stage 10 shows the plain count to check "
                     "your answer.", level=1)

    # 02 Configure -----------------------------------------------------------------------
    tr.stage("02 Configure")
    tr.shortcut("L-13", Path(fx.source).name)
    tr.say("lesson", f"Candidates {' '.join(cands)}, mode {mode}, rule check {'on' if fx.rule_check else 'off'}, "
                     f"tie policy {fx.tie_policy}, form {fx.form}.", level=1)
    cofactor = (p - 1) // q
    tr.say("lesson", f"Group p = {p}, q = {q}, g = {g}: p and q are prime, p - 1 = {cofactor}·{q}, "
                     f"and g^q mod p = {pow(g, q, p)}, so the powers of g repeat after exactly q steps.", level=2)
    tr.shortcut("L-01", "parameters", actual_value=f"p = {p}", source="fixture p, q, g")
    if eg:
        tr.say("lesson", "ElectionGuard form: b = h^m · h^r = h^(m+r). On your study pages this is "
                         "β = K^(σ+ξ): h is K, x is s, r is ξ and m is σ. Decoding counts powers of h.", level=1)
        tr.shortcut("L-16", "ciphertext form")
    else:
        tr.say("lesson", "Tutorial form: a = g^r, b = g^m · h^r. Decoding counts powers of g.", level=2)
    tr.say("lesson", f"Each attempt has {len(slots)} slots: {', '.join(slots)}.", level=2)
    if fx.proofs:
        what = "every score is 0 to 5"
        if mode == "pairwise":
            what += ", every comparison is 0 or 1, and the two comparisons of each pair add up to at most 1"
        tr.say("lesson", f"Proofs on: each device proves that {what}, without revealing any value "
                         "(range proofs, ElectionGuard 2.1 §3.3.7-3.3.8). The box checks them before it accepts a cast.",
               level=1)
        tr.say("lesson", f"With q = {q} a cheating device could forge a proof by trying about {q} hashes (L-01). "
                         "In a real group the chance per try is about 2^-256.", level=2)
    tr.shortcut("L-12", "contest setup")
    tr.say("lesson", f"Capacity: 5M < q allows at most {(q - 1) // 5} counted ballots. Nonce budget: "
                     f"{len(fx.ballots)} attempts × {len(slots)} slots = {len(fx.ballots) * len(slots)} "
                     f"distinct nonces of the {q - 1} that exist.", level=2)
    tr.say("lesson", f"Trustees {', '.join(t.id for t in fx.trustees)}: all {fx.trustee_count} are needed for every opening.", level=2)
    for w in fx.warnings:
        tr.say("lesson", f"Warning: {w}.", level=1)

    # 03 Establish keys ------------------------------------------------------------------
    tr.stage("03 Establish keys")
    tr.shortcut("L-04", "key setup")
    service = TrusteeService(fx.trustees, p, g, absent)
    h = 1
    for t, (tid, h_i) in zip(fx.trustees, service.public):
        tr.secret(f"trustee {tid}", f"private x = {t.x}; h = g^x = {g}^{t.x} mod {p} = {h_i}.", level=2)
        before = h
        h = h * h_i % p
        tr.say(f"trustee {tid}", f"publishes h = {h_i} (expected {t.expected_h}: matches). "
                                 f"Running product {before} × {h_i} mod {p} = {h}.", level=2)
    tr.say("lesson", f"Joint key h = {h}" + (f" (K on your pages)" if eg else "") + ". Nobody holds its private exponent.", level=1)
    base = h if eg else g
    bn = "h" if eg else "g"
    manifest = manifest_of(fx, service.public, h)
    manifest_hash = sha256_hex(canonical(manifest))
    tr.say("lesson", f"Manifest hash {manifest_hash}.", level=2)

    # 04-06 Prepare, lock, commit and decide, one attempt at a time ------------------------
    box = BallotBox()
    shown_slot_map = False
    first = {"cast": True, "challenge": True}
    for spec in fx.ballots:
        a = box.new_attempt(spec)
        who = f"device {spec.label}"
        tr.stage(f"04 Prepare · attempt {a.seq}")
        a.intended = plain_vector(spec.scores, mode)
        a.encoded = encoded_vector(spec.scores, mode, spec.cheat, cands)
        if not shown_slot_map:
            tr.say("lesson", "Slot map: " + ", ".join(f"{k} {s}" for k, s in enumerate(slots)) + ".", level=3)
            if mode == "pairwise":
                tr.shortcut("L-15", "pairwise comparison")
            shown_slot_map = True
        tr.secret(who, f"intended vector {a.intended}.", level=2)
        if spec.cheat:
            diff = [slots[k] for k in range(len(slots)) if a.intended[k] != a.encoded[k]]
            tr.secret(who, f"FAULT {spec.cheat.text}: encodes {a.encoded} instead; changed slots "
                           f"{', '.join(diff) if diff else 'none'}.", level=1)
        if spec.replacement_of:
            tr.secret("lesson", f"{spec.label} replaces the challenged attempt {spec.replacement_of}: "
                                f"a new attempt with fresh nonces.", level=2)

        tr.stage(f"05 Lock · attempt {a.seq}")
        tr.shortcut("L-02", f"{spec.label}", actual_value=f"r = {', '.join(map(str, spec.nonces))}",
                    source=f"ballots[{a.seq - 1}].nonces")
        pairs = []
        for k, (m, r) in enumerate(zip(a.encoded, spec.nonces)):
            ak, bk, E, mask = lock(m, r, p, g, h, base)
            tr.secret(who, f"{slots[k]}: m = {m}, r = {r}. {bn}^m = {base}^{m} = {E}; g^r = {g}^{r} = {ak}; "
                           f"h^r = {h}^{r} = {mask}; b = {E} × {mask} = {E * mask} mod {p} = {bk}.", level=3)
            tr.say(who, f"{slots[k]} lock = ({ak},{bk}).", level=2)
            pairs.append([ak, bk])
        if len(pairs) > 1 and all(pairs[k + 1][0] == pairs[k][0] * g % p for k in range(len(pairs) - 1)):
            tr.say("lesson", "Look: each a is the previous a times g, so anyone can see these nonces are "
                             "consecutive (L-02).", level=3)
        if fx.proofs:
            a.proofs, notes = prove_ballot(manifest_hash, a.seq, cands, slots, pairs, a.encoded, spec.nonces,
                                           p, q, g, h, base)
            tr.secret(who, "Proof randomness u_j and the simulated challenges c_j are derived from each slot's "
                           "nonce (L-02), so the run replays exactly.", level=3)
            for subject, R, m, proof, c in notes:
                if 0 <= m <= R:
                    others = ("the other branch is simulated with a challenge" if R == 1
                              else f"the other {R} branches are simulated with challenges")
                    tr.secret(who, f"{subject}: real branch {m}; {others} chosen before the hash.", level=3)
                else:
                    every = "both branches are" if R == 1 else f"all {R + 1} branches are"
                    tr.secret(who, f"FAULT: {subject} = {m} is outside 0..{R}. No branch is real, so {every} "
                                   f"simulated and the challenges cannot add up to the hash.", level=1)
                total = sum(proof["c"]) % q
                tr.say(who, f"{subject} proof: c = {proof['c']}, v = {proof['v']}. The c_j add up to {total} mod q; "
                            f"the hash of the commitments gives {c}.", level=3)
            n_pair = len(a.proofs["pairs"])
            tr.say(who, f"publishes {len(a.proofs['slots'])} range proofs"
                        + (f" and {n_pair} pair proofs" if n_pair else "") + ".", level=2)
        seen_b = {}
        for k, (_, bk) in enumerate(pairs):
            if bk in seen_b:
                tr.say("lesson", f"Look: {slots[seen_b[bk]]} and {slots[k]} have the same b = {bk}, which "
                                 f"leaks that their m + r are equal.", level=3)
            seen_b.setdefault(bk, k)

        tr.stage(f"06 Commit and decide · attempt {a.seq}")
        if a.seq == 1:
            tr.shortcut("L-08", "commit")
        digest = ballot_hash(manifest_hash, a.seq, pairs)
        code = receipt_code(digest)
        tr.say("box", "Hash input: " + canonical([BALLOT_DOMAIN, manifest_hash, a.seq, pairs]), level=3)
        tr.say("box", f"Digest {digest}.", level=3)
        a.lock(pairs, digest, code)
        tr.say("box", f"attempt {a.seq}: receipt {code}. The lock is frozen before the decision is read.", level=1)

        if spec.decision == "cast":
            if fx.proofs:
                problem = ballot_problem(manifest_hash, a.seq, cands, slots, pairs, a.proofs, p, q, g, h, base)
                if problem:
                    a.cast(False, problem)
                    tr.say("box", f"attempt {a.seq}: cast refused, LOCKED → REJECTED: {problem}. "
                                  "Anyone can repeat this check from the public record.", level=1)
                else:
                    tr.say("box", f"attempt {a.seq}: every proof verifies.", level=2)
            elif first["cast"]:
                tr.shortcut("L-05", "cast")
                first["cast"] = False
            if a.state == "REJECTED":  # refused publicly above
                pass
            elif fx.rule_check:
                problem = semantic_problem(a.encoded, cands, mode)
                rebuilt = [list(lock(m, r, p, g, h, base)[:2]) for m, r in zip(a.encoded, spec.nonces)]
                if problem is None and rebuilt != pairs:
                    problem = "the lock does not match the encoded values"
                tr.secret("box", f"PLAINTEXT SIMULATION: the privileged check reads the encoded vector "
                                 f"{a.encoded}: {problem or 'valid'}.", level=2)
                a.cast(problem is None, problem)
                tr.say("box", f"attempt {a.seq}: cast, LOCKED → {a.state}"
                              + (" (by the privileged check; the reason is not public)." if problem else "."), level=1)
            else:
                a.cast(True)
                tr.say("box", f"attempt {a.seq}: cast, LOCKED → CAST. "
                              + ("Proofs checked; rule check off." if fx.proofs
                                 else "Nobody checked the values (rule check off)."), level=1)
        elif spec.decision == "challenge":
            if first["challenge"]:
                tr.shortcut("L-09", "challenge")
                first["challenge"] = False
            if spec.cheat and spec.cheat.kind == "swap-and-lie":
                claim = plain_vector(spec.scores, mode)
            else:
                claim = list(a.encoded)
            reveal = {"values": claim, "nonces": list(spec.nonces)}
            rebuilt = [list(lock(m, r, p, g, h, base)[:2]) for m, r in zip(claim, spec.nonces)]
            bad_slots = [slots[k] for k in range(len(slots)) if rebuilt[k] != pairs[k]]
            semantic = semantic_problem(claim, cands, mode)
            intent_diff = [cands[k] for k in range(n) if claim[k] != spec.scores[k]]
            result = {"reencryption_ok": not bad_slots, "first_bad_slot": bad_slots[0] if bad_slots else None,
                      "semantic_problem": semantic, "intent_ok": not intent_diff,
                      "first_intent_difference": intent_diff[0] if intent_diff else None}
            result["public_finding"] = bool(bad_slots) or semantic is not None
            result["verdict"] = "AUDIT_PASSED" if (not result["public_finding"] and not intent_diff) else "AUDIT_FAILED"
            a.challenge(reveal, result)
            tr.say("device", f"attempt {a.seq}: challenge. The device discloses values {claim} and nonces "
                             f"{spec.nonces}. This attempt can never be counted.", level=1)
            tr.say("anyone", "Re-encrypt the disclosed values with the disclosed nonces: "
                   + ("every slot matches the lock." if not bad_slots
                      else f"slot {bad_slots[0]} does not match the lock → public FINDING."), level=1)
            tr.say("anyone", f"Disclosed values form a valid ballot: {'yes' if semantic is None else 'no, ' + semantic}.", level=2)
            tr.secret(f"voter {spec.label}", "Compare with what I meant: "
                      + ("same scores." if not intent_diff else f"different, first at {intent_diff[0]}."), level=1)
            tr.secret("lesson", f"Private verdict {result['verdict']}.", level=1)
        elif spec.decision == "abandon":
            a.abandon()
            tr.say("box", f"attempt {a.seq}: abandoned, LOCKED → ABANDONED. Never counted.", level=1)
        else:
            tr.say("box", f"attempt {a.seq}: no decision yet (pending).", level=2)

    # 07 Aggregate ---------------------------------------------------------------------
    tr.stage("07 Aggregate")
    counted = box.close()
    for a in box.attempts:
        if a.warning:
            tr.say("box", f"Warning: attempt {a.seq} was {a.warning}: ABANDONED, not counted.", level=1)
    M = len(counted)
    excluded = [f"{a.seq} ({a.state})" for a in box.attempts if a.state != "COUNTED"]
    tr.say("box", f"Close: counted attempts {', '.join(str(a.seq) for a in counted) or 'none'}; "
                  f"excluded {', '.join(excluded) or 'none'}.", level=1)
    if 5 * M >= q:
        raise CapacityError(f"{M} counted ballots need 5M = {5 * M} < q = {q}: use a larger group")
    tr.say("lesson", f"M = {M}. Bounds: score totals 0..{5 * M}, comparison totals 0..{M}, single scores 0..5. "
                     f"5M = {5 * M} < q = {q}.", level=1)
    aggregates = []
    for k, name in enumerate(slots):
        A, B = 1, 1
        for a in counted:
            nA, nB = A * a.pairs[k][0] % p, B * a.pairs[k][1] % p
            tr.say("server", f"{name}: ({A},{B}) × ({a.pairs[k][0]},{a.pairs[k][1]}) = ({nA},{nB}).", level=3)
            A, B = nA, nB
        aggregates.append([A, B])
        tr.say("server", f"{name}: multiply the {M} locks → ({A},{B}).", level=2)

    # 08 Open, 09 Decide -------------------------------------------------------------------
    tr.stage("08 Open")
    count = Count(fx, h, base, counted, aggregates, service, tr)
    try:
        result = count.run()
    except OpeningUnavailable as e:
        tr.say("counter", f"INCOMPLETE: {e}. No completed record is written.", level=1)
        run.incomplete = str(e)
        run.attempts = box.attempts
        return run

    # Public record ----------------------------------------------------------------------
    ballots = []
    for a in box.attempts:
        entry = {"seq": a.seq, "pairs": a.pairs, "hash": a.digest, "code": a.code, "state": a.state}
        if fx.proofs:
            entry["proofs"] = a.proofs
        if a.state == "CHALLENGED":
            entry["reveal"] = a.reveal
        ballots.append(entry)
    record = {"manifest": manifest, "manifest_hash": manifest_hash, "ballots": ballots,
              "aggregates": aggregates, "openings": count.openings, "result": result}
    run.record = record
    run.attempts = box.attempts
    challenged = [a for a in box.attempts if a.state == "CHALLENGED"]
    run.counts = {"counted": M, "challenged": len(challenged),
                  "rejected": sum(a.state == "REJECTED" for a in box.attempts),
                  "public_findings": sum(a.challenge_result["public_finding"] for a in challenged),
                  "private_failures": sum(a.challenge_result["verdict"] == "AUDIT_FAILED" for a in challenged)}

    # The auditor gets only the public bytes.
    run.audit = audit_record(parse_strict(canonical(record)))

    # 10 Reconcile -------------------------------------------------------------------------
    tr.stage("10 Reconcile")
    intended_rows = [a.spec.scores for a in counted]
    encoded_rows = [a.encoded[:n] for a in counted]
    i_totals = [sum(r[k] for r in intended_rows) for k in range(n)] if counted else None
    e_totals = [sum(r[k] for r in encoded_rows) for k in range(n)] if counted else None
    tr.secret("lesson", f"Check your prediction from stage 01. Totals meant by the voters of counted ballots: {i_totals}. Totals encoded by the "
                        f"devices: {e_totals}. Totals reported: {result['totals']}.", level=1)
    divergence = None
    for a in box.attempts:
        if a.intended != a.encoded:
            divergence = f"attempt {a.seq} ({a.spec.label}) was encoded differently from what the voter meant " \
                         f"({a.spec.cheat.text}), and ended {a.state}"
            break
    tr.secret("lesson", "First divergence: " + (divergence or "none; every device encoded what its voter meant") + ".", level=1)
    _, intent_decision = plain_star(intended_rows, n)
    intent_winner = cands[intent_decision["winner"]] if intent_decision["winner"] is not None else None
    tr.secret("lesson", f"Winner from the counted voters' intentions: {intent_winner or 'none'} "
                        f"({intent_decision['outcome']}). Reported: {result['winner'] or 'none'} ({result['outcome']}).", level=1)
    tr.say("auditor", f"Public audit of the record alone: {run.audit['overall']}.", level=1)
    for c in run.audit["checks"]:
        if c["status"] in ("FAIL", "FINDING"):
            tr.say("auditor", f"{c['id']} {c['status']}: {c['subject']}: {c['explanation']}", level=1)
    tr.say("lesson", "Still unverified, whatever the audit says: " + ", ".join(tr.shortcuts_used) + ".", level=2)
    tr.say("lesson", "Try next: " + suggestion(fx), level=1)

    # Expectations (test harness) ---------------------------------------------------------
    codes = [0]
    if fx.expect:
        for key, want in fx.expect.items():
            if key in RESULT_FIELDS:
                got = result.get(key)
            elif key == "joint_h":
                got = h
            elif key == "public_audit":
                got = run.audit["overall"]
            else:
                got = run.counts[key]
            run.expectations.append({"field": key, "expected": want, "actual": got, "ok": got == want})
        if not all(e["ok"] for e in run.expectations):
            codes.append(1)
    if run.audit["overall"] == "INCONSISTENT" and (fx.expect or {}).get("public_audit") != "INCONSISTENT":
        codes.append(3)
    run.exit_code = max(codes)
    return run


def suggestion(fx: Fixture) -> str:
    """One change to try next, so the learner predicts and compares two runs."""
    if fx.mode == "pairwise" and not any(b.cheat for b in fx.ballots):
        return ('copy the fixture, set mode = "scores" and drop the six comparison nonces of each ballot; '
                "predict which openings change (compare S1 with S2).")
    if fx.mode == "scores":
        return 'set mode = "pairwise" and give each ballot one nonce per slot; count the individual openings again.'
    if any(b.cheat and b.cheat.kind == "counter" for b in fx.ballots) and not fx.rule_check:
        return "set rule_check = true and predict which attempt the privileged check rejects."
    return "change one nonce and predict which locks, hashes and receipts change, and which totals do not."
