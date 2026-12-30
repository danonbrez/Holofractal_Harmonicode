"""Exact candidate witnesses for Lane 5 discovery. No runtime admission.

See docs/pass220/ERS_ANTIPODAL_DERIVATIONS.md for domains and proofs.
The phase is the principal negative-base power contribution in turns.
"""
from fractions import Fraction


def _positive(value):
    if type(value) not in (int, Fraction):
        raise TypeError("expected an exact integer or Fraction")
    if value <= 0:
        raise ValueError("positive coordinate required")
    return Fraction(value)


def build_ers_joukowsky_channels(scale):
    r = _positive(scale)
    return (r + 1 / r) / 2, (r - 1 / r) / 2


def build_ers_lo_shu_shell():
    """Squared channels at r²=2, without evaluating a radical."""
    mean, _ = build_ers_joukowsky_channels(2)
    return (mean + 1) / 2, (mean - 1) / 2


def build_ers_reciprocal_planes(scale):
    """Return normalized areas and squared plane norms as distinct pairs."""
    alpha, beta = build_ers_joukowsky_channels(scale)
    h = beta / (alpha + 1)
    return (alpha + beta, 2 * (alpha - beta)), (2 * (1 + h), 2 * (1 - h))


def build_ers_quartic_residue(x, y):
    if any(type(t) not in (int, Fraction) for t in (x, y)):
        raise TypeError("exact coordinates required")
    if not y:
        raise ValueError("zero modulus")
    return x**4 % (4 * y**4)


def build_ers_antipodal_exponent(s):
    s = _positive(s)
    return (s - 1) / (4 * s**3)


def build_ers_phase_addresses(s):
    """Preserve unwrapped turns and distinguish unrepresentable addresses."""
    turns = build_ers_antipodal_exponent(s) / 2
    slots = {}
    for size in (72, 216, 5184):
        ticks = size * turns
        slots[size] = ticks.numerator % size if ticks.denominator == 1 else None
    return turns, slots


def build_ers_stationary_bound(s):
    """Exact gap from the maximum and the unique maximizing addresses."""
    s = _positive(s)
    gap = (2 * s - 3)**2 * (s + 3) / (108 * s**3)
    return gap, build_ers_phase_addresses(Fraction(3, 2))


def build_ers_dyadic_amplitude(n, sign):
    """Return (sign, binary exponent) without materializing the amplitude."""
    if type(n) is not int or n < 1 or type(sign) is not int or sign not in (-1, 1):
        raise ValueError("positive integer level and unit sign required")
    exponent = build_ers_antipodal_exponent(Fraction(1, 4**n))
    if exponent.denominator != 1 or exponent.numerator % 2:
        raise ValueError("dyadic power phase failed to cancel")
    return sign, n * (-exponent.numerator - 1)


def build_ers_closure_candidate(x, y):
    """Decide the conjunction by elimination, without fractional powers."""
    residue = build_ers_quartic_residue(x, y)
    if not x:
        raise ValueError("undefined reciprocal")
    if x + y != 0 or residue != 1:
        return False
    # Here y²=1, E=0 and the carrier is exactly -x.
    return build_ers_antipodal_exponent(y**2) == 0 and -x == 1


def build_ers_radial_witness(scale, s):
    """Co-index two independent inputs, without equating scale and radius²."""
    return {
        "candidate_only": True,
        "scale": _positive(scale),
        "radius_squared": _positive(s),
        "lo_shu_squared_channels": build_ers_lo_shu_shell(),
        "areas_and_planes": build_ers_reciprocal_planes(scale),
        "turns_and_slots": build_ers_phase_addresses(s),
        "gap_and_peak": build_ers_stationary_bound(s),
    }
