"""C5 -- FAMILIA DE FOURIER DE POUCOS MODOS (correlacao longa com forma controlavel).

ESTADO (medido e verificado)
----------------------------
  identidade exata:  O_k = (1 - k/N)(1 - R_k)/2,  s = 2h - 1, R_k = E[s_i s_{i+k}]
  Haugland (N=51): R_2 = +0.20705 ... R_21 = -0.29515 (cruzando zero em k~12)
                   => comprimento de correlacao ~ N/2
  nossa familia cosseno (A=0.7, theta=2.0), N=101..801, D=1e5..1e7:
        bound = 0.39568  ESTAVEL, dois caminhos independentes com div = 0
  baseline anterior (variancia x suavidade): 0.4809
  recorde: 0.380855628

O QUE FALTA: a familia de 2 parametros e' rigida. Um cosseno nao produz a curva
R_k do Haugland (que cai suavemente de +0.207 a -0.295). A generalizacao
natural e' uma SERIE DE FOURIER TRUNCADA:

    h_i = 1/2 + (1/2) * sum_{j=1..K} a_j cos(pi * j * (i+1/2) / N)

com K pequeno (2-4) e coeficientes a_j. Isso e' exatamente "poucas ondas" =
correlacao longa, com a FORMA controlada pelos a_j. K=1 reduz ao cosseno ja'
medido (controle interno).

CONTROLE (regra 4): K=1, a_1=0.7 tem de reproduzir 0.39568 (o valor ja' medido
acima). Se nao reproduzir, a implementacao da serie esta' errada e nenhum numero
novo vale.

EXPERIMENTO FALSIFICAVEL
  metrica : bound exato (Fraction), N=201 D=1e6
  baseline: 0.395679 (cosseno simples)  |  0.4809 (familia anterior)
  sucesso : bound < 0.395679 -> mais modos melhoram; a FORMA de R_k e' a alavanca
  negativo: >= 0.395679 -> um modo ja' e' o otimo desta familia
"""

import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_suave import repara


def perfil(w, D):
    N = len(w)
    mx = None
    km = None
    for k in range(0, N):
        T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        if mx is None or T > mx:
            mx, km = T, k
    return mx, km


