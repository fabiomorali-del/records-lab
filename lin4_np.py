"""Busca vetorizada (numpy) de codigos F4-lineares: rho por BFS de sindromes.

MECANISMO (chave)
  C = ker(H), H de r x n sobre F4. d_H(x,C) = peso minimo de palavra de sindrome
  Hx. Logo rho(C) = eccentricidade da origem no grafo de Cayley de F4^r gerado
  pelas colunas de H (com multiplicadores de F4*).
  F4 aditivo = Z2 x Z2, entao cada digito = 2 bits e a SOMA = XOR bit a bit.
  => o grafo e' o Cayley de (Z2)^(2r) com geradores S = {a*col_i}.
  BFS vetorizado com numpy: frontier XOR deltas de uma vez.

ALVOS REAIS (tabela de Keri 4-5_tables.pdf, lida agora)
  K_4(10,4): lower 62 (m, Haas 2009) | upper 208 (o, Ostergard 1999) | esfera 51
             -> linear [10,3]=64 palavras: 62 <= 64 <= 208. Se rho<=4, cai p/ 64.
  K_4(11,4): lower 152 (y) | upper 512 (v) | esfera 133
             -> linear [11,4]=256: se rho<=4, cai p/ 256.
  K_4(8,3) : lower 44 (m) | upper 96 (m) | esfera 37
             -> linear [8,3]=64: se rho<=3, cai p/ 64.
  K_4(11,3): lower 849 (y) | upper 2048 (y) | esfera 842
             -> linear [11,5]=1024: se rho<=3, cai p/ 1024.
  K_4(9,3) : lower 110 (m) | upper 256 (m) | esfera 101
             -> linear [9,4]=256 empata; [9,3]=64 < 110 impossivel.

VERIFICADOR: forca bruta pura em Python (sem numpy, sem sindrome) no final.
"""
import sys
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


def deltas_of(H, r, n):
    ds = set()
    for i in range(n):
        for a in range(1, 4):
            d = 0
            for t in range(r):
                d |= MUL4[a][H[t][i]] << (2 * t)
            ds.add(d)
    return np.array(sorted(ds), dtype=np.int64)


def rho_np(H, r, n):
    """BFS vetorizado. Retorna (rho, histograma de distancias)."""
    NQ = 4 ** r
    ds = deltas_of(H, r, n)
    dist = np.full(NQ, -1, dtype=np.int8)
    dist[0] = 0
    frontier = np.array([0], dtype=np.int64)
    d = 0
    while frontier.size:
        cand = (frontier[:, None] ^ ds[None, :]).ravel()
        cand = cand[dist[cand] < 0]
        if cand.size == 0:
            break
        cand = np.unique(cand)
        d += 1
        dist[cand] = d
        frontier = cand
        if d > 40:
            break
    if (dist < 0).any():
        return 255, None
    return int(d), np.bincount(dist.astype(np.int64))


def score(H, r, n):
    """objetivo lexicografico: rho, depois massa nas distancias altas."""
    rho, hist = rho_np(H, r, n)
    if hist is None:
        return (255, 0)
    # penaliza cauda: quantos sindromes na distancia maxima
    tail = int(hist[rho]) if rho < len(hist) else 0
    return (rho, tail)


def hill(r, n, R, restarts, seed=20261216, verbose=True):
    rng = random.Random(seed)
    best = None
    for k in range(restarts):
        H = [[rng.randrange(4) for _ in range(n)] for _ in range(r)]
        cur = score(H, r, n)
        improved = True
        while improved and cur[0] > R:
            improved = False
            order = [(t, i) for t in range(r) for i in range(n)]
            rng.shuffle(order)
            for (t, i) in order:
                old = H[t][i]
                for v in range(4):
                    if v == old:
                        continue
                    H[t][i] = v
                    s = score(H, r, n)
                    if s < cur:
                        cur = s
                        improved = True
                        break
                    H[t][i] = old
                if cur[0] <= R:
                    break
        if best is None or cur < best[0]:
            best = (cur, [row[:] for row in H])
            if verbose:
                print(f"  restart {k}: rho={cur[0]} cauda={cur[1]}", flush=True)
        if cur[0] <= R:
            break
    return best


def code_from_H(H, r, n):
    C = []
    for w in range(4 ** n):
        x = [(w >> (2 * i)) & 3 for i in range(n)]
        if all(
            _sum4([MUL4[H[t][i]][x[i]] for i in range(n)]) == 0
            for t in range(r)
        ):
            C.append(x)
    return C


def _sum4(vals):
    s = 0
    for v in vals:
        s ^= v
    return s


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
    restarts = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    r = n - k
    print(f"=== F4-linear [n={n},k={k}] r={r} |C|={4**k} alvo rho<={R}", flush=True)
    b = hill(r, n, R, restarts)
    if b is None:
        sys.exit(1)
    (rho, tail), H = b
    print(f"  melhor: rho={rho} (|C|={4**k})")
    if rho <= R:
        C = code_from_H(H, r, n)
        cov, ok = verify_bruteforce(C, n, R)
        print(f"  |C|={len(C)}  FORCA BRUTA: {cov}/{4**n} {'PASS' if ok else 'FAIL'}")
        if ok:
            p = f"/home/fabio/records-lab/results/lin4_n{n}_k{k}_R{R}.txt"
            with open(p, "w") as f:
                for row in H:
                    f.write("".join(map(str, row)) + "\n")
            print(f"  H -> {p}\n  >>> K_4({n},{R}) <= {len(C)}")
    else:
        print(f"  NEGATIVO: rho={rho} > {R}")
