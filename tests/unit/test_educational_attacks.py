"""Brute force and Prange recover toy messages and refuse anything larger (CB-024)."""
import itertools
import random

import pytest

from educational import attacks, mceliece


def _instance(m=4, t=2, seed=1):
    rng = random.Random(seed)
    public, private = mceliece.generate_keys(m, t, rng)
    message = [rng.randrange(2) for _ in range(private.code.k)]
    return public, message, mceliece.encrypt(public, message, rng), rng


@pytest.mark.parametrize(("m", "t"), [(4, 2), (4, 3), (5, 3), (6, 2)])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_both_attacks_recover_the_message(m, t, seed):
    public, message, ciphertext, rng = _instance(m, t, seed)

    assert attacks.brute_force(public, ciphertext).message == message
    assert attacks.prange(public, ciphertext, rng).message == message


def test_brute_force_counts_the_patterns_it_tried():
    public, message, ciphertext, _ = _instance()
    codeword = mceliece.encode(public, message)
    errors = tuple(i for i, (a, b) in enumerate(zip(codeword, ciphertext, strict=True)) if a != b)
    position = list(itertools.combinations(range(16), 2)).index(errors) + 1

    assert attacks.brute_force(public, ciphertext).attempts == position


@pytest.mark.parametrize("attack", [
    attacks.brute_force,
    lambda key, ciphertext: attacks.prange(key, ciphertext, random.Random(1), max_attempts=200),
])
def test_a_word_without_errors_is_not_accepted(attack):
    public, message, _, _ = _instance()

    with pytest.raises(attacks.AttackFailedError):
        attack(public, mceliece.encode(public, message))


@pytest.mark.parametrize(("n", "t"), [(65, 1), (128, 2), (256, 2), (64, 5)])
def test_large_parameters_are_refused(n, t):
    with pytest.raises(attacks.ParametersTooLargeError):
        attacks.check_size(n, t)


def test_the_largest_toy_size_is_accepted():
    attacks.check_size(64, 4)


@pytest.mark.parametrize("attack", [
    attacks.brute_force,
    lambda key, ciphertext: attacks.prange(key, ciphertext, random.Random(1)),
])
def test_the_attacks_refuse_a_large_public_key(attack):
    key = mceliece.PublicKey([[0] * 128], t=2)

    with pytest.raises(attacks.ParametersTooLargeError):
        attack(key, [0] * 128)


def test_the_command_warns_first_and_reports_both_attacks(capsys):
    assert attacks.main(["--seed", "3"]) == 0

    output = capsys.readouterr().out
    assert output.startswith(attacks.WARNING)
    assert "brute force:" in output and "Prange:" in output


@pytest.mark.parametrize("arguments", [["--m", "7"], ["--m", "8", "--t", "2"], ["--m", "9"]])
def test_the_command_refuses_large_parameters_without_attacking(arguments, capsys, monkeypatch):
    monkeypatch.setattr(attacks.mceliece, "encrypt", pytest.fail)

    assert attacks.main(arguments) == 2
    assert capsys.readouterr().out.startswith(attacks.WARNING)