def Rk(w, D, k):
    N = len(w)
    h = np.array([x / D for x in w])
    s = 2 * h - 1
    return float(np.mean(s[:N - k] * s[k:]))


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    print("=" * 100)
    print(f"C5 -- FOURIER DE POUCOS MODOS.  N={N}  D={D}")
    print("=" * 100)
    i = np.arange(N)
    base = np.pi * (i + 0.5) / N

    # ---------- CONTROLE: K=1, a=[0.7] tem de reproduzir 0.39568
    h = 0.5 + 0.35 * np.cos(2.0 * base)
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    bv, kv, okv, _ = OS.verifica(w, D)
    print(f"  [CONTROLE] K=1, theta=2.0 : bound={float(bv):.9f} lag*={kv}")
    print(f"             esperado ~0.39568  "
          f"{'OK' if abs(float(bv)-0.395679)<1e-4 else 'FALHOU -- abortar'}")
    if abs(float(bv) - 0.395679) > 1e-4:
        return
    print()

    linhas = []
    melhor = (float(bv), {"K": 1, "a": [0.7], "th": [2.0]})

    # ---------- K=1 fino: theta em torno de 2.0, A em torno de 0.7
    print("  K=1 -- varredura fina (theta x A)")
    print(f"  {'A':>5} {'theta':>6} {'bound':>11} {'lag*':>5}")
    print("  " + "-" * 32)
    for A in (0.60, 0.65, 0.70, 0.75, 0.80):
        for th in (1.7, 1.85, 2.0, 2.15, 2.3):
            h = 0.5 + (A / 2.0) * np.cos(th * base)
            h = np.clip(h, 0.0, 1.0)
            w = repara([int(round(float(x) * D)) for x in h], N, D)
            if w is None:
                continue
            b2, k2, ok2, _ = OS.verifica(w, D)
            if not ok2:
                continue
            b2 = float(b2)
            linhas.append({"K": 1, "A": A, "theta": th, "bound": b2})
            if b2 < melhor[0]:
                melhor = (b2, {"K": 1, "a": [A], "th": [th]})
            print(f"  {A:>5.2f} {th:>6.2f} {b2:>11.7f} {k2:>5}")
    print()

    # ---------- K=2: dois modos
    print("  K=2 -- dois modos: a1*cos(1) + a2*cos(2)")
    print(f"  {'a1':>6} {'a2':>6} {'bound':>11} {'lag*':>5} {'vs K=1':>10}")
    print("  " + "-" * 44)
    for a1, a2 in itertools.product((0.5, 0.7, 0.9), (-0.5, -0.3, -0.1, 0.1, 0.3)):
        h = 0.5 + 0.5 * (a1 * np.cos(base) + a2 * np.cos(2 * base))
        h = np.clip(h, 0.0, 1.0)
        w = repara([int(round(float(x) * D)) for x in h], N, D)
        if w is None:
            continue
        b2, k2, ok2, _ = OS.verifica(w, D)
        if not ok2:
            continue
        b2 = float(b2)
        linhas.append({"K": 2, "a1": a1, "a2": a2, "bound": b2})
        marca = ""
        if b2 < melhor[0]:
            melhor = (b2, {"K": 2, "a": [a1, a2], "th": [1.0, 2.0]})
            marca = " <<"
        print(f"  {a1:>6.2f} {a2:>6.2f} {b2:>11.7f} {k2:>5} "
              f"{b2-float(bv):>+10.7f}{marca}")
    print()

    # ---------- K=3
    print("  K=3 -- tres modos (busca em grade grossa)")
    print(f"  {'a':>24} {'bound':>11} {'lag*':>5}")
    print("  " + "-" * 44)
    for a1, a2, a3 in itertools.product((0.6, 0.8), (-0.4, -0.2), (-0.3, 0.0, 0.3)):
        h = 0.5 + 0.5 * (a1 * np.cos(base) + a2 * np.cos(2 * base)
                         + a3 * np.cos(3 * base))
        h = np.clip(h, 0.0, 1.0)
        w = repara([int(round(float(x) * D)) for x in h], N, D)
        if w is None:
            continue
        b2, k2, ok2, _ = OS.verifica(w, D)
        if not ok2:
            continue
        b2 = float(b2)
        linhas.append({"K": 3, "a1": a1, "a2": a2, "a3": a3, "bound": b2})
        marca = ""
        if b2 < melhor[0]:
            melhor = (b2, {"K": 3, "a": [a1, a2, a3], "th": [1.0, 2.0, 3.0]})
            marca = " <<"
        print(f"  {a1:>7.2f} {a2:>7.2f} {a3:>7.2f} {b2:>11.7f} {k2:>5}{marca}")
    print()

    b, par = melhor
    print("=" * 100)
    print("RESULTADO")
    print("=" * 100)
    print(f"  melhor bound : {b:.9f}   config = {par}")
    print(f"  vs cosseno simples (0.395679): {b - 0.395679:+.9f}")
    print(f"  vs familia anterior (0.4809) : {b - 0.4809:+.7f}")
    print(f"  gap para o recorde           : {b - 0.380855628:+.9f}")
    if b < 0.395679 - 1e-6:
        print("  >>> MAIS MODOS MELHORAM. A forma de R_k e' a alavanca, e a")
        print("      familia de Fourier e' o parametro certo para controla-la.")
    else:
        print("  >>> um modo ja' e' otimo nesta familia; adicionar modos nao ajuda")
        print("      (a restricao que morde e' outra: ver L167, Cauchy-Schwarz).")
    os.makedirs("results", exist_ok=True)
    json.dump(linhas, open(f"results/overlap_fourier_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_fourier_n{N}.json")


if __name__ == "__main__":
    main()
