# STAR toy

A toy for learning homomorphic vote counting: a STAR election in which every score is locked with exponential ElGamal, the server multiplies the locks to add the votes, and trustees open only the totals.

> **Totally insecure. For learning only.** The numbers are tiny, the nonces sit in the fixture file, and one program plays every role. Anyone with a fixture can read every vote. Never enter real votes or real keys.
>
> **The private keys in this repository are published on purpose.** They are toy keys that anyone can recompute from the public keys in a millisecond, so hiding them would protect nothing. See [SECURITY.md](SECURITY.md). How we work together: [AGENTS.md](AGENTS.md).

The specification is [index.html](index.html) (Revision 3). [revision-2.html](revision-2.html) and [SPEC.md](SPEC.md) (draft 1) are kept as history.

## Start with homomorphic encryption

Open [he.html](he.html) locally in a browser. On macOS run `open he.html`.
No server or installation needed. Multiply the two encrypted pairs, open
the total, then change only B’s nonce and predict what stays the same.
The initial values match the hand check in section 4 of the specification.

## Try a two-minute runoff puzzle

Can you tell who won if A scored 10 and B scored 11? Run the first command
and mark each synthetic ballot A, B or = on paper. Run the second to check
your prediction. Both commands work offline and write no election files.

```bash
python3.15 star-toy learn
python3.15 star-toy learn --reveal
```

## Run it

Python 3.11 or newer (3.15 recommended), standard library only: nothing to install. If the `python3` on your PATH is older, `./star-toy` switches to the newest `python3.x` it finds, or tells you in one line what to install.

`demo` prints every secret (votes, nonces, trustee keys), because its data are synthetic and the arithmetic is the point. `run` hides secret lines unless you add `--show-secrets`.

```bash
./star-toy demo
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
| `./star-toy params check 2039 1019 4` | Checks a group and prints its capacity and nonce budget |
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

## The lessons

| Lesson | Try |
|---|---|
| 0 Plain votes | Read the Predict stage of `./star-toy demo`, then work out S2 on paper |
| 1–3 Encode, lock, add and open | `python3 -m unittest tests.test_arith` (the p = 23 hand example), then `--trace full --show-secrets` on S2 |
| 4 Trustees | `--absent T3`. Then look at TC-U14, the rogue key, in `tests/test_arith.py` |
| 5 STAR | Compare S1 (scores mode: 3 ballots opened) with S2 (pairwise: none opened), then S3 |
| 6 Audit | Audit S5 and S6c. Predict what the public auditor misses, then run `replay` |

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

## Fixture format

One TOML file is one election (see `scenarios/S2.toml`). Unknown fields are rejected, and the whole file is checked before anything is encrypted. On top of Revision 2 there is one optional field:

- `form = "electionguard"` locks with (α, β) = (g^ξ, K^(σ+ξ)), the form on your ElectionGuard pages. The default is `"tutorial"`: (g^r, g^m·h^r).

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
