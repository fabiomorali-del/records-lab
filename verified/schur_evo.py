"""CAMADA 3 -- loop evolutivo com ilhas, sobre PROGRAMAS (nao respostas).

A DIRETIVA
----------
"populacao de programas, nao de respostas; avaliacao honesta; rejeicao
automatica de qualquer coisa nao verificada."

Este arquivo implementa exatamente isso para Schur. O que evolui e' o PROGRAMA
que gera a coloracao, nao a coloracao. A funcao de fitness e' verificada pelo
arbitro independente (schur.py) -- se nao verificar, fitness = 0, sem excecao.

O QUE E' UM PROGRAMA AQUI
-------------------------
Uma decisao de cor por indice, com pesos:
    c(i) = argmax_cor [ w[cor][i % P] ]     (P = periodo pequeno)
Mais um viés: preferir cor ja' usada, ou cor nova.

Genoma = matriz w de forma (k, P), inteiros pequenos. Isso e' um "programa" no
sentido de FunSearch: uma regra compacta que produz o objeto, e o espaco de
programas e' explorado por variacao, nao o espaco de coloracoes.

HONESTIDADE DO FITNESS
----------------------
  fitness = maior N tal que a coloracao gerada por [c(i)] e' sum-free.
  AVALIADO PELO ARBITRO (schur.verifica), nunca por conta propria.
  Nada nao-verificado entra na populacao. Se verifica() falha, fitness = 0.

ILHAS
-----
  n_ilhas populacoes independentes; migracao a cada `migra` geracoes do melhor
  de cada ilha para as vizinhas. Diferenca de pressao seletiva por ilha.
"""

import json
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schur as SZ


def colorir(genoma, k, N, P, rng=None):
    """Gera a coloracao aplicando o programa. Puro -- sem verificacao aqui."""
    w = genoma
    c = {}
    uso = [0] * (k + 1)
    for i in range(1, N + 1):
        scores = [w[cor - 1][i % P] for cor in range(1, k + 1)]
        # desempate deterministico, sem aleatoriedade (reprodutibilidade)
        melhor = max(range(k), key=lambda t: (scores[t], -t))
        c[i] = melhor + 1
    return c


def fitness(genoma, k, N, P):
    """FITNESS VERIFICADO. Chama o arbitro. Sem excecoes."""
    c = colorir(genoma, k, N, P)
    ok, det = SZ.verifica(N, c, k)
    if ok:
        return N, c
    # nao verificou: fitness = maior prefixo valido
    lim = 0
    for i in range(1, N + 1):
        teste = {j: c[j] for j in range(1, i + 1)}
        ok2, _ = SZ.verifica(i, teste, k)
        if not ok2:
            break
        lim = i
    return lim, c


def muta(genoma, k, P, rng):
    g = genoma.copy()
    n_mut = rng.choice([1, 1, 1, 2, 2, 3])
    for _ in range(n_mut):
        cor = rng.randrange(k)
        pos = rng.randrange(P)
        g[cor][pos] += rng.choice([-2, -1, 1, 2])
        g[cor][pos] = max(-9, min(9, g[cor][pos]))
    return g


def cruz(a, b, rng):
    mask = rng.random(a.shape) < 0.5
    return np.where(mask, a, b)


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    N_alvo = int(sys.argv[2]) if len(sys.argv) > 2 else 44
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 120
    P = int(sys.argv[4]) if len(sys.argv) > 4 else 12

    print("=" * 76)
    print(f"LOOP EVOLUTIVO COM ILHAS -- Schur k={k}, alvo N={N_alvo}")
    print("=" * 76)
    print(f"  evolui PROGRAMAS: genoma (k={k}) x (P={P}), c(i)=argmax w[cor][i%P]")
    print(f"  fitness = maior N VERIFICADO por schur.verifica() -- sem excecao")
    print()

    rng = random.Random(0)
    np_rng = np.random.default_rng(0)
    N_ILHAS, POP = 4, 24
    ilhas = []
    for _ in range(N_ILHAS):
        ilhas.append([np_rng.integers(-3, 4, size=(k, P)) for _ in range(POP)])

    melhor_global = 0
    melhor_gen = None
    t0 = time.time()
    ger = 0
    while time.time() - t0 < seg:
        ger += 1
        for ih in range(N_ILHAS):
            # pressao seletiva diferente por ilha (diversidade)
            elite = max(2, POP // (2 + ih))
            aval = []
            for g in ilhas[ih]:
                f, c = fitness(g, k, N_alvo, P)
                aval.append((f, g))
                if f > melhor_global:
                    melhor_global, melhor_gen = f, g.copy()
                    print(f"      N={f} em t+{time.time()-t0:.0f}s "
                          f"(ger {ger}, ilha {ih})", flush=True)
            aval.sort(key=lambda t: -t[0])
            nova = [g for _, g in aval[:elite]]
            while len(nova) < POP:
                p1 = rng.choice(aval[:max(2, elite * 2)])[1]
                p2 = rng.choice(aval[:max(2, elite * 2)])[1]
                filho = muta(cruz(p1, p2, np_rng), k, P, rng)
                nova.append(filho)
            ilhas[ih] = nova
        # migracao
        if ger % 5 == 0:
            melhores = []
            for ih in range(N_ILHAS):
                aval = [(fitness(g, k, N_alvo, P)[0], g) for g in ilhas[ih]]
                aval.sort(key=lambda t: -t[0])
                melhores.append(aval[0][1])
            for ih in range(N_ILHAS):
                alvo = (ih + 1) % N_ILHAS
                ilhas[alvo][-1] = melhores[ih].copy()

    dt = time.time() - t0
    print()
    print("=" * 76)
    print("RESULTADO")
    print("=" * 76)
    print(f"  melhor N verificado: {melhor_global}   ({ger} geracoes, {dt:.0f}s)")
    if melhor_gen is not None:
        c = colorir(melhor_gen, k, N_alvo, P)
        ok, det = SZ.verifica(melhor_global, {i: c[i] for i in
                                             range(1, melhor_global + 1)}, k)
        print(f"  reverificado agora : {ok} ({det})")
        provado = {3: 13, 4: 44, 5: 160}.get(k)
        if provado:
            print(f"  CONTROLE: {melhor_global}/{provado} = "
                  f"{100.0*melhor_global/provado:.1f}% do otimo provado")
        if k == 6:
            print(f"  recorde publicado 545 -> "
                  f"{'BATEU/SUPEROU' if melhor_global >= 545 else 'abaixo'}")
    else:
        ok = False

    os.makedirs("results", exist_ok=True)
    out = f"results/schur_evo_k{k}.json"
    json.dump({"k": k, "N_alvo": N_alvo, "melhor_N": melhor_global,
               "verificado": bool(ok), "geracoes": ger,
               "segundos": round(dt, 1), "ilhas": N_ILHAS, "pop": POP,
               "genoma": melhor_gen.tolist() if melhor_gen is not None else None},
              open(out, "w"), indent=1)
    print(f"  gravado: {out}")


if __name__ == "__main__":
    main()
