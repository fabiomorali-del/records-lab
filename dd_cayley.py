"""Degree-diameter para Cayley abelianas: buscador.

Alvo escolhido pelo criterio da L118: verificacao barata, deterministica e
COMPLETA (BFS), espaco enumeravel (grupos abelianos finitos), e o estado da arte
geral (tabela Wikipedia, out/2026) esta' longe do Moore bound na maioria das
celulas.

Modelo: G = Z_m1 x ... x Z_mr (grupo abeliano). Conexao S simetrica (s em S =>
-s em S), 0 nao em S, |S| <= d. Diametro <= k <=> todo elemento de G e' soma de
ate k elementos de S. Como Cayley e' vertice-transitivo, BFS a partir da
identidade mede o diametro do grafo.

Separacao exigida (verifiers independentes): `verify` abaixo e' uma BFS em
Python puro, escrita sem conhecer a representacao numpy do buscador. Nenhum
numero sai daqui sem passar por ela.

Uso:
    python dd_cayley.py --control          # controles: ciclos e Petersen-like
    python dd_cayley.py --d 4 --k 4 --nmin 20 --nmax 200 --secs 60
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np


# =========================================================== VERIFICADOR ====
# Python puro. Nao importa nada do buscador. Reconstroi o grupo por aritmetica
# elementar a partir dos moduli e de S, e faz BFS por fila.

def verify(moduli, S, d, k):
    """Verifica independentemente que Cayley(G, S) tem grau <= d e diametro <= k.

    Retorna (ok: bool, detail: str).
    """
    moduli = [int(m) for m in moduli]
    if not moduli:
        return False, "grupo vazio"
    for m in moduli:
        if m < 2:
            return False, f"modulo invalido {m}"
    order = 1
    for m in moduli:
        order *= m

    S = [tuple(int(x) for x in s) for s in S]
    if len(S) != len(set(S)):
        return False, "elementos repetidos em S"
    for s in S:
        if len(s) != len(moduli):
            return False, f"elemento com aridade errada: {s}"
    if any(all(x % m == 0 for x, m in zip(s, moduli)) for s in S):
        return False, "identidade presente em S"
    if len(S) > d:
        return False, f"grau {len(S)} > d={d}"

    St = set(S)
    for s in S:
        neg = tuple((-x) % m for x, m in zip(s, moduli))
        if neg not in St:
            return False, f"S nao e' simetrico: elemento {s} sem o seu inverso"

    # BFS em Python puro sobre tuplas
    start = tuple(0 for _ in moduli)
    dist = {start: 0}
    frontier = [start]
    for step in range(1, k + 1):
        nxt = []
        for u in frontier:
            for s in S:
                v = tuple((a + b) % m for a, b, m in zip(u, s, moduli))
                if v not in dist:
                    dist[v] = step
                    nxt.append(v)
        frontier = nxt
        if not frontier:
            break

    if len(dist) != order:
        unseen = order - len(dist)
        return False, (f"diametro > {k}: {unseen} de {order} vertices nao "
                       f"alcancados (grafo desconexo ou diametro maior)")
    return True, (f"Cayley(Z{moduli}) com {order} vertices, grau {len(S)} <= {d}, "
                  f"diametro <= {k} (BFS visitou todos)")


def moore(d, k):
    if d == 2:
        return 2 * k + 1
    return 1 + d * ((d - 1) ** k - 1) // (d - 2)


# ============================================================== BUSCADOR ====
def abelian_groups(N):
    """Todos os grupos abelianos de ordem N, como listas de moduli (>1)."""
    if N == 1:
        return []
    # fatoracao
    n, fac = N, {}
    p = 2
    while p * p <= n:
        while n % p == 0:
            fac[p] = fac.get(p, 0) + 1
            n //= p
        p += 1
    if n > 1:
        fac[n] = fac.get(n, 0) + 1

    def partitions(e):
        # particoes de e (ordem nao importa; usamos nao-crescente)
        out = []

        def rec(rem, maxp, cur):
            if rem == 0:
                out.append(tuple(cur))
                return
            for x in range(min(rem, maxp), 0, -1):
                rec(rem - x, x, cur + [x])
        rec(e, e, [])
        return out

    per_prime = []
    for p, e in fac.items():
        parts = []
        for part in partitions(e):
            parts.append([p ** x for x in part])
        per_prime.append(parts)

    groups = set()
    for combo in itertools.product(*per_prime):
        mods = []
        for grp in combo:
            mods.extend(grp)
        groups.add(tuple(sorted(mods)))
    return sorted(groups)


class GroupIndex:
    """Aritmetica vetorizada sobre G = Z_m1 x ... x Z_mr."""

    def __init__(self, moduli):
        self.moduli = tuple(int(m) for m in moduli)
        self.r = len(self.moduli)
        self.N = int(np.prod(self.moduli))
        # coordenadas de cada indice
        coords = np.zeros((self.N, self.r), dtype=np.int64)
        idx = np.arange(self.N)
        for a, m in enumerate(self.moduli):
            stride = int(np.prod(self.moduli[:a])) if a else 1
            coords[:, a] = (idx // stride) % m
        self.coords = coords
        # indice linear de cada tupla de coords
        self.weights = np.array(
            [int(np.prod(self.moduli[:a])) if a else 1 for a in range(self.r)],
            dtype=np.int64)
        self._shift = {}

    def index_of(self, coords):
        return int(sum(int(c) * int(w) for c, w in zip(coords, self.weights)))

    def shift_table(self, elem):
        """add_elem[i] = indice de coords[i] + elem."""
        key = tuple(elem)
        if key in self._shift:
            return self._shift[key]
        newc = (self.coords + np.array(elem, dtype=np.int64)) % np.array(self.moduli)
        tbl = (newc * self.weights).sum(axis=1)
        self._shift[key] = tbl.astype(np.int64)
        return self._shift[key]

    def pairs(self):
        """Representantes de pares {x, -x}: (elem, is_involution)."""
        seen = set()
        out = []
        for i in range(1, self.N):
            c = tuple(int(x) for x in self.coords[i])
            neg = tuple((-x) % m for x, m in zip(c, self.moduli))
            if neg in seen:
                continue
            seen.add(c)
            seen.add(neg)
            out.append((c, neg == c))
        return out

    def diameter_of(self, elems, k):
        """Diametro (ou k+1 se maior) por BFS vetorizada a partir da identidade."""
        visited = np.zeros(self.N, dtype=bool)
        visited[0] = True
        frontier = visited.copy()
        remaining = self.N - 1
        for step in range(1, k + 1):
            newf = np.zeros(self.N, dtype=bool)
            for s in elems:
                newf |= visited[self.shift_table(s)]
            newf &= ~visited
            if not newf.any():
                return step if remaining == 0 else k + 1
            remaining -= int(newf.sum())
            visited |= newf
            if remaining == 0:
                return step
        return k + 1 if remaining else k


def search_group(moduli, d, k, secs=10.0, seed=0, restarts=4):
    """SA sobre S simetrica para Cayley(G,S) de grau <= d e diametro <= k.

    Score continuo: numero de vertices NAO alcancados em <= k passos. Zero
    significa cobertura total, isto e', diametro <= k.
    """
    g = GroupIndex(moduli)
    pairs = g.pairs()          # [(elemento, eh_involucao_bool), ...]
    if not pairs:
        return None
    rng = np.random.default_rng(seed)
    t_end = time.time() + secs

    def elems_of(selection):
        es = []
        for i in selection:
            e, inv = pairs[i]
            es.append(e)
            if not inv:
                es.append(tuple((-x) % m for x, m in zip(e, g.moduli)))
        return es

    def score(selection):
        es = elems_of(selection)
        if not es:
            return g.N
        vis = np.zeros(g.N, dtype=bool)
        vis[0] = True
        for _ in range(k):
            nv = vis.copy()
            for s in es:
                nv |= vis[g.shift_table(s)]
            vis = nv
        return int((~vis).sum())

    for _ in range(restarts):
        if time.time() > t_end:
            break
        # estado inicial: pares aleatorios ate' encher o grau
        chosen = []
        deg = 0
        idxs = list(range(len(pairs)))
        rng.shuffle(idxs)
        for i in idxs:
            _, inv = pairs[i]
            cost = 1 if inv else 2
            if deg + cost <= d:
                chosen.append(i)
                deg += cost

        cur = score(chosen)
        T = 2.0
        it = 0
        while time.time() < t_end and cur > 0:
            it += 1
            cand = list(chosen)
            if cand and rng.random() < 0.5:
                cand.pop(int(rng.integers(0, len(cand))))
            if rng.random() < 0.65:
                options = [i for i in range(len(pairs)) if i not in cand]
                if options:
                    cand.append(int(options[int(rng.integers(0, len(options)))]))
            if not cand:
                continue
            degc = sum(1 if pairs[i][1] else 2 for i in cand)
            if degc > d:
                continue
            s_new = score(cand)
            T = max(0.05, T * 0.999)
            if s_new <= cur or rng.random() < np.exp((cur - s_new) / T):
                chosen, cur = cand, s_new
            if cur == 0:
                es = elems_of(chosen)
                ok, detail = verify(moduli, es, d, k)
                if ok:
                    return {"moduli": list(moduli), "S": [list(x) for x in es],
                            "order": g.N, "degree": len(es), "iters": it,
                            "detail": detail}
                cur = 1  # verificador rejeitou: nao aceitar
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--d", type=int, default=4)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--nmin", type=int, default=8)
    ap.add_argument("--nmax", type=int, default=300)
    ap.add_argument("--secs", type=float, default=8.0)
    ap.add_argument("--grid", type=int, default=1)
    args = ap.parse_args()

    if args.control:
        print("CONTROLES DO VERIFICADOR")
        ok_all = True
        # C5 = Cayley(Z5, {1,4}), d=2, k=2. Moore(2,2)=5 -> otimo.
        ok, det = verify([5], [(1,), (4,)], 2, 2)
        print(f"  C5  (deve PASS): {ok}  {det}")
        ok_all &= ok
        # C7, d=2, k=3
        ok, det = verify([7], [(1,), (6,)], 2, 3)
        print(f"  C7  (deve PASS): {ok}  {det}")
        ok_all &= ok
        # C7 com k=2 e' FALSO (diametro 3). Deve rejeitar.
        ok, det = verify([7], [(1,), (6,)], 2, 2)
        print(f"  C7 k=2 (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        # S nao simetrico deve rejeitar
        ok, det = verify([5], [(1,)], 2, 2)
        print(f"  S nao simetrico (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        # identidade em S deve rejeitar
        ok, det = verify([5], [(0,), (1,), (4,)], 3, 2)
        print(f"  identidade em S (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        # grau acima de d deve rejeitar
        ok, det = verify([5], [(1,), (4,)], 1, 2)
        print(f"  grau>d (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        # Z5xZ5 com geradores (1,0),(0,1) e negativos: cada eixo custa <= 2
        # passos (0->2 = +1+1, 0->3 = -1-1), logo diametro = 2+2 = 4.
        ok, det = verify([5, 5], [(1, 0), (4, 0), (0, 1), (0, 4)], 4, 4)
        print(f"  Z5xZ5 diametro 4 (deve PASS): {ok}  {det}")
        ok_all &= ok
        # k=3 deve FALHAR (diametro real 4)
        ok, det = verify([5, 5], [(1, 0), (4, 0), (0, 1), (0, 4)], 4, 3)
        print(f"  Z5xZ5 k=3 (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        # Z6 com gerador 1 e 5 (=+-1): diametro 3 (0->3 custa 3)
        ok, det = verify([6], [(1,), (5,)], 2, 3)
        print(f"  C6 (deve PASS): {ok}  {det}")
        ok_all &= ok
        # Z6 com k=2 deve FALHAR
        ok, det = verify([6], [(1,), (5,)], 2, 2)
        print(f"  C6 k=2 (deve FAIL): {not ok}  {det}")
        ok_all &= not ok
        print("  CONTROLES:", "PASS" if ok_all else "FAIL")
        print(f"  Moore(4,2)={moore(4,2)} Moore(4,4)={moore(4,4)}")
        sys.exit(0 if ok_all else 1)

    print(f"alvo d={args.d} k={args.k}  N em [{args.nmin},{args.nmax}]  "
          f"{args.secs}s por grupo  Moore={moore(args.d,args.k)}", flush=True)
    found = []
    t0 = time.time()
    for N in range(args.nmax, args.nmin - 1, -1):
        groups = abelian_groups(N)
        if not groups:
            continue
        hit = None
        for mods in groups:
            res = search_group(mods, args.d, args.k, secs=args.secs)
            if res:
                hit = res
                break
        if hit:
            found.append(hit)
            print(f"  N={N}: OK {hit['moduli']} grau={hit['degree']} "
                  f"{hit['detail']}", flush=True)
            break
        else:
            if N % 10 == 0:
                print(f"  N={N}: nada (t={time.time()-t0:.0f}s)", flush=True)

    os.makedirs("results", exist_ok=True)
    out = f"results/dd_cayley_d{args.d}_k{args.k}.json"
    with open(out, "w") as f:
        json.dump({"d": args.d, "k": args.k, "moore": moore(args.d, args.k),
                   "found": found,
                   "seconds": round(time.time() - t0, 1)}, f, indent=2)
    print(f"salvo em {out}")
    if found:
        print(f"MELHOR: ordem {found[0]['order']} com moduli {found[0]['moduli']}")
    else:
        print("NENHUMA construcao valida na faixa testada")


if __name__ == "__main__":
    main()
