"""DEGRAUS de largura variavel -- a lacuna que ficou (c5esp morreu antes).

CONTEXTO: L168 mostrou que o otimo tem perfil de O_k DELIBERADAMENTE DESIGUAL
(nao plano, nao espalhado). L164/L167 dizem que a alavanca e' a AUTOCORRELACAO.
Degraus de largura VARIAVEL sao a representacao em que a autocorrelacao e'
controlada por poucos numeros: (l_1..l_S, h_1..h_S). E' o objeto que Haugland
usa (51 passos de largura variavel, L157).

CRITERIO DECLARADO ANTES: bater 0.384310 (band-limited, L156) => degraus sao
melhores. Nao bater => espaco fecha, registro negativo com custo.

DETERMINISTICO (corrige L152): orcamento por SWEEPS, nunca relogio.
VETORIZADO: T_vec usa np.dot por lag (O(N) chamadas BLAS, nao loop Python).
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.overlap_spec import verifica

REF2016 = 0.3809268534330870
L156 = 0.384310208
N, D = 51, 1000


def T_vec(w, D):
    w = np.asarray(w, dtype=np.int64)
    d = D - w
    Nn = w.size
    T = np.empty(2 * Nn - 1, dtype=np.int64)
    for k in range(Nn):
        T[Nn - 1 + k] = int(np.dot(w[:Nn - k], d[k:]))
    for m in range(1, Nn):
        T[Nn - 1 - m] = int(np.dot(w[m:], d[:Nn - m]))
    return T


def bound_de(w, D):
    return int(T_vec(w, D).max())


def expande(l, h):
    return np.repeat(np.asarray(h, dtype=np.int64),
                     np.asarray(l, dtype=np.int64))


def repara(l, h, N, D):
    """sum(l*h) = N*D/2, passos grandes, O(S)."""
    h = np.asarray(h, dtype=np.int64).copy()
    l = np.asarray(l, dtype=np.int64)
    alvo = N * D // 2
    for _ in range(80):
        dif = alvo - int((l * h).sum())
        if dif == 0:
            return h
        prog = False
        for i in np.argsort(-l):
            dif = alvo - int((l * h).sum())
            if dif == 0:
                break
            li = int(l[i])
            passo = dif // li or (1 if dif > 0 else -1)
            novo = int(np.clip(h[i] + passo, 0, D))
            if novo != h[i]:
                h[i] = novo
                prog = True
        if not prog:
            return None
    return h if int((l * h).sum()) == alvo else None


def inicial(S, N, D):
    l = [N // S] * S
    l[0] += N - sum(l)
    h = repara(l, [D // 2] * S, N, D)
    assert h is not None
    return l, h


def anneal(S, sweeps, seed=0, T0=0.02, T1=1e-6, D=D, N=N):
    rng = np.random.default_rng(seed)
    l, h = inicial(S, N, D)
    cur = bound_de(expande(l, h), D)
    best, bl, bh = cur, list(l), np.asarray(h).copy()
    for sw in range(sweeps):
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        L, H = list(l), np.asarray(h, dtype=np.int64).copy()
        u = rng.random()
        if u < 0.45:
            i, j = int(rng.integers(0, S)), int(rng.integers(0, S))
            if i == j or L[i] < 2:
                continue
            L[i] -= 1
            L[j] += 1
        elif u < 0.85:
            i = int(rng.integers(0, S))
            d = int(rng.integers(-8, 9))
            if d == 0 or not (0 <= H[i] + d <= D):
                continue
            H[i] += d
        else:
            i, j = int(rng.integers(0, S)), int(rng.integers(0, S))
            if i == j:
                continue
            H[i], H[j] = H[j], H[i]
        H2 = repara(L, H, N, D)
        if H2 is None:
            continue
        s = bound_de(expande(L, H2), D)
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T * max(best, 1), 1e-12)):
            l, h, cur = L, H2, s
            if cur < best:
                best, bl, bh = cur, list(L), H2.copy()
    w = expande(bl, bh)
    b, k, ok, mot = verifica(w.tolist(), D)
    assert ok, mot
    return float(b), bl, bh.tolist(), k


if __name__ == "__main__":
    SW = 80_000
    print("=" * 78)
    print("DEGRAUS largura variavel, n=%d D=%d, %d sweeps, 3 seeds" % (N, D, SW))
    print("  L156 band-limited 0.384310 | Haugland 0.380927")
    print("=" * 78)
    print("  %3s %7s %12s %12s %+10s %6s"
          % ("S", "params", "melhor", "mediana", "vs_L156", "seg"))
    res = []
    for S in (4, 6, 8, 12, 16, 24, 32):
        t0 = time.time()
        r = [anneal(S, SW, seed=s) for s in range(3)]
        v = sorted(x[0] for x in r)
        res.append((S, v[0], v[1], r[0]))
        print("  %3d %7d %12.9f %12.9f %+10.6f %6.0f"
              % (S, 2 * S - 1, v[0], v[1], v[0] - L156, time.time() - t0),
              flush=True)

    S, v, med, (b, bl, bh, k) = min(res, key=lambda r: r[1])
    print("\n  MELHOR S=%d: %.9f (mediana %.9f)" % (S, v, med))
    print("    vs band-limited 0.384310: %+.6f" % (v - L156))
    print("    vs Haugland    0.380927: %+.6f" % (v - REF2016))
    print("    lag=%d" % k)
    print("    larguras = %s (sum=%d)" % (bl, sum(bl)))
    print("    alturas/D = %s" % ["%.3f" % (x / D) for x in bh])
    print("  -> %s" % ("DEGRAUS BATEM band-limited por %+.6f" % (v - L156)
                       if v < L156 else
                       "degraus NAO batem band-limited (%+.6f) -- espaco fecha"
                       % (v - L156)))
