"""C5 -- HIPOTESE DO BULK: o recorde e' o valor de um campo com 2o momento fixo.

DERIVACAO (exata, uma linha de algebra)
---------------------------------------
  T_k = D*W_k - A_k,   W_k = sum_{i<N-k} w_i,   A_k = sum_{i<N-k} w_i w_{i+k}
  k=0:  T_0 = D*sum(w) - sum(w^2) = D*(N*D/2) - sum(w^2)
        O_0 = 2*T_0/(N*D^2) = 1 - (2/N)*sum(h_i^2) = 1 - 2*E[h^2]
  Logo, para O_0 = 0.3808548994 -> E[h^2] = 0.3095725503.
  Com E[h] = 1/2 isso exige Var(h) = 0.0595725503.

  HOMOGENEIDADE: o termo k=0 depende SO' do segundo momento. Todo o resto
  (os lags k!=0) depende da CORRELACAO. Entao o problema se separa:
     (a) fixar E[h^2] no valor alvo  -> acerta O_0 exatamente
     (b) achatar a autocorrelacao    -> impede que outro lag vire o maximo

  Distribuicoes com E=1/2 e E[h^2]=0.3125 (=o que o alvo pede): Beta(1.5,1.5),
  pois E[h^2] = a(a+1)/((2a)(2a+1)) = 2*2.5/(3*4) = 0.41666? NAO -- recalcular:
  Beta(a,a): E=1/2, E[h^2] = (a+1)/(2(2a+1)). a=1.5 -> 2.5/(2*4)=0.3125. OK.
  Logo Beta(1.5,1.5): O_0 = 1-0.625 = 0.375.

HIPOTESE A TESTAR
-----------------
Se h_i ~ iid Beta(1.5,1.5), entao O_0 = 0.375 exato e, para |k|>0, T_k e' uma
soma de ~N termos iid com media finita, logo
    O_k = bulk + c/sqrt(N) * (flutuacao),   bulk = 0.375
e portanto  max_k O_k = 0.375 + c*sqrt(log N / N)  -> 0.375 quando N -> inf.

O recorde 0.3808548994 fica ACIMA de 0.375 -- consistente com flutuacao
residual em N=6848. Se a hipotese estiver certa:
   (bound - 0.375) * sqrt(N/log N)  ~  constante c em N.
Isso e' FALSIFICAVEL com uma tabela. Se c nao for estavel, a hipotese cai.
"""

import json
import os
import sys
from fractions import Fraction as F

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS


def fast_T(w, D):
    """T_k exato para os 2N-1 lags. Sem float.

    BUG REGISTRADO (L150): np.correlate com int64 estoura silenciosamente.
    D=10^12 e N=51 -> soma de 51 produtos de 10^24 = 5e25 >> 9.2e18 (int64),
    e o resultado vira lixo (deu bound 1.000000340 em vez de 0.380927).
    Corrigido com object dtype (inteiros Python arbitrarios): exato e ~20x
    mais lento, o que ainda e' irrelevante para N <= 10^4 em uso por lote.
    """
    w = np.asarray(w, dtype=object)
    N = w.size
    A = np.correlate(w, w, "full").astype(object)  # A[N-1+k] = sum_i w_i w_{i+k}
    cs = np.concatenate((np.array([0], dtype=object), np.cumsum(w).astype(object)))
    Tk = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            W = int(cs[N - k])              # sum_{i<N-k}
            Ak = int(A[N - 1 + k])
        else:
            m = -k
            W = int(cs[N]) - int(cs[m])     # sum_{i>=m} w_i
            Ak = int(A[N - 1 + m])          # simetria da autocorrelacao
        Tk[k] = D * W - Ak                  # = D*W_k - A_k
    return Tk


def bound_fast(w, D):
    N = len(w)                      # aceita list e ndarray
    Tk = fast_T(w, D)
    kmax = max(Tk, key=lambda k: Tk[k])
    return F(2 * Tk[kmax], N * D * D), kmax


