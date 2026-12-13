# star-toy: functional specification

**Status:** draft 1, 2026-12-13 · **What it is:** a small Rust command-line tool that runs a scripted STAR election on encrypted ballots, so you can watch every step of homomorphic counting: lock, add, open, challenge, audit.

> **Deliberately insecure.** Tiny numbers, a predictable random generator, every secret printed on screen, and one program playing every role. It exists to be read and stepped through, never to run a real vote. For real elections there are reviewed systems: ElectionGuard, Helios, Belenios.

The tool is the Rust follow-up to the tutorial [Counting STAR votes without opening a single ballot](../star-tutorial/index.html). It uses the tutorial's words (lock, open, trustee, tracking code) and its numbers (`p = 23` for doing it by hand, `p = 2039` for the demo), so you can check the program against the page.

## 0. How to write a requirement (read this first)

A spec has four kinds of statement. Keep them in separate sections, because each kind is checked in a different way.

| Kind | What it says | How you check it |
|---|---|---|
| Requirement (R-…) | What the tool does, one observable behaviour per line | A test case passes |
| Constraint (NF-…) | How it is built: language, crates, speed | Look at the code or time a run |
| Limitation (L-…) | What it deliberately does **not** do | The scenario that shows the gap runs |
| Scenario (S-…) | A whole election, scripted, with expected results | `star-toy run` exits 0 |

Rules that make a requirement useful:

- **One sentence, one behaviour, with "shall".** Use "shall" for must, "should" for nice to have, "may" for allowed. When a sentence contains "and", it is often two requirements.
- **Observable.** It names something you can see: output, an exit code, a refused command. "Easy to use" and "fast" are not observable; "all scenarios run in under 1 s" is.
- **Has a test.** Every R line points to at least one TC or S line. A requirement with no test is a wish.
- **Numbered and never renumbered.** When one is dropped, strike it through and keep its number, so references in tests and notes stay valid.

A bad one and a good one:

- Bad: *The tool should count securely and show what happens.*
- Good: *R-CNT-04: In pairwise mode the tool shall open exactly N score totals and the two runoff counters of the finalist pair, and shall print the list of everything it opened. → TC-M01, S2*

## 1. Learning goals

When the tool is finished you should be able to explain, and show with a run:

| ID | Goal |
|---|---|
| LG-1 | Lock, add and open by hand with `p = 23, g = 4, x = 3`, and see the program agree number for number |
| LG-2 | Why locking the same score twice gives two unrelated pairs (the random `r`) |
| LG-3 | Why STAR's scoring round is plain addition while its runoff is a comparison, and how pairwise counters (N² locked numbers per ballot) move that comparison onto the voter's device |
| LG-4 | What a Benaloh challenge catches (a device that locks the wrong vote) and what it cannot stop (a coercer) |
| LG-5 | Why ballots need proofs: a lying device can send a 50, and the server, which sees only locks, cannot tell |
| LG-6 | What an auditor can check from the public record alone, and what this toy leaves unchecked (decryption, because it has no decryption proofs) |
| LG-7 | Rust: modular arithmetic in `u64`/`u128`, a state machine as an `enum`, a line-based parser that reports `file:line` errors, deterministic tests and golden files |

## 2. Scope

**In scope:** one single-winner STAR race per script; 2 to 5 candidates; whole-number scores 0 to 5; exponential ElGamal over a toy prime; trustees who each hold one piece of the key; two ballot modes ("scores", which locks only the score record, and "pairwise", which adds the head-to-head counters); cast, challenge and abandon; scripted cheating devices; a public record and an independent auditor; scripted scenarios with expected results, run one at a time or all together.

**Out of scope (see section 8 for why each matters):** real security of any kind; zero-knowledge proofs (only a stand-in); threshold keys; networking, servers, browsers; voter registration and authentication; coercion resistance; mixnets; any voting method except STAR.

## 3. Words used in this spec

| Word | Meaning here |
|---|---|
| Lock | Encrypt one number `m` with a fresh random `r`: the pair `(c1, c2) = (gʳ, gᵐ·hʳ) mod p` |
| Add | Multiply two locks slot by slot; the result is a lock of the sum |
| Open | Decrypt: `gᵐ = c2 ÷ c1ˣ`, then find `m` by trying 0, 1, 2, … |
| Trustee | Holds one secret piece `xᵢ` of the key; all pieces are needed to open (n of n) |
| Device | The voter's machine: locks the scores, and in pairwise mode works out the counters |
| Server | Receives locked ballots, adds them, asks the trustees to open the totals |
| Record | The public bulletin board: every locked ballot, the totals, what was opened, the result |
| Tracking code | A short fingerprint (hash) of a locked ballot, given to the voter as a receipt |
| Challenge | The voter asks the device to reveal what it locked (scores and every `r`); that ballot is never counted |
| Replacement ballot | A new ballot locked after a challenge, with new `r` values and a new tracking code |
| Auditor | Anyone who rechecks the record without any secret |
| Coercer | Someone who tells a voter how to vote and wants proof |

