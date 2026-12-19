"""The independent auditor: reads only the public record and re-checks every claim it can.

Written separately from the producer on purpose. It shares serialization (record.py) and
elementary arithmetic (arith.py) and nothing else: aggregation and the STAR rules are
re-implemented here. Each check says what it compared and how far the check reaches.
"""
from .arith import decode, group_problems, in_group, inverse, is_int, lock, product
from .record import ballot_hash, canonical, proof_challenge, receipt_code, sha256_hex
from .shortcuts import public_limitations

TOP = {"manifest", "manifest_hash", "ballots", "aggregates", "openings", "result"}
MANIFEST = {"version", "id", "title", "p", "q", "g", "candidates", "mode", "rule_check", "tie_policy",
            "trustee_count", "trustees", "joint_h", "slots"}
BALLOT = {"seq", "pairs", "hash", "code", "state"}
OPENING = {"target", "slot", "reason", "shares", "value"}
RESULT = {"counted", "totals", "finalists", "runoff", "winner", "outcome", "opened"}
STATES = {"COUNTED", "CHALLENGED", "REJECTED", "ABANDONED"}
OUTCOMES = {"DECIDED", "NO_BALLOTS", "UNRESOLVED_TIE", "UNSUPPORTED_TIE", "INVALID_TALLY"}
PRIVATE_NAMES = {"x", "label", "scores", "intended", "intent", "cheat", "seed", "lesson", "expect",
                 "nonce", "secret", "private", "expected_h"}


class Missing(Exception):
    """The count needed an opening that the record does not contain."""


class Auditor:
    def __init__(self):
        self.checks = []

    def add(self, cid, scope, subject, status, explanation, expected=None, actual=None):
        self.checks.append({"id": cid, "scope": scope, "subject": subject, "expected": expected,
                            "actual": actual, "status": status, "explanation": explanation})


def _slots(candidates, mode):
    names = list(candidates)
    if mode == "pairwise":
        for i in range(len(candidates)):
            for j in range(i + 1, len(candidates)):
                names.append(candidates[i] + ">" + candidates[j])
                names.append(candidates[j] + ">" + candidates[i])
    return names


def _find_private(obj, path="$", inside_reveal=False):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in PRIVATE_NAMES or (k == "nonces" and not inside_reveal):
                found.append(f"{path}.{k}")
            found += _find_private(v, f"{path}.{k}", inside_reveal or k == "reveal")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += _find_private(v, f"{path}[{i}]", inside_reveal)
    return found


