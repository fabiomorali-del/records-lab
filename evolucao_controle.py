"""EVOLUCAO RAPIDA -- completa o controle que faltou (partida do ALEATORIO).

A L88 mediu so' a evolucao partindo do conectoma REAL (+0,0026). Isso nao
distingue "bacia larga" (qualquer grafo de mesmo grau chega ao mesmo lugar) de
"o real e' especial". Este script roda a comparacao que faltou.

ATUALIZACAO INCREMENTAL DE A2
-----------------------------
A2 = A @ A. Uma troca de aresta (u,v) muda A2 em

    dA2 = dA @ A + A @ dA + dA @ dA

Rewrite: dA = sigma * e_u e_v^T (sigma=+1 adicionando, -1 removendo). Entao

    dA2 = sigma * ( e_u (A[v,:])  +  (A[:,u]) e_v^T )
    dA @ dA = sigma^2 * e_u (e_v^T e_u) e_v^T = 0   (porque e_v^T e_u = 0, u != v)

logo:

    A2[u, :] += sigma * A[v, :]
    A2[:, v] += sigma * A[:, u]

O(N) por aresta em vez de O(N^2). Validado contra A @ A com maxdiff = 0.0 para
remocao, adicao e troca dupla sequencial (4 updates).

Orcamento: 20.000 trocas, 1 partida do REAL + 3 partidas ALEATORIAS de mesmo
grau, mesmo orcamento. Validacao do incremental a cada 5.000 passos; se divergir,
o script ABORTA em vez de reportar numero errado.
"""
import csv
import io
import json
import math
import random
from pathlib import Path

import h5py
import numpy as np
from scipy.stats import rankdata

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
    return E, N, dff, q, occ


