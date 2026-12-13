"""Command line: demo, params check, run, run --all, audit, replay, chance.

Exit codes: 0 expectations met (or audit consistent), 1 expectation mismatch,
2 invalid input / opening unavailable / I/O failure, 3 inconsistent public evidence.
"""
import argparse
import sys
from pathlib import Path

from .arith import group_problems
from .audit import audit_record, exit_code as audit_exit
from .election import CapacityError, LifecycleError, plain_star, run_election, semantic_problem
from .fixture import FixtureError, load_fixture, slot_names
from .record import RecordFormatError, canonical, read_public, write_json, write_text
from .report import public_text

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_DIR = ROOT / "expected"
DEMO_FIXTURE = ROOT / "scenarios" / "S2.toml"


def err(msg: str):
    print(msg, file=sys.stderr)


def lesson_text(run, level, show_secrets) -> str:
    fx = run.fixture
    if show_secrets:
        head = (f"SECRET • SYNTHETIC DATA • private lesson for {fx.id}\n"
                f"Sharing this file discloses every vote and key (L-03).\n")
    else:
        head = f"PRIVATE LESSON • {fx.id} • secret values hidden (rerun with --show-secrets to see them)\n"
    return head + "\n" + run.trace.render(level, show_secrets)


def summary_line(run) -> str:
    fx = run.fixture
    if run.record is None:
        return f"{fx.id}: INCOMPLETE ({run.incomplete}), exit 2"
    res = run.record["result"]
    test = "-" if not fx.expect else ("PASS" if all(e["ok"] for e in run.expectations) else "FAIL")
    return (f"{fx.id}: counted {res['counted']}, {res['outcome']}, winner {res['winner'] or '-'}, "
            f"audit {run.audit['overall']}, test {test}, exit {run.exit_code}")


def simulate(path, absent=()):
    """Load and run one fixture. Returns (run, None) or (None, exit_code) after printing the error."""
    try:
        fx = load_fixture(path)
    except FixtureError as e:
        for problem in e.problems:
            err(f"{e.source}: {problem}")
        return None, 2
    try:
        return run_election(fx, absent), None
    except (CapacityError, LifecycleError) as e:
        err(f"{path}: {e}")
        return None, 2


def write_outputs(run, out: Path, level: str, show_secrets: bool):
    out = out.resolve()
    if out == EXPECTED_DIR or EXPECTED_DIR in out.parents:
        raise OSError(f"refusing to write inside {EXPECTED_DIR}: the reference records there are never overwritten")
    private = out / "private"
    private.mkdir(parents=True, exist_ok=True)
    write_text(private / "lesson.txt", lesson_text(run, level, show_secrets))
    trace_file = private / "private-trace.jsonl"
    if show_secrets:
        write_text(trace_file, run.trace.jsonl())
    elif trace_file.exists():
        trace_file.unlink()  # a stale secret trace from an earlier --show-secrets run
    if run.record is not None:
        write_json(out / "public.json", run.record)
        write_json(out / "audit.json", run.audit)
        write_text(out / "public.txt", public_text(run.record, run.audit))


def cmd_run(args) -> int:
    if args.all:
        return cmd_run_all(args)
    if not args.fixture or not args.out:
        err("usage: star-toy run FIXTURE --out DIR   (or: star-toy run --all DIR --out DIR)")
        return 2
    run, code = simulate(args.fixture, args.absent)
    if run is None:
        return code
    if not args.quiet:
        print(lesson_text(run, args.trace, args.show_secrets))
    try:
        write_outputs(run, Path(args.out), args.trace, args.show_secrets)
    except OSError as e:
        err(f"cannot write outputs: {e}")
        return 2
    for e in run.expectations:
        if not e["ok"]:
            print(f"  expectation {e['field']}: expected {e['expected']!r}, got {e['actual']!r}")
    print(summary_line(run))
    return 2 if run.record is None else run.exit_code


