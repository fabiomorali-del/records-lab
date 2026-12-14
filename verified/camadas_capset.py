"""Busca em TRES CAMADAS -- o espaco que a L123 reduziu, partindo do 236.

POR QUE ESTE ESPACO
-------------------
Toda tripla colinear em F_3^7 soma 0 nas sete coordenadas, logo tambem na
primeira. Cortando por x1 = 0,1,2, todo cap C vira tres camadas A,B,C0 de
F_3^6. E como a primeira coordenada de cada camada e' constante:

  tripla com prefixos (c1,c2,c3) so' existe se c1+c2+c3 = 0 mod 3
  -> ou as tres na MESMA camada, ou exatamente uma em cada camada.

Portanto a validade de (A,B,C0) e' EXATAMENTE:
  (1) A, B, C0 sao caps em F_3^6  (nenhuma tripla dentro de uma camada)
  (2) nao existem a em A, b em B, c em C0 com a+b+c = 0

E (2) tem forma fechada: c = -(a+b). Entao viola se  C0[negtab[A,B]] != vazio.

Teto: 3 * r_3(6) = 3*112 = 336.  Recorde conhecido: 112+112+12 = 236.

DIFERENCA PARA AS TRES BUSCAS ANTERIORES (todas reprovadas no controle)
-----------------------------------------------------------------------
  NuMVC existente              : parte do vazio -> 82 em n=6 (otimo 112)
  vizinhanca completa           : parte do produto (64) -> 83
  funcoes de prioridade         : parte do vazio -> 78
  ESTA                          : parte do 236 CONSTRUIDO (Hill + Hillbar)

E a razao medida em L122: o cap de 236 e' COMPLETO -- nenhum dos 1951 pontos
restantes entra. Logo "adicionar" esta' bloqueado e a busca precisa de RUINA
E RECONSTRUCAO: remove k pontos, reenche de forma gulosa, guarda se melhorou.
Sem isso, a busca fica presa em 236 para sempre -- e 236 NAO e' recorde.

O QUE ESTA BUSCA NAO PROMETE
----------------------------
  Nao promete 237. Achar 237 seria recorde mundial de 1994. O objetivo
  honesto aqui e' MEDIR quanto a estrutura de camadas compra sobre busca
  cega -- e registrar o resultado, batendo ou nao.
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

BLOCOS = [(0, 1, 2), (1, 2, 5), (0, 1, 3), (1, 3, 4), (0, 2, 4),
          (1, 4, 5), (0, 3, 5), (2, 3, 4), (0, 4, 5), (2, 3, 5)]


# ---------------------------------------------------------------- construcoes

def blocos_complementares():
    todos = [frozenset(c) for c in itertools.combinations(range(6), 3)]
    dset = set(frozenset(b) for b in BLOCOS)
    return [tuple(sorted(b)) for b in todos if b not in dset]


def tipo_R():
    return [x for x in itertools.product((1, 2), repeat=6)
            if sum(1 for v in x if v == 2) % 2 == 0]


def tipo_D(blocos):
    out = []
    for b in blocos:
        for vals in itertools.product((1, 2), repeat=3):
            x = [0] * 6
            for i, idx in enumerate(b):
                x[idx] = vals[i]
            out.append(tuple(x))
    return out


def peso1(n=6):
    out = []
    for i in range(n):
        for v in (1, 2):
            x = [0] * n
            x[i] = v
            out.append(tuple(x))
    return out


# ------------------------------------------------------------------ aritmetica

def tabelas(n=6):
    """negtab[a,b] = indice de -(a+b) mod 3; D = digito de cada indice."""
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


def idx(p):
    return sum(int(p[d]) * 3 ** d for d in range(len(p)))


# ------------------------------------------------------------------- validade

def cap_ok(mask, negtab):
    """mascara booleana -> e' cap? (nenhum par distinto com -(a+b) dentro)"""
    ix = np.flatnonzero(mask)
    if len(ix) < 3:
        return True
    M = negtab[np.ix_(ix, ix)]
    tri = mask[M]
    np.fill_diagonal(tri, False)          # a+b com a=b da' a, falso positivo
    return not tri.any()


def cross_ok(A, B, C, negtab):
    """existe a em A, b em B, c em C com a+b+c=0?"""
    ia, ib = np.flatnonzero(A), np.flatnonzero(B)
    if len(ia) == 0 or len(ib) == 0:
        return True
    return not C[negtab[np.ix_(ia, ib)]].any()


def valido(A, B, C, negtab):
    return (cap_ok(A, negtab) and cap_ok(B, negtab) and cap_ok(C, negtab)
            and cross_ok(A, B, C, negtab) and cross_ok(B, A, C, negtab))


# ---------------------------------------------------------------------- busca

def pode_entrar(layer, p, A, B, C, negtab):
    """p entra em `layer` <=> sem tripla nova dentro e sem tripla cruzada."""
    ix = np.flatnonzero(layer)
    # dentro da camada: -(p+q) nao pode estar em layer
    if len(ix) and layer[negtab[p, ix]].any():
        return False
    # cruzado: p contra as outras duas camadas
    if layer is A:
        outros = (B, C)
    elif layer is B:
        outros = (A, C)
    else:
        outros = (A, B)
    (X, Y) = outros
    ixX = np.flatnonzero(X)
    if len(ixX) and Y[negtab[p, ixX]].any():
        return False
    ixY = np.flatnonzero(Y)
    if len(ixY) and X[negtab[p, ixY]].any():
        return False
    return True


