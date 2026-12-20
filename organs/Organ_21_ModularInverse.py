def solve(x):
    a, m = x
    a, m = a % m, m
    r0, r1 = m, a
    s0, s1 = 0, 1
    while r1:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        s0, s1 = s1, s0 - q * s1
    if r0 != 1:
        raise ValueError(f"gcd({a},{m}) != 1")
    return s0 % m

assert solve((3, 11)) == 4
assert solve((7, 26)) == 15
assert solve((10, 3)) == 1
try:
    solve((2, 4))
    assert False, "should have raised"
except ValueError:
    pass
print('GENESIS_OK')
