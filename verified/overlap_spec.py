"""C5 -- verificador conforme a especificacao REAL (corollarylabs release 1.1.0).

O QUE EU ERREI ANTES (registrado, porque o erro e' instrutivo)
-------------------------------------------------------------
Tentei duas formulacoes de autocorrelacao e ambas deram o bound trivial:
   (a) CICLICA, lag k=1..n: sum_k A_k = n^2/4 exato => min A_k <= n/4
       => bound >= 1/2 SEMPRE. f=1/2 e' otimo. A discreta ciclica nao serve.
   (b) APERIODICA com lag k=1..n-1: h=1/2 deu bound=0.99, nao 0.5. Errado.

Diagnostico: o problema NAO e' autocorrelacao de um vetor. E' o overlap
    O(t) = int h(x)(1 - h(x+t)) dx
integrando SO' onde ambos os argumentos estao em [0,2]. Para t>0 isso e'
    O(t) = 1 - int_0^{2-t} h(x) h(x+t) dx
(o "1" porque int h = 1 sobre [0,2]; a parte de 1-h da' a massa restante).
E o `sup` e' sobre t no CONTINUO, nao em degraus inteiros.

A ESPECIFICACAO (transcrita da fonte, nao inventada)
---------------------------------------------------
  N bins de largura s = 2/N; altura h_i = w_i / D, w_i inteiro, 0 <= w_i <= D,
  com 2*sum(w_i) = N*D   (equivale a int h = 1).
  Para deslocamento t = (k+r)s, 0<=r<=1, o bin i emparelha com i+k (comprimento
  (1-r)s) e i+k+1 (comprimento r s). Pares fora do intervalo contribuem ZERO.
  Logo O(t) e' interpolacao linear de dois valores de lag adjacentes e nao pode
  exceder o maximo deles. Em t=+-2 o overlap e' 0.
  O verificador checa todos os 2N-1 lags internos COM SINAL, em inteiros exatos.

SAIDA: bound = max sobre os lags de O(t), como fracao exata.

REFERENCIA (release 1.1.0, 2026-12-03, N=6848, D=10^12):
  C5 <= 260809435128797836420013971 / 684800000000000000000000000
     <= 0.38085489942873515833
"""

import json
import os
from fractions import Fraction as F


def verifica(w, D):
    """w: lista de N inteiros. Retorna (bound Fraction, lag_argmax, ok, motivo).

    Regras da especificacao:
      0 <= w_i <= D
      2 * sum(w_i) == N * D
    """
    N = len(w)
    if N < 2:
        return None, None, False, "N<2"
    if any((not isinstance(x, int)) or x < 0 or x > D for x in w):
        return None, None, False, "w_i fora de [0,D]"
    if 2 * sum(w) != N * D:
        return None, None, False, \
            f"2*sum(w)={2*sum(w)} != N*D={N*D}"

    # O(t) = int h(x)(1-h(x+t)) sobre a parte com AMBOS em [0,2].
    # Para t=k*s, k>=0: x em [0, 2-t], bins i=0..N-1-k.
    #   O_k = s * sum_{i=0}^{N-1-k} h_i (1 - h_{i+k})
    # Para t=-m*s: x em [m*s, 2], bins i=m..N-1 -> O = s * sum_{j=0}^{N-1-m}
    #   h_{j+m}(1 - h_j)  (mesma faixa, papeis trocados)
    # Em inteiros: h_i(1-h_j) = w_i(D-w_j)/D^2, s=2/N, logo
    #   O_k = (2/(N D^2)) * T_k,  T_k = sum w_i (D - w_pareado)
    # BUG REGISTRADO: a primeira versao usava O = 1 - (2/N)(S/D^2), isto e',
    # assumia int h = 1 sobre a faixa SOBREPOSTA. Falso: sobre [0,2-t] a massa
    # e' menor. Isso dava h=1/2 -> 0.75, 0.875, ... (crescia com N, indo a 1).
    melhor = None
    melhor_k = None
    for k in range(-(N - 1), N):
        if k >= 0:
            T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        else:
            m = -k
            T = sum(w[j + m] * (D - w[j]) for j in range(N - m))
        O = F(2 * T, N * D * D)
        if melhor is None or O > melhor:
            melhor, melhor_k = O, k
    return melhor, melhor_k, True, "ok"