def enche(A, B, C, negtab, N, rng, ordem=None):
    """preenchimento guloso: tenta todos os pontos em ordem aleatoria."""
    camadas = [A, B, C]
    pontos = list(range(N))
    if ordem is not None:
        pontos = ordem
    else:
        rng.shuffle(pontos)
    mudou = True
    while mudou:
        mudou = False
        for p in pontos:
            for L in camadas:
                if L[p]:
                    continue
                if pode_entrar(L, p, A, B, C, negtab):
                    L[p] = True
                    mudou = True
    return A, B, C


def main():
    seg = float(sys.argv[1]) if len(sys.argv) > 1 else 240
    print("=" * 78)
    print("BUSCA EM TRES CAMADAS -- F_3^7 fatiado em A,B,C de F_3^6")
    print("=" * 78)
    print()

    N = 3 ** 6
    negtab, D = tabelas(6)

    # semente: o 236 construido
    H = tipo_R() + tipo_D(BLOCOS)
    Hb = tipo_R() + tipo_D(blocos_complementares())
    S12 = peso1(6)
    A = np.zeros(N, dtype=bool)
    B = np.zeros(N, dtype=bool)
    C = np.zeros(N, dtype=bool)
    for x in H:
        A[idx(x)] = True
    for x in Hb:
        B[idx(x)] = True
    for x in S12:
        C[idx(x)] = True

    tot = int(A.sum() + B.sum() + C.sum())
    print(f"  [semente] {int(A.sum())} + {int(B.sum())} + {int(C.sum())} = {tot}")
    print(f"            valida = {valido(A, B, C, negtab)}   (esperado True, 236)")

    # conferir no espaco original F_3^7
    pts6 = [tuple(int(v) for v in D[i]) for i in range(N)]
    cap7 = ([(0,) + pts6[i] for i in np.flatnonzero(A)]
            + [(1,) + pts6[i] for i in np.flatnonzero(B)]
            + [(2,) + pts6[i] for i in np.flatnonzero(C)])
    ok7, det7 = V.verify_cap(7, cap7)
    print(f"            verifiers em F_3^7: {ok7} ({det7})")

    # quantos pontos entram HOJE (sem remover nada)?
    add = 0
    for L, nome in ((A, "A"), (B, "B"), (C, "C")):
        for p in range(N):
            if not L[p] and pode_entrar(L, p, A, B, C, negtab):
                add += 1
    print(f"            adicionaveis sem remover nada: {add}"
          f"   {'<- completo, como esperado (L122)' if add == 0 else ''}")

    print()
    print(f"  [busca] ruina e reconstrucao, {seg:.0f}s")
    print("  " + "-" * 66)

    rng = random.Random(0)
    best = tot
    bestA, bestB, bestC = A.copy(), B.copy(), C.copy()
    t0 = time.time()
    it = 0
    melhoria_t = None
    while time.time() - t0 < seg:
        it += 1
        # 1) ruina: remove k pontos de UMA camada
        A2, B2, C2 = A.copy(), B.copy(), C.copy()
        L = [A2, B2, C2][rng.randrange(3)]
        ix = np.flatnonzero(L)
        k = rng.choice([1, 1, 2, 2, 3, 5])
        if len(ix) <= k:
            continue
        for q in rng.sample(list(ix), min(k, len(ix))):
            L[q] = False
        # 2) reconstroi
        A2, B2, C2 = enche(A2, B2, C2, negtab, N, rng)
        s = int(A2.sum() + B2.sum() + C2.sum())
        if s >= best and valido(A2, B2, C2, negtab):
            if s > best:
                melhoria_t = time.time() - t0
                print(f"      {s} em t+{melhoria_t:.0f}s (it {it}) | "
                      f"{int(A2.sum())}+{int(B2.sum())}+{int(C2.sum())}",
                      flush=True)
            best = s
            bestA, bestB, bestC = A2.copy(), B2.copy(), C2.copy()
            A, B, C = A2, B2, C2
        else:
            A, B, C = bestA.copy(), bestB.copy(), bestC.copy()

    print()
    print("=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print(f"  iters            : {it}")
    print(f"  camadas          : {int(bestA.sum())} + {int(bestB.sum())}"
          f" + {int(bestC.sum())} = {best}")
    print(f"  teto teorico     : 336")
    print(f"  recorde 1994     : 236")
    if best > 236:
        print()
        print("  >>> PASSOU DE 236. Verificar de forma independente antes")
        print("      de qualquer afirmacao de recorde.")
    elif best == 236:
        print()
        print("  Igualou 236 e nao passou. Coerente com L122: o cap conhecido")
        print("  e' COMPLETO, e a estrutura de camadas sozinha nao o supera.")
        print("  Diagnostico: o obstaculo nao esta' em recombinar camadas do")
        print("  Hill cap; esta' em precisar de caps de F_3^6 DIFERENTES de H.")
    else:
        print(f"  Ficou ABAIXO de 236 -- a busca estragou a semente.")

    cap7b = ([(0,) + pts6[i] for i in np.flatnonzero(bestA)]
             + [(1,) + pts6[i] for i in np.flatnonzero(bestB)]
             + [(2,) + pts6[i] for i in np.flatnonzero(bestC)])
    okb, detb = V.verify_cap(7, cap7b)
    print(f"  verificado em F_3^7: {okb} ({detb})")

    os.makedirs("results", exist_ok=True)
    out = "results/camadas_capset.json"
    json.dump({"iters": it, "segundos": seg,
               "camadas": [int(bestA.sum()), int(bestB.sum()),
                           int(bestC.sum())],
               "tamanho": best, "verificado": bool(okb),
               "semente": 236, "teto_teorico": 336,
               "pontos": [list(p) for p in cap7b]},
              open(out, "w"), indent=1)
    print(f"  gravado: {out}")


if __name__ == "__main__":
    main()
