"""C5 -- O TETO: LP sobre o cone de Bochner (todas as correlacoes realizaveis).

POR QUE ESTE ARQUIVO EXISTE (regra 11b: medir o teto antes de otimizar)
-----------------------------------------------------------------------
O otimo de C5 e' um minimax sobre o perfil O_k. Pelo L171,
      O_k = (1 - k/N) * (1 - rho_k) / 2 ,
onde rho_k e' a autocorrelacao de s = 2h-1. Toda rho de sequencia balanceada
satisfaz (Bochner / Herglotz):

      rho(tau) = sum_j c_j cos(2 pi j tau / N),     c_j >= 0,   sum c_j = 1

Isto e', o conjunto de TODAS as correlacoes realizaveis e' um cone SIMPLICIAL.
Logo minimizar max_k O_k sobre ele e' um PROBLEMA LINEAR:

      min M
      s.a.  (1 - k/N)(1 - sum_j c_j cos(2 pi j k/N))/2 <= M   para k=1..N-1
            sum_j c_j = 1,  c_j >= 0

Isso da' um PISO sobre o melhor valor alcancavel por QUALQUER construcao cujo
perfil obedece a identidade do L171. Comparar com:

      recorde publicado ............ 0.380855628
      nosso cosseno (L172) ......... 0.3923736
      Haugland N=51 ................ 0.380926853

INTERPRETACAO
  LP_min << 0.3809  -> a relaxacao e' frouxa (a restricao de realizabilidade
                       que falta e' forte); nao fecha nada.
  LP_min ~  0.3809  -> o recorde esta' NO teto da classe; nao ha folga.
  LP_min >  0.3809  -> IMPOSSIVEL nesta classe: o recorde usa algo fora da
                       identidade (a saber: o termo de fronteira B_k - A_k que
                       o L171 descartou, ligado a NAO-balanceamento).
"""

import sys

import numpy as np
from scipy.optimize import linprog


def resolve(N, J, verbose=True):
    """LP: min M sobre c_j>=0 (j>=1), sum c_j=1.

    CRITICO: c_0 = 0 e' imposto pela condicao de BALANCEAMENTO sum_i s_i = 0.
    Sem isso o LP devolve c_0=1, isto e' rho_k == 1 (=s constante), que da'
    O_k == 0 trivialmente. Esse foi o bug da primeira versao: o numero saiu
    -0.000000, obviamente absurdo, e e' o que impediu a conclusao falsa.
    """
    k = np.arange(1, N)
    q = 1.0 - k / float(N)                # (1 - k/N)
    j = np.arange(1, J + 1)               # j comeca em 1: sem componente DC
    # matriz de cossenos: C[k-1, j] = cos(2 pi j k / N)
    C = np.cos(2 * np.pi * np.outer(k, j) / N)

    # variaveis: [c_1..c_J, M]  -> J+1
    nv = J + 1
    c_obj = np.zeros(nv)
    c_obj[-1] = 1.0                        # minimizar M

    # (1-k/N)(1 - sum_j c_j C_kj)/2 - M <= 0
    A_ub = np.zeros((len(k), nv))
    A_ub[:, :J] = -0.5 * q[:, None] * C
    A_ub[:, -1] = -1.0
    b_ub = -0.5 * q

    A_eq = np.zeros((1, nv))
    A_eq[0, :J] = 1.0
    b_eq = np.array([1.0])

    bounds = [(0.0, None)] * J + [(None, None)]
    res = linprog(c_obj, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")
    if not res.success:
        return None
    M = res.x[-1]
    c = res.x[:J]
    O = 0.5 * q * (1 - C @ c)
    return M, c, O, k


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    print("=" * 92)
    print(f"C5 -- TETO VIA LP DE BOCHNER.  N={N}")
    print("=" * 92)
    print("  referencia: recorde 0.380855628 | nosso cosseno 0.3923736")
    print()
    print(f"  {'J (modos)':>10} {'LP min (teto)':>16} {'vs recorde':>12} "
          f"{'modos ativos':>13}")
    print("  " + "-" * 56)
    melhor = (2.0, None)
    for J in (1, 2, 4, 8, 16, 32, 64, 100):
        if J >= N:
            break
        out = resolve(N, J)
        if out is None:
            print(f"  {J:>10} {'LP falhou':>16}")
            continue
        M, c, O, k = out
        ativos = int(np.sum(c > 1e-9))
        print(f"  {J:>10} {M:>16.9f} {M-0.380855628:>+12.7f} "
              f"{ativos:>13}")
        if M < melhor[0]:
            melhor = (M, J)
    print()
    M, J = melhor
    print("=" * 92)
    print("VEREDITO")
    print("=" * 92)
    print(f"  teto da classe (LP) : {M:.9f}   com J={J} modos")
    print(f"  recorde publicado   : 0.380855628")
    print(f"  nosso cosseno       : 0.392373600")
    print()
    if M > 0.380855628 + 1e-6:
        print("  >>> O RECORDE ESTA' ABAIXO DO TETO DESTA CLASSE.")
        print("      Nenhuma construcao que obedece O_k=(1-k/N)(1-rho_k)/2 pode")
        print("      atingir 0.380855628. Logo o recorde usa o termo de fronteira")
        print("      que a identidade descartou -> NAO-BALANCEAMENTO.")
        print("      E' um alvo de busca DIFERENTE: minimizar a assimetria.")
    elif M < 0.380855628 - 1e-6:
        print("  >>> teto abaixo do recorde: a relaxacao e' FROUXA (Bochner deixa")
        print("      passar correlacoes nao realizaveis). O LP nao fecha a classe;")
        print("      falta a restricao de realizabilidade discreta.")
    else:
        print("  >>> teto = recorde: o recorde esta' exatamente no limite da")
        print("      classe, sem folga. Ganho so' mudando de objeto.")
    return M


if __name__ == "__main__":
    main()
