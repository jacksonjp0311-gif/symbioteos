import re
REDOS_PAT = re.compile(r'\([^\)]*[+*][^\)]*\)[+*]|\(\.\*\)[+*]')
def solve(x):
    op, pat = str(x[0]).lower(), str(x[1])
    txt = str(x[2]) if len(x) > 2 else ''
    if op == 'redos_check':
        risky = bool(REDOS_PAT.search(pat))
        return {'pattern': pat, 'redos_risk': risky}
    if REDOS_PAT.search(pat):
        raise ValueError('Blocked catastrophic backtracking regex')
    rx = re.compile(pat)
    if op == 'findall':
        return rx.findall(txt)
    if op == 'fullmatch':
        return bool(rx.fullmatch(txt))
    raise ValueError('Unknown op')
assert solve(('findall', r'\d+', 'a12b345c')) == ['12', '345']
assert solve(('fullmatch', r'[A-Z]{3}-\d{2}', 'SYM-12')) is True
assert solve(('redos_check', r'(a+)+b'))['redos_risk'] is True
print('GENESIS_OK')
