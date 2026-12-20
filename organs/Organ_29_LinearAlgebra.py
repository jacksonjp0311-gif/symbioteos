import math

def solve(x):
    op = x[0]
    if op == 'dot':
        return round(sum(float(a) * float(b) for a, b in zip(x[1], x[2])), 8)
    if op == 'cross':
        a, b = [float(v) for v in x[1]], [float(v) for v in x[2]]
        return [round(a[1]*b[2]-a[2]*b[1], 8), round(a[2]*b[0]-a[0]*b[2], 8), round(a[0]*b[1]-a[1]*b[0], 8)]
    if op == 'cos':
        a, b = [float(v) for v in x[1]], [float(v) for v in x[2]]
        na, nb = math.sqrt(sum(v*v for v in a)), math.sqrt(sum(v*v for v in b))
        return round(sum(u*v for u, v in zip(a, b)) / (na * nb), 8)
    if op == 'det':
        m = [[float(v) for v in r] for r in x[1]]
        if len(m) == 2:
            return round(m[0][0]*m[1][1] - m[0][1]*m[1][0], 8)
        if len(m) == 3:
            d = m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1]) - m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0]) + m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0])
            return round(d, 8)
        raise ValueError('det supports 2x2 or 3x3')
    if op == 'matmul':
        a, b = x[1], x[2]
        return [[round(sum(float(a[i][k]) * float(b[k][j]) for k in range(len(b))), 8) for j in range(len(b[0]))] for i in range(len(a))]
    raise ValueError(f"Unknown op: {op}")

assert solve(('dot', [1, 2, 3], [4, 5, 6])) == 32.0
assert solve(('cross', [1, 0, 0], [0, 1, 0])) == [0.0, 0.0, 1.0]
assert solve(('det', [[1, 2, 3], [0, 1, 4], [5, 6, 0]])) == 1.0
assert solve(('matmul', [[1, 2], [3, 4]], [[2, 0], [1, 2]])) == [[4.0, 4.0], [10.0, 8.0]]
print('GENESIS_OK')
