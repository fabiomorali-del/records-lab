"""Busca EXATA de codigos F_q-lineares com raio de cobertura pequeno.

MECANISMO (o que ninguem fez em q=4 nas celulas com gap grande)
  Para C = ker(H), H de r x n sobre F_q (r = n-k), o raio de cobertura e'
    rho(C) = max_{s in F_q^r} min{ t : s = sum_{i<=t} a_i col_i, a_i in F_q* }
  (teorema classico de sindromes: d_H(x, C) = peso minimo de uma palavra com
  sindrome Hx). Como reusar uma coluna com multiplicadores a+b = c colapsa
  para uma so' coluna, um BFS no grafo de sindromes (vizinhos s -> s + a*col_i,
  a in F_q*) da' exatamente rho(C).
  Custo: q^r estados. Para K_4(8,3): r=5, 1024 estados, 24 transicoes.
  Para K_4(11,3): r=6, 4096 estados, 33 transicoes.

ALVOS (gap entre upper da tabela de Keri e esfera)
  K_4(8,3):  upper 96   k=3 -> 64 palavras   (esfera 37)
  K_4(11,3): upper 2048 k=5 -> 1024 palavras (esfera 842)
  K_4(10,4): upper 208  k=3 -> 64 palavras   (esfera 51; lower 62)
  K_4(11,4): upper 512  k=4 -> 256 palavras  (esfera 133; lower 152)
  K_3(8,3):  upper 27   (esfera 12) - linear k=2 = 9 < esfera, impossivel

VERIFICADOR: forca bruta pura sobre F_q^n, sem sindrome, sem numpy.
"""
import sys
import random
from itertools import product

# GF(4) via polinomios mod x^2+x+1, representados 0,1,2,3
MUL4 = [[0]*4 for _ in range(4)]
for a in range(4):
    for b in range(4):
        a1, a0 = a >> 1, a & 1
        b1, b0 = b >> 1, b & 1
        c2 = a1 & b1
        c1 = (a1 & b0) ^ (a0 & b1) ^ c2
        c0 = (a0 & b0) ^ c2
        MUL4[a][b] = (c1 << 1) | c0
MUL4 = tuple(tuple(r) for r in MUL4)


def syndrome_radius(H, r, n, q, mul):
    """BFS exato no grafo de sindromes. Retorna rho(C)."""
    NQ = q ** r
    # vizinhos: s -> s + a*col_i  (operacao componente a componente em F_q)
    # precomputa para cada coluna i e a in 1..q-1 o efeito
    # estado codificado como base q
    # para acelerar: para cada i, a: delta vetor de r digitos
    # soma em F_q: componente a componente modulo q (GF(q) aditivo = Z_q)
    deltas = []
    for i in range(n):
        for a in range(1, q):
            d = 0
            for t in range(r):
                d += ((mul[a][H[t][i]]) % q) * (q ** t)
            deltas.append((i, a, d))
    # BFS com aritmetica de digitos: soma mod q nao e' XOR p/ q=4 (Z4 != GF4!)
    # CORRECAO: F4 aditivo e' Z2 x Z2 => cada simbolo = par de bits, soma = XOR.
    # Vamos codificar os digitos de F_q com XOR quando q e' potencia de 2.
    return _bfs_xor(deltas, r, q)


def _bfs_xor(deltas, r, q):
    """BFS usando soma XOR nos digitos (valido para q=2^m com a representacao
    de MUL4: 0,1,2,3 <=> 00,01,10,11 e adicao = XOR)."""
    NQ = q ** r
    dist = bytearray([255]) * NQ
    dist[0] = 0
    frontier = [0]
    t = 0
    # precomputa deltas como vetores de r digitos (para XOR)
    dv = []
    ncols = len(deltas) // (q - 1)
    for i, a, d in deltas:
        dig = [(d >> (2 * k)) & 3 for k in range(r)]
        dv.append(dig)
    maxd = 0
    while frontier:
        nxt = []
        for s in frontier:
            sd = [(s >> (2 * k)) & 3 for k in range(r)]
            for dig in dv:
                y = 0
                for k in range(r):
                    y |= (sd[k] ^ dig[k]) << (2 * k)
                if dist[y] == 255:
                    dist[y] = t + 1
                    maxd = t + 1
                    nxt.append(y)
        frontier = nxt
        t += 1
    return 255 if any(x == 255 for x in dist) else maxd


