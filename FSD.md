# STAR Toy

**Functional specification · Revision 3**

[Choose a lesson](#lessons) · [Open the interactive encryption lab](https://masiarek.github.io/star-toy/he.html)

STAR Toy is a small program for learning how an election can be counted without opening anyone's ballot.
Each score is locked with a number trick called exponential ElGamal.
Multiplying the locked scores adds the votes inside the locks, and trustees then open only the totals.
Everything is tiny and fake on purpose, so you can check every step by hand.

New here? Start with the step-by-step [welcome page](README.md), then [Start here](#start) below.
The [ElectionGuard appendix](#r3) is for readers who know Revision 2 or the ElectionGuard study pages.

> [!WARNING]
> **Educational use only.** All people, votes, keys and nonces are fictional.
> Anyone with the fixture can reconstruct every vote.
> Even the public examples use trivially small groups.
> Never enter real voter information or real keys.

**Contents:** [Start here](#start) · [Shortcuts](#shortcuts) · [1 Goals](#s1) · [2 Inventory](#s2) · [3 Inputs](#s3) · [4 Arithmetic](#s4) · [5 Counting](#s5) · [6 Challenge](#s6) · [7 Reporting](#s7) · [8 Record and audit](#s8) · [9 Scenarios](#s9) · [10 Acceptance](#s10) · [11 Reading](#s11) · [Appendix: ElectionGuard](#r3)

<a id="start"></a>

## Start here: what must I know?

Only addition, multiplication, division with a remainder, and comparing two numbers.
You can use a calculator.
No prior course in cryptography, number theory, probability or programming is required to follow the lessons.
Programming is needed to build the tool.
No learner exam blocks access.

<a id="lesson-0"></a>

### Plain votes · Count S2 by hand

Three voters score candidates A, B and C in that order.
Their ballots are (3, 1, 3), (0, 0, 1) and (0, 0, 5).
Add each candidate’s scores, then give each voter one vote for whichever of the two highest scorers they rated higher.
Who wins?

<details>
<summary>Check your count</summary>

C scores 9, A scores 3 and B scores 1.
The first voter gave C and A equal scores, so only the other two voters express a preference.
Both prefer C, who wins 2–0.

</details>

<a id="lesson-1"></a>

The [browser course](https://masiarek.github.io/star-toy/learn.html) teaches encrypted addition in four lessons independently of voting.
Optional activities cover modular arithmetic, trustees, three-ballot STAR counts and the limits of public evidence.
The browser uses the toy-v1 tie rules and opens aggregate pairs for the selected comparisons.
The browser course stores only progress and the last lesson locally.
Quiz answers do not restrict navigation.

### A five-minute warm-up

The [modular explorer](https://masiarek.github.io/star-toy/explorer.html#powers) shows the exponent within a turn and the corresponding power modulo a prime.
It computes the order from the first positive step that returns to 1.
Adding a full turn changes the exponent and preserves the encoded value.
The [encrypted bulletin](https://masiarek.github.io/star-toy/explorer.html#bulletin) demonstrates addition modulo the group order using synthetic inputs.
Shuffling rows or changing nonces preserves the decoded total.
Unlike the election simulator, this exercise deliberately allows wraparound and displays it.

| Question | Work it out | Where it appears later |
| --- | --- | --- |
| What does *mod* mean? | 28 = 1×23 + 5. Keep the remainder, 5. | Every large number is reduced to a small one. |
| What is a power? | 4³ = 4×4×4 = 64. The remainder after dividing by 23 is 18. | A score of 3 is represented by 18 in the hand example. |
| Why can multiplication count votes? | 4² × 4³ has five factors of 4. Its remainder is 12, just like 4⁵. | Multiplication adds the exponents, where the scores live. |
| How do I undo multiplication? | 18×9 = 162 = 7×23 + 1. Multiplying by 9 undoes multiplication by 18 on this clock. | Removing the mask uses a modular inverse. |
| How does 12 mean 5? | Start at 1 and multiply repeatedly by 4, keeping remainders. After five steps you reach 12. | Finding that step number is a small discrete logarithm. |

> [!NOTE]
> **First experiment**
>
> Predict the remainder of 12×4 divided by 23.
> Then check it.
> The answer is 2 because 48 = 2×23 + 2.
> This is the next entry after 12 in the decoding table.
> If this makes sense, begin.
> If it feels unfamiliar, repeat with 4×4 and 16×4.

<a id="lesson-5"></a>

### Same totals, same winner?

In two elections A scores 10 and B scores 11.
Both advance.
Can you tell who won either runoff?
Each voter gives one vote to the higher-rated finalist, regardless of the score gap.
A tie gives neither finalist a vote.

**Synthetic scores for A and B**

| Voter | X · A | X · B | Y · A | Y · B |
| --- | --- | --- | --- | --- |
| **1** | 5 | 4 | 5 | 5 |
| **2** | 5 | 4 | 5 | 5 |
| **3** | 0 | 3 | 0 | 1 |

Write A, B or = for each voter in each election.
Predict both winners.

<details>
<summary>Check your predictions</summary>

**X · A wins 2–1.** Voters 1 and 2 each prefer A by one point.
Voter 3 prefers B by three points and gets one vote.

**Y · B wins 1–0.** Voters 1 and 2 rate both finalists equally.
Voter 3 decides the runoff.

The totals lost the comparisons between scores on each ballot.
That is why the toy records encrypted comparisons for every possible pair before it knows which candidates will advance.

</details>

`star-toy learn` shall show the puzzle without answers. `star-toy learn --reveal` shall show the preferences and worked results.
Neither command reads votes from the user or writes election files.

<a id="lessons"></a>

### Choose a lesson

Select a lesson to jump to the example.
For hands-on practice with lessons 1–3, [open the browser lab](https://masiarek.github.io/star-toy/he.html).

| Lesson | Learner question | Stop and predict |
| --- | --- | --- |
| [0 · Plain votes](#lesson-0) | Who wins S2 by hand? | Why does one ballot give neither finalist a runoff vote? |
| [1 · Encode](#lesson-1) | How does multiplication add scores? | Predict the exponent before showing the remainder. |
| [2 · Lock](#lesson-2) | What changes when the same score is encrypted twice? | Keep m = 2, change r from 5 to 7. The pair changes from (12, 2) to (8, 4). |
| [3 · Add and open](#lesson-3) | Can I recover 5 without opening either input? | Follow TC-U04 and check the inverse by multiplication. |
| [4 · Trustees](#lesson-4) | Who can remove the mask? | Remove one contribution. The program must stop. |
| [5 · STAR](#lesson-5) | Why do we need more than the score totals? | Compare S1 and S2, then try S3. |
| [6 · Audit](#lesson-6) | Which claims can an outsider check? | Predict what the public auditor will miss in S5 and S6c. |

### Teach one new idea per screen

Use plain words on the first screen.
Define a symbol beside its first value.
Show a worked answer after every prediction.
Offer deeper arithmetic on demand.
The initial lesson can treat *p* as the clock size, *g* as the repeated multiplier and *q* as the number of steps before the powers repeat.
Explain the return to 1 at step 11 for p = 23 before introducing group order.
Study cyclic groups and discrete logarithms later for the theory, probability for S8, and polynomial interpolation only if adding threshold trustees.

<a id="shortcuts"></a>

## Shortcuts are observable behaviour

[Explore all 16 shortcuts with examples](LESSONS.md) or select an ID in the table.

#### R-EDU-01 → AT10

Every scenario shall begin with its question, assumptions, fixed values, changed values and predicted result.
For each applicable shortcut below, show the ID at the affected step, explain its effect in the report, log its use as a structured event, and include its consequence in the closing audit.
Never require the reader to consult this document to understand a shortcut.

| ID | When shown | What the learner must be told |
| --- | --- | --- |
| [`L-01`](LESSONS.md#l-01) | Parameters | Small numbers let us check every step by hand. They provide no practical secrecy. |
| [`L-02`](LESSONS.md#l-02) | Each lock | Nonces are prerecorded per slot for replay. Anyone with those values can test the selections. |
| [`L-03`](LESSONS.md#l-03) | Private trace | Secret display teaches the calculation. Sharing this trace discloses votes and keys. |
| [`L-04`](LESSONS.md#l-04) | Key setup and decisions | One process plays every role. Private keys and future actions are prewritten. Separation is simulated. |
| [`L-05`](LESSONS.md#l-05) | Cast | Semantic checking is absent or uses privileged plaintext. Neither produces a public validity proof. |
| [`L-06`](LESSONS.md#l-06) | Opening | The auditor checks arithmetic given the supplied contributions. Correct use of private keys remains unproved. |
| [`L-07`](LESSONS.md#l-07) | Trustee request | Every trustee is required. There is no recovery quorum. |
| [`L-08`](LESSONS.md#l-08) | Commit and close | No eligibility checks, signatures or independently witnessed board. Completeness is assumed. |
| [`L-09`](LESSONS.md#l-09) | Challenge and receipt | Scripted decisions illustrate a choice. They cannot demonstrate real voter freedom or unpredictability. |
| [`L-10`](LESSONS.md#l-10) | Decode | A bounded table works for small totals. Wraparound loses information. |
| [`L-11`](LESSONS.md#l-11) | Finalist selection | Only the stated tie policy is implemented. Unresolved cases stop. |
| [`L-12`](LESSONS.md#l-12) | Contest setup | One complete score vector per attempt, one seat, limited sizes. |
| [`L-13`](LESSONS.md#l-13) | Load | Trusted synthetic input only. No operational deployment. |
| [`L-14`](LESSONS.md#l-14) | Scores-mode comparison | Opening each ballot demonstrates the privacy cost of this baseline. |
| [`L-15`](LESSONS.md#l-15) | Pairwise comparison | Device-precomputed comparisons enable addition. Unproved comparisons can be wrong. |
| [`L-16`](LESSONS.md#l-16) | Configure, ElectionGuard form only | Only the ciphertext form (g<sup>ξ</sup>, K<sup>σ+ξ</sup>) follows ElectionGuard 2.1. Its HMAC-SHA-256 hashes, derived nonces, encrypted ballot nonce, confirmation codes and record format are not implemented. |

Each shortcut event records `id`, `phase`, `normal_practice`, `toy_choice`, `reason`, `consequence`, `affected_check` and `visibility`.
Add `actual_value` and `source` in the private lesson.
In `public.txt` and `audit.json` use only public evidence, describing private runtime choices as declared assumptions or NOT_VERIFIED.
Never print secrets to explain that secrets exist.
The record-only auditor knows the version's design but cannot tell whether a particular operator enabled secret logging.
Mark that fact unknown.
Keep the public record schema unchanged.

<a id="lesson-2"></a>

### Example at the moment of encryption

> [!NOTE]
> `L-02` • Device • v1/A • Private lesson.
> We read r = 101 from `ballots[0].nonces[0]` so you can reproduce (534, 861).
> A real device needs unpredictable randomness.
> The next slot uses 102.
> Changing r changes the lock, while the decoded score stays 3.
>
> `L-02` • Public audit.
> This teaching design uses fixed inputs.
> Nonce generation and secrecy cannot be verified from this record.
> No cast nonce is displayed.

<a id="s1"></a>

## 1 What the learner should be able to demonstrate

Run the same election twice.
First predict the winner on paper.
Then explain why multiplying two pairs of numbers adds two scores, why adding scores loses preference information, and precisely which values a stranger can check.
Finally change one input, predict the effect, and compare both reports.

Start with two numbers, then one candidate total with three trustees, then STAR.
Implement the reference in Python 3.11 using integer arithmetic, three-argument `pow`, `tomllib`, `hashlib`, `json`, `argparse` and `unittest`.
Use Rust as a second, independent implementation after the fixtures are stable.
If learning Rust is equally important, start with Rust and use the supplied vectors directly.
The file contract is language independent.

This is additively homomorphic exponential ElGamal.
The server can add encrypted numbers.
The device computes comparisons before encryption.
This design does not evaluate arbitrary programs on ciphertexts.
It implements one single-winner STAR contest, 2–5 candidates, integer scores 0–5, 1–5 trustees, all required.
A trustee is also called a guardian here.
No compatibility with a deployed election protocol is claimed.

<details>
<summary>Changes from draft 1 · Why these decisions were made</summary>


| Draft issue | Decision and acceptance consequence |
| --- | --- |
| A seed determines the entire election | Start with explicit inputs. Each encryption has its own reproducible nonce. Changing one ballot need not shift unrelated inputs. |
| Key examples and answers could leak into computation | Supply private exponents as inputs. Compute public keys. Compare with expected keys. Never take the winner or a ciphertext from an answer file. |
| Limit based on locks | Check accepted ballots before summing. A challenge consumes nonces but contributes no score. |
| Opening searches up to q − 1 | Search only the permitted tally interval. An exhaustive scan of the largest preset could require over two billion trials. |
| S5 expects two public findings | One public re-encryption failure, two private challenge failures. Revealed scores cannot establish what the voter wanted. |
| S6a declares A the winner | Keep the observed 50 and 1 as teaching evidence. Suppress certification and any negative no-preference count. |
| Audit passes despite missing evidence | Give each check a scope and verdict. A successful process exit can describe successful detection of an invalid election. |
| True tie and three-way tie unspecified at boundaries | Use a named, deliberately incomplete policy. No runtime lottery. |
| Homegrown hash, custom language and seeded generator in milestone 1 | Use a standard hash implementation and TOML. Defer generation and the optional command language. |

This standalone baseline replaces the draft for new development.
The draft stays in the git history ([draft 1](https://github.com/masiarek/star-toy/blob/16c519868c7a0bc912214b079b05b5817d3aeaf8/SPEC.md)).
S1–S8 and TC-U01–12 keep their references below.
New acceptance groups AT01–AT12 replace the other draft test lists.
Revision 3 keeps all of this and adds the ElectionGuard form (see New in Revision 3).

</details>

<a id="s2"></a>

## 2 What stays fixed, what changes, who sees it

Every run shall print an input inventory in the private lesson.
Include name, actual value, source (file path within the fixture, computed, or policy), lifetime, normal audience, toy shortcut, consequence and real-world counterpart.
The public report uses an allowlist.
Never copy the private inventory and then try to remove secrets.

| Item | S2 example and lifetime | Normal audience in this model | Shortcut and consequence |
| --- | --- | --- | --- |
| Scheme, score limits, encoding | Exponential ElGamal, 0–5, version 1 | Public | Fixed by this program version. Changing the rules requires a new version. |
| Group | p = 2039, q = 1019, g = 4, preset may span elections | Public | Tiny for hand checks. Real parameters require reviewed choices. |
| Contest | S2, A/B/C in order, pairwise, toy-v1 | Public, frozen before first lock | One file defines the election. No authenticated bulletin board. |
| Trustee roster and count | T1, T2, T3, all 3 required per election | Public | One process simulates separate custodians. A missing participant blocks an opening. |
| Private exponents | 211, 457, 890, one per trustee for this scenario | Each trustee alone | Prewritten and replayable. A real ceremony protects secret material. |
| Trustee keys, joint key | 500, 991, 1716 → 727, derived once | Public | No proofs of key possession or authenticated ceremony. |
| Intended scores and action | v1 gives 3, 1, 3 and casts | Voter and local device, decision subsequently visible | Scripts preselect all actions. Device interface receives no future decision. No live unpredictability. |
| Pairwise indicators | v1 gives 1, 0, 0, 0, 0, 1 | Device until encrypted | A compromised device may encode a different preference. |
| Nonce r | 101 for v1/A, 102 for v1/B, etc. | Encrypting device, disclosed for challenged slots only | Explicit sequence for replay. Real encryption needs fresh unpredictable randomness according to its protocol. |
| Ciphertext, tracking code, disposition | One locked vector and receipt per attempt | Public here | A short code helps lookup. It cannot authenticate the board. Sequence and timing may link voters. |
| Challenge disclosure | Claimed vector and nonces | Public on challenge only | Never counted. Intent comparison remains private. |
| Partial decryptions | One per trustee per authorized opening | Public here | No proof connects a contribution to a trustee key. |
| Opened totals and outcome | 3, 1, 9 then C>A = 2 and A>C = 0 | Public | Small totals can reveal votes by inference. Scores mode additionally exposes cast scores. |
| Expectations, cheat instructions, labels, private trace | Per test case | Test harness only | A laboratory oracle has privileged information. No equivalent election authority is assumed. |

**Fixed across replays** means the same slot of the same fixture has the same r. **Fresh within a run** means a separate value for each encrypted slot, including zeros, comparisons, abandoned attempts and replacements.
Never assign one nonce to the whole scenario.
For a fixed key, repeated r repeats the first component and cancels the mask in the ratio of second components.
Distinctness alone cannot make predictable values safe.

<a id="s3"></a>

## 3 Input and execution contract

#### R-IN-01 → AT01

The program shall consume the complete UTF-8 TOML version 1 fixture. `S2.toml` is normative.
No election-specific constants in the counting library.
The demo loads a packaged fixture.
The test harness alone sees expectations.
Validate the entire file before producing a ballot or replacing prior outputs.

| Field | Required contract |
| --- | --- |
| `version`, `id`, `title` | Integer 1, ASCII identifier, nonempty printable ASCII title of at most 120 characters. Never put voter names in public fields. |
| `p`, `q`, `g` | Explicit positive integers. Validate as in §4. Presets are authoring aids. |
| `candidates` | Ordered, distinct uppercase single letters. Identifiers for other fields use letters, digits, underscore or hyphen, 1–32 characters. Comparisons case sensitive. |
| `mode`, `rule_check`, `tie_policy` | `scores` or `pairwise`, Boolean, `toy-v1`. No silent defaults for election parameters. |
| `trustee_count`, `trustees` | Count equals ordered list length. Unique `id`, private integer `x`, `expected_h` per row. Derive and check all keys before voting. |
| `ballots` | Ordered list of attempts. Each requires unique `label`, complete `scores` array, `nonces` array in slot order, `decision` cast, challenge, abandon or pending. Empty list allowed. |
| Optional attempt fields | `replacement_of` references an earlier challenged label. `cheat` is one string from §6. Missing means ordinary honest attempt. |
| `expect` | Required for a test fixture. May be omitted for exploration. Each present field is an assertion. Absent fields impose no assertion. |
| Optional `lesson` | String explaining the prediction. Private output only. |
| Optional `form` | `tutorial` (the default when absent) or `electionguard` (R-EG-01). New in Revision 3. |
| Optional `proofs` | Boolean, false when absent. `true` adds range proofs to every attempt ([R-PRF-01](#proofs)). |

Use integer types only for numbers, excluding booleans.
Reject unknown keys, unsupported versions, duplicate fields, wrong lengths, unknown references, malformed actions and invalid ranges.
Report file, field path, line when available, expected domain and actual error.
Keep secret values out of default diagnostics.
Reject over 1,000 attempts or files over 4 MiB in v1.
The public reader allows up to 32 MiB.
No network, external state, clock or ambient RNG.

#### R-IN-02 → AT02

Normal runs shall enforce 1 ≤ x<sub>i</sub>, r < q, distinct r across the fixture and h ≠ 1.
Equal private exponents warrant a lesson warning.
Reject insufficient nonce space before locking.
This strict classroom rule is separate from tally capacity.
With q = 11 there are only ten permitted distinct nonces.
Two three-candidate pairwise ballots need 18, even though their scores fit.
Use toy-2039.
A controlled reuse exercise belongs in a separate arithmetic test.

#### R-CLI-01 → AT11

Required command surface, illustrated with the future executable name.

```
star-toy demo
star-toy params check 2039 1019 4
star-toy run S2.toml --out out/S2 --trace full --show-secrets
star-toy run --all scenarios --out out --quiet
star-toy audit out/S2/public.json
star-toy replay S2.toml out/S2/public.json --show-secrets
```

For a valid group, `params check` explains the score limit using the largest safe ballot count and the next count at five points per ballot.
Show the nonce cost per attempt, maximum attempts and maximum counted ballots for both modes and 2–5 candidates.
Explain why challenges consume nonces without adding scores and link to [L-02](LESSONS.md#l-02) and [L-10](LESSONS.md#l-10).

Default trace is `summary`.
Levels `summary`, `steps`, `full` increase detail.
Without `--show-secrets` redact private fields at every level. `full` with the flag produces the complete private lesson.
Quiet suppresses narration on stdout.
Run-all uses sorted filenames, separate output directories, no duplicate IDs, and reports per-file counts, outcome, winner, audit and test verdict.
Validate before writing.
Never overwrite the expected reference record.

Exit 0 means expectations satisfied or standalone audit internally consistent.
Exit 1 means expectation mismatch, 2 invalid input, unavailable opening or I/O failure, 3 inconsistent public evidence.
For a batch take the highest code.
For a run with an explicitly expected audit failure, a matching failure satisfies the test.
Without such an assertion a failed audit propagates 3.
Always show election outcome independently.
A malformed public record is audit failure 3.
An unreadable path is 2.

<a id="s4"></a>

## 4 Arithmetic laboratory

#### R-MATH-01 → AT02

Validate odd prime p ≤ 4,294,967,295, prime q dividing p − 1, 1 < g < p and g<sup>q</sup> mod p = 1.
Thus g has order q.
Presets (p, q, g) are toy-23 (23, 11, 4), toy-2039 (2039, 1019, 4), toy-eg (59183, 127, 32616) from your ElectionGuard pages, and toy-32 (4294967087, 2147483543, 4).
The first, second and fourth are safe primes, q = (p − 1)/2.
For toy-eg, p − 1 = 466·127.
Use exact modular arithmetic.
In Rust widen products to `u128` before multiplication.
Check every received group element z for 1 ≤ z < p and z<sup>q</sup> mod p = 1.
Reject identity individual public keys and individual encryption first components.
An aggregate first component of 1 is possible and valid.
Flag its privacy consequence.

#### R-MATH-02 → AT03

All group calculations below are modulo p.
All exponents represent residues modulo q.

- Each trustee publishes h<sub>i</sub> = g<sup>x<sub>i</sub></sup>.
  Multiply the h<sub>i</sub> to obtain h.
  The count interface gets public keys and a contribution service only.
- Lock m using r.
  Compute the encoded number E = g<sup>m</sup>, mask K = h<sup>r</sup> and pair (a, b) = (g<sup>r</sup>, E·K).
- Start each column at (1, 1).
  Multiply first components together and second components together.
  For two inputs the second component becomes g<sup>m₁+m₂</sup>·h<sup>r₁+r₂</sup>.
  That exponent is where addition occurs.
- For an authorized aggregate (A, B) trustee i returns D<sub>i</sub> = A<sup>x<sub>i</sub></sup>.
  Require exactly one contribution per registered trustee in roster order.
  Compute D = ∏D<sub>i</sub> and Y = B·D<sup>−1</sup>.
  The mask cancels because D = h<sup>Σr</sup>.
- Decode Y by finding k with g<sup>k</sup> = Y.
  Start at k = 0 with 1 and multiply by g for each next k.
  Stop at the inclusive semantic bound.
  Never treat the group element itself as the total.
- ElectionGuard form (R-EG-01).
  Encode with h in place of g: E = h<sup>m</sup>, so b = h<sup>m+r</sup>, which is β = K<sup>σ+ξ</sup> on your pages.
  Decode by powers of h.
  A challenge can be opened with its nonce alone: b·(h<sup>r</sup>)<sup>−1</sup> = h<sup>m</sup>.

#### R-MATH-03 → AT02, AT09

Let M be the number of accepted cast attempts at close.
Require 5M < q before aggregation.
Limits from this condition alone are 2, 203 and 25 for toy-23, toy-2039 and toy-eg.
Honest score totals decode in 0…5M, counter totals in 0…M and individual scores in 0…5.
Failure gives OUT_OF_RANGE.
A separate private diagnostic for q ≤ 1019 may decode through q − 1.
Never promote a diagnostic value into a valid tally.
Malformed contributions may also yield plausible values.
Modular wraparound can hide invalid inputs.

<a id="lesson-3"></a>

> [!NOTE]
> **Hand check • TC-U01–04**
>
> Use p = 23, q = 11, g = 4, x = 3.
> Then h = 18.
> This exercise is addition of two numbers, separate from a STAR contest.
>
> | m | r | g<sup>m</sup> | g<sup>r</sup> | h<sup>r</sup> | b | Lock |
> | ---: | ---: | ---: | ---: | ---: | ---: | --- |
> | 2 | 5 | 16 | 12 | 3 | 2 | (12, 2) |
> | 3 | 7 | 18 | 8 | 6 | 16 | (8, 16) |
>
> Multiply to get (96 mod 23, 32 mod 23) = (4, 9).
> The mask is 4³ mod 23 = 18.
> Its inverse is 9.
> Recover 9×9 mod 23 = 12.
> The decoding sequence is 1, 4, 16, 18, 3, 12.
> The value 12 occurs at exponent 5.
> Predict which entries change if only the second nonce changes.

<a id="lesson-4"></a>

> [!NOTE]
> **Three trustees • TC-U05**
>
> Use S2 keys with scores (5, 5, 0) and nonces (101, 502, 733).
> The locks are (534, 1542), (354, 1514), (1838, 1235).
> Their product is (529, 854).
> Contributions (800, 631, 166) multiply to 17.
> The inverse is 120.
> Recover 530 = 4¹⁰ mod 2039.
> Decode 10.
> No count step needs the combined secret exponent.

<a id="s5"></a>

## 5 Ballots and counting

#### R-BAL-01 → AT04

For N candidates, scores mode has N slots.
Pairwise mode starts with these scores.
For each i < j in nested candidate order append [s<sub>i</sub> > s<sub>j</sub>] and [s<sub>j</sub> > s<sub>i</sub>], with true = 1 and false = 0.
Ties give two zeros.
Encrypt every slot.
Total slots equal N + 2·N(N − 1)/2 = N².
For S2 the private oracle is

| Attempt | A | B | C | A>B | B>A | A>C | C>A | B>C | C>B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | 3 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 1 |
| v2 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 1 |
| v3 | 0 | 0 | 5 | 0 | 0 | 0 | 1 | 0 | 1 |
| **Sum** | **3** | **1** | **9** | **1** | **0** | **0** | **2** | **0** | **3** |

The bottom row is for the instructor.
Only the three score columns and A>C, C>A are authorized for public opening in S2.

> [!NOTE]
> **Why keep the comparisons?**
>
> Consider two elections with only A and B.
> Scores (5, 0), (0, 2), (0, 2) total 5–4 but B wins 2–1.
> Scores (3, 0), (2, 0), (0, 4) also total 5–4 but A wins 2–1.
> Even a perfect decryption of both totals cannot distinguish these runoffs.

#### R-LIF-01 → AT05

Create a unique sequential attempt number starting at 1.
Freeze the ciphertext and issue its code before passing the decision to the device.
The scripted scheduler alone knows future actions.
No mutation or relocking of the committed vector.

| Current state | Action | Next state |
| --- | --- | --- |
| New | Lock | LOCKED |
| LOCKED | Cast | CAST if accepted, otherwise REJECTED |
| LOCKED | Challenge | CHALLENGED with separate public and private findings |
| LOCKED | Abandon | ABANDONED |
| LOCKED | Pending at close | ABANDONED with warning |
| CAST | Freeze count set | COUNTED |

Close once.
Reject all other transitions with attempted action and state.
A replacement is a new attempt.
Terminal records contain no CAST or LOCKED states.
COUNTED denotes membership in the frozen tally, even if a later opening fails.
A missing trustee blocks completion.
Report INCOMPLETE in the run summary and do not emit a completed record.
If M = 0 use NO_BALLOTS, identity aggregates, no openings and no winner.

#### R-CNT-01 → AT06

Multiply COUNTED rows only.
Publish every encrypted aggregate.
Open all score totals first.
Use descending score and original candidate order for display only.
Two leaders tied for first both advance when no third shares that score.
For a two-person tie spanning the second-place cutoff compare those two head-to-head.
If equal, stop with UNRESOLVED_TIE.
Three or more sharing a cutoff score give UNSUPPORTED_TIE.
Ignore ties below the cutoff.

#### R-CNT-02 → AT06, AT07

For the runoff, count strict preferences for the two finalists.
No preference equals M minus both counts.
Larger preference count wins.
Equal counts favour the higher score total.
Equal scores too give UNRESOLVED_TIE.
Never resolve by file order, seed or identifier.
Record each applied tiebreak in order.
This is a classroom subset of STAR rules.

In pairwise mode open only the two directional aggregates for each needed pair, in slot order.
Cache prior openings.
Use reason `cutoff` or `runoff`.
Never request contributions for individual cast slots.

In scores mode, when a comparison is first needed, open every counted score vector once in sequence and slot order.
Reuse it for all comparisons.
Print SECRECY BROKEN with number of ballots and slots.
Verify these scores sum to the published totals.
This deliberately revealing baseline is one possible design.

For an out-of-range score stop after the score stage.
For an invalid pair finish both directions and stop.
If either count exceeds M or their sum exceeds M, issue INVALID_TALLY.
Never publish negative abstentions or a winner.
Report an inconsistency without assigning blame.

<a id="s6"></a>

## 6 Challenge, rule checks and observer views

#### R-CHL-01 → AT08

A challenge publishes the device's claimed vector and all its nonces.
Recompute ciphertexts, check score range, derive counters from the claims and compare.
No trustee participates.
Independently compare claimed scores with private intended scores.
Record each result separately, including first differing slot.
The private verdict AUDIT_PASSED requires all checks.
Otherwise use AUDIT_FAILED.
Neither outcome permits casting that attempt.
A voter who never challenges may miss a substitution.

#### R-DEV-01 → AT09

Always validate syntax, group membership and shape.
With `rule_check = false` omit semantic validation at cast.
With `true` a privileged simulator checks actual encoded scores, all counters and their binding to the locked vector by re-encryption.
Print PLAINTEXT SIMULATION.
This bypasses the normal visibility boundary and produces no public proof.
A validly encoded swap can still pass.

| Single optional fault | Encoded vector | Challenge claim |
| --- | --- | --- |
| `swap:A:C` | Exchange A and C, recompute comparisons | Actual encoded vector |
| `swap-and-lie:A:C` | Same exchange | Original vector with original nonces |
| `score:A:50` | Replace one score and recompute comparisons | Actual vector |
| `counter:A>C:50` | Replace that direction and set reverse to zero | Actual vector |

Allow distinct existing candidate names, values 0…q − 1 and counter faults only in pairwise mode.
Keep original intentions in range.
Reject unrecognized directives.
The public observer sees a challenge discrepancy only when published evidence demonstrates one.
A receipt view shows only the short code.
A challenge view also shows published claims and verification.
A private coercer lesson explains that a challenge proves nothing about a later cast, and that observation of voting or access to toy secrets defeats privacy.

<a id="proofs"></a>

#### R-PRF-01 → AT13

With `proofs = true` every device proves, for every attempt, that each locked value is allowed, without revealing it.
The proof is the range proof of ElectionGuard 2.1 §3.3.7 (Verification 6), written for both forms: a = g<sup>r</sup>, b = base<sup>m</sup>·h<sup>r</sup>, where base is g, or h in the ElectionGuard form.
Each score slot proves m ∈ {0, …, 5} and each comparison slot m ∈ {0, 1}.
In pairwise mode each candidate pair also proves that the product of its two directions locks 0 or 1, using the summed nonce: the contest limit of eq. 62 with L = 1.
For each candidate value j the device commits (a<sub>j</sub>, b<sub>j</sub>) = (g<sup>u<sub>j</sub></sup>, h<sup>u<sub>j</sub></sup>·base<sup>(m−j)·c<sub>j</sub></sup>), choosing c<sub>j</sub> first for every j ≠ m.
The challenge c is the SHA-256 of the canonical array `["star-toy/range-proof/v1", manifest_hash, seq, subject, R, a, b, a0, b0, …, aR, bR]`, read as a number mod q.
The subject is the slot name, or `X>Y+Y>X` for a pair.
The real branch takes c<sub>m</sub> = c − Σ<sub>j≠m</sub> c<sub>j</sub>, and every v<sub>j</sub> = u<sub>j</sub> − c<sub>j</sub>·r mod q.
A verifier recomputes a<sub>j</sub> = g<sup>v<sub>j</sub></sup>·a<sup>c<sub>j</sub></sup> and b<sub>j</sub> = h<sup>v<sub>j</sub></sup>·(b/base<sup>j</sup>)<sup>c<sub>j</sub></sup>, hashes them, and requires c<sub>0</sub> + … + c<sub>R</sub> ≡ c with every c<sub>j</sub> and v<sub>j</sub> below q.
Derive u<sub>j</sub> and the simulated c<sub>j</sub> from the slot nonce with SHA-256, so runs replay exactly (L-02).
A device whose value lies outside the range has no real branch: it simulates every branch, and its challenges add up to c only by a 1-in-q accident.
The box checks every proof before it accepts a cast and refuses a failing ballot in public, naming the proof and the two numbers that differ.
With `rule_check = true` the privileged check still runs on ballots whose proofs verify.
Proofs replace L-05.
L-15 remains, because a comparison of 0 or 1 that contradicts the scores passes every range proof (S11c).
In a toy group a cheater forges a proof after about q tries (L-01).

- **TC-U17** (range-proof page): in the toy-eg group, Enc(1, 20) = (9104, 17792) with u = 17, 88, c<sub>0</sub> = 30 and c = 77 gives the commitments (53680, 55199), (14837, 16862) and the proof (c<sub>0</sub>, c<sub>1</sub>, v<sub>0</sub>, v<sub>1</sub>) = (30, 47, 52, 37).
- **TC-U18**: knowing c = 40 in advance, v = 5 "proves" that (9104, 17792) encrypts 0, with the commitment (57029, 51259).
  The contest total of Enc(1, 20) and Enc(0, 33) is (52225, 17463) = Enc(1, 53).
- **TC-U19**: with q = 127, a forger who varies c<sub>0</sub> and c<sub>1</sub> finds a proof that Enc(2, 7) locks 0 or 1 within 20q tries, and both verifiers accept it.

<a id="s7"></a>

## 7 Reporting and replay

#### R-LOG-01 → AT10

Produce `public.json`, `public.txt`, `audit.json` and a separate `lesson.txt`.
With explicit secret opt-in also produce `private-trace.jsonl` and mark both private outputs SECRET • SYNTHETIC DATA.
Never include private traces in the public directory when exporting.
Keep public and private output paths visibly distinct. `public.json` alone suffices for audit.
Do not publish a private fixture digest that can serve as a guess check.

| Stage | Required explanation in full private lesson |
| --- | --- |
| 01 Predict | Purpose, shortcut list, intentions and prediction questions with answers deferred to reconciliation, audience boundaries |
| 02 Configure | Every field and provenance, p/q/g checks, separate capacity and nonce budgets, roster and policy |
| 03 Establish keys | Each x<sub>i</sub>, g<sup>x<sub>i</sub></sup>, expected versus derived, cumulative joint product |
| 04 Prepare | Intended versus encoded scores, each comparison, fault effect, slot map |
| 05 Lock | For each slot show m, r, g<sup>m</sup>, g<sup>r</sup>, h<sup>r</sup>, product before reduction, reduced pair and running ballot composition |
| 06 Commit and decide | Exact hash input, digest, receipt, action, state before and after, acceptance or disclosure reason |
| 07 Aggregate | Included and excluded sequence numbers with reasons, every prior pair, operand, result, M and bounds |
| 08 Open | Request reason, target, trustee contributions, product, inverse, unmasked element, each decoding trial through match or bound |
| 09 Decide | Scores, finalists, tiebreaks, preferences, no preference, outcome, actual openings versus permitted list |
| 10 Reconcile | Compare intended, encoded and reported results. Show first divergence, evidence, unverified assumptions and one change to try next. |

Each JSONL event has `step` (monotonic integer), `phase`, `actor`, `visibility`, `subject`, `operation`, `inputs`, `formula`, `substitution`, `output`, `reason`, `shortcut`, `check` and `verdict`.
Use null for inapplicable values.
Tag each sensitive operand with its normal audience.
Repeated steps use stable ordering.
Render text and JSONL from the same events.
Explain mathematical operations at the level of modular powers and products.
Bit-level exponentiation traces are optional.

### Example excerpt from S2, with the private display enabled

```text
[device v1][SECRET] A = 3, r = 101. Encode 4^3 mod 2039 = 64.
[device v1][PUBLIC] A lock = (534,861). This is one of nine slots.
[server][PUBLIC] Multiply the three A locks → (480,1073).
[trustees][PUBLIC] A contributions = 1627,1147,1077. Product = 1323.
[auditor][PUBLIC] 1073 × 954 mod 2039 = 64. Powers 1,4,16,64 → 3.
[auditor][PUBLIC] Arithmetic matches. Contribution correctness remains unproved.
```

#### R-LOG-02 → AT11

The same fixture and options shall produce identical artifact bytes.
Use UTF-8, LF, no timestamps, absolute paths, random identifiers or locale-dependent numbers in artifacts.
Keep diagnostic paths on stderr.
Report exact expected versus actual values and first mismatching field.
Run all applicable assertions.
Tests must distinguish a failed lesson prediction from a failed election check.

<a id="s8"></a>

## 8 Public record and independent checks

#### R-REC-01 → AT10

`S2.public.json` is the exact reference instance.
Version 1 canonical JSON uses ASCII strings, recursively sorted object keys, compact comma and colon separators, arrays in specified order, lowercase JSON literals, decimal integers and no floats or duplicate keys.
Escape quote and backslash using a backslash.
Disallow control characters.
Hash compact bytes without a final newline.
End each saved JSON file with one LF.
Hash means lowercase hexadecimal SHA-256.

- **manifest** contains exactly `version`, `id`, `title`, `p`, `q`, `g`, `candidates`, `mode`, `rule_check`, `tie_policy`, `trustee_count`, `trustees` as ordered [id, h<sub>i</sub>] rows, `joint_h` and `slots`.
  Derive slots from the contest. `manifest_hash` hashes that object.
  With `proofs = true` the manifest adds `"proofs":true`.
- **ballots** contains every attempt in sequence.
  Each object has `seq`, `pairs` as ordered [a, b] rows, `hash`, `code` and terminal `state`.
  Only CHALLENGED adds `reveal` with `values` and `nonces` arrays.
  With proofs on, every attempt adds `proofs` with `slots`, one `{"c":[…],"v":[…]}` object of R + 1 numbers per slot, and `pairs`, one per candidate pair in pairwise mode (empty in scores mode).
  Never include intent comparisons, private labels, cheat flags, seeds, cast nonces or private exponents.
- **hash** covers the canonical array `["star-toy/ballot/v1", manifest_hash, seq, pairs]`. **code** groups the first 16 hexadecimal digits in uppercase groups of four separated by hyphens.
  Use the full digest for matching.
  On ambiguous short code require the full digest.
  The hash commits before the decision, so it does not authenticate the later state.
- **aggregates** is the ordered encrypted column vector. **openings** is an ordered array of objects with `target` (0 for aggregate, otherwise sequence), `slot`, `reason` (score, cutoff or runoff), `shares` in roster order and `value` (integer or null for failed bounded decoding).
  Scores-mode individual openings use the first comparison reason.
  Disclosures on challenge are separate.
- **result** requires `counted`, `totals` in candidate order, `finalists` in display order, `runoff` as [first preferred, second preferred, none], `winner`, `outcome` and `opened` as [number of score aggregates, number of directional aggregates, number of distinct cast ballots opened].
  Use null for unavailable fields and failed totals within an array.
  Add `tiebreaks` only if used, as an ordered array of `finalist-head-to-head` or `runoff-score-total`.
  Valid outcomes are DECIDED, NO_BALLOTS, UNRESOLVED_TIE, UNSUPPORTED_TIE and INVALID_TALLY.
  Only DECIDED has a non-null winner.

<a id="lesson-6"></a>

#### R-AUD-01 → AT12

An independent reader shall accept only the public file.
It must work in an empty directory with the fixture removed.
Reimplement aggregation and STAR decisions separately from the producer.
Share serialization and elementary arithmetic only.
Record each check as an object with `id`, `scope`, `subject`, `expected`, `actual`, `status` and `explanation`. `audit.json` contains checks in execution order, overall, outcome and limitations.
Use PASS, FAIL, FINDING, NOT_VERIFIED or NOT_APPLICABLE.

| Check | Evidence and decision |
| --- | --- |
| A01 Structure | Reject unknown or missing fields, private fields, invalid bounds, group elements, roster, shapes, duplicate or missing sequence numbers and invalid final states. Recompute joint key. |
| A02 Binding | Recompute manifest hash, full ballot digests and display codes. Compare receipts externally if supplied by the voter. |
| A03 Disposition | Rebuild counted set from final states, count attempts by state, enforce reveal placement, and check aggregate capacity. |
| A04 Challenge | Re-encrypt all disclosures and validate semantics. A well-formed disclosure that contradicts the lock is a FINDING. Missing required evidence is FAIL. Private intent is NOT_VERIFIED. |
| A05 Addition | Recompute every column product from COUNTED rows including unopened columns. Compare all components. |
| A06 Opening policy | Independently reconstruct the required sequence and targets as the count proceeds. Fail on extra, duplicate or missing openings and any individual pairwise-mode opening. |
| A07 Arithmetic | Check contribution count and membership, recompute D and Y, verify bounded decode and ranges. Impossible tallies fail. Report trustee correctness NOT_VERIFIED. |
| A08 Recount | Independently recompute finalist selection, preference totals, tie path, outcome and opening counts. Compare every result field. |
| A09 Coverage | Always list missing proofs of ballot validity, trustee correctness, authentic board completeness, eligibility, voter intent, privacy and coercion resistance. With proofs on, list comparison consistency instead of ballot validity in pairwise mode, and neither in scores mode. |
| A10 Validity | With proofs on, run after A03: verify every range and pair proof of every attempt. A counted attempt with a failing proof is FAIL. A rejected attempt with a failing proof is PASS; with valid proofs it is NOT_VERIFIED under `rule_check`, otherwise FAIL. A failing proof on a challenged or abandoned attempt is a FINDING. |

Any FAIL gives INCONSISTENT and exit 3.
Otherwise give CONSISTENT_WITH_FINDINGS or CONSISTENT and exit 0.
Keep all findings visible.
Mark dependent checks skipped as NOT_APPLICABLE with reason when evidence fails.
An internally coherent fabricated record could pass.
A receipt should be compared with an independently retained copy.
No record-only check proves the entire board was preserved.

#### R-REP-01 → AT12

Private replay recomputes the record from the original fixture and compares canonical bytes.
In addition independently tabulate intended scores of counted attempts, actual encoded vectors and published results.
Check every nonce assignment, public key, disclosure and contribution against the private inputs.
Report separate verdicts for reproducibility, voter intent, ballot validity, public consistency and outcome.
An intentionally faulty scenario can replay exactly.
Never describe this privileged exercise as a public cryptographic proof.

<a id="s9"></a>

## 9 Scenario catalogue and answers

These are fixture authoring instructions.
The future runner always consumes explicit arrays.
Use S2 group, keys and policy unless stated.
Use the scenario ID as `id` and its description as `title` except where supplied.
In each independent case write consecutive nonces starting at 101 across attempts in slot order.
For the S1 comparison instead take the first three nonces from each S2 row.
All attempts cast honestly in pairwise mode with checking off unless specified.
Keep published numbers fixed for regression.
When varying inputs, give the variation its own fixture.
The seeded draft did not specify a full ciphertext transcript for S1–S7.
S2 is a new frozen reference preserving the original plaintext answers.

| Case | Input or single change | Expected result and lesson |
| --- | --- | --- |
| S1 · Scores only | S2 ballots in scores mode | A = 3, B = 1, C = 9. C over A 2–0, one neutral. Opened [3, 0, 3]. Nine individual scores revealed. |
| **S2 · Pairwise** | **Supplied fixture** | **Same result, opened [3, 2, 0]. No cast scores individually opened.** |
| S3 · Reversal | ABCD rows 5401, 5410, 0550 | Totals [10, 13, 6, 1]. B and A advance. B loses 1–2 to A. Opened [4, 2, 0]. |
| S4 · Runoff tie | ABCD rows 5451, 5410, 0550 | [10, 13, 11, 1]. B and C tie 1–1 with one neutral. B wins on 13 against 11. |
| S5 · Challenge | Challenge 313, cast replacement 313, cast 001, challenge 005 with `swap:A:C`, challenge 005 with `swap-and-lie:A:C`, cast replacement 005 | Three challenges and three counted. S2 totals. Challenge 1 passes. Attempt 4 reveals 500 accurately but intent differs. Attempt 5 claims 005 and fails re-encryption. One public finding, two private failures. |
| S6a · Impossible count | S2 with `counter:A>C:50` on v3 | [3, 1, 9]. Diagnostic A>C = 50 and C>A = 1. Invalid tally, no winner, audit exit 3. Naive comparison would favour A. |
| S6b · Privileged check | S6a with `rule_check = true` | Reject v3. Totals [3, 1, 4]. C wins 1–0 with one neutral. Public cannot verify reason for rejection. |
| S6c · Plausible error | S3 with `counter:B>A:1` on v1 | Same scores. B now wins 2–1. Public arithmetic passes. Private replay detects incorrect comparison and a changed winner. With checking enabled reject v1. |
| S7 · Observer | Cast 313, challenge 500, cast replacement 001, cast 005 | One challenge. S2 totals. Observer sees the disclosed 500 and only a receipt in the cast receipt view. |
| S8 · Optional probability | n independently challenged faulty attempts at 10% each, every challenged fault detectable | Probability of at least one detection is 1 − 0.9<sup>n</sup>. For 1, 10, 20 faults expect 10.0%, 65.1%, 87.8%. No guarantee for predetermined choices. |
| S9 · Cutoff | ABC rows 532, 532, 502 | [15, 6, 6]. B beats C 2–1 for second. A beats B 3–0. Opened [3, 4, 0]. |
| S2-EG · ElectionGuard form | S2 votes with `form = "electionguard"`, toy-eg group, guardians G1–G3 with x = 5, 9, 4, nonces 20–46 | Same result as S2, opened [3, 2, 0]. The election key is 16191. The checkpoints are below. |
| S10 · Boundary | AB rows 50, 05. Separately ABC row 333. Separately no attempts. | First case UNRESOLVED_TIE after 1–1. Second UNSUPPORTED_TIE before runoff. Third NO_BALLOTS. |
| S11a · Proved ballots | S2 with `proofs = true` | Same result as S2. Every proof verifies. Coverage lists comparison consistency instead of ballot validity. |
| S11b · Impossible count, proved | S6a with `proofs = true` | The box refuses v3 in public: the range proof for A>C fails. Totals [3, 1, 4], C wins 1–0 as in S6b, and anyone can confirm the reason. |
| S11c · Plausible error, proved | S6c with `proofs = true` | Every proof verifies and B still wins 2–1: a wrong comparison of 1 passes the range proofs (L-15). With `rule_check = true` the privileged check rejects v1, which the audit reports as NOT_VERIFIED. |

### S2 numerical checkpoints

The accompanying public file is the byte-level expected output.
The first receipt is `D7FC-F762-1D72-41E8`.
The other two are `8B68-104F-CAA7-8AF4` and `F283-D547-B491-05F4`.
Revision 3 reproduced all three from `S2.toml`.
The manifest title is "Three voters, pairwise".

| Slot | Aggregate | Trustee contributions in order | D | D inverse | Unmasked | Decoded |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| A | (480, 1073) | 1627, 1147, 1077 | 1323 | 954 | 64 | 3 |
| B | (135, 283) | 1720, 1086, 133 | 1600 | 562 | 4 | 1 |
| C | (484, 558) | 45, 1430, 1336 | 1243 | 1186 | 1152 | 9 |
| A>C | (921, 1438) | 415, 460, 1920 | 1438 | 648 | 1 | 0 |
| C>A | (1852, 1440) | 1712, 80, 629 | 90 | 1382 | 16 | 2 |

### S2-EG numerical checkpoints

Group (59183, 127, 32616).
Guardians G1, G2, G3 with x = 5, 9, 4 have keys 821, 54328 and 59105, and K = 16191.
The v1/A lock is (9104, 6461).
The manifest title is "Three voters, ElectionGuard form".
The receipts are `889B-0319-A706-F30D`, `A862-688D-F7E5-FE03` and `9350-E37D-AD55-8AE1`.

| Slot | Aggregate | Contributions M<sub>i</sub> | M | M inverse | Unmasked | Decoded |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| A | (58278, 14233) | 24677, 14953, 49281 | 58018 | 23724 | 24677 | 3 |
| B | (6197, 47084) | 44262, 7056, 2070 | 14233 | 10990 | 16191 | 1 |
| C | (48662, 28233) | 55199, 48359, 55977 | 35819 | 8843 | 30525 | 9 |
| A>C | (4526, 28233) | 48214, 9781, 46902 | 28233 | 44262 | 1 | 0 |
| C>A | (24529, 14953) | 53680, 21029, 45553 | 3465 | 26611 | 26974 | 2 |

Decoding uses powers of K: 1, 16191, 26974, 24677, …

<a id="s10"></a>

## 10 Acceptance and delivery

Each AT group is mandatory for its milestone.
The fixture `expect` table accepts the result fields, `joint_h`, `public_audit`, `challenged`, `rejected`, `public_findings` and `private_failures`.
Use `outcome` and omit null fields in TOML.
Test exact equality including array order.
Negative test files are separate from the ordinary passing set.

| ID | Check |
| --- | --- |
| AT01 | Reject misspelled fields, duplicate labels or candidates, six candidates, missing keys, score 6, wrong nonce length and malformed fault. Mutating expected winner alone changes only test verdict. |
| AT02 | TC-U06 accept (23, 11, 4), (23, 11, 2) and (59183, 127, 32616). Reject g = 1, 5, 22, 24, composite p = 21 and q = 14, and g = 2 for p = 59183 (2<sup>127</sup> mod p = 27962). TC-U07 reject 3, 204 or 26 counted ballots respectively in isolated capacity tests. Allow two counted plus one challenge if nonce budget permits. Reject r = 0, repeated r, x = q and joint key 1. |
| AT03 | Match TC-U01–05. Exhaust toy-23 message and nonce domains. Test all in-range sums and re-encryption by adding an encryption of zero with nonzero nonce. TC-U11 missing share blocks opening. TC-U12 replacing x = 211 by 212 in contribution calculation gives diagnostic 712. Omitting 890 gives 896 in raw diagnostic arithmetic. Both exceed 15. Match TC-U05-EG, TC-U12-EG, TC-U13 and TC-U14 (R-EG-01). |
| AT04 | All 36 ordered score pairs produce correct indicators. Verify 4, 9, 16, 25 slots. Alter one r to a spare value. Only that input slot changes in the ballot vector, dependent hashes and products change, plaintext outcome stays fixed. |
| AT05 | Refuse cast after challenge, challenge after cast, double cast and new lock after close. Verify pending exclusion, explicit abandonment, fresh replacements and S5. |
| AT06 | Run S1–S4, S9, S10. Verify exact opening targets and reasons. Include two tied leaders above a third and a tied second-place comparison with equal preferences. |
| AT07 | Compare S1 against S2. Audit fails after an extra individual opening in S2, even if its arithmetic is correct. |
| AT08 | S5 and S7. Distinguish valid disclosure with wrong intent from false disclosure. Verify every revealed counter too. |
| AT09 | S6a–c. Inject `score:A:50` as a separate variant. Verify out-of-range detection, rejection under rule checking, and the absence of invented no-preference counts. |
| AT10 | Verify every applicable L-ID at point of use, in logs and in final coverage. Test public schema by field path and data origin. A number equal to a secret may occur legitimately. Check no secret fields, private notes or labels leak. |
| AT11 | Repeat twice and compare bytes. Compare `S2.public.json` exactly and the S2-EG checkpoints and receipts. TC-U09 SHA-256 of `abc` equals `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Wrong winner assertion exits 1. |
| AT12 | Audit with no fixture. Separately alter a ciphertext, remove a counted row, change a product, omit a contribution, change winner, insert forbidden field or remove disclosure. Each exits 3. A coherent but unproved record must retain NOT_VERIFIED. Private replay flags fixture mismatch. |
| AT13 | TC-U17–19 and S11a–c. Honest proofs verify for every score and nonce of toy-23, in both forms. A score or counter outside its range is refused in public. Changing a response, swapping proofs between ballots or slots, or dropping a proof or the manifest flag each exits 3. Without `proofs` the S2 record stays byte-exact. |

**Build in this order.** M0 is the warm-up and plaintext oracle.
M1 covers inputs, arithmetic and trustees (AT01–03).
M2 adds slots, life cycle and both tally modes (AT04–07).
M3 adds challenges and faults (AT08–09).
M4 completes independent audit and cross-language replay (AT12).
M5 (optional) adds the 2-of-3 threshold (TC-U15) and derived nonces (TC-U16) from your pages.
M6 (optional) adds the proofs from your pages.
Schnorr key proofs would block TC-U14.
Range proofs are done (R-PRF-01, AT13): they replace the privileged `rule_check` for allowed values, but not for comparison consistency.
Decryption proofs would turn the NOT_VERIFIED trustee correctness in A07 into PASS.
Require the relevant reporting and deterministic checks AT10–11 from the first milestone onward.
Errors are structured and never cause a traceback or panic for invalid user data.
Keep the library separate from the CLI.
A Rust port uses stable edition 2024, no unsafe, tested TOML, JSON and SHA-256 crates, `cargo test` and Clippy with warnings denied.

**Deferred decisions.** Retire TC-U08 and TC-U10 from v1 with SplitMix64.
A later generator can emit explicit fixtures for review before execution.
Retain the frozen files for baseline tests.
Defer time targets until a machine, output level and benchmark corpus are defined.
Later lessons may cover verifiable decryption, comparison consistency proofs, threshold keys and sampling.
A proof that each counter is a bit alone does not establish consistency with the scores.

<a id="s11"></a>

## 11 Reading guide

- [STAR voter guide](https://www.starvoting.org/voters_guide) covers scoring and automatic runoff.
  Equal preferences explains neutral ballots.
- STAR tie guidance ([official rules](https://www.starvoting.org/technical_specifications) and [the full tie-breaking chain](https://masiarek.github.io/star-voting-library/01_STAR/01_Learn/Tie_Breaking_STAR/tie_breaking.html)) gives context for the intentionally abbreviated toy-v1 policy.
- Helios v3 verification specification ([Helios Voting](https://vote.heliosvoting.org/)) illustrates public verification, election data and trustee evidence.
- [ElectionGuard specifications](https://electionguard.vote/spec/) provide further reading on challenge disclosures and verifiable election records.
  This toy defines its own encoding, hashes, opening policy and record.
- Your ElectionGuard 2.1 study pages: see the table in the [ElectionGuard appendix](#r3).
- Not in this repository: the tutorial *Counting STAR votes without opening a single ballot*, which this toy follows, and *Stepping stones to cryptography* (remainders, powers, inverses).

---

Completion criterion.
A beginner can explain why 12 decodes to 5 in the first lesson.
An implementer can match S2 byte for byte.
An auditor can identify exactly which claims remain unsupported even when every test passes.

> [!TIP]
> **Numbers checked independently (13 December 2026, Revision 3)**
>
> Recomputed from scratch, all match: the hand check (12, 2), (8, 16), (8, 4), product (4, 9), decode 5; trustee keys 500, 991, 1716 and joint key 727; TC-U05 locks, product (529, 854), contributions 800, 631, 166, D = 17, inverse 120, 530 = 4¹⁰; the v1/A lock (534, 861); every row of the S2 checkpoint table (aggregates, contributions, D, inverse, unmasked, decoded); TC-U12 diagnostics 712 and 896; the plaintext results of S1–S4, S6b, S6c and S9; S8's 10.0%, 65.1%, 87.8%; SHA-256 of `abc`.
>
> Revision 3 also reproduced the three S2 receipt codes from `S2.toml`.
> It recomputed every ElectionGuard number: the S2-EG checkpoints and receipts, TC-U05-EG, TC-U12-EG and TC-U13–16.
> All match your pages where they appear there.

<a id="r3"></a>

## Appendix · ElectionGuard alignment (new in Revision 3)

This appendix is for readers who know Revision 2 or the ElectionGuard 2.1 study pages.
Revision 3 keeps every Revision 2 requirement, the `S2.toml` fixture (p = 2039) and its byte-exact public record.
It adds one optional fixture field, `form`, so the same program also runs in the ElectionGuard 2.1 ciphertext form with the toy group from your study pages.
Hub page: [ElectionGuard - nonces](https://docs.google.com/document/d/1_LFCdFfiUSnOqaz9Q21jaAjXisZrpxGexUffGQqL18Q/edit).
Earlier versions are in the git history (links at the end of this page).

### Changes from Revision 2

| Topic | Revision 2 | Revision 3 |
| --- | --- | --- |
| Ciphertext form | Tutorial only: (a, b) = (g<sup>r</sup>, g<sup>m</sup>·h<sup>r</sup>) | Optional `form = "electionguard"`: (α, β) = (g<sup>ξ</sup>, K<sup>σ+ξ</sup>). The score sits on K, so decoding counts powers of K. Without the field the form is `tutorial`, so `S2.toml` is unchanged. |
| Group check | q = (p − 1)/2, a safe prime | Any prime q dividing p − 1. This accepts p = 59183 = 466·127 + 1 from your pages. New preset toy-eg (59183, 127, 32616). |
| Capacity at q = 127 | — | 5M < 127, so at most 25 counted ballots. Nonce budget 126 slots: 14 three-candidate pairwise attempts. |
| Manifest | Exactly 14 fields | The same 14 fields. A 15th field, `form`, appears only for the ElectionGuard form, so S2's bytes do not change. |
| S2 receipts | Given but not checkable from the page | Reproduced from `S2.toml`. The manifest title is "Three voters, pairwise". |
| Tests | TC-U01–12 | Adds TC-U05-EG and TC-U12-EG, plus TC-U13 nonce reuse, TC-U14 rogue key, TC-U15 2-of-3 threshold and TC-U16 derived nonces, all with numbers from your pages. |
| Shortcuts | L-01–L-15 | Adds L-16: only the ciphertext form follows ElectionGuard. |
| Scenarios | S1–S10 | Adds S2-EG, the S2 votes in the ElectionGuard form. |

### Same idea, the letters on your pages

| On your pages | Fixture and record | Meaning | S2-EG value |
| --- | --- | --- | --- |
| p, q, g | `p`, `q`, `g` | Clock size, steps before powers of g repeat, repeated multiplier | 59183, 127, 32616 |
| s<sub>i</sub> | `trustees[i].x` | Guardian i's secret | 5, 9, 4 (sum s = 18) |
| K<sub>i</sub> = g<sup>s<sub>i</sub></sup> | `trustees[i].expected_h` | Guardian i's public key | 821, 54328, 59105 |
| K = ∏K<sub>i</sub> = g<sup>s</sup> | `joint_h` | Election public key. Nobody holds s. | 16191 = g<sup>18</sup> |
| σ | `scores` and counters | Selection value: a score 0–5 or a comparison 0/1 | v1 = 3, 1, 3 |
| ξ | `nonces` | One fresh nonce per slot | 20, 21, …, 46 |
| (α, β) | `pairs` [a, b] | Ciphertext | v1/A = (9104, 6461) |
| M<sub>i</sub> = A<sup>s<sub>i</sub></sup> | `openings[].shares` | Partial decryption by guardian i | see S2-EG checkpoints |

### Your ten study pages in this toy

| Page | Where it appears | Status |
| --- | --- | --- |
| [ElectionGuard 2.1 - study map](https://docs.google.com/document/d/1EEZtVqBP49wJ2Dd_L7li5IpV3VbLkq5I4YizZx0Yv0U/edit) | Reading order for lessons 1–6 | Core |
| [Ciphertexts](https://docs.google.com/document/d/1sJFYDS-fP9u6zh0M3_TZAUsbKz-lgfE64ljBJRHfMFM/edit) | R-MATH-02 ElectionGuard form; TC-U05-EG (three voters → 2) | Core |
| [ElectionGuard - ballot encryption and nonces](https://docs.google.com/document/d/1d2woi33mZb8uKSVcyLKnrj271CXOKMscRJxDEs-Z5x4/edit) | R-BAL-01, one nonce per slot; TC-U13 nonce reuse | Core; derived nonces (TC-U16) in M5 |
| [ElectionGuard - key generation (key ceremony)](https://docs.google.com/document/d/1RM5D3ZFZ5m4HRyoENWL-c-Bt0a-HlX9Pt-TZevOmvCY/edit) | Trustees = guardians G1–G3; TC-U14 rogue key; TC-U15 2-of-3 | Core n-of-n; threshold in M5 |
| [Challenged ballots (Benaloh challenge)](https://docs.google.com/document/d/1obNAO-V8ts91aBdaMJla4QTaGFYPtxIbq0SHQgqIfiA/edit) | R-CHL-01, S5, S7, S8 | Core |
| [ElectionGuard - challenged ballots and decryption with nonces](https://docs.google.com/document/d/1L3mUpuPE66hhVPpO4zn9C7HAsW-c-2A0hllJ0ol02w8/edit) | Challenge check β·(K<sup>ξ</sup>)<sup>−1</sup> = K<sup>σ</sup> | Core; the toy reveals every nonce, ElectionGuard the ballot nonce (L-02, L-16) |
| [ElectionGuard - hash function H and domain separation](https://docs.google.com/document/d/1NirnTbfoH8eqdLlpFMyy1RJjw1zH0sArJCR4OotaqfI/edit) | Manifest hash, ballot hash, receipt code | Shortcut L-16: plain SHA-256 of canonical JSON |
| [ElectionGuard - proofs of ballot correctness (range proofs)](https://docs.google.com/document/d/1AaP_z30yrKlKBhoewbt8gZCwxKjH26qo7Yq51QJiO7c/edit) | R-PRF-01 with `proofs = true`: replaces the privileged `rule_check` for allowed values (S11a–c) | Done in M6; TC-U17–19 use its numbers |
| [ElectionGuard - signed hashed ElGamal and contest data](https://docs.google.com/document/d/1bdaHjo6FeeEbetbvMTzW8KnpnKC0dXCwtEEGg-diPv4/edit) | Encrypted ballot nonce, contest data | Out of scope (L-16) |
| [ElectionGuard - pre-encrypted ballots and short codes](https://docs.google.com/document/d/1m2uhRhZeywzSKztPKHdUnDVOJ67ngJ-pmYXeXRZEPGM/edit) | — | Out of scope |

#### R-EG-01 → AT03, AT11

With `form = "electionguard"`, lock σ with ξ as α = g<sup>ξ</sup>, β = K<sup>σ</sup>·K<sup>ξ</sup> = K<sup>σ+ξ</sup>, where K is the joint key.
Aggregation, trustee contributions M<sub>i</sub> = A<sup>s<sub>i</sub></sup> and the mask removal are unchanged.
Decode by powers of K, not g.
Add `"form":"electionguard"` to the manifest.
Emit shortcut L-16 at Configure.
Everything else in this document applies unchanged.

> [!NOTE]
> **ElectionGuard checks • from your pages**
>
> - **TC-U05-EG** (Ciphertexts page).
>   Encrypt three yes/no votes: Enc(1, 20) = (9104, 17792), Enc(0, 33) = (6461, 23442), Enc(1, 50) = (14100, 9781).
>   Their product is (17614, 3465), and 17614 = g<sup>103</sup>.
>   The contributions 49450, 37194 and 10990 multiply to 50194.
>   The inverse is 33690.
>   Unmasking gives 26974 = K<sup>2</sup>, so the tally is 2.
> - **TC-U12-EG**.
>   Computing G1's contribution with 6 instead of 5 gives diagnostic 88.
>   Omitting G3 gives 39.
>   Both exceed 3, the largest honest total.
> - **TC-U13 nonce reuse**.
>   Enc(0, 20) = (9104, 2070) and Enc(1, 20) = (9104, 17792).
>   The equal α shows the reuse. 17792 / 2070 = 16191 = K<sup>1</sup>, so the votes differ by 1, and no secret is needed to see it.
> - **TC-U14 rogue key**.
>   G3 waits for K<sub>1</sub> and K<sub>2</sub>, then publishes K<sub>3</sub>′ = g<sup>50</sup>/(K<sub>1</sub>K<sub>2</sub>) = 26974.
>   The joint key becomes 14100 = g<sup>50</sup>.
>   Then Enc′(1, 20) = (9104, 40496), and G3 alone opens it: 40496 / 9104<sup>50</sup> = 14100 = K′<sup>1</sup>.
>   Proofs of key possession (L-04) are the defence.
> - **TC-U15 2-of-3 threshold** (M5).
>   The shares are z = 39, 60, 81 of P(x) = 18 + 21x.
>   Lagrange weights at 0 (mod 127) are 65, 63 for (1, 3); 3, 125 for (2, 3); and 2, 126 for (1, 2).
>   The partials 17614<sup>z</sup> are 50129, 55199 and 14837.
>   Every pair combines to 50194, so the tally is 2.
> - **TC-U16 derived nonces** (M5).
>   With ξ = 113 and 75, derived on your Nonces page, Enc(1, 113) = (34093, 9104) and Enc(0, 75) = (48359, 50129).

> [!TIP]
> **Look closely • consecutive nonces leak (L-02)**
>
> In S2-EG v1, A>B (σ = 1, ξ = 23) and B>A (σ = 0, ξ = 24) both have β = 33690, because 1 + 23 = 0 + 24.
> C and A>C share β = 44262 (3 + 22 = 0 + 25).
> Each α is the previous α times g: 35819 × 32616 mod 59183 = 84.
> So anyone can see that the nonces are consecutive and compare the selections.
> The full private lesson shall point out repeated α steps and equal β values within a ballot.

---

13 December 2026 · Revision 2 plus ElectionGuard alignment · Builds on the tutorial *Counting STAR votes without opening a single ballot* and your ElectionGuard 2.1 study pages.
Revision 3 adds the ElectionGuard alignment to Revision 2 (the ChatGPT library file "STAR Toy FSD").
Earlier versions, in the git history: [Revision 3 as HTML](https://github.com/masiarek/star-toy/blob/a2707ac50bbe0240dda7304086a1e5e125d4d152/index.html), [Revision 2](https://github.com/masiarek/star-toy/blob/16c519868c7a0bc912214b079b05b5817d3aeaf8/revision-2.html) and [draft 1](https://github.com/masiarek/star-toy/blob/16c519868c7a0bc912214b079b05b5817d3aeaf8/SPEC.md).
