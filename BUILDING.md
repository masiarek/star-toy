# Building and running STAR toy

New here? Start with the [welcome page](README.md) instead.
This page is the reference for running every command, reading the outputs and changing the code.
The specification is [FSD.md](FSD.md) (Revision 3); earlier versions are in the git history.
How Claude Code, Codex and ChatGPT work together: [AGENTS.md](AGENTS.md).

## Run it

Run every command from the star-toy folder (the one that holds this file).
`audit` and `replay` read a `public.json` that `run` writes, so run the election first.

Python 3.11 or newer (3.15 recommended), standard library only: nothing to install. If the `python3` on your PATH is older, `./star-toy` switches to the newest `python3.x` it finds, or tells you in one line what to install.

`demo` prints every secret (votes, nonces, trustee keys), because its data are synthetic and the arithmetic is the point. `run` hides secret lines unless you add `--show-secrets`.

```bash
./star-toy demo
```

```bash
./star-toy learn
```

```bash
./star-toy run scenarios/S2.toml --out out/S2 --trace full --show-secrets
```

```bash
./star-toy audit out/S2/public.json
```

```bash
./star-toy run --all scenarios --out out --quiet
```

```bash
python3 -m unittest
```

Other commands:

| Command | What it does |
|---|---|
| `./star-toy params check 2039 1019 4` | Explains wraparound and shows the limits on attempted and counted ballots for each mode and candidate count |
| `./star-toy replay scenarios/S6c.toml out/S6c/public.json` | Privileged replay: checks byte reproduction, voter intent, ballot validity and outcome |
| `./star-toy run scenarios/S2.toml --out out/x --absent T3` | Lesson 4: one trustee does not answer, so nothing can be opened (exit 2) |
| `./star-toy chance 0.1 1 10 20` | S8: the chance that random challenges catch a faulty device |

`--trace` is `summary` (default), `steps` or `full`. Without `--show-secrets`, secret lines are hidden at every level.

## What a run writes

| File | Who may see it |
|---|---|
| `out/S2/public.json` | Everyone. The bulletin board record (canonical JSON). `audit` needs only this file. |
| `out/S2/public.txt` | Everyone. The same record and its audit in plain words, with the shortcut list. |
| `out/S2/audit.json` | Everyone. Checks A01–A09, each PASS, FAIL, FINDING, NOT_VERIFIED or NOT_APPLICABLE. |
| `out/S2/private/lesson.txt` | You. The ten-stage lesson; secrets appear only with `--show-secrets`. |
| `out/S2/private/private-trace.jsonl` | You. Every event as JSON, written only with `--show-secrets`. |

Exit codes: 0 expectations met, 1 expectation mismatch, 2 invalid input or an opening that cannot happen, 3 inconsistent public evidence.

## Scenarios

| File | Lesson |
|---|---|
| S1 | Scores only: finding the runoff opens every ballot |
| S2 | Your fixture: three voters, pairwise. Byte-exact reference in `expected/S2.public.json` |
| S2-EG | S2 in the ElectionGuard form with the group from your study pages (p = 59183, K = 16191) |
| S3, S4 | Runoff reversal; runoff tie broken by score total |
| S5, S7 | Challenges: honest, a swap the voter must spot, a lie anyone can spot; the observer's view |
| S6a–c | Device faults: an impossible count, a privileged check, a plausible flip that changes the winner |
| S9, S10a–c | Cutoff tie, true tie, three-way tie, no ballots |
| S11a–c | S2, S6a and S6c with range proofs: every proof verifies; the impossible count is refused in public; the plausible flip still passes |

## Fixture format

One TOML file is one election (see `scenarios/S2.toml`). Unknown fields are rejected, and the whole file is checked before anything is encrypted. On top of Revision 2 there are two optional fields:

- `form = "electionguard"` locks with (α, β) = (g^ξ, K^(σ+ξ)), the form on your ElectionGuard pages. The default is `"tutorial"`: (g^r, g^m·h^r).
- `proofs = true` makes every device publish range proofs: each score 0 to 5, each comparison 0 or 1, and at most one direction per pair. The box refuses a ballot whose proof fails, and the auditor re-checks every proof (A10). Code: `star_toy/proofs.py` (device and box) and `_proof_problem` in `star_toy/audit.py` (written separately).

Device faults go in `cheat`: `swap:A:C`, `swap-and-lie:A:C`, `score:A:50` or `counter:A>C:50`.

## Choices the spec left open

- **Opening `slot`.** In `public.json`, `openings[].slot` is the slot name (`"A>C"`), not its index.
- **Record fields.** The top-level fields are `aggregates`, `ballots`, `manifest`, `manifest_hash`, `openings` and `result`.
- **Group check.** Any prime q dividing p − 1 is accepted, not only q = (p − 1)/2. This lets the toy use the ElectionGuard toy group.

The first 1,000 characters of `expected/S2.public.json` match the reference you pasted. If your full file differs after that, the difference is in these choices.

## Layout

```
star_toy/arith.py      powers, inverses, decoding: the maths, small enough to check by hand
star_toy/fixture.py    loading and validating a fixture
star_toy/election.py   devices, ballot box, trustees, counting and the STAR rules (the producer)
star_toy/audit.py      the independent auditor, written separately from the producer
star_toy/record.py     canonical JSON, hashes and receipt codes (the only code they share, with arith.py)
star_toy/trace.py      lesson events, rendered as text and JSONL
star_toy/shortcuts.py  the shortcut register L-01 to L-16
star_toy/report.py     public.txt
star_toy/cli.py        the commands
```

A Rust port can use the same fixtures and must reproduce `expected/*.public.json` byte for byte.
For learning Rust, see the [Rust learning library](https://masiarek.github.io/rust-learning-library/), especially [Would a STAR voting toy app be a good project?](https://masiarek.github.io/rust-learning-library/08_Interfaces/rust_ui_options/index.html#would-a-star-voting-toy-app-be-a-good-project).
