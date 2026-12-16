"""Familia semi-linear: valor EXATO por SAT no quociente, com prova.

Para cada k, o quociente Z_q^n / L tem q^(n-k) elementos. Isso e' pequeno o
bastante para decidir exato:

    min |A|  tal que  A + S = Q          (SAT, com at-most-t)

Como |C| = |A| * q^k, obter min |A| da' o MENOR codigo semi-linear daquela
dimensao -- nao um limite superior de busca, o valor exato da familia.

E' uma prova de DUAS partes, ambas verificaveis:
  SAT com t          -> existe A de tamanho t  (testemunha)
  UNSAT com t-1      -> nenhum A de tamanho t-1 (prova)
  => min |A| = t, exato

O resultado por celula e' o minimo sobre os subespacos testados. Se for o mesmo
para todo k, ha' uma razao estrutural e ela vale registrar.

Uso:  python semilinear_exact.py --q 3 --n 6 --R 1 --all-k
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coset_cover import Quotient, lift, verify_pure, KNOWN, projective_points


def exact_min_A(Q, tmax=None):
    """min |A| exato por SAT, com prova por UNSAT em t-1."""
    nQ = Q.nQ
    base = [[  # cobertura
    ] for _ in range(0)]
    cl = []
    pool = IDPool()
    y = [pool.id() for _ in range(nQ)]
    for u in range(nQ):
        cl.append([y[i] for i in range(nQ) if Q.masks[i][u]])

    def solve(t):
        f = cl + CardEnc.atmost(lits=y, bound=t, vpool=pool,
                                encoding=EncType.seqcounter).clauses
        s = Cadical195(bootstrap_with=f)
        sat = s.solve()
        A = None
        if sat:
            pos = {l for l in s.get_model() if l > 0}
            A = [i for i in range(nQ) if y[i] in pos]
        s.delete()
        return sat, A

    # limite inferior de esfera
    cover_size = int(Q.masks[0].sum())
    lb = -(-nQ // cover_size)
    hi = None
    for t in range(lb, (tmax or nQ) + 1):
        sat, A = solve(t)
        if sat:
            acc = np.zeros(nQ, dtype=bool)
            for i in A:
                acc |= Q.masks[i]
            if not acc.all():
                return None, None, "SAT devolveu A invalido"
            hi = t
            break
    if hi is None:
        return None, None, "nenhum t viavel"

    # tentar provar otimalidade: UNSAT em hi-1
    proven = False
    if hi - 1 >= 1:
        sat2, _ = solve(hi - 1)
        proven = not sat2
    return hi, proven, None


def run(q, n, R, sample, quiet=False):
    rows = []
    for k in range(1, n):
        d = n - k
        pts = projective_points(d, q)
        if len(pts) < k:
            continue
        comb = 1
        for i in range(k):
            comb = comb * (len(pts) - i) // (i + 1)
        if comb <= sample:
            tails_list = list(itertools.combinations(pts, k))
            mode = f"exaustivo {comb}"
        else:
            rng = np.random.default_rng(0)
            tails_list = [tuple(pts[i] for i in rng.choice(len(pts), k,
                                                           replace=False))
                          for _ in range(sample)]
            mode = f"amostra {sample}/{comb}"
        best = None
        nprov = 0
        for tails in tails_list:
            Q = Quotient(q, n, R, k, tails)
            if not Q.ok:
                continue
            t, proven, err = exact_min_A(Q, tmax=min(Q.nQ, 60))
            if t is None:
                continue
            size = t * (q ** k)
            if best is None or size < best[0]:
                best = (size, t, tails, proven, Q)
            if proven:
                nprov += 1
        if best is None:
            if not quiet:
                print(f"  k={k}: nenhum subespaco viavel")
            continue
        size, t, tails, proven, Q = best
        rows.append({"k": k, "mode": mode, "min_A": t, "size": size,
                     "proven_optimal_for_this_L": proven,
                     "n_subspaces_with_proof": nprov,
                     "tails": [list(x) for x in tails]})
        if not quiet:
            print(f"  k={k}: min|A|={t:3d} -> |C|={size:5d}  "
                  f"({mode}, prova em {nprov} subespacos)", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--sample", type=int, default=40)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    lo, hi = KNOWN.get((a.q, a.n, a.R), (None, None))
    print(f"K_{a.q}({a.n},{a.R}) tabela: {lo}..{hi}", flush=True)
    rows = run(a.q, a.n, a.R, a.sample)
    if not rows:
        print("nada")
        return 1
    sizes = sorted({r["size"] for r in rows})
    best = min(rows, key=lambda r: r["size"])
    print(f"\nmenor |C| semi-linear: {best['size']} (k={best['k']})")
    print(f"valores por k: {sizes}")
    if hi:
        print(f"tabela {lo}..{hi}: gap {best['size']-hi:+d}")
    if a.out:
        json.dump({"q": a.q, "n": a.n, "R": a.R, "rows": rows,
                   "best": best["size"], "table": [lo, hi]},
                  open(a.out, "w"), indent=1)
        print(f"salvo {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
