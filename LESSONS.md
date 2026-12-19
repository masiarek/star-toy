# What the STAR Toy shortcuts mean

[Start with two hidden numbers](https://masiarek.github.io/star-toy/learn.html#0) · [Try the three-voter election](https://masiarek.github.io/star-toy/learn.html#9)

A shortcut is a choice that makes the exercise easier to follow.
Each one changes what you can conclude from the result.
The L-numbers in the lesson output point to these choices.

[Try the five-minute encryption lab](https://masiarek.github.io/star-toy/he.html) · [Choose a lesson](FSD.md#lessons) · [Read the requirements](FSD.md#shortcuts)

**Start with a puzzle.** Two elections have exactly the same scores, yet a public audit accepts different winners.
How can that happen?
[Investigate the comparison in L-15](#l-15).

## What can you see?

<a id="l-01"></a>

### L-01 · Small numbers

The lab uses a clock with 23 positions. After each multiplication, keep the remainder after division by 23.
For example, 4³ = 64 leaves 18.
You can fit the entire sequence of possible encoded totals on a single line.
That makes the calculation easy to check and the example unsuitable for protecting real votes.

<a id="l-02"></a>

### L-02 · A fresh number for each score

A **nonce** is a number used for one encryption.
In the lab, leave the scores at 2 and 3 and press **Change B’s nonce**.
B’s encrypted pair changes, even though the score stays 3.
Open the combined pair again. Does the total still equal 5?

The toy writes the nonces down in advance so everyone can reproduce the exercise.
Anyone with the private input file can read the scores too.

<a id="l-03"></a>

### L-03 · The teacher’s view

A private trace is a step-by-step account that can include information from inside each voting device.
For example, the built-in demo lets you see that voter 1 entered 3, 1 and 3.
A public observer sees encrypted entries for that cast ballot.
If you shared the private trace, what would the observer suddenly learn?
The trace can reveal every vote and the toy keys.

<a id="l-04"></a>

### L-04 · One program plays everyone

Imagine one student playing the voter, the ballot box and three trustees.
Five role labels still leave one student holding all the information.
The toy shows how messages move between roles, but running it cannot establish that independent people controlled the keys or that the device was unaware of a future challenge.

[Back to the shortcut table](FSD.md#shortcuts)

## What can an observer check?

<a id="l-05"></a>

### L-05 · Is the ballot allowed?

A comparison such as “A above C” should contribute either 0 or 1.
In [S6a](scenarios/S6a.toml) one comparison contributes 50.
In [S6b](scenarios/S6b.toml) a check that can read the private values rejects the ballot.
An outsider can see the rejection. What evidence would let them verify the reason without seeing the vote?
The toy supplies no public proof of that rule check.

Set `proofs = true` to remove this shortcut.
Each device then proves that every score is 0 to 5 and every comparison is 0 or 1, without revealing them ([R-PRF-01](FSD.md#proofs)).
In [S11b](scenarios/S11b.toml) the box refuses the ballot of S6a in public, and anyone can repeat the check.
In [S11c](scenarios/S11c.toml) a flipped comparison is still 0 or 1, so every proof passes: that gap is [L-15](#l-15).

<a id="l-06"></a>

### L-06 · Correct calculation, uncertain inputs

Each trustee supplies a number called a **contribution** to help open a total.
In the [three-trustee example](FSD.md#lesson-4), multiply 800, 631 and 166 and take the remainder after division by 2039.
You get 17.
Anyone can repeat that multiplication.
It leaves a separate question unanswered. Did each trustee calculate their input correctly with their assigned key?

<a id="l-07"></a>

### L-07 · What if one trustee is away?

Suppose three trustees must help open the total and only two respond.
Try `./star-toy run scenarios/S2.toml --absent T3 --out out/missing`.
The toy stops before opening the result.
A scheme designed to let any two of three trustees cooperate would have a different availability rule.

<a id="l-08"></a>

### L-08 · Is the list complete?

Imagine the published list contains two ballots and their sum is correct.
Could a third ballot have gone missing before publication?
Recounting those same two ballots cannot answer that question.
The toy assumes the list is complete and does not establish voter eligibility.

<a id="l-09"></a>

### L-09 · Cast or challenge?

A voter can cast a ballot for counting or challenge it for inspection.
In [S7](scenarios/S7.toml), the challenged scores 5, 0, 0 become visible and contribute nothing to the total.
The replacement ballot counts.
The exercise scripts the decisions in advance, so it cannot demonstrate that a real voter could freely make an unpredictable choice.

[Back to the shortcut table](FSD.md#shortcuts)

## Where do the rules stop?

<a id="l-10"></a>

### L-10 · Why can 11 look like zero?

[Try the encrypted bulletin](https://masiarek.github.io/star-toy/explorer.html#bulletin) with 2, 5 and 4.
At p = 47 the order is 23, so the sum opens as 11.
At p = 23 the order is 11, so the same inputs open as zero.
[Read about the two clocks](https://masiarek.github.io/star-toy/wrap-around.html#two-clocks).

[Open the power dial](https://masiarek.github.io/star-toy/explorer.html#powers), press **Start at 1**, then **+q**.
Compare **STAR: 203 × 5** with **STAR: 204 × 5** to see what happens in the larger group.

Start with 1. Multiply by 4 repeatedly, keeping the remainder after division by 23.

| Total | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Encoded value | 1 | 4 | 16 | 18 | 3 | 12 | 2 | 8 | 9 | 13 | 6 | 1 |

Two voters can give at most 10 points. Every possible total has a distinct entry.
What happens if you add a third voter who gives 1 point after two scores of 5?

<details>
<summary>Check your answer</summary>

The total is 11. Its encoded value is 1, exactly the same as for zero.
This repetition is called **wraparound**.
The toy checks the largest possible total before counting so that decoding has a unique answer.

</details>

<a id="l-11"></a>

### L-11 · What happens in a tie?

Give A and B scores of 5 and 0 on one ballot, then 0 and 5 on the other.
Both score 5 and the runoff splits 1–1.
[S10a](scenarios/S10a.toml) reports an unresolved tie.
The program has reached the end of its stated rules. It cannot pick a winner arbitrarily.

<a id="l-12"></a>

### L-12 · One contest at a time

For three candidates, the list (3, 1, 3) gives a score to each candidate.
A list containing only (3, 1) leaves the third entry missing.
The toy requires every score explicitly, even a zero.
It models one seat and has no rule for distributing multiple seats.

<a id="l-13"></a>

### L-13 · A prepared exercise

A **fixture** is a file containing the inputs for a repeatable experiment.
Open [S2](scenarios/S2.toml) and find the synthetic ballots, trustee inputs and expected result.
The test harness compares the computed answer with that expectation.
Knowing the answer in advance helps test the program. It tells us nothing about the origin of real ballots.

[Back to the shortcut table](FSD.md#shortcuts)

## How do encrypted scores become a winner?

<a id="l-14"></a>

### L-14 · Why opening fewer values matters

In [S1](scenarios/S1.toml) the counter opens each counted ballot’s scores to compare the finalists.
In [S2](scenarios/S2.toml) it opens the two directional preference totals for the runoff.
Both show C winning 2–0 with one indifferent voter.
Which method directly shows you the identity of the tied ballot?
The first method shows the individual scores. The second reveals less, although small totals can still give clues.

<a id="l-15"></a>

### L-15 · How can the same scores produce a different winner?

In [S3](scenarios/S3.toml) voter 1 gives A five points and B four.
The device records one preference for A over B.
A wins the runoff 2–1.

In [S6c](scenarios/S6c.toml), that preference points the other way.
The scores stay the same. Predict the new runoff.

<details>
<summary>Reveal the winner and the audit lesson</summary>

B wins 2–1.
The counter can add the supplied encrypted comparisons correctly even when one comparison disagrees with the scores.
The public record lacks a proof linking each comparison to its scores.
Private replay can see the original inputs and identify the mismatch.

</details>

<a id="l-16"></a>

### L-16 · What does ElectionGuard form mean?

Compare [S2](scenarios/S2.toml) with [S2-EG](scenarios/S2-EG.toml).
The second exercise uses ElectionGuard’s way of representing an encrypted score and a different small number group.
The encrypted pairs change. The voters’ scores and the winner stay the same.

Recognizing the formula helps when reading ElectionGuard material.
The toy uses its own record and receipt formats, so matching this formula alone does not make its records compatible with ElectionGuard.

[Explore the ElectionGuard appendix](FSD.md#r3) · [Back to the shortcut table](FSD.md#shortcuts)
