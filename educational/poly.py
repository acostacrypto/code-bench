"""Polynomials with coefficients in GF(2^m). INSECURE, for learning.

A polynomial is a list of coefficients, lowest degree first and without zeros
at the end: [3, 0, 1] is x^2 + 3, and [] is zero.
"""
from itertools import zip_longest

from educational.gf2m import Field

X = [0, 1]


def trim(a) -> list[int]:
    """Remove the zeros of the highest degrees."""
    a = list(a)
    while a and a[-1] == 0:
        a.pop()
    return a


def add(a, b) -> list[int]:
    """Sum, which is also the difference."""
    return trim(x ^ y for x, y in zip_longest(a, b, fillvalue=0))


def mul(field: Field, a, b) -> list[int]:
    result = [0] * (len(a) + len(b))
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            result[i + j] ^= field.mul(x, y)
    return trim(result)


def divide(field: Field, a, b) -> tuple[list[int], list[int]]:
    """Quotient and remainder of a / b."""
    a, b = trim(a), trim(b)
    if not b:
        raise ZeroDivisionError("division by the zero polynomial")
    quotient = [0] * max(len(a) - len(b) + 1, 0)
    lead = field.inv(b[-1])
    for shift in reversed(range(len(quotient))):
        factor = field.mul(a[shift + len(b) - 1], lead)
        quotient[shift] = factor
        for i, y in enumerate(b):
            a[shift + i] ^= field.mul(factor, y)
    return trim(quotient), trim(a)


def gcd(field: Field, a, b) -> list[int]:
    """A greatest common divisor, not necessarily monic."""
    while b:
        a, b = b, divide(field, a, b)[1]
    return a


def evaluate(field: Field, a, x: int) -> int:
    result = 0
    for coefficient in reversed(a):
        result = field.mul(result, x) ^ coefficient
    return result


def is_irreducible(field: Field, a) -> bool:
    """Whether `a` is not a product of polynomials of lower degree (Ben-Or's test).

    x^(q^i) - x, with q = 2^m, is the product of the monic irreducible polynomials
    whose degree divides i. A reducible `a` has a factor of at most half its
    degree, so it shares a factor with one of them.
    """
    degree = len(a) - 1
    if degree < 1:
        return False
    power = X
    for _ in range(degree // 2):
        for _ in range(field.m):  # m squarings raise to the power q
            power = divide(field, mul(field, power, power), a)[1]
        if len(gcd(field, a, add(power, X))) > 1:
            return False
    return True
