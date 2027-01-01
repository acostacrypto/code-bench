"""Toy McEliece with Patterson's decoder (FR-06, AC-5.1)."""
import random
from itertools import combinations, product

import pytest

from educational import mceliece, poly
from educational.gf2m import Field
from educational.goppa import GoppaCode, random_code
from educational.matrix import identity, multiply, random_invertible
from educational.patterson import DecodingError, decode


def flip(word, positions):
    return [bit ^ (i in positions) for i, bit in enumerate(word)]


def patterns(n, t):
    """Every set of at most t positions out of n."""
    return [set(p) for size in range(t + 1) for p in combinations(range(n), size)]


def distance(a, b):
    return sum(x != y for x, y in zip(a, b, strict=True))


def bits(length):
    return [list(word) for word in product((0, 1), repeat=length)]


def test_every_pattern_on_every_word_of_a_code():
    code = random_code(4, 2, random.Random(1))
    errors = patterns(16, 2)
    words = [multiply([message], code.G)[0] for message in bits(8)]

    assert (len(errors), len(words)) == (1 + 16 + 120, 256)
    assert all(decode(code, flip(word, error)) == word for word in words for error in errors)


def test_every_pattern_on_every_code_with_m_4_and_t_2():
    field, rng = Field(4), random.Random(2)
    polynomials = [[a, b, 1] for a in range(16) for b in range(16)
                   if poly.is_irreducible(field, [a, b, 1])]

    assert len(polynomials) == 120
    for g in polynomials:
        code = GoppaCode(field, g, rng.sample(range(16), 16))
        word = multiply([[rng.randrange(2) for _ in range(code.k)]], code.G)[0]
        assert all(decode(code, flip(word, error)) == word for error in patterns(16, 2))


@pytest.mark.parametrize(("m", "t"), [(4, 3), (5, 2), (5, 3), (5, 4), (6, 5), (8, 6)])
def test_up_to_t_errors_with_other_parameters(m, t):
    rng = random.Random(3)
    code = random_code(m, t, rng)
    for errors in [*range(t + 1)] * 5:
        word = multiply([[rng.randrange(2) for _ in range(code.k)]], code.G)[0]
        received = flip(word, set(rng.sample(range(code.n), errors)))

        assert decode(code, received) == word


def test_too_many_errors_never_give_a_wrong_word_as_if_it_were_close():
    """With t + 1 errors the word is lost: it fails, or finds another word of the code
    that really is at distance t or less."""
    code = random_code(4, 2, random.Random(1))
    words = [multiply([message], code.G)[0] for message in bits(8)]
    failures = 0
    for error in combinations(range(16), 3):
        received = flip([0] * 16, error)
        close = [word for word in words if distance(word, received) <= 2]
        if close:
            assert [decode(code, received)] == close
        else:
            failures += 1
            with pytest.raises(DecodingError):
                decode(code, received)
    assert 0 < failures < 560


@pytest.mark.parametrize("word", [[0] * 15, [0] * 17, [2] + [0] * 15])
def test_invalid_words_are_rejected(word):
    with pytest.raises(ValueError, match="16 bits"):
        decode(random_code(4, 2, random.Random(1)), word)


def test_random_matrix_and_its_inverse():
    for size in (1, 2, 8, 20):
        matrix, inverse = random_invertible(size, random.Random(size))

        assert multiply(matrix, inverse) == multiply(inverse, matrix) == identity(size)


@pytest.mark.parametrize("seed", range(5))
def test_every_message_is_recovered(seed):
    rng = random.Random(seed)
    public, private = mceliece.generate_keys(4, 2, rng)

    for message in bits(8):
        ciphertext = mceliece.encrypt(public, message, rng)
        assert distance(ciphertext, multiply([message], public.G)[0]) == 2
        assert mceliece.decrypt(private, ciphertext) == message


def test_larger_parameters():
    rng = random.Random(4)
    public, private = mceliece.generate_keys(6, 4, rng)
    message = [rng.randrange(2) for _ in range(len(public.G))]

    assert mceliece.decrypt(private, mceliece.encrypt(public, message, rng)) == message


def test_public_matrix_is_the_disguised_generator():
    public, private = mceliece.generate_keys(4, 2, random.Random(1))

    assert public.G == multiply(multiply(private.S, private.code.G), private.P)
    assert public.G != private.code.G
    assert multiply(private.S, private.S_inverse) == identity(8)
    assert all(sum(line) == 1 for line in [*private.P, *zip(*private.P, strict=True)])


def test_same_seed_gives_the_same_keys_and_ciphertext():
    def run(seed):
        rng = random.Random(seed)
        public, _ = mceliece.generate_keys(4, 2, rng)
        return public.G, mceliece.encrypt(public, [1, 0] * 4, rng)

    assert run(1) == run(1)
    assert run(1) != run(2)


@pytest.mark.parametrize("message", [[0] * 7, [0] * 9, [2] + [0] * 7])
def test_invalid_messages_are_rejected(message):
    public, _ = mceliece.generate_keys(4, 2, random.Random(1))
    with pytest.raises(ValueError, match="8 bits"):
        mceliece.encrypt(public, message, random.Random(1))


@pytest.mark.parametrize("ciphertext", [[0] * 15, [0] * 17, [2] + [0] * 15])
def test_invalid_ciphertexts_are_rejected(ciphertext):
    _, private = mceliece.generate_keys(4, 2, random.Random(1))
    with pytest.raises(ValueError, match="16 bits"):
        mceliece.decrypt(private, ciphertext)


def test_real_parameters_are_rejected():
    with pytest.raises(ValueError, match="m must be between 2 and 8"):
        mceliece.generate_keys(12, 64, random.Random(1))
