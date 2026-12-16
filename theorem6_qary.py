"""Teorema 6 de van Wee (q-ario) -- reproduz o 228 que trava a tabela de K_4(6,1).

FONTE: van Wee, "Improved sphere bounds on the covering radius of codes",
IEEE Trans. Inf. Theory, 1991 (parte B, Theorem 6, eq. (7)).
Texto integral em /tmp/opencode/vanwee1991_full.txt (extraido por pdftotext).
NAO reimplementei de memoria: a formula abaixo e' transcricao da eq. (7) com
as variaveis das partes A/B do artigo.

A FORMULA (q-ario, R >= 1, n > R)
  eps = (n - R)(q - 1) mod (R + 1)          # residuo, 0 <= eps <= R
  se eps == 0: a cota NAO melhora a esfera
  se eps > 0:
      K_q(n,R) >=  (n(q-1) - R - 1 + 2 eps) * q^n
                   / [ (n(q-1) - R - 1 + eps) * V_q(n,R)
                       + eps * V_q(n,R-1) ]
  com V_q(n,R) = sum_{j<=R} C(n,j)(q-1)^j.

  Corolario 7: se q e n pares, K_q(n,1) >= q^n / (n(q-1)).

APLICACAO A K_4(6,1): q=4, n=6, R=1
  (n-R)(q-1) = 5*3 = 15;  15 mod 2 = 1 -> eps = 1 > 0
  V_4(6,1) = 19,  V_4(6,0) = 1
  numerador   = (18 - 1 - 1 + 2)*4096 = 18*4096 = 73728
  denominador = (18 - 1 - 1 + 1)*19 + 1*1 = 17*19 + 1 = 324
  73728/324 = 227.5555...  ->  ceil = 228

CONFERENCIAS
  1. A cota tem de ser <= K conhecido em todo caso; se der > K, errada.
  2. Tem de concordar com o Corolario 7 (q,n pares) quando aplicavel.
  3. Tem de dar 228 em (4,6) -- o numero publicado na tabela de Keri.
"""
import sys
from fractions import Fraction
from math import comb


def V(q, n, R):
    if R < 0:
        return 0
    return sum(comb(n, j) * (q - 1) ** j for j in range(R + 1))


def eps_of(q, n, R):
    return ((n - R) * (q - 1)) % (R + 1)


def bound(q, n, R):
    """Devolve (cota_exata_Fraction, eps) ou (None, 0) se eps == 0."""
    e = eps_of(q, n, R)
    if e == 0 or n <= R:
        return None, e
    num = (n * (q - 1) - R - 1 + 2 * e) * q ** n
    den = (n * (q - 1) - R - 1 + e) * V(q, n, R) + e * V(q, n, R - 1)
    return Fraction(num, den), e


def corollary7(q, n):
    """se q e n pares: K_q(n,1) >= q^n / (n(q-1))."""
    if q % 2 == 0 and n % 2 == 0:
        return Fraction(q ** n, n * (q - 1))
    return None


def main():
    print("=== TEOREMA 6 (van Wee 1991, eq. (7)) -- aritmetica exata")
    known = {(4, 6, 1): 256, (2, 6, 1): 12, (2, 8, 1): 32, (2, 4, 1): 4,
             (3, 4, 1): 9, (3, 5, 1): 27, (4, 4, 1): 24, (4, 5, 1): 64,
             (5, 6, 1): 625, (3, 6, 1): 81}
    ok_all = True
    print(f"{'(q,n,R)':>10} {'eps':>4} {'cota exata':>24} {'ceil':>6} "
          f"{'esfera':>7} {'K conhecido':>12} {'ordem':>6}")
    for (q, n, R), K in sorted(known.items()):
        b, e = bound(q, n, R)
        sp = -(-q ** n // V(q, n, R))
        if b is None:
            print(f"{str((q,n,R)):>10} {e:>4} {'(eps=0, nao aplica)':>24} "
                  f"{'-':>6} {sp:>7} {K:>12}")
            continue
        c = -(-b.numerator // b.denominator)
        good = c <= K
        ok_all &= good
        print(f"{str((q,n,R)):>10} {e:>4} {str(b):>24} {c:>6} {sp:>7} "
              f"{K:>12} {'OK' if good else 'ERRO'}")

    print("\n=== Corolario 7 (q, n pares): K_q(n,1) >= q^n/(n(q-1))")
    for (q, n) in ((4, 6), (2, 6), (2, 8), (4, 4)):
        c7 = corollary7(q, n)
        if c7 is None:
            continue
        b, _ = bound(q, n, 1)
        agree = (b == c7)
        ceil7 = -(-c7.numerator // c7.denominator)
        print(f"  q={q} n={n}: corol7={c7} -> {ceil7} | thm6={b} | "
              f"concordam={agree}")
        ok_all &= agree

    print("\n=== O ALVO")
    b, e = bound(4, 6, 1)
    c = -(-b.numerator // b.denominator)
    print(f"  eps = (6-1)*3 mod 2 = {e}")
    print(f"  numerador = ({6*3 - 1 - 1 + 2*e})*4096 = {6*3 - 1 - 1 + 2*e}*4096"
          f" = {(6*3 - 1 - 1 + 2*e)*4096}")
    print(f"  denominador = ({6*3 - 1 - 1 + e})*19 + {e}*1 = "
          f"{(6*3 - 1 - 1 + e)*19 + e}")
    print(f"  K_4(6,1) >= {b} = {float(b):.6f}  ->  ceil = {c}")
    print(f"  tabela de Keri (letra y): 228")
    print(f"  MATCH: {c == 228}")
    print("\nCONTROLE:", "PASS" if (ok_all and c == 228) else "FAIL")
    return 0 if (ok_all and c == 228) else 1


if __name__ == "__main__":
    sys.exit(main())
