"""O TESTE QUE L170 CONCLUIU: movimento nos COEFICIENTES vs nas CELULAS.

L170: quatro mecanismos com movimento "swap de par" convergem todos para ~0.392.
Band-limited (12 coeficientes de Fourier) chega a 0.3843 e e' o unico que escapa.
Hipotese: o atrator e' do MOVIMENTO. Logo, partir do MESMO w e otimizar os
coeficientes de Fourier (que mudam todas as celulas de uma vez) deve escapar.

DESENHO EXPERIMENTAL (pareado, o que faltava em L169):
  (A) baseline : otimiza w direto por swap, 80k sweeps
  (B) coefs    : projeta w em K cossenos, otimiza os K coeficientes, reconstroi
  Mesmas sementes, mesmo orcamento de AVALIACOES (nao de tempo).
  Metrica: max_k O_k do w final, verificado pelo arbitro exato.

CONTROLE CRITICO: (B) tem de reproduzir o proprio w quando os coeficientes
nao mudam -- senao a projecao/reconstrucao ja' perde informacao e a comparacao
e' invalida. Reporto o erro de reconstrucao.

CRITERIO DECLARADO ANTES: (B) < (A) => movimento importa (confirma L170).
                            (B) >= (A) => movimento NAO e' o gargalo.
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.overlap_spec import verifica

N, D = 51, 1000
REF2016 = 0.3809268534330870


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


def bnd(w, D):
    return int(T_vec(w, D).max())


def repara(w, N, D):
    w = np.asarray(w, dtype=np.int64).copy()
    alvo = N * D // 2
    for _ in range(300):
        dif = alvo - int(w.sum())
        if dif == 0:
            return w
        prog = False
        for i in range(N):
            dif = alvo - int(w.sum())
            if dif == 0:
                break
            novo = int(np.clip(w[i] + int(np.clip(dif, -D, D)), 0, D))
            if novo != w[i]:
                w[i] = novo
                prog = True
        if not prog:
            return None
    return w if int(w.sum()) == alvo else None


# ---------- base de cossenos: so' os que preservam a media (j>=1) ----------
def base_cos(N, J):
    x = (np.arange(N) + 0.5) * (2.0 / N)
    return np.stack([np.cos(j * np.pi * x / 2.0) for j in J], axis=1)  # (N,|J|)


def projeta(w, D, J):
    """h = w/D ; coefs por minimos quadrados sobre a base de cossenos."""
    B = base_cos(len(w), J)
    h = np.asarray(w, dtype=float) / D
    coefs, *_ = np.linalg.lstsq(B, h - 0.5, rcond=None)
    return coefs


def reconstroi(coefs, N, D, J):
    B = base_cos(N, J)
    h = 0.5 + B @ coefs
    h = np.clip(h, 0.0, 1.0)
    w = np.round(h * D).astype(np.int64)
    return repara(w, N, D)


def anneal_swap(w0, D, evals, seed=0, T0=0.02, T1=1e-6):
    rng = np.random.default_rng(seed)
    w = np.array(w0, dtype=np.int64).copy()
    N = w.size
    cur = bnd(w, D)
    best, best_w = cur, w.copy()
    step_max = max(1, D // 4)
    for ev in range(evals):
        T = T0 * (T1 / T0) ** (ev / max(evals - 1, 1))
        i, j = int(rng.integers(0, N)), int(rng.integers(0, N))
        if i == j:
            continue
        cij = min(int(w[i]), D - int(w[j]))
        cji = min(int(w[j]), D - int(w[i]))
        cap = max(cij, cji)
        if cap <= 0:
            continue
        d = int(rng.integers(1, min(cap, step_max) + 1))
        a, b = (i, j) if cij >= cji else (j, i)
        w[a] -= d
        w[b] += d
        s = bnd(w, D)
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T * max(best, 1), 1e-12)):
            cur = s
            if cur < best:
                best, best_w = cur, w.copy()
        else:
            w[a] += d
            w[b] -= d
    return best_w


def anneal_coefs(w0, D, evals, J, seed=0, T0=0.02, T1=1e-6, sigma=0.02):
    """Otimiza os |J| coeficientes; cada passo muda TODAS as celulas."""
    rng = np.random.default_rng(seed)
    N = len(w0)
    coefs = projeta(w0, D, J)
    w = reconstroi(coefs, N, D, J)
    if w is None:
        return None, None
    cur = bnd(w, D)
    best, best_c, best_w = cur, coefs.copy(), w.copy()
    for ev in range(evals):
        T = T0 * (T1 / T0) ** (ev / max(evals - 1, 1))
        c2 = coefs.copy()
        i = int(rng.integers(0, len(c2)))
        c2[i] += rng.normal(0, sigma)
        w2 = reconstroi(c2, N, D, J)
        if w2 is None:
            continue
        s = bnd(w2, D)
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T * max(best, 1), 1e-12)):
            coefs, cur = c2, s
            if cur < best:
                best, best_c, best_w = cur, c2.copy(), w2.copy()
    b, k, ok, mot = verifica(best_w.tolist(), D)
    assert ok, mot
    return float(b), best_c


if __name__ == "__main__":
    EV = 40_000
    w_const = repara(np.full(N, D // 2, dtype=np.int64), N, D)
    print("=" * 78)
    print("MOVIMENTO: swap de celulas vs perturbacao de coeficientes")
    print("  n=%d D=%d | %d avaliacoes | band-limited 0.384310" % (N, D, EV))
    print("=" * 78)

    # controle de reconstrucao
    print("\n  [controle] erro de projecao+reconstrucao (deve ser pequeno):")
    for J in ([2, 4, 6, 8, 10, 12], list(range(1, 13))):
        c = projeta(w_const, D, J)
        w2 = reconstroi(c, N, D, J)
        err = 0 if w2 is None else float(np.abs(w2 - w_const).max())
        print("    |J|=%2d  max|w_rec - w| = %5.1f  (D=%d)  bound_rec=%.6f"
              % (len(J), err, D, 0 if w2 is None else 2.0 * bnd(w2, D) / (N * D * D)))

    print("\n  (A) swap de celulas:")
    A = []
    for s in range(3):
        t0 = time.time()
        w = anneal_swap(w_const, D, EV, seed=s)
        b, k, ok, mot = verifica(w.tolist(), D)
        assert ok, mot
        A.append(float(b))
        print("    seed=%d -> %.9f  (%.0fs)" % (s, float(b), time.time() - t0),
              flush=True)

    print("\n  (B) coeficientes de Fourier (movimento global):")
    B_ = {}
    for J in ([2, 4, 6, 8, 10, 12], list(range(2, 26, 2))):
        r = []
        t0 = time.time()
        for s in range(3):
            b, c = anneal_coefs(w_const, D, EV, J, seed=s)
            if b is not None:
                r.append(b)
        if r:
            B_[tuple(J)] = min(r)
            print("    |J|=%2d -> %.9f  (%.0fs)"
                  % (len(J), min(r), time.time() - t0), flush=True)

    print("\n" + "=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print("  (A) swap de celulas : %.9f" % min(A))
    for J, v in B_.items():
        print("  (B) coefs |J|=%2d  : %.9f  (vs A %+.6f)"
              % (len(J), v, v - min(A)))
    if B_:
        bb = min(B_.values())
        print("\n  melhor (B): %.9f" % bb)
        print("  diferenca (B - A) = %+.9f" % (bb - min(A)))
        print("  -> %s" % ("MOVIMENTO IMPORTA (B escapa do atrator)"
                           if bb < min(A) else
                           "movimento NAO e' o gargalo (A>=B)"))
