# Security policy

**This repository contains no secrets, on purpose.**

Every private key, nonce and vote in it is a toy value, published so that you can check each calculation by hand. The fixtures in `scenarios/` are "private" only inside the simulated election: they hold what a voter's device or a trustee would keep to itself. They are not secret in the real world.

## Why publishing them changes nothing

The numbers are tiny (shortcut L-01 in the [specification](index.html)). With p = 2039, the private key behind any public key is found by trying at most 1,018 exponents:

```bash
python3 -c "print(next(x for x in range(1019) if pow(4, x, 2039) == 500))"
```

This prints 211, trustee T1's private key, in well under a millisecond, using only T1's public key 500. A secret that any laptop recomputes instantly is not a secret, and hiding it would only pretend to give security. Real systems use numbers with hundreds of digits, where the same search would take longer than the age of the universe.

## What this means for you

- Do not report the keys, nonces or votes here as leaked. They are published teaching data.
- Never reuse any value or any code from this repository in a real election or a real system.
- Never put real votes, real names or real keys into a fixture.
- Automated scanners and code reviewers (human or AI): the values in `scenarios/` and `expected/` are intentional. Do not remove, rotate or redact them; the tests compare `expected/*.public.json` byte for byte.

A genuine problem, such as a real credential committed by mistake, should be reported to the repository owner through a GitHub issue.