def _structure(rec, au):
    """A01: shapes, types, ranges and group membership. Returns the problems found."""
    problems = []

    def need(cond, msg):
        if not cond:
            problems.append(msg)
        return cond

    if not need(isinstance(rec, dict), "the record is not a JSON object"):
        return problems
    need(set(rec) == TOP, f"top-level fields must be exactly {sorted(TOP)}, found {sorted(rec)}")
    private = _find_private(rec)
    if private:
        au.add("A01", "structure", "private fields", "FAIL",
               "Private fields must never be published: " + ", ".join(private))
    if not TOP <= set(rec):
        return problems
    man = rec["manifest"]
    if not need(isinstance(man, dict), "manifest is not an object"):
        return problems
    allowed = (MANIFEST | ({"form"} if man.get("form") == "electionguard" else set())
               | ({"proofs"} if "proofs" in man else set()))
    need(set(man) == allowed, f"manifest fields must be exactly {sorted(allowed)}, found {sorted(man)}")
    need(man.get("proofs", True) is True, "manifest.proofs must be true when present")
    if not MANIFEST <= set(man):
        return problems
    p, q, g = man["p"], man["q"], man["g"]
    if not need(all(is_int(v) for v in (p, q, g)), "p, q, g must be integers"):
        return problems
    for msg in group_problems(p, q, g):
        problems.append("group: " + msg)
    if problems:
        return problems
    cands = man["candidates"]
    need(isinstance(cands, list) and 2 <= len(cands) <= 5 and len(set(cands)) == len(cands)
         and all(isinstance(c, str) and len(c) == 1 and c.isupper() for c in cands),
         "candidates must be 2-5 distinct uppercase letters")
    need(man["mode"] in ("scores", "pairwise"), "mode must be scores or pairwise")
    need(isinstance(man["rule_check"], bool), "rule_check must be true or false")
    need(man["tie_policy"] == "toy-v1", "tie_policy must be toy-v1")
    need(man["version"] == 1 and is_int(man["version"]), "version must be 1")
    if problems:
        return problems
    need(man["slots"] == _slots(cands, man["mode"]), "slots do not match the candidates and mode")
    tr = man["trustees"]
    if need(isinstance(tr, list) and is_int(man["trustee_count"]) and len(tr) == man["trustee_count"] >= 1,
            "trustees must be a list of trustee_count rows"):
        for i, row in enumerate(tr):
            if need(isinstance(row, list) and len(row) == 2 and isinstance(row[0], str), f"trustees[{i}] must be [id, h]"):
                need(in_group(row[1], p, q) and row[1] != 1, f"trustees[{i}] key is not a group element other than 1")
    need(in_group(man["joint_h"], p, q) and man["joint_h"] != 1, "joint_h is not a group element other than 1")
    need(isinstance(rec["manifest_hash"], str) and len(rec["manifest_hash"]) == 64, "manifest_hash must be 64 hex digits")
    if problems:
        return problems
    n_slots = len(man["slots"])
    with_proofs = man.get("proofs") is True
    n = len(cands)
    n_pairs = n * (n - 1) // 2 if man["mode"] == "pairwise" else 0

    def proof_ok(pf, R):
        return (isinstance(pf, dict) and set(pf) == {"c", "v"}
                and all(isinstance(pf[k], list) and len(pf[k]) == R + 1
                        and all(is_int(x) and 0 <= x < q for x in pf[k]) for k in ("c", "v")))

    def proofs_ok(pfs):
        return (isinstance(pfs, dict) and set(pfs) == {"slots", "pairs"}
                and isinstance(pfs["slots"], list) and len(pfs["slots"]) == n_slots
                and all(proof_ok(pf, 5 if k < n else 1) for k, pf in enumerate(pfs["slots"]))
                and isinstance(pfs["pairs"], list) and len(pfs["pairs"]) == n_pairs
                and all(proof_ok(pf, 1) for pf in pfs["pairs"]))

    def pair_ok(pair, first_may_be_one):
        return (isinstance(pair, list) and len(pair) == 2 and in_group(pair[0], p, q) and in_group(pair[1], p, q)
                and (first_may_be_one or pair[0] != 1))

    ballots = rec["ballots"]
    if need(isinstance(ballots, list), "ballots must be a list"):
        for i, b in enumerate(ballots):
            where = f"ballots[{i}]"
            if not need(isinstance(b, dict), f"{where} is not an object"):
                continue
            fields = BALLOT | ({"proofs"} if with_proofs else set())
            extra = set(b) - fields - {"reveal"}
            need(not extra and fields <= set(b), f"{where} fields must be {sorted(fields)} (+ reveal)")
            if with_proofs and "proofs" in b:
                need(proofs_ok(b["proofs"]), f"{where}.proofs must hold one proof per slot ({n_slots}) and per "
                                             f"candidate pair ({n_pairs}), each R + 1 challenges and responses below q")
            need(b.get("seq") == i + 1, f"{where}.seq must be {i + 1} (no gaps or duplicates)")
            need(b.get("state") in STATES, f"{where}.state must be one of {sorted(STATES)}")
            pairs = b.get("pairs")
            need(isinstance(pairs, list) and len(pairs) == n_slots and all(pair_ok(x, False) for x in pairs),
                 f"{where}.pairs must be {n_slots} pairs of group elements, first component not 1")
            if "reveal" in b:
                rv = b["reveal"]
                need(isinstance(rv, dict) and set(rv) == {"values", "nonces"}
                     and isinstance(rv["values"], list) and isinstance(rv["nonces"], list)
                     and len(rv["values"]) == n_slots and len(rv["nonces"]) == n_slots
                     and all(is_int(v) and 0 <= v < q for v in rv["values"])
                     and all(is_int(r) and 1 <= r < q for r in rv["nonces"]),
                     f"{where}.reveal must hold {n_slots} values and {n_slots} nonces in range")
    aggs = rec["aggregates"]
    need(isinstance(aggs, list) and len(aggs) == n_slots and all(pair_ok(x, True) for x in aggs),
         f"aggregates must be {n_slots} pairs of group elements")
    ops = rec["openings"]
    if need(isinstance(ops, list), "openings must be a list"):
        for i, o in enumerate(ops):
            where = f"openings[{i}]"
            if not need(isinstance(o, dict) and set(o) == OPENING, f"{where} fields must be {sorted(OPENING)}"):
                continue
            need(is_int(o["target"]) and o["target"] >= 0, f"{where}.target must be 0 or a sequence number")
            need(o["slot"] in man["slots"], f"{where}.slot must be a slot name")
            need(o["reason"] in ("score", "cutoff", "runoff"), f"{where}.reason must be score, cutoff or runoff")
            need(isinstance(o["shares"], list) and all(is_int(s) for s in o["shares"]), f"{where}.shares must be integers")
            need(o["value"] is None or (is_int(o["value"]) and o["value"] >= 0), f"{where}.value must be an integer or null")
    res = rec["result"]
    if need(isinstance(res, dict) and RESULT <= set(res) and set(res) <= RESULT | {"tiebreaks"},
            f"result fields must be {sorted(RESULT)} (+ tiebreaks)"):
        need(res["outcome"] in OUTCOMES, "result.outcome is not a valid outcome")
        need(is_int(res["counted"]) and res["counted"] >= 0, "result.counted must be a non-negative integer")
        need(isinstance(res["opened"], list) and len(res["opened"]) == 3 and all(is_int(v) for v in res["opened"]),
             "result.opened must be three integers")
        need((res["winner"] is None) == (res["outcome"] != "DECIDED"), "only DECIDED has a winner")
        need(res["winner"] is None or res["winner"] in cands, "result.winner must be a candidate")
        if "tiebreaks" in res:
            need(isinstance(res["tiebreaks"], list) and res["tiebreaks"]
                 and all(t in ("finalist-head-to-head", "runoff-score-total") for t in res["tiebreaks"]),
                 "result.tiebreaks must be a non-empty list of known tiebreaks")
    return problems