## 4. Actors

All actors are simulated inside one process (L-04). The transcript shows who is acting, in brackets: `[device v1]`, `[server]`, `[trustees]`, `[auditor]`, `[coercer]`, `[voter v1]`.

## 5. Decisions (defaults you can change)

| ID | Decision | Default | Alternative |
|---|---|---|---|
| D-01 | Encryption scheme | Exponential ElGamal, as in the tutorial and ElectionGuard | Paillier behind the same trait (stretch X8) |
| D-02 | Crates | None: standard library only, as in the tutorial's `main.rs` | `sha2` for the tracking code |
| D-03 | Tracking code hash | SHA-256 written by hand, checked against the FIPS test vector | `sha2` crate |
| D-04 | Random generator | SplitMix64 seeded from the script, so every run can be repeated | OS randomness (would break golden tests) |
| D-05 | Script format | Plain lines, one command per line, `#` comments | TOML (would need `serde` and `toml`) |
| D-06 | Record format | Plain text, one item per line | JSON (would need `serde_json`) |
| D-07 | True ties | Report `TRUE TIE` and stop | Draw lots with the seeded generator |

## 6. Functional requirements

### 6.1 Parameters (R-PAR)

| ID | Requirement | Test |
|---|---|---|
| R-PAR-01 | The tool shall provide three presets: `toy-23` (p = 23, q = 11, g = 4), `toy-2039` (p = 2039, q = 1019, g = 4) and `toy-4294967087` (p = 4294967087, the largest safe prime below 2³², q = 2147483543, g = 4). | TC-U06 |
| R-PAR-02 | The tool shall accept custom parameters `custom P Q G` and refuse them unless P is prime, Q = (P − 1)/2 is prime, G ≠ 1 and Gᵠ mod P = 1. | TC-U06 |
| R-PAR-03 | Before running, the tool shall check that the largest possible total fits: 5 × (number of locked ballots) ≤ q − 1. When it does not, it shall stop with an error naming the limit (for `toy-23` that is 2 ballots, for `toy-2039` it is 203). | TC-U07 |
| R-PAR-04 | Multiplication mod p shall go through `u128`, so every preset works with the same code. | TC-U05 |

### 6.2 Randomness (R-RND)

| ID | Requirement | Test |
|---|---|---|
| R-RND-01 | All randomness (trustee pieces, every `r`) shall come from SplitMix64 seeded by the script's `seed` line or by `--seed`, which overrides it. | TC-U08, TC-D01 |
| R-RND-02 | Values shall be drawn into 1 … q − 1 by rejection sampling, never by a plain `% q`. | TC-U10 |
| R-RND-03 | The draw order shall be fixed: trustee pieces first, then for each `lock` in script order its score slots in candidate order, then its counter slots in pair order. | TC-D01 |

### 6.3 Lock, add, open (R-LCK)

| ID | Requirement | Test |
|---|---|---|
| R-LCK-01 | `lock(m, r)` shall return `(gʳ mod p, gᵐ·hʳ mod p)`. | TC-U03 |
| R-LCK-02 | `add(a, b)` shall return `(a.c1·b.c1 mod p, a.c2·b.c2 mod p)`. | TC-U04, TC-P02 |
| R-LCK-03 | `open` shall compute `gᵐ = c2 · (c1ˣ)⁻¹ mod p` and search `m` from 0 up to q − 1. It shall return an error, never panic, when nothing matches. | TC-U04, TC-P01 |
| R-LCK-05 | When an opened value is larger than any honest total could be, the tool shall warn `larger than any honest total: a ballot lied or a key piece is wrong`. It cannot tell which: every pair opens to *some* number. | TC-U12, S6a |
| R-LCK-04 | `star-toy demo` shall walk through the tutorial's hand example (`p = 23, g = 4, x = 3`, Lock(2, r = 5), Lock(3, r = 7), add, open) and print every intermediate number. | TC-U02 … U04 |

### 6.4 Trustees (R-TRU)

| ID | Requirement | Test |
|---|---|---|
| R-TRU-01 | `trustees N` (1 ≤ N ≤ 5) shall create N secret pieces xᵢ and the public key h = ∏ g^xᵢ mod p. | TC-U05 |
| R-TRU-02 | To open a total, each trustee shall contribute c1^xᵢ; the product is c1ˣ. The counting code shall receive these contributions, never the pieces themselves. | TC-U05, code review |
| R-TRU-03 | Opening shall require one contribution from each of the N trustees. With fewer, the tool shall refuse to open. The arithmetic alone would not notice: it would quietly give a wrong number. | TC-U11 |

### 6.5 Ballots and modes (R-BAL)

