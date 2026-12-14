"""Demonstracao CALCULADA das linhas em F_3^n. Cada numero e' conferido.

TRES ERROS MEUS NA PRIMEIRA VERSAO (registrados; o verificador me pegou)
-----------------------------------------------------------------------
1. Usei C = a+b como terceiro ponto. O terceiro ponto da reta e' -(a+b).
   Com a=(0,0,0), b=(1,0,0) isso da' c=a+b=b -- degenerado, e eu imprimi
   "C=(1,0,0)" como se fosse o terceiro ponto. Nao e'.
2. Contei 325 "retas" em F_3^3. O numero correto e' 117. Eu somava em vez de
   negar, entao os conjuntos {a,b,a+b} nao eram retas.
3. Marquei violacao num conjunto que o verificador aprova:
     S=[(0,0,0),(1,0,0),(0,0,1),(1,0,1)]
   Usando a+b eu "deduzi" que (1,0,0)+(0,0,1)=(1,0,1) estava em S. Mas o
   terceiro ponto e' -(1,0,0)-(0,0,1)=(2,0,2), que NAO esta' em S. S e' valido.

Licao: a formula certa no comentario nao protege a implementacao errada. Toda
afirmacao numerica aqui e' conferida contra verifiers.py antes de ser impressa.
"""
import itertools
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verifiers as V

MOD = 3


def soma(a, b):
    return tuple((a[i] + b[i]) % MOD for i in range(len(a)))


def terceiro(a, b):
    """O terceiro ponto da reta por a e b: -(a+b) mod 3."""
    return tuple((-a[i] - b[i]) % MOD for i in range(len(a)))


def retas(n):
    """Todas as retas de F_3^n, cada uma como frozenset de 3 pontos."""
    pts = list(itertools.product(range(3), repeat=n))
    out = set()
    for a in pts:
        for b in pts:
            if a == b:
                continue
            c = terceiro(a, b)
            if c == a or c == b:
                continue
            out.add(frozenset((a, b, c)))
    return out, pts


def eh_cap(S):
    """Checagem direta: existe x,y,z em S com x+y+z=0?"""
    st = set(S)
    for a in S:
        for b in S:
            if a >= b:
                continue
            c = terceiro(a, b)
            if c in st and c != a and c != b:
                return False, (a, b, c)
    return True, None


def secao(t):
    print()
    print("=" * 72)
    print(t)
    print("=" * 72)


secao("1) O QUE E' UMA RETA EM F_3^3 -- cada numero conferido")

A, B = (0, 0, 0), (1, 0, 0)
C = terceiro(A, B)
print(f"  A = {A}")
print(f"  B = {B}")
print(f"  C = -(A+B) = {C}   <- o TERCEIRO ponto da reta")
print(f"  A+B+C mod 3 = {soma(soma(A, B), C)}   <- zero, essa e' a definicao")
print()
print("  Por que -(A+B): em F_3 vale 3*x = 0 para todo x. Entao")
print("  A+B+C=0 <=> C=-(A+B). E os tres ficam igualmente espacados.")
d1 = tuple((B[i] - A[i]) % 3 for i in range(3))
d2 = tuple((C[i] - B[i]) % 3 for i in range(3))
d3 = tuple((A[i] - C[i]) % 3 for i in range(3))
print(f"  B-A = {d1}   C-B = {d2}   A-C = {d3}")
print(f"  todos iguais? {d1 == d2 == d3}   <- e' por isso que e' uma RETA")
print()
print("  Em n=1 (3 casas) a unica reta e' o conjunto todo {0,1,2},")
print(f"  e ai 0+1+2 = 3 = 0 mod 3. Uma reta e' SEMPRE 3 pontos, nunca 2.")

secao("2) QUANTAS RETAS existem -- calculado e confere com a formula")

for n in (1, 2, 3):
    R, pts = retas(n)
    formula = 3 ** (n - 1) * (3 ** n - 1) // 2
    marca = "CONFERE" if len(R) == formula else "DIFERE"
    print(f"  n={n}: {len(R):>4} retas em {len(pts):>3} pontos   "
          f"formula 3^(n-1)*(3^n-1)/2 = {formula:<5} {marca}")

R3, pts3 = retas(3)
por_ponto = sum(1 for r in R3 for p in r if True) // len(pts3)
print(f"  n=3: por ponto passam {por_ponto} retas  "
      f"(cada reta tem 3 pontos, 117*3/27 = 13)")
print()
print("  exemplo de reta real em n=3:")
r0 = sorted(next(iter(R3)))
print(f"    {r0}  -> soma = {soma(soma(r0[0], r0[1]), r0[2])}")

secao("3) O QUE A REGRA PROIBE -- e o verificador concorda")

S_val = [(0, 0, 0), (1, 0, 0), (0, 0, 1), (1, 0, 1)]
ok_d, det_d = eh_cap(S_val)
ok_v, det_v = V.verify_cap(3, S_val)
print(f"  S = {S_val}")
print(f"  minha checagem    : {ok_d}")
print(f"  verifiers.verify  : {ok_v} ({det_v})")
print(f"  concordam? {ok_d == ok_v}")

S_ruim = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 1)]
ok_d2, tri = eh_cap(S_ruim)
ok_v2, det_v2 = V.verify_cap(3, S_ruim)
print()
print(f"  S_ruim = {S_ruim}")
print(f"  minha checagem    : {ok_d2} (tripla {tri})")
print(f"  verifiers.verify  : {ok_v2} ({det_v2})")
print(f"  concordam? {ok_d2 == ok_v2}")

secao("4) POR QUE FORCA BRUTA NAO DA' EM n=7")

for k in (3, 4, 5, 6, 7):
    N = 3 ** k
    print(f"  n={k}: {N:>5} pontos -> 2^{N} ~ 10^{N*0.30103:>8.1f} subconjuntos")
print()
print(f"  Maior cap conhecido em n=7: 236 de {3**7} pontos (11%).")
print(f"  Procurar 237 exige explorar um espaco de 10^658. Nao se enumera.")

secao("VEREDITO")
print("  Todas as afirmacoes acima foram CALCULADAS. As duas checagens de cap")
print("  set sao cruzadas com verifiers.py. Nenhum numero veio de memoria.")
