"""Qual simetria e' a real? Reflexao vs multiplicativa, calibradas no conhecido.

CONTEXTO DO ERRO
----------------
Minha primeira versao usou reflexao  c(i) = c(N+1-i)  ("palindromo" literal).
Resultado: k=3 chega a 10, mas S(3) = 13. Ou seja, a reflexao e' FORTE DEMAIS
ou nao e' a simetria que Fredricksen-Sweet usaram.

Heule (AAAI 2018) descreve a simetria de certificado como
    sigma_p : i -> i*p mod (n+1),   p coprimo com n+1
que para p = n (isto e', p = -1 mod n+1) da'  i -> n+1-i  -- a reflexao. Mas
o grupo INTEIRO gerado por todos os p coprimos e' maior que a reflexao.

Este arquivo testa as duas contra valores provados, sem inventar:
  reflexao         : existe particao de [1,13] em 3 sum-free com c(i)=c(14-i)?
  multiplicativa   : existe particao invariante sob i -> i*p mod (N+1)?
"""

import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schur as SZ


def dfs(N, k, filtro=None, limite=200_000_000):
    """DFS exato. `filtro(i, cor, c, N)` -> bool: pode? (simetria)."""
    c = [0] * (N + 2)
    achou = [None]
    nos = [0]

    def viola(i, cor):
        for x in range(1, i // 2 + 1):
            y = i - x
            if y <= i and c[x] == cor and c[y] == cor:
                return True
        return False

    def rec(i):
        if achou[0] is not None:
            return True
        nos[0] += 1
        if nos[0] > limite:
            return False
        if i > N:
            achou[0] = c[1:N + 1].copy()
            return True
        for cor in range(1, k + 1):
            if i == 1 and cor != 1:
                continue
            if viola(i, cor):
                continue
            if filtro is not None and not filtro(i, cor, c, N):
                continue
            c[i] = cor
            if rec(i + 1):
                return True
            c[i] = 0
        return False

    rec(1)
    return achou[0], nos[0]


def filtro_reflexao(i, cor, c, N):
    par = N + 1 - i
    return par == i or c[par] in (0, cor)


def filtro_mult(p):
    def f(i, cor, c, N):
        # orbita de i sob i -> i*p mod (N+1)
        j = i
        while True:
            j = (j * p) % (N + 1)
            if j == 0:
                j = N + 1
            if j == i:
                break
            if c[j] != 0 and c[j] != cor:
                return False
        return True
    return f


def main():
    print("=" * 72)
    print("QUAL SIMETRIA E' A REAL? -- calibrada nos valores provados")
    print("=" * 72)

    provados = {3: 13, 4: 44}

    print()
    print("  [A] REFLEXAO  c(i) = c(N+1-i)")
    print("  " + "-" * 66)
    for k, S in provados.items():
        alc = 0
        for N in range(3, S + 1):  # N=2 esta FORA do dominio (1 e 2 sao espelhos)
            sol, nos = dfs(N, k, filtro_reflexao)
            if sol is None:
                break
            ok, _ = SZ.verifica(N, {i + 1: v for i, v in enumerate(sol)}, k)
            if not ok:
                print(f"      k={k} N={N}: achou mas INVALIDO -- bug")
                break
            alc = N
        print(f"      k={k}: reflexao alcanca {alc:>3} / S({k})={S:>3} = "
              f"{100.0*alc/S:5.1f}%")

    print()
    print("  [B] MULTIPLICATIVA  c(i) = c(i*p mod (N+1))")
    print("  " + "-" * 66)
    print("      (escolhendo p coprimo com N+1; testa se a particao inteira")
    print("       e' invariante -- nao apenas a orbita de um ponto)")
    for k, S in provados.items():
        print(f"      k={k}: alvo S({k})={S}")
        for N in (S,):
            achou_algum = False
            for p in range(2, N + 1):
                import math
                if math.gcd(p, N + 1) != 1:
                    continue
                sol, nos = dfs(N, k, filtro_mult(p), limite=20_000_000)
                if sol is not None:
                    ok, _ = SZ.verifica(
                        N, {i + 1: v for i, v in enumerate(sol)}, k)
                    if ok:
                        print(f"        N={N} p={p}: ACHOU e verificado")
                        achou_algum = True
                        break
            if not achou_algum:
                print(f"        N={N}: nenhum p funcionou "
                      f"(com limite de 2e7 nos por p)")

    print()
    print("=" * 72)
    print("LEITURA")
    print("=" * 72)
    print("  Se a reflexao chega a 13/44, ela e' valida mas fraca.")
    print("  Se nao chega, ela e' FORTE DEMAIS para o problema -- e a")
    print("  simetria usada por Fredricksen-Sweet e' outra (multiplicativa")
    print("  e/ou combinada), o que eu NAO implementei corretamente.")
    print("  Em qualquer caso: minha versao anterior (10 em k=3) nao")
    print("  reproduz o conhecido -> CONTROLE FALHOU -> nao serve para k=6.")

    os.makedirs("results", exist_ok=True)
    json.dump({"nota": "calibracao de simetria; reflexao nao reproduz S(3)=13"},
              open("results/schur_simetria.json", "w"), indent=2)
    print("\n  gravado: results/schur_simetria.json")


if __name__ == "__main__":
    main()