| ID | Requirement | Test |
|---|---|---|
| R-BAL-01 | In `scores` mode a ballot shall be N locked scores, one per candidate, in candidate order. This is "encrypt the records only". | S1 |
| R-BAL-02 | In `pairwise` mode a ballot shall be the N locked scores, then for each pair (i, j) with i before j two locked counters: "i higher" and "j higher". Equal scores give 0 and 0. That is N + N(N − 1) = N² locked numbers. | TC-P05, TC-P06, S2 |
| R-BAL-03 | An honest device shall refuse a score outside 0 … 5 with a script error. Only a cheating device (R-DEV) can send one. | TC-X03 |
| R-BAL-04 | `show ballot L` shall print every locked number of ballot L, labelled by slot (`A`, `B`, `A>B`, `B>A`, …). | S2 |

### 6.6 Ballot life cycle (R-LIF)

| From | Command | To | Notes |
|---|---|---|---|
| (none) | `lock L s…` | LOCKED | tracking code printed |
| LOCKED | `cast L` | CAST, or REJECTED | REJECTED only when `proofs rule-check` is on and the ballot breaks the rules |
| LOCKED | `challenge L` | AUDIT_PASSED or AUDIT_FAILED | the opening is checked straight away |
| LOCKED | `abandon L` | ABANDONED | |
| CAST | `count` | COUNTED | |
| LOCKED | `count` | ABANDONED | with a warning |

| ID | Requirement | Test |
|---|---|---|
| R-LIF-01 | Ballot states shall be a Rust `enum`, and every transition not in the table above shall be refused with a message naming the ballot, its state and the command. | TC-L01 … L04 |
| R-LIF-02 | A challenged ballot shall never be counted (HE-05). | TC-L06, S5 |
| R-LIF-03 | A cast ballot shall never be challenged (HE-06). | TC-L02 |
| R-LIF-04 | `vote L s…` shall be a shortcut for `lock` then `cast`. | S1 |
| R-LIF-05 | After `count`, no `lock`, `cast` or `challenge` shall be accepted. | TC-L04 |

### 6.7 Counting STAR (R-CNT)

