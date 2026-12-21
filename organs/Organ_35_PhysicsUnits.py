UNITS = {
    'm': ('L', 1.0), 'km': ('L', 1000.0), 'cm': ('L', 0.01), 'mm': ('L', 0.001), 'mi': ('L', 1609.344), 'ft': ('L', 0.3048),
    'kg': ('M', 1.0), 'g': ('M', 0.001), 'lb': ('M', 0.45359237),
    's': ('T', 1.0), 'min': ('T', 60.0), 'h': ('T', 3600.0),
    'N': ('F', 1.0), 'kN': ('F', 1000.0), 'lbf': ('F', 4.448221615),
    'J': ('E', 1.0), 'kJ': ('E', 1000.0), 'Wh': ('E', 3600.0), 'kWh': ('E', 3600000.0), 'cal': ('E', 4.184),
    'W': ('P', 1.0), 'kW': ('P', 1000.0), 'hp': ('P', 745.699872),
    'Pa': ('Pr', 1.0), 'kPa': ('Pr', 1000.0), 'bar': ('Pr', 100000.0), 'atm': ('Pr', 101325.0), 'psi': ('Pr', 6894.75729),
    'm/s': ('V', 1.0), 'km/h': ('V', 1.0 / 3.6), 'mph': ('V', 0.44704),
}
def solve(x):
    val, src, dst = float(x[0]), str(x[1]), str(x[2])
    if src not in UNITS or dst not in UNITS:
        raise ValueError(f'Unknown unit: {src} or {dst}')
    d1, f1 = UNITS[src]
    d2, f2 = UNITS[dst]
    if d1 != d2:
        raise ValueError(f'Dimensional mismatch: {src}({d1}) vs {dst}({d2})')
    return round(val * f1 / f2, 6)
assert solve((100.0, 'km/h', 'm/s')) == 27.777778
assert solve((1.0, 'kWh', 'kJ')) == 3600.0
try:
    solve((5.0, 'kg', 'm'))
    assert False
except ValueError:
    pass
print('GENESIS_OK')
