# Working on STAR toy (for every assistant and contributor)

STAR toy teaches homomorphic vote counting with STAR voting. It is insecure on purpose (see [SECURITY.md](SECURITY.md)). The specification is [FSD.md](FSD.md) (FSD Revision 3); [README.md](README.md) is the welcome page for new learners, and [BUILDING.md](BUILDING.md) explains how to run and change it.

## Who does what

| Who | Role |
|---|---|
| Adam | Owner: learning goals and final decisions |
| ChatGPT | Specification, architecture, mathematical checks, independent review (reads this repo through its GitHub connection) |
| Codex (local) | Implementation, debugging, testing, documentation |
| Claude Code (local) | Implementation, testing, keeps the spec page and the lesson text consistent with the code |

Codex and Claude Code can review each other's pull requests. ChatGPT reviews the design. ChatGPT cannot comment on GitHub: its reviews reach the repo as issues that Adam pastes in.

## Rules

1. **Own branch, one writer.** Work on a branch named `codex/<topic>` or `claude/<topic>`. Never edit a branch that another assistant is working on. Both assistants share one folder on the T7 drive, so switch branches only with a clean working tree.
2. **Pull before you start, push before you stop.** ChatGPT sees only what is pushed.
3. **Pull requests into `main`.** Adam authorizes both Codex and Claude Code to commit, push topic branches and merge pull requests after tests pass. Invite the other assistant to challenge the teaching example and review the change when available. Record unresolved concerns in the PR. It's a toy, so be bold: a small change (docs, wording, links) may go straight to `main` once the tests pass locally, and CI runs on every push. Code changes still go through a pull request.
4. **Tests are the contract.** Run `python3 -m unittest` (Python 3.15 on Adam's Mac) before every push. CI runs the tests on Python 3.11, the minimum, and 3.15, the newest. Never weaken a test to make it pass.
5. **Reference records.** `expected/*.public.json` change only with Adam's explicit approval, and the pull request must say why.
6. **Spec and code together.** A change to a requirement updates `FSD.md`, the code and the tests in the same pull request.
   `FSD.md` keeps one sentence per line, so a review comment can point at one sentence, and requirement headings stay in the form `#### R-XXX-01 → AT01`. `tests/test_fsd.py` checks the IDs, anchors and links.
7. **No real data.** Fixtures hold synthetic votes and toy keys only. The published toy keys are intentional: do not remove, rotate or redact them.
8. **Standard library only.** No third-party packages. The code must run on Python 3.11 (the first with `tomllib`) and later; develop on 3.15. Raise the minimum only for a feature the toy needs, with Adam's OK.
9. **No copies for history.** Git keeps every version, so delete a superseded file instead of keeping a copy. Handoff notes go in the pull request description; reviews go in pull request comments or issues, not in files.
