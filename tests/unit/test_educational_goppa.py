"""GF(2^m) arithmetic and binary Goppa codes of the educational module (FR-06)."""
import random
from itertools import product

import pytest

from educational import poly
from educational.gf2m import Field
from educational.goppa import GoppaCode, parity_check, random_code


def slow_mul(field, a, b):
    """Shift-and-add product, reduced at every step; no tables."""
    result = 0
    while b:
        if b & 1:
            result ^= a
        a <<= 1
        if a >> field.m:
            a ^= field.modulus
        b >>= 1
    return result


def monic(field, degree):
    return ([*low, 1] for low in product(range(field.order), repeat=degree))


def non_zero_words(rows):
    """Every non-zero combination of the rows, as integers."""
    numbers = [int("".join(map(str, row)), 2) for row in rows]
    words = [0]
    for number in numbers:
        words += [word ^ number for word in words]
    return words[1:]


@pytest.mark.parametrize("m", range(2, 9))
def test_products_match_the_definition(m):
    field = Field(m)

    assert all(field.mul(a, b) == slow_mul(field, a, b)
               for a in range(field.order) for b in range(field.order))


@pytest.mark.parametrize("m", range(2, 9))
def test_every_non_zero_element_has_an_inverse(m):
    field = Field(m)

    assert all(field.mul(a, field.inv(a)) == 1 for a in range(1, field.order))
    with pytest.raises(ZeroDivisionError):
        field.inv(0)


@pytest.mark.parametrize("m", [-1, 0, 1, 9, 13])
def test_other_field_sizes_are_rejected(m):
    with pytest.raises(ValueError, match="m must be between 2 and 8"):
        Field(m)


def test_polynomial_division():
    field, rng = Field(4), random.Random(1)
    for _ in range(200):
        a = poly.trim([rng.randrange(16) for _ in range(rng.randrange(8))])
        b = [*(rng.randrange(16) for _ in range(rng.randrange(4))), rng.randrange(1, 16)]
        quotient, remainder = poly.divide(field, a, b)

        assert poly.add(poly.mul(field, quotient, b), remainder) == a
        assert len(remainder) < len(b)
    with pytest.raises(ZeroDivisionError):
        poly.divide(field, [1], [])


@pytest.mark.parametrize(("m", "degree", "count"), [
    (4, 1, 16), (4, 2, (16**2 - 16) // 2), (2, 3, (4**3 - 4) // 3), (2, 4, (4**4 - 4**2) // 4),
])
def test_number_of_irreducible_polynomials(m, degree, count):
    """Gauss's formula gives how many monic irreducible polynomials there are."""
    field = Field(m)

    assert sum(poly.is_irreducible(field, g) for g in monic(field, degree)) == count


def test_constants_are_not_irreducible():
    assert not any(poly.is_irreducible(Field(4), g) for g in ([], [1], [7]))


def test_every_code_with_m_4_and_t_2():
    """H·Gᵀ = 0, k = 8 and distance of at least 2t + 1, for the 120 Goppa polynomials."""
    field = Field(4)
    codes = [GoppaCode(field, g, range(16)) for g in monic(field, 2)
             if poly.is_irreducible(field, g)]

    assert len(codes) == 120
    for code in codes:
        assert (code.n, code.k, code.t) == (16, 8, 2)
        assert (len(code.H), len(code.G)) == (8, 8)
        assert all(sum(h & g for h, g in zip(row, word, strict=True)) % 2 == 0
                   for row in code.H for word in code.G)
        words = non_zero_words(code.G)
        assert 0 not in words  # the rows of G are independent
        assert min(word.bit_count() for word in words) >= 5


@pytest.mark.parametrize(("m", "t"), [(4, 2), (4, 3), (5, 2), (5, 3), (6, 4), (8, 5)])
def test_rows_of_g_meet_the_definition_of_a_goppa_code(m, t):
    """c is in the code when the sum of c_i / (x - L_i) is 0 modulo g.

    Multiplied by all the (x - L_i), which are invertible modulo g, it needs no fractions.
    """
    code = random_code(m, t, random.Random(7))
    field = code.field
    everything = [1]
    for a in code.support:
        everything = poly.mul(field, everything, [a, 1])
    terms = [poly.divide(field, everything, [a, 1])[0] for a in code.support]

    assert code.k >= code.n - m * t
    for word in code.G:
        total = []
        for bit, term in zip(word, terms, strict=True):
            if bit:
                total = poly.add(total, term)
        assert poly.divide(field, total, code.g)[1] == []


def test_shortened_support():
    code = GoppaCode(Field(4), random_code(4, 2, random.Random(3)).g, range(12))

    assert (code.n, code.k) == (12, 4)
    assert min(word.bit_count() for word in non_zero_words(code.G)) >= 5


def test_random_code_is_reproducible():
    first, again, other = (random_code(4, 2, random.Random(seed)) for seed in (1, 1, 2))

    assert (first.g, first.support) == (again.g, again.support)
    assert (first.g, first.support) != (other.g, other.support)
    assert sorted(first.support) == list(range(16))


@pytest.mark.parametrize(("g", "support", "message"), [
    ([0, 0, 1], range(1, 16), "irreducible"),  # x^2
    ([1], range(16), "irreducible"),
    ([3, 1], range(16), "root"),
    ([16, 0, 1], range(16), "field"),
    (None, [1, 1, 2], "distinct"),
    (None, [*range(15), 16], "field"),
    (None, range(8), "too short"),
])
def test_invalid_codes_are_rejected(g, support, message):
    g = g or random_code(4, 2, random.Random(1)).g
    with pytest.raises(ValueError, match=message):
        GoppaCode(Field(4), g, support)


@pytest.mark.parametrize(("m", "t"), [(4, 0), (4, 1), (4, 4), (2, 2)])
def test_impossible_parameters_are_rejected(m, t):
    with pytest.raises(ValueError, match="t must be"):
        random_code(m, t, random.Random(1))


def test_parity_check_of_a_worked_example():
    """Column of L = 2 for g = x^2 + x + 8 over GF(16), modulus x^4 + x + 1.

    g(2) = 4 + 2 + 8 = 14 and 1/14 = 3, so the column is (3, 2·3 = 6), low bit first.
    """
    column = [row[0] for row in parity_check(Field(4), [8, 1, 1], [2])]

    assert column == [1, 1, 0, 0, 0, 1, 1, 0]
