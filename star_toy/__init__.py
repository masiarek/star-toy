"""STAR toy: homomorphic counting of STAR ballots with exponential ElGamal. Totally insecure; for learning only."""
import sys

MINIMUM_PYTHON = (3, 11)  # tomllib

if sys.version_info < MINIMUM_PYTHON:  # keep this file readable by old interpreters
    raise SystemExit("star-toy needs Python 3.11 or newer (3.15 recommended), but this is Python "
                     + sys.version.split()[0] + ". Run it with a newer one, for example: python3.15 star-toy demo")
