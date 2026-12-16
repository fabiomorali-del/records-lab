"""C5 -- FAMILIA DE CORRELACAO LONGA (baixa frequencia). A tese do L171.

DERIVACAO EXATA QUE MOTIVOU (identidade verificada, nao aproximacao)
--------------------------------------------------------------------
Com s_i = 2 h_i - 1  (s in [-1,1], media ~0 pela condicao de massa):

      O_k = (1 - k/N) * (1 - R_k) / 2,        R_k = E[s_i s_{i+k}]

Equivalente:  O_k = (1 - k/N) * d_k,  d_k = fracao de posicoes onde s difere
de si mesmo deslocado de k. Ou seja C5 e' um problema de AUTOCORRELACAO DE
SEQUENCIA BALANCEADA.

MEDIDO no Haugland (N=51): R_k vai de +0.20705 (k=2) a -0.29515 (k=21),
cruzando zero em k ~ 12. Comprimento de correlacao ~ N/2. Isso significa que a
sequencia otima tem apenas ~2-3 "ondas" ao longo do intervalo.

TODAS as familias que testei antes tem correlacao CURTA:
  iid ........................ R_k ~ 0 para k>0      -> O_k -> 0.5 (L162)
  ruido suavizado gaussiano .. R_k decai em ~L k      -> maximo interno (L165)
  periodicas ................. R_k oscila             -> 1.0 (L142)

NENHUMA tem correlacao LONGA e monotona decrescente, que e' o que o Haugland
mostra. Esta familia e' o teste direto da tese:

  h_i = 1/2 + (A/2) * cos(pi * theta * (i + 1/2) / N)

  theta pequeno  -> poucas ondas -> correlacao longa
  A=0            -> h constante  -> bound 0.5 (CONTROLE)

EXPERIMENTO FALSIFICAVEL
  metrica : bound exato (Fraction)
  baseline: 0.4809 (familia variancia x suavidade, L165) | 0.5 (constante)
  sucesso : bound < 0.4809 -> correlacao longa e' a alavanca
  negativo: >= 0.4809     -> comprimento de correlacao nao e' o eixo
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_suave import repara


def mede(w, D):
    N = len(w)
    mx = None
    for k in range(0, N):
        T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        if mx is None or T > mx:
            mx = T
    return mx


def R_de(w, D, k):
    N = len(w)
    h = np.array([x / D for x in w])
    s = 2 * h - 1
    return float(np.mean(s[:N - k] * s[k:]))


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    print("=" * 100)
    print(f"C5 -- FAMILIA DE CORRELACAO LONGA.  N={N}  D={D}")
    print("=" * 100)
    print("  identidade: O_k = (1-k/N)(1-R_k)/2 ;  Haugland tem R_2=+0.207, R_21=-0.295")
    print("  baseline: 0.4809 (variancia x suavidade) | 0.5 (constante/iid)")
    print()

    # CONTROLE: A=0 -> constante
    w0 = repara([D // 2] * N, N, D)
    b0 = mede(w0, D)
    b0v, _, ok0, _ = OS.verifica(w0, D)
    print(f"  [CONTROLE] A=0 (constante): bound={float(b0v):.12f} "
          f"{'OK' if abs(float(b0v)-0.5)<1e-12 else 'FALHOU'}")
    print()

    print(f"  {'A':>5} {'theta':>7} {'R_2':>9} {'R_12':>9} {'R_21':>9} "
          f"{'E[h^2]':>9} {'bound':>11} {'vs .4809':>10}")
    print("  " + "-" * 78)
    linhas = []
    melhor = (2.0, None)
    for A in (0.4, 0.7, 1.0):
        for theta in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
            i = np.arange(N)
            h = 0.5 + (A / 2.0) * np.cos(np.pi * theta * (i + 0.5) / N)
            h = np.clip(h, 0.0, 1.0)
            w = repara([int(round(float(x) * D)) for x in h], N, D)
            if w is None:
                continue
            bv, kv, okv, _ = OS.verifica(w, D)
            if not okv:
                continue
            R2 = R_de(w, D, 2) if N > 2 else 0.0
            R12 = R_de(w, D, 12) if N > 12 else 0.0
            R21 = R_de(w, D, 21) if N > 21 else 0.0
            E2 = sum((w[j] / D) ** 2 for j in range(N)) / N
            print(f"  {A:>5.1f} {theta:>7.1f} {R2:>+9.5f} {R12:>+9.5f} "
                  f"{R21:>+9.5f} {E2:>9.5f} {float(bv):>11.7f} "
                  f"{float(bv)-0.4809:>+10.7f}")
            linhas.append({"A": A, "theta": theta, "R_2": R2, "R_12": R12,
                           "R_21": R21, "E_h2": float(E2),
                           "bound": float(bv), "lag": kv})
            if float(bv) < melhor[0]:
                melhor = (float(bv), (A, theta))
    print()
    b, par = melhor
    print("=" * 100)
    print("RESULTADO")
    print("=" * 100)
    print(f"  melhor bound : {b:.7f}   em (A, theta) = {par}")
    print(f"  vs variancia x suavidade (0.4809): {b - 0.4809:+.7f}")
    print(f"  vs constante/iid (0.5)           : {b - 0.5:+.7f}")
    print(f"  gap para o recorde (0.380855628) : {b - 0.380855628:+.7f}")
    if b < 0.4809 - 1e-9:
        print("  >>> CORRELACAO LONGA BATE A FAMILIA ANTERIOR. Comprimento de")
        print("      correlacao ~N/2 e' o eixo que faltava (tese do L171).")
    else:
        print("  >>> familia cosseno NAO bateu. Ver se o R_k alcancou a forma do")
        print("      Haugland (+0.207 -> -0.295): se nao alcancou, o problema e'")
        print("      que um unico cosseno nao produz essa curva.")
    os.makedirs("results", exist_ok=True)
    json.dump(linhas, open(f"results/overlap_longa_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_longa_n{N}.json")


if __name__ == "__main__":
    main()
