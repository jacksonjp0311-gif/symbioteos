def solve(x):
    op = x[0]
    if op == 'pmt':
        p, apr, n = float(x[1]), float(x[2]) / 100.0, int(x[3])
        r = apr / 12.0
        pmt = p / n if r == 0 else p * (r * (1 + r) ** n) / ((1 + r) ** n - 1)
        tot = pmt * n
        return {'pmt': round(pmt, 2), 'total': round(tot, 2), 'interest': round(tot - p, 2)}
    if op == 'compound':
        p, apr, k, y = float(x[1]), float(x[2]) / 100.0, int(x[3]), float(x[4])
        bal = p * (1.0 + apr / k) ** (k * y)
        return {'balance': round(bal, 2), 'interest': round(bal - p, 2)}
    if op == 'npv':
        r = float(x[1]) / 100.0
        return round(sum(float(cf) / ((1.0 + r) ** t) for t, cf in enumerate(x[2])), 4)
    raise ValueError(f"Unknown op: {op}")

assert solve(('pmt', 42500, 6.4, 60)) == {'pmt': 829.57, 'total': 49774.32, 'interest': 7274.32}
assert solve(('compound', 1000, 10, 1, 2)) == {'balance': 1210.0, 'interest': 210.0}
assert solve(('npv', 10, [-100, 110])) == 0.0
print('GENESIS_OK')
