"""C5 -- LIMITE INFERIOR CERTIFICADO por dualidade (dupla LP) sobre o cone de Bochner.

O QUE MUDOU EM RELACAO A overlap_teto.py
----------------------------------------
Aquele LP forcava sum_j c_j = 1, isto e' E[s^2] = 1, isto e' s em {+-1},
isto e' h em {0,1} (conjuntos indicadores). O RECORDE nao e' indicador --
usa alturas gerais. Para h geral com media 1/2:

    s = 2h - 1  em [-1,1],  E[s] = 0,  rho_0 = E[s^2] <= 1  LIVRE
    rho_k = sum_{j>=1} c_j cos(2 pi j k / N),   c_j >= 0,   sum c_j = rho_0 <= 1

E O_k = (1 - k/N)(1 - rho_k)/2  (identidade exata, L171).

LEITURA: a relaxacao de Bochner e' um SUPERCONJUNTO de todas as correlacoes
realizaveis -> o minimo sobre ela e' um LIMITE INFERIOR do otimo verdadeiro.

O DUAL (isto e' o que produz certificado, nao so' numero)
----------------------------------------------------------
Para quaisquer pesos lambda_k >= 0 com sum_k lambda_k = 1:

    max_k O_k  >=  sum_k lambda_k O_k
               =  (1/2)[ sum_k lambda_k (1-k/N)
                         - sum_j c_j A_j(lambda) ]

com  A_j(lambda) = sum_k lambda_k (1-k/N) cos(2 pi j k / N).

Se A_j(lambda) <= B para todo j >= 1, entao (usando sum c_j <= 1)

    max_k O_k  >=  (1/2)[ sum_k lambda_k (1-k/N) - B ]   ==:  L(lambda)

Logo L(lambda) e' um limite inferior VALIDO para qualquer construcao. Escolher
lambda que maximiza L(lambda) e' o dual do LP. O certificado e' o vetor lambda,
verificavel em O(N * J) por qualquer terceiro.

COMPARAR COM O QUE SE SABE
    lower bounds publicados: 0.379005 (White), 0.380552 (Station), 0.38055925
    upper bounds:            0.380855628 (recorde)
    nossa melhor construcao: 0.3923736
"""

import json
import sys

import numpy as np
from scipy.optimize import linprog


def lp_geral(N, J):
    """LP para h GERAL: sum c_j <= 1 livre. Devolve (M, c, lambda_dual)."""
    k = np.arange(1, N)
    q = 1.0 - k / float(N)
    j = np.arange(1, J + 1)
    C = np.cos(2 * np.pi * np.outer(k, j) / N)      # (N-1) x J

    # variaveis: [c_1..c_J, M]
    nv = J + 1
    c_obj = np.zeros(nv)
    c_obj[-1] = 1.0

    # (1-k/N)/2 (1 - sum c C) - M <= 0
    A_ub = np.zeros((len(k), nv))
    A_ub[:, :J] = -0.5 * q[:, None] * C
    A_ub[:, -1] = -1.0
    b_ub = -0.5 * q

    # sum c_j <= 1  (rho_0 <= 1)
    A_ub2 = np.zeros((1, nv))
    A_ub2[0, :J] = 1.0
    b_ub2 = np.array([1.0])

    A = np.vstack([A_ub, A_ub2])
    b = np.concatenate([b_ub, b_ub2])
    bounds = [(0.0, None)] * J + [(None, None)]
    res = linprog(c_obj, A_ub=A, b_ub=b, bounds=bounds, method="highs")
    if not res.success:
        return None
    M = res.x[-1]
    c = res.x[:J]
    # multiplicadores das restricoes por lag (as primeiras N-1 linhas)
    lam = np.array(res.ineqlin.marginals[:len(k)])
    lam = -lam                      # linprog devolve <=0 para <=; queremos >=0
    lam = np.maximum(lam, 0.0)
    s = lam.sum()
    if s > 0:
        lam = lam / s
    return M, c, lam


def certifica(lam, N, J):
    """Dado lambda (sum=1, >=0), calcula B = max_j A_j e o limite L."""
    k = np.arange(1, N)
    q = 1.0 - k / float(N)
    w = lam * q                                   # lambda_k (1-k/N)
    j = np.arange(1, J + 1)
    A = np.cos(2 * np.pi * np.outer(j, k) / N) @ w   # A_j para cada j
    B = A.max()
    L = 0.5 * (w.sum() - B)
    return L, B, A


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    print("=" * 94)
    print(f"C5 -- LIMITE INFERIOR CERTIFICADO (dual de Bochner).  N={N}")
    print("=" * 94)
    print("  referencias: lower 0.379005 (White) | upper 0.380855628 (recorde)")
    print("  nossa construcao: 0.3923736")
    print()
    print(f"  {'J':>5} {'LP min':>14} {'B (max A_j)':>13} {'L(lambda)':>14} "
          f"{'cert?':>7}")
    print("  " + "-" * 60)
    melhor = (-1.0, None)
    linhas = []
    for J in (2, 4, 8, 16, 32, 64, 128, 256, 512):
        out = lp_geral(N, J)
        if out is None:
            print(f"  {J:>5} {'LP falhou':>14}")
            continue
        M, c, lam = out
        L, B, A = certifica(lam, N, J)
        # certificado valido se sum lambda = 1, lambda>=0, e L calculado com B
        okcert = (abs(lam.sum() - 1) < 1e-9) and (lam.min() >= 0)
        print(f"  {J:>5} {M:>14.9f} {B:>13.6f} {L:>14.9f} "
              f"{'SIM' if okcert else 'nao':>7}")
        linhas.append({"J": J, "LP_min": float(M), "B": float(B),
                       "L": float(L), "cert": bool(okcert),
                       "ndual": int(np.sum(lam > 1e-12))})
        if L > melhor[0]:
            melhor = (L, J)
    print()
    L, J = melhor
    print("=" * 94)
    print("VEREDITO")
    print("=" * 94)
    print(f"  melhor limite inferior certificado : {L:.9f}  (J={J})")
    print(f"  White (publicado)                  : 0.379005")
    print(f"  diferenca                          : {L - 0.379005:+.9f}")
    print(f"  recorde (upper)                    : 0.380855628")
    print(f"  nossa construcao                   : 0.3923736")
    print()
    if L > 0.379005 + 1e-6:
        print("  >>> LIMITE INFERIOR MELHOR QUE O PUBLICADO (0.379005).")
        print("      Certificado = vetor lambda; verificavel em O(N*J).")
    else:
        print("  >>> limite abaixo do publicado: a relaxacao continua frouxa")
        print("      (Bochner deixa passar correlacoes nao realizaveis por h em")
        print("      [0,1]). Para apertar, restringir ao cone de realizabilidade.")
    json.dump({"N": N, "melhor_L": L, "J": J, "linhas": linhas},
              open(f"results/overlap_dual_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_dual_n{N}.json")
    return L


if __name__ == "__main__":
    main()
