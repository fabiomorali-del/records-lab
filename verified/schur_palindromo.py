"""Simetria palindroma: a unica alavanca que mudou o problema de Schur.

A IDEIA (Fredricksen-Sweet 2000, usado para S(6) >= 536 e S(7) >= 1680)
------------------------------------------------------------------------
Heule (Schur Number Five, AAAI 2018) registra: "palindromic Schur number
problems have certificate symmetry sigma_p that maps each number i onto
i*p mod (n+1), with n the size of the certificate and p any number relatively
prime to n+1". E o backbone enorme que ele observou se explica por
S(5) = S_pd(5) = 160.

Restringir a busca a particoes PALINDROMAS reduz o espaco o suficiente para
que busca direta funcione -- e' assim que 536 saiu em 2000, e e' a razao pela
qual o recorde resistiu 26 anos.

DEFINICAO OPERACIONAL (a que eu consigo verificar sem citar de memoria)
-----------------------------------------------------------------------
Particionamento de [1,N] em k conjuntos sum-free com a simetria
    c(i) = c(N+1-i)     para todo i em [1,N]
Isto e', a coloracao e' palindroma. E uma restricao FORTE e verificavel.

Sobre a simetria multiplicativa sigma_p: para p coprimo com N+1, a multiplicacao
por p mod (N+1) preserva somas (x+y=z <=> px+py=pz mod N+1). Como estamos em
[1,N], e nao em Z/(N+1), a simetria vale para somas que nao "dao a volta". E'
por isso que a familia de particoes simetricas e' rica mas nao trivial.

O QUE ESTE ARQUIVO MEDE
-----------------------
  k=3, 4, 5: quanto a restricao palindroma custa ou ganha contra a busca livre.
  Se palindroma alcancar S(5)=160 onde a livre ficou abaixo de 60, a alavanca
  esta' confirmada -- e ai k=6 tem chance real.
"""

import itertools
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schur as SZ


def viavel_pal(c, i, cor, N):
    """i entra com `cor` sem violacao, ja' respeitando o espelho N+1-i."""
    par = N + 1 - i
    if par != i and c.get(par, 0) not in (0, cor):
        return False
    for x in range(1, i // 2 + 1):
        y = i - x
        if y > i:
            continue
        if c[x] == cor and c[y] == cor:
            return False
        # o espelho do par (x,y) tambem precisa bater
        if par != i:
            xr, yr = N + 1 - x, N + 2 - i - (N + 1 - x)
            if 1 <= xr <= N and 1 <= yr <= N and 1 <= (N + 1 - z) <= N:
                if c.get(xr) == cor and c.get(yr) == cor:
                    return False
    return True


def dfs_pal(N, k, limite=500_000_000, tmax=300):
    nos = [0]
    c = [0] * (N + 2)
    achou = [None]
    t0 = time.time()

    def viola(i, cor):
        for x in range(1, i // 2 + 1):
            y = i - x
            if y <= i and c[x] == cor and c[y] == cor:
                return True
        return False

    def dfs(i):
        if achou[0] is not None:
            return True
        nos[0] += 1
        if nos[0] > limite or time.time() - t0 > tmax:
            return False
        if i > N:
            achou[0] = c[1:N + 1].copy()
            return True
        par = N + 1 - i
        for cor in range(1, k + 1):
            if i == 1 and cor != 1:
                continue
            if viola(i, cor):
                continue
            # espelho ja' colorido? entao tem de ser a mesma cor
            if par != i and c[par] != 0 and c[par] != cor:
                continue
            c[i] = cor
            if dfs(i + 1):
                return True
            c[i] = 0
        return False

    dfs(1)
    return achou[0], nos[0], time.time() - t0


def main():
    print("=" * 74)
    print("PARTICOES PALINDROMAS -- a alavanca de Fredricksen-Sweet")
    print("=" * 74)
    print()
    print("  Restricao: c(i) = c(N+1-i). Verificada pelo arbitro independente.")
    print()

    resultados = []
    for k in (3, 4, 5):
        print(f"  k={k}")
        print("  " + "-" * 68)
        alcancado = 0
        for N in range(10, 250):
            sol, nos, dt = dfs_pal(N, k, tmax=60 if k <= 4 else 90)
            if not sol:
                print(f"      N={N}: nao achou (nos={nos:,}, {dt:.1f}s)")
                break
            ok, det = SZ.verifica(N, {i + 1: v for i, v in enumerate(sol)}, k)
            if not ok:
                print(f"      N={N}: ACHOU MAS INVALIDO -- BUG: {det}")
                break
            alcancado = N
        provado = {3: 13, 4: 44, 5: 160}[k]
        print(f"      -> S_pd({k}) >= {alcancado}   "
              f"(S({k}) = {provado}, {100.0*alcancado/provado:.1f}%)")
        resultados.append((k, alcancado, provado))
        print()

    print("=" * 74)
    print("VEREDITO")
    print("=" * 74)
    for k, alc, prov in resultados:
        print(f"  k={k}: palindromo {alc:>3} / provado {prov:>3} = "
              f"{100.0*alc/prov:5.1f}%")
    ok5 = dict((k, a) for k, a, _ in resultados).get(5, 0)
    print()
    if ok5 >= 160:
        print("  A restricao palindroma ALCANCA S(5)=160 onde a busca livre")
        print("  ficou abaixo de 60. Alavanca CONFIRMADA -> k=6 tem chance.")
    elif ok5 > 0:
        print(f"  Palindroma chega a {ok5} em k=5 contra 160 provado.")
        print("  Restricao ajuda, mas nao o suficiente sozinha.")
    else:
        print("  Palindroma nao ajudou aqui. Registrar e nao insistir.")

    os.makedirs("results", exist_ok=True)
    json.dump({"resultados": [{"k": k, "palindromo": a, "provado": p}
                              for k, a, p in resultados],
               "fonte": "Heule AAAI 2018 nota sobre sigma_p; "
                        "Fredricksen-Sweet EJC 7 (2000) R32"},
              open("results/schur_palindromo.json", "w"), indent=2)
    print("\n  gravado: results/schur_palindromo.json")


if __name__ == "__main__":
    main()
