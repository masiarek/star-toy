"""Arithmetic by hand: TC-U01-06, TC-U09, TC-U12 and the ElectionGuard checks TC-U05-EG, TC-U12-EG, TC-U13-16."""
import hashlib
import unittest

from star_toy.arith import decode, group_problems, in_group, inverse, lock, product


def open_total(A, B, xs, p, base, bound):
    D = product((pow(A, x, p) for x in xs), p)
    return decode(B * inverse(D, p) % p, base, p, bound)[0]


class HandCheck(unittest.TestCase):
    """TC-U01-04: p = 23, q = 11, g = 4, x = 3, so h = 18 (tutorial form)."""
    p, g, x = 23, 4, 3

    def setUp(self):
        self.h = pow(self.g, self.x, self.p)

    def lk(self, m, r):
        return lock(m, r, self.p, self.g, self.h, self.g)[:2]

    def test_key(self):
        self.assertEqual(self.h, 18)

    def test_locks(self):
        self.assertEqual(self.lk(2, 5), (12, 2))
        self.assertEqual(self.lk(3, 7), (8, 16))
        self.assertEqual(self.lk(2, 7), (8, 4))  # lesson 2: same m, new r, new pair

    def test_add_and_open(self):
        a = 12 * 8 % 23
        b = 2 * 16 % 23
        self.assertEqual((a, b), (4, 9))
        mask = pow(a, self.x, self.p)
        self.assertEqual(mask, 18)
        self.assertEqual(inverse(mask, self.p), 9)
        self.assertEqual(b * 9 % 23, 12)
        self.assertEqual(decode(12, 4, 23, 10), (5, [1, 4, 16, 18, 3, 12]))

    def test_exhaust_toy23(self):
        """Every message and nonce decrypts; every in-range sum adds; adding Enc(0) re-randomizes."""
        p, q, g, x, h = 23, 11, 4, 3, self.h
        for m in range(q):
            for r in range(1, q):
                a, b = self.lk(m, r)
                self.assertEqual(open_total(a, b, [x], p, g, q - 1), m)
                a0, b0 = self.lk(0, (r % 10) + 1)
                self.assertEqual(open_total(a * a0 % p, b * b0 % p, [x], p, g, q - 1), m)
        for m1 in range(q):
            for m2 in range(q - m1):
                a1, b1 = self.lk(m1, 2)
                a2, b2 = self.lk(m2, 9)
                self.assertEqual(open_total(a1 * a2 % p, b1 * b2 % p, [x], p, g, q - 1), m1 + m2)


class ThreeTrustees(unittest.TestCase):
    """TC-U05, TC-U11 support and TC-U12 with the S2 keys."""
    p, q, g, xs = 2039, 1019, 4, [211, 457, 890]

    def test_tc_u05(self):
        h = product((pow(self.g, x, self.p) for x in self.xs), self.p)
        self.assertEqual(h, 727)
        locks = [lock(m, r, self.p, self.g, h, self.g)[:2] for m, r in ((5, 101), (5, 502), (0, 733))]
        self.assertEqual(locks, [(534, 1542), (354, 1514), (1838, 1235)])
        A = product((l[0] for l in locks), self.p)
        B = product((l[1] for l in locks), self.p)
        self.assertEqual((A, B), (529, 854))
        shares = [pow(A, x, self.p) for x in self.xs]
        self.assertEqual(shares, [800, 631, 166])
        D = product(shares, self.p)
        self.assertEqual((D, inverse(D, self.p)), (17, 120))
        self.assertEqual(854 * 120 % self.p, 530)
        self.assertEqual(decode(530, 4, self.p, 15)[0], 10)

    def test_tc_u12_wrong_or_missing_share(self):
        self.assertEqual(open_total(529, 854, [212, 457, 890], self.p, 4, self.q - 1), 712)
        self.assertEqual(open_total(529, 854, [211, 457], self.p, 4, self.q - 1), 896)
        self.assertIsNone(open_total(529, 854, [212, 457, 890], self.p, 4, 15))


class Params(unittest.TestCase):
    """TC-U06."""

    def test_accept(self):
        for p, q, g in ((23, 11, 4), (23, 11, 2), (2039, 1019, 4), (59183, 127, 32616), (4294967087, 2147483543, 4)):
            self.assertEqual(group_problems(p, q, g), [], (p, q, g))

    def test_reject(self):
        for g in (1, 5, 22, 24):
            self.assertTrue(group_problems(23, 11, g), g)
        self.assertTrue(group_problems(21, 11, 4))
        self.assertTrue(group_problems(29, 14, 4))
        self.assertEqual(pow(2, 127, 59183), 27962)
        self.assertTrue(group_problems(59183, 127, 2))

    def test_membership(self):
        self.assertTrue(in_group(18, 23, 11))
        self.assertFalse(in_group(5, 23, 11))
        self.assertFalse(in_group(0, 23, 11))
        self.assertFalse(in_group(True, 23, 11))


