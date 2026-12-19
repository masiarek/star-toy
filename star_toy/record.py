"""Canonical JSON, hashes and receipt codes.

Shared by the producer and the auditor: the spec lets them share serialization and
elementary arithmetic, and nothing else.
"""
import hashlib
import json
from pathlib import Path

BALLOT_DOMAIN = "star-toy/ballot/v1"
PROOF_DOMAIN = "star-toy/range-proof/v1"
MAX_PUBLIC_BYTES = 32 * 1024 * 1024


class RecordFormatError(ValueError):
    """The JSON is not valid canonical toy JSON (floats, duplicate keys, control characters...)."""


def _check(obj, path="$"):
    if obj is None or isinstance(obj, bool) or isinstance(obj, int):
        return
    if isinstance(obj, float):
        raise RecordFormatError(f"{path}: floats are not allowed")
    if isinstance(obj, str):
        if any(ord(c) < 32 or ord(c) == 127 for c in obj):
            raise RecordFormatError(f"{path}: control characters are not allowed")
        return
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            _check(v, f"{path}[{i}]")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise RecordFormatError(f"{path}: object keys must be strings")
            _check(k, path)
            _check(v, f"{path}.{k}")
        return
    raise RecordFormatError(f"{path}: unsupported type {type(obj).__name__}")


def canonical(obj) -> str:
    """Version 1 canonical JSON: sorted keys, no spaces, ASCII only, integers only."""
    _check(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def ballot_hash(manifest_hash: str, seq: int, pairs) -> str:
    """Commit to a locked ballot: SHA-256 of ["star-toy/ballot/v1", manifest_hash, seq, pairs]."""
    return sha256_hex(canonical([BALLOT_DOMAIN, manifest_hash, seq, pairs]))


def proof_challenge(manifest_hash: str, seq: int, subject: str, R: int, pair, commitments, q: int) -> int:
    """The Fiat-Shamir challenge c of a range proof (ElectionGuard 2.1 eq. 59, with the toy's own hash).

    SHA-256 of the canonical array ["star-toy/range-proof/v1", manifest_hash, seq, subject, R, a, b,
    a_0, b_0, ..., a_R, b_R], read as a number, mod q. The subject (a slot name such as "A>C", or
    "A>C+C>A" for a pair) binds the proof to its place, as the option index does in ElectionGuard.
    """
    flat = [int(x) for ab in commitments for x in ab]
    digest = sha256_hex(canonical([PROOF_DOMAIN, manifest_hash, seq, subject, R, int(pair[0]), int(pair[1]), *flat]))
    return int(digest, 16) % q


def receipt_code(digest: str) -> str:
    """First 16 hex digits, uppercase, in groups of four: D7FC-F762-1D72-41E8."""
    head = digest[:16].upper()
    return "-".join(head[i:i + 4] for i in range(0, 16, 4))


def write_json(path: Path, obj) -> None:
    """Save canonical JSON with one final LF."""
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(canonical(obj) + "\n")


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def _no_duplicates(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise RecordFormatError(f"duplicate key {k!r}")
        seen[k] = v
    return seen


def _no_float(text):
    raise RecordFormatError(f"floats are not allowed: {text}")


def parse_strict(text: str):
    """Parse JSON, refusing duplicate keys, floats, NaN and Infinity."""
    try:
        obj = json.loads(text, object_pairs_hook=_no_duplicates, parse_float=_no_float,
                         parse_constant=_no_float)
    except json.JSONDecodeError as e:
        raise RecordFormatError(f"not valid JSON: {e}") from None
    _check(obj)
    return obj


def read_public(path: Path):
    """Read a public record. OSError means unreadable (exit 2); RecordFormatError means malformed (exit 3)."""
    data = Path(path).read_bytes()
    if len(data) > MAX_PUBLIC_BYTES:
        raise RecordFormatError(f"file is larger than {MAX_PUBLIC_BYTES} bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise RecordFormatError("file is not UTF-8") from None
    return parse_strict(text)
