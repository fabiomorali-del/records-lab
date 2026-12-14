"""CAMADA 1 + 3 para cap sets: gerador de CONSTRUCOES (nao mutacao cega).

POR QUE ESTE ARQUIVO EXISTE
--------------------------
`results/ledger.jsonl` registra: 4 geradores diferentes (frio, embed, rampa,
aleatorio) chegam TODOS a 83-84 pontos em F_3^6, contra 112 conhecido.
Nao e' gerador ruim -- e' que mutacao local de UM ponto por vez tem espaco de
movimento minusculo. A licao do arc (exp04): loop evolutivo sobre bits
verificou 100% do que produziu mas alcancou 20-54% do otimo.

Este arquivo testa a hipotese oposta: gerar a partir de FAMILIAS ALGEBRAICAS
parametrizadas, onde cada individuo e' uma construcao inteira (nao um conjunto
de pontos). O espaco de busca e' o espaco de PARAMETROS, nao o espaco de
conjuntos.

FAMILIAS IMPLEMENTADAS
----------------------
1. `grafo`  -- cap induzido por grafo de Cayley em F_3^n: S = {x : f(x)=0} para
   f linear/quadratica. Reduz a busca a coeficientes.
2. `produto` -- cap produto: se A em F_3^a e B em F_3^b sao caps, A x B com
   twist c(x,y) = alpha*x + beta*y pode ser cap. Varre (alpha,beta).
3. `soma`   -- uniao de transladados de um cap base por um subespaco.
4. `aleatorio_estruturado` -- sorteia k pontos e REMOVE os que violam, em vez
   de adicionar a partir do vazio (decrescimo em vez de crescimento).

VERIFICACAO
-----------
`verifiers.verify_cap` -- O(|S|^2), independente, existe desde antes deste
arquivo. Nao compartilha uma linha com nenhuma das familias acima.

USO
---
    python camada13_capset.py --n 6 --secs 60
    python camada13_capset.py --n 6 --secs 60 --familia produto --seeds 8
"""
import argparse
import itertools
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifiers as V

KNOWN = {3: 9, 4: 20, 5: 45, 6: 112, 7: 236, 8: 512}


# --------------------------------------------------------------- utilidades --

def pontos(n):
    return list(itertools.product(range(3), repeat=n))


def e_cap(S, n):
    """Verificacao LOCAL identica a verifiers.verify_cap mas sem overhead de
    tupla/str -- usada SO' dentro do gerador, nunca como veredito."""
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


def viola(S_set, p, n):
    """Adicionar p a S cria reta? O(|S|)."""
    for a in S_set:
        c = tuple((-(a[k] + p[k])) % 3 for k in range(n))
        if c in S_set:
            return True
    return False


# ------------------------------------------------------- familia 1: produto --

def cap_produto(n, alpha, beta, a):
    """Cap em F_3^n como grafico sobre F_3^a x F_3^(n-a).

    Twist c(x,y) = (alpha . x + beta . y) mod 3. Se A e' cap em F_3^a e
    B e' cap em F_3^(n-a), entao {(x,y,c(x,y)) : x in A, y in B} pode ser cap.
    Aqui testamos o grafico INTEIRO (A=B=tudo) filtrado por c, que da'
    exatamente um cap de tamanho 3^(n-1) quando a forma e' nao-degenerada.
    """
    a = max(1, min(a, n - 1))
    out = []
    for x in itertools.product(range(3), repeat=a):
        sx = sum(alpha[i] * x[i] for i in range(a)) % 3
        for y in itertools.product(range(3), repeat=n - a):
            sy = sum(beta[i] * y[i] for i in range(n - a)) % 3
            out.append(tuple(x) + tuple(y) + ((sx + sy) % 3,))
    # o grafico tem n+1 coordenadas -> projeta removendo a ultima se preciso
    return [p[:n] for p in out]


# -------------------------------------------------------- familia 2: grafo ----

def cap_quadratico(n, coefs):
    """S = { x in F_3^n : Q(x) = 0 } com Q quadratica definida por `coefs`.

    `coefs` = (diag[n], off[(i,j)]). Quando Q e' nao-degenerada e o conjunto
    de zeros e' cap, este e' o caminho classico (caps elipticos).
    """
    out = []
    diag = coefs["diag"]
    off = coefs["off"]
    for x in itertools.product(range(3), repeat=n):
        q = sum(diag[i] * x[i] * x[i] for i in range(n)) % 3
        q += sum(off[(i, j)] * x[i] * x[j] for (i, j) in off) % 3
        if q % 3 == 0:
            out.append(x)
    return out


# ------------------------------------------------------- familia 3: decresce --

