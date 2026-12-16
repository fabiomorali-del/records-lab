"""CONTROLES DO PREDITOR DE 2 PASSOS -- o ganho de A^2 sobrevive a estratificacao?

Uma AUC maior pode significar apenas que A^2 e' um proxy de A^1 (pares
diretamente conectados tem A^2 > 0 quase sempre). O paper de 2026 afirma algo
mais forte: caminhos indiretos predizem ENTRE neuronios sem sinapse direta.

Testes aqui:
  T1  estrategia: dentro dos pares SEM conexao direta, A^2 ainda prediz?
  T2  A^2 adiciona informacao sobre A^1? (AUC de A^2 restrito a A^1=0)
  T3  quimico vs eletrico: qual via carrega o sinal?
  T4  saturacao: o ganho vem dos A^2 grandes ou e' monotono?
  T5  fracao de positivos por estrato (o gabarito e' enviesado?)
"""
import csv
import io
import json
import math
import random
from pathlib import Path

import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")


def carrega_gabarito():
    with h5py.File(DATA / "funatlas.h5", "r") as f:
        ids = [x.decode() if isinstance(x, bytes) else str(x)
               for x in f["neuron_ids"][:]]
        dff = f["wt/dFF"][:]
        q = f["wt/q"][:]
        occ = f["wt/occ1"][:]
    return ids, dff, q, occ


def carrega_arestas(ids):
    txt = Path("results/herm_full_edgelist.csv").read_text()
    idx = {n: i for i, n in enumerate(ids)}
    N = len(ids)
    quim = [[0] * N for _ in range(N)]
    elet = [[0] * N for _ in range(N)]
    for row in csv.DictReader(io.StringIO(txt)):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        tp = (row.get("Type") or "").strip().lower()
        i, j = idx.get(s), idx.get(t)
        if i is None or j is None:
            continue
        if "elec" in tp or "gap" in tp:
            elet[i][j] = elet[j][i] = 1
        else:
            quim[i][j] = 1
    return quim, elet


def matmul2(M, N):
    out = [[0] * N for _ in range(N)]
    for i in range(N):
        Mi = M[i]
        oi = out[i]
        for k in range(N):
            if Mi[k]:
                Mk = M[k]
                for j in range(N):
                    if Mk[j]:
                        oi[j] += 1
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


def main():
    ids, dff, q, occ = carrega_gabarito()
    N = len(ids)
    quim, elet = carrega_arestas(ids)
    A = [[1 if (quim[i][j] or elet[i][j]) else 0 for j in range(N)] for i in range(N)]
    A2 = matmul2(A, N)
    Q2 = matmul2(quim, N)
    E2 = matmul2(elet, N)

    # montar pontos
    pts = []
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0:
                continue
            y = 1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0
            pts.append({"y": y, "a1": A[i][j], "a2": A2[i][j],
                        "q2": Q2[i][j], "e2": E2[i][j]})
    print(f"pontos: {len(pts):,}   positivos: {sum(p['y'] for p in pts):,}")

    print("\n" + "=" * 72)
    print("T1/T2  DENTRO DOS PARES SEM CONEXAO DIRETA -- A^2 ainda prediz?")
    print("=" * 72)
    for cond, nome in [([p for p in pts if p["a1"] == 0], "A^1 = 0 (sem sinapse direta)"),
                       ([p for p in pts if p["a1"] == 1], "A^1 = 1 (com sinapse direta)")]:
        n1 = sum(p["y"] for p in cond)
        if not cond:
            continue
        print(f"\n  {nome}")
        print(f"    n = {len(cond):,}   positivos = {n1:,} ({100*n1/len(cond):.1f}%)")
        a2 = auc([p["a2"] for p in cond], [p["y"] for p in cond])
        print(f"    AUC(A^2)  = {a2:.4f}   {'PREDIZ' if a2 > 0.6 else ('fraco' if a2>0.52 else 'moeda')}")

    print("\n" + "=" * 72)
    print("T3  QUIMICO vs ELETRICO -- qual via carrega o sinal?")
    print("=" * 72)
    for key, nome in [("q2", "A^2 quimico"), ("e2", "A^2 eletrico (gap junctions)")]:
        a = auc([p[key] for p in pts], [p["y"] for p in pts])
        print(f"   {nome:<32} AUC = {a:.4f}")
    sem_direto = [p for p in pts if p["a1"] == 0]
    print(f"\n   restrito a A^1=0 (n={len(sem_direto):,}):")
    for key, nome in [("q2", "A^2 quimico"), ("e2", "A^2 eletrico")]:
        a = auc([p[key] for p in sem_direto], [p["y"] for p in sem_direto])
        print(f"     {nome:<30} AUC = {a:.4f}")

    print("\n" + "=" * 72)
    print("T4  MONOTONICIDADE -- o ganho vem dos A^2 grandes ou e' gradual?")
    print("=" * 72)
    bins = [(0, 0), (1, 1), (2, 3), (4, 7), (8, 15), (16, 9999)]
    print(f"{'A^2':>10} {'n':>8} {'positivos':>10} {'taxa':>7}")
    print("-" * 40)
    for lo, hi in bins:
        b = [p for p in pts if lo <= p["a2"] <= hi]
        if not b:
            continue
        k = sum(p["y"] for p in b)
        lab = f"{lo}" if lo == hi else f"{lo}-{hi if hi<9999 else '+'}"
        print(f"{lab:>10} {len(b):>8,} {k:>10,} {100*k/len(b):>6.2f}%")

    print("\n" + "=" * 72)
    print("T5  CONTROLE: A^2 prevê melhor que o GRAU do neuronio estimulado?")
    print("=" * 72)
    grau = [sum(A[i]) for i in range(N)]
    # pontos reindexados
    pr = []
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0:
                continue
            y = 1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0
            pr.append((y, A2[i][j], grau[i], grau[j], A[i][j]))
    for nome, f in [("grau de saida do estimulado", lambda t: t[2]),
                    ("grau de entrada do observado", lambda t: t[3]),
                    ("A^2", lambda t: t[1])]:
        a = auc([f(t) for t in pr], [t[0] for t in pr])
        print(f"   {nome:<32} AUC = {a:.4f}")

    # salvar
    out = {"n": len(pts), "positivos": sum(p["y"] for p in pts)}
    Path("results/preditor_2passos_controles.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
