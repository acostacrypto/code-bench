"""Textbook McEliece encryption. INSECURE, for learning.

The public key is G' = S·G·P: the generator matrix of a Goppa code, disguised
with an invertible matrix S and a permutation P. To encrypt, encode the message
with G' and add t errors. Only who knows the code can remove them.

This is the 1978 scheme. Classic McEliece, which the benchmark measures, is a key
encapsulation mechanism built on Niederreiter's variant.
"""
import random
from collections.abc import Sequence
from dataclasses import dataclass

from educational.goppa import GoppaCode, random_code
from educational.matrix import Matrix, multiply, random_invertible, transpose
from educational.patterson import decode


@dataclass(frozen=True)
class PublicKey:
    G: Matrix
    t: int


@dataclass(frozen=True)
class PrivateKey:
    code: GoppaCode
    S: Matrix
    S_inverse: Matrix
    P: Matrix


def generate_keys(m: int, t: int, rng: random.Random) -> tuple[PublicKey, PrivateKey]:
    code = random_code(m, t, rng)
    S, S_inverse = random_invertible(code.k, rng)
    order = rng.sample(range(code.n), code.n)
    P = [[int(column == target) for column in range(code.n)] for target in order]
    public = PublicKey(multiply(multiply(S, code.G), P), t)
    return public, PrivateKey(code, S, S_inverse, P)


def encrypt(key: PublicKey, message: Sequence[int], rng: random.Random) -> list[int]:
    """m·G' with t bits flipped at random."""
    k, n = len(key.G), len(key.G[0])
    if len(message) != k or not set(message) <= {0, 1}:
        raise ValueError(f"the message must have {k} bits")
    [ciphertext] = multiply([list(message)], key.G)
    for position in rng.sample(range(n), key.t):
        ciphertext[position] ^= 1
    return ciphertext


def decrypt(key: PrivateKey, ciphertext: Sequence[int]) -> list[int]:
    """Undo P, correct the errors, read m·S and undo S.

    P only moves the errors: (m·S·G·P + e)·P⁻¹ = (m·S)·G + e·P⁻¹, still with t errors.
    """
    if len(ciphertext) != key.code.n or not set(ciphertext) <= {0, 1}:
        raise ValueError(f"the ciphertext must have {key.code.n} bits")
    [received] = multiply([list(ciphertext)], transpose(key.P))  # the inverse of P
    [message] = multiply([key.code.message(decode(key.code, received))], key.S_inverse)
    return message
