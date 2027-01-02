"""Exact Lo Shu spectrum witness, independent of runtime admission.

Run with python -m unittest discover -s tests -p test_lo_shu_f9_reciprocal_spectrum.py
The ordered coefficients below transcribe the eleven supplied polynomials
in ascending degree, including zeros. The local generator L acts on centered
row/column vectors. It does not represent either native ordered ledger channel.
"""

import unittest
from itertools import product

ZERO = (0, 0, 0, 0)
I = (1, 0, 0, 1)
L = (2, 1, 2, 2)  # (-1,1), (-1,-1) modulo 3
POINTS = tuple(product((-1, 0, 1), repeat=2))
POLYS = (
    (-1, -1, 1),
    (-1, -1, 0, 1),
    (-1, 0, 0, -1, 1),
    (-1, 0, -1, -1, -1, 1),
    (-1, 0, -1, 1),
    (-1, 0, 1, 0, -1, -1, 1),
    (-1, -1, -1, -1, 0, 1),
    (-1, 0, 1, 0, 0, -1, -1, 1),
    (-1, 0, -1, 0, 1, -2, 1),
    (-1, 0, -1, 0, -1, 1),
    (-1, 0, 1, 0, 0, 0, -1, -1, 1),
)
TOTAL = (-11, -3, -1, -1, -1, -1, 0, 0, 1)
RECIPROCAL = (-1, 1, 1)


def add(x, y, scale=1):
    return tuple((a + scale * b) % 3 for a, b in zip(x, y))


def mul(x, y):
    a, b, c, d = x
    e, f, g, h = y
    return tuple(v % 3 for v in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))


def evaluate(poly, x):
    acc = ZERO
    for coeff in reversed(poly):
        acc = add(mul(acc, x), I, coeff)
    return acc


def orbit(x):
    powers = [I]
    for _ in range(7):
        powers.append(mul(powers[-1], x))
    return powers


def action(matrix, point):
    a, b, c, d = matrix
    r, s = point
    return ((a*r + b*s + 1) % 3 - 1, (c*r + d*s + 1) % 3 - 1)


class TestLoShuSpectrum(unittest.TestCase):
    def test_generator(self):
        self.assertEqual([1 + POINTS.index(action(L, p)) for p in POINTS],
                         [4, 9, 2, 3, 5, 7, 8, 1, 6])
        powers = orbit(L)
        self.assertEqual(len(set(powers + [ZERO])), 9)
        self.assertEqual(powers[2], add(L, I))
        self.assertEqual(powers[4], add(ZERO, I, -1))
        self.assertEqual(powers[7], add(L, I, -1))
        self.assertEqual(mul(powers[7], L), I)

    def test_integer_sum_and_ternary_factorization(self):
        from itertools import zip_longest

        self.assertEqual(tuple(map(sum, zip_longest(*POLYS, fillvalue=0))), TOTAL)
        for p, q, expected in (
            (RECIPROCAL, (-1, -1, -1, -1, -1, -1, 1), TOTAL),
            (POLYS[0], RECIPROCAL, (1, 0, 0, 0, 1)),
        ):
            coeffs = [0] * (len(p) + len(q) - 1)
            for i, a in enumerate(p):
                for j, b in enumerate(q):
                    coeffs[i+j] += a*b
            self.assertEqual([v % 3 for v in coeffs], [v % 3 for v in expected])

    def test_all_roots_and_outputs(self):
        field = orbit(L) + [ZERO]
        expected = [(1, 3), (), (), (0, 4), (4, 5, 7), (), (0,), (), (), (), ()]
        roots = [tuple(i for i, x in enumerate(field) if evaluate(p, x) == ZERO)
                 for p in POLYS]
        self.assertEqual(roots, expected)
        self.assertEqual([field.index(evaluate(TOTAL, x)) for x in field],
                         [0, 2, 4, 6, 4, 8, 4, 8, 0])
        for x in field:
            self.assertEqual(evaluate(TOTAL, x) == ZERO, evaluate(RECIPROCAL, x) == ZERO)

    def test_sudoku_traversals(self):
        board = [[add(action(L, r), c) for c in POINTS] for r in POINTS]
        units = board + list(zip(*board)) + [
            [board[r+i][c+j] for i, j in product(range(3), repeat=2)]
            for r, c in product((0, 3, 6), repeat=2)
        ]
        for unit in units:
            self.assertEqual(len(set(unit)), 9)
        for i, point in enumerate(POINTS):
            for value, exponent in zip(
                (board[4][i], board[i][4], board[i][i], board[i][8-i]), (0, 1, 2, 7)
            ):
                self.assertEqual(value, add(action(orbit(L)[exponent], point), (0, 0)))
