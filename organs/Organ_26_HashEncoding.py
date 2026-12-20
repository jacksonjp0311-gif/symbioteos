import base64, hashlib, zlib

def solve(x):
    op, s = str(x[0]).lower(), str(x[1])
    raw = s.encode('utf-8')
    if op == 'sha256':
        return hashlib.sha256(raw).hexdigest()
    if op == 'crc32':
        return f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
    if op == 'b64enc':
        return base64.b64encode(raw).decode('ascii')
    if op == 'b64dec':
        return base64.b64decode(s.encode('ascii')).decode('utf-8')
    if op == 'hex':
        return raw.hex()
    raise ValueError(f"Unknown op: {op}")

assert solve(('sha256', 'cortex')) == '1ee11af4ed5d63caf142a30a96ba124b1dde039d93b15b69858251295d4a92a6'
assert solve(('b64enc', 'SymbioteAI')) == 'U3ltYmlvdGVBSQ=='
assert solve(('b64dec', 'U3ltYmlvdGVBSQ==')) == 'SymbioteAI'
assert solve(('crc32', '123456789')) == 'cbf43926'
print('GENESIS_OK')

