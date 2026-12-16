"""TESTE COM GABARITO: o preditor de caminhos de 2 passos (A^2) prediz a
propagacao de sinal MEDIDA no C. elegans?

Dados de atividade (GABARITO): Randi et al. 2023, 'Neural signal propagation
atlas of C. elegans', Nature 623:406-414. Pacote wormneuroatlas (do proprio
autor), arquivo funatlas.h5:
    wt/dFF   (300x300)  resposta medida: estimulo no neuronio i -> dF/F no j
    wt/q     (300x300)  q-valor (FDR) do par
    wt/occ1  (300x300)  numero de observacoes
    neuron_ids (300,)   nomes dos neuronios

Dados de estrutura: Cook et al. 2019 / OpenWorm c302 herm_full_edgelist.csv
(quimico + eletrico), mais os conectomas do proprio pacote (aconnectome_*.csv).

PERGUNTA
--------
Sale & Richardson 2026 dizem que conectividade direta prediz mal, e caminhos de
2 passos predizem melhor, SEM ajustar parametros. Aqui eu testo isso contra a
ATIVIDADE MEDIDA, nao contra uma construcao minha.

  preditor 1 (baseline): A^1[i][j]              -- existe sinapse direta?
  preditor 2 (alvo)    : A^2[i][j]              -- numero de caminhos de 2 passos
  preditor 3 (controle): grau / aleatorio       -- controle nulo
  gabarito             : |dFF[i][j]| com q < 0.05   -- resposta medida real

METRICA: AUC (probabilidade de um par com resposta medida ter preditor maior
que um par sem resposta). AUC 0.5 = moeda. Reporto bootstrap para IC.

HONESTIDADE
-----------
- Reporto AUC dos tres preditores, nao so o que funciona.
- Reporto o controle aleatorio para provar que a metrica nao infla.
- Se A^2 nao bater A^1, isso e' resultado e vai para as licoes como negativo.
"""
import csv
import io
import json
import math
import os
import random
import urllib.request
from pathlib import Path

import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")
URL_EDGE = ("https://raw.githubusercontent.com/openworm/c302/master/"
            "c302/data/herm_full_edgelist.csv")


def carrega_gabarito():
    """dFF medido, limiarizado por q-valor."""
    with h5py.File(DATA / "funatlas.h5", "r") as f:
        ids = [x.decode() if isinstance(x, bytes) else str(x)
               for x in f["neuron_ids"][:]]
        dff = f["wt/dFF"][:]
        q = f["wt/q"][:]
        occ = f["wt/occ1"][:]
        qth = float(f["wt/q_eq_th"][()])
    return ids, dff, q, occ, qth


def carrega_conectoma(nomes):
    """A binaria (quimico + eletrico) restrita a `nomes`."""
    if not os.path.exists("results/herm_full_edgelist.csv"):
        os.makedirs("results", exist_ok=True)
        req = urllib.request.Request(URL_EDGE, headers={"User-Agent": "research"})
        with urllib.request.urlopen(req, timeout=120) as r:
            Path("results/herm_full_edgelist.csv").write_bytes(r.read())
    txt = Path("results/herm_full_edgelist.csv").read_text()
    idx = {n: i for i, n in enumerate(nomes)}
    N = len(nomes)
    A = [[0] * N for _ in range(N)]
    quim = [[0] * N for _ in range(N)]
    elet = [[0] * N for _ in range(N)]
    casados = 0
    for row in csv.DictReader(io.StringIO(txt)):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        tp = (row.get("Type") or "").strip().lower()
        i, j = idx.get(s), idx.get(t)
        if i is None or j is None:
            continue
        casados += 1
        A[i][j] = 1
        if "elec" in tp or "gap" in tp:
            elet[i][j] = elet[j][i] = 1
        else:
            quim[i][j] = 1
    return A, quim, elet, casados


def matmul2(A, N):
    """A^2 sem numpy: entradas = numero de caminhos de 2 passos."""
    A2 = [[0] * N for _ in range(N)]
    for i in range(N):
        Ai = A[i]
        linha = A2[i]
        for k in range(N):
            if Ai[k]:
                Ak = A[k]
                for j in range(N):
                    if Ak[j]:
                        linha[j] += 1
    return A2


