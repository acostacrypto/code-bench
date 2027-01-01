"""Matrices of bits, as lists of rows. INSECURE, for learning."""
import random

Matrix = list[list[int]]


def identity(size: int) -> Matrix:
    return [[int(i == j) for j in range(size)] for i in range(size)]


def transpose(matrix: Matrix) -> Matrix:
    return [list(column) for column in zip(*matrix, strict=True)]


def _xor(a: list[int], b: list[int]) -> list[int]:
    return [x ^ y for x, y in zip(a, b, strict=True)]


def multiply(a: Matrix, b: Matrix) -> Matrix:
    """Each row of the product is the XOR of the rows of b that the row of a selects."""
    product = []
    for selection in a:
        row = [0] * len(b[0])
        for selected, other in zip(selection, b, strict=True):
            if selected:
                row = _xor(row, other)
        product.append(row)
    return product


def reduce(matrix: Matrix) -> tuple[Matrix, list[int]]:
    """Reduced row echelon form by Gaussian elimination, and the column of each pivot."""
    rows = [list(row) for row in matrix]
    pivots: list[int] = []
    for column in range(len(rows[0])):
        rank = len(pivots)
        found = next((i for i in range(rank, len(rows)) if rows[i][column]), None)
        if found is None:
            continue
        rows[rank], rows[found] = rows[found], rows[rank]
        for i, row in enumerate(rows):
            if i != rank and row[column]:
                rows[i] = _xor(row, rows[rank])
        pivots.append(column)
    return rows, pivots


def null_space(matrix: Matrix) -> tuple[Matrix, list[int]]:
    """Basis of the words c with matrix·c = 0, and the columns that hold the free bits.

    Each word of the basis has a 1 in its own free column and a 0 in the others.
    """
    rows, pivots = reduce(matrix)
    columns = len(matrix[0])
    free = sorted(set(range(columns)) - set(pivots))
    basis = []
    for column in free:
        word = [0] * columns
        word[column] = 1
        for row, pivot in zip(rows, pivots, strict=False):  # rows without a pivot are zero
            word[pivot] = row[column]
        basis.append(word)
    return basis, free


def random_invertible(size: int, rng: random.Random) -> tuple[Matrix, Matrix]:
    """Random invertible matrix and its inverse."""
    while True:  # at least 28 % of the matrices are invertible
        matrix = [[rng.randrange(2) for _ in range(size)] for _ in range(size)]
        # Reducing [matrix | identity] gives [identity | inverse].
        rows, pivots = reduce([a + b for a, b in zip(matrix, identity(size), strict=True)])
        if pivots == list(range(size)):
            return matrix, [row[size:] for row in rows]
