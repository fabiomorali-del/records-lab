"""ZARANKIEWICZ z(n;t): o maximo de 1s numa matriz n x n sem submatriz t x t de 1s.

POR QUE ESTE ALVO (criterio do usuario, aplicado com dados do _data/open_targets.yml)
-------------------------------------------------------------------------------------
"problemas onde a verificacao e' barata, deterministica e completa, e o espaco de
construcoes e' grande."

  verificacao: bitmask + bit_count, O(t * n^2). Microsssegundos. EXATA.
               verificado em scripts/certificates/families/zarankiewicz.py
               (all_ones_rows usa recursao sobre bitmasks compartilhados).
  espaco:      2^(n^2) matrizes n x n. Para n=33: 10^327.
  gap:         z(33;2) lower=195 upper=202, gap=7 (rel 3,6%)
               z(37;2) lower=228 upper=239, gap=11 (rel 4,8%)
  tentado:     NUNCA (registro do records-lab: so' ramsey e capset)

CONSTRUCAO
----------
Para t=2 o problema e' "sem 2x2 de 1s", que equivale a um GRAFO BIPARTIDO sem
C4 (K_{2,2}-livre). z(n;2) = max arestas em biparticionado K_{2,2}-livre.

Isso da' acesso a construcoes ALGEBRICAS conhecidas:
  - reticulado finito: arestas (i,j) com i,j em subgrupos
  - diferencca de conjuntos: matriz Toeplitz/Circulante com conjunto B (Sidon-like)
  - C4-free esparso por construcao de Erdos-Renyi (nao construtivo)

A familia CIRCULANTE e' a mais promissora e a mais barata: para n primo, a
matriz circulante determinada por um conjunto S de diferencas. K_{2,2}-livre
significa... (verificar condicao abaixo).

VERIFICADOR
-----------
Reimplementado aqui de forma independente (bitmask), e o resultado e' conferido
contra a definicao direta por forca bruta em matrizes pequenas (teste de
calibracao n<=8), pra garantir que o instrumento fecha.

USO
---
    python camada13_zarankiewicz.py --n 8 --t 2 --secs 10      # calibracao
    python camada13_zarankiewicz.py --n 33 --t 2 --secs 60
"""
import argparse
import itertools
import json
import os
import random
import sys
import time


# ------------------------------------------------- verificador independente ---
def tem_txt(masks, n, t):
    """Existe submatriz t x t de 1s? Bitmask + bit_count, O(C(n,t))."""
    if t == 2:
        # otimizacao: pares de linhas com >=2 colunas em comum
        idx = [i for i in range(n) if masks[i]]
        for a in range(len(idx)):
            ma = masks[idx[a]]
            for b in range(a + 1, len(idx)):
                if (ma & masks[idx[b]]).bit_count() >= 2:
                    return True
        return False
    # geral: recursao sobre linhas compartilhando >= t colunas
    def ext(chosen, common, start):
        if len(chosen) == t:
            return True
        for i in range(start, n - (t - len(chosen)) + 1):
            shared = common & masks[i]
            if shared.bit_count() >= t:
                if ext(chosen + (i,), shared, i + 1):
                    return True
        return False
    return ext((), (1 << n) - 1, 0)


def conta_uns(masks):
    return sum(m.bit_count() for m in masks)


def verifica(masks, n, t, valor):
    """CAMADA 2: veredito."""
    if len(masks) != n:
        return False, f"{len(masks)} linhas, esperado {n}"
    for i, m in enumerate(masks):
        if m < 0 or m >= (1 << n):
            return False, f"linha {i} fora do alcance"
    if tem_txt(masks, n, t):
        return False, f"tem submatriz {t}x{t} de 1s"
    c = conta_uns(masks)
    if c != valor:
        return False, f"conta {c}, declarado {valor}"
    return True, f"z({n};{t}) >= {c} verificado"


# ------------------------------------------------- construtores circulantes ---
def circulante_masks(n, S):
    """Matriz circulante: M[i][j]=1 sse (j-i) mod n in S.

    K_{2,2}-livre (t=2) sse: para quaisquer dois deslocamentos distintos
    d1,d2 in S, ... a condicao e' que S seja um conjunto de diferencia
    (todos os d1-d2 distintos, i.e., S e' Sidon em Z_n). Verificamos
    diretamente, nao por formula -- o verificador decide.
    """
    rows = []
    for i in range(n):
        m = 0
        for j in range(n):
            if (j - i) % n in S:
                m |= (1 << j)
        rows.append(m)
    return rows


def melhor_circulante(n, t, secs, seed):
    """Busca S (conjunto de deslocamentos) que maximize |S| mantendo K_{t,t}-livre."""
    rng = random.Random(seed)
    melhor = {"valor": 0, "S": None}
    t0 = time.time()
    elementos = list(range(1, n))     # evita d=0 (diagonal) como convencao
    while time.time() - t0 < secs:
        # comeca com S aleatorio e remove conflitos (decrescimento, como L75)
        k = rng.randint(1, max(1, len(elementos)))
        S = set(rng.sample(elementos, min(k, len(elementos))))
        mudou = True
        while mudou:
            mudou = False
            masks = circulante_masks(n, S)
            if tem_txt(masks, n, t):
                # remove um elemento ao acaso (nao trivial achar o culpado)
                if S:
                    S.discard(rng.choice(list(S)))
                    mudou = True
                else:
                    break
        masks = circulante_masks(n, S)
        if not tem_txt(masks, n, t):
            c = conta_uns(masks)
            if c > melhor["valor"]:
                melhor = {"valor": c, "S": sorted(S)}
    return melhor


