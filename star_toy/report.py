"""public.txt: the public record and its audit in plain words. Only public evidence appears here."""


def public_text(record: dict, audit: dict) -> str:
    man, res = record["manifest"], record["result"]
    eg = man.get("form") == "electionguard"
    cands = man["candidates"]
    L = []
    L.append(f"STAR toy • public report • {man['id']} • {man['title']}")
    L.append("Synthetic teaching data. The numbers are tiny: anyone can recover every vote (L-01).")
    L.append("")
    L.append("Election")
    form = "ElectionGuard form: a = g^r, b = h^(m+r)" if eg else "tutorial form: a = g^r, b = g^m · h^r"
    L.append(f"  group p = {man['p']}, q = {man['q']}, g = {man['g']} ({form})")
    L.append(f"  candidates {' '.join(cands)}, mode {man['mode']}, rule check {'on' if man['rule_check'] else 'off'}, "
             f"{'range proofs on, ' if man.get('proofs') else ''}tie policy {man['tie_policy']}")
    L.append("  trustees " + ", ".join(f"{tid} h = {hi}" for tid, hi in man["trustees"]) + f"; joint key h = {man['joint_h']}")
    L.append(f"  slots {', '.join(man['slots'])}")
    L.append(f"  manifest hash {record['manifest_hash']}")
    L.append("")
    L.append("Bulletin board (receipt view: what a voter can look up)")
    refused = {c["subject"]: c["explanation"] for c in audit["checks"]
               if c["id"] == "A10" and c["subject"].endswith(" proofs")}
    for b in record["ballots"]:
        why = refused.get(f"ballot {b['seq']} proofs") if b["state"] == "REJECTED" else None
        L.append(f"  seq {b['seq']:>3}  {b['code']}  {b['state']}" + (f"  ({why})" if why else ""))
    reveals = [b for b in record["ballots"] if "reveal" in b]
    if reveals:
        L.append("")
        L.append("Challenge disclosures (challenge view)")
        for b in reveals:
            L.append(f"  seq {b['seq']}: values {b['reveal']['values']}, nonces {b['reveal']['nonces']}")
    L.append("")
    L.append("Encrypted totals (product of the COUNTED locks in each column)")
    for name, (A, B) in zip(man["slots"], record["aggregates"]):
        L.append(f"  {name:<4} ({A},{B})")
    L.append("")
    L.append("Openings (contributions in roster order)")
    if not record["openings"]:
        L.append("  none")
    for o in record["openings"]:
        what = o["slot"] if o["target"] == 0 else f"ballot {o['target']} slot {o['slot']}"
        value = "null (out of range)" if o["value"] is None else o["value"]
        L.append(f"  {what:<16} {o['reason']:<7} shares {','.join(map(str, o['shares']))} → {value}")
    L.append("")
    L.append("Result")
    if res["totals"] is not None:
        L.append("  totals " + ", ".join(f"{c} {'null' if t is None else t}" for c, t in zip(cands, res["totals"])))
    if res["finalists"]:
        f0, f1 = res["finalists"]
        L.append(f"  finalists {f0}, {f1}")
        if res["runoff"]:
            a, b, none = ("null" if v is None else v for v in res["runoff"])
            L.append(f"  runoff {f0} {a}, {f1} {b}, no preference {none}")
    if res.get("tiebreaks"):
        L.append(f"  tiebreaks {', '.join(res['tiebreaks'])}")
    L.append(f"  outcome {res['outcome']}" + (f", winner {res['winner']}" if res["winner"] else ", no winner"))
    s, d, n = res["opened"]
    L.append(f"  opened {s} score totals, {d} comparison totals, {n} individual cast ballots")
    L.append("")
    counts = {}
    for c in audit["checks"]:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    L.append(f"Audit of this record alone: {audit['overall']} ("
             + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + ")")
    for c in audit["checks"]:
        if c["status"] in ("FAIL", "FINDING"):
            L.append(f"  {c['id']} {c['status']} {c['subject']}: {c['explanation']}")
    L.append("  Not verified by anyone reading this record:")
    for c in audit["checks"]:
        if c["status"] == "NOT_VERIFIED":
            L.append(f"    {c['subject']}: {c['explanation']}")
    L.append("")
    L.append("Shortcuts in this toy and what they cost")
    for item in audit["limitations"]:
        L.append(f"  {item['id']} ({item['when']}): {item['consequence']}")
    return "\n".join(L) + "\n"