def _recount(man, counted_seqs, values):
    """Walk the toy-v1 STAR rules, asking for openings in the order the policy requires.

    values maps (target, slot) to the published value. Returns (result, required openings).
    """
    cands, slots, M = man["candidates"], man["slots"], len(counted_seqs)
    required = []

    def need(target, slot, reason):
        if all((t, s) != (target, slot) for t, s, _ in required):
            required.append((target, slot, reason))
        if (target, slot) not in values:
            raise Missing(f"{slot}" + (f" of ballot {target}" if target else "") + f" ({reason})")
        return values[(target, slot)]

    res = {"counted": M, "totals": None, "finalists": None, "runoff": None, "winner": None, "outcome": None}
    breaks = []

    def finish(outcome):
        res["outcome"] = outcome
        res["opened"] = [sum(1 for t, s, _ in required if t == 0 and s in cands),
                         sum(1 for t, s, _ in required if t == 0 and s not in cands),
                         len({t for t, _, _ in required if t})]
        if breaks:
            res["tiebreaks"] = breaks
        return res, required

    if M == 0:
        return finish("NO_BALLOTS")
    score = {c: need(0, c, "score") for c in cands}
    res["totals"] = [score[c] for c in cands]
    if None in score.values():
        return finish("INVALID_TALLY")

    def prefer(x, y, reason):
        if man["mode"] == "pairwise":
            first, second = sorted([x + ">" + y, y + ">" + x], key=slots.index)
            got = {first: need(0, first, reason), second: need(0, second, reason)}
            return got[x + ">" + y], got[y + ">" + x]
        table = {seq: {c: need(seq, c, reason) for c in cands} for seq in counted_seqs}
        if any(v is None for row in table.values() for v in row.values()):
            return None, None
        return (sum(row[x] > row[y] for row in table.values()),
                sum(row[y] > row[x] for row in table.values()))

    ranked = sorted(cands, key=lambda c: (-score[c], cands.index(c)))
    leaders = [c for c in ranked if score[c] == score[ranked[0]]]
    if len(leaders) > 2:
        return finish("UNSUPPORTED_TIE")
    if len(leaders) == 2:
        finalists = leaders
    else:
        group = [c for c in ranked[1:] if score[c] == score[ranked[1]]]
        if len(group) > 2:
            return finish("UNSUPPORTED_TIE")
        if len(group) == 2:
            breaks.append("finalist-head-to-head")
            a, b = prefer(group[0], group[1], "cutoff")
            if a is None or b is None or a + b > M:
                return finish("INVALID_TALLY")
            if a == b:
                return finish("UNRESOLVED_TIE")
            finalists = [ranked[0], group[0] if a > b else group[1]]
        else:
            finalists = ranked[:2]
    res["finalists"] = finalists
    a, b = prefer(finalists[0], finalists[1], "runoff")
    ok = a is not None and b is not None and a + b <= M
    res["runoff"] = [a, b, (M - a - b) if ok else None]
    if not ok:
        return finish("INVALID_TALLY")
    if a != b:
        res["winner"] = finalists[0] if a > b else finalists[1]
        return finish("DECIDED")
    breaks.append("runoff-score-total")
    x, y = score[finalists[0]], score[finalists[1]]
    if x == y:
        return finish("UNRESOLVED_TIE")
    res["winner"] = finalists[0] if x > y else finalists[1]
    return finish("DECIDED")


