"""Load and validate a fixture: one TOML file that describes a whole toy election.

The whole file is checked before anything is encrypted. Every problem is reported with its
field path; secret values (private exponents, nonces) are never printed in diagnostics.
"""
import re
import tomllib
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from .arith import group_problems, is_int, product

MAX_FIXTURE_BYTES = 4 * 1024 * 1024
MAX_ATTEMPTS = 1000
IDENT = re.compile(r"[A-Za-z0-9_-]{1,32}\Z")
DECISIONS = ("cast", "challenge", "abandon", "pending")
OUTCOMES = ("DECIDED", "NO_BALLOTS", "UNRESOLVED_TIE", "UNSUPPORTED_TIE", "INVALID_TALLY")
AUDIT_VERDICTS = ("CONSISTENT", "CONSISTENT_WITH_FINDINGS", "INCONSISTENT")
FORMS = ("tutorial", "electionguard")
TIEBREAKS = ("finalist-head-to-head", "runoff-score-total")

TOP_REQUIRED = ("version", "id", "title", "p", "q", "g", "candidates", "mode", "rule_check", "tie_policy",
                "trustee_count", "trustees", "ballots")
TOP_OPTIONAL = ("expect", "lesson", "form", "proofs")
TRUSTEE_KEYS = ("id", "x", "expected_h")
BALLOT_REQUIRED = ("label", "scores", "nonces", "decision")
BALLOT_OPTIONAL = ("replacement_of", "cheat")
EXPECT_KEYS = ("counted", "totals", "finalists", "runoff", "winner", "outcome", "opened", "tiebreaks",
               "joint_h", "public_audit", "challenged", "rejected", "public_findings", "private_failures")


class FixtureError(Exception):
    def __init__(self, source: str, problems: list[str]):
        super().__init__("\n".join(problems))
        self.source = source
        self.problems = problems


@dataclass(frozen=True)
class Cheat:
    """One scripted device fault (section 6 of the spec)."""
    kind: str          # swap, swap-and-lie, score, counter
    first: str         # candidate
    second: str | None  # candidate (swap, counter)
    value: int | None  # score or counter value
    text: str


@dataclass(frozen=True)
class Trustee:
    id: str
    x: int
    expected_h: int


@dataclass(frozen=True)
class AttemptSpec:
    label: str
    scores: list
    nonces: list
    decision: str
    replacement_of: str | None
    cheat: Cheat | None


@dataclass
class Fixture:
    source: str
    version: int
    id: str
    title: str
    p: int
    q: int
    g: int
    candidates: list
    mode: str
    rule_check: bool
    tie_policy: str
    trustee_count: int
    trustees: list
    ballots: list
    expect: dict | None
    lesson: str | None
    form: str
    warnings: list
    proofs: bool = False

    @property
    def slots(self) -> list[str]:
        return slot_names(self.candidates, self.mode)


def slot_names(candidates, mode) -> list[str]:
    """Scores first, then for each pair i < j the two directions: A, B, C, A>B, B>A, A>C, C>A, B>C, C>B."""
    names = list(candidates)
    if mode == "pairwise":
        for a, b in combinations(candidates, 2):
            names += [f"{a}>{b}", f"{b}>{a}"]
    return names


_SWAP = re.compile(r"(swap|swap-and-lie):([A-Z]):([A-Z])\Z")
_SCORE = re.compile(r"score:([A-Z]):(\d{1,10})\Z")
_COUNTER = re.compile(r"counter:([A-Z])>([A-Z]):(\d{1,10})\Z")


def parse_cheat(text: str) -> Cheat:
    if m := _SWAP.match(text):
        return Cheat(m[1], m[2], m[3], None, text)
    if m := _SCORE.match(text):
        return Cheat("score", m[1], None, int(m[2]), text)
    if m := _COUNTER.match(text):
        return Cheat("counter", m[1], m[2], int(m[3]), text)
    raise ValueError("one of swap:X:Y, swap-and-lie:X:Y, score:X:V, counter:X>Y:V")


