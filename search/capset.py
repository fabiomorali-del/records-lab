"""Cap-set search in F_3^n.

Heuristic only: a local search with clause weighting (NuMVC-style) over the
set of collinear triples.  Every reported candidate is re-checked by
verifiers.verify_cap, which shares no code with this file.
"""

import itertools
import random
import time


def build(n):
    pts = list(itertools.product(range(3), repeat=n))
    idx = {p: i for i, p in enumerate(pts)}
    N = len(pts)
    triples = []
    for i in range(N):
        a = pts[i]
        for j in range(i + 1, N):
            b = pts[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            k = idx[c]
            if k > j:
                triples.append((i, j, k))
    return pts, triples


def search(n, seconds=60.0, seed=0, target=None, verbose=False):
    pts, triples = build(n)
    N = len(pts)
    inc = [[] for _ in range(N)]
    for ti, (i, j, k) in enumerate(triples):
        inc[i].append(ti)
        inc[j].append(ti)
        inc[k].append(ti)

    rng = random.Random(seed)
    inS = [False] * N
    size = 0
    w = [1] * len(triples)

    def add_ok(p):
        for ti in inc[p]:
            i, j, k = triples[ti]
            o = (i, j, k)
            if all(inS[x] for x in o if x != p):
                return False
        return True

    order = list(range(N))
    rng.shuffle(order)
    for p in order:
        if add_ok(p):
            inS[p] = True
            size += 1

    best = size
    best_S = inS[:]
    t0 = time.time()
    it = 0
    while time.time() - t0 < seconds:
        it += 1
        viol = [ti for ti, (i, j, k) in enumerate(triples) if inS[i] and inS[j] and inS[k]]
        if not viol:
            if size > best:
                best = size
                best_S = inS[:]
                if verbose:
                    print(f"    size {best} at t+{time.time()-t0:.0f}s", flush=True)
                if target is not None and best >= target:
                    break
            outside = [x for x in range(N) if not inS[x]]
            if not outside:
                break
            rng.shuffle(outside)
            inS[outside[0]] = True
            size += 1
            continue
        mw = max(w[t] for t in viol)
        t_sel = rng.choice([t for t in viol if w[t] == mw])
        w[t_sel] += 1
        i, j, k = triples[t_sel]
        bp, bs = None, -1.0
        for p in (i, j, k):
            sc = 1.0 + rng.random() * 0.9
            for t2 in inc[p]:
                a, b, c = triples[t2]
                if inS[a] and inS[b] and inS[c]:
                    sc += 1
            if sc > bs:
                bs, bp = sc, p
        inS[bp] = False
        size -= 1

    S = [pts[i] for i in range(N) if best_S[i]]
    return best, S, it
