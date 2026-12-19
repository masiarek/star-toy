"""The shortcut register: every place where the toy differs from a real election.

Each entry is shown at the step it affects (lesson), logged as an event (private trace),
and listed with its consequence in public.txt and audit.json.
"""

SHORTCUTS = {
    "L-01": dict(
        when="Parameters",
        told="Small numbers let us check every step by hand. They provide no practical secrecy.",
        normal="A group with a 3072- or 4096-bit p (ElectionGuard 2.1 uses a 4096-bit p).",
        toy="p below 2^32: 2039 in the tutorial, 59183 on the ElectionGuard study pages.",
        reason="Every power and product can be checked with a calculator.",
        consequence="Anyone can compute discrete logarithms and recover every key and vote.",
        check="A09"),
    "L-02": dict(
        when="Each lock",
        told="Nonces are prerecorded per slot for replay. Anyone with those values can test the selections.",
        normal="A fresh, unpredictable nonce for every encryption, kept secret by the device.",
        toy="Every nonce is read from the fixture, one per slot.",
        reason="Runs replay exactly and you can recompute every lock.",
        consequence="Nonce generation and secrecy cannot be verified from the record.",
        check="A09"),
    "L-03": dict(
        when="Private trace",
        told="Secret display teaches the calculation. Sharing this trace discloses votes and keys.",
        normal="Secrets never leave their owner.",
        toy="--show-secrets prints scores, nonces and private exponents.",
        reason="Seeing the secret values is how the calculation is learned.",
        consequence="The record cannot show whether the operator enabled secret logging.",
        check="A09"),
    "L-04": dict(
        when="Key setup and decisions",
        told="One process plays every role. Private keys and future actions are prewritten. Separation is simulated.",
        normal="Separate guardians, each proving it knows its private key (Schnorr proof).",
        toy="One program holds every private exponent and every voter decision.",
        reason="One file is a whole election.",
        consequence="No proof of key possession: a rogue key would not be caught.",
        check="A09"),
    "L-05": dict(
        when="Cast",
        told="Semantic checking is absent or uses privileged plaintext. Neither produces a public validity proof.",
        normal="A zero-knowledge range proof shows each value is allowed without revealing it.",
        toy="No check (rule_check = false) or a privileged plaintext check (rule_check = true). "
            "Set proofs = true for public range proofs instead.",
        reason="Proofs are optional: compare S6b (privileged check) with S11b (proofs).",
        consequence="No public evidence that a cast ballot holds allowed values.",
        check="A09"),
    "L-06": dict(
        when="Opening",
        told="The auditor checks arithmetic given the supplied contributions. Correct use of private keys remains unproved.",
        normal="Each guardian proves its contribution is correct (Chaum-Pedersen proof).",
        toy="Contributions are published without proofs.",
        reason="Opening stays one power per trustee.",
        consequence="Trustee correctness is NOT_VERIFIED.",
        check="A07"),
    "L-07": dict(
        when="Trustee request",
        told="Every trustee is required. There is no recovery quorum.",
        normal="A quorum, such as any 2 of 3 guardians, can open (threshold keys).",
        toy="All trustees must contribute to every opening.",
        reason="No polynomials or Lagrange weights needed yet.",
        consequence="One missing trustee blocks every opening.",
        check="A07"),
    "L-08": dict(
        when="Commit and close",
        told="No eligibility checks, signatures or independently witnessed board. Completeness is assumed.",
        normal="Eligibility checks, signed ballots and a witnessed public bulletin board.",
        toy="Attempts are accepted as listed; the board is a local file.",
        reason="The lesson is about counting, not registration.",
        consequence="Nobody can prove that the board holds every cast ballot.",
        check="A09"),
    "L-09": dict(
        when="Challenge and receipt",
        told="Scripted decisions illustrate a choice. They cannot demonstrate real voter freedom or unpredictability.",
        normal="The voter decides freely, after the device has committed to the ballot.",
        toy="Decisions are prewritten; the device code never reads them before it commits.",
        reason="Scenarios replay exactly.",
        consequence="Voter intent and freedom are NOT_VERIFIED.",
        check="A04"),
    "L-10": dict(
        when="Decode",
        told="A bounded table works for small totals. Wraparound loses information.",
        normal="The same idea with a precomputed table or baby-step giant-step.",
        toy="Try 1, base, base^2, ... up to the largest honest total.",
        reason="Totals are tiny.",
        consequence="A value outside the bound is reported as failed (null).",
        check="A07"),
    "L-11": dict(
        when="Finalist selection",
        told="Only the stated tie policy is implemented. Unresolved cases stop.",
        normal="The full STAR tie-breaking rules.",
        toy="toy-v1: one head-to-head for a two-way cutoff tie, then score total in the runoff.",
        reason="The count stays deterministic: no lottery.",
        consequence="Other ties end with UNRESOLVED_TIE or UNSUPPORTED_TIE.",
        check="A08"),
    "L-12": dict(
        when="Contest setup",
        told="One complete score vector per attempt, one seat, limited sizes.",
        normal="Many contests, seats and ballot styles.",
        toy="One single-winner STAR contest, 2-5 candidates, scores 0-5.",
        reason="One contest is enough to show the idea.",
        consequence="Nothing is claimed about larger elections.",
        check="A09"),
    "L-13": dict(
        when="Load",
        told="Trusted synthetic input only. No operational deployment.",
        normal="Real voters, audited software and hardware.",
        toy="A fixture file with fictional votes.",
        reason="Teaching.",
        consequence="Never use this program for a real vote.",
        check="A09"),
    "L-14": dict(
        when="Scores-mode comparison",
        told="Opening each ballot demonstrates the privacy cost of this baseline.",
        normal="Never open an individual cast ballot.",
        toy="To find runoff preferences, open every counted score vector.",
        reason="Shows why pairwise counters are needed.",
        consequence="Every cast score becomes public.",
        check="A06"),
    "L-15": dict(
        when="Pairwise comparison",
        told="Device-precomputed comparisons enable addition. Unproved comparisons can be wrong.",
        normal="Comparisons proved consistent with the scores.",
        toy="The device computes A>B, B>A, ... before encryption, without proof.",
        reason="The server can add comparisons exactly like scores.",
        consequence="A wrong comparison can look plausible and change the winner.",
        check="A09"),
    "L-16": dict(
        when="Configure, ElectionGuard form only",
        told="Only the ciphertext form (g^xi, K^(sigma+xi)) follows ElectionGuard 2.1. Its hashes, derived nonces, encrypted ballot nonce, confirmation codes and record are not implemented.",
        normal="ElectionGuard 2.1 in full.",
        toy="ElectionGuard ciphertexts inside the toy's own record.",
        reason="Reproduces the numbers on the ElectionGuard study pages.",
        consequence="No compatibility with ElectionGuard verifiers.",
        check="A09"),
}


def public_limitations(mode: str, form: str, proofs: bool = False) -> list[dict]:
    """The shortcuts a reader of the public record must know about, with their consequences."""
    ids = ["L-01", "L-02", "L-03", "L-04", "L-05", "L-06", "L-07", "L-08", "L-09",
           "L-10", "L-11", "L-12", "L-13", "L-14" if mode == "scores" else "L-15"]
    if proofs:
        ids.remove("L-05")  # range proofs replace it
    if form == "electionguard":
        ids.append("L-16")
    out = []
    for sid in ids:
        s = SHORTCUTS[sid]
        text = s["consequence"]
        if sid == "L-03":
            text = "Unknown from the record: " + text[0].lower() + text[1:]
        out.append({"id": sid, "when": s["when"], "consequence": text})
    return out