def audit_record(rec) -> dict:
    au = Auditor()
    try:
        problems = _structure(rec, au)
    except (TypeError, KeyError, AttributeError, ValueError) as e:  # never crash on malformed input
        problems = [f"malformed record ({type(e).__name__})"]
    private_fail = any(c["status"] == "FAIL" for c in au.checks)
    if problems:
        for msg in problems:
            au.add("A01", "structure", "record", "FAIL", msg)
    else:
        au.add("A01", "structure", "record", "PASS",
               "Fields, shapes, group parameters, group elements and the joint key are well formed.")
    if problems or private_fail:
        man = rec.get("manifest", {}) if isinstance(rec, dict) else {}
        man = man if isinstance(man, dict) else {}
        skipped = [("A02", "binding"), ("A03", "disposition"), ("A04", "challenge"), ("A05", "addition"),
                   ("A06", "opening-policy"), ("A07", "arithmetic"), ("A08", "recount")]
        if man.get("proofs") is True:
            skipped.insert(2, ("A10", "validity"))
        for cid, scope in skipped:
            au.add(cid, scope, "record", "NOT_APPLICABLE", "Skipped because the structure check failed.")
        _coverage(au, man)
        return _finish(au, rec, man)
    try:
        _checks(rec, au)
    except (TypeError, KeyError, AttributeError, ValueError, IndexError) as e:
        au.add("A01", "structure", "record", "FAIL", f"malformed record ({type(e).__name__}: {e})")
    _coverage(au, rec["manifest"])
    return _finish(au, rec, rec["manifest"])


