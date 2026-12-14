"""ZARANKIEWICZ z(n;2) por OTIMIZACAO DIRETA da matriz -- sem restricao de familia.

Ver L78: a familia circulante tem teto exato 5n (provado por exaustao em n=33:
nenhum S de tamanho 6 livre de paralelogramo). Em n=33 isso da' 165 contra
lower bound 195. Circulante esta' fechada.

Este arquivo ataca o problema na forma geral: achar uma familia de n subconjuntos
de [n] com |A_i & A_j| <= 1 para todo i != j, maximizando sum |A_i|.
Equivalente: grafo bipartido n+n sem C4, maximizando arestas.

GERADOR: busca local com reparo. Estado = lista de n bitmasks.
  movimento 1: adicionar uma coluna a uma linha (se nao criar C4)
  movimento 2: remover uma coluna de uma linha
  movimento 3: troca (remove de uma linha, adiciona em outra)
  movimento 4 (o importante): KEMPE/realocacao -- reconstruir uma linha do zero
                            com o maior subconjunto valido possivel
Aceitacao: hill-climb com reinicios aleatorios + ruido (basin hopping).
Nenhum passo viola a restricao: todas as solucoes intermediarias sao validas.

VERIFICADOR: reimplementacao independente (bitmask), comparada por forca bruta
em n<=5 contra a definicao. Ver docs/LICOES.md L78.

USO
    python zarankiewicz_busca.py --n 33 --secs 60 --seeds 4
    python zarankiewicz_busca.py --n 8  --secs 5           # deve dar 24
"""
import argparse
import json
import os
import random
import time


# ------------------------------------------------------------ verificador ----
def conflita(masks, n):
    """Retorna (i,j) com |A_i & A_j| >= 2, ou None. O(n^2) com bitmask."""
    ativos = [i for i in range(n) if masks[i]]
    for a in range(len(ativos)):
        ma = masks[ativos[a]]
        for b in range(a + 1, len(ativos)):
            if (ma & masks[ativos[b]]).bit_count() >= 2:
                return (ativos[a], ativos[b])
    return None


def total(masks):
    return sum(m.bit_count() for m in masks)


def verifica(masks, n, valor):
    if len(masks) != n:
        return False, f"{len(masks)} linhas != {n}"
    if any(m < 0 or m >= (1 << n) for m in masks):
        return False, "bit fora do alcance"
    c = conflita(masks, n)
    if c is not None:
        return False, f"2x2 de 1s nas linhas {c}"
    if total(masks) != valor:
        return False, f"conta {total(masks)} != declarado {valor}"
    return True, f"z({n};2) >= {valor} VERIFICADO"


# ---------------------------------------------------------------- gerador ----
def pode_adicionar(masks, n, i, col):
    """Adicionar `col` a linha i cria C4? Checa |A_i & A_j| para todo j!=i."""
    novo = masks[i] | (1 << col)
    for j in range(n):
        if j != i and (novo & masks[j]).bit_count() >= 2:
            return False
    return True


def melhor_linha(masks, n, i, rng):
    """Reconstroi a linha i do zero: maior subconjunto de colunas permitido."""
    base = [j for j in range(n) if j != i]
    outras = [masks[j] for j in base]
    # colunas proibidas: as que ja' aparecem >=2 vezes... na pratica: construir
    candidatas = list(range(n))
    rng.shuffle(candidatas)
    nova = 0
    for col in candidatas:
        bit = 1 << col
        ok = True
        for mj in outras:
            if ((nova | bit) & mj).bit_count() >= 2:
                ok = False
                break
        if ok:
            nova |= bit
    return nova


