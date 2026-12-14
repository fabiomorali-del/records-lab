"""Busca no espaco de FUNCOES DE PRIORIDADE -- nao no espaco de conjuntos.

POR QUE MUDAR DE ESPACO
-----------------------
Duas buscas locais, ambas reprovadas no controle (n=6, otimo 112):
    NuMVC existente             : 80-82   (28% abaixo)
    vizinhanca completa + produto: 83      (26% abaixo)
A segunda melhorou 3 pontos em 200s = ruido. Conclusao medida: o problema NAO
e' forca de busca local. 112 tem estrutura que hill-climbing em conjuntos nao
encontra -- toda vizinha de um cap de 100 e' outro cap de ~100.

A IDEIA (FunSearch, Romera-Paredes et al. 2023, Nature 625)
-----------------------------------------------------------
Nao se busca o CONJUNTO. Busca-se uma FUNCAO DE PRIORIDADE p: F_3^n -> R.
Depois, guloso: ordena os N pontos por p, e vai adicionando o que for compativel
com os ja' escolhidos. A ordem determina o resultado; a funcao e' o "programa".

Espaco de busca: coeficientes de p (linear + quadratico). MUITO menor que
subconjuntos, e cada avaliacao e' um guloso O(N * |S|).

    p(x) = sum_i a_i x_i + sum_{i<j} b_ij x_i x_j + sum_i c_i x_i^2

Isto e' exatamente a Camada 1 (gerador) operando sobre programas em vez de
respostas -- o ponto que o proprio projeto identificou como gargalo.

O QUE E' NOSSO E O QUE NAO E'
-----------------------------
  NAO e' nosso: a ideia de buscar prioridade (FunSearch 2023); o problema.
  E' nosso    : os coeficientes encontrados, e a medicao de que busca em
                conjuntos falha onde busca em programas funciona.
  Se bater 236 em n=7, o CONJUNTO e' recorde verificavel e independente do
  metodo -- mas a prioridade precisa ser publicada junto para ser reproduzivel.
"""

import itertools
import json
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verifiers as V


def tabelas(n):
    N = 3 ** n
    pw = [3 ** d for d in range(n)]
    D = np.zeros((N, n), dtype=np.int8)
    for i in range(N):
        x = i
        for d in range(n):
            D[i, d] = x % 3
            x //= 3
    neg = np.zeros(N, dtype=np.int32)
    for i in range(N):
        neg[i] = sum((3 - int(D[i, d])) % 3 * pw[d] for d in range(n))
    tab = np.zeros((N, N), dtype=np.int32)
    for d in range(n):
        tab += ((D[:, d][:, None].astype(np.int16) + D[:, d][None, :]) % 3
                ).astype(np.int32) * pw[d]
    return neg[tab], D


def features(D, n):
    """Matriz de features (N, F): 1, x_i, x_i*x_j, x_i^2."""
    N = len(D)
    cols = [np.ones((N, 1), dtype=np.float64)]
    for i in range(n):
        cols.append(D[:, i:i + 1].astype(np.float64))
    for i in range(n):
        for j in range(i + 1, n):
            cols.append((D[:, i] * D[:, j]).astype(np.float64)[:, None])
    for i in range(n):
        cols.append((D[:, i] ** 2).astype(np.float64)[:, None])
    return np.hstack(cols)


def guloso(X, negtab, perm):
    """Adiciona na ordem `perm`; mantem se nao conflita. Retorna indices."""
    N = len(perm)
    S = set()
    for t in perm:
        t = int(t)
        if len(S) == 0:
            S.add(t)
            continue
        qs = np.fromiter(S, dtype=np.int64, count=len(S))
        r = negtab[t, qs]
        inS = set(S)
        if not any(int(x) in inS for x in r):
            S.add(t)
    return sorted(S)


def avalia(peso, X, negtab, ordem_base):
    score = X @ peso
    # ordem: maior score primeiro; desempate pela ordem base (deterministico)
    perm = ordem_base[np.argsort(-score, kind="stable")]
    return guloso(X, negtab, perm)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    alvo = {6: 112, 7: 237}.get(n)

    print("=" * 78)
    print(f"BUSCA EM FUNCOES DE PRIORIDADE -- F_3^{n}")
    print("=" * 78)
    ref = {6: "otimo provado 112 (Potechin 2008)",
           7: "recorde 236; teto 284"}.get(n, "-")
    print(f"  referencia: {ref}")
    print(f"  orcamento : {seg:.0f}s")
    print()

    negtab, D = tabelas(n)
    X = features(D, n)
    N, F = X.shape
    ordem_base = np.arange(N)
    rng = np.random.default_rng(0)

    print(f"  pontos={N}  features={F}")
    print()

    # controle: a prioridade trivial (constante) reproduz o guloso por indice
    S0 = avalia(np.zeros(F), X, negtab, ordem_base)
    ok0, _ = V.verify_cap(n, [tuple(int(v) for v in D[i]) for i in S0])
    print(f"  [linha de base] p=const -> |S|={len(S0)}  verificado={ok0}")

    melhor_peso = np.zeros(F)
    melhor_S = S0
    melhor_t = time.time()
    t0 = time.time()
    it = 0
    while time.time() - t0 < seg:
        it += 1
        if it == 1:
            peso = np.zeros(F)
            peso[0] = 0.0
        else:
            # perturba o melhor
            escala = 1.0 / (1.0 + it / 500.0)
            peso = melhor_peso + rng.normal(0, escala, size=F)
        S = avalia(peso, X, negtab, ordem_base)
        if len(S) > len(melhor_S):
            melhor_peso, melhor_S = peso.copy(), S
            melhor_t = time.time() - t0
            print(f"      {len(S)} pontos em t+{melhor_t:.0f}s (it {it})",
                  flush=True)
            if alvo is not None and len(S) >= alvo:
                break
    it = it

    pts = [tuple(int(v) for v in D[i]) for i in melhor_S]
    okv, detv = V.verify_cap(n, pts)
    print()
    print(f"  resultado : {len(pts)} pontos")
    print(f"  verificado: {okv} ({detv})")
    print(f"  iters     : {it}")
    if n == 6:
        print(f"  otimo 112 -> {'ATINGIU' if len(pts) >= 112 else 'ABAIXO'}"
              f" ({100.0*len(pts)/112:.1f}%)")
    if n == 7:
        print(f"  recorde 236 -> {'BATEU: CANDIDATO A RECORDE' if len(pts) > 236 else 'nao bateu'}")

    os.makedirs("results", exist_ok=True)
    out = f"results/prioridade_n{n}.json"
    json.dump({"n": n, "tamanho": len(pts), "verificado": bool(okv),
               "iters": it, "peso": [float(x) for x in melhor_peso],
               "pontos": [list(p) for p in pts]},
              open(out, "w"), indent=1)
    print(f"  gravado   : {out}")


if __name__ == "__main__":
    main()