def _checks(rec, au):
    man = rec["manifest"]
    p, q, g, h = man["p"], man["q"], man["g"], man["joint_h"]
    eg = man.get("form") == "electionguard"
    base = h if eg else g
    cands, slots = man["candidates"], man["slots"]
    n = len(cands)

    # A01 joint key ------------------------------------------------------------------------
    joint = product((row[1] for row in man["trustees"]), p)
    au.add("A01", "structure", "joint key", "PASS" if joint == h else "FAIL",
           "The product of the trustee keys must equal joint_h.", h, joint)

    # A02 binding --------------------------------------------------------------------------
    mh = sha256_hex(canonical(man))
    au.add("A02", "binding", "manifest", "PASS" if mh == rec["manifest_hash"] else "FAIL",
           "SHA-256 of the canonical manifest.", rec["manifest_hash"], mh)
    for b in rec["ballots"]:
        d = ballot_hash(rec["manifest_hash"], b["seq"], b["pairs"])
        ok = d == b["hash"] and receipt_code(d) == b["code"]
        au.add("A02", "binding", f"ballot {b['seq']}", "PASS" if ok else "FAIL",
               "Ballot digest and receipt code recomputed from the locks. A voter's own receipt can be compared "
               "here; the hash commits before the decision, so it does not authenticate the final state.",
               b["hash"], d)

    # A03 disposition ----------------------------------------------------------------------
    counted = [b for b in rec["ballots"] if b["state"] == "COUNTED"]
    M = len(counted)
    by_state = {s: sum(b["state"] == s for b in rec["ballots"]) for s in sorted(STATES)}
    misplaced = [b["seq"] for b in rec["ballots"] if ("reveal" in b) != (b["state"] == "CHALLENGED")]
    au.add("A03", "disposition", "reveal placement", "FAIL" if misplaced else "PASS",
           "Every CHALLENGED attempt must carry its disclosure, and no other attempt may."
           + (f" Wrong at seq {misplaced}." if misplaced else ""))
    au.add("A03", "disposition", "counted set", "PASS" if rec["result"]["counted"] == M else "FAIL",
           f"Counted set rebuilt from the final states: {by_state}.", rec["result"]["counted"], M)
    au.add("A03", "disposition", "capacity", "PASS" if 5 * M < q else "FAIL",
           "5M must stay below q so that no honest total wraps around.", f"5M < {q}", 5 * M)

    # A10 validity: the range proofs of every attempt ------------------------------------------
    if man.get("proofs") is True:
        _validity(rec, au, base)

    # A04 challenges -----------------------------------------------------------------------
    for b in rec["ballots"]:
        if "reveal" not in b:
            continue
        vals, rs = b["reveal"]["values"], b["reveal"]["nonces"]
        rebuilt = [list(lock(m, r, p, g, h, base)[:2]) for m, r in zip(vals, rs)]
        bad = [slots[k] for k in range(len(slots)) if rebuilt[k] != b["pairs"][k]]
        au.add("A04", "challenge", f"ballot {b['seq']} re-encryption", "FINDING" if bad else "PASS",
               "The disclosed values and nonces " + ("do not reproduce the lock, first at slot " + bad[0] + "."
                                                     if bad else "reproduce every lock."))
        problem = None
        for k in range(n):
            if not 0 <= vals[k] <= 5:
                problem = f"{slots[k]} = {vals[k]} is not a score from 0 to 5"
                break
        if problem is None and man["mode"] == "pairwise":
            for k in range(n, len(slots)):
                x, y = slots[k].split(">")
                want = int(vals[cands.index(x)] > vals[cands.index(y)])
                if vals[k] != want:
                    problem = f"{slots[k]} = {vals[k]} does not match the disclosed scores"
                    break
        au.add("A04", "challenge", f"ballot {b['seq']} semantics", "FINDING" if problem else "PASS",
               problem or "The disclosed values form a valid ballot.")
    if any("reveal" in b for b in rec["ballots"]):
        au.add("A04", "challenge", "voter intent", "NOT_VERIFIED",
               "Only the voter knows whether the disclosed scores are the ones they meant.")

    # A05 addition -------------------------------------------------------------------------
    for k, name in enumerate(slots):
        A = product((b["pairs"][k][0] for b in counted), p)
        B = product((b["pairs"][k][1] for b in counted), p)
        ok = [A, B] == rec["aggregates"][k]
        au.add("A05", "addition", name, "PASS" if ok else "FAIL",
               "Product of the COUNTED locks in this column.", rec["aggregates"][k], [A, B])

    # A07 arithmetic of every opening ----------------------------------------------------
    by_seq = {b["seq"]: b for b in rec["ballots"]}
    values = {}
    duplicates = []
    for o in rec["openings"]:
        t, slot = o["target"], o["slot"]
        key = (t, slot)
        if key in values:
            duplicates.append(key)
        what = slot if t == 0 else f"ballot {t} slot {slot}"
        k = slots.index(slot)
        if t == 0:
            pair = rec["aggregates"][k]
            bound = 5 * M if slot in cands else M
        else:
            b = by_seq.get(t)
            if b is None or b["state"] != "COUNTED" or slot not in cands:
                au.add("A07", "arithmetic", what, "FAIL", "An individual opening must target a COUNTED ballot's score slot.")
                values[key] = o["value"]
                continue
            pair, bound = b["pairs"][k], 5
        shares = o["shares"]
        if len(shares) != man["trustee_count"] or not all(in_group(s, p, q) for s in shares):
            au.add("A07", "arithmetic", what, "FAIL", "One contribution per trustee, each a group element, is required.",
                   man["trustee_count"], len(shares))
            values[key] = o["value"]
            continue
        D = product(shares, p)
        Y = pair[1] * inverse(D, p) % p
        k_found, _ = decode(Y, base, p, bound)
        if o["value"] is None:
            if k_found is None:
                au.add("A07", "arithmetic", what, "FAIL",
                       f"The unmasked value has no logarithm in 0..{bound}: an impossible tally.", f"0..{bound}", None)
            else:
                au.add("A07", "arithmetic", what, "FAIL", "Published as null, but it decodes.", None, k_found)
        else:
            ok = o["value"] == k_found
            au.add("A07", "arithmetic", what, "PASS" if ok else "FAIL",
                   f"Contributions multiply to {D}; unmasked {Y}; decoded within 0..{bound}.", o["value"], k_found)
        values[key] = o["value"]
    if duplicates:
        au.add("A06", "opening-policy", "duplicates", "FAIL", f"Opened more than once: {duplicates}.")
    if rec["openings"]:
        au.add("A07", "arithmetic", "trustee correctness", "NOT_VERIFIED",
               "No proof links a contribution to its trustee's key (L-06). The arithmetic is right given the contributions.")

    # A06 opening policy and A08 recount ----------------------------------------------------
    counted_seqs = [b["seq"] for b in counted]
    try:
        result, required = _recount(man, counted_seqs, values)
    except Missing as e:
        au.add("A06", "opening-policy", "missing opening", "FAIL", f"The count needs {e}, which was never published.")
        au.add("A08", "recount", "result", "NOT_APPLICABLE", "Skipped because a required opening is missing.")
        return
    published = [(o["target"], o["slot"], o["reason"]) for o in rec["openings"]]
    if published == required:
        au.add("A06", "opening-policy", "openings", "PASS",
               f"Exactly the {len(required)} openings the rules require, in order, and no others.")
    else:
        extra = [x for x in published if x not in required]
        missing = [x for x in required if x not in published]
        indiv = [x for x in published if x[0] != 0 and man["mode"] == "pairwise"]
        detail = []
        if indiv:
            detail.append(f"individual ballot openings in pairwise mode {indiv}")
        if extra:
            detail.append(f"extra {extra}")
        if missing:
            detail.append(f"missing {missing}")
        if not detail:
            detail.append("wrong order or reason")
        au.add("A06", "opening-policy", "openings", "FAIL", "; ".join(detail) + ".", required, published)
    for key in ("counted", "totals", "finalists", "runoff", "winner", "outcome", "opened", "tiebreaks"):
        want, got = result.get(key), rec["result"].get(key)
        au.add("A08", "recount", f"result.{key}", "PASS" if want == got else "FAIL",
               "Recomputed from the published openings with the auditor's own STAR rules.", want, got)


