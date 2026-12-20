import math

def solve(x):
    op = str(x[0]).strip().lower()
    if op in ('ncr', 'comb'):
        return math.comb(int(x[1]), int(x[2]))
    if op in ('npr', 'perm'):
        return math.perm(int(x[1]), int(x[2]))
    if op == 'bayes':
        prior, sens, fpr = float(x[1]), float(x[2]), float(x[3])
        num = prior * sens
        den = num + (1.0 - prior) * fpr
        if den <= 0:
            raise ValueError('Zero denominator in Bayes update')
        return round(num / den, 6)
    if op == 'stats':
        vals = sorted(float(v) for v in x[1])
        n = len(vals)
        mean = sum(vals) / n
        med = vals[n // 2] if n % 2 else 0.5 * (vals[n // 2 - 1] + vals[n // 2])
        pvar = sum((v - mean) ** 2 for v in vals) / n
        svar = sum((v - mean) ** 2 for v in vals) / (n - 1) if n > 1 else 0.0
        return {'n': n, 'mean': round(mean, 6), 'median': round(med, 6), 'pvar': round(pvar, 6), 'svar': round(svar, 6)}
    raise ValueError(f"Unknown op: {op}")

assert solve(('nCr', 12, 4)) == 495
assert solve(('ncr', 10, 3)) == 120
assert solve(('nPr', 5, 2)) == 20
assert solve(('bayes', 0.01, 0.99, 0.05)) == 0.166667
assert solve(('stats', [2, 4, 4, 4, 5, 5, 7, 9]))['pvar'] == 4.0
print('GENESIS_OK')
