"""Attacks on the toy McEliece that use only the public key. INSECURE, for learning.

Brute force tries every error pattern. Prange's information set decoding (1962)
guesses k positions without errors, which gives the message by solving a linear
system. The cost of both grows exponentially with the code, so they refuse
anything larger than a toy.
"""
import argparse
import itertools
import math
import random
import sys
from collections.abc import Sequence
from dataclasses import dataclass

from educational import mceliece
from educational.demo import WARNING
from educational.matrix import Matrix, identity, multiply, null_space, reduce

MAX_N = 64
MAX_PATTERNS = 1_000_000


class ParametersTooLargeError(ValueError):
    """The code is larger than these attacks accept."""


class AttackFailedError(RuntimeError):
    """The ciphertext is not a word of the code with exactly t errors."""


@dataclass(frozen=True)
class Attack:
    message: list[int]
    attempts: int


def check_size(n: int, t: int) -> None:
    if n > MAX_N or math.comb(n, t) > MAX_PATTERNS:
        raise ParametersTooLargeError(
            f"toy sizes only: n at most {MAX_N} and at most {MAX_PATTERNS} error patterns"
        )


def _check(key: mceliece.PublicKey, ciphertext: Sequence[int]) -> int:
    n = len(key.G[0])
    check_size(n, key.t)
    if len(ciphertext) != n or not set(ciphertext) <= {0, 1}:
        raise ValueError(f"the ciphertext must have {n} bits")
    return n


def _solve(G: Matrix, positions: Sequence[int], word: Sequence[int]) -> list[int] | None:
    """The m with m·G equal to `word` at k positions, if they determine it."""
    k = len(G)
    square = [[row[i] for i in positions] + unit for row, unit in zip(G, identity(k), strict=True)]
    rows, pivots = reduce(square)
    if pivots != list(range(k)):
        return None
    [message] = multiply([[word[i] for i in positions]], [row[k:] for row in rows])
    return message


def brute_force(key: mceliece.PublicKey, ciphertext: Sequence[int]) -> Attack:
    """Try every pattern of t errors until the rest is a word of the public code."""
    n = _check(key, ciphertext)
    H, _ = null_space(key.G)  # checks of the public code: H·c = 0 for its words
    columns = [sum(row[i] << j for j, row in enumerate(H)) for i in range(n)]
    syndrome = 0
    for bit, column in zip(ciphertext, columns, strict=True):
        if bit:
            syndrome ^= column

    for attempts, errors in enumerate(itertools.combinations(range(n), key.t), start=1):
        total = 0
        for position in errors:
            total ^= columns[position]
        if total == syndrome:
            word = [bit ^ (i in errors) for i, bit in enumerate(ciphertext)]
            _, pivots = reduce(key.G)
            return Attack(_solve(key.G, pivots, word), attempts)
    raise AttackFailedError("no pattern of t errors gives a word of the code")


def prange(
    key: mceliece.PublicKey,
    ciphertext: Sequence[int],
    rng: random.Random,
    max_attempts: int = 100_000,
) -> Attack:
    """Guess k positions without errors until the message they give leaves t errors."""
    n = _check(key, ciphertext)
    k = len(key.G)
    for attempts in range(1, max_attempts + 1):
        message = _solve(key.G, rng.sample(range(n), k), ciphertext)
        if message is None:
            continue
        codeword = mceliece.encode(key, message)
        if sum(a ^ b for a, b in zip(codeword, ciphertext, strict=True)) == key.t:
            return Attack(message, attempts)
    raise AttackFailedError(f"nothing found in {max_attempts} attempts")


def main(argv: list[str] | None = None) -> int:
    print(WARNING, flush=True)
    parser = argparse.ArgumentParser(
        prog="python -m educational.attacks",
        description="Recover a toy McEliece message from the public key and the ciphertext.",
    )
    parser.add_argument("--m", type=int, default=4, help="default: %(default)s")
    parser.add_argument("--t", type=int, default=2, help="default: %(default)s")
    parser.add_argument("--seed", type=int, default=1, help="default: %(default)s")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code

    rng = random.Random(args.seed)
    try:
        if 1 <= args.m <= 8 and args.t >= 0:  # refuse before generating a large key
            check_size(2**args.m, args.t)
        public, _ = mceliece.generate_keys(args.m, args.t, rng)
    except ValueError as error:
        print(f"educational: {error}", file=sys.stderr)
        return 2

    n, k = len(public.G[0]), len(public.G)
    message = [rng.randrange(2) for _ in range(k)]
    ciphertext = mceliece.encrypt(public, message, rng)
    searched = brute_force(public, ciphertext)
    decoded = prange(public, ciphertext, rng)

    print(f"\nCode: n = {n}, k = {k}, t = {public.t}")
    print(f"message:     {''.join(map(str, message))}")
    print(f"brute force: {''.join(map(str, searched.message))}, after {searched.attempts} of "
          f"{math.comb(n, public.t)} error patterns")
    print(f"Prange:      {''.join(map(str, decoded.message))}, after {decoded.attempts} sets of "
          f"{k} positions (1 in {math.comb(n, k) / math.comb(n - public.t, k):.0f} has no error)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
