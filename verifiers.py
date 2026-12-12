"""Independent exact verifiers.

These are deliberately dumb and slow. Nothing here imports the search code:
a candidate produced by the searcher is re-checked from scratch, so a bug in
the search cannot survive as a "record".

Each verifier returns (ok: bool, detail: str).
"""

import itertools


def _bits(mask):
    while mask:
        b = mask & -mask
        yield b.bit_length() - 1
        mask ^= b


# ---------------------------------------------------------------- Ramsey ----

def _find_clique(adj, n, k):
    """Exhaustive DFS: return a k-clique as a tuple, or None."""
    if k == 0:
        return ()
    if k == 1:
        return (0,)
    full = (1 << n) - 1

    def rec(chosen, cand):
        if len(chosen) == k:
            return tuple(chosen)
        m = cand
        while m:
            v = (m & -m).bit_length() - 1
            m ^= 1 << v
            if m.bit_count() < k - len(chosen) - 1:
                return None
            r = rec(chosen + (v,), m & adj[v])
            if r is not None:
                return r
        return None

    return rec((), full)


def _find_indep(adj, n, k):
    """Exhaustive DFS: return an independent k-set as a tuple, or None."""
    if k == 0:
        return ()
    if k == 1:
        return (0,)
    full = (1 << n) - 1

    def rec(chosen, cand):
        if len(chosen) == k:
            return tuple(chosen)
        m = cand
        while m:
            v = (m & -m).bit_length() - 1
            m ^= 1 << v
            if m.bit_count() < k - len(chosen) - 1:
                return None
            r = rec(chosen + (v,), m & ~adj[v] & full)
            if r is not None:
                return r
        return None

    return rec((), full)


def verify_ramsey(n, edges, r, b):
    """Edges are red; non-edges are blue.

    PASS means: no red K_r and no blue K_b, i.e. this colouring of K_n proves
    R(r, b) > n.  The verifier rebuilds adjacency from the raw edge list and
    never trusts a precomputed mask.
    """
    if n <= 0:
        return False, "n must be positive"
    adj = [0] * n
    for e in edges:
        u, v = int(e[0]), int(e[1])
        if u == v:
            return False, f"self-loop at {u}"
        if not (0 <= u < n and 0 <= v < n):
            return False, f"vertex out of range: {(u, v)}"
        if (adj[u] >> v) & 1:
            return False, f"duplicate edge {(u, v)}"
        adj[u] |= 1 << v
        adj[v] |= 1 << u

    c = _find_clique(adj, n, r)
    if c is not None:
        return False, f"red K{r} present: {c}"
    i = _find_indep(adj, n, b)
    if i is not None:
        return False, f"blue K{b} present (independent set): {i}"
    return True, f"valid 2-colouring of K{n}: no red K{r}, no blue K{b} => R({r},{b}) > {n}"


# --------------------------------------------------------------- cap sets ----

def verify_cap(n, points):
    """A cap set in F_3^n contains no three collinear points.

    A line in F_3^n is {a, b, -(a+b)}; three distinct points are collinear iff
    a+b+c = 0 mod 3.  Checked by brute force over all triples, O(|S|^3).
    """
    pts = [tuple(p) for p in points]
    if len(set(pts)) != len(pts):
        return False, "duplicate points"
    for p in pts:
        if len(p) != n or any(x not in (0, 1, 2) for x in p):
            return False, f"invalid point {p} for n={n}"

    st = set(pts)
    m = len(pts)
    for i in range(m):
        for j in range(i + 1, m):
            a, b = pts[i], pts[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            if c in st:
                return False, f"collinear triple: {a}, {b}, {c}"
    return True, f"valid cap set in F_3^{n} with {m} points"


# ------------------------------------------------------------ self-tests ----

def _selftest():
    """Known small values; if these fail, no result from the searcher means anything."""
    ok = True

    # R(3,3) = 6: a 5-cycle colouring of K_5 is valid (R(3,3) > 5).
    c5 = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]
    good, msg = verify_ramsey(5, c5, 3, 3)
    print(f"  K5 no mono triangle: {good}  ({msg})")
    ok &= good

    # K_6 with the same structure must fail: R(3,3) <= 6.
    full6 = list(itertools.combinations(range(6), 2))
    good2, msg2 = verify_ramsey(6, full6, 3, 3)
    print(f"  K6 all-red rejected: {not good2}  ({msg2})")
    ok &= not good2

    # A cap set in F_3^3 has at most 9 points. A coordinate plane is NOT a cap
    # (it contains lines), so the known optimal 9-point cap is used explicitly.
    cap9 = [(1, 0, 0), (0, 0, 2), (1, 1, 1), (2, 1, 1), (0, 0, 1),
            (1, 0, 1), (0, 1, 2), (2, 1, 2), (2, 2, 2)]
    good3, msg3 = verify_cap(3, cap9)
    print(f"  cap 9 in F_3^3: {good3}  ({msg3})")
    ok &= good3

    # A coordinate plane must be rejected as a cap: it is full of lines.
    plane = [(x, y, 0) for x in range(3) for y in range(3)]
    good5, msg5 = verify_cap(3, plane)
    print(f"  plane rejected: {not good5}  ({msg5})")
    ok &= not good5

    # A line is not a cap.
    line = [(0, 0, 0), (1, 0, 0), (2, 0, 0)]
    good4, msg4 = verify_cap(3, line)
    print(f"  line rejected: {not good4}  ({msg4})")
    ok &= not good4

    print("  SELF-TEST:", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