def auc_flat(scores, labels, n1):
    r = rankdata(scores)
    n0 = len(labels) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return (r[labels == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def valida_auc():
    casos = [([1, 2, 3, 4], [0, 0, 1, 1], 1.0),
             ([4, 3, 2, 1], [0, 0, 1, 1], 0.0),
             ([1, 1, 1, 1], [0, 0, 1, 1], 0.5),
             ([1, 2, 2, 3], [0, 1, 0, 1], 0.875)]
    for sc, lb, esp in casos:
        a = np.array(sc, float)
        l = np.array(lb, int)
        got = auc_flat(a, l, l.sum())
        if abs(got - esp) > 1e-9:
            raise SystemExit(f"AUC invalida: {sc}/{lb} esp {esp} got {got}")
    print("  [valida AUC] 4 casos OK")


def valida_incremental(A, A2, N, rng):
    """Confere A2 contra A @ A depois de trocas aleatorias. Aborta se divergir."""
    Ecur = {(i, j) for i in range(N) for j in range(N) if A[i, j] > 0}
    for _ in range(20):
        s = sorteia_troca(Ecur, N, rng)
        if s is None:
            continue
        (u1, v1), (u2, v2) = s[0]
        aplica(A, A2, u1, v1, -1.0)
        aplica(A, A2, u2, v2, -1.0)
        aplica(A, A2, u1, v2, +1.0)
        aplica(A, A2, u2, v1, +1.0)
    err = np.abs(A2 - A @ A).max()
    print(f"  [valida incremental] 20 trocas, |A2 - A@A|_max = {err:.3e} "
          f"{'OK' if err == 0.0 else 'FALHOU'}")
    if err != 0.0:
        raise SystemExit("A2 incremental divergiu -- abortar")


def aplica(A, A2, u, v, sigma):
    """Atualiza A e A2 com dA = sigma * e_u e_v^T. Ordem importa: usa A ANTES."""
    A2[u, :] += sigma * A[v, :]
    A2[:, v] += sigma * A[:, u]
    A[u, v] = 1.0 if sigma > 0 else 0.0


def sorteia_troca(E, N, rng, tent=60):
    """Troca dupla valida que preserva grau in/out. Retorna (((u1,v1),(u2,v2)),
    ((u1,v2),(u2,v1))) ou None."""
    L = list(E)
    if len(L) < 2:
        return None
    for _ in range(tent):
        (u1, v1), (u2, v2) = rng.sample(L, 2)
        if u1 == v2 or u2 == v1:
            continue
        if (u1, v2) in E or (u2, v1) in E:
            continue
        return ((u1, v1), (u2, v2)), ((u1, v2), (u2, v1))
    return None


def gen_config(E, N, rng):
    """Configuration model dirigido com a MESMA sequencia de graus."""
    dout = [0] * N
    din = [0] * N
    for i, j in E:
        dout[i] += 1
        din[j] += 1
    so, si = [], []
    for k in range(N):
        so.extend([k] * dout[k])
        si.extend([k] * din[k])
    rng.shuffle(so)
    rng.shuffle(si)
    R = set()
    for a, b in zip(so, si):
        if a != b:
            R.add((a, b))
    return R


def roda(E0, N, obs_idx, labels, n1, rng, passos, T0=0.02, Tf=0.0005, rotulo="", checa=True):
    A = np.zeros((N, N), dtype=np.float64)
    for i, j in E0:
        A[i, j] = 1.0
    A2 = A @ A
    E = set(E0)
    cur = auc_flat(A2.ravel()[obs_idx], labels, n1)
    best = cur
    aceitos = 0
    hist = [(0, cur)]
    for t in range(passos):
        T = T0 * (Tf / T0) ** (t / max(passos - 1, 1))
        s = sorteia_troca(E, N, rng)
        if s is None:
            continue
        (u1, v1), (u2, v2) = s[0]
        # aplica remocoes e adicoes (qualquer ordem: dA@dA = 0 em ambos os casos
        # porque (u1,v2) e (u2,v1) nao estao em A e as arestas removidas sao
        # distintas das adicionadas)
        aplica(A, A2, u1, v1, -1.0)
        aplica(A, A2, u2, v2, -1.0)
        aplica(A, A2, u1, v2, +1.0)
        aplica(A, A2, u2, v1, +1.0)
        novo = auc_flat(A2.ravel()[obs_idx], labels, n1)
        if novo >= cur or rng.random() < math.exp((novo - cur) / max(T, 1e-9)):
            cur = novo
            E.discard((u1, v1)); E.discard((u2, v2))
            E.add((u1, v2)); E.add((u2, v1))
            aceitos += 1
            if cur > best:
                best = cur
        else:
            aplica(A, A2, u1, v2, -1.0)
            aplica(A, A2, u2, v1, -1.0)
            aplica(A, A2, u1, v1, +1.0)
            aplica(A, A2, u2, v2, +1.0)
        if (t + 1) % 5000 == 0:
            err = np.abs(A2 - A @ A).max() if checa else 0.0
            print(f"    {rotulo} passo {t+1}: cur={cur:.4f} best={best:.4f} "
                  f"aceitos={aceitos} |err|={err:.1e}")
            if checa and err > 1e-9:
                raise SystemExit(f"{rotulo}: A2 incremental divergiu ({err})")
            hist.append((t + 1, best))
    return cur, best, hist, aceitos


def main():
    print("=== VALIDACAO ===")
    valida_auc()

    E0, N, dff, q, occ = carga()
    A0 = np.zeros((N, N))
    for i, j in E0:
        A0[i, j] = 1.0
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    mask = (occ > 0) & (ii != jj) & (A0 == 0)
    obs_idx = np.flatnonzero(mask.ravel())
    labels = ((q < 0.05) & (dff > 0))[mask].astype(int)
    n1 = int(labels.sum())
    print(f"pontos: {len(obs_idx):,}  positivos: {n1:,}")

    # validar incremental antes de tudo
    valida_incremental(A0.copy(), (A0 @ A0), N, random.Random(5))

    base = auc_flat((A0 @ A0).ravel()[obs_idx], labels, n1)
    print(f"AUC do REAL (partida): {base:.4f}")

    P = 20000
    print(f"\n=== PARTIDA DO REAL (orcamento {P}) ===")
    rng = random.Random(2026)
    cur_r, best_r, hist_r, ac_r = roda(E0, N, obs_idx, labels, n1, rng, P, rotulo="REAL")

    print(f"\n=== 3 PARTIDAS ALEATORIAS DE MESMO GRAU (orcamento {P}) ===")
    res_rand = []
    for k in range(3):
        rng2 = random.Random(1000 + k)
        Er = gen_config(E0, N, rng2)
        Ar = np.zeros((N, N))
        for a, b in Er:
            Ar[a, b] = 1.0
        b0 = auc_flat((Ar @ Ar).ravel()[obs_idx], labels, n1)
        print(f"\n  -- partida {k+1}: AUC inicial {b0:.4f}, {len(Er)} arestas --")
        _, bestk, hk, ack = roda(Er, N, obs_idx, labels, n1, rng2, P, rotulo=f"ALE{k+1}")
        res_rand.append({"inicial": b0, "final": bestk, "hist": hk, "aceitos": ack})
        print(f"  partida {k+1}: {b0:.4f} -> {bestk:.4f}  (ganho {bestk-b0:+.4f})")

    print("\n" + "=" * 74)
    print("O CONTROLE QUE A L88 NAO TINHA")
    print("=" * 74)
    print(f"  REAL     {base:.4f} -> {best_r:.4f}   ganho {best_r-base:+.4f}")
    for k, r in enumerate(res_rand, 1):
        print(f"  ALEAT {k}  {r['inicial']:.4f} -> {r['final']:.4f}   "
              f"ganho {r['final']-r['inicial']:+.4f}")
    bests = [r["final"] for r in res_rand]
    m = sum(bests) / len(bests)
    sd = math.sqrt(sum((x - m) ** 2 for x in bests) / (len(bests) - 1))
    print(f"\n  media dos 3 aleatorios evoluidos: {m:.4f} +- {sd:.4f}")
    print(f"  real evoluido:                   {best_r:.4f}")
    print(f"  diferenca (real - media aleat.): {best_r-m:+.4f}")

    print("\n=== VEREDITO ===")
    if best_r - m > 0.02:
        print("  >>> REAL e' um otimo LOCAL DISTINTO: evoluir de aleatorio NAO alcanca.")
    elif abs(best_r - m) <= 0.02:
        print("  >>> Bacia LARGA: a evolucao de aleatorio chega perto do real.")
        print("      O conectoma real nao esta' em um otimo privilegiado.")
    else:
        print("  >>> SURPRESA: evoluir de aleatorio ULTRAPASSA o real.")
        print("      O conectoma real NAO e' otimo para predicao.")

    Path("results/evolucao_controle.json").write_text(json.dumps({
        "real": {"inicial": base, "final": best_r, "hist": hist_r, "aceitos": ac_r},
        "aleatorios": res_rand, "passos": P,
        "media_aleatorios": m, "sd_aleatorios": sd}, indent=2))
    print(f"\nsalvo results/evolucao_controle.json")


if __name__ == "__main__":
    main()
