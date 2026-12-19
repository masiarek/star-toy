# STAR Toy · Learn homomorphic encryption with STAR voting

[Visit the website](https://masiarek.github.io/star-toy/) · [Try the interactive encryption lab](https://masiarek.github.io/star-toy/he.html)

**New to homomorphic encryption?** [Start with 2 + 3](https://masiarek.github.io/star-toy/learn.html#0).
[Brush up on the math](https://masiarek.github.io/star-toy/learn.html#basics) or jump right in.
The first four lessons use only two numbers. No terminal or knowledge of elections needed.
[Optional math and voting lessons](https://masiarek.github.io/star-toy/learn.html) include an encrypted STAR count using synthetic examples from the [STAR Voting Library](https://github.com/masiarek/star-voting-library/tree/master/01_STAR/02_Examples/cases).

[Follow the encrypted bulletin calculations](https://masiarek.github.io/star-toy/wrap-around.html#bulletin) · [Try five exercises](https://masiarek.github.io/star-toy/wrap-around.html#bulletin-exercises) · [Python example](https://masiarek.github.io/star-toy/wrap-around.html#bulletin-python)

### Companion guides

- [Division and remainders](https://masiarek.github.io/star-toy/division.html) — Start with −3 mod 12 and learn why different numbers can share a remainder.
- [Stepping stones to cryptography](https://masiarek.github.io/star-toy/stepping-stones.html) — Follow six short topics with a pocket calculator and self-checks.
- [How many ballots fit?](https://masiarek.github.io/star-toy/capacity-limits.html) — Change the number of candidates and compare the score limit with the nonce budget.
- [Count an encrypted STAR election](https://masiarek.github.io/star-toy/star-tutorial.html) — Change ballots and see which totals the trustees open.

### Getting started

This is a small, safe playground for one big idea: **counting votes without opening anyone's ballot.**
You don't need any cryptography or programming background.
If you can add, multiply and divide with a remainder, you can follow every step.
Everything here is tiny and fake on purpose, so you can check it by hand.

Go one step at a time.
Each step says what to do, what you should see and what it means.

## Before you start · Open a terminal in this folder

Every command on this page runs from the star-toy folder.
Get a copy and go into it:

```bash
git clone https://github.com/masiarek/star-toy.git
cd star-toy
```

Already have a copy? Just `cd` into its folder.
If you see `Unknown command: ./star-toy` or `command not found`, you're in another folder: `cd` into star-toy again.

[Read the modular arithmetic lesson](https://masiarek.github.io/star-toy/wrap-around.html) · [Try the encrypted bulletin](https://masiarek.github.io/star-toy/explorer.html#bulletin)

**Optional warm-up:** [Explore modular powers](https://masiarek.github.io/star-toy/explorer.html#powers) or open `explorer.html` locally.
Select Exponentiation and press **+q**. Why does the exponent change from 5 to 16 while the value stays 12?

## Step 1 · The idea, without any maths (2 minutes)

Imagine every vote is a number sealed inside a locked box.
These are special boxes: if you combine two locked boxes, the numbers inside are **added**, and the boxes stay locked.
So a counter can add up every vote without opening a single box.
At the end, only the box holding the **total** is opened, and several trustees must all help to open it.

That's all homomorphic encryption means here: you can do arithmetic on locked numbers.

## Step 2 · Add two scores in secret (5 minutes)

**Do:** open `he.html` in a web browser.
On a Mac, run `open he.html` in a terminal in this folder, or double-click the file.
Nothing needs to be installed.

**You should see:**

| Who | What they have |
|---|---|
| Voter A, score 2 | the locked pair (12, 2) |
| Voter B, score 3 | the locked pair (8, 16) |
| Counter | multiplies the pairs: (12 × 8, 2 × 16) → (4, 9), keeping remainders after dividing by 23 |
| Trustee | opens (4, 9) and gets **5** |

**What it means:** 5 = 2 + 3, yet the counter never saw the 2 or the 3.
Press "Change B's nonce": B's locked pair changes, but the total is still 5.
The nonce is a random number that makes the same score look different each time it's locked.

## Step 3 · Why the score totals are not enough (2 minutes)

STAR voting has two rounds: add up the scores, then a runoff between the top two, where each voter counts once for the finalist they scored higher.

> [!TIP]
> **Never heard of STAR voting?** Read [Welcome to STAR Voting](https://masiarek.github.io/star-voting-library/01_STAR/01_Learn/STAR_start_here.html) or watch "STAR Voting 101" on the [STAR Voting videos page](https://www.starvoting.org/videos), then come back.
> More links are in [Learn more](#learn-more).

**Do:** in a terminal in this folder, run:

```bash
./star-toy learn
```

**You should see:** two small elections.
In both, A has 10 points and B has 11.
Mark each voter A, B or = (no preference) on paper, and guess both winners.
Then check:

```bash
./star-toy learn --reveal
```

**What it means:** with the same totals, A wins one election and B wins the other.
The totals hide who preferred whom.
So for every pair of candidates the toy also locks two yes/no numbers ("did this voter score A above C?" and "C above A?") and adds those in secret too.

## Step 4 · Watch one small election (10 minutes)

**Do:**

```bash
./star-toy demo --trace summary
```

It prints about 60 lines, in 10 stages.

**What to look for:**

1. **Stage 01:** three voters and their scores for A, B and C. Predict the winner before reading on.
2. **Stage 08:** only the totals are opened: A 3, B 1, C 9. No single ballot is opened.
3. **Stage 09:** C and A go to the runoff. Only the two "C above A?" and "A above C?" totals are opened: C 2, A 0. One voter scored them equally. **C wins.**
4. **Stage 10:** the toy checks your prediction and audits the public record: CONSISTENT.

**What it means:** a complete STAR election was decided while every individual ballot stayed locked.

## Step 5 · See every calculation (when you're curious)

```bash
./star-toy demo
```

This is the same election with every multiplication and remainder shown (about 230 lines).
You can check each line with a calculator.

## Words you will meet

| Word | Meaning here |
|---|---|
| lock (encrypt) | turn a score into a pair of numbers that hides it |
| pair | the two numbers that make one locked score |
| nonce | a random number used once when locking; it makes the same score look different each time |
| mod 23 | keep the remainder after dividing by 23, like a clock with 23 hours |
| trustee | one of several people who must all help to open a total |
| runoff | STAR's second round between the two highest-scoring candidates |
| receipt | a short code a voter can use to find their locked ballot on the public board |

## Learn more

### STAR voting, if it's new to you

Start at the top; each takes a few minutes.

| Link | What you get |
|---|---|
| [Welcome to STAR Voting](https://masiarek.github.io/star-voting-library/01_STAR/01_Learn/STAR_start_here.html) | A gentle start, from the STAR Voting Education & Test-Case Library |
| [Voting 101](https://masiarek.github.io/star-voting-library/07_Concepts/curriculum/CURRICULUM_101.html) | The ballot, the two rounds and the spoiler problem |
| [How to vote](https://docs.bettervoting.com/help/how_to_vote.html) | What a voter actually does, on BetterVoting |
| [STAR Voting videos](https://www.starvoting.org/videos) | "STAR Voting 101" and short comparisons of voting methods |
| [About STAR Voting](https://www.starvoting.org/star) and [A Voter's Guide](https://www.starvoting.org/voters_guide) | The explanation from STAR Voting itself |
| [STAR voting on Wikipedia](https://en.wikipedia.org/wiki/STAR_voting) | A neutral overview with history |
| [BetterVoting](https://bettervoting.com/) | Run a free STAR poll with friends and watch both rounds happen |

### STAR in more depth

| Link | What you get |
|---|---|
| [STAR tie-breaking: the full chain](https://masiarek.github.io/star-voting-library/01_STAR/01_Learn/Tie_Breaking_STAR/tie_breaking.html) | Every tie rule; this toy implements only a short version (`toy-v1`) |
| [Ties](https://docs.bettervoting.com/help/ties.html) and [Counting and results](https://docs.bettervoting.com/help/counting_and_results.html) | How BetterVoting reports results and ties |
| [STAR Voting technical specifications](https://www.starvoting.org/technical_specifications) | The official rules (PDF) |
| [STAR Voting Education & Test-Case Library](https://github.com/masiarek/star-voting-library) | Real elections as test cases you can count yourself |
| [BetterVoting documentation](https://docs.bettervoting.com/) | How the BetterVoting platform works, for organisers and developers |

### Research on STAR voting

There is not much research on STAR voting yet.
Several of these authors work with STAR Voting's advocacy group, so the work is not fully independent.

| Link | What you get |
|---|---|
| [STAR Voting, equality of voice, and voter satisfaction](https://link.springer.com/article/10.1007/s10602-022-09389-3) (Wolk, Quinn and Ogren, *Constitutional Political Economy*, 2023) | The main peer-reviewed paper: STAR's properties, and simulations comparing how well it picks good winners and how much it rewards tactical voting |
| [Ranked Choice Voting and the Center Squeeze in the Alaska 2022 Special Election](https://arxiv.org/abs/2303.00108) (arXiv preprint) | The ranked ballots of one real election, used to estimate how it might have gone under approval voting and STAR |
| [Candidate Incentive Distributions](https://arxiv.org/abs/2306.07147) (Ogren, arXiv preprint) | Which voters each method makes candidates court: under STAR, winning over opponents pays as much as pleasing the base |
| [Sets of Half-Average Nulls Generate Risk-Limiting Audits: SHANGRLA](https://arxiv.org/abs/1911.10035) (Stark, 2020) | One way to check many kinds of election result by sampling paper ballots, with STAR among the methods it covers. Independent of STAR's advocates |

### Counting votes in secret

| Link | What you get |
|---|---|
| [Is my vote secret?](https://docs.bettervoting.com/help/is_my_vote_secret.html) | BetterVoting's answer for its voters; compare it with the locked boxes in this toy |
| [Homomorphic encryption](https://en.wikipedia.org/wiki/Homomorphic_encryption) | Arithmetic on locked numbers, the idea behind Step 2 |
| [ElGamal encryption](https://en.wikipedia.org/wiki/ElGamal_encryption) | The lock this toy builds on |
| [ElGamal by hand](https://masiarek.github.io/cryptography-learning-library/07_Public_Key/elgamal_by_hand/index.html) | Step 2's numbers as a lesson: lock 2 and 3, multiply, open 5, then the three ways the toy breaks |
| [Counting under encryption](https://masiarek.github.io/star-voting-library/07_Concepts/topics/homomorphic_tallying.html) | Why STAR's runoff needs the pairwise slots, with scenario S2 worked as an example |
| [End-to-end auditable voting](https://en.wikipedia.org/wiki/End-to-end_auditable_voting) | Elections that voters and observers can check for themselves |
| [What is ElectionGuard?](https://electionguard.vote/) | A real system built on the same idea, with its [specification](https://electionguard.vote/spec/) |
| [Helios Voting](https://vote.heliosvoting.org/) | An open-source online voting system that counts encrypted ballots |
| [STAR-Vote](https://www.usenix.org/jets/issues/0101/bell) (Bell, Benaloh, Stark, Wallach and others, 2013) | A voting-machine design for Travis County, Texas, with encrypted ballots that voters can check. Only the name is shared: it is not about STAR voting |

## Where next

[What do L-01 through L-16 mean?](LESSONS.md) Explore the toy’s shortcuts with worked examples.

When the five steps feel easy, carry on with the lessons below.
Builders and reviewers: see [BUILDING.md](BUILDING.md) for every command, and [FSD.md](FSD.md) for the full specification.

### Lessons for going deeper

[Choose from seven lessons](FSD.md#lessons) or use the commands below.

| Lesson | Try |
|---|---|
| 0 Plain votes | Read the Predict stage of `./star-toy demo`, then work out S2 on paper |
| 1–3 Encode, lock, add and open | `python3 -m unittest tests.test_arith` (the p = 23 hand example), then `--trace full --show-secrets` on S2 |
| 4 Trustees | `--absent T3`. Then look at TC-U14, the rogue key, in `tests/test_arith.py` |
| 5 STAR | Compare S1 (scores mode: 3 ballots opened) with S2 (pairwise: none opened), then S3 |
| 6 Audit | Audit S5 and S6c. Predict what the public auditor misses, then run `replay` |



> [!WARNING]
> **For learning only, and insecure on purpose.** Never enter real votes or real keys.
> The private keys in this repository are published on purpose: anyone can recompute them in a millisecond ([SECURITY.md](SECURITY.md)).

## License

Copyright © 2026 Adam Masiarek. Released under the [MIT License](LICENSE).
