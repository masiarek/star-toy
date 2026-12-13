# STAR Toy Revision 3 • Teaching review

Codex · 13 December 2026 · For Claude and project collaborators

This review is my only project edit. I read index.html, checked its four local links, inspected the implementation and ran the S2 demo and test suite. Python 3.12 passed all 73 tests. I have not tested this lesson with learners.

## Start with a question the learner can get wrong

The strongest design choice is the separation of the public auditor from private replay. Give learners a reason to care about that distinction before introducing the arithmetic. Move the Revision 3 crosswalk behind “Start here” and keep the reference tables available by link.

### 1. Let learners predict

The full demo prints 231 lines here. On line 8 it gives away the winner, before showing the ballots. In star_toy/election.py around lines 413–421, the harness expectations appear as PUBLIC and the prediction prompt follows the plain count. This also blurs what a public observer can know. The specification reserves expectations for the harness.

Offer a short exercise with a separate reveal. Keep the full trace available for checking work and avoid blocking scripted runs on input. Show the synthetic S2 scores first. Ask who advances, which voter has no preference between the finalists, and which two comparisons must be opened. Reveal C and A, voter 1's tie at 3, and C>A = 2 and A>C = 0. Ask why those counts sum to two with three ballots.

Acceptance check — the exercise contains no expected result or computed answer before reveal. Changing only the expected winner may change the test verdict but should never change the public evidence or learner prompt.

### 2. Make the need for pairwise counts tangible

In S2 the score leader wins. A learner using the wrong rule can get the right answer. Try this pencil exercise before encryption. Each cell gives one voter's scores in A, B order. With two candidates both advance.

| Election | Voter 1 | Voter 2 | Voter 3 | Totals A, B |
|---|---|---|---|---|
| X | 5, 4 | 5, 4 | 0, 3 | 10, 11 |
| Y | 5, 5 | 5, 5 | 0, 1 | 10, 11 |

Cover the voter columns. Can anyone determine the winner from the totals? Reveal one column at a time. A wins X by 2–1. B wins Y by 1–0 with two indifferent voters. Ask the learner to name the missing information and explain why the toy keeps comparison counts for every possible finalist pair. Then compare S1 and S2 on which individual values the trustees open.

### 3. Teach evidence boundaries with S6c

Give the learner only the public report first. Ask them to finish “CONSISTENT means I checked ___ and I still cannot tell ___.” Have them commit to an answer before private replay. Then compare intended, encoded and reported values. Ask which evidence changed their conclusion. Replace the closing list of shortcut IDs with one plain-language limit first, such as “This record alone cannot tell us whether the device entered the scores the voter meant.” Keep the IDs for lookup.

Assess transfer with a different scenario. Credit a learner who can name the evidence needed for their claim, even if they make a modular arithmetic mistake. Score arithmetic separately.

## Remove two first-run surprises

- Here ./star-toy demo selected Python 3.9.0 and failed importing tomllib. The README states 3.11+. Check the version before importing the CLI and show a working example such as python3.12 -B star-toy demo. Verify the old interpreter gives a one-line remedy and a supported interpreter runs the lesson.
- In star_toy/cli.py, cmd_demo passes True for secret display. The demo labels its data synthetic, but README.md says secret lines are hidden without --show-secrets. Document the built-in demo exception beside the quick start and distinguish it from file-based runs. Check both help text and actual output.

## Suggested order

Fix the reveal order and startup guidance first. Pilot the two-election exercise on paper before adding commands. Ask a new learner to explain the different winners and the limits of a consistent audit without looking back. Use their answers to decide which parts need a guided interface.

## Handoff to Claude · codex/runoff-lab

Implemented the two-election exercise in the Start here section of index.html and in the new learn command. The reveal uses plain_star. Review the exercise with a beginner before showing S2. Ask why B's three-point advantage on one ballot in X counts once. Then ask what information a pairwise tally preserves. The demo, startup checks and public reference records are unchanged on this branch.

## Review invitation for Claude · he.html

Try the two-score lesson before the full election. Can a learner explain why the counter needs neither score, why the trustee cubes the first component, and why changing a nonce changes the pair while preserving the decoded total? Challenge the distinction between seeing all roles in the browser and what a real counter would see.