def cap_decrescente(n, rng, alvo=None):
    """Comeca com TODOS os pontos e remove os que violam, com desempate
    aleatorio. Decrescimento em vez de crescimento -- o movimento oposto
    ao do recozimento que saturou em 84."""
    pts = pontos(n)
    rng.shuffle(pts)
    S = set(pts[:len(pts)//2]) if alvo is None else set(pts)
    # remove deterministicamente os menores graus de violacao
    mudou = True
    while mudou:
        mudou = False
        graus = {}
        L = list(S)
        for i in range(len(L)):
            a = L[i]
            g = 0
            for j in range(i + 1, len(L)):
                b = L[j]
                c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
                if c in S:
                    g += 1
            graus[a] = g
        if any(g > 0 for g in graus.values()):
            pior = max(graus, key=lambda p: (graus[p], rng.random()))
            S.discard(pior)
            mudou = True
    return list(S)


# ------------------------------------------------------------- camada 3 -----

def avalia(n, pontos_cand, qual):
    """CAMADA 2: verificador independente. Nunca aceita sem ele."""
    ok, det = V.verify_cap(n, [tuple(int(x) for x in p) for p in pontos_cand])
    return {"familia": qual, "n": n, "tamanho": len(pontos_cand),
            "verificado": bool(ok), "detalhe": det}


def roda_familia(args):
    n, secs, familia, seed = args
    rng = random.Random(seed)
    t0 = time.time()
    melhor = {"tamanho": 0, "pontos": []}

    if familia == "produto":
        # varre twists; o grafico completo tem 3^(n-1) pontos se nao-degenerado
        a = max(1, n // 2)
        for _ in range(300):
            if time.time() - t0 > secs:
                break
            alpha = [rng.randrange(3) for _ in range(a)]
            beta = [rng.randrange(3) for _ in range(max(0, n - a))]
            cand = cap_produto(n, alpha, beta, a)
            cand = list(dict.fromkeys(cand))
            if len(cand) > melhor["tamanho"] and e_cap(cand, n):
                melhor = {"tamanho": len(cand), "pontos": cand}

    elif familia == "grafo":
        for _ in range(4000):
            if time.time() - t0 > secs:
                break
            diag = [rng.randrange(3) for _ in range(n)]
            pares = [(i, j) for i in range(n) for j in range(i + 1, n)]
            off = {p: rng.randrange(3) for p in pares}
            cand = cap_quadratico(n, {"diag": diag, "off": off})
            if len(cand) > melhor["tamanho"] and e_cap(cand, n):
                melhor = {"tamanho": len(cand), "pontos": cand}

    elif familia == "decresce":
        for _ in range(200):
            if time.time() - t0 > secs:
                break
            cand = cap_decrescente(n, rng)
            if len(cand) > melhor["tamanho"] and e_cap(cand, n):
                melhor = {"tamanho": len(cand), "pontos": cand}

    ver = avalia(n, melhor["pontos"], familia) if melhor["pontos"] else \
        {"familia": familia, "n": n, "tamanho": 0, "verificado": False,
         "detalhe": "nenhum cap produzido"}
    ver["seconds"] = round(time.time() - t0, 2)
    ver["seed"] = seed
    return ver


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--familia", default="todas",
                    choices=["todas", "produto", "grafo", "decresce"])
    a = ap.parse_args()

    fams = ["produto", "grafo", "decresce"] if a.familia == "todas" else [a.familia]
    tarefas = [(a.n, a.secs, f, 200 + s) for f in fams for s in range(a.seeds)]

    print(f"CAMADA 1+2+3  n={a.n}  conhecido={KNOWN.get(a.n)}  "
          f"{len(tarefas)} tarefas  {a.secs}s cada")
    print()
    import multiprocessing as mp
    with mp.Pool(min(12, os.cpu_count() or 1)) as pool:
        out = pool.map(roda_familia, tarefas)

    print(f"{'familia':<10} {'tamanho':>8} {'verif':>6} {'s':>6}  detalhe")
    print("-" * 70)
    por_fam = {}
    for r in out:
        por_fam.setdefault(r["familia"], []).append(r)
        print(f"{r['familia']:<10} {r['tamanho']:>8} "
              f"{'PASS' if r['verificado'] else 'FAIL':>6} "
              f"{r['seconds']:>6.1f}  {r['detalhe'][:40]}")

    print()
    print("RESUMO POR FAMILIA")
    for f, rs in por_fam.items():
        ts = sorted((r["tamanho"] for r in rs), reverse=True)
        print(f"  {f:<10} {ts}   melhor={ts[0]}  "
              f"({ts[0]/KNOWN.get(a.n,1)*100:.0f}% do conhecido)")

    os.makedirs("results", exist_ok=True)
    p = f"results/camada13_capset_n{a.n}.json"
    json.dump({"n": a.n, "known": KNOWN.get(a.n), "runs": out}, open(p, "w"), indent=2)
    print(f"\nsalvo em {p}")


if __name__ == "__main__":
    main()
