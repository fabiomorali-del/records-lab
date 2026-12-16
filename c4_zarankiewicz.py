"""O BRIDGE: o conectoma e' proximo de um grafo EXTREMAL de Zarankiewicz (C4-livre)?

A pergunta 2 da comissao IAS: "que correlacao invariante gera z=+92 em A^2==0?"

RESPOSTA EXATA: o numero de pares de caminhos de 2 passos DISTINTOS entre o mesmo
par (i,j) e'

    sum_{i,j} C(A^2_ij, 2)  =  numero de submatrizes 2x2 de 1s em A (ciclos C4)

porque A e' binaria, cada intermediario k da' no maximo UM caminho i->k->j.

E "sem 2x2 de 1s" e' EXATAMENTE a condicao de Zarankiewicz z(n;2) / cap set que
eu ja' ataquei nas L78/L79. As duas linhas de pesquisa se encontram.

HIPOTESE: o conectoma do C. elegans tem MENOS C4's que grafos aleatorios de mesmo
grau, ou seja, e' mais proximo de um grafo EXTREMAL C4-livre.

Se verdade, isso explica o z=+92: grafos quase-C4-livres tem caminhos de 2 passos
que NAO se empilham no mesmo par -- cada par recebe no maximo ~1 caminho, e a
maioria recebe 0. E' redundancia baixa por design.

MEDICOES:
  1. numero de C4 (submatrizes 2x2 de 1s) real vs 12 reembaralhamentos
  2. distribuicao de A^2 (quantos pares tem 0,1,2,3+ caminhos) real vs nulo
  3. excesso de curtose de A^2
  4. entropia espectral da Laplaciana NORMALIZADA (a metrica que o advisor diz
     ser a melhor), real vs nulo
  5. raio espectral: a previsao do advisor (menor no real) vs o que eu medi
"""
import csv, io, json, math, random
from collections import defaultdict
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")


def carga():
    with h5py.File(DATA / "funatlas.h5", "r") as f:
        ids = [x.decode() if isinstance(x, bytes) else str(x)
               for x in f["neuron_ids"][:]]
        occ = f["wt/occ1"][:]
    N = len(ids)
    idx = {n: i for i, n in enumerate(ids)}
    E = set()
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        i, j = idx.get(s), idx.get(t)
        if i is None or j is None or i == j:
            continue
        E.add((i, j))
    return ids, E, N, occ


def mat(E, N):
    A = [[0] * N for _ in range(N)]
    for i, j in E:
        A[i][j] = 1
    return A


def A2_de(A, N):
    out = [[0] * N for _ in range(N)]
    for i in range(N):
        Ai = A[i]
        oi = out[i]
        for k in range(N):
            if Ai[k]:
                Ak = A[k]
                for j in range(N):
                    if Ak[j]:
                        oi[j] += 1
    return out


def conta_c4(A2, N):
    """sum_{i,j} C(A^2_ij, 2) = numero de submatrizes 2x2 de 1s."""
    t = 0
    for i in range(N):
        for j in range(N):
            v = A2[i][j]
            if v >= 2:
                t += v * (v - 1) // 2
    return t


def hist_A2(A2, N):
    h = defaultdict(int)
    for i in range(N):
        for j in range(N):
            if i == j:
                continue
            h[min(A2[i][j], 8)] += 1
    return h


def entropia_espectral(A, N):
    """L_sym normalizada = I - D^-1/2 M D^-1/2, M=(A+A^T)/2. Autovalores [0,2].
       Entropia de von Neumann de L_norm/trace."""
    M = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            if A[i][j] or A[j][i]:
                M[i][j] = 0.5
    d = [sum(M[i]) for i in range(N)]
    L = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            if i == j:
                L[i][j] = 1.0 if d[i] > 0 else 0.0
            elif M[i][j] and d[i] > 0 and d[j] > 0:
                L[i][j] = -M[i][j] / math.sqrt(d[i] * d[j])
    # Jacobi
    X = [row[:] for row in L]
    for _ in range(80):
        p, q, best = 0, 1, -1.0
        for i in range(N):
            for j in range(i + 1, N):
                if abs(X[i][j]) > best:
                    best = abs(X[i][j]); p, q = i, j
        if best < 1e-11:
            break
        app, aqq, apq = X[p][p], X[q][q], X[p][q]
        if abs(aqq - app) < 1e-16:
            th = math.pi / 4
        else:
            th = 0.5 * math.atan2(2 * apq, aqq - app)
        c, s = math.cos(th), math.sin(th)
        for k in range(N):
            akp, akq = X[k][p], X[k][q]
            X[k][p] = c * akp - s * akq
            X[k][q] = s * akp + c * akq
        for k in range(N):
            apk, aqk = X[p][k], X[q][k]
            X[p][k] = c * apk - s * aqk
            X[q][k] = s * apk + c * aqk
    ev = sorted(max(X[i][i], 0.0) for i in range(N))
    tot = sum(ev)
    if tot <= 0:
        return 0.0
    H = 0.0
    for x in ev:
        if x > 1e-12:
            p = x / tot
            H -= p * math.log(p)
    return H / math.log(N)