def load_fixture(path) -> Fixture:
    path = Path(path)
    source = str(path)
    try:
        data = path.read_bytes()
    except OSError as e:
        raise FixtureError(source, [f"cannot read file: {e.strerror}"]) from None
    if len(data) > MAX_FIXTURE_BYTES:
        raise FixtureError(source, [f"file is larger than {MAX_FIXTURE_BYTES} bytes"])
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise FixtureError(source, ["file is not UTF-8"]) from None
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise FixtureError(source, [f"TOML syntax: {e}"]) from None
    return validate(doc, source)


def validate(doc: dict, source: str = "<fixture>") -> Fixture:
    problems: list[str] = []

    def bad(path, expected, actual=None):
        msg = f"{path}: expected {expected}"
        if actual is not None:
            msg += f", got {actual!r}"
        problems.append(msg)

    def stop():
        if problems:
            raise FixtureError(source, problems)

    # --- top level: known keys only, required keys present ----------------------------
    for key in doc:
        if key not in TOP_REQUIRED + TOP_OPTIONAL:
            bad(key, "no such field (unknown key)", None)
    for key in TOP_REQUIRED:
        if key not in doc:
            bad(key, "a value (missing required field)")
    stop()

    if doc["version"] != 1 or not is_int(doc["version"]):
        bad("version", "the integer 1", doc["version"])
    if not isinstance(doc["id"], str) or not IDENT.match(doc["id"]):
        bad("id", "1-32 letters, digits, '_' or '-'", doc["id"])
    title = doc["title"]
    if not isinstance(title, str) or not (1 <= len(title) <= 120) or not all(32 <= ord(c) < 127 for c in title):
        bad("title", "1-120 printable ASCII characters", title)
    for key in ("p", "q", "g", "trustee_count"):
        if not is_int(doc[key]) or doc[key] <= 0:
            bad(key, "a positive integer", doc[key])
    stop()

    p, q, g = doc["p"], doc["q"], doc["g"]
    for msg in group_problems(p, q, g):
        problems.append(f"p, q, g: {msg}")

    cands = doc["candidates"]
    if not isinstance(cands, list) or not all(isinstance(c, str) and re.fullmatch(r"[A-Z]", c) for c in cands):
        bad("candidates", "a list of single uppercase letters", cands)
    elif len(set(cands)) != len(cands):
        bad("candidates", "distinct letters", cands)
    elif not (2 <= len(cands) <= 5):
        bad("candidates", "2 to 5 candidates", len(cands))
    if doc["mode"] not in ("scores", "pairwise"):
        bad("mode", "'scores' or 'pairwise'", doc["mode"])
    if not isinstance(doc["rule_check"], bool):
        bad("rule_check", "true or false", doc["rule_check"])
    if doc["tie_policy"] != "toy-v1":
        bad("tie_policy", "'toy-v1'", doc["tie_policy"])
    form = doc.get("form", "tutorial")
    if form not in FORMS:
        bad("form", "'tutorial' or 'electionguard'", form)
    if "proofs" in doc and not isinstance(doc["proofs"], bool):
        bad("proofs", "true or false", doc["proofs"])
    if "lesson" in doc and not isinstance(doc["lesson"], str):
        bad("lesson", "a string", type(doc["lesson"]).__name__)
    stop()

    # --- trustees ------------------------------------------------------------------------
    trustees_raw = doc["trustees"]
    trustees = []
    if not isinstance(trustees_raw, list) or not all(isinstance(t, dict) for t in trustees_raw):
        bad("trustees", "a list of tables {id, x, expected_h}")
        stop()
    if not (1 <= len(trustees_raw) <= 5):
        bad("trustees", "1 to 5 trustees", len(trustees_raw))
    if doc["trustee_count"] != len(trustees_raw):
        bad("trustee_count", f"the number of trustees listed ({len(trustees_raw)})", doc["trustee_count"])
    seen_ids = set()
    for i, t in enumerate(trustees_raw):
        where = f"trustees[{i}]"
        for key in t:
            if key not in TRUSTEE_KEYS:
                bad(f"{where}.{key}", "no such field (unknown key)")
        for key in TRUSTEE_KEYS:
            if key not in t:
                bad(f"{where}.{key}", "a value (missing required field)")
        if any(k not in t for k in TRUSTEE_KEYS):
            continue
        if not isinstance(t["id"], str) or not IDENT.match(t["id"]):
            bad(f"{where}.id", "1-32 letters, digits, '_' or '-'", t["id"])
        elif t["id"] in seen_ids:
            bad(f"{where}.id", "a unique trustee id", t["id"])
        seen_ids.add(t["id"])
        if not is_int(t["x"]) or not (1 <= t["x"] < q):
            bad(f"{where}.x", "an integer with 1 <= x < q (value hidden)")
        if not is_int(t["expected_h"]):
            bad(f"{where}.expected_h", "an integer", t["expected_h"])
        trustees.append(Trustee(t["id"], t["x"], t["expected_h"]))
    stop()

    # Derive every public key before any voting and compare with the expected keys.
    warnings = []
    for i, t in enumerate(trustees):
        h_i = pow(g, t.x, p)
        if h_i != t.expected_h:
            bad(f"trustees[{i}].expected_h", f"g^x mod p = {h_i}", t.expected_h)
    if product((pow(g, t.x, p) for t in trustees), p) == 1:
        bad("trustees", "a joint key h != 1 (the private exponents cancel out)")
    xs = [t.x for t in trustees]
    if len(set(xs)) != len(xs):
        warnings.append("two trustees have the same private exponent: each could open alone what the other contributes")
    stop()

    # --- ballots -------------------------------------------------------------------------
    ballots_raw = doc["ballots"]
    if not isinstance(ballots_raw, list) or not all(isinstance(b, dict) for b in ballots_raw):
        bad("ballots", "a list of [[ballots]] tables")
        stop()
    if len(ballots_raw) > MAX_ATTEMPTS:
        bad("ballots", f"at most {MAX_ATTEMPTS} attempts", len(ballots_raw))
        stop()
    slots = slot_names(cands, doc["mode"])
    n_slots = len(slots)
    needed = n_slots * len(ballots_raw)
    if needed > q - 1:
        bad("ballots", f"enough nonce space: {len(ballots_raw)} attempts x {n_slots} slots need {needed} "
                       f"distinct nonces, but only q - 1 = {q - 1} exist (use a larger group)")
        stop()

    attempts = []
    labels = {}
    used_nonces = set()
    for i, b in enumerate(ballots_raw):
        where = f"ballots[{i}]"
        for key in b:
            if key not in BALLOT_REQUIRED + BALLOT_OPTIONAL:
                bad(f"{where}.{key}", "no such field (unknown key)")
        missing = [k for k in BALLOT_REQUIRED if k not in b]
        for key in missing:
            bad(f"{where}.{key}", "a value (missing required field)")
        if missing:
            continue
        label = b["label"]
        if not isinstance(label, str) or not IDENT.match(label):
            bad(f"{where}.label", "1-32 letters, digits, '_' or '-'", label)
        elif label in labels:
            bad(f"{where}.label", "a unique label", label)
        scores = b["scores"]
        if not isinstance(scores, list) or len(scores) != len(cands):
            bad(f"{where}.scores", f"a list of {len(cands)} scores, one per candidate")
        elif not all(is_int(s) and 0 <= s <= 5 for s in scores):
            bad(f"{where}.scores", "integers from 0 to 5", scores)
        nonces = b["nonces"]
        if not isinstance(nonces, list) or len(nonces) != n_slots:
            bad(f"{where}.nonces", f"a list of {n_slots} nonces, one per slot ({', '.join(slots)})")
        else:
            for k, r in enumerate(nonces):
                if not is_int(r) or not (1 <= r < q):
                    bad(f"{where}.nonces[{k}]", "an integer with 1 <= r < q (value hidden)")
                elif r in used_nonces:
                    bad(f"{where}.nonces[{k}]", "a nonce not used anywhere else in the fixture (value hidden)")
                else:
                    used_nonces.add(r)
        decision = b["decision"]
        if decision not in DECISIONS:
            bad(f"{where}.decision", "cast, challenge, abandon or pending", decision)
        replacement_of = b.get("replacement_of")
        if replacement_of is not None:
            earlier = labels.get(replacement_of)
            if earlier is None:
                bad(f"{where}.replacement_of", "the label of an earlier attempt", replacement_of)
            elif earlier != "challenge":
                bad(f"{where}.replacement_of", "an earlier attempt that was challenged", replacement_of)
        cheat = None
        if "cheat" in b:
            try:
                if not isinstance(b["cheat"], str):
                    raise ValueError("a string")
                cheat = parse_cheat(b["cheat"])
            except ValueError as e:
                bad(f"{where}.cheat", str(e), b["cheat"])
            else:
                names = [cheat.first] + ([cheat.second] if cheat.second else [])
                if any(c not in cands for c in names):
                    bad(f"{where}.cheat", "existing candidate names", b["cheat"])
                elif cheat.second is not None and cheat.first == cheat.second:
                    bad(f"{where}.cheat", "two different candidates", b["cheat"])
                if cheat.value is not None and not (0 <= cheat.value < q):
                    bad(f"{where}.cheat", "a value from 0 to q - 1", b["cheat"])
                if cheat.kind == "counter" and doc["mode"] != "pairwise":
                    bad(f"{where}.cheat", "counter faults only in pairwise mode", b["cheat"])
        if isinstance(label, str):
            labels.setdefault(label, decision)
        attempts.append(AttemptSpec(label, scores, nonces, decision, replacement_of, cheat))
    stop()

    # --- expectations (test harness only) ------------------------------------------------
    expect = doc.get("expect")
    if expect is not None:
        if not isinstance(expect, dict):
            bad("expect", "a table")
            stop()
        for key, value in expect.items():
            where = f"expect.{key}"
            if key not in EXPECT_KEYS:
                bad(where, "no such field (unknown key)")
            elif key in ("counted", "joint_h", "challenged", "rejected", "public_findings", "private_failures"):
                if not is_int(value) or value < 0:
                    bad(where, "a non-negative integer", value)
            elif key in ("totals", "runoff"):
                if not isinstance(value, list) or not all(is_int(v) for v in value):
                    bad(where, "a list of integers", value)
            elif key == "opened":
                if not isinstance(value, list) or len(value) != 3 or not all(is_int(v) for v in value):
                    bad(where, "[score totals, comparison totals, ballots] as three integers", value)
            elif key == "finalists":
                if not isinstance(value, list) or not all(v in cands for v in value):
                    bad(where, "a list of candidate names", value)
            elif key == "winner":
                if value not in cands:
                    bad(where, "a candidate name", value)
            elif key == "outcome":
                if value not in OUTCOMES:
                    bad(where, " or ".join(OUTCOMES), value)
            elif key == "public_audit":
                if value not in AUDIT_VERDICTS:
                    bad(where, " or ".join(AUDIT_VERDICTS), value)
            elif key == "tiebreaks":
                if not isinstance(value, list) or not all(v in TIEBREAKS for v in value):
                    bad(where, "a list of " + " / ".join(TIEBREAKS), value)
    stop()

    return Fixture(source=source, version=1, id=doc["id"], title=title, p=p, q=q, g=g, candidates=list(cands),
                   mode=doc["mode"], rule_check=doc["rule_check"], tie_policy=doc["tie_policy"],
                   trustee_count=doc["trustee_count"], trustees=trustees, ballots=attempts, expect=expect,
                   lesson=doc.get("lesson"), form=form, warnings=warnings,
                   proofs=doc.get("proofs", False))
