"""OBJETIVO NOVO: minimizar sum_k O_k^2 em vez de max_k O_k.

DERIVACAO DO MECANISMO (nao e' palpite)
---------------------------------------
L155/L160 estabeleceram a LEI DE CONSERVACAO: sum_{k=-(N-1)}^{N-1} O_k = N/2,
logo sum_k grad T_k = 0 e o gradiente do max e' NULO -- nenhum metodo de 1a
ordem pode provar descida (L160). Isso explica por que recozimento direto,
dirigido (L147) e LP (L160) todos empacam.

CONSEQUENCIA LOGICA: se a SOMA de O_k e' fixa, entao BAIXAR O MAXIMO e'
EQUIVALENTE a ESPALHAR a massa. O objetivo que faz isso e' o SEGUNDO MOMENTO:

      F(w) = sum_k O_k^2      (quadratico, SUAVE, com gradiente nao-nulo)

Pela desigualdade de Cauchy-Schwarz, para vetor O de dimensao M=2N-1:
      max_k O_k >= ||O||_2 / sqrt(M)
Minimizar ||O||_2 minimiza esse PISO. E, ao contrario do max, F tem gradiente:
      dF/dO_k = 2 O_k  != 0  em geral.

PREDICAO FALSIFICAVEL (declarada ANTES de rodar)
------------------------------------------------
Com MESMO espaco (w inteiro, swap de par), MESMO orcamento (sweeps), MESMAS
sementes: o objetivo F = sum O_k^2 atinge max_k O_k MENOR que o objetivo
direto max_k O_k.

Se NAO atingir, entao "espalhar" nao implica "baixar o pico" neste problema e a
lei de conservacao nao e' alavanca -- registro negativo com custo.

CUSTO: N=51, D=1000, 60k sweeps x 3 seeds x 2 objetivos = 6 runs.
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.overlap_spec import verifica

REF2016 = 0.3809268534330870


def T_vec(w, D):
    """Todos os 2N-1 T_k de uma vez (inteiros exatos)."""
    w = np.asarray(w, dtype=np.int64)
    d = D - w
    N = w.size
    T = np.empty(2 * N - 1, dtype=np.int64)
    for k in range(N):
        T[N - 1 + k] = int(np.dot(w[:N - k], d[k:]))
    for m in range(1, N):
        T[N - 1 - m] = int(np.dot(w[m:], d[:N - m]))
    return T


def metrica(w, D):
    """(bound_float, sum_T, sum_T2, lag)"""
    T = T_vec(w, D)
    N = len(w)
    idx = int(np.argmax(T))
    return (2.0 * int(T[idx]) / (N * D * D), int(T.sum()),
            float(np.dot(T, T)), idx - (N - 1))


def anneal(w0, D, sweeps, objetivo, seed=0, T0=0.02, T1=1e-6):
    """objetivo: 'max' (baseline) ou 'l2' (novo, sum O_k^2)."""
    rng = np.random.default_rng(seed)
    w = np.array(w0, dtype=np.int64).copy()
    N = w.size

    def score(ww):
        T = T_vec(ww, D)
        if objetivo == "max":
            return float(T.max())
        return float(np.dot(T, T))

    cur = score(w)
    best, best_w = cur, w.copy()
    step_max = max(1, D // 4)
    for sw in range(sweeps):
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        i, j = int(rng.integers(0, N)), int(rng.integers(0, N))
        if i == j:
            continue
        cap_ij = min(int(w[i]), D - int(w[j]))
        cap_ji = min(int(w[j]), D - int(w[i]))
        cap = max(cap_ij, cap_ji)
        if cap <= 0:
            continue
        d = int(rng.integers(1, min(cap, step_max) + 1))
        a, b = (i, j) if cap_ij >= cap_ji else (j, i)
        w[a] -= d
        w[b] += d
        s = score(w)
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T * abs(best), 1e-12)):
            cur = s
            if cur < best:
                best, best_w = cur, w.copy()
        else:
            w[a] += d
            w[b] -= d
    return best_w


if __name__ == "__main__":
    N, D, SW = 51, 1000, 60_000
    print("=" * 78)
    print("OBJETIVO: sum O_k^2 (novo) vs max O_k (baseline) -- n=%d D=%d" % (N, D))
    print("=" * 78)

    # controle: a lei de conservacao vale?
    rng = np.random.default_rng(0)
    for nome, w0 in [("const", np.full(N, D // 2)),
                     ("degrau", np.array([D] * (N // 2) + [0] * (N - N // 2))),
                     ("aleatorio", rng.integers(0, D, N))]:
        w0 = np.asarray(w0, dtype=np.int64)
        dif = N * D // 2 - int(w0.sum())
        i = 0
        while dif != 0 and i < 10 * N:
            j = i % N
            if dif > 0 and w0[j] < D:
                w0[j] += 1
                dif -= 1
            elif dif < 0 and w0[j] > 0:
                w0[j] -= 1
                dif += 1
            i += 1
        if 2 * int(w0.sum()) != N * D:
            continue
        b, sT, sT2, k = metrica(w0, D)
        # sum O_k = 2*sT/(N D^2) ; teoria: N/2
        print("  [conservacao] %-10s sum_T=%10d  sum_O=%10.4f  N/2=%7.2f  ok=%s"
              % (nome, sT, 2.0 * sT / (N * D * D), N / 2,
                 abs(2.0 * sT / (N * D * D) - N / 2) < 1e-6))

    print("\n  %-6s %3s %12s %12s %+10s %7s"
          % ("obj", "sd", "max_O", "sum_O", "gap2016", "seg"))
    res = {}
    for obj in ("max", "l2"):
        t0 = time.time()
        vals = []
        for s in range(3):
            rng = np.random.default_rng(100 + s)
            w0 = np.full(N, D // 2, dtype=np.int64)
            w0 = w0.copy()
            bw = anneal(w0, D, SW, obj, seed=s)
            b, sT, sT2, k = metrica(bw, D)
            fr, lag, ok, mot = verifica(bw.tolist(), D)
            assert ok, mot
            vals.append(float(fr))
            print("  %-6s %3d %12.9f %12.4f %+10.6f %7.0f"
                  % (obj, s, float(fr), 2.0 * sT / (N * D * D),
                     float(fr) - REF2016, time.time() - t0), flush=True)
        res[obj] = vals

    bm, bl = min(res["max"]), min(res["l2"])
    print("\n  MELHOR max_O: objetivo 'max' = %.9f | objetivo 'l2' = %.9f"
          % (bm, bl))
    print("  diferenca (l2 - max) = %+.9f" % (bl - bm))
    print("  PREDICAO (l2 melhor): %s"
          % ("CONFIRMADA" if bl < bm else "FALSIFICADA"))
