from fractions import Fraction
def _f(v):
    return v if isinstance(v, Fraction) else Fraction(str(v))
def solve(x):
    op = str(x[0]).lower()
    cs = [_f(c) for c in x[1]]
    if op == 'deriv':
        d = [cs[i] * i for i in range(1, len(cs))]
        return [str(v) for v in (d or [Fraction(0)])]
    if op == 'eval':
        xv = _f(x[2])
        acc = Fraction(0)
        for i, c in enumerate(cs):
            acc += c * (xv ** i)
        return str(acc)
    if op == 'integrate':
        a, b = _f(x[2]), _f(x[3])
        acc = Fraction(0)
        for i, c in enumerate(cs):
            p = i + 1
            acc += c * (b ** p - a ** p) / p
        return str(acc)
    raise ValueError('Unknown op')
assert solve(('deriv', [5, -3, 2, 1])) == ['-3', '4', '3']
assert solve(('eval', [1, 2, 3], '1/2')) == '11/4'
assert solve(('integrate', [0, 0, 3], 0, 2)) == '8'
print('GENESIS_OK')
