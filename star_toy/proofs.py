"""Range proofs: the device shows that each locked value is allowed, without revealing it.

This is the disjunctive Chaum-Pedersen proof (Cramer, Damgard, Schoenmakers) of ElectionGuard 2.1
§3.3.7, eqs. 57-61, written for both ciphertext forms a = g^r, b = base^m · h^r. The base is g in
the tutorial form and h (K on the study pages) in the ElectionGuard form, where every formula
below is exactly the one on the page.

To prove "m is one of 0, 1, ..., R" the device makes one branch per candidate value j:

- for the true value m it commits honestly: (a_m, b_m) = (g^u_m, h^u_m);
- for every other j it picks the challenge c_j first and simulates:
  (a_j, b_j) = (g^u_j, h^u_j · base^((m - j)·c_j));
- the hash of all commitments gives c, and the real branch gets c_m = c - (the other c_j);
- every response is v_j = u_j - c_j·r mod q. The proof is (c_0, ..., c_R, v_0, ..., v_R).

Only one branch can be simulated after the hash, so a device whose value is outside 0..R has
no real branch and its challenges add up to c only by a 1-in-q accident (L-01).

Producer side only: the auditor (audit.py) checks proofs with its own code.
"""
from itertools import combinations

from .record import canonical, proof_challenge, sha256_hex

RANDOMNESS_DOMAIN = "star-toy/proof-randomness/v1"
SCORE_RANGE = 5   # a score is 0..5
BIT_RANGE = 1     # a comparison, and the two comparisons of a pair together, are 0 or 1


def derived(q: int, manifest_hash: str, seq: int, subject: str, r: int, kind: str, j: int) -> int:
    """Proof randomness, derived from the slot's own nonce r (shortcut L-02).

    A real device draws every u_j and simulated c_j at random. Deriving them from r keeps each
    run reproducible byte for byte, as the prerecorded nonces do.
    """
    return int(sha256_hex(canonical([RANDOMNESS_DOMAIN, manifest_hash, seq, subject, kind, j, r])), 16) % q


def commitment(j: int, m: int, u: int, c: int, p: int, q: int, g: int, h: int, base: int):
    """(a_j, b_j) = (g^u, h^u · base^((m - j)·c)) (eqs. 57-58). For j = m this is (g^u, h^u)."""
    return pow(g, u, p), pow(h, u, p) * pow(base, (m - j) * c % q, p) % p


def prove(pair, m: int, r: int, R: int, us, cs, challenge, p: int, q: int, g: int, h: int, base: int):
    """Prove that pair = (a, b) locks a value in 0..R. m is the locked value, r its nonce.

    us and cs hold R + 1 numbers each; cs[m] is not used (the real branch takes what is left).
    challenge(commitments) returns c. Returns (proof, commitments, c), proof = {"c": [...], "v": [...]}.
    """
    real = m if 0 <= m <= R else None
    cj = [0 if j == real else cs[j] % q for j in range(R + 1)]
    commitments = [commitment(j, m, us[j] % q, cj[j], p, q, g, h, base) for j in range(R + 1)]
    c = challenge(commitments)
    if real is not None:
        cj[real] = (c - sum(cj[j] for j in range(R + 1) if j != real)) % q
    v = [(us[j] - cj[j] * r) % q for j in range(R + 1)]
    return {"c": cj, "v": v}, commitments, c


def recompute(pair, proof, p: int, q: int, g: int, h: int, base: int):
    """The verifier's commitments: a_j = g^v_j · a^c_j and b_j = h^v_j · b^c_j · base^(-j·c_j) (Verification 6)."""
    a, b = pair
    return [(pow(g, v, p) * pow(a, c, p) % p, pow(h, v, p) * pow(b, c, p) * pow(base, -j * c % q, p) % p)
            for j, (c, v) in enumerate(zip(proof["c"], proof["v"]))]