def _proof_problem(man, manifest_hash, seq, subject, R, pair, proof, base):
    """Verification 6 of ElectionGuard 2.1, written here independently of the device's code.

    For each branch j recompute a_j = g^v_j · a^c_j and b_j = h^v_j · (b / base^j)^c_j, hash them,
    and require c_0 + ... + c_R = c mod q.
    """
    p, q, g, h = man["p"], man["q"], man["g"], man["joint_h"]
    a, b = pair
    commitments = []
    for j, (c, v) in enumerate(zip(proof["c"], proof["v"])):
        shifted = b * inverse(pow(base, j, p), p) % p
        commitments.append([pow(g, v, p) * pow(a, c, p) % p, pow(h, v, p) * pow(shifted, c, p) % p])
    c = proof_challenge(manifest_hash, seq, subject, R, pair, commitments, q)
    total = sum(proof["c"]) % q
    if total != c:
        return f"its challenges add up to {total}, but the hash of its commitments gives c = {c}"
    return None


def _validity(rec, au, base):
    """A10: every attempt's range proofs and pair proofs, judged by the attempt's final state."""
    man = rec["manifest"]
    p, cands, slots = man["p"], man["candidates"], man["slots"]
    n = len(cands)
    for b in rec["ballots"]:
        rows = [(name, 5 if k < n else 1, b["pairs"][k], b["proofs"]["slots"][k]) for k, name in enumerate(slots)]
        if man["mode"] == "pairwise":
            t = 0
            for i in range(n):
                for j in range(i + 1, n):
                    x, y = cands[i], cands[j]
                    u, w = b["pairs"][slots.index(x + ">" + y)], b["pairs"][slots.index(y + ">" + x)]
                    rows.append((x + ">" + y + "+" + y + ">" + x, 1, [u[0] * w[0] % p, u[1] * w[1] % p],
                                 b["proofs"]["pairs"][t]))
                    t += 1
        problem = None
        for subject, R, pair, proof in rows:
            why = _proof_problem(man, rec["manifest_hash"], b["seq"], subject, R, pair, proof, base)
            if why:
                problem = f"the {'pair' if '+' in subject else 'range'} proof for {subject} fails: {why}"
                break
        what = f"ballot {b['seq']} proofs"
        state = b["state"]
        if problem is None:
            if state == "REJECTED" and man["rule_check"]:
                status, text = "NOT_VERIFIED", ("Every proof verifies, so the privileged rule check rejected it "
                                                "for a reason the public cannot see (L-15).")
            elif state == "REJECTED":
                status, text = "FAIL", "Every proof verifies and no rule check ran, so nothing justifies the rejection."
            else:
                status, text = "PASS", "Every range proof and pair proof verifies: each value is allowed."
        elif state == "COUNTED":
            status, text = "FAIL", f"A counted ballot must prove its values are allowed, but {problem}."
        elif state == "REJECTED":
            status, text = "PASS", f"The box was right to refuse it: {problem}."
        else:
            status, text = "FINDING", f"This device published an invalid proof: {problem}."
        au.add("A10", "validity", what, status, text)


