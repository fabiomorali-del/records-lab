"""TORSÃO DO PRODUTO: quebrar a regularidade preservando a propriedade de cap.

POR QUE
-------
`docs/PRODUTO-ALGEBRICO.md` estabeleceu um piso: B x B = 81 pontos em F_3^6,
verificado, custo zero. O ótimo é 112. Produto satura porque é regular --
a distribuição nas fatias é uniforme e as projeções raramente colidem.

Este arquivo testa a única operação óbvia que quebra regularidade sem quebrar
a propriedade de cap: TORCER um fator por um mapa que depende do outro fator.

    S = { (x, y, sigma_y(x)) : x in A, y in B }

onde sigma_y é uma translação em F_3^d de parâmetro dependente de y. Se o cap
sobrevive para algum par (A, B, sigma), o tamanho é |A|x|B| com estrutura
irregular -- candidato a quebrar o piso.

VERIFICADOR
-----------
`verifiers.verify_cap`, O(|S|^2). Independente.

USO
---
    python camada13_produto_torcao.py --n 6 --tentativas 20000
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

OTIMO = {3: 9, 4: 20, 5: 45, 6: 112, 7: 236, 8: 512}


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
    """Backtracking para o cap ótimo em dimensão pequena (n <= 3)."""
    alvo = OTIMO[n]
    pts = list(itertools.product(range(3), repeat=n))

    def rec(i, cur):
        if len(cur) == alvo:
            return list(cur)
        if i >= len(pts) or len(cur) + (len(pts) - i) < alvo:
            return None
        p = pts[i]
        for a in cur:
            c = tuple((-(a[k] + p[k])) % 3 for k in range(n))
            if c in cur or c == p:
                break
        else:
            cur.append(p)
            r = rec(i + 1, cur)
            if r:
                return r
            cur.pop()
        return rec(i + 1, cur)

    return rec(0, [])


def produto(X, Y):
    return [tuple(x) + tuple(y) for x in X for y in Y]


def produto_torcido(X, Y, sigma):
    """S = {(x, y, x + sigma(y)) : x in X, y in Y}.

    sigma(y) depende de y -- é isso que quebra a regularidade do produto.
    X e Y precisam ter a MESMA dimensão para a soma fazer sentido.
    """
    d = len(X[0])
    out = []
    for x in X:
        for y in Y:
            s = sigma(y)
            out.append(tuple((x[k] + s[k]) % 3 for k in range(d)) + tuple(y))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--tentativas", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    rng = random.Random(a.seed)
    n = a.n

    # caps base: dimensão 3 na metade, dimensão 3 na outra (n=6)
    d = n // 2
    if d > 3:
        print(f"n={n} grandes demais para backtracking; use n<=6")
        sys.exit(2)
    B = cap_otimo_pequeno(d)
    if not B:
        print("backtracking falhou")
        sys.exit(2)
    print(f"cap base em F_3^{d}: {len(B)} pontos")
    print(f"produto simples B x B: {len(B)**2} pontos")

    plano = produto(B, B)
    print(f"  é cap? {e_cap(plano, n)}  ({100*len(plano)/OTIMO[n]:.1f}% do ótimo)")

    # torção: sigma(y) = M*y + b, M matriz d x d sobre F_3
    print(f"\nTORSÃO: sigma(y) = M*y + b, M matriz {d}x{d} sobre F_3")
    print(f"tentando {a.tentativas} pares (M, b)...")

    melhor = {"tamanho": len(plano), "M": None, "b": None}
    achou_maior = 0
    t0 = time.time()
    for t in range(a.tentativas):
        M = [[rng.randrange(3) for _ in range(d)] for _ in range(d)]
        b = [rng.randrange(3) for _ in range(d)]

        def sigma(y, M=M, b=b, d=d):
            return [sum(M[i][j] * y[j] for j in range(d)) % 3 + b[i]
                    for i in range(d)]

        cand = produto_torcido(B, B, sigma)
        cand = list(dict.fromkeys(cand))
        if len(cand) > melhor["tamanho"] and e_cap(cand, n):
            melhor = {"tamanho": len(cand), "M": M, "b": b}
            achou_maior += 1
            print(f"  [{t}] NOVO MELHOR: {len(cand)} pontos", flush=True)

    el = time.time() - t0
    print(f"\n{el:.1f}s, {a.tentativas} tentativas")

    # CAMADA 2: verificador independente no melhor
    if melhor["M"] is not None:
        M, b = melhor["M"], melhor["b"]

        def sigma(y):
            return [sum(M[i][j] * y[j] for j in range(d)) % 3 + b[i]
                    for i in range(d)]

        S = list(dict.fromkeys(produto_torcido(B, B, sigma)))
        ok, det = V.verify_cap(n, [tuple(int(x) for x in p) for p in S])
        print(f"MELHOR TORÇÃO: {len(S)} pontos")
        print(f"VERIFICADOR: {det}")
        print(f"vs produto plano: {len(B)**2} ({len(S)-len(B)**2:+d})")
        print(f"vs ótimo {OTIMO[n]}: {100*len(S)/OTIMO[n]:.1f}%")
        print(f"tentativas que melhoraram: {achou_maior}/{a.tentativas}")

        os.makedirs("results", exist_ok=True)
        p = f"results/torcao_n{n}.json"
        json.dump({"n": n, "base": len(B), "produto_plano": len(B) ** 2,
                   "melhor_torcao": len(S), "verificado": bool(ok),
                   "detalhe": det, "M": M, "b": b, "tentativas": a.tentativas,
                   "segundos": round(el, 2),
                   "pontos": [[int(x) for x in q] for q in S]},
                  open(p, "w"), indent=2)
        print(f"salvo em {p}")
    else:
        print("nenhuma torção superou o produto plano.")


if __name__ == "__main__":
    main()