def cmd_run_all(args) -> int:
    folder = Path(args.all)
    files = sorted(folder.glob("*.toml"))
    if not files:
        err(f"no .toml fixtures in {folder}")
        return 2
    ids = {}
    for f in files:
        try:
            fx = load_fixture(f)
        except FixtureError:
            continue
        if fx.id in ids:
            err(f"duplicate scenario id {fx.id!r} in {ids[fx.id].name} and {f.name}")
            return 2
        ids[fx.id] = f
    worst = 0
    for f in files:
        run, code = simulate(f)
        if run is None:
            print(f"{f.name}: invalid, exit {code}")
            worst = max(worst, code)
            continue
        try:
            write_outputs(run, Path(args.out) / run.fixture.id, args.trace, args.show_secrets)
        except OSError as e:
            err(f"cannot write outputs for {f.name}: {e}")
            worst = max(worst, 2)
            continue
        if not args.quiet:
            for e in run.expectations:
                if not e["ok"]:
                    print(f"  {f.name}: expectation {e['field']}: expected {e['expected']!r}, got {e['actual']!r}")
        print(f"{f.name:<14} " + summary_line(run))
        worst = max(worst, 2 if run.record is None else run.exit_code)
    return worst


def cannot_read(path, e) -> None:
    """Report an unreadable record; for a missing one, say which command writes it."""
    msg = f"cannot read {path}: {e.strerror or e}"
    if isinstance(e, FileNotFoundError):
        folder = Path(path).parent if Path(path).parent.name else Path("out/S2")
        guess = ROOT / "scenarios" / f"{folder.name}.toml"
        fixture = f"scenarios/{guess.name}" if guess.exists() else "scenarios/S2.toml"
        msg += ("\n  'run' writes the public record. Run the election first, for example:"
                f"\n  ./star-toy run {fixture} --out {folder}")
    err(msg)


def cmd_audit(args) -> int:
    try:
        rec = read_public(args.public)
    except OSError as e:
        cannot_read(args.public, e)
        return 2
    except RecordFormatError as e:
        print(f"A01 FAIL file: {e}")
        print("Audit: INCONSISTENT")
        return 3
    audit = audit_record(rec)
    for c in audit["checks"]:
        if c["status"] in ("FAIL", "FINDING") or args.verbose:
            print(f"{c['id']} {c['status']:<14} {c['subject']}: {c['explanation']}")
    counts = {}
    for c in audit["checks"]:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    print(f"Audit: {audit['overall']} (" + ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
          + f"); outcome {audit['outcome']}")
    if args.out:
        write_json(Path(args.out), audit)
    return audit_exit(audit)


