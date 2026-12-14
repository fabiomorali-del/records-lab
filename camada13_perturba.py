"""PERTURBACAO DO PRODUTO: trocar fibras cheias por esparsas com realocacao.

BASE EMPIRICA (docs/LICOES.md L73/L74)
--------------------------------------
- B x B = 81 em F_3^6 e' cap e e' MAXIMAL: greedy adiciona +0. Otimo e' 112.
- A x A = 16 em F_3^4 e' cap e MAXIMAL. Otimo e' 20.
- A assinatura de fibras do otimo de n=4 e' (1,1,1,1,4,4,4,4) em 20/20 caps
  enumerados -- ou seja, o otimo PERTURBA o produto, nao o estende.

Logo: extensao e' impossivel por aritmetica. Perturbacao e' o unico caminho
com espaco.

O GERADOR
---------
Partir de P = X x Y (produto de caps). Escolher k fibras (pontos de X, fixando
a segunda metade do produto) e:
  1. remover a fibra cheia (|Y| pontos)
  2. recolocar |Y| pontos livres nas mesmas fibras, escolhidos para nao criar
     retas com o resto do conjunto

Isso preserva o tamanho por enquanto. Para CRESCER, a perturbacao muda a
geometria o bastante para abrir espaco para pontos extras -- que e exatamente
o que o otimo de n=4 faz (troca 1 fibra cheia por 1 unitaria em cada bloco
e realoca 4).

ORDEM DE VALIDACAO (obrigatoria)
--------------------------------
n=4 primeiro: o gerador TEM de transformar A x A (16) em um cap de 20.
Se nao conseguir, nao vale rodar em n=6.

USO
---
    python camada13_perturba.py --n 4 --tentativas 2000
    python camada13_perturba.py --n 6 --tentativas 2000
"""
import argparse
import itertools
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifiers as V

OTIMO = {2: 4, 3: 9, 4: 20, 5: 45, 6: 112, 7: 236}


def e_cap(S, n):
    st = set(S)
    L = list(st)
    m = len(L)
    for i in range(m):
        a = L[i]
        for j in range(i + 1, m):
            b = L[j]
            c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
            if c in st:
                return False
    return True


def cap_otimo_pequeno(n):
    alvo = OTIMO[n]
    pts = list(itertools.product(range(3), repeat=n))

    def rec(i, cur):
        if len(cur) == alvo:
            return list(cur)
        if i >= len(pts) or len(cur) + (len(pts) - i) < alvo:
            return None
        p = pts[i]
        ok = True
        for a in cur:
            c = tuple((-(a[k] + p[k])) % 3 for k in range(n))
            if c in cur or c == p:
                ok = False
                break
        if ok:
            cur.append(p)
            r = rec(i + 1, cur)
            if r:
                return r
            cur.pop()
        return rec(i + 1, cur)

    return rec(0, [])


def livre(S_set, p, n):
    """p pode entrar em S sem criar reta?"""
    for a in S_set:
        c = tuple((-(a[k] + p[k])) % 3 for k in range(n))
        if c in S_set or c == p:
            return False
    return True


def perturba(n, X, Y, rng, k_fibras, tentativas):
    """Remove k fibras cheias E realoca a POSICAO das fibras cheias.

    L74/L75: o otimo de n=4 tem 4 fibras cheias + 4 unitarias, e uma das
    fibras cheias NAO e' a mesma do produto base -- ele troca a POSICAO.
    A versao anterior preservava as 4 fibras originais e por isso parava em 18
    (4 cheias + 2 unitarias). Aqui a fibra cheia pode migrar, e uma fibra
    original pode virar unitaria.
    """
    d = len(X[0])
    base = set(tuple(x) + tuple(y) for x in X for y in Y)
    melhor = set(base)
    todos = list(itertools.product(range(3), repeat=n))
    coords = list(itertools.product(range(3), repeat=d))

    for _ in range(tentativas):
        S = set(base)
        # escolhe o novo conjunto de fibras cheias: k migram, k viram unitarias
        rng.shuffle(coords)
        novas_cheias = coords[:k_fibras]
        # remove TODAS as fibras antigas
        for x in X:
            for y in Y:
                S.discard(tuple(x) + tuple(y))
        # recoloca as novas fibras cheias
        for x in novas_cheias:
            for y in Y:
                S.add(tuple(x) + tuple(y))
        # recoloca pontos livres (inclusive nas antigas, que viraram esparsas)
        cands = [p for p in todos if p not in S]
        rng.shuffle(cands)
        for p in cands:
            if livre(S, p, n):
                S.add(p)
                if len(S) > len(melhor) and e_cap(S, n):
                    melhor = set(S)
    return melhor