def perron(A, N, it=300):
    x = [1.0 / math.sqrt(N)] * N
    for _ in range(it):
        y = [0.0] * N
        for i in range(N):
            xi = x[i]
            if xi:
                Ai = A[i]
                for j in range(N):
                    if Ai[j]:
                        y[j] += xi
        nrm = math.sqrt(sum(v * v for v in y))
        if nrm < 1e-15:
            return 0.0
        x = [v / nrm for v in y]
    y = [0.0] * N
    for i in range(N):
        xi = x[i]
        Ai = A[i]
        for j in range(N):
            if Ai[j]:
                y[j] += xi
    return math.sqrt(sum(v * v for v in y))


def rewire(E, N, rng):
    L = list(E)
    S = set(E)
    for _ in range(10 * len(E)):
        (a1, b1), (a2, b2) = rng.sample(L, 2)
        if a1 == b2 or a2 == b1:
            continue
        if (a1, b2) in S or (a2, b1) in S:
            continue
        S.discard((a1, b1)); S.discard((a2, b2))
        S.add((a1, b2)); S.add((a2, b1))
        L.remove((a1, b1)); L.remove((a2, b2))
        L.append((a1, b2)); L.append((a2, b1))
    return S


def main():
    ids, E, N, occ = carga()
    A = mat(E, N)
    A2 = A2_de(A, N)
    print(f"300 neuronios, {len(E)} arestas dirigidas")

    c4 = conta_c4(A2, N)
    h = hist_A2(A2, N)
    H = entropia_espectral(A, N)
    rho = perron(A, N)
    print(f"\n=== REAL ===")
    print(f"  C4 (submatrizes 2x2 de 1s) : {c4:,}")
    print(f"  perron (raio espectral)    : {rho:.4f}")
    print(f"  entropia espectral norm.   : {H:.4f}")
    tot = sum(h.values())
    print(f"  distribuicao de A^2 ({tot:,} pares i!=j):")
    for k in sorted(h):
        lab = f"{k}" if k < 8 else "8+"
        print(f"    A^2={lab:<3} {h[k]:>8,}  {100*h[k]/tot:>6.2f}%")

    print("\n=== 12 REEMBARALHAMENTOS ===")
    print(f"{'#':>3} {'C4':>10} {'perron':>9} {'H_esp':>8}")
    rng = random.Random(777)
    c4s, Hs, Rs, a2zero = [], [], [], []
    for t in range(12):
        Er = rewire(E, N, rng)
        Ar = mat(Er, N)
        A2r = A2_de(Ar, N)
        c = conta_c4(A2r, N)
        hh = entropia_espectral(Ar, N)
        rr = perron(Ar, N)
        hr = hist_A2(A2r, N)
        c4s.append(c); Hs.append(hh); Rs.append(rr)
        a2zero.append(sum(1 for i in range(N) for j in range(N)
                          if i != j and A2r[i][j] == 0))
        print(f"{t+1:>3} {c:>10,} {rr:>9.4f} {hh:>8.4f}")

    def z(base, vals, nome, unidade=""):
        m = sum(vals) / len(vals)
        sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
        zz = (base - m) / sd if sd else 0.0
        print(f"  {nome:<28} real={base:>12,.1f}{unidade}  nulo={m:>12,.1f}+-{sd:>9,.1f}  z={zz:>+8.2f}")
        return zz

    print(f"\n=== Z-SCORES (real vs nulo de grau) ===")
    z_c4 = z(c4, c4s, "C4 (submatrizes 2x2 de 1s)")
    z_H = z(H, Hs, "entropia espectral")
    z_r = z(rho, Rs, "raio espectral (perron)")
    z_0 = z(sum(1 for i in range(N) for j in range(N) if i != j and A2[i][j] == 0),
            a2zero, "pares com A^2==0")

    print(f"\n=== VEREDITO ===")
    if z_c4 < -2:
        print(f"  O conectoma tem MENOS C4 que o nulo (z={z_c4:+.2f}).")
        print(f"  Ele e' MAIS PROXIMO de um grafo extremal C4-livre de Zarankiewicz")
        print(f"  do que grafos aleatorios de mesmo grau. Redundancia de 2 passos baixa.")
    elif z_c4 > 2:
        print(f"  O conectoma tem MAIS C4 que o nulo (z={z_c4:+.2f}) -- clustering alto.")
    else:
        print(f"  C4 nao difere do nulo (z={z_c4:+.2f}).")

    print(f"\n  Previsao do advisor IAS sobre o raio espectral: MENOR no real.")
    print(f"  Medido: {'MAIOR' if z_r > 0 else 'MENOR'} (z={z_r:+.2f}) -> previsao {'CONFIRMADA' if z_r<0 else 'FALSIFICADA'}")

    Path("results/c4_zarankiewicz.json").write_text(json.dumps({
        "real": {"c4": c4, "perron": rho, "H_esp": H, "hist": dict(h)},
        "nulo": {"c4_mean": sum(c4s)/len(c4s), "H_mean": sum(Hs)/len(Hs),
                 "perron_mean": sum(Rs)/len(Rs)},
        "z": {"c4": z_c4, "H": z_H, "perron": z_r, "a2zero": z_0}}, indent=2))


if __name__ == "__main__":
    main()
