"""TESTE DE FALSIFICACAO (pergunta 5 da IAS): a compartimentacao PROTEGE?

Medido ate agora (tudo contra nulo de grau, 12 reembaralhamentos):
  C4 (submatrizes 2x2 de 1s)   real 177.246  nulo  97.345+-928   z=+86,08
  pares com A^2==0             real  61.953  nulo  52.682+-145   z=+64,18
  raio espectral (perron)      real  21,584  nulo  20,581        z=+20,98

Os dois z grandes juntos = POLARIZACAO: mais redundancia (C4) E mais isolamento
(A^2==0) do que o acaso. Assinatura de nucleo denso + periferia solta.

CRITERIO DE FALSIFICACAO (o advisor deu o limiar):
  rho = (taxa de resposta ENTRE modulos) / (taxa DENTRO de modulos),
        condicionada a A^2 e a contagem de observacao.
  rho >= 0,90  -> a hipotese "compartimentacao protege contra reverberacao" MORRE
  rho <  0,90  -> sobrevive como fraca
  rho <  0,70  -> forte

Modulos: biparticao espectral pelo vetor de Fiedler da Laplaciana normalizada,
DEPOIS refinamento. Reporto tambem a modularidade resultante para provar que a
particao nao e' arbitraria.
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
        dff = f["wt/dFF"][:]
        q = f["wt/q"][:]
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
    return ids, E, N, dff, q, occ


def jacobi(L, N, iters=100):
    X = [row[:] for row in L]
    for _ in range(iters):
        p, q, best = 0, 1, -1.0
        for i in range(N):
            for j in range(i + 1, N):
                if abs(X[i][j]) > best:
                    best = abs(X[i][j]); p, q = i, j
        if best < 1e-12:
            break
        app, aqq, apq = X[p][p], X[q][q], X[p][q]
        th = math.pi / 4 if abs(aqq - app) < 1e-16 else 0.5 * math.atan2(2 * apq, aqq - app)
        c, s = math.cos(th), math.sin(th)
        for k in range(N):
            akp, akq = X[k][p], X[k][q]
            X[k][p] = c * akp - s * akq
            X[k][q] = s * akp + c * akq
        for k in range(N):
            apk, aqk = X[p][k], X[q][k]
            X[p][k] = c * apk - s * aqk
            X[q][k] = s * apk + c * aqk
    ev = [X[i][i] for i in range(N)]
    vecs = [[X[i][j] for i in range(N)] for j in range(N)]  # colunas
    return ev, vecs


def fiedler(E, N):
    M = [[0.0] * N for _ in range(N)]
    for i, j in E:
        M[i][j] += 0.5
        M[j][i] += 0.5
    d = [sum(M[i]) for i in range(N)]
    L = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            if i == j:
                L[i][j] = 1.0 if d[i] > 0 else 0.0
            elif M[i][j] and d[i] > 0 and d[j] > 0:
                L[i][j] = -M[i][j] / math.sqrt(d[i] * d[j])
    ev, vecs = jacobi(L, N)
    ordem = sorted(range(N), key=lambda k: ev[k])
    # o segundo menor autovalor (ignorando os zeros dos isolados)
    nao_zero = [k for k in ordem if ev[k] > 1e-8]
    if len(nao_zero) < 2:
        return [0] * N, 0.0
    k2 = nao_zero[0]
    v = vecs[k2]
    # sinal: alinhar com o autovetor trivial
    media = sum(v) / N
    rot = [0 if x < media else 1 for x in v]
    return rot, ev[k2]


def modularidade(E, N, rot):
    und = {(min(i, j), max(i, j)) for i, j in E}
    m = len(und)
    if m == 0:
        return 0.0
    grau = [0] * N
    for i, j in und:
        grau[i] += 1; grau[j] += 1
    dentro = defaultdict(int)
    for i, j in und:
        if rot[i] == rot[j]:
            dentro[rot[i]] += 1
    sd = defaultdict(int)
    for u in range(N):
        sd[rot[u]] += grau[u]
    Q = 0.0
    for c in set(rot):
        Q += dentro[c] / m - (sd[c] / (2.0 * m)) ** 2
    return Q


def auc(scores, labels):
    p = sorted(zip(scores, labels)); n = len(p); r = [0.0] * n; i = 0
    while i < n:
        j = i
        while j + 1 < n and p[j + 1][0] == p[i][0]:
            j += 1
        m = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            r[k] = m
        i = j + 1
    n1 = sum(1 for _, l in p if l == 1); n0 = n - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return (sum(r[k] for k in range(n) if p[k][1] == 1) - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def main():
    ids, E, N, dff, q, occ = carga()
    rot, lam2 = fiedler(E, N)
    Q = modularidade(E, N, rot)
    g0 = sum(1 for r in rot if r == 0)
    print(f"300 neuronios, {len(E)} arestas")
    print(f"biparticao espectral: lambda_2 = {lam2:.5f}")
    print(f"  grupo 0: {g0} neuronios   grupo 1: {N-g0} neuronios")
    print(f"  modularidade da particao Q = {Q:+.4f}")

    A = [[0] * N for _ in range(N)]
    for i, j in E:
        A[i][j] = 1
    A2 = [[0] * N for _ in range(N)]
    for i in range(N):
        for k in range(N):
            if A[i][k]:
                for j in range(N):
                    if A[k][j]:
                        A2[i][j] += 1

    # pontos
    intra_tot = intra_pos = inter_tot = inter_pos = 0
    est = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # (A2bin) -> rot -> [n,pos]
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0 or A[i][j]:
                continue   # estrato sem sinapse direta
            y = 1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0
            b = min(A2[i][j], 4)
            intra = (rot[i] == rot[j])
            est[b]["intra" if intra else "inter"][0] += 1
            est[b]["intra" if intra else "inter"][1] += y
            if intra:
                intra_tot += 1; intra_pos += y
            else:
                inter_tot += 1; inter_pos += y

    print(f"\n=== TAXA DE RESPOSTA: DENTRO vs ENTRE modulos (sem sinapse direta) ===")
    print(f"  DENTRO: {intra_pos:,}/{intra_tot:,} = {100*intra_pos/max(intra_tot,1):.2f}%")
    print(f"  ENTRE : {inter_pos:,}/{inter_tot:,} = {100*inter_pos/max(inter_tot,1):.2f}%")
    bruto = (inter_pos/max(inter_tot,1)) / (intra_pos/max(intra_tot,1)) if intra_pos else float("nan")
    print(f"  rho BRUTO = {bruto:.4f}")

    print(f"\n=== CONDICIONADO A A^2 (o teste que conta) ===")
    print(f"{'A^2':>5} {'intra n':>9} {'intra taxa':>11} {'inter n':>9} {'inter taxa':>11} {'rho':>7}")
    print("-" * 62)
    num = 0.0; den = 0.0
    for b in sorted(est):
        inn, ip = est[b]["intra"]; ien, ep = est[b]["inter"]
        ti = ip / inn if inn else float("nan")
        te = ep / ien if ien else float("nan")
        r = te / ti if (inn and ien and ti) else float("nan")
        print(f"{b:>5} {inn:>9,} {100*ti:>10.2f}% {ien:>9,} {100*te:>10.2f}% {r:>7.3f}"
              if not math.isnan(r) else
              f"{b:>5} {inn:>9,} {100*ti:>10.2f}% {ien:>9,} {'n/a':>11} {'n/a':>7}")
        # ponderar pela variancia (n1*n0) do estrato
        if inn and ien and ti and ti > 0:
            w = inn * ien
            num += r * w; den += w
    rho_cond = num / den if den else float("nan")
    print("-" * 62)
    print(f"rho CONDICIONADO a A^2 (ponderado) = {rho_cond:.4f}")

    print(f"\n=== CRITERIO DE FALSIFICACAO (advisor: rho >= 0,90 mata) ===")
    if rho_cond >= 0.90:
        print(f"  rho = {rho_cond:.4f} >= 0,90 -> HIPOTESE MORTA.")
        print(f"  A fronteira de modulo NAO suprime resposta. Compartimentacao neutra.")
    elif rho_cond >= 0.70:
        print(f"  rho = {rho_cond:.4f} em [0,70; 0,90) -> suprime, mas fraca.")
    else:
        print(f"  rho = {rho_cond:.4f} < 0,70 -> SUPRESSAO FORTE na fronteira.")
        print(f"  Pares que cruzam modulos respondem {100*(1-rho_cond):.1f}% menos.")

    # AUC: "cruzar fronteira" e' um preditor?
    sc = []
    y = []
    for i in range(N):
        for j in range(N):
            if i == j or occ[i][j] == 0 or A[i][j]:
                continue
            y.append(1 if (q[i][j] < 0.05 and dff[i][j] > 0) else 0)
            sc.append(0 if rot[i] == rot[j] else 1)   # cruzar = maior
    print(f"\n  AUC(cruzar fronteira, sozinho) = {auc(sc, y):.4f}")
    print(f"    >0,5 = pares que cruzam respondem MAIS; <0,5 = respondem MENOS")

    Path("results/falsificacao_modulos.json").write_text(json.dumps({
        "lambda2": lam2, "Q": Q, "g0": g0,
        "intra": [intra_tot, intra_pos], "inter": [inter_tot, inter_pos],
        "rho_bruto": bruto, "rho_condicionado": rho_cond,
        "auc_cruzar": auc(sc, y)}, indent=2))


if __name__ == "__main__":
    main()
