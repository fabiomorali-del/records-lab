"""TESTE DA RAMPA (L169): a forma medida vira familia geradora?

L169 mediu que o melhor w de degraus tem perfil de alturas quase-RAMPA
assimetrica (pico 0.935 no meio, blocos largos + transicoes finas). Pergunta
direta: **inicializar dessa forma e melhor que inicializar de h=1/2?**

Ao mesmo tempo, L168 mostrou que o otimo tem perfil de O_k DESIGUAL (buraco em
k=0,+-1). Se a rampa produz esse perfil, ela e' o membro que falta em L164.

CRITERIO DECLARADO ANTES (nao mudar depois):
  rampa+anneal < 0.384310 (band-limited, L156)  => rampa e' alavanca real
  rampa+anneal < 0.391372 (const+anneal, L155)  => rampa bate o baseline, mas
                                                   nao o band-limited
  caso contrario                                => rampa nao ajuda

CONTROLE OBRIGATORIO: anneal partindo de h=1/2 com MESMO orcamento e sementes.
Sem isso a comparacao e' invalida (L154).

Deterministico: orcamento por sweep. Aritmetica inteira.
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.overlap_spec import verifica

REF2016 = 0.3809268534330870
L156 = 0.384310208
L155 = 0.391372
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


def perfil_O(w, D, K=12):
    T = T_vec(w, D)
    Nn = len(w)
    O = 2.0 * T / (Nn * D * D)
    return O


def repara(w, N, D):
    """2*sum(w)=N*D com passos grandes, O(N)."""
    w = np.asarray(w, dtype=np.int64).copy()
    alvo = N * D // 2
    for _ in range(200):
        dif = alvo - int(w.sum())
        if dif == 0:
            return w
        prog = False
        for i in range(N):
            dif = alvo - int(w.sum())
            if dif == 0:
                break
            passo = int(np.clip(dif, -D, D))
            novo = int(np.clip(w[i] + passo, 0, D))
            if novo != w[i]:
                w[i] = novo
                prog = True
        if not prog:
            return None
    return w if int(w.sum()) == alvo else None


def rampa_assimetrica(N, D, seed=0, pico=0.62):
    """A forma de L169: sobe rapido, desce devagar -- mas SEMPRE em [0,1].

    Bug anterior: h = 0.5 + 0.5*f com f em [-0.5, 1.5] dava h ate' 1.25; o
    repara' empurrava 19 celulas a zero e criava um lag de overlap 0.75.
    Aqui a rampa e' reescalada para [0.02, 0.98] ANTES de virar w.
    """
    t = np.arange(N) / (N - 1)
    f = np.where(t < pico, t / pico, (1 - t) / (1 - pico))
    # f em [0,1]; mapeia para [0.02, 0.98] (sempre dentro da caixa)
    h = 0.02 + 0.96 * f
    h = np.round(h * 8) / 8              # poucos niveis: transicoes finas
    h = np.clip(h, 0.02, 0.98)
    w = np.round(h * D).astype(np.int64)
    return repara(w, N, D)


def rampa_blocos(N, D, seed=0, blocos=6):
    """Rampa assimetrica com poucos blocos largos (a forma exata de L169)."""
    rng = np.random.default_rng(seed)
    larg = [N // blocos] * blocos
    larg[0] += N - sum(larg)
    t = np.arange(blocos) / (blocos - 1)
    f = np.where(t < 0.6, t / 0.6, (1 - t) / 0.4)
    alt = 0.15 + 0.8 * f
    alt = np.clip(alt + rng.normal(0, 0.05, blocos), 0.02, 0.98)
    w = np.repeat(np.round(alt * D).astype(np.int64),
                  np.asarray(larg, dtype=np.int64))
    return repara(w, N, D)


def anneal(w0, D, sweeps, seed=0, T0=0.02, T1=1e-6, N=N):
    rng = np.random.default_rng(seed)
    w = np.array(w0, dtype=np.int64).copy()
    cur = int(T_vec(w, D).max())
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
        s = int(T_vec(w, D).max())
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T * max(best, 1), 1e-12)):
            cur = s
            if cur < best:
                best, best_w = cur, w.copy()
        else:
            w[a] += d
            w[b] -= d
    b, k, ok, mot = verifica(best_w.tolist(), D)
    assert ok, mot
    return float(b), best_w.tolist(), k


if __name__ == "__main__":
    SW = 80_000
    print("=" * 78)
    print("A RAMPA DE L169 VIRA ALAVANCA? n=%d D=%d, %d sweeps" % (N, D, SW))
    print("  band-limited 0.384310 | const+anneal 0.391372 | Haugland 0.380927")
    print("=" * 78)

    # ---- CONTROLE: const (baseline)
    print("\n  CONTROLE h=1/2:")
    w_const = repara(np.full(N, D // 2, dtype=np.int64), N, D)
    r = []
    for s in range(3):
        b, w, k = anneal(w_const, D, SW, seed=s)
        r.append(b)
        print("    seed=%d -> %.9f" % (s, b), flush=True)
    ctrl = min(r)

    # ---- RAMPA (duas variantes)
    print("\n  RAMPA (familia de L169):")
    res = {}
    for nome, ger in [("rampa_cont", lambda s: rampa_assimetrica(N, D, seed=s)),
                      ("rampa_bloco", lambda s: rampa_blocos(N, D, seed=s))]:
        r = []
        for s in range(3):
            w0 = ger(s)
            if w0 is None:
                print("    %s seed=%d: repara falhou" % (nome, s))
                continue
            b, w, k = anneal(w0, D, SW, seed=s)
            r.append(b)
            print("    %-11s seed=%d -> %.9f" % (nome, s, b), flush=True)
        if r:
            res[nome] = min(r)

    print("\n" + "=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print("  controle const+anneal : %.9f" % ctrl)
    for k, v in res.items():
        print("  %-21s : %.9f  (vs controle %+.6f, vs L156 %+.6f)"
              % (k, v, v - ctrl, v - L156))
    if res:
        best = min(res.values())
        print("\n  melhor rampa: %.9f" % best)
        print("  vs const+anneal (L155): %+.6f" % (best - ctrl))
        print("  vs band-limited (L156): %+.6f" % (best - L156))
        print("  -> %s" % ("RAMPA E' ALAVANCA (bate band-limited)"
                           if best < L156 else
                           ("rampa bate o controle mas nao o band-limited"
                            if best < ctrl else "rampa NAO ajuda")))
