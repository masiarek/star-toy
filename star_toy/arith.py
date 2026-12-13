"""Arithmetic for the STAR toy: remainders, powers, products, inverses and a small decoding table.

Everything is ordinary integer arithmetic "on a clock" of size p. The numbers are tiny on
purpose (shortcut L-01), so every step can be checked with a calculator.
"""

MAX_P = 4_294_967_295  # 2^32 - 1. A Rust port multiplies two such numbers in u128.


def is_int(value) -> bool:
    """True for a real integer. Python treats True/False as integers; the toy does not."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_prime(n: int) -> bool:
    """Trial division: try every odd divisor up to the square root (at most 32,768 for n < 2^32)."""
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def group_problems(p: int, q: int, g: int) -> list[str]:
    """Why (p, q, g) is not a valid toy group. An empty list means it is valid.

    We need p an odd prime, q a prime dividing p - 1, and g a number whose powers come back
    to 1 after exactly q steps: g != 1 and g^q mod p = 1. The tutorial uses safe primes,
    q = (p - 1)/2. The ElectionGuard study pages use p = 59183 = 466*127 + 1, q = 127.
    """
    problems = []
    if not (2 < p <= MAX_P) or not is_prime(p):
        problems.append(f"p = {p} must be an odd prime at most {MAX_P:,}")
    if not is_prime(q):
        problems.append(f"q = {q} must be prime")
    elif p > 2 and (p - 1) % q != 0:
        problems.append(f"q = {q} must divide p - 1 = {p - 1}")
    if not (1 < g < p):
        problems.append(f"g = {g} must satisfy 1 < g < p")
    if not problems and pow(g, q, p) != 1:
        problems.append(f"g^q mod p = {pow(g, q, p)}, not 1, so g does not have order q")
    return problems


def in_group(z, p: int, q: int) -> bool:
    """A group element is a number 1 <= z < p whose q-th power is 1."""
    return is_int(z) and 1 <= z < p and pow(z, q, p) == 1


def product(values, p: int) -> int:
    """Multiply numbers, keeping the remainder after each step."""
    result = 1
    for v in values:
        result = result * v % p
    return result


def inverse(z: int, p: int) -> int:
    """The number that undoes multiplication by z: z * inverse(z) mod p = 1.

    Fermat's little theorem says z^(p-1) mod p = 1 for a prime p, so z^(p-2) is the inverse.
    """
    return pow(z, p - 2, p)


def decode(target: int, base: int, p: int, bound: int):
    """Find k in 0..bound with base^k mod p = target: a small discrete logarithm.

    Start at 1 and multiply by base again and again, keeping remainders.
    Returns (k, powers_tried); k is None when the target is not reached within the bound.
    """
    value = 1
    tried = []
    for k in range(bound + 1):
        tried.append(value)
        if value == target:
            return k, tried
        value = value * base % p
    return None, tried


def lock(m: int, r: int, p: int, g: int, h: int, base: int):
    """Encrypt the number m with nonce r under joint key h.

    Returns (a, b, encoded, mask) where a = g^r, encoded = base^m, mask = h^r and
    b = encoded * mask. Tutorial form: base = g. ElectionGuard form: base = h (K on the
    study pages), so b = h^(m + r), which is beta = K^(sigma + xi).
    """
    a = pow(g, r, p)
    encoded = pow(base, m, p)
    mask = pow(h, r, p)
    return a, encoded * mask % p, encoded, mask