def tarefa(arg):
    n, t, secs, seed = arg
    r = melhor_circulante(n, t, secs, seed)
    if r["S"] is None:
        return {"n": n, "t": t, "seed": seed, "valor": 0, "ok": False,
                "detalhe": "nenhum S valido", "S": None, "seconds": secs}
    masks = circulante_masks(n, r["S"])
    ok, det = verifica(masks, n, t, r["valor"])
    return {"n": n, "t": t, "seed": seed, "valor": r["valor"], "ok": bool(ok),
            "detalhe": det, "S": r["S"], "seconds": secs,
            "masks": masks}


# ------------------------------------------------------------- calibracao ----
def z2_exato(n):
    """z(n;2) EXATO por DFS com poda. Sem amostragem.

    A versao anterior desta calibracao varria bits a cada `passo` e por isso
    PULAVA as solucoes boas: deu 10 em n=5 quando o valor exato e' 12
    (A072567, e L78 no docs/LICOES.md). O erro era do teste, nao do
    verificador -- mas um teste que subestima o otimo silenciosamente
    "prova" tetos falsos, entao ele nao pode existir no repositorio.

    Aqui as linhas sao bitmasks (1..2^n); escolhemos n delas em ordem
    crescente, podando quando nem com n-len escolhidas restantes se
    alcanca o melhor conhecido.
    """
    best = 0
    bestm = None
    linhas = list(range(1 << n))

    def ok_novo(sel, m):
        for s in sel:
            if (s & m).bit_count() >= 2:
                return False
        return True

    def dfs(sel, inicio, total):
        nonlocal best, bestm
        restam = n - len(sel)
        if total + restam * n <= best:
            return
        if restam == 0:
            if total > best:
                best, bestm = total, list(sel)
            return
        for idx in range(inicio, len(linhas)):
            m = linhas[idx]
            if ok_novo(sel, m):
                dfs(sel + [m], idx + 1, total + m.bit_count())

    dfs([], 0, 0)
    return best, bestm


def calibracao(n_max=6):
    """Exato, nao amostrado: compara o otimo com A072567 e valida o verificador.

    n_max=6 e' deliberado: o DFS exato explode (n=7 leva ~111 s, n=8 inviavel),
    e um teste de calibracao que estoura timeout nao calibra nada. n=1..6 ja'
    exercita o verificador em 6 escalas e em todos os casos pequenos de A072567.
    """
    A072567 = [1, 3, 6, 9, 12, 16, 21, 24]     # z(1..8;2)
    print(f"CALIBRACAO EXATA (DFS com poda) vs A072567, n=1..{n_max}")
    print(f"{'n':>3} {'DFS exato':>10} {'A072567':>8} {'bate':>5}  verificador")
    print("-" * 52)
    falhas = 0
    for n in range(1, n_max + 1):
        best, masks = z2_exato(n)
        esperado = A072567[n - 1]
        if masks is None:
            ok, det = True, "n=1 trivial"
        else:
            ok, det = verifica(masks, n, 2, best)
        marca = "SIM" if best == esperado else "NAO"
        if best != esperado or not ok:
            falhas += 1
        print(f"{n:>3} {best:>10} {esperado:>8} {marca:>5}  {'PASS' if ok else 'FAIL'} {det[:16]}")
    print()
    if falhas:
        print(f"*** {falhas} DIVERGENCIAS -- nao usar este instrumento ***")
    else:
        print(f"OK: otimo exato e verificador concordam com A072567 em n=1..{n_max}")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--t", type=int, default=2)
    ap.add_argument("--secs", type=float, default=10)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--calib", action="store_true")
    a = ap.parse_args()

    if a.calib:
        calibracao()
        return

    KNOWN = {"zarankiewicz-33-2": (33, 2, 195, 202),
             "zarankiewicz-37-2": (37, 2, 228, 239)}

    print(f"ZARANKIEWICZ z({a.n};{a.t})  {a.seeds} seeds x {a.secs}s, circulantes")
    tarefas = [(a.n, a.t, a.secs, 500 + s) for s in range(a.seeds)]
    import multiprocessing as mp
    with mp.Pool(min(8, os.cpu_count() or 1)) as pool:
        out = pool.map(tarefa, tarefas)

    print(f"{'seed':>5} {'valor':>7} {'verif':>6}  detalhe")
    print("-" * 60)
    for r in sorted(out, key=lambda x: -x["valor"]):
        print(f"{r['seed']:>5} {r['valor']:>7} "
              f"{'PASS' if r['ok'] else 'FAIL':>6}  {r['detalhe'][:38]}")

    best = max(out, key=lambda r: r["valor"])
    print()
    print(f"MELHOR: {best['valor']}")
    chave = f"zarankiewicz-{a.n}-{a.t}"
    if chave in KNOWN:
        _, _, lb, ub = KNOWN[chave]
        print(f"  lower conhecido={lb}  upper={ub}")
        print(f"  superou lower? {'SIM' if best['valor'] > lb else 'NAO'}")
        print(f"  superou upper? {'SIM -- RECORDE' if best['valor'] > ub else 'nao'}")

    os.makedirs("results", exist_ok=True)
    p = f"results/zarankiewicz_{a.n}_{a.t}.json"
    json.dump({"n": a.n, "t": a.t, "runs": out}, open(p, "w"), indent=2)
    print(f"\nsalvo em {p}")


if __name__ == "__main__":
    main()