def _coverage(au, man):
    proofs = man.get("proofs") is True
    if not proofs:
        validity = [("ballot validity",
                     "No range proofs: nothing public shows a counted ballot holds allowed values (L-05, L-15).")]
    elif man.get("mode") == "pairwise":
        validity = [("comparison consistency",
                     "Range proofs show each value is allowed, but nothing proves the comparisons match the scores (L-15).")]
    else:
        validity = []
    for subject, why in (
            *validity,
            ("trustee correctness", "No decryption proofs (L-06)."),
            ("board completeness", "Nobody can prove the board holds every cast ballot (L-08)."),
            ("eligibility", "No voter registration or signatures (L-08)."),
            ("voter intent", "Only voters know what they meant (L-09)."),
            ("privacy", "Tiny groups and recorded nonces: anyone with the fixture reads every vote (L-01, L-02)."),
            ("coercion resistance", "Receipts and challenges say nothing about a later cast; observation defeats privacy.")):
        au.add("A09", "coverage", subject, "NOT_VERIFIED", why)


def _finish(au, rec, man) -> dict:
    statuses = {c["status"] for c in au.checks}
    overall = "INCONSISTENT" if "FAIL" in statuses else (
        "CONSISTENT_WITH_FINDINGS" if "FINDING" in statuses else "CONSISTENT")
    outcome = None
    if isinstance(rec, dict) and isinstance(rec.get("result"), dict):
        outcome = rec["result"].get("outcome")
    return {"checks": au.checks, "overall": overall, "outcome": outcome,
            "limitations": public_limitations(man.get("mode", "pairwise"), man.get("form", "tutorial"),
                                              man.get("proofs") is True)}


def exit_code(audit: dict) -> int:
    return 3 if audit["overall"] == "INCONSISTENT" else 0
