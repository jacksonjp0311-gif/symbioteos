from collections import defaultdict
def solve(x):
    op = str(x[0]).lower()
    if op == 'groupby':
        rows, gcol, vcol, agg = x[1], x[2], x[3], str(x[4]).lower()
        grp = defaultdict(list)
        for r in rows:
            grp[r[gcol]].append(float(r[vcol]))
        out = {}
        for k in sorted(grp.keys(), key=str):
            vs = grp[k]
            if agg == 'sum': out[k] = round(sum(vs), 6)
            elif agg == 'mean': out[k] = round(sum(vs) / len(vs), 6)
            elif agg == 'count': out[k] = len(vs)
            elif agg == 'min': out[k] = min(vs)
            elif agg == 'max': out[k] = max(vs)
            else: raise ValueError('Unknown agg')
        return out
    if op == 'inner_join':
        left, right, key = x[1], x[2], x[3]
        idx = defaultdict(list)
        for r in right:
            idx[r[key]].append(r)
        joined = []
        for l in left:
            for r in idx.get(l[key], []):
                m = dict(l)
                m.update(r)
                joined.append(m)
        return joined
    raise ValueError('Unknown op')
rows = [{'d': 'A', 'v': 10}, {'d': 'A', 'v': 20}, {'d': 'B', 'v': 5}]
assert solve(('groupby', rows, 'd', 'v', 'sum')) == {'A': 30.0, 'B': 5.0}
assert len(solve(('inner_join', [{'id': 1, 'a': 2}], [{'id': 1, 'b': 9}], 'id'))) == 1
print('GENESIS_OK')
