"""C5 -- TRANSPOR A SIMETRIA SKEW (LABS) PARA O OVERLAP DE ERDOS.

O QUE E' (do dominio vizinho)
-----------------------------
O problema irmao de C5 e' LABS (Low Autocorrelation Binary Sequence):
    min E(s) = sum_{k=1}^{N-1} C_k(s)^2,  C_k = sum_{i<N-k} s_i s_{i+k}
C5 e' a versao MINIMAX: min max_k D_k/N, D_k = (N-k - S_k)/2.
A literatura de LABS descobriu empiricamente que as melhores sequencias sao
SKEW-SYMMETRIC:
    s_{N-1-i} = (-1)^i s_i        (N par)
Isto NAO e' palindromia nem anti-simetria trivial: e' anti-simetria com
alternancia. Muda o numero de graus de liberdade de N para N/2 e o espaco de
busca de 2^N para 2^{N/2}. Para LABS isso e' o que permite chegar a N~100.

PERGUNTA: skew-symmetric e' classe boa para C5 (minimax) tambem?
C5 e' dominado pelo PLATO (L199: empilhar lags ativos), nao pela soma de
quadrados. Uma simetria que satura a soma pode nao saturar o maximo.

TESTE (verificador racional, D=10^6, mesma convencao de sempre):
  1. Construir 0/1 skew-symmetric balanceadas para N par, medir bound C5.
  2. Comparar com 0/1 palindromicas (L218: so em N=0 mod 4) e com aleatorias.
  3. Busca local (recozimento) dentro da classe skew-symmetric.
  4. Ver o PERFIL: skew-symmetric tem plato? quantos lags ativos?
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_val, O_all


def skew_from_half(v):
    """v = s_0..s_{N/2-1}; s_{N-1-i} = (-1)^i s_i."""
    M = len(v)
    s = np.empty(2 * M, dtype=float)
    s[:M] = v
    for i in range(M):
        s[2 * M - 1 - i] = ((-1.0) ** i) * v[i]
    return s


def h_to_s(h):
    return 2.0 * np.asarray(h, dtype=float) - 1.0


def bound_of_s(s, D=10 ** 6):
    N = len(s)
    h = (1.0 + s) / 2.0
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    if w is None:
        return None, None
    bv, kv, ok, _ = OS.verifica(w, D)
    return float(bv), kv


def perfil(s):
    N = len(s)
    h = (1.0 + s) / 2.0
    o, ks = O_all(h)
    m = o.max()
    at = sorted(ks[i] for i in range(len(ks)) if o[i] > m - 1e-9)
    return float(m), len(at), at


def main():
    print("=" * 100)
    print("C5 -- SIMETRIA SKEW (do LABS) como classe de construcao")
    print("=" * 100)
    rng = np.random.default_rng(2024)

    print("  [1] EXISTE 0/1 skew-symmetric BALANCEADA?")
    print(f"      {'N':>4} {'sum s':>8} {'balanceada?':>12} {'bound':>13}")
    existe = {}
    for N in (12, 16, 20, 24, 30, 36, 40, 50, 52, 64):
        M = N // 2
        # skew 0/1: s_i em {-1,+1}, s_{N-1-i} = (-1)^i s_i
        # sum s = sum_i [v_i + (-1)^i v_i]
        # para i par: 2 v_i ; i impar: 0
        # => sum s = 2 * sum_{i par} v_i   (sempre multiplo de 2, e no maximo 2*ceil(M/2))
        achou = None
        for _ in range(2000):
            v = rng.choice([-1.0, 1.0], M)
            s = skew_from_half(v)
            if abs(s.sum()) < 1e-12:
                achou = s
                break
        if achou is None:
            print(f"      {N:>4} {'--':>8} {'NENHUMA':>12} {'':>13}")
            existe[N] = False
            continue
        b, k = bound_of_s(achou)
        print(f"      {N:>4} {achou.sum():>8.1f} {'SIM':>12} {b:>13.9f}")
        existe[N] = True
    print()

    print("  [2] BUSCA LOCAL EM SKEW (recozimento em M=N/2 bits, N=52)")
    N = 52
    M = N // 2
    best = (9.0, None)
    for rein in range(8):
        # inicializa balanceada
        for _ in range(1000):
            v = rng.choice([-1.0, 1.0], M)
            s = skew_from_half(v)
            if abs(s.sum()) < 1e-12:
                break
        cur = float(O_all((1 + s) / 2)[0].max())
        T = 0.02
        for it in range(4000):
            j = rng.integers(0, M)
            v2 = v.copy()
            v2[j] *= -1
            s2 = skew_from_half(v2)
            novo = float(O_all((1 + s2) / 2)[0].max())
            if novo < cur or rng.random() < np.exp(-(novo - cur) / T):
                v, cur, s = v2, novo, s2
            T *= 0.999
        if cur < best[0]:
            best = (cur, s.copy())
        print(f"      rein {rein}: {cur:.9f}")
    print(f"      MELHOR skew N=52: {best[0]:.9f}")
    print(f"      melhor em N=52: {best[0]:.9f}  (sum s = {best[1].sum():.4f})")
    m, nat, at = perfil(best[1])
    print(f"      perfil: max={m:.9f}  #ativos={nat}  ativos={at[:12]}")
    print()

    print("  [3] COMPARACAO no mesmo N=52")
    print("      skew N=52 (melhor):     ", f"{b:.9f}")
    # palindromica 0/1 (L218: existe em N=52)
    bp = (9.0, None)
    for _ in range(3000):
        v = rng.integers(0, 2, N // 2)
        h = np.r_[v, v[::-1]].astype(float)
        if h.sum() != N / 2:
            continue
        o, ks = O_all(h)
        if o.max() < bp[0]:
            bp = (float(o.max()), h.copy())
    print(f"      palindromica 0/1 N=52:   {bp[0]:.9f}  (aleatoria)")
    print(f"      Haugland (N=51, frac):   0.380926853")
    print(f"      cosseno (limite cont.):  0.392373428")
    print()

    print("  [4] O PERFIL SKEW TEM PLATO? (L199: o otimo empilha lags ativos)")
    for nome, s in (("skew", best[1]),):
        m, nat, at = perfil(s)
        print(f"      {nome}: max={m:.9f}  #ativos={nat}")
        print(f"      ativos: {at}")
    print()
    print("=" * 100)
    print("  LEITURA: se skew der bound < 0.3924 (nossa familia cosseno) ou")
    print("  chegar perto de 0.3809 com N/2 bits, e' classe nova para C5.")
    print("  Se der pior, o minimax (plato) e' incompativel com a simetria que")
    print("  satura a soma de quadrados -- registro como incompatibilidade.")
    print("=" * 100)

    os.makedirs("results", exist_ok=True)
    json.dump({"existe_skew_01": existe,
               "melhor_skew_N52": float(best[0]), "melhor_palind_N52": float(bp[0]),
               "perfil_skew": {"max": m, "n_ativos": nat, "ativos": at},
               "skew_best_h": [float(x) for x in (1 + best[1]) / 2]},
              open("results/overlap_skew.json", "w"), indent=1)
    print("\n  gravado: results/overlap_skew.json")


if __name__ == "__main__":
    main()
