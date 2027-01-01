"""Patterson's algorithm: correct up to t errors in a binary Goppa code. INSECURE, for learning.

Let E be the set of wrong positions and sigma(x) the product of (x - L_i) for i
in E. Its roots give the errors, and it is found as follows:

1. The syndrome S = sum of 1 / (x - L_i) for i in E depends only on the errors,
   because the words of the code have syndrome 0. It equals sigma' / sigma.
2. Separate the even and odd powers: sigma = a^2 + x·b^2. Over GF(2^m) the
   derivative of sigma is b^2, so S·(a^2 + x·b^2) = b^2 modulo g.
3. Hence a^2 = b^2·(1/S + x), that is, a = b·R with R = sqrt(1/S + x).
4. As a and b have low degree, the extended Euclidean algorithm on g and R,
   stopped half-way, finds them.

It needs g and the support, which are the private key.
"""
from collections.abc import Sequence

from educational import poly
from educational.goppa import GoppaCode


class DecodingError(ValueError):
    """There is no word of the code at distance t or less."""


def _euclid(field, g: list[int], r: list[int], degree: int) -> tuple[list[int], list[int]]:
    """First a, b with a = b·r modulo g where the degree of a is at most `degree`."""
    a, next_a = g, r
    b, next_b = [], [1]
    while len(next_a) - 1 > degree:
        quotient, remainder = poly.divide(field, a, next_a)
        a, next_a = next_a, remainder
        b, next_b = next_b, poly.add(b, poly.mul(field, quotient, next_b))
    return next_a, next_b


def _inverse(field, a: list[int], g: list[int]) -> list[int]:
    """Inverse of a modulo g, which is irreducible."""
    constant, b = _euclid(field, g, a, 0)
    return poly.mul(field, b, [field.inv(constant[0])])


def syndrome(code: GoppaCode, word: Sequence[int]) -> list[int]:
    total: list[int] = []
    for bit, a in zip(word, code.support, strict=True):
        if bit:
            total = poly.add(total, _inverse(code.field, [a, 1], code.g))
    return total


def _square_root(code: GoppaCode, a: list[int]) -> list[int]:
    """Square root modulo g: squaring m·t times gives a back, so m·t - 1 give its root."""
    for _ in range(code.field.m * code.t - 1):
        a = poly.divide(code.field, poly.mul(code.field, a, a), code.g)[1]
    return a


def error_locator(code: GoppaCode, s: list[int]) -> list[int]:
    """Polynomial sigma for a syndrome that is not zero."""
    field = code.field
    r = _square_root(code, poly.add(_inverse(field, s, code.g), poly.X))
    a, b = _euclid(field, code.g, r, code.t // 2)
    return poly.add(poly.mul(field, a, a), poly.mul(field, poly.X, poly.mul(field, b, b)))


def decode(code: GoppaCode, word: Sequence[int]) -> list[int]:
    """The word of the code at distance t or less from the given one."""
    word = list(word)
    if len(word) != code.n or not set(word) <= {0, 1}:
        raise ValueError(f"the word must have {code.n} bits")
    s = syndrome(code, word)
    if not s:
        return word
    sigma = error_locator(code, s)
    corrected = [bit ^ (poly.evaluate(code.field, sigma, a) == 0)
                 for bit, a in zip(word, code.support, strict=True)]
    # With more than t errors, sigma is not what the algorithm assumes.
    if syndrome(code, corrected):
        raise DecodingError("too many errors")
    return corrected