def radius_fast(H, r, n, q, mul):
    """Versao vetorizada em numpy (para hill-climbing), mesma logica BFS."""
    import numpy as np
    NQ = q ** r
    dist = np.full(NQ, 255, dtype=np.int16)
    dist[0] = 0
    shapes = np.arange(NQ, dtype=np.int32)
    dig = np.stack([(shapes >> (2 * k)) & 3 for k in range(r)], axis=1)
    deltas = []
    for i in range(n):
        for a in range(1, q):
            d = np.zeros(r, dtype=np.int32)
            for t in range(r):
                d[t] = mul[a][H[t][i]] % q
            deltas.append(d)
    frontier = np.array([0], dtype=np.int32)
    t = 0
    while frontier.size:
        t += 1
        cand = []
        for d in deltas:
            cand.append(frontier ^ (d[0] * 1 + sum(int(d[k]) << (2 * k) for k in range(r))))
        # XOR de inteiros nao e' XOR componente a componente. fazer via digitos:
        # s + d (componente XOR) = soma de (digit^d) << 2k
        new = []
        for d in deltas:
            # monta deslocamento em inteiro a partir de digitos d
            shift = int(d[0]) | (int(d[1]) << 2) | (int(d[2]) << 4) | (int(d[3]) << 6) if r <= 4 else None
            pass
        break
    return None


# ---------------- nucleo com XOR em inteiros (digit packing base 4) ---------
def pack_digits(v, r):
    return sum((v[k] & 3) << (2 * k) for k in range(r))


def radius_packed(H, r, n, q):
    """BFS exato; H[t][i] em F_q (q=4); estado = 2r bits (2 bits por digito)."""
    NQ = 4 ** r
    # deltas: para cada coluna i e a in 1..3, digito = MUL4[a][H[t][i]]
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


def random_H(r, n, rng, q=4):
    return [[rng.randrange(q) for _ in range(n)] for _ in range(r)]


def hill(r, n, q, R, iters, seed=1):
    rng = random.Random(seed)
    best = None
    for restart in range(iters):
        H = random_H(r, n, rng)
        rho = radius_packed(H, r, n, q)
        improved = True
        while improved and rho > R:
            improved = False
            # tenta mexer uma entrada
            for _ in range(200):
                t, i = rng.randrange(r), rng.randrange(n)
                old = H[t][i]
                H[t][i] = rng.randrange(q)
                nd = radius_packed(H, r, n, q)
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


def linear_code_from_H(H, r, n, q=4):
    """C = ker(H): todas as palavras x em F_q^n com Hx = 0."""
    C = []
    for w in range(q ** n):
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


def verify_bruteforce(C, n, q, R):
    """forca bruta pura: marca as bolas de raio R em F_q^n."""
    NW = q ** n
    cov = bytearray(NW)
    for c in C:
        cw = 0
        for i in range(n):
            cw |= c[i] << (2 * i)
        cov[cw] = 1
        # todos os erros de peso <= R (representados como XOR nos digitos)
        # gera por combinacoes
        from itertools import combinations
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
    q = 4
    r = n - k
    iters = int(sys.argv[4]) if len(sys.argv) > 4 else 50
    print(f"=== F4-linear [n={n},k={k}] r={r} |C|={4**k} alvo rho<={R}")
    b = hill(r, n, q, R, iters)
    if best_ok := (b and b[0] <= R):
        pass
    if b and b[0] <= R:
        rho, H = b
        C = linear_code_from_H(H, r, n)
        print(f"  estrutura: |C|={len(C)}, rho(sindrome)={rho}")
        cov, ok = verify_bruteforce(C, n, q, R)
        print(f"  VERIFICACAO FORCA BRUTA: {cov}/{4**n} {'PASS' if ok else 'FAIL'}")
        if ok and len(C) < 10**9:
            path = f"/home/fabio/records-lab/results/lin4_n{n}_k{k}_R{R}.txt"
            with open(path, "w") as f:
                for row in H:
                    f.write("".join(map(str, row)) + "\n")
            print(f"  H escrito em {path}")
            print(f"  >>> K_4({n},{R}) <= {len(C)}")
