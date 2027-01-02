"""Exact Lo Shu spectrum witness, independent of runtime admission.

Run with python -m unittest discover -s tests -p test_lo_shu_f9_reciprocal_spectrum.py
Scope and interpretation
------------------------
Write P for the first polynomial and S for the sum. In M2(F3) the
six roots X of P give exactly the six roots X-I of S by inversion.
Inside F3[L], the forward exponents are 1,3 and the inverse exponents
are 7,5 respectively. S(L)=L^2. A zero of S cannot simultaneously
satisfy X^2=-I. If S occurs as a denominator, a zero only identifies
a boundary. No cancellation, Boolean conversion or HNAN is assumed.

For the 72 affine maps, the pointwise sum uses the same origin for all
terms. Relative to a fixed pivot p, subtract sum(coefficients)*p from
that sum, since each iterate contributes its own copy of the pivot.
This accounts for two versus eighteen roots per polynomial. The choice
of origin needs to be explicit in any application to nested layers.

The label L^k -> u^(9k) preserves products for a primitive complex
72nd root u. It cannot preserve addition since I+I=-I in characteristic
three. This test grants no runtime authority or full circuit closure.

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
    return tuple(v % 3 for v in (a * e + b * g, a * f + b * h, c * e + d * g, c * f + d * h))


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
                    coeffs[i + j] += a * b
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
            [board[r + i][c + j] for i, j in product(range(3), repeat=2)]
            for r, c in product((0, 3, 6), repeat=2)
        ]
        for unit in units:
            self.assertEqual(len(set(unit)), 9)
        for i, point in enumerate(POINTS):
            for value, exponent in zip(
                (board[4][i], board[i][4], board[i][i], board[i][8 - i]), (0, 1, 2, 7)
            ):
                self.assertEqual(value, add(action(orbit(L)[exponent], point), (0, 0)))


def affine_residual(poly, matrix, shift, point):
    """Pointwise sum of polynomial coefficients times affine iterates."""
    value = (0, 0)
    for coefficient in poly:
        value = add(value, point, coefficient)
        point = add(action(matrix, point), shift)
    return value


class TestSpectrumBoundaries(unittest.TestCase):
    def test_all_81_matrices(self):
        matrices = list(product(range(3), repeat=4))

        def roots(poly):
            return {x for x in matrices if evaluate(poly, x) == ZERO}

        forward = roots(POLYS[0])
        reverse = roots(TOTAL)
        self.assertEqual(len(forward), 6)
        self.assertEqual(len(reverse), 6)
        self.assertEqual(reverse, roots(RECIPROCAL))
        self.assertFalse(forward & reverse)
        self.assertEqual({add(x, I, -1) for x in forward}, reverse)
        for x in forward:
            self.assertEqual(mul(x, add(x, I, -1)), I)
            self.assertEqual(evaluate(TOTAL, x), mul(x, x))

    def test_72_maps_with_fixed_and_moving_origins(self):
        # A plain polynomial in an affine map depends on the origin. Test
        # both the original origin and the displacement from a fixed point.
        for poly, exponents in ((POLYS[0], {1, 3}), (TOTAL, {5, 7})):
            fixed = set()
            centered = set()
            for k, matrix in enumerate(orbit(L)):
                for shift in POINTS:
                    values = [affine_residual(poly, matrix, shift, p) for p in POINTS]
                    if all(v == (0, 0) for v in values):
                        fixed.add((k, shift))
                    # Only recenter maps with a unique fixed point.
                    pivots = [p for p in POINTS if add(action(matrix, p), shift) == add(p, (0, 0))]
                    if len(pivots) == 1:
                        pivot = pivots[0]
                        if all(add(v, pivot, -sum(poly)) == (0, 0) for v in values):
                            centered.add((k, shift))
            self.assertEqual(fixed, {(k, (0, 0)) for k in exponents})
            self.assertEqual(centered, set(product(exponents, POINTS)))

    def test_quadrature_and_phase_boundary(self):
        powers = orbit(L)
        minus_one = powers[4]
        quadrature = {i for i, x in enumerate(powers) if mul(x, x) == minus_one}
        self.assertEqual(quadrature, {2, 6})
        for k in quadrature:
            self.assertEqual(evaluate(TOTAL, powers[k]), minus_one)
        # The eight complex labels preserve products, but their sums differ.
        for i, j in product(range(8), repeat=2):
            self.assertEqual(mul(powers[i], powers[j]), powers[(i+j) % 8])
        self.assertEqual(add(I, I), minus_one)


# Projection audit. The two keyword-only fields identify each observation.
# Transcribed from 251634.jpg, source SHA-256
# c5988bcd87a0b3966a35111234ca49e1f27af1a82cffe3f404056a36dd49a754
TILED = (
    "735249681", "681735249", "249681735",
    "357492816", "816357492", "492816357",
    "573924168", "168573924", "924168573",
)
INDICES = range(9)


def projection(*, base_grid_id, addition_law):
    """Return the grid and ordered positive/negative diagonal symbol counts."""
    if base_grid_id == "GRID1_BLOCK_TILED":
        grid = [list(map(int, row)) for row in TILED]
    elif base_grid_id == "GENERATED_AR_PLUS_C":
        grid = []
        for row in POINTS:
            digits = []
            for col in POINTS:
                high, low = add(action(L, row), col)
                digits.append(3 * ((high + 1) % 3) + (low + 1) % 3 + 1)
            grid.append(digits)
    else:
        raise ValueError(base_grid_id)
    if addition_law not in ("Z9_CYCLIC", "Z3_X_Z3"):
        raise ValueError(addition_law)

    def column(r, sign, t):
        if addition_law == "Z9_CYCLIC":
            return (sign * r + t) % 9
        high = (sign * (r // 3) + t // 3) % 3
        return 3 * high + (sign * (r % 3) + t % 3) % 3

    return grid, {
        sign: [len({grid[r][column(r, sign, t)] for r in INDICES}) for t in INDICES]
        for sign in (1, -1)
    }


class TestLoShuProjection(unittest.TestCase):
    def test_header_is_required_and_closed(self):
        with self.assertRaises(TypeError):
            projection(base_grid_id="GRID1_BLOCK_TILED")
        with self.assertRaises(TypeError):
            projection(addition_law="Z9_CYCLIC")
        with self.assertRaises(ValueError):
            projection(base_grid_id="unknown", addition_law="Z9_CYCLIC")
        with self.assertRaises(ValueError):
            projection(base_grid_id="GRID1_BLOCK_TILED", addition_law="unknown")

    def test_four_contexts(self):
        for name, law in product(
            ("GRID1_BLOCK_TILED", "GENERATED_AR_PLUS_C"), ("Z9_CYCLIC", "Z3_X_Z3")
        ):
            with self.subTest(base_grid_id=name, addition_law=law):
                grid, counts = projection(base_grid_id=name, addition_law=law)
                units = grid + list(zip(*grid)) + [
                    [grid[r + i][c + j] for i, j in product(range(3), repeat=2)]
                    for r, c in product((0, 3, 6), repeat=2)
                ]
                for unit in units:
                    self.assertEqual(sorted(unit), list(range(1, 10)))
                self.assertEqual(grid[0][0], 7 if name == "GRID1_BLOCK_TILED" else 3)
                for sign, offsets in ((1, (0, 3, 6)), (-1, (2, 5, 8))):
                    for t, size in enumerate(counts[sign]):
                        # For subtraction, floor division includes the borrow.
                        carries = {(sign * b + t % 3) // 3 for b in range(3)}
                        self.assertEqual(len(carries) == 1, t in offsets)
                        full = law == "Z3_X_Z3" or t in offsets
                        self.assertEqual(size, 9 if full else 6)
                total = len(units) + sum(v.count(9) for v in counts.values())
                self.assertEqual(total, 33 if law == "Z9_CYCLIC" else 45)

    def test_linear_classes_and_fixed_points(self):
        classes = (POLYS[0], RECIPROCAL, (1, 0, 1), (-1, 0, 1))
        # The last bucket joins the two linear factors x-1 and x+1.
        roots = [{x for x in product(range(3), repeat=4) if evaluate(p, x) == ZERO}
                 for p in classes]
        self.assertEqual([len(group) for group in roots[:3]], [6, 6, 6])
        self.assertEqual(len(set.union(*roots[:3])), 18)
        powers = orbit(L)
        tags = [{k for k, x in enumerate(powers) if x in group} for group in roots]
        self.assertEqual(tags, [{1, 3}, {5, 7}, {2, 6}, {0, 4}])
        maps = set()
        for tag in tags:
            fixed = []
            for k, t in product(sorted(tag), POINTS):
                images = tuple(add(action(powers[k], p), t) for p in POINTS)
                maps.add(images)
                fixed.append(sum(y == add(p, (0, 0)) for p, y in zip(POINTS, images)))
            if tag == {0, 4}:
                self.assertEqual(sorted(fixed[:9]), [0] * 8 + [9])
            else:
                self.assertEqual(fixed[:9], [1] * 9)
            self.assertEqual(fixed[9:], [1] * 9)
        self.assertEqual(len(maps), 72)


# Checkpoint 0023. Points use indices 0..8 in centered POINTS order.
# Each label is the entire permutation of nine symbols, not a phase index.
IDENTITY = tuple(INDICES)
NEGATE = tuple(reversed(IDENTITY))


def compose(left, right):
    return tuple(left[i] for i in right)


def inverse(g):
    return tuple(g.index(i) for i in INDICES)


def conjugate(g):
    return compose(NEGATE, compose(g, NEGATE))


def opposite(slot):
    r, c = slot
    return NEGATE[r], NEGATE[c]


def nested_units():
    """Interleave outer and inner bands so every block factors as 3x3 by 3x3."""
    axes = sorted(product(INDICES, repeat=2), key=lambda p: (p[0] // 3, p[1] // 3))
    for axis in axes:
        yield [(axis, other) for other in axes]
        yield [(other, axis) for other in axes]
    for r, c in product(range(0, 81, 9), repeat=2):
        yield list(product(axes[r:r + 9], axes[c:c + 9]))
    yield list(zip(axes, axes))
    yield list(zip(axes, reversed(axes)))


class TestReciprocalSlots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        labels = []
        for matrix, shift in product(orbit(L), POINTS):
            images = [add(action(matrix, p), shift) for p in POINTS]
            labels.append(tuple(3 * ((a + 1) % 3) + (b + 1) % 3 for a, b in images))
        cls.labels = tuple(labels)
        cls.slots = {(r, c) for r, c in product(INDICES, repeat=2) if r != c}
        cls.reps = sorted(s for s in cls.slots if s < opposite(s))

    def test_position_orbits(self):
        diagonal = {(r, r) for r in INDICES}
        self.assertEqual({opposite(s) for s in diagonal}, diagonal)
        self.assertEqual({s for s in diagonal if opposite(s) == s}, {(4, 4)})
        self.assertEqual(len(self.reps), 36)
        self.assertEqual(set(self.reps) | {opposite(s) for s in self.reps}, self.slots)
        self.assertTrue(all(opposite(opposite(s)) == s for s in self.slots))

    def test_coupling_counts_and_bijection_obstruction(self):
        group = set(self.labels)
        self.assertEqual(len(group), 72)
        for law, fixed, pairs in ((inverse, 10, 31), (conjugate, 8, 32)):
            with self.subTest(law=law.__name__):
                self.assertEqual({law(g) for g in group}, group)
                self.assertTrue(all(law(law(g)) == g for g in group))
                self.assertEqual(sum(law(g) == g for g in group), fixed)
                self.assertEqual(sum(g < law(g) for g in group), pairs)
                # A bijection intertwining the two actions must preserve orbit
                # sizes. A fixed label would repeat on two distinct cells.
                self.assertLess(pairs, len(self.reps))
                # Each independent representative chooses any label. Its
                # partner is forced and applying the law twice restores it.
                self.assertEqual(len(group) ** len(self.reps), 2**108 * 3**72)
        self.assertTrue(all(compose(g, inverse(g)) == IDENTITY for g in group))
        translations = set(self.labels[:9])  # first power is I
        self.assertEqual({g for g in group if inverse(g) == conjugate(g)},
                         translations | {NEGATE})

    def test_nested_sudoku_for_all_local_choices(self):
        # In every full unit, each outer symbol occurs at one outer slot
        # with nine inner cells. These contain all nine inner symbols.
        # A permutation per slot preserves this independently of other slots.
        # Reading the nine outputs back in inner-symbol order recovers g.
        digits, _ = projection(base_grid_id="GENERATED_AR_PLUS_C",
                               addition_law="Z3_X_Z3")
        base = [[d - 1 for d in row] for row in digits]
        units = list(nested_units())
        self.assertEqual(len(units), 243 + 2)
        for unit in units:
            by_symbol = {}
            for (r, i), (c, j) in unit:
                by_symbol.setdefault(base[r][c], []).append(((r, c), base[i][j]))
            self.assertEqual(set(by_symbol), set(INDICES))
            for cells in by_symbol.values():
                self.assertEqual(len({slot for slot, _ in cells}), 1)
                self.assertEqual(sorted(v for _, v in cells), list(INDICES))
        for g in self.labels:
            self.assertEqual(sorted(g), list(INDICES))
        # Integration samples cover all labels at every off-diagonal slot.
        for law in (inverse, conjugate):
            for offset in range(len(self.labels)):
                choices = {(r, r): IDENTITY for r in INDICES}
                for n, s in enumerate(self.reps):
                    g = self.labels[(n + offset) % len(self.labels)]
                    choices[s] = g
                    choices[opposite(s)] = law(g)
                for unit in units:
                    values = {9 * base[r][c] + choices[r, c][base[i][j]]
                              for (r, i), (c, j) in unit}
                    self.assertEqual(len(values), 81)

    def test_parent_register(self):
        """Count labeled functions, without dividing by any symmetries."""
        parent = set(product(INDICES, repeat=2))
        diagonal = parent - self.slots
        # Index 4 denotes the zero vector, and 2 is invertible modulo 3.
        self.assertEqual([a for a in range(3) if 2 * a % 3 == 0], [0])
        center = (4, 4)
        fixed = {s for s in parent if s == opposite(s)}
        self.assertEqual(fixed, {center})
        # Equivariance at the center allows exactly the fixed outputs.
        allowed = {y for y in parent if opposite(y) == y}
        self.assertEqual(allowed, {center})
        reps = {s for s in parent if s < opposite(s)}
        d = sorted(reps & diagonal)
        e = sorted(reps & self.slots)
        self.assertEqual((len(reps), len(d), len(e)), (40, 4, 36))
        self.assertEqual(parent, reps | {opposite(s) for s in reps} | fixed)
        q, a, b = len(parent), len(diagonal), len(self.slots)
        self.assertEqual(q**q, 3**324)
        self.assertEqual(len(allowed) * q**len(reps), 3**160)
        self.assertEqual(a**a * b**b, 2**216 * 3**162)
        self.assertEqual(a**len(d) * b**len(e), 2**108 * 3**80)
        # Anchor the diagonal by F(s)=s, compatible with inversion.
        self.assertEqual(b**len(e), 2**108 * 3**72)
        # One possible address convention: sorted diagonal representatives,
        # then four output digits packed into two base-nine coordinates.
        addresses = {(9 * r + i, 9 * c + j)
                     for r, i, c, j in product(INDICES, repeat=len(d))}
        self.assertEqual(addresses, set(product(range(81), repeat=2)))

    def test_slot_dependent_encoding(self):
        """Encode g at s=(r,c) by (g(r),g(c)). Each slot has its own bijection.

        A single fixed bijection cannot intertwine the two involutions:
        conjugation fixes eight labels while opposite fixes no slot in E.
        Evaluating at the actual slot carries the reference pair along.
        """
        self.assertEqual(sum(g == conjugate(g) for g in self.labels), 8)
        self.assertFalse(any(s == opposite(s) for s in self.slots))
        for r, c in self.slots:
            decoded = {(g[r], g[c]): g for g in self.labels}
            self.assertEqual(set(decoded), self.slots)
            u, v = opposite((r, c))
            for g in self.labels:
                h = conjugate(g)
                self.assertEqual((h[u], h[v]), opposite((g[r], g[c])))

    def test_nested_symbol_inversion(self):
        """Check necessity and sufficiency over every candidate label pair."""
        digits, _ = projection(base_grid_id="GENERATED_AR_PLUS_C",
                               addition_law="Z3_X_Z3")
        symbols = [[d - 1 for d in row] for row in digits]
        # Same nucleus for the outer and inner symbol, including the pivot.
        for r, c in product(INDICES, repeat=2):
            u, v = opposite((r, c))
            self.assertEqual(symbols[u][v], NEGATE[symbols[r][c]])
        values = {v for row in symbols for v in row}
        self.assertEqual(values, set(INDICES))
        dual = set()
        for g in self.labels:
            partners = {h for h in self.labels
                        if all(h[NEGATE[v]] == NEGATE[g[v]] for v in values)}
            self.assertEqual(partners, {conjugate(g)})
            if inverse(g) in partners:
                dual.add(g)
        self.assertEqual(dual, set(self.labels[:9]) | {NEGATE})
        self.assertEqual(len(dual)**len(self.reps), 2**36 * 5**36)
