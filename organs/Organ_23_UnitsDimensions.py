_GROUPS = {
    'length': {'m': 1.0, 'km': 1000.0, 'cm': 0.01, 'mm': 0.001, 'mi': 1609.344, 'ft': 0.3048, 'in': 0.0254, 'yd': 0.9144},
    'mass': {'kg': 1.0, 'g': 0.001, 'mg': 1e-6, 'lb': 0.45359237, 'oz': 0.028349523125, 't': 1000.0},
    'time': {'s': 1.0, 'ms': 0.001, 'min': 60.0, 'hr': 3600.0, 'day': 86400.0},
    'data': {'B': 1.0, 'KB': 1000.0, 'MB': 1e6, 'GB': 1e9, 'TB': 1e12, 'KiB': 1024.0, 'MiB': 1048576.0, 'GiB': 1073741824.0},
    'speed': {'m/s': 1.0, 'km/h': 1.0 / 3.6, 'mph': 0.44704, 'kt': 0.5144444444444445},
}

def solve(x):
    val, u1, u2 = float(x[0]), str(x[1]), str(x[2])
    if u1 in ('C', 'F', 'K') and u2 in ('C', 'F', 'K'):
        c = val if u1 == 'C' else ((val - 32.0) * 5.0 / 9.0 if u1 == 'F' else val - 273.15)
        out = c if u2 == 'C' else (c * 9.0 / 5.0 + 32.0 if u2 == 'F' else c + 273.15)
        return round(out, 6)
    for g, tbl in _GROUPS.items():
        if u1 in tbl and u2 in tbl:
            return round(val * tbl[u1] / tbl[u2], 6)
    raise ValueError(f"Dimensional mismatch or unknown units: {u1} -> {u2}")

assert solve((100, 'C', 'F')) == 212.0
assert solve((5, 'km', 'mi')) == 3.106856
assert solve((1, 'GiB', 'MiB')) == 1024.0
assert solve((60, 'mph', 'km/h')) == 96.56064
print('GENESIS_OK')

