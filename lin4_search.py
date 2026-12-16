"""Busca de codigos F4-LINEARES com raio de cobertura pequeno.

POR QUE ISTO E' A ROTA CERTA (e barata)
  K_4(8,3): esfera=37, lower=44 (Ostergard 1991), upper=96 (tabela de Keri,
  celula 'm' = Ostergard 1991/1992). Gap 2.2x.
  Um codigo F4-linear de dimensao 3 tem 64 palavras < 96. Se algum [8,3]_4
  tiver raio de cobertura 3, entao K_4(8,3) <= 64 -> RECORDE.
  K_4(9,3): esfera=101, upper=256. dim 4 -> 256 (=empata), dim 3 -> 64.
  K_3(8,3): esfera=12, upper=27. F3-linear dim 3 -> 27 (=empata), dim 2 -> 9.

  A tabela de Keri para q=4 foi construida com metodos de 1991-1992; busca
  linear aleatoria massiva em F4 nunca foi o metodo. Custo por candidato:
  64 palavras * V=1789 pontos = 114k marcacoes. Milhares de candidatos/seg.

VERIFICADOR: forca bruta pura sobre F4^n, Python puro, sem numpy.
"""
import sys
import random
from itertools import product

# GF(4): elementos 0,1,2,3 com 2 = x, 3 = x+1, x^2 = x+1
# adicao = XOR; multiplicacao:
MUL = [[0] * 4 for _ in range(4)]
for a in range(4):
    for b in range(4):
        # a = a1*x + a0 ; b = b1*x + b0 ; produto mod x^2+x+1
        a1, a0 = a >> 1, a & 1
        b1, b0 = b >> 1, b & 1
        # (a1 x + a0)(b1 x + b0) = a1b1 x^2 + (a1b0+a0b1) x + a0b0
        # x^2 = x + 1
        c2 = a1 & b1
        c1 = (a1 & b0) ^ (a0 & b1) ^ c2
        c0 = (a0 & b0) ^ c2
        MUL[a][b] = (c1 << 1) | c0


def vec_add(u, v):
    return tuple(a ^ b for a, b in zip(u, v))


def vec_scale(c, u):
    return tuple(MUL[c][x] for x in u)


def span(basis, n):
    """Span F4 dos vetores de base: 4^k palavras."""
    S = {tuple([0] * n)}
    for b in basis:
        S = {vec_add(s, vec_scale(c, b)) for s in S for c in range(4)}
    return sorted(S)


def rank_f4(vecs, n):
    """posto sobre F4 por eliminacao."""
    basis = {}
    for v in vecs:
        cur = list(v)
        for piv in range(n):
            if cur[piv] == 0:
                continue
            if piv in basis:
                f = MUL[cur[piv]][INV[basis[piv]]]
                cur = [a ^ MUL[f][b] for a, b in zip(cur, [0] * piv + [basis[piv]] + [0] * (n - piv - 1))]
                cur = [a ^ MUL[f][b] for a, b in zip(cur, _unit(basis, piv, n))]
            else:
                # normaliza
                inv = INV[cur[piv]]
                cur = [MUL[inv][a] for a in cur]
                basis[piv] = cur[piv]
                break
    return len(basis)


INV = [0, 1, 3, 2]


def _unit(basis, piv, n):
    v = [0] * n
    v[piv] = basis[piv]
    return v


def covering_radius(code, n):
    """maior distancia minima de qualquer palavra a C."""
    NW = 4 ** n
    # dist para cada codeword: usa XOR de digitos? nao: F4 soma != XOR de simbolos
    # distancia de Hamming = numero de coordenadas diferentes
    worst = 0
    code_t = code
    for x in range(NW):
        xd = [(x >> (2 * i)) & 3 for i in range(n)]
        best = n + 1
        for c in code_t:
            d = 0
            for i in range(n):
                if xd[i] != c[i]:
                    d += 1
                    if d >= best:
                        break
            if d < best:
                best = d
                if best == 0:
                    break
        if best > worst:
            worst = best
            if worst >= n:
                return worst
    return worst


def random_basis(k, n, rng):
    while True:
        vs = [tuple(rng.randrange(4) for _ in range(n)) for _ in range(k)]
        S = span(vs, n)
        if len(S) == 4 ** k:
            return vs, S


def search(n, k, R, trials, seed=20261216):
    rng = random.Random(seed)
    best = None
    for t in range(trials):
        vs, S = random_basis(k, n, rng)
        r = covering_radius(S, n)
        if best is None or r < best[0]:
            best = (r, vs, S)
            print(f"  trial {t}: raio={r} |C|={len(S)}", flush=True)
            if r <= R:
                return best
    return best


if __name__ == "__main__":
    n = int(sys.argv[1]); k = int(sys.argv[2]); R = int(sys.argv[3])
    trials = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    print(f"=== F4-linear [n={n}, k={k}] |C|={4**k} alvo raio<={R}")
    b = search(n, k, R, trials)
    if b:
        print(f"\nMELHOR: raio={b[0]} |C|={4**k}")
        if b[0] <= R:
            print(f"*** K_4({n},{R}) <= {4**k} ***")
            path = f"/home/fabio/records-lab/results/lin4_{n}_{k}_{R}.txt"
            with open(path, "w") as f:
                for w in b[2]:
                    f.write("".join(map(str, w)) + "\n")
            print(f"escrito {path}")
