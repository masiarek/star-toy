# Welcome to STAR toy

This is a small, safe playground for one big idea: **counting votes without opening anyone's ballot.**
You don't need any cryptography or programming background.
If you can add, multiply and divide with a remainder, you can follow every step.
Everything here is tiny and fake on purpose, so you can check it by hand.

Go one step at a time.
Each step says what to do, what you should see and what it means.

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

## Where next

When the five steps feel easy, carry on with the lessons below.
Builders and reviewers: see [BUILDING.md](BUILDING.md) for every command, and [FSD.md](FSD.md) for the full specification.

### Lessons for going deeper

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