def auc(scores, labels):
    """AUC por Mann-Whitney, O(n log n). labels: 0/1."""
    pares = sorted(zip(scores, labels))
    # ranks com empates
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
    pos = [ranks[k] for k in range(n) if pares[k][1] == 1]
    n1 = len(pos)
    n0 = n - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return (sum(pos) - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def main():
    print("=" * 74)
    print("PREDITOR DE 2 PASSOS vs ATIVIDADE MEDIDA (Randi 2023) -- teste com gabarito")
    print("=" * 74)
    ids, dff, q, occ, qth = carrega_gabarito()
    N = len(ids)
    print(f"\ngabarito carregado: {N} neuronios")
    print(f"  matriz dFF {dff.shape}, q {q.shape}")
    print(f"  q_eq_th (limiar global do artigo) = {qth:.4g}")

    n_pares = 0
    n_resp = 0
    for i in range(N):
        for j in range(N):
            if i == j:
                continue
            if occ[i][j] > 0:
                n_pares += 1
                if q[i][j] < 0.05 and dff[i][j] > 0:
                    n_resp += 1
    print(f"  pares estimulados com observacao: {n_pares:,}")
    print(f"  pares com resposta significativa (q<0.05, dFF>0): {n_resp:,} "
          f"({100*n_resp/max(n_pares,1):.1f}%)")

    A, quim, elet, casados = carrega_conectoma(ids)
    print(f"\nconectoma casado com o atlas: {casados:,} arestas "
          f"({sum(map(sum,quim))} quimicas, {sum(map(sum,elet))} eletricas)")

    print("\ncalculando A^2...")
    A2 = matmul2(A, N)
    print(f"  pares com >=1 caminho de 2 passos: "
          f"{sum(1 for i in range(N) for j in range(N) if A2[i][j])}")

    # montar os pontos: so' pares com observacao (senao o gabarito nao existe)
    m1, m2, gr, y = [], [], [], []
    grau = [sum(A[i]) for i in range(N)]
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0:
                continue
            y.append(1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0)
            m1.append(A[i][j])
            m2.append(A2[i][j])
            gr.append(-abs(grau[i] - grau[j]))   # heuristica de grau
    n = len(y)
    print(f"\npontos de avaliacao: {n:,}  ({sum(y):,} positivos)")

    print("\n" + "-" * 74)
    print(f"{'preditor':<34} {'AUC':>8}  {'interpretacao'}")
    print("-" * 74)
    res = {}
    for nome, sc in [("A^1 (conexao direta)", m1),
                     ("A^2 (caminhos de 2 passos)", m2),
                     ("grau (heuristica de controle)", gr)]:
        a = auc(sc, y)
        res[nome] = a
        if a > 0.6:
            it = "prediz"
        elif a > 0.52:
            it = "fraco"
        else:
            it = "moeda"
        print(f"{nome:<34} {a:>8.4f}  {it}")
    # controle nulo: embaralhar
    rng = random.Random(7)
    ys = y[:]
    rng.shuffle(ys)
    print(f"{'CONTROLE (rotulos embaralhados)':<34} {auc(m2, ys):>8.4f}  moeda (esperado ~0.5)")
    print("-" * 74)

    # bootstrap do A^2
    B = 200
    boots = []
    idxs = list(range(n))
    for _ in range(B):
        s = [rng.choice(idxs) for _ in range(n)]
        sb = [m2[k] for k in s]
        yb = [y[k] for k in s]
        a = auc(sb, yb)
        if not math.isnan(a):
            boots.append(a)
    boots.sort()
    lo = boots[int(0.025 * len(boots))]
    hi = boots[int(0.975 * len(boots))]
    print(f"\nA^2 bootstrap 95%: [{lo:.4f}, {hi:.4f}]  ({len(boots)} reamostragens)")

    d = res["A^2 (caminhos de 2 passos)"] - res["A^1 (conexao direta)"]
    print(f"\nA^2 - A^1 = {d:+.4f}")
    if d > 0:
        print("  >>> 2 passos MELHOR que conexao direta -- reproduz Sale & Richardson 2026")
    elif d < 0:
        print("  >>> conexao direta melhor -- NAO reproduz o paper neste gabarito")
    else:
        print("  >>> empatam")

    os.makedirs("results", exist_ok=True)
    out = {"n_pontos": n, "n_positivos": sum(y), "auc": res,
           "boot_95": [lo, hi], "delta_A2_minus_A1": d,
           "q_eq_th": qth, "arestas_casadas": casados}
    Path("results/preditor_2passos.json").write_text(json.dumps(out, indent=2))
    print(f"\nsalvo em results/preditor_2passos.json")


if __name__ == "__main__":
    main()
