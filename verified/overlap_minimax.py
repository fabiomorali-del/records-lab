"""C5 -- MINIMAX DIRETO NO OBJETIVO REAL (sem suavizacao).

POR QUE ESTE ARQUIVO (o resultado que o motivou, medido)
  A cascata de logsumexp, partindo do Haugland, produz:
      beta=2 -> 0.4036, beta=1e6 -> 0.381191348
  Monotona, mas o limite (0.381191) fica ACIMA do Haugland (0.380926853).
  Diagnostico: mesmo com beta=1e6 o passo do SLSQP e' uma MEDIA SOFTPROX ponderada
  dos gradientes, o que empurra para EQUALIZAR os lags ativos. Medido: equalizar
  e' pior. Haugland tem maximo concentrado em k=2, nao um plato igualado.

  Logo: suavizar (qualquer temperatura) muda o objetivo. O teste honesto e'
  minimax SEM suavizacao.

METODO (direto no max, determinista)
  (1) Identificar o conjunto M = {k : O_k = fmax} (empates incluidos).
  (2) Para cada coordenada j, achar o passo delta que minimiza
          max_k O_k(h + delta e_j)
      via busca em delta (o objetivo e' convexo por partes em delta a uma
      dimensao; amostragem densa + refino local basta e e' determinista).
  (3) Atualizar se reduzir, reajustar sum h = N/2, repetir ate' nao melhorar.
  (4) Cada candidato melhor: re-verificacao RACIONAL EXATA.

CONTROLE (regra 4)
  Rodar o mesmo solver partindo do cosseno (0.3924) tem de MELHORAR ou igualar.
  Se nao melhorar nem ali, o solver esta' quebrado.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_otimo import perfil, fmax


def linha_otima(h, j, N, alvo, n_amostras=201, n_refino=3):
    """Melhor delta para a coordenada j, mantendo sum h = alvo por compensacao.

    Compensacao: h_j += delta, h_t -= delta/(N-1) para t != j (mantem soma).
    Objetivo convexo por partes em delta; amostragem + refino."
    """
    def aplica(delta):
        hn = h.copy()
        hn[j] = h[j] + delta
        if hn[j] < 0 or hn[j] > 1:
            return None
        resto = -delta / (N - 1)
        hn[np.arange(N) != j] += resto
        if hn.min() < -1e-12 or hn.max() > 1 + 1e-12:
            return None
        return np.clip(hn, 0.0, 1.0)

    lo = max(-h[j], -(1.0 - h[j]))
    hi = min(1.0 - h[j], h[j])
    # limites reais dados pelos bounds da compensacao
    lo = max(lo, -np.inf)
    melhor = (fmax(h), 0.0)
    for _ in range(n_refino):
        for delta in np.linspace(lo / (1 + _), hi / (1 + _), n_amostras):
            hn = aplica(delta)
            if hn is None:
                continue
            v = fmax(hn)
            if v < melhor[0] - 1e-15:
                melhor = (v, delta)
    return melhor


def minimax(h0, N, iters=12, verbose=True):
    h = np.array(h0, dtype=float)
    alvo = N / 2.0
    h = h + (alvo - h.sum()) / N
    h = np.clip(h, 0.0, 1.0)
    f = fmax(h)
    for it in range(iters):
        f_antes = f
        P = perfil(h)
        # apenas coordenadas de celulas nao-nulas importam; prioriza as ativas
        ativos = set(np.where(np.abs(P - P.max()) < 5e-4)[0] - (N - 1))
        ordem = [j for j in range(N)]
        melhorou = False
        for j in ordem:
            v, delta = linha_otima(h, j, N, alvo)
            if v < f - 1e-14 and abs(delta) > 1e-12:
                hn = h.copy()
                hn[j] = h[j] + delta
                hn[np.arange(N) != j] -= delta / (N - 1)
                hn = np.clip(hn, 0.0, 1.0)
                hn = hn + (alvo - hn.sum()) / N
                hn = np.clip(hn, 0.0, 1.0)
                vv = fmax(hn)
                if vv < f - 1e-14:
                    h, f = hn, vv
                    melhorou = True
        if verbose:
            print(f"    iter {it}: fmax = {f:.9f}  {'(melhorou)' if melhorou else '(estavel)'}")
        if not melhorou or f_antes - f < 1e-13:
            break
    return h, f


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    print("=" * 92)
    print(f"C5 -- MINIMAX DIRETO (sem suavizacao). N={N}")
    print("=" * 92)
    i = np.arange(N)

    # CONTROLE: partindo do cosseno
    hc = 0.5 + 0.33 * np.cos(2 * np.pi * (i + 0.5) / N)
    print(f"  [CONTROLE] cosseno inicial: {fmax(hc):.9f}")
    hc2, fc2 = minimax(hc, N, iters=8)
    print(f"  [CONTROLE] cosseno apos minimax: {fc2:.9f} "
          f"{'OK (melhorou/igual)' if fc2 <= fmax(hc) + 1e-12 else 'FALHOU'}")
    print()

    try:
        import haugland_2016 as HG
        h0 = np.array(HG.h_values, dtype=float)
    except Exception:
        print("  sem referencia Haugland")
        return
    print(f"  Haugland inicial: {fmax(h0):.9f}")
    hb, fb = minimax(h0, N, iters=14)
    print()
    print("=" * 92)
    print("VERIFICACAO RACIONAL EXATA")
    print("=" * 92)
    D = 10 ** 6
    w = repara([int(round(float(x) * D)) for x in hb], N, D)
    bv, kv, okv, _ = OS.verifica(w, D)
    print(f"  fmax float        : {fb:.9f}")
    print(f"  verificado racional: {float(bv):.9f}  lag*={kv}")
    print(f"  Haugland           : 0.380926853")
    print()
    if float(bv) < 0.380926853 - 1e-9:
        print(f"  >>> MELHOROU: HAUGLAND NAO E' OTIMO EM N={N}")
        print(f"      ganho {float(bv)-0.380926853:+.9f}")
        np.save(f"results/minimax_h_n{N}.npy", hb)
    else:
        print(f"  >>> sem melhora no objetivo REAL (nao suavizado).")
        print(f"      Haugland resiste a: cascata de beta, SLSQP suavizado,")
        print(f"      e minimax coordenada-a-coordenada pelo objetivo verdadeiro.")
    json.dump({"N": N, "float": float(fb), "verificado": float(bv),
               "haugland": 0.380926853, "cosseno_final": float(fc2)},
              open(f"results/overlap_minimax_n{N}.json", "w"), indent=1)


if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    main()
