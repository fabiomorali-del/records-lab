"""BUSCA DE PREDITOR MELHOR QUE A^2 -- o que no ARRANJO prediz, alem da contagem?

L85 estabeleceu: A^2 (contagem de caminhos de 2 passos) da' AUC 0,6438 contra
propagacao medida, e o ganho NAO e' proxy de conexao direta (estrato A^1=0: 0,6033).

Pergunta agora: A^2 conta caminhos, mas trata todos igual. O que no ARRANJO
importa? Variantes a testar, todas SEM ajustar parametros (a regra do paper
e' preditor livre de parametros):

  P0  A^2 puro                       (baseline, L85)
  P1  A^2 ponderado por grau do intermediario  (1/deg(k)) -- caminho por hub vale menos
  P2  A^2 com peso por forca sinaptica         (contagem de sinapses, nao binario)
  P3  min(A^2[i][j], A^2[j][i])      (reciprocidade do caminho)
  P4  A^2 normalizado por (deg_i * deg_j)  -- chance de colisao
  P5  caminho mais curto (BFS) binario -- 2 passos vs 3+
  P6  A^3 (3 passos) -- mais alcance, mais ruido?
  P7  difusao (I + A)^2 -- caminhos de 1 E 2 passos juntos

Todas com o mesmo gabarito. Reporto todas -- inclusive as que perdem.
"""
import csv
import io
import json
import math
from collections import deque
from pathlib import Path

import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")


def carga():
    with h5py.File(DATA / "funatlas.h5", "r") as f:
        ids = [x.decode() if isinstance(x, bytes) else str(x)
               for x in f["neuron_ids"][:]]
        dff = f["wt/dFF"][:]
        q = f["wt/q"][:]
        occ = f["wt/occ1"][:]
    N = len(ids)
    idx = {n: i for i, n in enumerate(ids)}
    W = [[0.0] * N for _ in range(N)]     # pesos (contagem de sinapses)
    Ab = [[0] * N for _ in range(N)]      # binario
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        i, j = idx.get(s), idx.get(t)
        if i is None or j is None:
            continue
        try:
            w = float((row.get("Weight") or "1").strip() or 1)
        except ValueError:
            w = 1.0
        Ab[i][j] = 1
        W[i][j] += w
    return ids, dff, q, occ, Ab, W, N


def mm(A, B, N):
    out = [[0.0] * N for _ in range(N)]
    for i in range(N):
        Ai = A[i]
        oi = out[i]
        for k in range(N):
            a = Ai[k]
            if a:
                Bk = B[k]
                for j in range(N):
                    if Bk[j]:
                        oi[j] += a * Bk[j]
    return out


def auc(scores, labels):
    pares = sorted(zip(scores, labels))
    n = len(pares)
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and pares[j + 1][0] == pares[i][0]:
            j += 1
        r = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[k] = r
        i = j + 1
    n1 = sum(1 for _, l in pares if l == 1)
    n0 = n - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    sp = sum(ranks[k] for k in range(n) if pares[k][1] == 1)
    return (sp - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def bfs_dist(Ab, N):
    """distancias de caminho minimo (dirigido) de cada i."""
    D = [[99] * N for _ in range(N)]
    for s in range(N):
        D[s][s] = 0
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for v in range(N):
                if Ab[u][v] and D[s][v] > D[s][u] + 1:
                    D[s][v] = D[s][u] + 1
                    dq.append(v)
    return D


def main():
    ids, dff, q, occ, Ab, W, N = carga()
    print(f"carregado: {N} neuronios")

    deg = [sum(Ab[i]) for i in range(N)]
    deg_in = [sum(Ab[i][j] for i in range(N)) for j in range(N)]

    print("calculando preditores...")
    A2 = mm(Ab, Ab, N)
    A3 = mm(A2, Ab, N)
    W2 = mm(W, W, N)
    # P7: (I+A)^2 = I + 2A + A^2
    IA = [[Ab[i][j] + (1 if i == j else 0) for j in range(N)] for i in range(N)]
    IA2 = mm(IA, IA, N)
    # P1: ponderar por inverso do grau do intermediario
    Abw = [[Ab[i][k] / max(deg[k], 1) for k in range(N)] for i in range(N)]
    A2w = mm(Abw, Ab, N)
    # P5: distancias
    D = bfs_dist(Ab, N)

    # pontos
    pts = []
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0:
                continue
            y = 1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0
            pts.append((i, j, y))
    print(f"pontos: {len(pts):,}  positivos: {sum(p[2] for p in pts):,}")

    def score(fn):
        return [fn(i, j) for i, j, _ in pts]

    y = [p[2] for p in pts]
    preds = [
        ("P0  A^2 (baseline L85)", lambda i, j: A2[i][j]),
        ("P1  A^2 / grau do intermediario", lambda i, j: A2w[i][j]),
        ("P2  A^2 ponderado por sinapses", lambda i, j: W2[i][j]),
        ("P3  min(A^2[i][j], A^2[j][i])", lambda i, j: min(A2[i][j], A2[j][i])),
        ("P4  A^2 / (grau_i * grau_j)", lambda i, j: A2[i][j] / max(deg[i] * deg[j], 1)),
        ("P5  -distancia BFS", lambda i, j: -D[i][j]),
        ("P6  A^3 (3 passos)", lambda i, j: A3[i][j]),
        ("P7  (I+A)^2 difusao 1+2", lambda i, j: IA2[i][j]),
        ("P8  A^2 - A^3 (curto menos longo)", lambda i, j: A2[i][j] - A3[i][j]),
    ]

    print("\n" + "=" * 78)
    print(f"{'preditor':<38} {'AUC':>8}  {'delta vs P0':>12}")
    print("=" * 78)
    base = None
    res = {}
    for nome, fn in preds:
        a = auc(score(fn), y)
        res[nome] = a
        if base is None:
            base = a
            d = "  --"
        else:
            d = f"{a-base:+.4f}"
        print(f"{nome:<38} {a:>8.4f}  {d:>12}")
    print("=" * 78)

    melhor = max(res.items(), key=lambda kv: kv[1])
    print(f"\nMELHOR: {melhor[0]}  AUC={melhor[1]:.4f}")

    # o ganho de cada um sobrevive no estrato SEM conexao direta?
    print("\n" + "=" * 78)
    print("ESTRATO A^1=0 (sem sinapse direta) -- o ganho sobrevive?")
    print("=" * 78)
    estr = [(i, j, yy) for i, j, yy in pts if Ab[i][j] == 0]
    ye = [p[2] for p in estr]
    print(f"n = {len(estr):,}  positivos = {sum(ye):,}\n")
    print(f"{'preditor':<38} {'AUC':>8}")
    print("-" * 48)
    escores = {}
    for nome, fn in preds:
        a = auc([fn(i, j) for i, j, _ in estr], ye)
        escores[nome] = a
        print(f"{nome:<38} {a:>8.4f}")

    Path("results/preditores_busca.json").write_text(
        json.dumps({"todos": res, "estrato_a1_0": escores}, indent=2))
    print("\nsalvo em results/preditores_busca.json")


if __name__ == "__main__":
    main()
