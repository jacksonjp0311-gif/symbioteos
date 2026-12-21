def solve(x):
    """Exact Bellman-Ford shortest paths & negative-cycle detection; x=(n, edges, src) or dict."""
    if isinstance(x, dict):
        n, edges, src = int(x["n_nodes"]), x["edges"], int(x["source"])
    else:
        n, edges, src = int(x[0]), x[1], int(x[2])
    if n <= 0 or not (0 <= src < n):
        raise ValueError("Invalid n_nodes or source")
    for u, v, w in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("Edge node out of range")
    INF = float("inf")
    dist = [INF] * n
    prev = [-1] * n
    dist[src] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] != INF and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
                changed = True
        if not changed:
            break
    cyc_node = -1
    for u, v, w in edges:
        if dist[u] != INF and dist[u] + w < dist[v]:
            prev[v] = u
            cyc_node = v
            break
    if cyc_node != -1:
        curr = cyc_node
        for _ in range(n):
            curr = prev[curr]
        cyc = [curr]
        nxt = prev[curr]
        while nxt != curr and nxt != -1 and len(cyc) <= n:
            cyc.append(nxt)
            nxt = prev[nxt]
        cyc.reverse()
        return {"status": "NEGATIVE_CYCLE", "dist": dist, "prev": prev, "cycle_nodes": cyc}
    return {"status": "OK", "dist": dist, "prev": prev, "cycle_nodes": []}

# Adversarial self-tests (TC-01..TC-08)
r1 = solve((4, [(0, 1, 5), (1, 2, -2)], 0))
assert r1["status"] == "OK" and r1["dist"] == [0, 5, 3, float("inf")] and r1["prev"][3] == -1
r2 = solve((3, [(0, 1, 1), (1, 2, -3), (2, 1, 1)], 0))
assert r2["status"] == "NEGATIVE_CYCLE" and set(r2["cycle_nodes"]) == {1, 2}
r3 = solve((3, [(0, 1, 2), (1, 2, -2), (2, 0, 0)], 0))
assert r3["status"] == "OK" and r3["dist"] == [0, 2, 0]
r4 = solve((2, [(0, 0, -1)], 0))
assert r4["status"] == "NEGATIVE_CYCLE" and r4["cycle_nodes"] == [0]
r5 = solve({"n_nodes": 1, "edges": [], "source": 0})
assert r5["status"] == "OK" and r5["dist"] == [0]
print("GENESIS_OK")