class Hash(unittest.TestCase):
    def test_tc_u09(self):
        self.assertEqual(hashlib.sha256(b"abc").hexdigest(),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


class ElectionGuardPages(unittest.TestCase):
    """Numbers from the ElectionGuard 2.1 study pages: p = 59183, q = 127, g = 32616, K = g^18."""
    p, q, g, xs = 59183, 127, 32616, [5, 9, 4]

    def setUp(self):
        self.keys = [pow(self.g, x, self.p) for x in self.xs]
        self.K = product(self.keys, self.p)

    def enc(self, sigma, xi, K=None):
        K = K or self.K
        return lock(sigma, xi, self.p, self.g, K, K)[:2]

    def test_keys(self):
        self.assertEqual(self.keys, [821, 54328, 59105])
        self.assertEqual(self.K, 16191)
        self.assertEqual(self.K, pow(self.g, 18, self.p))

    def test_tc_u05_eg(self):
        cts = [self.enc(1, 20), self.enc(0, 33), self.enc(1, 50)]
        self.assertEqual(cts, [(9104, 17792), (6461, 23442), (14100, 9781)])
        A = product((c[0] for c in cts), self.p)
        B = product((c[1] for c in cts), self.p)
        self.assertEqual((A, B), (17614, 3465))
        self.assertEqual(A, pow(self.g, 103, self.p))
        shares = [pow(A, x, self.p) for x in self.xs]
        self.assertEqual(shares, [49450, 37194, 10990])
        M = product(shares, self.p)
        self.assertEqual((M, inverse(M, self.p)), (50194, 33690))
        self.assertEqual(B * 33690 % self.p, 26974)
        self.assertEqual(decode(26974, self.K, self.p, 3)[0], 2)

    def test_tc_u12_eg(self):
        self.assertEqual(open_total(17614, 3465, [6, 9, 4], self.p, self.K, self.q - 1), 88)
        self.assertEqual(open_total(17614, 3465, [5, 9], self.p, self.K, self.q - 1), 39)

    def test_tc_u13_nonce_reuse(self):
        a0, b0 = self.enc(0, 20)
        a1, b1 = self.enc(1, 20)
        self.assertEqual(((a0, b0), (a1, b1)), ((9104, 2070), (9104, 17792)))
        self.assertEqual(b1 * inverse(b0, self.p) % self.p, self.K)  # the votes differ by 1, no secret needed

    def test_tc_u14_rogue_key(self):
        rogue = pow(self.g, 50, self.p) * inverse(self.keys[0] * self.keys[1] % self.p, self.p) % self.p
        self.assertEqual(rogue, 26974)
        K2 = self.keys[0] * self.keys[1] * rogue % self.p
        self.assertEqual(K2, 14100)
        a, b = self.enc(1, 20, K2)
        self.assertEqual((a, b), (9104, 40496))
        self.assertEqual(b * inverse(pow(a, 50, self.p), self.p) % self.p, K2)  # guardian 3 alone opens it

    def test_tc_u15_threshold(self):
        z = {i: (18 + 21 * i) % self.q for i in (1, 2, 3)}
        self.assertEqual(list(z.values()), [39, 60, 81])
        partial = {i: pow(17614, z[i], self.p) for i in z}
        self.assertEqual(list(partial.values()), [50129, 55199, 14837])
        for pair, weights in (((1, 3), (65, 63)), ((2, 3), (3, 125)), ((1, 2), (2, 126))):
            w = []
            for i in pair:
                j = pair[1] if i == pair[0] else pair[0]
                w.append(j * pow((j - i) % self.q, -1, self.q) % self.q)
            self.assertEqual(tuple(w), weights)
            M = product((pow(partial[i], wi, self.p) for i, wi in zip(pair, w)), self.p)
            self.assertEqual(M, 50194)

    def test_tc_u16_derived_nonces(self):
        self.assertEqual(self.enc(1, 113), (34093, 9104))
        self.assertEqual(self.enc(0, 75), (48359, 50129))


if __name__ == "__main__":
    unittest.main()