def _first_difference(a, b, path="$"):
    if type(a) is not type(b):
        return path
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}"
            d = _first_difference(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path} (length {len(a)} vs {len(b)})"
        for i, (x, y) in enumerate(zip(a, b)):
            d = _first_difference(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else path


def cmd_replay(args) -> int:
    run, code = simulate(args.fixture)
    if run is None:
        return code
    if run.record is None:
        err(f"replay incomplete: {run.incomplete}")
        return 2
    try:
        data = Path(args.public).read_bytes()
        published = read_public(args.public)
    except OSError as e:
        cannot_read(args.public, e)
        return 2
    except RecordFormatError as e:
        print(f"public consistency: FAIL ({e})")
        return 3
    fx, cands, n = run.fixture, run.fixture.candidates, len(run.fixture.candidates)
    mine = (canonical(run.record) + "\n").encode("ascii")
    rows = []
    if data == mine:
        rows.append(("reproducibility", "PASS", "the fixture reproduces the record byte for byte"))
    else:
        where = _first_difference(run.record, published)
        rows.append(("reproducibility", "FAIL", f"the fixture does not reproduce the record; first difference at {where}"))
    counted = [a for a in run.attempts if a.state == "COUNTED"]
    totals, decision = plain_star([a.spec.scores for a in counted], n)
    intent_winner = cands[decision["winner"]] if decision["winner"] is not None else None
    pub = published.get("result", {}) if isinstance(published, dict) else {}
    same = pub.get("winner") == intent_winner and pub.get("outcome") == decision["outcome"] and pub.get("totals") == totals
    rows.append(("voter intent", "PASS" if same else "FAIL",
                 f"intended scores of the counted ballots give totals {totals}, {decision['outcome']}, winner "
                 f"{intent_winner or '-'}; the record says {pub.get('totals')}, {pub.get('outcome')}, winner {pub.get('winner') or '-'}"))
    invalid = [f"{a.seq} ({semantic_problem(a.encoded, cands, fx.mode)})" for a in counted
               if semantic_problem(a.encoded, cands, fx.mode)]
    rows.append(("ballot validity", "FAIL" if invalid else "PASS",
                 "counted ballots with invalid encoded values: " + ", ".join(invalid) if invalid
                 else "every counted ballot encodes allowed, consistent values"))
    audit = audit_record(published)
    rows.append(("public consistency", "PASS" if audit["overall"] != "INCONSISTENT" else "FAIL",
                 f"audit of the record alone: {audit['overall']}"))
    rows.append(("outcome", "PASS" if pub.get("winner") == intent_winner and pub.get("outcome") == decision["outcome"] else "FAIL",
                 "the published outcome is what the counted voters meant" if pub.get("winner") == intent_winner
                 else "the published outcome differs from what the counted voters meant"))
    for name, verdict, why in rows:
        print(f"{name:<19} {verdict:<5} {why}")
    if args.show_secrets:
        for a in run.attempts:
            print(f"  attempt {a.seq} {a.spec.label}: intended {a.intended}, encoded {a.encoded}, {a.state}")
    print("This replay uses private inputs. It is a privileged exercise, not a public cryptographic proof.")
    return 0 if rows[0][1] == "PASS" else 1


def cmd_params(args) -> int:
    p, q, g = args.p, args.q, args.g
    problems = group_problems(p, q, g)
    if problems:
        for msg in problems:
            print(f"invalid: {msg}")
        return 2
    budget = q - 1
    limit = budget // 5
    print("GROUP PARAMETERS — PASS")
    print(f"  p = {p}  (prime modulus)")
    print(f"  q = {q}  (prime order, the number of steps before powers repeat)")
    print(f"  g = {g}  (generator)")
    print(f"  p − 1 = {(p - 1) // q} × {q} and {g}^{q} mod {p} = 1.")

    print("\n1. SCORE LIMIT — counted ballots")
    print("  Each voter can give one candidate up to 5 points.")
    print(f"  Totals 0 through {budget} are distinct. A total of {q} looks like 0.")
    print(f"  With M counted ballots, require 5M < {q}. Maximum M = {limit}.")
    print(f"  {limit} × 5 = {5 * limit}  OK")
    print(f"  {limit + 1} × 5 = {5 * (limit + 1)}  WRAPS to {5 * (limit + 1) % q}")

    print("\n2. NONCE LIMIT — all ballot attempts")
    print(f"  The toy uses each nonce from 1 to {budget} at most once.")
    print("  Each encrypted score or comparison uses one nonce, even for zero.")
    print("  With 3 candidates, pairwise mode uses 3 scores + 6 comparisons = 9.")
    print(f"  {budget} ÷ 9 gives {budget // 9} complete attempts with {budget % 9} unused nonces.")
    print("  Challenged ballots use nonces but add no points.")
    print("\n  Candidates  Mode       Nonces/attempt  Max attempts  Max counted")
    for n in range(2, 6):
        for mode in ("scores", "pairwise"):
            cost = len(slot_names("ABCDE"[:n], mode))
            attempts = budget // cost
            print(f"  {n:>10}  {mode:<8}  {cost:>14}  {attempts:>12}  {min(limit, attempts):>11}")
    print("  Max counted uses the smaller limit, assuming every attempt counts.")
    print("\nLEARN MORE")
    guide = "https://github.com/masiarek/star-toy/blob/main/LESSONS.md"
    print(f"  L-02  Nonces      {guide}#l-02")
    print(f"  L-10  Wraparound  {guide}#l-10")
    return 0


def cmd_chance(args) -> int:
    c = args.c
    if not 0 < c < 1:
        err("the challenge rate must be between 0 and 1")
        return 2
    for n in args.n:
        print(f"{n} faulty attempts, each challenged with chance {c:g}: at least one caught = "
              f"1 - {1 - c:g}^{n} = {100 * (1 - (1 - c) ** n):.1f}%")
    print("This assumes independent, unpredictable challenges. Scripted (predetermined) choices give no such guarantee.")
    return 0


def cmd_learn(args) -> int:
    from .learn import runoff_lesson

    print(runoff_lesson(args.reveal))
    return 0


def cmd_demo(args) -> int:
    run, code = simulate(DEMO_FIXTURE)
    if run is None:
        return code
    print(lesson_text(run, args.trace, True))
    print(summary_line(run))
    return run.exit_code


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="star-toy", description="A toy for learning homomorphic vote counting "
                                 "with STAR voting. Totally insecure, for learning only.")
    sub = ap.add_subparsers(dest="command", required=True)

    lesson = sub.add_parser("learn", help="predict two STAR runoffs with identical score totals")
    lesson.add_argument("--reveal", action="store_true", help="show the worked answers")
    lesson.set_defaults(func=cmd_learn)

    d = sub.add_parser("demo", help="run the built-in S2 scenario and print its full lesson with every secret shown "
                                       "(synthetic data; writes nothing). 'run' hides secrets unless --show-secrets")
    d.add_argument("--trace", choices=("summary", "steps", "full"), default="full")
    d.set_defaults(func=cmd_demo)

    pc = sub.add_parser("params", help="check a group: star-toy params check P Q G")
    pc.add_argument("check", choices=("check",))
    pc.add_argument("p", type=int)
    pc.add_argument("q", type=int)
    pc.add_argument("g", type=int)
    pc.set_defaults(func=cmd_params)

    r = sub.add_parser("run", help="run one fixture (or a folder with --all) and write its outputs")
    r.add_argument("fixture", nargs="?")
    r.add_argument("--all", metavar="DIR", help="run every .toml file in DIR, sorted by name")
    r.add_argument("--out", required=True, metavar="DIR")
    r.add_argument("--trace", choices=("summary", "steps", "full"), default="summary")
    r.add_argument("--show-secrets", action="store_true", help="show private values and write private-trace.jsonl")
    r.add_argument("--quiet", action="store_true", help="no lesson on stdout")
    r.add_argument("--absent", action="append", default=[], metavar="TRUSTEE",
                   help="pretend this trustee does not answer (lesson 4)")
    r.set_defaults(func=cmd_run)

    a = sub.add_parser("audit", help="check a public.json on its own, without the fixture")
    a.add_argument("public")
    a.add_argument("--out", help="also write the audit as JSON")
    a.add_argument("--verbose", "-v", action="store_true", help="list every check, not only failures")
    a.set_defaults(func=cmd_audit)

    rp = sub.add_parser("replay", help="privileged replay: compare a record with the fixture it came from")
    rp.add_argument("fixture")
    rp.add_argument("public")
    rp.add_argument("--show-secrets", action="store_true")
    rp.set_defaults(func=cmd_replay)

    ch = sub.add_parser("chance", help="S8: chance that random challenges catch a faulty device")
    ch.add_argument("c", type=float, help="challenge rate, e.g. 0.1")
    ch.add_argument("n", type=int, nargs="+", help="numbers of faulty attempts")
    ch.set_defaults(func=cmd_chance)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
