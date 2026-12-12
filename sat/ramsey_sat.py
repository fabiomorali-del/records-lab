"""Exact SAT encoding for two-colour Ramsey bounds.

A 2-colouring of K_n with no red K_r and no blue K_b witnesses R(r,b) > n.
This module encodes the *existence* of such a colouring as CNF and asks a
real solver (CaDiCaL via python-sat).  Two outcomes, both meaningful:

    SAT   -> a concrete colouring exists; verify it with verifiers.verify_ramsey
    UNSAT -> no colouring exists, i.e. R(r,b) <= n.  A proof, not a failure.

This is the tool that distinguishes "I did not find one" from "there is none".
Local search cannot do that, which is why r46's cost=82 proved nothing.

Usage:
    python3 sat/ramsey_sat.py 24 4 5      # control: must be SAT (R(4,5)=25)
    python3 sat/ramsey_sat.py 25 4 5      # control: must be UNSAT (proven)
    python3 sat/ramsey_sat.py 36 4 6      # the open question
"""

import itertools
import json
import os
import sys
import time

from pysat.formula import IDPool
from pysat.solvers import Cadical195

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verifiers as V


def encode(n, r, b, pool=None, fix_vertex0=True):
    """CNF for: exists 2-colouring of K_n with no red K_r and no blue K_b.

    Variable x_e is true when edge e is RED.
    Red-free-K_r  : for each r-subset, not all C(r,2) edges are red
                    -> clause of negated edge vars.
    Blue-free-K_b : for each b-subset, not all C(b,2) edges are blue
                    -> clause of positive edge vars.

    Symmetry breaking (fix_vertex0): vertex 0's red neighbourhood can be
    assumed to be exactly the first d vertices, for some d, because permuting
    vertices preserves the property.  We instead use the weaker and safe form
    below: force edges (0,1),(0,2),... to be red up to a guessed d.  Since we
    do not know d, we do NOT guess; we only break the trivial swap symmetry by
    fixing edge (0,1) to red.  That is safe: if a colouring exists, swapping
    colours if needed makes (0,1) red... unless the colouring is colour-swap
    symmetric, which cannot happen for r != b.  For r == b we skip it.
    """
    pool = pool or IDPool()
    var = {}

    def v(u, w):
        k = (u, w) if u < w else (w, u)
        if k not in var:
            var[k] = pool.id()
        return var[k]

    for u in range(n):
        for w in range(u + 1, n):
            v(u, w)

    clauses = []

    # no red K_r
    for sub in itertools.combinations(range(n), r):
        clauses.append([-v(u, w) for u, w in itertools.combinations(sub, 2)])

    # no blue K_b
    for sub in itertools.combinations(range(n), b):
        clauses.append([v(u, w) for u, w in itertools.combinations(sub, 2)])

    units = []
    if fix_vertex0 and r != b and n >= 2:
        units.append([v(0, 1)])

    return pool, var, clauses, units


def solve(n, r, b, timeout=None, fix_vertex0=True, verbose=True):
    t0 = time.time()
    pool, var, clauses, units = encode(n, r, b, fix_vertex0=fix_vertex0)
    enc_s = time.time() - t0
    if verbose:
        print(f"  encoding: {len(var)} vars, {len(clauses)} clauses, "
              f"{sum(len(c) for c in clauses)} literals in {enc_s:.1f}s", flush=True)

    solver = Cadical195(bootstrap_with=clauses)
    for u in units:
        solver.add_clause(u)

    t1 = time.time()
    sat = solver.solve()
    solve_s = time.time() - t1

    out = {"n": n, "r": r, "b": b, "status": "SAT" if sat else "UNSAT",
           "encode_seconds": round(enc_s, 1), "solve_seconds": round(solve_s, 1),
           "vars": len(var), "clauses": len(clauses)}

    if sat:
        model = set(l for l in solver.get_model() if l > 0)
        edges = [k for k, ix in var.items() if ix in model]
        ok, detail = V.verify_ramsey(n, edges, r, b)
        out["verified"] = ok
        out["detail"] = detail
        out["edges"] = sorted(edges)
        if verbose:
            print(f"  SAT in {solve_s:.1f}s -> {detail}")
        if not ok:
            out["status"] = "SAT-BUT-INVALID"
    else:
        if verbose:
            print(f"  UNSAT in {solve_s:.1f}s -> no colouring exists, "
                  f"so R({r},{b}) <= {n}")
        out["implies"] = f"R({r},{b}) <= {n}"

    solver.delete()
    out["total_seconds"] = round(time.time() - t0, 1)
    return out


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    n, r, b = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    res = solve(n, r, b)
    os.makedirs("results", exist_ok=True)
    with open("results/sat.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({k: v for k, v in res.items() if k != "edges"},
                            ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
