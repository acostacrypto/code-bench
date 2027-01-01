"""Arithmetic in GF(2^m), the field with 2^m elements. INSECURE, for learning.

An element is an integer whose bits are the coefficients of a polynomial over
GF(2): in GF(16), 0b0110 is x^2 + x. Addition is XOR, so every element is its
own opposite. Products are reduced modulo a fixed polynomial of degree m.
"""

# Primitive polynomials: the powers of x run through every non-zero element.
_MODULI = {
    2: 0b111,
    3: 0b1011,
    4: 0b10011,
    5: 0b100101,
    6: 0b1000011,
    7: 0b10000011,
    8: 0b100011101,
}


class Field:
    def __init__(self, m: int):
        if m not in _MODULI:
            raise ValueError("m must be between 2 and 8: this module is only for learning")
        self.m = m
        self.order = 1 << m
        self.modulus = _MODULI[m]

        # _exp[i] is x^i and _log is its inverse, so that a·b = x^(log a + log b).
        self._exp = []
        self._log = {}
        power = 1
        for exponent in range(self.order - 1):
            self._exp.append(power)
            self._log[power] = exponent
            power <<= 1
            if power >> m:
                power ^= self.modulus

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return self._exp[(self._log[a] + self._log[b]) % (self.order - 1)]

    def inv(self, a: int) -> int:
        if a == 0:
            raise ZeroDivisionError("0 has no inverse")
        return self._exp[-self._log[a] % (self.order - 1)]