def tarefa(arg):
    n, X, Y, seed, k_fibras, tentativas = arg
    rng = random.Random(seed)
    t0 = time.time()
    S = perturba(n, X, Y, rng, k_fibras, tentativas)
    ok, det = V.verify_cap(n, [tuple(int(x) for x in p) for p in S])
    return {"n": n, "k": k_fibras, "seed": seed, "tamanho": len(S),
            "base": len(X) * len(Y), "verificado": bool(ok), "detalhe": det,
            "seconds": round(time.time() - t0, 2),
            "pontos": [[int(x) for x in p] for p in S]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--tentativas", type=int, default=2000)
    ap.add_argument("--seeds", type=int, default=4)
    a = ap.parse_args()

    n = a.n
    d = n // 2
    X = cap_otimo_pequeno(d)
    Y = cap_otimo_pequeno(n - d)
    base_sz = len(X) * len(Y)

    print(f"n={n}  otimo={OTIMO[n]}  base {len(X)}x{len(Y)}={base_sz}")
    print(f"cap base X: {X}")
    print(f"cap base Y: {Y}")
    print()

    jobs = []
    for k in (1, 2, 3, 4):
        if k >= len(X):
            continue
        for s in range(a.seeds):
            jobs.append((n, X, Y, 400 + s, k, a.tentativas))

    import multiprocessing as mp
    with mp.Pool(min(8, os.cpu_count() or 1)) as pool:
        out = pool.map(tarefa, jobs)

    print(f"{'k_fibras':>8} {'tamanhos':<24} {'melhor':>7} {'verif':>6} {'s':>6}")
    print("-" * 58)
    por_k = {}
    for r in out:
        por_k.setdefault(r["k"], []).append(r)
    for k in sorted(por_k):
        rs = por_k[k]
        ts = sorted((r["tamanho"] for r in rs), reverse=True)
        best = max(rs, key=lambda r: r["tamanho"])
        print(f"{k:>8} {str(ts):<24} {ts[0]:>7} "
              f"{'PASS' if best['verificado'] else 'FAIL':>6} "
              f"{best['seconds']:>6.1f}")

    best = max(out, key=lambda r: r["tamanho"])
    print()
    print(f"MELHOR GLOBAL: {best['tamanho']} pontos (base {base_sz}, "
          f"delta {best['tamanho']-base_sz:+d})")
    print(f"VERIFICADOR: {best['detalhe']}")
    print(f"OTIMO: {OTIMO[n]}  ({100*best['tamanho']/OTIMO[n]:.1f}%)")

    if n == 4:
        alvo = OTIMO[4]
        print()
        if best["tamanho"] >= alvo:
            print(f"VALIDACAO: PASSOU -- o gerador recupera o otimo {alvo} em n=4.")
            print("=> vale rodar em n=6.")
        else:
            print(f"VALIDACAO: FALHOU -- gerador so' chega a {best['tamanho']} de {alvo}.")
            print("=> NAO rodar em n=6; a perturbacao local do produto nao alcanca")
            print("   a estrutura do otimo. Caminho alternativo: orbita de grupo.")

    os.makedirs("results", exist_ok=True)
    p = f"results/perturba_n{n}.json"
    json.dump({"n": n, "otimo": OTIMO[n], "base": base_sz,
               "runs": out}, open(p, "w"), indent=2)
    print(f"\nsalvo em {p}")


if __name__ == "__main__":
    main()