| ID | Requirement | Test |
|---|---|---|
| R-CNT-01 | `count` shall add, slot by slot, every CAST ballot, giving one locked total per slot. | S1, S2 |
| R-CNT-02 | The trustees shall open the N score totals; the two highest are the finalists. | S1 … S4 |
| R-CNT-03 | In `scores` mode the runoff cannot be done on locks, so the tool shall open every cast ballot's scores, compare the finalists ballot by ballot, and print `SECRECY BROKEN: opened k ballots for the runoff`. | S1, TC-M01 |
| R-CNT-04 | In `pairwise` mode the tool shall open only the two counter totals of the finalist pair, plus any pair a tie-break needs, and print the list of everything it opened. | S2, TC-M01 |
| R-CNT-05 | Runoff: the finalist preferred on more ballots wins. "No preference" = counted ballots − (i higher) − (j higher). | S1 … S4 |
| R-CNT-06 | Ties, following the Equal Vote rules as Wikipedia quotes them: when two candidates tie for the second finalist place, the one preferred head-to-head gets it (in pairwise mode by opening that pair's counters); a runoff tie goes to the finalist with the higher score total; anything still tied is reported as `TRUE TIE` (D-07). A tie that involves three or more candidates shall be reported as unsupported. | S4 |
| R-CNT-07 | When the opened runoff counters add up to more than the number of counted ballots, the tool shall warn `counters exceed ballots: some ballot lied`. | S6a |

### 6.8 Challenge (R-CHL)

| ID | Requirement | Test |
|---|---|---|
| R-CHL-01 | `challenge L` shall make the device reveal the scores (and counters) it claims it locked, and every `r` it used. | S5 |
| R-CHL-02 | The tool shall re-lock the revealed values with the revealed `r` values and compare with the published pairs. When they differ, the result is AUDIT_FAILED with the reason `re-lock does not match`. No trustee takes part. | S5, TC-A05 |
| R-CHL-03 | The voter shall then compare the revealed scores with the scores the script says they intended. When they differ, the result is AUDIT_FAILED with the reason `revealed ≠ intended`. | S5 |
| R-CHL-04 | A replacement ballot shall get new `r` values and therefore a different tracking code. | TC-L07 |

### 6.9 Cheating devices and the rule check (R-DEV)

| ID | Requirement | Test |
|---|---|---|
| R-DEV-01 | `lock` and `vote` shall accept one `cheat=` option: `swap:X:Y` (locks X's and Y's scores swapped, reveals the truth when challenged), `swap-and-lie:X:Y` (locks them swapped, claims the intended scores when challenged), `score:X:V` (sends V as X's score, e.g. 50, and works the counters out from the scores it sends), `counter:X>Y:V` (sends V as the counter "X higher than Y" and 0 as "Y higher than X"). | S5, S6a |
| R-DEV-02 | `proofs off` (the default) shall accept every ballot, as a server without proofs must. | S6a |
| R-DEV-03 | `proofs rule-check` shall reject, at `cast`, any ballot whose scores are not 0 … 5 or whose counters do not match its scores (the 36-row table). The transcript shall say that this is a stand-in which peeks at the plaintext, as the tutorial's demo does, and not a real zero-knowledge proof. | S6b |

### 6.10 Tracking codes and the record (R-REC)

| ID | Requirement | Test |
|---|---|---|
| R-REC-01 | The tracking code shall be the first 64 bits of SHA-256 over the election title and the ballot's pairs (decimal, comma-separated, in slot order), printed as 16 upper-case hex digits in groups of four: `XXXX-XXXX-XXXX-XXXX`. | TC-U09, TC-A02 |
| R-REC-02 | `--record FILE` shall write the public record: parameters, the public key and each trustee's gˣⁱ, every ballot by tracking code with its state and pairs, revealed values and `r` values for challenged ballots, the locked totals, the opened values, and the result. | TC-A01 |
| R-REC-03 | The record shall contain no ballot labels (voter names), no trustee pieces and no plaintext of any cast ballot, except in `scores` mode, where the ballots opened for the runoff are listed as opened. | TC-A07 |

### 6.11 Auditor (R-AUD)

| ID | Requirement | Test |
|---|---|---|
| R-AUD-01 | `star-toy audit RECORD` shall read only the record file and use no secret. | TC-A07 |
| R-AUD-02 | It shall recompute every tracking code from its pairs. | TC-A02 |
| R-AUD-03 | It shall multiply the CAST ballots slot by slot and compare with the published locked totals. | TC-A03, TC-A04 |
| R-AUD-04 | It shall re-lock every challenged ballot from its revealed values and report each mismatch as a finding about that device. This does not by itself fail the audit. | TC-A05 |
| R-AUD-05 | It shall recount STAR from the opened values and compare with the published winner. | TC-A06 |
| R-AUD-06 | It shall print `decryption: NOT VERIFIED (this toy has no decryption proofs)` (L-06). | TC-A01 |
| R-AUD-07 | It shall exit 3 when the tracking codes, totals or result do not match, and 0 otherwise. | TC-A01 … A06 |

### 6.12 Scenario scripts (R-SCR)

One election per file, extension `.star`, UTF-8, one command per line. `#` starts a comment, blank lines are ignored, and words are separated by spaces.

| Command | Meaning |
|---|---|
| `title "text"` | Election title (part of every tracking code) |
| `params toy-23 \| toy-2039 \| toy-4294967087 \| custom P Q G` | Group parameters |
| `seed N` | Seed for SplitMix64 |
| `trustees N` | Number of key pieces, 1 to 5 |
| `candidates A B …` | 2 to 5 unique names |
| `mode scores \| pairwise` | Ballot shape |
| `proofs off \| rule-check` | Server-side ballot check |
| `lock L s₁ … sₙ [cheat=…]` | Device locks a ballot; L is a label like `v1` |
| `cast L` · `challenge L` · `abandon L` | Voter's decision |
| `vote L s₁ … sₙ [cheat=…]` | `lock` then `cast` |
| `coercer-view L` | Print what a coercer holding L's receipt or challenge reveal can learn |
| `show board \| ballot L \| keys` | Print the bulletin board, one ballot, or the keys (marked SECRET) |
| `note "text"` | A line of narration in the transcript |
| `count` | Add, open, run STAR |
| `audit` | Run the auditor on the record so far |
| `expect …` | An assertion, see below |

`expect` forms: `totals A=3 B=1 C=9` · `finalists C A` · `runoff C=2 A=0 none=1` · `winner C` or `winner tie` · `opened totals=3 counters=2 ballots=0` · `status L CAST|COUNTED|AUDIT_PASSED|AUDIT_FAILED|REJECTED|ABANDONED` · `counted 3` · `challenged 1` · `codes-differ L1 L2` · `tiebreak finalist-head-to-head|runoff-score-total` · `warning counters-exceed-ballots` · `refused <command>` (runs the command and passes only if it is refused) · `audit pass|fail`.

| ID | Requirement | Test |
|---|---|---|
| R-SCR-01 | A script error (unknown command, wrong number of scores, unknown candidate, duplicate label, missing `candidates` before the first `lock`) shall stop the run before anything is locked, with `file:line: message`, exit code 2. | TC-X01 … X09 |
| R-SCR-02 | A failed `expect` shall print expected versus actual and the line number, carry on to the end, and give exit code 1. | TC-S |
| R-SCR-03 | Defaults when a line is missing: `params toy-2039`, `seed 0`, `trustees 1`, `mode pairwise`, `proofs off`. | TC-X08 |

### 6.13 Command line and output (R-CLI)

```
star-toy run FILE.star [--seed N] [--quiet] [--record OUT.txt]
star-toy run --all DIR            # every .star file, then a PASS/FAIL table
star-toy audit RECORD.txt
star-toy demo                     # the p = 23 hand example, step by step
star-toy params check P Q G
```

| ID | Requirement | Test |
|---|---|---|
| R-CLI-01 | `run` shall print a narrated transcript: one line per step, each starting with the acting role, secrets marked `SECRET`. | TC-D03 |
| R-CLI-02 | `--quiet` shall print only one PASS or FAIL line per `expect`, and a summary. | TC-S |
| R-CLI-03 | `run --all` shall run every scenario and print a table: scenario, expects passed, expects failed, winner. | TC-S |
| R-CLI-04 | Exit codes: 0 all expectations met, 1 an expectation failed, 2 script or parameter error, 3 audit found the record inconsistent. | all |

What a transcript looks like (shape only: the pairs depend on the seed):

```
[trustees]   3 pieces, public key h = …            (pieces: SECRET)
[device v1]  locks A=3 B=1 C=3 → 9 pairs, tracking code ….-….-….-….
[voter v1]   casts
…
[server]     adds 3 cast ballots → 9 locked totals
[trustees]   open totals: A=3 B=1 C=9 → finalists C, A
[trustees]   open counters C>A=2, A>C=0 → no preference 1
[server]     winner C · opened: 3 totals, 2 counters, 0 ballots
```

## 7. Constraints (NF)

| ID | Constraint |
|---|---|
| NF-01 | Rust stable, edition 2024, standard library only (D-02), no `unsafe`. |
| NF-02 | A library crate (`lib.rs`) holds all the logic, and a thin `main.rs` parses arguments, so the tests call the library directly. Suggested modules: `params`, `rng`, `lockbox`, `trustees`, `ballot`, `star`, `script`, `record`, `audit`. |
| NF-03 | Same script and same seed give byte-identical transcript and record on every run and every machine. |
| NF-04 | All scenarios together run in under 1 second (release build, `toy-2039`). |
| NF-05 | No panic on any input file: every error is a `Result` with a message. |
| NF-06 | `cargo clippy -- -D warnings` and `cargo test` pass. |

## 8. Limitations (what this toy does not do, on purpose)

| ID | Limitation | Why it matters in real life |
|---|---|---|
| L-01 | Toy-sized numbers: the secret `x` can be found by trying every value in milliseconds. | Real systems use groups of thousands of bits (ElectionGuard's standard group) or elliptic curves. |
| L-02 | Predictable randomness: anyone with the seed knows every `r`, so can open every ballot. | Each `r` must come from a cryptographic random generator and never repeat. |
| L-03 | Secrets are printed on screen and the arithmetic is not constant-time. | Real code keeps secrets out of logs and stops timing leaks. |
| L-04 | One process plays device, server, trustees and auditor, so nothing really separates them (HE-08 is only a code boundary). | Separation between these roles is the whole security model. |
| L-05 | No zero-knowledge proofs. `rule-check` peeks at the plaintext. | Real ballots carry range proofs and the 36-row OR-proofs, so the server can reject a lie it cannot read. |
| L-06 | No decryption proofs, so the auditor must trust the opened totals. | Trustees publish Chaum–Pedersen proofs that they used their real pieces. |
| L-07 | All trustees are needed (n of n); one lost piece blocks the count. | Real systems use thresholds such as 3 of 5. |
| L-08 | No voter registration, authentication or one-vote-per-voter check: a label is just a name. | Eligibility and anonymity need credentials (Belenios signs ballots with voter credentials). |
| L-09 | No coercion resistance: S7 shows a coercer can check any challenged ballot, and nothing helps if they watch the cast. | Coercion resistance is a separate, stronger property (JCJ, Civitas, VoteXX). Helios's own FAQ says to use online elections only where large-scale fraud or coercion is not expected. |
| L-10 | Small electorates only: totals must stay below q, and opening searches linearly. | Real systems use large groups and faster discrete-log search, or encode results differently. |
| L-11 | Ties: only two rules, then `TRUE TIE`. Equal Vote's later fallback steps are not implemented. | An election must publish its full tie rules before voting starts. |
| L-12 | One race, STAR only, 2 to 5 candidates, scores 0 to 5. | Other methods need other encodings, or a mixnet. |
| L-13 | Script files are trusted. The parser reports mistakes but is not hardened against hostile input. | |


## 9. The ballot rules from your notes, and what the toy does with them

These invariants come from the ChatGPT discussion of HE with STAR voting.

| ID | Invariant | In this toy |
|---|---|---|
| HE-01 | Every cast ballot stays encrypted | Kept in `pairwise` mode. Broken on purpose in `scores` mode (S1) to show why the counters exist |
| HE-02 | Every tracking code is publicly checkable | Kept: R-AUD-02 |
| HE-03 | A cast-ballot receipt never shows the selections | Kept: the receipt is the tracking code only (S7) |
| HE-04 | The ballot is locked before the cast-or-challenge decision | Kept: R-LIF table |
| HE-05 | A challenged ballot is never counted | Kept: R-LIF-02 |
| HE-06 | A cast ballot is never opened through a challenge | Kept: R-LIF-03 |
| HE-07 | Every challenged ballot can be checked independently | Kept: R-CHL-02, R-AUD-04 |
| HE-08 | The counting server never holds the private key | Code boundary only (R-TRU-02, L-04) |
| HE-09 | Every accepted ballot has checkable validity proofs | Not modelled: stand-in only (L-05) |
| HE-10 | Only the totals the result needs are opened | Kept in `pairwise` mode: R-CNT-04 |
| HE-11 | Results can be reproduced from the public record | Partly: everything except decryption (L-06) |
| HE-12 | Voter identity cannot be linked to the published ballot | Not modelled: labels are names, though the record leaves them out (R-REC-03) |

## 10. Scenarios

Each scenario is a file in `scenarios/`. A scenario passes when `star-toy run` exits 0. All expected results below were computed independently of the tool and must not change with the seed.

### S1: encrypt the records only (your example)

```
# s1_records_only.star
title      "Three voters, records only"
params     toy-2039
seed       42
trustees   3
candidates A B C
mode       scores

vote v1 3 1 3
vote v2 0 0 1
vote v3 0 0 5

count
expect totals    A=3 B=1 C=9
expect finalists C A
expect runoff    C=2 A=0 none=1      # v1 scores A and C equally: no preference
expect winner    C
expect opened    totals=3 counters=0 ballots=3
```

What it teaches: the scoring round works on locks, but the runoff had to open all three ballots. Every voter's scores became visible.

### S2: the same election, pairwise

Same file with `mode pairwise`. Each ballot is now 9 locked numbers (3 scores and 3 pairs of counters). v1's counters are A>B = 1, B>A = 0, A>C = 0, C>A = 0, B>C = 0, C>B = 1.

```
expect totals    A=3 B=1 C=9
expect finalists C A
expect runoff    C=2 A=0 none=1
expect winner    C
expect opened    totals=3 counters=2 ballots=0
```

What it teaches: same winner, and no single ballot was opened (TC-M01 compares S1 and S2).

### S3: the tutorial's example (runoff reversal)

```
candidates A B C D
mode       pairwise
vote v1 5 4 0 1
vote v2 5 4 1 0
vote v3 0 5 5 0
count
expect totals    A=10 B=13 C=6 D=1
expect finalists B A
expect runoff    A=2 B=1 none=0
expect winner    A                    # B has more stars, A wins head-to-head
```

### S4: a runoff tie (the tutorial's exercise 2)

```
candidates A B C D
mode       pairwise
vote v1 5 4 5 1
vote v2 5 4 1 0
vote v3 0 5 5 0
count
expect totals    A=10 B=13 C=11 D=1
expect finalists B C
expect runoff    B=1 C=1 none=1
expect tiebreak  runoff-score-total
expect winner    B                    # 13 stars beat 11
```

### S5: challenge, with an honest device and two cheating ones

```
candidates A B C
mode       pairwise
lock       v1 3 1 3
challenge  v1
expect status v1 AUDIT_PASSED
lock       v1b 3 1 3                       # replacement ballot
expect codes-differ v1 v1b
cast       v1b
vote       v2 0 0 1
lock       v3 0 0 5 cheat=swap:A:C          # locks 5 0 0, reveals the truth
challenge  v3
expect status v3 AUDIT_FAILED               # revealed ≠ intended
lock       v3b 0 0 5 cheat=swap-and-lie:A:C # locks 5 0 0, claims 0 0 5
challenge  v3b
expect status v3b AUDIT_FAILED              # re-lock does not match
vote       v3c 0 0 5
count
expect counted    3
expect challenged 3
expect totals     A=3 B=1 C=9
expect winner     C
```

What it teaches: a lying device is caught either way, but only on ballots that get challenged. The device locks before it knows which ones will be.

### S6a and S6b: a lying device, without and with the rule check

```
# s6a_no_proofs.star
candidates A B C
mode       pairwise
proofs     off
vote v1 3 1 3
vote v2 0 0 1
vote v3 0 0 5 cheat=counter:A>C:50
count
expect totals    A=3 B=1 C=9
expect finalists C A
expect runoff    A=50 C=1
expect warning   counters-exceed-ballots
expect winner    A                     # one lie decided the election
```

`s6b_rule_check.star` is the same with `proofs rule-check`:

```
expect status    v3 REJECTED
expect counted   2
expect totals    A=3 B=1 C=4
expect finalists C A
expect runoff    C=1 A=0 none=1
expect winner    C
```

What it teaches: the server sees only locks, so without proofs it counts the 50. A 50 is at least visible as "more counters than ballots". A quieter lie, such as flipping one honest counter, would not be (try it as an exercise).

### S7: a coerced voter

```
candidates A B C
mode       pairwise
vote       v1 3 1 3
note       "the coercer watches v2 fill in A=5 and demands a challenge"
lock       v2-coerced 5 0 0
challenge  v2-coerced
coercer-view v2-coerced                # prints A=5 B=0 C=0: the coercer can check this
expect status v2-coerced AUDIT_PASSED
vote       v2 0 0 1                    # replacement ballot, filled in alone
coercer-view v2                        # prints the tracking code only
vote       v3 0 0 5
count
expect challenged 1
expect totals     A=3 B=1 C=9
expect winner     C
```

What it teaches: the coercer can check a challenged ballot, which never counts, but not the cast replacement. If the coercer also watches the cast, nothing in the cryptography helps (L-09).

### S8 (stretch): how often does a cheating device get caught?

`simulate trials=10000 cheats=n challenge-rate=0.10` runs many elections in which a device cheats on n ballots, and voters challenge each ballot with probability 0.10. The measured catch rate should be close to 1 − 0.9ⁿ: 10.0% for n = 1, 65.1% for n = 10, 87.8% for n = 20 (expect within ±2 percentage points).

## 11. Test cases

### Known answers (TC-U)

| ID | Input | Expected |
|---|---|---|
| TC-U01 | 4⁵ mod 23; 4³ mod 23 | 12; 18 |
| TC-U02 | p = 23, g = 4, x = 3 | h = 18 |
| TC-U03 | Lock(2, r = 5); Lock(3, r = 7) | (12, 2); (8, 16) |
| TC-U04 | add the two; open | (4, 9); 5 |
| TC-U05 | p = 2039, pieces 211, 457, 890; scores 5, 5, 0 with r = 101, 502, 733 | h = 727; locks (534, 1542), (354, 1514), (1838, 1235); sum (529, 854); opens to 10 (the tutorial's `main.rs` output) |
| TC-U06 | params (23, 11, 4) and (23, 11, 2); g = 1; g = 5 (5¹¹ mod 23 = 22); g = 22; p = 21; p = 29 (q = 14) | accepted, accepted; each of the rest refused with its reason |
| TC-U07 | `toy-23` with 3 ballots; `toy-2039` with 204 | refused: limit 2; refused: limit 203 |
| TC-U08 | SplitMix64, seed 0, first two outputs | `0xe220a8397b1dcdaf`, `0x6e789e6aa1b965f4` |
| TC-U09 | SHA-256 of `abc` | `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` |
| TC-U10 | 10 000 draws from seed 1 with q = 11 | all within 1 … 10, and every value appears |
| TC-U11 | `count` with one trustee's contribution missing | refused with an error. (The raw arithmetic with pieces 211 and 457 only would give 896, not 10.) |
| TC-U12 | open the TC-U05 sum with a wrong piece: 212, 457, 890 | 712 plus the R-LCK-05 warning. Nothing shows which trustee was wrong: that is what decryption proofs are for (L-06) |

### Properties (TC-P), checked with loops in plain `#[test]` functions

| ID | Property |
|---|---|
| TC-P01 | open(lock(m, r)) = m for every m from 0 to the limit and 1 000 seeded values of r |
| TC-P02 | open(add(lock(a), lock(b))) = a + b whenever a + b is within the limit |
| TC-P03 | lock(m, r₁) ≠ lock(m, r₂) when r₁ ≠ r₂ |
| TC-P04 | add(c, lock(0, r)) opens to the same m as c but is a different pair (re-locking, used by mixnets) |
| TC-P05 | for all 36 score pairs (s, t) in 0 … 5, the counters are (s > t, t > s) and never (1, 1) |
| TC-P06 | slots per pairwise ballot for N = 2, 3, 4, 5: 4, 9, 16, 25 |

### Script errors (TC-X), each exits 2 with `file:line`

| ID | Script fault |
|---|---|
| TC-X01 | unknown command `vot v1 1 2 3` |
| TC-X02 | two scores for three candidates |
| TC-X03 | score 6 with no `cheat=` |
| TC-X04 | duplicate candidate name |
| TC-X05 | `lock` before `candidates` |
| TC-X06 | the same label locked twice |
| TC-X07 | unknown cheat `cheat=flip:A` |
| TC-X08 | (passes) comments, blank lines and missing optional lines give the R-SCR-03 defaults |
| TC-X09 | six candidates |

### Life cycle (TC-L)

| ID | Steps | Expected |
|---|---|---|
| TC-L01 | lock, challenge, cast | cast refused (HE-05) |
| TC-L02 | lock, cast, challenge | challenge refused (HE-06) |
| TC-L03 | lock, cast, cast | second cast refused |
| TC-L04 | count, then lock | refused |
| TC-L05 | lock and never decide, then count | ballot ABANDONED with a warning, not counted |
| TC-L06 | S5 totals | equal S2 totals: challenged ballots never counted |
| TC-L07 | lock the same scores twice | different tracking codes |

### Scenarios, modes, determinism (TC-S, TC-M, TC-D)

| ID | Check |
|---|---|
| TC-S | every file in `scenarios/` exits 0; one copy of S1 with a wrong `expect winner A` exits 1 and names the line |
| TC-M01 | S1 and S2 have the same winner; opened ballots 3 against 0 |
| TC-D01 | the same script and seed run twice give byte-identical transcript and record |
| TC-D02 | every scenario passes with seeds 1 … 20, while the pairs and tracking codes differ between seeds |
| TC-D03 | S1's transcript with seed 42 matches the golden file `tests/golden/s1.txt` |

### Auditor (TC-A), on the record of S2 unless stated

| ID | Change made to the record | Expected |
|---|---|---|
| TC-A01 | none | audit passes, prints `decryption: NOT VERIFIED`, exit 0 |
| TC-A02 | one digit of a cast ballot's c2 | tracking code mismatch, exit 3 |
| TC-A03 | one published locked total | aggregation mismatch, exit 3 |
| TC-A04 | one cast ballot removed | aggregation mismatch, exit 3 |
| TC-A05 | record of S5 | two findings (v3, v3b openings), audit itself passes |
| TC-A06 | the published winner | recount mismatch, exit 3 |
| TC-A07 | search the record for any trustee piece or label | none found |

## 12. Milestones

| # | Milestone | Requirements | Done when |
|---|---|---|---|
| M1 | The lock box | R-PAR, R-RND, R-LCK, R-TRU | TC-U, TC-P01 … P04 pass; `star-toy demo` prints the p = 23 example |
| M2 | Encrypt the records | R-BAL-01, R-SCR, R-CLI, R-CNT-01 … 03 | S1 passes |
| M3 | The runoff without opening ballots | R-BAL-02, R-CNT-04 … 06 | S2, S3, S4, TC-M01 pass |
| M4 | Receipts, challenge, record, audit | R-LIF, R-CHL, R-REC, R-AUD | S5, S7, TC-L, TC-A pass |
| M5 | Lying devices | R-DEV, R-CNT-07 | S6a, S6b pass |

Stretch, in rough order of payoff: X1 Chaum–Pedersen decryption proofs, so the auditor can verify the opened totals (removes L-06); X2 a 0-or-1 proof for counters; X3 the 36-row OR-proof (removes the peeking in L-05); X4 3-of-5 trustees with Shamir sharing (L-07); X5 `star-toy crack`, which finds x from h by trying every value, to make L-01 concrete; X6 S8; X7 a mixnet mode and the "Italian attack" pattern search; X8 Paillier behind a `Scheme` trait.

## 13. Open questions

| ID | Question | Default until answered |
|---|---|---|
| OQ-1 | Keep `scores` mode after M3, or delete it? | Keep: S1 against S2 is the lesson |
| OQ-2 | Hand-written SHA-256 or the `sha2` crate? | Hand-written (D-03) |
| OQ-3 | Should the finished tool become a page of the cryptography learning library (13_Frontier) and be linked from the tutorial's "Build the toy in Rust" section? | Decide after M3 |
| OQ-4 | True ties: stop, or draw lots with the seed? | Stop (D-07) |

## 14. Sources

- [Counting STAR votes without opening a single ballot](../star-tutorial/index.html): the scheme, the `p = 23` and `p = 2039` numbers, the pairwise table, OR-proofs, trustees, Benaloh challenge, mixnets
- [The ChatGPT discussion of HE with STAR voting](https://chatgpt.com/share/6b1ec4e9-639c-83e9-b5f0-fc8c42a8f9a1): what is public and what is secret, cast or challenge, the coercion case and replacement ballots, the state machine, invariants HE-01 … HE-12
- [STAR voting (Wikipedia)](https://en.wikipedia.org/wiki/STAR_voting): counting and the Equal Vote tie rules (starvoting.org/ties now redirects to bettervoting.com and did not show the rules)
- [ElGamal encryption (Wikipedia)](https://en.wikipedia.org/wiki/ElGamal_encryption)
- [ElectionGuard](https://github.com/microsoft/electionguard) and its design specification v2.1.0 (`/Volumes/T7/Cryptography/EG-spec-v2.1.0.pdf`)
- [Helios](https://vote.heliosvoting.org/faq) (tracking codes; its coercion caveat) and [Belenios](https://www.belenios.org/) (credentials, threshold keys, homomorphic and mixnet modes)
