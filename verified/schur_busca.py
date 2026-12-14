"""Busca de particoes sum-free de [1,N] em k cores -- com CONTROLES obrigatorios.

O QUE ESTE ARQUIVO PROVA
------------------------
  S(k) >= N   para o N que ele alcancar. O certificado e' a particao, checada
              pelo verificador independente em verified/schur.py.

O QUE ELE NAO PROVA
-------------------
  Nada sobre upper bounds. "Nao achei N+1" nao e' "N+1 e' impossivel" (L03 do
  projeto). Upper bound exige SAT/DRAT -- nao implementado aqui.

CONTROLES (principio 4: caso de resposta conhecida, MAIOR que o trivial)
------------------------------------------------------------------------
  k=3, N=13  S(3)=13 provado -- a busca TEM de achar
  k=4, N=44  S(4)=44 provado -- a busca TEM de achar
  k=5, N=160 S(5)=160 provado (Heule 2017) -- dificil; se nao achar, esta'
             medido que a busca e' insuficiente ANTES de tentar k=6.

So' se k=4 (e idealmente k=5) reproduzirem e' que k=6 tem algum valor.

ALGORITMO
---------
DFS incremental em i=1..N. Ao colorir i, so' podem surgir violacoes com i como
maior elemento: pares (x, i-x) ja' coloridos. Pares (i, y, i+y) so' sao testados
quando i+y for colorido. Entao a checagem a cada passo e' exata e local.

Simetria quebrada: c[1]=1 fixo (permutacao de cores). Restarts aleatorios na
ordem das cores.
"""

import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schur as SZ


def viavel(c, i, cor, N):
    """i pode receber `cor` sem violacao com i como maior elemento?"""
    for x in range(1, i // 2 + 1):
        y = i - x
        if y > i:
            continue
        if c[x] == cor and c[y] == cor:
            return False
    return True


def busca(N, k, segundos, seed=0, verbose=False):
    """DFS com restarts. Retorna (ok, coloracao, iters)."""
    rng = random.Random(seed)
    t0 = time.time()
    iters = [0]
    melhor = {"n": 0}

    def dfs(i, c):
        if time.time() - t0 > segundos:
            return False
        if i > N:
            return True
        iters[0] += 1
        if i > melhor["n"]:
            melhor["n"] = i
        cores = list(range(1, k + 1))
        rng.shuffle(cores)
        # heuristica: cores menos usadas primeiro quebra simetria
        uso = {cor: sum(1 for v in c.values() if v == cor) for cor in cores}
        cores.sort(key=lambda cor: uso[cor] + rng.random())
        for cor in cores:
            if i == 1 and cor != 1:
                continue
            if viavel(c, i, cor, N):
                c[i] = cor
                if dfs(i + 1, c):
                    return True
                del c[i]
        return False

    for tentativa in range(10**9):
        if time.time() - t0 > segundos:
            break
        c = {}
        if dfs(1, c):
            return True, c, iters[0]
        if melhor["n"] >= N:
            break
        if verbose:
            print(f"      restart {tentativa}: melhor={melhor['n']}", flush=True)
    return False, {}, iters[0]


def maior_prefixo(N, k, segundos, seed=0):
    """Tenta N, N+1, N+2... guardando o melhor alcancado."""
    atual, col = N, None
    t0 = time.time()
    while time.time() - t0 < segundos:
        restante = segundos - (time.time() - t0)
        ok, c, it = busca(atual, k, restante, seed)
        if not ok:
            break
        col = c
        vok, _ = SZ.verifica(atual, c, k)
        if not vok:
            break
        print(f"      ALCANCADO N={atual} k={k} (verificado)", flush=True)
        atual += 1
    return atual - 1, col


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    N0 = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 60

    print("=" * 74)
    print(f"BUSCA SCHUR k={k}  (alvo inicial N={N0}, {seg:.0f}s)")
    print("=" * 74)
    conhecido = {1: 1, 2: 4, 3: 13, 4: 44, 5: 160}.get(k)
    print(f"  S({k}) provado = {conhecido}" if conhecido else
          f"  S({k}) desconhecido; recorde S(6) >= 545 (12/2026); teto 1836")

    t0 = time.time()
    melhor, col = maior_prefixo(N0, k, seg)
    dt = time.time() - t0

    print()
    print(f"  alcancado: S({k}) >= {melhor}   ({dt:.0f}s)")
    if col:
        ok, det = SZ.verifica(melhor, col, k)
        print(f"  verificado pelo arbitro independente: {ok} ({det})")
    else:
        ok = False

    if conhecido is not None:
        razao = 100.0 * melhor / conhecido
        print(f"  CONTROLE: {melhor}/{conhecido} = {razao:.1f}% do otimo")
        if melhor == conhecido:
            print("  >>> CONTROLE PASSOU: a busca reproduz o valor provado.")
        else:
            print("  >>> CONTROLE FALHOU: a busca nao reproduz o provado.")
            print("      Consequencia: qualquer numero em k=6 nao vale (L117).")
    else:
        print(f"  recorde publicado: 545 -> "
              f"{'BATEU/SUPEROU' if melhor >= 545 else 'abaixo'}")

    os.makedirs("results", exist_ok=True)
    out = f"results/schur_k{k}.json"
    json.dump({"k": k, "N": melhor, "verificado": bool(ok),
               "segundos": round(dt, 1), "conhecido": conhecido,
               "coloracao": {str(a): b for a, b in (col or {}).items()}},
              open(out, "w"), indent=1)
    print(f"  gravado: {out}")


if __name__ == "__main__":
    main()
