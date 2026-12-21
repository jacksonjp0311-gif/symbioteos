import math
from fractions import Fraction
def _det(A):
    n = len(A)
    M = [[Fraction(str(v)) for v in row] for row in A]
    sign = 1
    det = Fraction(1)
    for i in range(n):
        piv = next((r for r in range(i, n) if M[r][i] != 0), None)
        if piv is None:
            return Fraction(0)
        if piv != i:
            M[i], M[piv] = M[piv], M[i]
            sign *= -1
        det *= M[i][i]
        for r in range(i + 1, n):
            f = M[r][i] / M[i][i]
            for c in range(i, n):
                M[r][c] -= f * M[i][c]
    return det * sign
def solve(x):
    op = str(x[0]).lower()
    A = x[1]
    if op == 'det':
        return str(_det(A))
    if op == 'trace':
        return str(sum(Fraction(str(A[i][i])) for i in range(len(A))))
    if op == 'dom_eig':
        n = len(A)
        v = [1.0 / math.sqrt(n)] * n
        lam = 0.0
        for _ in range(80):
            w = [sum(float(A[i][j]) * v[j] for j in range(n)) for i in range(n)]
            nm = math.sqrt(sum(t * t for t in w))
            if nm < 1e-12:
                return 0.0
            v = [t / nm for t in w]
            lam = sum(v[i] * sum(float(A[i][j]) * v[j] for j in range(n)) for i in range(n))
        return round(lam, 6)
    raise ValueError('Unknown op')
assert solve(('det', [[1, 2], [3, 4]])) == '-2'
assert solve(('trace', [[2, 1], [0, 5]])) == '7'
assert abs(solve(('dom_eig', [[4, 1], [1, 4]])) - 5.0) < 1e-5
print('GENESIS_OK')
