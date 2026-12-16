"""Busca de codigos F4-lineares com raio de cobertura pequeno (sindrome BFS).

MECANISMO
  Para C = ker(H), H de r x n sobre F4 (r = n-k), o raio de cobertura e'
    rho(C) = max_s min{ t : s = sum_{j<=t} a_j col_{i_j}, a_j in F4* }
  (teorema classico de sindromes: d_H(x,C) = peso minimo de palavra de sindrome
  Hx). BFS no grafo de sindromes (4^r estados, vizinhos s -> s XOR a*col_i) da'
  exatamente rho(C). Custo: 4^r estados.

ALVOS (espera-se bater o upper da tabela de Keri)
  K_4(8,3) : upper 96   k=3 -> 64 palavras  (esfera 37; ver provado por mim
             que dim 3 saiu rho=4 em amostra aleatoria -> teste com busca)
  K_4(11,3): upper 2048 k=5 -> 1024 palavras (esfera 842)
  K_4(10,4): upper 208  k=3 -> 64            (esfera 51)
  K_4(11,4): upper 512  k=4 -> 256           (esfera 133)
  K_3(8,3) : upper 27   k=2 -> 9  < esfera 12 -> impossivel por linear
  K_3(8,2) : upper 81   k=5 -> 243 > 81      (k=4 -> 81 = empata)

VERIFICADOR: forca bruta pura sobre F4^n (sem sindrome, sem numpy).
"""
import sys
import random
from itertools import combinations, product

# GF(4): 0,1,2,3 = 00,01,10,11; adicao = XOR; multiplicacao por x^2=x+1
MUL4 = [[0] * 4 for _ in range(4)]
for a in range(4):
    for b in range(4):
        a1, a0, b1, b0 = a >> 1, a & 1, b >> 1, b & 1
        c2 = a1 & b1
        c1 = (a1 & b0) ^ (a0 & b1) ^ c2
        c0 = (a0 & b0) ^ c2
        MUL4[a][b] = (c1 << 1) | c0
MUL4 = tuple(tuple(row) for row in MUL4)


def radius_packed(H, r, n):
    """BFS exato no grafo de sindromes (estado = 2r bits, XOR por digito)."""
    NQ = 4 ** r
    ds = []
    for i in range(n):
        for a in range(1, 4):
            d = 0
            for t in range(r):
                d |= MUL4[a][H[t][i]] << (2 * t)
            ds.append(d)
    ds = list(set(ds))
    dist = bytearray([255]) * NQ
    dist[0] = 0
    frontier = [0]
    t = 0
    maxd = 0
    while frontier:
        nxt = []
        for s in frontier:
            for d in ds:
                y = s ^ d
                if dist[y] == 255:
                    dist[y] = t + 1
                    maxd = t + 1
                    nxt.append(y)
        frontier = nxt
        t += 1
        if t > 60:
            break
    if any(x == 255 for x in dist):
        return 255
    return maxd


def random_H(r, n, rng):
    return [[rng.randrange(4) for _ in range(n)] for _ in range(r)]


def hill(r, n, R, iters, seed=20261216):
    """Hill-climbing por entrada de H, com reinicios aleatorios."""
    rng = random.Random(seed)
    best = None
    for restart in range(iters):
        H = random_H(r, n, rng)
        rho = radius_packed(H, r, n)
        improved = True
        while improved and rho > R:
            improved = False
            for _ in range(120):
                t, i = rng.randrange(r), rng.randrange(n)
                old = H[t][i]
                H[t][i] = rng.randrange(4)
                if H[t][i] == old:
                    continue
                nd = radius_packed(H, r, n)
                if nd < rho:
                    rho = nd
                    improved = True
                else:
                    H[t][i] = old
                if rho <= R:
                    break
        if best is None or rho < best[0]:
            best = (rho, [row[:] for row in H])
            print(f"  restart {restart}: rho={rho}", flush=True)
        if rho <= R:
            return best
    return best


def linear_code_from_H(H, r, n):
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
    NW = 4 ** n
    cov = bytearray(NW)
    for c in C:
        cw = 0
        for i in range(n):
            cw |= c[i] << (2 * i)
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
    r = n - k
    iters = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    print(f"=== F4-linear [n={n},k={k}]: r={r} |C|={4**k} alvo rho<={R}", flush=True)
    b = hill(r, n, R, iters)
    if b is None:
        sys.exit(1)
    rho, H = b
    print(f"  melhor rho={rho}  (|C|={4**k})")
    if rho <= R:
        C = linear_code_from_H(H, r, n)
        cov, ok = verify_bruteforce(C, n, R)
        print(f"  |C|={len(C)}  VERIFICA FORCA BRUTA: {cov}/{4**n} {'PASS' if ok else 'FAIL'}")
        if ok:
            path = f"/home/fabio/records-lab/results/lin4_n{n}_k{k}_R{R}.txt"
            with open(path, "w") as f:
                for row in H:
                    f.write("".join(map(str, row)) + "\n")
            print(f"  H escrito {path}")
            print(f"  >>> K_4({n},{R}) <= {len(C)}")
    else:
        print(f"  NEGATIVO: rho={rho} > {R}")