def otimiza(n, secs, seed):
    rng = random.Random(seed)
    # inicio: diagonal (cada linha tem 1) -- sempre valido, total n
    masks = [1 << i for i in range(n)]
    melhor_global = list(masks)
    melhor_val = total(masks)
    t0 = time.time()
    reinicios = 0

    while time.time() - t0 < secs:
        reinicios += 1
        # --- hill climbing por reconstrucao de linhas ---
        for _ in range(6):
            ordem = list(range(n))
            rng.shuffle(ordem)
            mudou = False
            for i in ordem:
                nova = melhor_linha(masks, n, i, rng)
                if nova.bit_count() > masks[i].bit_count():
                    masks[i] = nova
                    mudou = True
                elif nova.bit_count() == masks[i].bit_count() and rng.random() < 0.3:
                    masks[i] = nova      # movimento lateral (plateau)
                    mudou = True
            if not mudou:
                break
        v = total(masks)
        if v > melhor_val:
            melhor_val = v
            melhor_global = list(masks)
        # --- perturbacao: apaga uma linha e re-otimiza (basin hopping) ---
        if time.time() - t0 > secs:
            break
        i = rng.randrange(n)
        masks[i] = 1 << rng.randrange(n)
        # repara qualquer conflito introduzido
        c = conflita(masks, n)
        if c:
            a, b = c
            masks[b] &= ~(masks[b] & masks[a] & ~(1 << (masks[a] & -masks[a]).bit_length() - 1))
            if conflita(masks, n):
                masks[b] = 1 << b
        if total(masks) > melhor_val:
            melhor_val = total(masks)
            melhor_global = list(masks)

    ok, det = verifica(melhor_global, n, melhor_val)
    return {"n": n, "seed": seed, "valor": melhor_val, "ok": bool(ok),
            "detalhe": det, "reinicios": reinicios, "masks": melhor_global}


def tarefa(arg):
    return otimiza(*arg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=33)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()

    # referencia: A072567 (z(n,n;2,2))
    A072567 = [1, 3, 6, 9, 12, 16, 21, 24, 29, 34, 39, 45, 52, 56, 61, 67, 74,
               81, 88, 96, 105, 108, 115, 122, 130, 137, 144, 152, 161, 168,
               176, 184, 192, 200]
    # lower/upper oficiais do leaps-in-bounds
    OFICIAL = {33: (195, 202), 34: (204, 211), 35: (213, 221), 36: (221, 230),
               37: (228, 239), 38: (238, 247)}

    print(f"ZARANKIEWICZ z({a.n};2) -- busca direta  "
          f"{a.seeds} seeds x {a.secs}s, {a.procs} procs")
    if a.n < len(A072567):
        print(f"A072567[{a.n}] = {A072567[a.n]}   (sequencia exata)")
    if a.n in OFICIAL:
        lb, ub = OFICIAL[a.n]
        print(f"leaps-in-bounds: lower={lb}  upper={ub}")
    print()

    import multiprocessing as mp
    tarefas = [(a.n, a.secs, 900 + s) for s in range(a.seeds)]
    with mp.Pool(min(a.procs, a.seeds)) as pool:
        out = pool.map(tarefa, tarefas)

    print(f"{'seed':>5} {'valor':>7} {'verif':>6} {'reinic':>7}  detalhe")
    print("-" * 64)
    for r in sorted(out, key=lambda x: -x["valor"]):
        print(f"{r['seed']:>5} {r['valor']:>7} "
              f"{'PASS' if r['ok'] else 'FAIL':>6} {r['reinicios']:>7}  "
              f"{r['detalhe'][:30]}")

    best = max(out, key=lambda r: r["valor"])
    print(f"\nMELHOR: {best['valor']}")
    if a.n in OFICIAL:
        lb, ub = OFICIAL[a.n]
        print(f"  vs lower {lb}: {'SUPEROU' if best['valor'] > lb else ('IGUALOU' if best['valor'] == lb else f'abaixo ({lb-best['valor']})')}")
        print(f"  vs upper {ub}: {'RECORDE!' if best['valor'] > ub else 'nao'}")
    os.makedirs("results", exist_ok=True)
    p = f"results/zarankiewicz_busca_{a.n}.json"
    json.dump({"n": a.n, "runs": out}, open(p, "w"), indent=2)
    print(f"\nsalvo em {p}")


if __name__ == "__main__":
    main()
