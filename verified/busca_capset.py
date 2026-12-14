"""Busca de cap sets CORRIGIDA -- e o controle que a reprovou antes.

POR QUE ESTE ARQUIVO EXISTE (e nao o search/capset.py)
------------------------------------------------------
O controle (verified/controle_capset.py) mediu: a busca NuMVC existente acha
80-82 pontos em n=6 onde o otimo PROVADO e' 112 (Potechin 2008) -- 28% abaixo.

Duas diferencas aqui, e as duas sao a correcao apontada pelo controle:

  (a) VIZINHANCA COMPLETA, nao sorteio. A busca antiga escolhia a tripla
      violada ao acaso e depois um ponto ao acaso. Aqui cada passo avalia
      TODOS os candidatos (|conf(t)| exato) e faz o movimento de menor custo.
      Isso e' possivel porque o conflito tem forma fechada:
          conf(t) = { q em S : -(t+q) mod 3 esta' em S }
      (a cada q conflitante corresponde exatamente um parceiro r, entao
      |conf| e' sempre par).

  (b) SEMENTE ESTRUTURAL, nao vazia. A busca antiga partia do vazio. O produto
      de caps e' cap valido (medido: 64 em n=6 = 57.1% do otimo) e da' um
      ponto de partida que o sorteio nao encontra.

O QUE ESTE ARQUIVO **NAO** FAZ
------------------------------
  Nao usa nenhuma construcao que eu nao consiga verificar aqui. Nada de
  "doubling" ou "Hill cap" copiado de memoria -- L116 diz que gabarito se
  extrai, nao se lembra. O produto esta' implementado e o verificador confere.

USO
---
    python verified/busca_capset.py 6 180      # controle: chega a 112?
    python verified/busca_capset.py 7 900      # alvo: passa de 236?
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


def pontos(n):
    return list(itertools.product(range(3), repeat=n))


def tabelas(n):
    """negtab[a,b] = indice de -(a+b) mod 3, coordenada por coordenada.

    Construida por digitos (int8 por digito, somando em int32): a versao
    ingenua (N,N,n) para n=7 precisa de 268MB; esta usa 19MB.
    """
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
    return neg[tab]


def idx(p, n):
    """Indice base-3: i = sum_d p_d * 3^d."""
    return sum(int(p[d]) * 3 ** d for d in range(n))


def produto(A, B):
    return [a + b for a in A for b in B]


def semente_produto(n):
    """Cap por produto de caps de dimensao 1 (2 pontos cada)."""
    base = [(0,), (1,)]
    cur = base
    for _ in range(n - 1):
        cur = produto(cur, base)
    return cur


def verifica(n, S_idx, negtab):
    """Confere pelo MESMO critério do verifiers.py: nenhuma tripla colinear."""
    st = set(S_idx)
    for a in S_idx:
        for b in S_idx:
            if a == b:
                continue
            if int(negtab[a, b]) in st:
                return False, f"tripla ({a},{b})"
    return True, "ok"


def busca(n, segundos, semente="produto", target=None, seed=0, verbose=True):
    rng = random.Random(seed)
    N = 3 ** n
    negtab = tabelas(n)

    if semente == "produto":
        S = {idx(p, n) for p in semente_produto(n)}
    else:
        S = set()

    # preenchimento guloso de conflito zero (barato e sempre seguro)
    def enche(S):
        mudou = True
        while mudou:
            mudou = False
            qs = np.fromiter(S, dtype=np.int64, count=len(S))
            for t in range(N):
                if t in S:
                    continue
                r = negtab[t, qs]
                if not any(int(x) in S for x in r):
                    S.add(t)
                    qs = np.fromiter(S, dtype=np.int64, count=len(S))
                    mudou = True
                    break
        return S

    S = enche(S)
    best, bestS = len(S), set(S)
    t0 = time.time()
    it = 0
    while time.time() - t0 < segundos:
        it += 1
        qs = np.fromiter(S, dtype=np.int64, count=len(S))
        if len(qs) == 0:
            break
        # custo exato de entrar em cada candidato t: |conf(t)|
        cand = np.array([t for t in range(N) if t not in S], dtype=np.int64)
        if len(cand) == 0:
            break
        M = negtab[cand][:, qs]                  # (|cand|, |S|)
        inS = np.zeros(N, dtype=bool)
        inS[qs] = True
        custo = inS[M].sum(axis=1)               # |conf(t)|
        melhor = custo.min()
        escolhas = cand[custo == melhor]
        t = int(escolhas[rng.randrange(len(escolhas))])
        # remove os conflitantes (cada um carrega seu parceiro) e entra
        conf = [int(q) for q in qs[inS[negtab[t, qs]]]]
        for q in conf:
            S.discard(q)
        S.add(t)
        if len(S) > best:
            best, bestS = len(S), set(S)
            if verbose:
                print(f"      novo melhor {best} em t+{time.time()-t0:.0f}s",
                      flush=True)
            if target is not None and best >= target:
                break
        if len(S) < best - 3:            # estagnou: reinicia do melhor
            S = set(bestS)
            S = enche(S)
    return best, sorted(bestS), it, time.time() - t0, negtab


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    alvo = {6: 112, 7: 237}.get(n)
    print("=" * 78)
    print(f"BUSCA CORRIGIDA em F_3^{n} -- vizinhanca completa + semente estrutural")
    print("=" * 78)
    print(f"  referencia: r_3(6)=112 provado | 236 <= r_3(7) <= 284")
    print(f"  semente produto: {len(semente_produto(n))} pontos")
    print(f"  orcamento: {seg:.0f}s | alvo: {alvo}")
    print()

    best, S, it, dt, negtab = busca(n, seg, target=alvo)
    ok, det = verifica(n, S, negtab)

    pts = pontos(n)
    Spts = [pts[i] for i in S]
    okv, detv = V.verify_cap(n, Spts)

    print()
    print(f"  resultado : {best} pontos")
    print(f"  verificado: {okv} ({detv})")
    print(f"  iters     : {it}  tempo: {dt:.0f}s")
    if n == 6:
        print(f"  otimo     : 112 -> {'ATINGIU' if best >= 112 else 'ABAIXO'}"
              f"  ({100.0*best/112:.1f}%)")
    if n == 7:
        print(f"  recorde   : 236 -> {'BATEU' if best > 236 else 'nao bateu'}")
        print(f"  se >236: CANDIDATO A RECORDE (verificar de forma independente)")

    os.makedirs("results", exist_ok=True)
    out = f"results/busca_capset_n{n}.json"
    json.dump({"n": n, "tamanho": best, "verificado": bool(okv),
               "detalhe": detv, "iters": it, "segundos": round(dt, 1),
               "semente": "produto", "alvo": alvo,
               "pontos": [list(p) for p in Spts]},
              open(out, "w"), indent=1)
    print(f"  gravado   : {out}")


if __name__ == "__main__":
    main()
