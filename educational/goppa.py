"""Binary Goppa codes. INSECURE, for learning.

A code is given by a polynomial g of degree t over GF(2^m), and a support
L_1, ..., L_n of distinct elements where g is not zero. A binary word c belongs
to the code when

    c_1 / (x - L_1) + ... + c_n / (x - L_n) = 0  modulo g(x).

It has at least n - m·t message bits and, as g is irreducible, its words differ
in at least 2t + 1 positions. So it can correct t errors.
"""
import random
from collections.abc import Sequence

from educational import poly
from educational.gf2m import Field
from educational.matrix import Matrix, null_space


def parity_check(field: Field, g: Sequence[int], support: Sequence[int]) -> Matrix:
    """Binary matrix H, with m·t rows: c is in the code when H·c = 0.

    Over GF(2^m), row i has L^i / g(L) for each L in the support. Each element
    is then written as a column of m bits, lowest bit first.
    """
    row = [field.inv(poly.evaluate(field, g, a)) for a in support]
    rows = []
    for _ in range(len(g) - 1):
        rows += [[element >> bit & 1 for element in row] for bit in range(field.m)]
        row = [field.mul(element, a) for element, a in zip(row, support, strict=True)]
    return rows


class GoppaCode:
    """Code with parity-check matrix H and generator matrix G, where H·Gᵀ = 0."""

    def __init__(self, field: Field, g: Sequence[int], support: Sequence[int]):
        g, support = list(g), list(support)
        if not all(0 <= a < field.order for a in [*g, *support]):
            raise ValueError("g and the support must have their values in the field")
        if len(set(support)) != len(support):
            raise ValueError("the elements of the support must be distinct")
        if not poly.is_irreducible(field, g):
            raise ValueError("g must be irreducible")
        if not all(poly.evaluate(field, g, a) for a in support):
            raise ValueError("g has a root in the support")
        self.field, self.g, self.support = field, g, support
        self.n, self.t = len(support), len(g) - 1
        if self.n <= field.m * self.t:
            raise ValueError("support too short: it needs more than m·t elements")
        self.H = parity_check(field, g, support)
        self.G, self._message_positions = null_space(self.H)
        self.k = len(self.G)

    def message(self, word: Sequence[int]) -> list[int]:
        """The message m such that m·G is the given word of the code."""
        return [word[i] for i in self._message_positions]


def random_code(m: int, t: int, rng: random.Random) -> GoppaCode:
    """Code with a random polynomial and every element of the field, in random order."""
    field = Field(m)
    if t < 2 or m * t >= field.order:
        raise ValueError("t must be at least 2 and m·t less than 2^m")
    support = rng.sample(range(field.order), field.order)
    while True:  # about one in t monic polynomials is irreducible
        g = [*(rng.randrange(field.order) for _ in range(t)), 1]
        if poly.is_irreducible(field, g):
            return GoppaCode(field, g, support)
