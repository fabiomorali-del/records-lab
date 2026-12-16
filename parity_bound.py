"""Cota de van Wee por PARIDADE do excesso -- derivacao e verificacao exata.

A IDEIA (deduzida, nao copiada)
  Seja C com raio de cobertura R=1 em F_q^n, V1 = |B_1| = 1 + n(q-1).
  Para cada x, o excesso e'
      E(x) = sum_{c in C} |B_1(c) cap B_1(x)| - V1
  Como o codigo cobre, a soma conta cada y de B_1(x) ao menos uma vez, logo
  E(x) >= 0 para todo x.

  Somando sobre todo x (troca a ordem das somas):
      sum_x E(x) = sum_c |B_1(c)| * |B_1(c)| - q^n * V1 = N*V1^2 - q^n*V1

  E, por definicao, sum_x E(x) = sum_x [ sum_r a_r(x) N(r) - V1 ].

A PARIDADE, que e' o que da' o ganho
  N(r) = |B_1(c) cap B_1(x)| com d(c,x)=r. Para r >= 1, N(r) e' PAR:
      N(1) = 2(q-1)  (x e c, mais q-2 alternativas na coordenada que difere)
      N(r) = ...     (sempre par, por simetria de troca)
  Se x NAO e' codeword entao a_0(x) = 0, e
      sum_r a_r N(r) = sum_{r>=1} a_r N(r)  e' PAR.
  Se V1 for IMPAR, entao E(x) = par - impar e' IMPAR, logo E(x) >= 1.

  Para q=4, n=6: V1 = 19 (impar), N(1)=6, N(2)=2 (pares). Vale.
  Para q=3, n=4: V1 = 9 (impar) mas N(1)=3 (IMPAR). NAO vale -- e' exatamente
  o caso perfeito, onde E(x)=0 e' possivel.

  Portanto, quando V1 e' impar e todo N(r), r>=1, e' par:
      sum_x E(x) >= #{x nao-codeword} = q^n - N
      N*V1^2 - q^n*V1 >= q^n - N
      N*(V1^2 + 1) >= q^n*(V1 + 1)
      N >= q^n (V1+1) / (V1^2+1)

  Para (q,n) = (4,6): 4096*20/362 = 226.30 -> N >= 227.

VERIFICACAO
  (a) N(r) medido por enumeracao, conferindo paridade.
  (b) A cota calculada por aritmetica exata (Fraction).
  (c) A cota tem de ser <= K conhecido em todo caso onde se aplica, e <= 256
      aqui (a construcao). Se der > K conhecido, a derivacao esta' errada.
  (d) Distribuicao de E(x) medida na construcao: nenhum valor par em
      nao-codeword, e >= 1.
"""
import itertools
import math
import sys
from fractions import Fraction


def ball1(w, n, q):
    out = {w}
    for p in range(n):
        for v in range(q):
            if v != w[p]:
                x = list(w)
                x[p] = v
                out.add(tuple(x))
    return out


def N_profile(n, q):
    """N(r) = |B_1(c) cap B_1(x)| para d(c,x) = r."""
    N = {}
    for r in range(n + 1):
        x = tuple([1] * r + [0] * (n - r))
        c = tuple([0] * n)
        N[r] = len(ball1(x, n, q) & ball1(c, n, q))
    return N


def parity_applies(n, q):
    """V1 impar e N(r) par para todo r >= 1."""
    V1 = 1 + n * (q - 1)
    N = N_profile(n, q)
    return (V1 % 2 == 1) and all(N[r] % 2 == 0 for r in N if r >= 1), V1, N


def bound(n, q):
    ok, V1, N = parity_applies(n, q)
    if not ok:
        return None, V1, N
    val = Fraction(q ** n * (V1 + 1), V1 * V1 + 1)
    return -(-val.numerator // val.denominator), V1, N


def check_excess(code, n, q):
    """Mede E(x) na construcao; devolve (min_E_nao_codeword, pares_em_nao_cw)."""
    allw = list(itertools.product(range(q), repeat=n))
    C = set(code)
    mult = {}
    for c in code:
        for y in ball1(c, n, q):
            mult[y] = mult.get(y, 0) + 1
    V1 = 1 + n * (q - 1)
    mins = None
    even_bad = 0
    for x in allw:
        if x in C:
            continue
        e = sum(mult.get(y, 0) for y in ball1(x, n, q)) - V1
        if mins is None or e < mins:
            mins = e
        if e % 2 == 0:
            even_bad += 1
    return mins, even_bad


def main():
    print("=== A COTA POR PARIDADE")
    print(f"{'q':>2} {'n':>2} {'V1':>3} {'N(r) r>=1':>26} {'aplica':>7} "
          f"{'cota':>6}")
    cases = [(4, 6), (3, 4), (4, 5), (3, 5), (2, 4), (5, 6), (4, 4)]
    got = {}
    for (q, n) in cases:
        b, V1, N = bound(n, q)
        nr = {r: N[r] for r in N if r >= 1}
        print(f"{q:>2} {n:>2} {V1:>3} {str(nr):>26} "
              f"{'sim' if b else 'NAO':>7} {str(b) if b else '-':>6}")
        got[(q, n)] = b

    print("\n=== CONFERENCIA CONTRA K CONHECIDO (a cota tem de ser <= K)")
    known = {(3, 4): 9, (4, 5): 64, (3, 5): 27, (2, 4): 4, (5, 6): 625,
             (4, 6): 256, (4, 4): 24}
    ok_all = True
    for k, K in known.items():
        b = got.get(k)
        if b is None:
            print(f"  K_{k[0]}({k[1]},1)={K}: cota nao se aplica (paridade)")
            continue
        good = b <= K
        ok_all &= good
        print(f"  K_{k[0]}({k[1]},1)={K}: cota={b}  {'OK' if good else 'ERRO'}")

    print("\n=== O ALVO, com a construcao verificada")
    sys.path.insert(0, ".")
    from hamming_lift import hamming_code_5, lift
    c6 = lift(hamming_code_5())
    mins, even_bad = check_excess(c6, 6, 4)
    print(f"  lift |C|={len(c6)}")
    print(f"  E(x) minimo em nao-codeword = {mins}  (teoria: impar, >= 1)")
    print(f"  nao-codewords com E par     = {even_bad}  (teoria: 0)")
    b, V1, _ = bound(6, 4)
    print(f"  COTA POR PARIDADE: K_4(6,1) >= {b}")
    print(f"  esfera = {math.ceil(4096 / 19)}   tabela de Keri (y) = 228")
    print(f"  ganho sobre a esfera = +{b - math.ceil(4096 / 19)}")

    print("\nCONTROLE:", "PASS" if (ok_all and even_bad == 0 and mins >= 1
                                    and b <= 256) else "FAIL")
    return 0 if (ok_all and even_bad == 0 and mins >= 1 and b <= 256) else 1


if __name__ == "__main__":
    sys.exit(main())
