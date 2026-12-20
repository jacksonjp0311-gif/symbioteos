def solve(x):
    op = x[0]
    if op == 'merge':
        ivs = sorted([float(a), float(b)] for a, b in x[1])
        out = []
        for s, e in ivs:
            if not out or s > out[-1][1]:
                out.append([s, e])
            else:
                out[-1][1] = max(out[-1][1], e)
        return out
    a, b = float(x[1][0]), float(x[1][1])
    c, d = float(x[2][0]), float(x[2][1])
    if op == 'add':
        return [round(a + c, 8), round(b + d, 8)]
    if op == 'sub':
        return [round(a - d, 8), round(b - c, 8)]
    if op == 'mul':
        pts = [a * c, a * d, b * c, b * d]
        return [round(min(pts), 8), round(max(pts), 8)]
    if op == 'div':
        if c <= 0.0 <= d:
            raise ValueError('Division interval contains zero')
        pts = [a / c, a / d, b / c, b / d]
        return [round(min(pts), 8), round(max(pts), 8)]
    raise ValueError(f"Unknown op: {op}")

assert solve(('add', [10.0, 10.5], [2.0, 2.2])) == [12.0, 12.7]
assert solve(('mul', [-2, 3], [4, 5])) == [-10.0, 15.0]
assert solve(('merge', [[1, 3], [2, 6], [8, 10]])) == [[1.0, 6.0], [8.0, 10.0]]
print('GENESIS_OK')

