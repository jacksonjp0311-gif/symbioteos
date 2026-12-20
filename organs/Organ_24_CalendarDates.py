from datetime import date, timedelta

def _d(s):
    return date.fromisoformat(str(s))

def solve(x):
    op = x[0]
    if op == 'diff':
        return (_d(x[2]) - _d(x[1])).days
    if op == 'add_days':
        return (_d(x[1]) + timedelta(days=int(x[2]))).isoformat()
    if op == 'weekday':
        return _d(x[1]).strftime('%A')
    if op == 'biz_days':
        a, b = _d(x[1]), _d(x[2])
        step = 1 if b >= a else -1
        cur, cnt = a, 0
        while cur != b:
            if cur.weekday() < 5:
                cnt += step
            cur += timedelta(days=step)
        return cnt
    raise ValueError(f"Unknown op: {op}")

assert solve(('diff', '2026-01-01', '2026-12-20')) == 353
assert solve(('add_days', '2026-12-20', 45)) == '2027-02-03'
assert solve(('weekday', '2026-12-20')) == 'Sunday'
assert solve(('biz_days', '2026-12-14', '2026-12-21')) == 5
print('GENESIS_OK')