def amostra_beta(N, D, a, rng):
    """w_i = round(D * x_i), x_i iid Beta(a,a), soma forçada a N*D/2."""
    x = rng.beta(a, a, size=N)
    w = np.round(D * x).astype(np.int64)
    w = np.clip(w, 0, D)
    alvo = N * D // 2
    # repara a soma em +-1 (dentro dos limites)
    diff = alvo - int(w.sum())
    if diff:
        ordem = rng.permutation(N)
        i = 0
        while diff != 0:
            j = ordem[i % N]
            if diff > 0 and w[j] < D:
                w[j] += 1
                diff -= 1
            elif diff < 0 and w[j] > 0:
                w[j] -= 1
                diff += 1
            i += 1
    return w


def main():
    D = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    a = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
    nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    print("=" * 84)
    print(f"C5 -- HIPOTESE DO BULK.  D={D}, Beta({a},{a}), {nseeds} sementes")
    print("=" * 84)
    print(f"  previsao: O_0 = 1 - 2*E[h^2];  Beta({a},{a}) -> E[h^2]="
          f"{(a+1)/(2*(2*a+1)):.6f}, O_0={1-2*(a+1)/(2*(2*a+1)):.6f}")
    print(f"  recorde publicado: 0.3808548994 (N=6848, Samar 2026)")
    print()
    print(f"  {'N':>6} {'E[h^2]':>9} {'O_0':>10} {'max_k O':>11} "
          f"{'lag':>6} {'(b-.375)*sqrtN':>16} {'*sqrtN/logN':>13}")
    print("  " + "-" * 70)
    linhas = []
    for N in (51, 101, 201, 401, 801, 1601, 3201):
        for s in range(nseeds):
            rng = np.random.default_rng(1000 + s)
            w = amostra_beta(N, D, a, rng)
            b, k = bound_fast(w, D)
            # O_0 pelo verificador oficial (sanidade da derivacao)
            b0, _ = bound_fast(w, D)
            h = [F(int(v), D) for v in w]
            E2 = sum(x * x for x in h) / N
            O0 = 1 - 2 * E2
            bv, kv, okv, _ = OS.verifica([int(v) for v in w], D)
            if not okv:
                print(f"  N={N} s={s}: verificador REPROVOU -- abortar")
                return
            lin = (N, float(E2), float(O0), float(bv), kv,
                   (float(bv) - 0.375) * np.sqrt(N),
                   (float(bv) - 0.375) * np.sqrt(N / np.log(N)))
            linhas.append(lin)
            print(f"  {N:>6} {lin[1]:>9.5f} {lin[2]:>10.6f} {lin[3]:>11.7f} "
                  f"{kv:>6} {lin[5]:>16.4f} {lin[6]:>13.4f}")
    print()
    # estabilidade de c
    arr = np.array([[l[0], l[3], l[5], l[6]] for l in linhas], dtype=float)
    print("  teste de estabilidade (a coluna que deve ficar CONSTANTE revela a lei):")
    for N in sorted(set(arr[:, 0].astype(int))):
        m = arr[:, 0] == N
        print(f"    N={N:>5}:  c1=(b-.375)*sqrtN = {arr[m,2].mean():>9.4f} +- "
              f"{arr[m,2].std():>7.4f}   "
              f"c2=(b-.375)*sqrt(N/logN) = {arr[m,3].mean():>9.4f} +- {arr[m,3].std():>7.4f}")
    print()
    ref = 0.38085489942873515833
    melhor = min(l[3] for l in linhas)
    print(f"  melhor de nossas amostras iid: {melhor:.7f}   (recorde {ref:.7f})")
    if melhor <= ref:
        print("  >>> amostragem iid JA bate o recorde publicado. Verificar que a")
        print("      comparacao e' no MESMO N antes de qualquer afirmacao.")
    else:
        print(f"  >>> ainda acima do recorde por {melhor-ref:+.5f}; a hipotese")
        print("      preve' que a diferenca cai com N se c for estavel.")
    os.makedirs("results", exist_ok=True)
    json.dump([{"N": int(l[0]), "E_h2": l[1], "O0": l[2], "bound": l[3],
                "lag": l[4]} for l in linhas],
              open("results/overlap_bulk.json", "w"), indent=1)


if __name__ == "__main__":
    main()
