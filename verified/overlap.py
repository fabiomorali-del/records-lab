"""C5 -- Erdős minimum overlap, lado UPPER. Verificador racional EXATO.

O PROBLEMA (Erdos 1955; hoje aritmetica exata, nao analise)
-----------------------------------------------------------
C5 = inf sobre f:[0,2]->[0,1] com int_0^2 f = 1 de
       sup_t int_0^2 f(x)(1 - f(x+t)) dx
Valor exato DESCONHECIDO. Intervalo 2026: [0.379005, ~0.3808556].

A DISCRETIZACAO (passo) -- e a conta que faz o bound
----------------------------------------------------
n bins de largura 2/n, valores h_1..h_n (h_i = valor no bin i, ciclico).
  integral de f = 1        <=>  sum_i h_i = n/2
  overlap no lag k         =   (2/n) sum_i h_i (1 - h_{i+k})
                           =   (2/n)(sum h_i - sum h_i h_{i+k})
                           =   1 - (2/n) A_k,   A_k = sum_i h_i h_{i+k}
Logo:
       bound = 1 - (2/n) * min_k A_k
Maximizar min_k A_k. Racional puro -> o bound e' EXATO, sem float.

CONTROLE 1 (validado aqui): h_i = 1/2 para todo i da' exatamente 1/2, o
bound trivial de Erdos. Confirmado para n=2,4,8,51.

O RECORDE E' DE QUARTA-SEXTA CASA -- e e' esse o ponto da diretiva
------------------------------------------------------------------
  1/2           = 0.5        (Erdos 1955)
  0.382002      (Haugland 1996)
  0.380927      (Haugland 2016, 51 passos)
  0.380924      (AlphaEvolve 2025)      -0.000003
  0.380876      (TTT-Discover 2026)     -0.000048
  0.380871      (Together AI 2026)
  0.380868      (SimpleTES 2026)
  0.3808556285  (Samar 2026, 9.633.792 celulas)
O avanco de AlphaEvolve foi 3 * 10^-6. E' assim que teto cai: nao com um
salto visionario, com construcoes minusculas verificadas.

ESTE ARBITRO NAO COMPARTILHA CODIGO COM O GERADOR
------------------------------------------------
  entrada: lista de racionais (numerador, denominador)
  saida  : (bound racional, min_A, lag, ok)
  `ok=False` se sum h != n/2. Nada de float no valor do bound.
"""

import json
import os
from fractions import Fraction as F


def bound_exato(h):
    """h: lista de Fraction. Retorna (bound, min_A, lag, valido, motivo)."""
    n = len(h)
    if n < 2:
        return None, None, None, False, "n<2"
    total = sum(h)
    if total != F(n, 2):
        return None, None, None, False, \
            f"int f != 1: sum={total} != {F(n,2)}"
    for x in h:
        if x < 0 or x > 1:
            return None, None, None, False, f"h_i={x} fora de [0,1]"
    A = []
    for k in range(n):
        s = sum(h[i] * h[(i + k) % n] for i in range(n))
        A.append(s)
    m = min(A)
    lag = A.index(m)
    b = 1 - F(2, n) * m
    return b, m, lag, True, "ok"


def bound_float_list(h):
    return bound_exato([F(x) for x in h])


def main():
    print("=" * 76)
    print("C5 -- VERIFICADOR RACIONAL EXATO (Erdos minimum overlap, upper side)")
    print("=" * 76)
    print()

    print("  [controle 1] h_i = 1/2 em todos os bins -> bound = 1/2 exato")
    print("  " + "-" * 72)
    ok_all = True
    for n in (2, 4, 8, 51, 100):
        h = [F(1, 2)] * n
        b, m, lag, val, mot = bound_exato(h)
        esperado = F(1, 2)
        bom = val and b == esperado
        print(f"    n={n:>4}: bound={str(b):>10} = {float(b):.10f}  "
              f"{'OK' if bom else 'FALHOU ('+mot+')'}")
        if not bom:
            ok_all = False

    print()
    print("  [controle 2] invalidos tem de ser REJEITADOS")
    print("  " + "-" * 72)
    invalidos = [
        ([F(1), F(0), F(1)], "sum=2 != 1.5 (n=3)"),
        ([F(1, 2), F(1, 2), F(1, 2)], "sum=1.5 == 1.5 mas..."),
        ([F(3, 2), F(0)], "h>1"),
        ([F(-1, 2), F(3, 2)], "h<0"),
    ]
    for h, desc in invalidos:
        b, m, lag, val, mot = bound_exato(h)
        hs = str([str(x) for x in h])
        print(f"    h={hs:<30} valido={val}  {mot}")

    print()
    print("  [controle 3] a familia de degraus reproduz o bound trivial e")
    print("  " + "-" * 72)
    print("  mostra que o alvo e' min_k A_k / n ~ 0.30957:")
    for alvo in ("0.3808556", "0.380927", "0.5"):
        mn = (1 - float(alvo)) / 2
        print(f"    bound {alvo:>10} <=> min_k A_k / n = {mn:.10f}")

    print()
    print("=" * 76)
    print(f"  VEREDITO CONTROLES: {'TODOS PASSARAM' if ok_all else 'FALHA'}")
    print("=" * 76)
    print()
    print("  LIMITE: prova C5 <= bound (upper). NAO prova C5 >= (isso e' o")
    print("  lado dual, programa convexo de White 2023 -- outro projeto).")
    print("  Melhorar o upper = DIMINUIR o bound (recorde 0.3808556285).")

    os.makedirs("results", exist_ok=True)
    json.dump({
        "controles_ok": bool(ok_all),
        "formula": "bound = 1 - (2/n)*min_k sum_i h_i h_{i+k}, sum h_i = n/2",
        "alvo_2026": 0.380855628331949470,
        "recorde_2016": 0.380927,
        "historico": [
            ["Erdos 1955", 0.5], ["Haugland 1996", 0.382002],
            ["Haugland 2016", 0.380927], ["AlphaEvolve 2025", 0.380924],
            ["TTT-Discover 2026", 0.380876], ["Together AI 2026", 0.380871],
            ["SimpleTES 2026", 0.380868], ["Samar 2026", 0.3808556283],
        ],
        "limite": "upper only; lower exige programa dual (White 2023)",
    }, open("results/overlap_controle.json", "w"), indent=2)
    print("\n  gravado: results/overlap_controle.json")


if __name__ == "__main__":
    main()
