"""Cap sets em F_3^n por busca estocastica. Verificacao exata e barata: O(|S|^2).
Objetivo: validar o pipeline contra optimos conhecidos (n=3,4,5,6) e tentar n=7 (recorde 236).
"""
import itertools, random, sys, time
from functools import lru_cache

def points(n):
    return list(itertools.product(range(3), repeat=n))

def norm(p):
    # representante canonico de {p, -p} para deduplicar pares
    return p if p <= tuple((-x) % 3 for x in p) else tuple((-x) % 3 for x in p)

def is_cap(S, n):
    """S e cap se nenhuma reta tem 3 pontos de S. Reta = {a,b,-(a+b)}."""
    S = list(S)
    st = set(S)
    for i in range(len(S)):
        for j in range(i + 1, len(S)):
            a, b = S[i], S[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            if c in st:
                return False
    return True

def violates(S_set, p, n):
    """Adicionar p viola? Existe a,b em S com a+b+p = 0."""
    Sl = list(S_set)
    for i in range(len(Sl)):
        for j in range(i + 1, len(Sl)):
            a, b = Sl[i], Sl[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            if c == p:
                return True
    return False

def greedy(n, rng, pts):
    order = pts[:]
    rng.shuffle(order)
    S = []
    Sset = set()
    for p in order:
        if not violates(Sset, p, n):
            S.append(p); Sset.add(p)
    return S

def local_search(n, pts, rng, seconds=60, kick=3):
    best = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        S = greedy(n, rng, pts)
        improved = True
        while improved and time.time() - t0 < seconds:
            improved = False
            for _ in range(3):
                if len(S) <= kick:
                    break
                S2 = S[:]
                rng.shuffle(S2)
                keep = S2[:-kick]
                Sset = set(keep)
                rest = [p for p in pts if p not in Sset]
                rng.shuffle(rest)
                for p in rest:
                    if not violates(Sset, p, n):
                        keep.append(p); Sset.add(p)
                if len(keep) > len(S) and is_cap(keep, n):
                    S = keep; improved = True
        if len(S) > len(best) and is_cap(S, n):
            best = S
    return best

if __name__ == "__main__":
    rng = random.Random(20261212)
    known = {3: 9, 4: 20, 5: 45, 6: 112}
    print(f"{'n':>2} {'pontos':>7} {'melhor':>7} {'conhecido':>10} {'seg':>5}")
    for n in [3, 4, 5, 6]:
        pts = points(n)
        secs = 8 if n <= 5 else 45
        best = local_search(n, pts, rng, seconds=secs)
        assert is_cap(best, n), "BUG: resultado nao e cap"
        print(f"{n:>2} {len(pts):>7} {len(best):>7} {known[n]:>10} {secs:>5}")
    sys.stdout.flush()