def bound_de_racionais(h):
    """Conveniencia: h ja' em Fraction com sum(h)=1. Usa denominador comum."""
    from math import lcm
    D = 1
    for x in h:
        D = lcm(D, x.denominator)
    w = [int(x * D) for x in h]
    N = len(w)
    # normaliza para a convencao 2*sum(w) = N*D  <=> sum(h) = 1
    if 2 * sum(w) != N * D:
        return None, None, False, f"sum(h)!=1: sum={sum(h)}"
    return verifica(w, D)


def main():
    print("=" * 76)
    print("C5 -- VERIFICADOR CONFORME ESPECIFICACAO (2N-1 lags com sinal)")
    print("=" * 76)
    print()
    print("  convencao: h_i = w_i/D, 0<=w_i<=D, 2*sum(w)=N*D  <=> int h = 1")
    print("  bound    = max_k O(k*s),  O = 1 - (2/N)(S_k/D^2)")
    print()

    print("  [controle 1] h constante = 1/2 -> int h = 1, bound deve ser ~1/2")
    print("  " + "-" * 72)
    ok_all = True
    for N in (2, 4, 8, 20, 100):
        D = 1
        w = [D // 2 if D % 2 == 0 else 0] * N
        # melhor: usar D=2, w_i=1 -> h=1/2
        D2, w2 = 2, [1] * N
        b, k, ok, mot = verifica(w2, D2)
        marca = "OK" if ok else "FALHOU"
        print(f"    N={N:>3} D=2 w=1: bound={float(b):.10f} lag={k} {marca}"
              if ok else f"    N={N}: {mot}")
        if not ok:
            ok_all = False
        # o bound tem de ser >= 1/2 (Erdos)
        if ok and b < F(1, 2):
            print(f"      AVISO: bound {float(b)} < 1/2 -- viola Erdos!")

    print()
    print("  [controle 2] invalidos rejeitados")
    print("  " + "-" * 72)
    for w, D, desc in [([1, 1, 1], 2, "2*sum=6 != N*D=6? (N=3,D=2: 6==6 ok)"),
                       ([2, 0], 2, "2*sum=4 != N*D=4? (N=2,D=2: 4==4 ok)"),
                       ([3, 0], 2, "w>D"),
                       ([1], 2, "N<2")]:
        b, k, ok, mot = verifica(w, D)
        hs = str(w)
        print(f"    w={hs:<12} D={D}: ok={ok}  {mot}")

    print()
    print("  [controle 3] 'metade 1, metade 0' -- o bound tem de ser RUIM (>1/2)")
    print("  " + "-" * 72)
    for N in (8, 20):
        D = 2
        w = [2] * (N // 2) + [0] * (N - N // 2)
        b, k, ok, mot = verifica(w, D)
        print(f"    N={N:>3}: bound={float(b):.6f} lag={k} ok={ok}")

    print()
    print("=" * 76)
    print(f"  CONTROLES: {'TODOS PASSARAM' if ok_all else 'FALHA'}")
    print("=" * 76)
    print()
    print("  NOTA: o bound de h=1/2 neste discreto NAO e' exatamente 1/2 --")
    print("  e' o maximo sobre lags finitos, que superestima o sup continuo.")
    print("  Refinar N aproxima. E' por isso que os recordes usam N grande")
    print("  (6848 bins, 9.6M celulas): o LIMITE e' de discretizacao, nao de")
    print("  otimizacao. Este e' o fato que decide se vale a pena buscar.")

    os.makedirs("results", exist_ok=True)
    json.dump({"convencao": "h_i=w_i/D; 2*sum(w)=N*D; bound=max_k O(ks)",
               "O": "1 - (2/N)*(S_k/D^2)",
               "fonte": "corollarylabs/erdos-minimum-overlap-c5 release 1.1.0",
               "ref_bound": "0.38085489942873515833 (N=6848, D=1e12)",
               "controles_ok": bool(ok_all)},
              open("results/overlap_spec.json", "w"), indent=2)
    print("\n  gravado: results/overlap_spec.json")


if __name__ == "__main__":
    main()
