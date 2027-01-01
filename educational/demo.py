"""Show one toy McEliece encryption step by step. INSECURE, for learning."""
import argparse
import random
import sys

from educational import mceliece

# Printed first on every run, including --help and errors.
WARNING = (
    "PARÁMETROS INSEGUROS — SOLO DIDÁCTICO\n"
    "Toy McEliece: never use it to protect anything."
)
_MAX_SHOWN_N = 32  # a wider matrix does not fit on a screen


def _bits(word) -> str:
    return "".join(map(str, word))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m educational",
        description="Encrypt and decrypt one random message with a toy McEliece.",
    )
    parser.add_argument("--m", type=int, default=4,
                        help="the code uses GF(2^m), m from 3 to 8 (default: %(default)s)")
    parser.add_argument("--t", type=int, default=2,
                        help="errors to correct, at least 2 and m·t < 2^m (default: %(default)s)")
    parser.add_argument("--seed", type=int, default=1,
                        help="the same seed gives the same run (default: %(default)s)")
    return parser


def main(argv: list[str] | None = None) -> int:
    print(WARNING, flush=True)
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code
    rng = random.Random(args.seed)
    try:
        public, private = mceliece.generate_keys(args.m, args.t, rng)
    except ValueError as error:
        print(f"educational: {error}", file=sys.stderr)
        return 2

    code = private.code
    message = [rng.randrange(2) for _ in range(code.k)]
    ciphertext = mceliece.encrypt(public, message, rng)
    codeword = mceliece.encode(public, message)
    unpermuted, corrected, disguised, recovered = mceliece.decryption_steps(private, ciphertext)

    print("\nPrivate key")
    print(f"g(x), lowest degree first: {code.g}")
    print(f"support: {code.support}")
    print(f"\nPublic key: G' = S·G·P ({code.k} x {code.n}) and t = {code.t}")
    if code.n <= _MAX_SHOWN_N:
        for row in public.G:
            print(f"  {_bits(row)}")
    else:
        print("(too wide to show)")
    print("\nEncryption")
    print(f"message: {_bits(message)}")
    print(f"codeword m·G': {_bits(codeword)}")
    print(f"errors e: {_bits(a ^ b for a, b in zip(codeword, ciphertext, strict=True))}")
    print(f"ciphertext c: {_bits(ciphertext)}")
    print("\nDecryption")
    print(f"without the permutation c·P⁻¹: {_bits(unpermuted)}")
    print(f"errors corrected (Patterson): {_bits(corrected)}")
    print(f"disguised message m·S: {_bits(disguised)}")
    print(f"recovered message: {_bits(recovered)}")
    return 0
