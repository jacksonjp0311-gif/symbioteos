from fractions import Fraction
import math

def _parse_expr(s):
    tokens = s.replace('(', ' ( ').replace(')', ' ) ').replace('+', ' + ').replace('-', ' - ').replace('*', ' * ').replace('/', ' / ').split()
    pos = [0]
    def parse_add():
        v = parse_mul()
        while pos[0] < len(tokens) and tokens[pos[0]] in ('+', '-'):
            op = tokens[pos[0]]; pos[0] += 1
            r = parse_mul()
            v = v + r if op == '+' else v - r
        return v
    def parse_mul():
        v = parse_atom()
        while pos[0] < len(tokens) and tokens[pos[0]] in ('*', '/'):
            op = tokens[pos[0]]; pos[0] += 1
            r = parse_atom()
            v = v * r if op == '*' else v / r
        return v
    def parse_atom():
        tok = tokens[pos[0]]; pos[0] += 1
        if tok == '(':
            v = parse_add()
            pos[0] += 1
            return v
        if tok == '-':
            return -parse_atom()
        return Fraction(tok)
    return parse_add()

def solve(x):
    op = x[0]
    if op == 'eval':
        r = _parse_expr(x[1])
        return f"{r.numerator}/{r.denominator}" if r.denominator != 1 else str(r.numerator)
    if op == 'linear':
        a, b = Fraction(x[1]), Fraction(x[2])
        if a == 0:
            return 'UNSAT' if b != 0 else 'INFINITE'
        r = -b / a
        return f"{r.numerator}/{r.denominator}" if r.denominator != 1 else str(r.numerator)
    if op == 'quad':
        a, b, c = Fraction(x[1]), Fraction(x[2]), Fraction(x[3])
        d = b * b - 4 * a * c
        if d < 0:
            return 'NO_REAL_ROOTS'
        sd = math.sqrt(float(d))
        r1 = (-float(b) - sd) / (2.0 * float(a))
        r2 = (-float(b) + sd) / (2.0 * float(a))
        return (round(r1, 8), round(r2, 8))
    raise ValueError(f"Unknown op: {op}")

assert solve(('eval', '3/7 + 5/14')) == '11/14'
assert solve(('eval', '(1/3 + 1/6) * 12')) == '6'
assert solve(('linear', 3, -12)) == '4'
assert solve(('quad', 1, -5, 6)) == (2.0, 3.0)
print('GENESIS_OK')