def problem(pair, R: int, proof, challenge, p: int, q: int, g: int, h: int, base: int):
    """None if the proof verifies, otherwise the reason in plain words."""
    cs, vs = proof["c"], proof["v"]
    if len(cs) != R + 1 or len(vs) != R + 1 or not all(0 <= x < q for x in cs + vs):
        return f"it must hold {R + 1} challenges and {R + 1} responses below q"
    c = challenge(recompute(pair, proof, p, q, g, h, base))
    total = sum(cs) % q
    if total != c:
        return f"its challenges add up to {total}, but the hash of its commitments gives c = {c}"
    return None


# ---------------------------------------------------------------------------------------------
# Whole ballots
# ---------------------------------------------------------------------------------------------

def statements(candidates, slots, pairs, values=None, nonces=None, q=None):
    """Everything one ballot must prove, as (subject, R, pair, value, nonce) rows.

    One row per slot (scores 0..5, comparisons 0..1), then one per candidate pair in pairwise mode:
    the product of the two directions locks their sum, which must be 0 or 1 (the contest limit of
    ElectionGuard eq. 62, with L = 1). Its nonce is the sum of the two nonces.
    """
    rows = []
    n = len(candidates)
    for k, name in enumerate(slots):
        m = values[k] if values else None
        r = nonces[k] if nonces else None
        rows.append((name, SCORE_RANGE if k < n else BIT_RANGE, pairs[k], m, r))
    if len(slots) > n:
        for x, y in combinations(candidates, 2):
            i, j = slots.index(f"{x}>{y}"), slots.index(f"{y}>{x}")
            combined = [pairs[i][0] * pairs[j][0], pairs[i][1] * pairs[j][1]]  # reduced mod p by the caller
            m = values[i] + values[j] if values else None
            r = (nonces[i] + nonces[j]) % q if nonces else None
            rows.append((f"{x}>{y}+{y}>{x}", BIT_RANGE, combined, m, r))
    return rows


def _reduce(pair, p):
    return [pair[0] % p, pair[1] % p]


def prove_ballot(manifest_hash, seq, candidates, slots, pairs, values, nonces, p, q, g, h, base):
    """The device's proofs for one locked ballot, with a note per statement for the lesson."""
    out = {"slots": [], "pairs": []}
    notes = []
    for subject, R, pair, m, r in statements(candidates, slots, pairs, values, nonces, q):
        pair = _reduce(pair, p)
        us = [derived(q, manifest_hash, seq, subject, r, "u", j) for j in range(R + 1)]
        cs = [derived(q, manifest_hash, seq, subject, r, "c", j) for j in range(R + 1)]

        def challenge(commitments, subject=subject, R=R, pair=pair):
            return proof_challenge(manifest_hash, seq, subject, R, pair, commitments, q)
        proof, _, c = prove(pair, m, r, R, us, cs, challenge, p, q, g, h, base)
        out["pairs" if "+" in subject else "slots"].append(proof)
        notes.append((subject, R, m, proof, c))
    return out, notes


def ballot_problem(manifest_hash, seq, candidates, slots, pairs, proofs, p, q, g, h, base):
    """What the box checks before it accepts a cast: None, or the first proof that fails and why."""
    rows = statements(candidates, slots, pairs)
    given = proofs["slots"] + proofs["pairs"]
    if len(given) != len(rows):
        return f"the ballot carries {len(given)} proofs instead of {len(rows)}"
    for (subject, R, pair, _, _), proof in zip(rows, given):
        pair = _reduce(pair, p)

        def challenge(commitments, subject=subject, R=R, pair=pair):
            return proof_challenge(manifest_hash, seq, subject, R, pair, commitments, q)
        why = problem(pair, R, proof, challenge, p, q, g, h, base)
        if why:
            kind = "pair proof" if "+" in subject else "range proof"
            return f"the {kind} for {subject} fails: {why}"
    return None
