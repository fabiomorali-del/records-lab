"""O TESTE QUE DECIDE: o ganho da evolucao e' OVERFITTING ou generalizacao?

Contexto: com 80.000 trocas partindo de um grafo ALEATORIO de mesmo grau, a busca
chegou a AUC 0,6380 -- acima do conectoma real (0,6033) por +0,0347.

MAS: a busca maximiza AUC sobre os MESMOS 23.160 pares que eu uso para avaliar.
Isso e' aprendizado supervisionado contra os rotulos. Um grafo que "bate o real"
dessa forma pode apenas estar DECORANDO quais pares respondem, nao descobrindo
estrutura. O conectoma real nao teve acesso aos rotulos.

TESTE HONESTO (holdout):
  1. dividir os 23.160 pares em TREINO (50%) e TESTE (50%), estratificado por
     rotulo (manter a proporcao 773 positivos)
  2. evoluir partindo do ALEATORIO maximizando AUC **so no TREINO**
  3. avaliar: AUC no TESTE do grafo evoluido vs AUC no TESTE do real
  4. repetir com 5 sementes de split (nao confiar em um split)

PREVISOES:
  - Se overfitting: grafo evoluido tem AUC alta no treino, mas no TESTE fica
    <= real. O ganho de +0,0347 evapora.
  - Se generalizacao real: grafo evoluido mantem vantagem no TESTE. Isso seria
    forte -- significaria que ha' estrutura nao explorada pelo C. elegans.

Reporto os dois lados, inclusive o AUC no treino (para medir o tamanho do
overfitting).
"""
import csv
import io
import json
import math
import random
import sys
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
    if n1 == 0 or n1 == len(labels):
        return float("nan")
    r = rankdata(scores)
    n0 = len(labels) - n1
    return (r[labels == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def aplica(A, A2, u, v, sigma):
    A2[u, :] += sigma * A[v, :]
    A2[:, v] += sigma * A[:, u]
    A[u, v] = 1.0 if sigma > 0 else 0.0


def sorteia_troca(E, N, rng, tent=60):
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


def evolui_treino(E0, N, tr_idx, tr_lab, tr_n1, rng, passos, T0=0.02, Tf=0.0005):
    """Evolui maximizando AUC SO no treino. Retorna melhor A2 e melhor AUC treino."""
    A = np.zeros((N, N))
    for i, j in E0:
        A[i, j] = 1.0
    A2 = A @ A
    E = set(E0)
    cur = auc_flat(A2.ravel()[tr_idx], tr_lab, tr_n1)
    best = cur
    bestA2 = A2.copy()
    for t in range(passos):
        T = T0 * (Tf / T0) ** (t / max(passos - 1, 1))
        s = sorteia_troca(E, N, rng)
        if s is None:
            continue
        (u1, v1), (u2, v2) = s[0]
        aplica(A, A2, u1, v1, -1.0)
        aplica(A, A2, u2, v2, -1.0)
        aplica(A, A2, u1, v2, +1.0)
        aplica(A, A2, u2, v1, +1.0)
        novo = auc_flat(A2.ravel()[tr_idx], tr_lab, tr_n1)
        if novo >= cur or rng.random() < math.exp((novo - cur) / max(T, 1e-9)):
            cur = novo
            E.discard((u1, v1)); E.discard((u2, v2))
            E.add((u1, v2)); E.add((u2, v1))
            if cur > best:
                best = cur
                bestA2 = A2.copy()
        else:
            aplica(A, A2, u1, v2, -1.0)
            aplica(A, A2, u2, v1, -1.0)
            aplica(A, A2, u1, v1, +1.0)
            aplica(A, A2, u2, v2, +1.0)
        if (t + 1) % 10000 == 0:
            err = np.abs(A2 - A @ A).max()
            if err > 1e-9:
                raise SystemExit(f"A2 incremental divergiu no passo {t+1}: {err}")
    return bestA2, best


def main():
    E0, N, dff, q, occ = carga()
    A0 = np.zeros((N, N))
    for i, j in E0:
        A0[i, j] = 1.0
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    mask = (occ > 0) & (ii != jj) & (A0 == 0)
    all_idx = np.flatnonzero(mask.ravel())
    all_lab = ((q < 0.05) & (dff > 0))[mask].astype(int)
    print(f"pares: {len(all_idx):,}  positivos: {all_lab.sum():,}")
    A2real = A0 @ A0

    # GUARDA: a atualizacao incremental de A2 tem de ser exata. Se nao for, os
    # numeros abaixo sao lixo -- abortar em vez de reportar.
    _E = set(E0)
    _A = A0.copy()
    _A2 = A0 @ A0
    _rng = random.Random(5)
    for _ in range(50):
        _s = sorteia_troca(_E, N, _rng)
        if _s is None:
            continue
        (_u1, _v1), (_u2, _v2) = _s[0]
        aplica(_A, _A2, _u1, _v1, -1.0)
        aplica(_A, _A2, _u2, _v2, -1.0)
        aplica(_A, _A2, _u1, _v2, +1.0)
        aplica(_A, _A2, _u2, _v1, +1.0)
        _E.discard((_u1, _v1)); _E.discard((_u2, _v2))
        _E.add((_u1, _v2)); _E.add((_u2, _v1))
    _err = np.abs(_A2 - _A @ _A).max()
    print(f"  [guarda incremental] 50 trocas, |A2 - A@A|_max = {_err:.3e} "
          f"{'OK' if _err == 0.0 else 'FALHOU'}")
    if _err != 0.0:
        raise SystemExit("A2 incremental divergiu ANTES de comecar -- abortar")

    PASSOS = 40000
    resultados = []
    for seed in range(5):
        rng = random.Random(4242 + seed)
        # split estratificado
        pos = all_idx[all_lab == 1].copy()
        neg = all_idx[all_lab == 0].copy()
        rng.shuffle(list(pos)) if False else None
        rp = pos.copy(); rn = neg.copy()
        rng.shuffle(rp.tolist())
        # embaralhar via numpy com rng
        pi = np.arange(len(pos)); rng.shuffle(pi.tolist())
        # usar permutation do numpy
        pr = np.random.default_rng(seed).permutation(len(pos))
        nr = np.random.default_rng(seed + 100).permutation(len(neg))
        pos_s = pos[pr]; neg_s = neg[nr]
        corte_p = len(pos_s) // 2
        corte_n = len(neg_s) // 2
        tr = np.concatenate([pos_s[:corte_p], neg_s[:corte_n]])
        te = np.concatenate([pos_s[corte_p:], neg_s[corte_n:]])
        tr_lab = all_lab[np.isin(all_idx, tr)]
        te_lab = all_lab[np.isin(all_idx, te)]
        # indice relativo
        tr_rel = np.searchsorted(all_idx, tr)
        te_rel = np.searchsorted(all_idx, te)
        tr_n1 = int(tr_lab.sum()); te_n1 = int(te_lab.sum())

        # grafo aleatorio de mesmo grau
        rng2 = random.Random(9000 + seed)
        Er = gen_config(E0, N, rng2)

        bestA2, auc_tr = evolui_treino(Er, N, tr_rel, tr_lab, tr_n1, rng2, PASSOS)

        test_evo = auc_flat(bestA2.ravel()[te_rel], te_lab, te_n1)
        test_real = auc_flat(A2real.ravel()[te_rel], te_lab, te_n1)
        train_real = auc_flat(A2real.ravel()[tr_rel], tr_lab, tr_n1)

        resultados.append({"seed": seed, "train_evo": auc_tr, "train_real": train_real,
                          "test_evo": test_evo, "test_real": test_real})
        print(f"split {seed}: treino evo={auc_tr:.4f} real={train_real:.4f} | "
              f"TESTE evo={test_evo:.4f} real={test_real:.4f} | "
              f"delta_teste={test_evo-test_real:+.4f}")

    print("\n" + "=" * 74)
    print("VEREDITO: OVERFITTING ou GENERALIZACAO?")
    print("=" * 74)
    dtr = [r["train_evo"] - r["train_real"] for r in resultados]
    dte = [r["test_evo"] - r["test_real"] for r in resultados]
    print(f"  vantagem do evoluido no TREINO: {sum(dtr)/len(dtr):+.4f} (media)")
    print(f"  vantagem do evoluido no TESTE : {sum(dte)/len(dte):+.4f} (media)")
    mt = sum(dte) / len(dte)
    sd = math.sqrt(sum((x - mt) ** 2 for x in dte) / (len(dte) - 1))
    print(f"  desvio-padrao do delta no teste: {sd:.4f}")
    overfit = sum(dtr) / len(dtr) - mt
    print(f"  encolhimento treino->teste   : {overfit:.4f}  ({100*overfit/max(sum(dtr)/len(dtr),1e-9):.0f}% do ganho)")
    print()
    if mt > 0.01:
        print(f"  >>> GENERALIZA: o evoluido mantem {mt:+.4f} no teste.")
        print(f"      Existe estrutura preditiva que o C. elegans NAO usa. Achado real.")
    elif mt > -0.01:
        print(f"  >>> EMPATE no teste ({mt:+.4f}). O ganho era majoritariamente overfitting.")
        print(f"      O conectoma real esta' no 'verdadeiro' otimo; a busca estava decorando.")
    else:
        print(f"  >>> PIOR no teste ({mt:+.4f}). Overfitting puro.")
        print(f"      O conectoma real generaliza melhor que um grafo treinado nos rotulos.")

    Path("results/holdout_evolucao.json").write_text(json.dumps(
        {"resultados": resultados, "passos": PASSOS,
         "media_delta_teste": mt, "sd_delta_teste": sd,
         "media_delta_treino": sum(dtr)/len(dtr)}, indent=2))
    print(f"\nsalvo results/holdout_evolucao.json")


if __name__ == "__main__":
    main()
