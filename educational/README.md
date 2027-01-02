# Toy McEliece, explained

> **PARÁMETROS INSEGUROS — SOLO DIDÁCTICO.** Everything here is far too small to protect anything, is not constant time and uses reproducible randomness. The benchmark does not use it.

This page follows one encryption through the code of this directory. It needs matrices over the two-element field (where 1 + 1 = 0) and polynomial division.

## The idea

An error-correcting code adds redundancy to a message, so that a few flipped bits can be undone. McEliece (1978) turns this into encryption:

1. The owner picks a code that they know how to correct.
2. They publish it in disguise, so that it looks like a random code.
3. To encrypt, anyone encodes the message and **adds errors on purpose**.
4. The owner removes the errors. Everyone else faces the problem of correcting errors in a code with no visible structure, which is hard for large codes.

## The field GF(2^m)

The elements are the polynomials over {0, 1} of degree below `m`, written as integers whose bits are the coefficients: with `m = 4`, the element 5 is `0101`, that is, x² + 1. There are 2^m of them.

- Addition is XOR, so every element is its own opposite.
- Products are reduced modulo a fixed polynomial, x⁴ + x + 1 for `m = 4`.
- Every element but 0 has an inverse.

[`gf2m.py`](gf2m.py) multiplies with tables of logarithms, and [`poly.py`](poly.py) handles polynomials whose coefficients are these elements. In the code they are lists, lowest degree first: `[8, 7, 1]` is x² + 7x + 8.

## Binary Goppa codes

A code is given by two things:

- a polynomial `g` of degree `t` over GF(2^m), here irreducible;
- a support `L`: `n` distinct elements of the field.

A word `c` of `n` bits belongs to the code when

```text
sum of c_i / (x - L_i) = 0   modulo g(x)
```

**As matrices.** The condition is linear in `c`. Row `j`, for `j` from 0 to `t-1`, of the parity-check matrix `H` holds `L_i^j / g(L_i)`. Writing each element as `m` bits gives a binary matrix of `m·t` rows, and the words of the code are those with `H·c = 0`. A basis of these words is the generator matrix `G`, with `k` rows: a message of `k` bits is encoded as `m·G`. There are at most `m·t` independent conditions, so `k ≥ n - m·t`. See [`goppa.py`](goppa.py) and [`matrix.py`](matrix.py).

**Why it corrects `t` errors.** Let `s(x)` be the product of `(x - L_i)` over the ones of a word of the code. The sum above equals `s'(x) / s(x)`, so `g` divides the derivative `s'`. Over GF(2^m) that derivative has only even powers, so it is a square, and as `g` is irreducible `g²` divides it too. Hence `s` has degree at least `2t + 1`: every non-zero word has at least `2t + 1` ones. Two words of the code are therefore never closer than that, and a word with `t` errors or fewer has only one nearest neighbour.

## Keys, encryption and decryption

The private key is the code (`g` and `L`), an invertible `k×k` matrix `S` and an `n×n` permutation `P`. The public key is `G' = S·G·P` and `t`.

- **Encrypt:** `c = m·G' + e`, where `e` has exactly `t` ones.
- **Decrypt:**
  1. `c·P⁻¹ = (m·S)·G + e·P⁻¹`. The permutation only moves the errors: there are still `t`.
  2. Correct them with the decoder, which needs `g` and `L`. This leaves `(m·S)·G`.
  3. Read `m·S` from the word.
  4. Multiply by `S⁻¹`.

See [`mceliece.py`](mceliece.py).

## Patterson's decoder

Let `E` be the set of wrong positions and `σ(x)` the product of `(x - L_i)` over `E`. Finding the roots of `σ` finds the errors.

1. **Syndrome.** `S(x)`, the sum of `1/(x - L_i)` over the ones of the received word, modulo `g`. The word of the code underneath adds nothing, so `S = σ'/σ`. If `S = 0` there are no errors.
2. **Split `σ`** into even and odd powers: `σ = a² + x·b²`. Then `σ' = b²`, and `S·(a² + x·b²) = b²`.
3. Rearranged, `a² = b²·(1/S + x)`. Take `R`, the square root of `1/S + x` modulo `g`: then `a = b·R`.
4. **Solve `a = b·R modulo g`** with `a` of degree at most `t/2` and `b` at most `(t-1)/2`. The extended Euclidean algorithm on `g` and `R`, stopped half-way, gives them.
5. Evaluate `σ = a² + x·b²` on the support. Its roots are the wrong positions.

See [`patterson.py`](patterson.py).

## A worked example

With `m = 4` and `t = 2`: 16 bits per word, 8 of them message, 2 errors. The seed fixes the keys, the message and the errors, so this run can be repeated exactly (Python 3.12, from the root of the repository):

