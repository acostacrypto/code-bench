"""Count decryption failures of the toy McEliece. INSECURE, for learning.

With at most t errors Patterson's decoder always succeeds, so no failure is
expected. Even so, N trials only bound the failure rate: roughly 3/N with 95 %
confidence. With t + 1 errors the code can no longer correct, which shows that
the count does see failures.
"""
import argparse
import random
import sys

from educational import mceliece
from educational.demo import WARNING
from educational.patterson import DecodingError


def upper_bound(failures: int, trials: int) -> float | None:
    """95 % bound when no trial failed; None otherwise, where the observed rate says more."""
    return None if failures else 1 - 0.05 ** (1 / trials)


def count_failures(m: int, t: int, errors: int, trials: int, rng: random.Random) -> int:
    """Trials, each with a new key, whose message is not recovered."""
    failures = 0
    for _ in range(trials):
        public, private = mceliece.generate_keys(m, t, rng)
        message = [rng.randrange(2) for _ in range(private.code.k)]
        word = mceliece.encode(public, message)
        for position in rng.sample(range(private.code.n), errors):
            word[position] ^= 1
        try:
            failures += mceliece.decrypt(private, word) != message
        except DecodingError:
            failures += 1
    return failures


def main(argv: list[str] | None = None) -> int:
    print(WARNING, flush=True)
    parser = argparse.ArgumentParser(
        prog="python -m educational.dfr",
        description="Count decryption failures of the toy McEliece.",
    )
    parser.add_argument("--m", type=int, default=4, help="default: %(default)s")
    parser.add_argument("--t", type=int, default=2, help="default: %(default)s")
    parser.add_argument("--trials", type=int, default=2000, help="default: %(default)s")
    parser.add_argument("--seed", type=int, default=1, help="default: %(default)s")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:  # argparse exits by itself on --help and bad usage
        return stop.code
    if args.trials < 1:
        print("educational: --trials must be at least 1", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    try:
        failures = count_failures(args.m, args.t, args.t, args.trials, rng)
        control = count_failures(args.m, args.t, args.t + 1, args.trials, rng)
    except ValueError as error:
        print(f"educational: {error}", file=sys.stderr)
        return 2

    bound = upper_bound(failures, args.trials)
    limit = f"; DFR <= {bound:.2e} (95 % confidence)" if bound else ""
    print(f"\n{args.t} errors: {failures} failures in {args.trials} trials{limit}")
    print(f"{args.t + 1} errors (control): {control} failures in {args.trials} trials")
    return 0


if __name__ == "__main__":
    sys.exit(main())
