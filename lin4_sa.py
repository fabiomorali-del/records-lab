"""Recozimento simulado sobre PONTOS PROJETIVOS para codigos F4-lineares.

POR QUE PROJETIVO
  Para C = ker(H), o raio de cobertura depende das colunas de H apenas a menos
  de multiplicacao por F4* (escalar uma coluna nao muda {a*col : a in F4*}).
  Logo H <=> multiconjunto de n pontos de PG(r-1,4). Reduz o espaco de 4^(rn)
  para ((4^r-1)/3)^n e remove degenerescencia (3 copias de cada coluna).

OBJETIVO (melhor que "contar nao-cobertos")
  F(H) = sum_{s} (1 + alpha)^dist(s), alpha>0 pequeno. Minimizar F forca a
  cauda inteira a descer, nao so' o maximo -- evita platos onde rho=5 mas ha
  milhares de sindromes em 5 e outros em 3.

VERIFICADOR: forca bruta pura (sem sindrome) sobre F4^n no final.
"""
import sys
import math
import random
import numpy as np

MUL4 = [[0] * 4 for _ in range(4)]
for a in range(4):
    for b in range(4):
        a1, a0, b1, b0 = a >> 1, a & 1, b >> 1, b & 1
        c2 = a1 & b1
        c1 = (a1 & b0) ^ (a0 & b1) ^ c2
        c0 = (a0 & b0) ^ c2
        MUL4[a][b] = (c1 << 1) | c0
MUL4 = tuple(tuple(row) for row in MUL4)


def proj_points(r):
    """representantes de PG(r-1,4): vetores nao nulos a menos de F4*."""
    reps = []
    seen = set()
    for v in range(1, 4 ** r):
        # normaliza: primeiro digito nao nulo vira 1
        digs = [(v >> (2 * t)) & 3 for t in range(r)]
        first = next(t for t in range(r) if digs[t] != 0)
        inv = {1: 1, 2: 3, 3: 2}[digs[first]]
        canon = tuple(MUL4[inv][d] for d in digs)
        if canon not in seen:
            seen.add(canon)
            reps.append(sum(canon[t] << (2 * t) for t in range(r)))
    return reps


def dist_hist(cols, r, maxd=45):
    """BFS vetorizado no Cayley de (Z2)^(2r). Retorna (rho, hist)."""
    NQ = 4 ** r
    ds = set()
    for c in cols:
        cd = [(c >> (2 * t)) & 3 for t in range(r)]
        for a in range(1, 4):
            d = 0
            for t in range(r):
                d |= MUL4[a][cd[t]] << (2 * t)
            ds.add(d)
    ds = np.array(sorted(ds), dtype=np.int64)
    dist = np.full(NQ, -1, dtype=np.int8)
    dist[0] = 0
    frontier = np.array([0], dtype=np.int64)
    d = 0
    while frontier.size and d <= maxd:
        cand = (frontier[:, None] ^ ds[None, :]).ravel()
        cand = cand[dist[cand] < 0]
        if cand.size == 0:
            break
        cand = np.unique(cand)
        d += 1
        dist[cand] = d
        frontier = cand
    if (dist < 0).any():
        return 255, None
    return int(d), np.bincount(dist.astype(np.int64))


def objective(cols, r, alpha=0.02):
    rho, hist = dist_hist(cols, r)
    if hist is None:
        return 1e18, 255
    # F = sum_s (1+alpha)^dist(s)
    F = float(np.sum(hist * np.power(1.0 + alpha, np.arange(len(hist)))))
    return F, rho


def anneal(r, n, R, secs, seed=20261216, alpha=0.02):
    rng = random.Random(seed)
    reps = proj_points(r)
    cols = [rng.choice(reps) for _ in range(n)]
    F, rho = objective(cols, r, alpha)
    best = (F, rho, cols[:])
    import time
    t0 = time.time()
    it = 0
    T0, T1 = 2.0, 0.01
    while time.time() - t0 < secs:
        it += 1
        frac = (time.time() - t0) / secs
        T = T0 * (T1 / T0) ** frac
        i = rng.randrange(n)
        old = cols[i]
        cols[i] = rng.choice(reps)
        F2, rho2 = objective(cols, r, alpha)
        dF = F2 - F
        if dF <= 0 or rng.random() < math.exp(-dF / (T * max(1.0, F) * 1e-3)):
            F, rho = F2, rho2
            if (F, rho) < (best[0], best[1]):
                best = (F, rho, cols[:])
                if rho <= R:
                    print(f"  *** it={it} rho={rho} F={F:.3f} ***", flush=True)
                    return best
        else:
            cols[i] = old
        if it % 200 == 0:
            print(f"  it={it} T={T:.3f} F={F:.3f} rho={rho} best_rho={best[1]}", flush=True)
    return best


def H_from_cols(cols, r):
    H = [[0] * len(cols) for _ in range(r)]
    for i, c in enumerate(cols):
        for t in range(r):
            H[t][i] = (c >> (2 * t)) & 3
    return H


def code_from_H(H, r, n):
    C = []
    for w in range(4 ** n):
        x = [(w >> (2 * i)) & 3 for i in range(n)]
        ok = True
        for t in range(r):
            s = 0
            for i in range(n):
                s ^= MUL4[H[t][i]][x[i]]
            if s != 0:
                ok = False
                break
        if ok:
            C.append(x)
    return C


def verify_bruteforce(C, n, R):
    from itertools import combinations, product
    NW = 4 ** n
    cov = bytearray(NW)
    for c in C:
        cw = sum(c[i] << (2 * i) for i in range(n))
        cov[cw] = 1
        for t in range(1, R + 1):
            for supp in combinations(range(n), t):
                for vals in product(range(1, 4), repeat=t):
                    e = 0
                    for i, v in zip(supp, vals):
                        e |= v << (2 * i)
                    cov[cw ^ e] = 1
    return sum(cov), all(cov)


if __name__ == "__main__":
    n = int(sys.argv[1]); k = int(sys.argv[2]); R = int(sys.argv[3])
    secs = float(sys.argv[4]) if len(sys.argv) > 4 else 120.0
    r = n - k
    print(f"=== F4-linear [n={n},k={k}] r={r} |C|={4**k} alvo rho<={R} ({secs:.0f}s)", flush=True)
    F, rho, cols = anneal(r, n, R, secs)
    print(f"  melhor: rho={rho} F={F:.4f}")
    if rho <= R:
        H = H_from_cols(cols, r)
        C = code_from_H(H, r, n)
        cov, ok = verify_bruteforce(C, n, R)
        print(f"  |C|={len(C)} FORCA BRUTA {cov}/{4**n} {'PASS' if ok else 'FAIL'}")
        if ok:
            p = f"/home/fabio/records-lab/results/lin4_n{n}_k{k}_R{R}.txt"
            with open(p, "w") as f:
                for row in H:
                    f.write("".join(map(str, row)) + "\n")
            print(f"  H -> {p}\n  >>> K_4({n},{R}) <= {len(C)}")
    else:
        print(f"  NEGATIVO: rho={rho} > {R}")