```bash
python3 -m educational --seed 1
```

```text
PARÁMETROS INSEGUROS — SOLO DIDÁCTICO
Toy McEliece: never use it to protect anything.

Private key
g(x), lowest degree first: [8, 7, 1]
support: [4, 9, 13, 12, 1, 15, 11, 7, 8, 3, 5, 6, 14, 0, 10, 2]

Public key: G' = S·G·P (8 x 16) and t = 2
  1001001110000010
  0000100101110111
  0110101000101000
  0011100000101101
  0110010100110001
  1111110001110111
  1001000010101111
  0001011000010010

Encryption
message: 00101010
codeword m·G': 1001111110110110
errors e: 0000110000000000
ciphertext c: 1001001110110110

Decryption
without the permutation c·P⁻¹: 0011000111111001
errors corrected (Patterson): 1011100111111001
disguised message m·S: 11111001
recovered message: 00101010
```

Counting positions from 0, the errors were added at positions 4 and 5. After undoing `P` they sit at positions 0 and 4. The columns of `G` are such that the last 8 bits of the corrected word are `m·S`.

## Inside the decoder

The same run, looking at the decoder. Save this as a file in the root of the repository, or paste it into `python3`:

```python
import random

from educational import mceliece, poly
from educational.patterson import error_locator, syndrome

rng = random.Random(1)
public, private = mceliece.generate_keys(4, 2, rng)
message = [rng.randrange(2) for _ in range(private.code.k)]
ciphertext = mceliece.encrypt(public, message, rng)
received = mceliece.decryption_steps(private, ciphertext)[0]  # P already undone

code = private.code
s = syndrome(code, received)
sigma = error_locator(code, s)
roots = [a for a in code.support if poly.evaluate(code.field, sigma, a) == 0]
print("syndrome S:", s)
print("error locator sigma:", sigma)
print("roots of sigma in the support:", roots)
print("wrong positions:", [code.support.index(a) for a in roots])
```

```text
syndrome S: [14, 14]
error locator sigma: [10, 1, 11]
roots of sigma in the support: [4, 1]
wrong positions: [0, 4]
```

Reading the lists as polynomials:

- The syndrome is `S = 14x + 14`.
- The locator is `σ = 11x² + x + 10`. Dividing by 11, which does not change the roots, gives `x² + 5x + 4 = (x - 4)·(x - 1)`.
- Its roots, 4 and 1, are the elements of the support at positions 0 and 4: the two wrong bits.

## Why this is insecure

- **Too small.** There are only 120 ways to place 2 errors in 16 bits. Try each one and see which leaves a word of the public code: no private key needed.
- **Textbook scheme.** Adding a row of `G'` to a ciphertext gives a valid encryption of a related message. Nothing detects it.
- **Implementation.** Table lookups and branches depend on secrets, and `random` is not a cryptographic generator.

## Attacking the toy

Two attacks recover the message from the public key and the ciphertext alone:

- **Brute force** tries all `C(n, t)` error patterns until what remains is a word of the public code.
- **Prange's information set decoding** picks `k` positions and hopes that none of them has an error. If so, they determine the message. A set has no error once in `C(n, k) / C(n - t, k)` tries.

`python -m educational.attacks --m 6 --t 4` runs both on `n = 64`, where brute force has 635,376 patterns and about one set of positions in 60 has no error. Larger codes are refused. At the size of Classic McEliece both are hopeless: that is what the parameters are chosen for.

## Decryption failures

Patterson's decoder corrects any `t` errors, so this scheme does not fail. `python -m educational.dfr` counts failures anyway, and reports an upper bound: `N` trials without a failure only show that the rate is below about `3/N`, with 95 % confidence. With `t + 1` errors, as a control, almost every decryption fails.

## From the toy to what the benchmark measures

Classic McEliece is a key encapsulation mechanism built on Niederreiter's variant: the ciphertext is the syndrome `H·e` of an error vector, and the shared key is derived by hashing. Its public key is the non-trivial part of `H` written as `[I | T]`.

For `Classic-McEliece-348864`, `m = 12`, `n = 3488` and `t = 64`:

| | This example | Classic-McEliece-348864 |
|---|---:|---:|
| Bits per word, `n` | 16 | 3,488 |
| Message bits, `k` | 8 | 2,720 |
| Errors, `t` | 2 | 64 |
| Public key | 128 bits (`G'`) | 261,120 bytes (`T`: 768 × 2,720 bits) |
| Ciphertext | 16 bits | 96 bytes (768 bits) |

The large key and the short ciphertext of the [campaign results](../docs/campaigns/v0.1.0/README.md) come from these shapes. The form `[I | T]` cannot always be reached by elimination; when it cannot, key generation starts again, which is why the variants without `f` have such uneven key generation times.
