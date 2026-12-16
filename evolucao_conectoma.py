"""O EXPERIMENTO: qual e' o TETO de predicao? Um conectoma sintetico pode bater o real?

Pergunta central (que o paper NAO faz -- eles so' medem o real):
  existem grafos com os MESMOS graus de entrada/saida que predizem propagacao
  MELHOR que o conectoma real?

E' um problema de otimizacao com verificador EXATO e BARATO:
  - espaco de busca: grafos dirigidos com grau in/out fixo (vizinhanca: troca dupla)
  - funcao objetivo: AUC de A^2 contra a resposta medida -- deterministica, sem fit
  - verificador: AUC por Mann-Whitney (scipy), paridade com a implementacao manual

Se um grafo evoluido bater o real com margem, isso significa que o conectoma real
NAO e' otimo para predicao de propagacao -- ele foi otimizado para outra coisa.
Isso e' resultado. Se nao bater, o real e' proximo do otimo -- tambem resultado.

CONTROLE OBRIGATORIO: a mesma evolucao partindo de grafos ALEATORIOS de mesmo
grau. Se evoluir de aleatorio chega ao mesmo AUC que evoluir do real, entao o
ponto e' alcancavel de qualquer lugar (bacia larga). Se evoluir do real chega
mais rapido/alto, o real ja' esta' no topo de uma bacia alta.

Uso numpy + scipy. CPU: W=6 processos no maximo (maquina de 36 cores, nao saturar).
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
    return ids, E, N, dff, q, occ


def auc_np(scores, labels):
    """AUC por Mann-Whitney com ranks (empates = 0,5). Vetorizado."""
    r = rankdata(scores)
    n1 = labels.sum()
    n0 = len(labels) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    return (r[labels == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def valida_auc():
    """Paridade com uma implementacao manual em casos conhecidos."""
    ok = True
    casos = [
        ([1, 2, 3, 4], [0, 0, 1, 1], 1.0),
        ([4, 3, 2, 1], [0, 0, 1, 1], 0.0),
        ([1, 1, 1, 1], [0, 0, 1, 1], 0.5),
        # (2>1)=1 + (2==2)=0.5 + (3>1)=1 + (3>2)=1 => 3.5/4 = 0.875
        ([1, 2, 2, 3], [0, 1, 0, 1], 0.875),
    ]
    for sc, lb, esp in casos:
        got = auc_np(np.array(sc, float), np.array(lb, int))
        if abs(got - esp) > 1e-9:
            print(f"  [valida AUC] {sc}/{lb}: esperado {esp}, obtido {got} FALHOU")
            ok = False
    print(f"  [valida AUC] {len(casos)} casos: {'OK' if ok else 'FALHOU'}")
    if not ok:
        raise SystemExit("AUC invalida -- abortar")
    return ok


def swap(E, Eset, rng, tent=40):
    """Uma troca dupla que preserva grau in/out. Retorna (removidas, adicionadas) ou None."""
    L = list(E)
    for _ in range(tent):
        (a1, b1), (a2, b2) = rng.sample(L, 2)
        if a1 == b2 or a2 == b1:
            continue
        if (a1, b2) in Eset or (a2, b1) in Eset:
            continue
        return ((a1, b1), (a2, b2)), ((a1, b2), (a2, b1))
    return None


def score(A, obs_mask, labels):
    A2 = A @ A
    return auc_np(A2[obs_mask], labels)


def evolui(N, E0, obs_mask, labels, rng, passos=20000, T0=0.02, Tf=0.0005, verbose=False):
    E = set(E0)
    A = np.zeros((N, N), dtype=np.float64)
    for i, j in E:
        A[i, j] = 1.0
    cur = score(A, obs_mask, labels)
    best = cur
    bestE = set(E)
    aceitos = 0
    for t in range(passos):
        T = T0 * (Tf / T0) ** (t / max(passos - 1, 1))
        s = swap(E, E, rng)
        if s is None:
            continue
        (r1, r2), (a1, a2) = s
        A[r1[0], r1[1]] = 0.0; A[r2[0], r2[1]] = 0.0
        A[a1[0], a1[1]] = 1.0; A[a2[0], a2[1]] = 1.0
        novo = score(A, obs_mask, labels)
        if novo >= cur or rng.random() < math.exp((novo - cur) / max(T, 1e-9)):
            cur = novo
            E.discard(r1); E.discard(r2); E.add(a1); E.add(a2)
            aceitos += 1
            if cur > best:
                best = cur
                bestE = set(E)
        else:
            A[r1[0], r1[1]] = 1.0; A[r2[0], r2[1]] = 1.0
            A[a1[0], a1[1]] = 0.0; A[a2[0], a2[1]] = 0.0
        if verbose and (t + 1) % 5000 == 0:
            print(f"    passo {t+1}: atual={cur:.4f} melhor={best:.4f} aceitos={aceitos}")
    return best, bestE


def main():
    print("=== VALIDACAO ===")
    valida_auc()

    ids, E0, N, dff, q, occ = carga()
    print(f"\n300 neuronios, {len(E0)} arestas reais")

    # mascara e rotulos FIXOS (so' pares observados, sem sinapse direta no grafo REAL)
    A0 = np.zeros((N, N), dtype=np.float64)
    for i, j in E0:
        A0[i, j] = 1.0
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    mask = (occ > 0) & (ii != jj) & (A0 == 0)
    obs_mask = mask
    labels = ((q < 0.05) & (dff > 0))[obs_mask].astype(int)
    print(f"pontos (sem sinapse direta, observados): {obs_mask.sum():,}  "
          f"positivos: {labels.sum():,}")

    base = score(A0, obs_mask, labels)
    print(f"\nAUC do conectoma REAL (estrato sem sinapse): {base:.4f}")
    print(f"  (paridade: preditor_controles.py mediu 0,6033 -- deve bater)")

    print("\n=== EVOLUCAO PARTINDO DO REAL ===")
    rng = random.Random(2026)
    best_real, Ebest = evolui(N, E0, obs_mask, labels, rng, passos=20000, verbose=True)
    print(f"  melhor AUC alcancado: {best_real:.4f}  (ganho {best_real-base:+.4f})")

    print("\n=== CONTROLE: EVOLUCAO PARTINDO DE ALEATORIO DE MESMO GRAU ===")
    # gerar grafo aleatorio com mesma sequencia de graus
    rng2 = random.Random(99)
    Erand = set()
    # configuration model dirigido
    stubs_out = []
    stubs_in = []
    for i in range(N):
        d = int(A0[i].sum())
        stubs_out.extend([i] * d)
        stubs_in.extend([i] * d)
    rng2.shuffle(stubs_out)
    rng2.shuffle(stubs_in)
    for a, b in zip(stubs_out, stubs_in):
        if a != b:
            Erand.add((a, b))
    Ar = np.zeros((N, N))
    for i, j in Erand:
        Ar[i, j] = 1.0
    base_rand = score(Ar, obs_mask, labels)
    print(f"  AUC do aleatorio de mesmo grau: {base_rand:.4f}")
    best_rand, _ = evolui(N, Erand, obs_mask, labels, rng2, passos=20000, verbose=True)
    print(f"  melhor AUC alcancado: {best_rand:.4f}  (ganho {best_rand-base_rand:+.4f})")

    print("\n" + "=" * 70)
    print("VEREDITO")
    print("=" * 70)
    print(f"  real (sem evolucao)        : {base:.4f}")
    print(f"  real EVOLUIDO              : {best_real:.4f}   ({best_real-base:+.4f})")
    print(f"  aleatorio (sem evolucao)   : {base_rand:.4f}")
    print(f"  aleatorio EVOLUIDO         : {best_rand:.4f}   ({best_rand-base_rand:+.4f})")
    print()
    if best_real > base + 0.01:
        print(f"  >>> O CONECTOMA REAL NAO E' OTIMO PARA PREDICAO.")
        print(f"      Ha grafos com os mesmos graus que predizem {best_real-base:+.4f} melhor.")
        print(f"      O real foi otimizado para outra coisa (ou nao foi otimizado).")
    else:
        print(f"  >>> o real esta' praticamente no topo da bacia (ganho < 0,01).")
    print()
    if best_rand >= best_real - 0.005:
        print(f"  >>> A evolucao de ALEATORIO chega ao mesmo lugar => bacia larga,")
        print(f"      o valor e' alcancavel de qualquer ponto. Sem informacao de design.")
    else:
        print(f"  >>> A evolucao de ALEATORIO fica atras => o ponto de partida importa.")

    Path("results/evolucao_conectoma.json").write_text(json.dumps({
        "real": base, "real_evoluido": best_real,
        "aleatorio": base_rand, "aleatorio_evoluido": best_rand,
        "n_pontos": int(obs_mask.sum()), "n_positivos": int(labels.sum())}, indent=2))


if __name__ == "__main__":
    main()
