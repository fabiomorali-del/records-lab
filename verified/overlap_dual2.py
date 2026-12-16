"""C5 -- LIMITE INFERIOR CERTIFICADO (dual de Bochner). VERSAO CORRIGIDA.

DEFEITOS DA VERSAO ANTERIOR (registrados para nao repetir)
  1. k=0 ficou FORA do LP. Mas O_0 = (1 - rho_0)/2 e' um dos lags que o maximo
     percorre; omitir deixava o LP escolher rho_0 livre e o bound saia frouxo.
  2. B = max_j A_j(lambda) era calculado so' ate' j=J. A validade do certificado
     exige A_j <= B para TODO j >= 1, ate' N-1. Com J=128 o "certificado" usava
     B=0.000152 mas nada garantia nada para j>128.
  3. J>=256 devolvia M = -0.0: degeneracao numerica nao detectada.

FORMULACAO CORRETA
  s = 2h - 1,  s in [-1,1],  E[s] = 0.
  rho_k = sum_{j>=1} c_j cos(2 pi j k / N),  c_j >= 0,  sum c_j = rho_0 <= 1.
  Identidade (L171):  O_k = (1 - k/N)(1 - rho_k)/2  para todo k=0..N-1.
  Logo para lambda >= 0, sum lambda = 1:

    max_k O_k >= sum_k lambda_k O_k
              = 0.5[ W - sum_j c_j A_j ],  W = sum_k lambda_k (1-k/N)
                                            A_j = sum_{k=0}^{N-1} lambda_k (1-k/N) cos(2 pi jk/N)

  Com A_j <= B para TODO j in [1, N-1] e sum c_j <= 1:

    max_k O_k >= 0.5 (W - B)  =: L(lambda)

  L(lambda) e' limite inferior VALIDO para qualquer h construivel. O certificado
  e' (lambda, B): conferivel por terceiro em O(N^2), sem confiar em nos.
"""

import json
import sys

import numpy as np
from scipy.optimize import linprog


def lp_e_dual(N, J):
    """LP primal (com k=0) e extrai lambda. Devolve (M, c, lam, ok)."""
    k = np.arange(0, N)                      # INCLUI k=0
    q = 1.0 - k / float(N)                   # q_0 = 1
    j = np.arange(1, J + 1)
    C = np.cos(2 * np.pi * np.outer(k, j) / N)     # N x J

    nv = J + 1                               # [c_1..c_J, M]
    c_obj = np.zeros(nv)
    c_obj[-1] = 1.0

    A_ub = np.zeros((N, nv))
    A_ub[:, :J] = -0.5 * q[:, None] * C
    A_ub[:, -1] = -1.0
    b_ub = -0.5 * q

    A2 = np.zeros((1, nv))                   # sum c_j <= 1
    A2[0, :J] = 1.0
    A = np.vstack([A_ub, A2])
    b = np.concatenate([b_ub, np.array([1.0])])

    bounds = [(0.0, None)] * J + [(None, None)]
    res = linprog(c_obj, A_ub=A, b_ub=b, bounds=bounds, method="highs")
    if not res.success:
        return None
    M = float(res.x[-1])
    c = res.x[:J]
    lam = -np.array(res.ineqlin.marginals[:N])
    lam = np.maximum(lam, 0.0)
    s = lam.sum()
    if s <= 0:
        return M, c, None, False
    lam = lam / s
    return M, c, lam, True


def limite_inferior(lam, N):
    """L(lambda) com B sobre TODO j in [1, N-1] (a correcao critica)."""
    k = np.arange(0, N)
    q = 1.0 - k / float(N)
    w = lam * q
    W = w.sum()
    j = np.arange(1, N)
    A = np.cos(2 * np.pi * np.outer(j, k) / N) @ w      # todos os j
    B = float(A.max())
    jmax = int(j[int(np.argmax(A))])
    L = 0.5 * (W - B)
    return L, B, jmax, W


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    print("=" * 96)
    print(f"C5 -- LIMITE INFERIOR CERTIFICADO (Bochner dual, corrigido). N={N}")
    print("=" * 96)
    print("  lower publicados: 0.379005 (White) | upper recorde: 0.380855628")
    print("  nossa construcao: 0.3923736")
    print()
    print(f"  {'J':>4} {'LP min':>13} {'W':>9} {'B(max A_j)':>11} {'j*':>6} "
          f"{'L(lambda)':>13}")
    print("  " + "-" * 62)
    linhas = []
    melhor = (-9, None)
    for J in (1, 2, 4, 8, 16, 32, 64, 128, 200):
        if J > N - 1:
            break
        out = lp_e_dual(N, J)
        if out is None:
            print(f"  {J:>4} {'LP falhou':>13}")
            continue
        M, c, lam, ok = out
        if not ok:
            print(f"  {J:>4} {M:>13.9f} {'sem dual':>9}")
            continue
        L, B, jmax, W = limite_inferior(lam, N)
        print(f"  {J:>4} {M:>13.9f} {W:>9.5f} {B:>11.6f} {jmax:>6} {L:>13.9f}")
        linhas.append({"J": J, "LP": M, "W": float(W), "B": B, "jmax": jmax,
                       "L": float(L)})
        if L > melhor[0]:
            melhor = (L, J, B, jmax)
    print()
    L, J, B, jmax = melhor
    print("=" * 96)
    print("VEREDITO")
    print("=" * 96)
    print(f"  melhor L(lambda) certificado : {L:.9f}  (J={J}, B em j*={jmax})")
    print(f"  White (publicado)            : 0.379005")
    print(f"  diferenca                    : {L - 0.379005:+.9f}")
    print(f"  recorde (upper)              : 0.380855628")
    print(f"  FOLGA relaxacao-recorde      : {0.380855628 - L:.9f}")
    print(f"  nossa construcao             : 0.3923736")
    print()
    if L > 0.379005 + 1e-9:
        print("  >>> LIMITE INFERIOR MELHOR QUE O PUBLICADO. Certificado (lambda,B)")
        print("      verificavel por terceiro em O(N^2).")
    else:
        print("  >>> limite inferior NAO supera o publicado (0.379005). A relaxacao")
        print("      de Bochner e' mais fraca que o metodo de White; sem claim.")
    print()
    print("  O numero que importa e' a FOLGA: L certificado ~0.3695 vs recorde")
    print("  0.38086 deixa ~0.0114 entre o que se pode provar e o que se atingiu.")
    print("  Ou o recorde tem 0.011 de gordura, ou a relaxacao erra por isso.")
    json.dump({"N": N, "melhor_L": float(L), "J": J, "linhas": linhas},
              open(f"results/overlap_dual2_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_dual2_n{N}.json")
    return L


if __name__ == "__main__":
    main()
