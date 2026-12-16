"""Patch EXATO (ILP) do melhor nucleo aditivo para K_4(6,1).

Ideia: um codigo aditivo de dimensao 7 (128 palavras) em F2^12 = F4^6 deixa
|U| = 1792 pontos descobertos. O patch minimo e' um set cover exato:
   min sum x_w  s.t.  sum_{w: j in ball(w)} x_w >= 1 para todo j em U,
   x_w binario, w fora do nucleo.

VARIAVEIS: 3968 (todas as palavras fora do nucleo: 4096-128)
RESTRICOES: 1792 (os pontos descobertos)
SE PATCH <= 127 -> TOTAL <= 255 < 256 (upper upper publicado, trivial de 2011).
"""
import sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import milp, LinearConstraint, Bounds

sys.path.insert(0, "/home/fabio/records-lab")
from additive_patch import ball, additive_span, digits, NW

Q, N = 4, 6


def best_additive_core(n_trials=500, seed=20261216):
    import random
    rng = random.Random(seed)
    best, bestS = None, None
    for _ in range(n_trials):
        S = {0}
        while len(S) < 128:
            v = rng.randrange(NW)
            if v in S:
                continue
            S |= {x ^ v for x in S}
        cov = set()
        for c in S:
            cov.update(ball(c))
        if best is None or len(cov) > best:
            best, bestS = len(cov), S
    return best, bestS


def verify_pure(code):
    cov = bytearray(NW)
    for c in code:
        for x in ball(c):
            cov[x] = 1
    return sum(cov), all(cov)


def main():
    covered_n, S = best_additive_core()
    print(f"=== nucleo aditivo dim 7: cobre {covered_n}/{NW}, |U|={NW-covered_n}")
    S = set(S)
    cov = set()
    for c in S:
        cov.update(ball(c))
    U = sorted(set(range(NW)) - cov)
    cand = [w for w in range(NW) if w not in S]
    index = {w: i for i, w in enumerate(cand)}
    print(f"  variaveis={len(cand)}  restricoes={len(U)}")

    rows, cols = [], []
    for r, j in enumerate(U):
        # palavras cuja bola contem j
        for w in cand:
            if j in ball(w):
                rows.append(r)
                cols.append(index[w])
    data = np.ones(len(rows))
    A = csr_matrix((data, (rows, cols)), shape=(len(U), len(cand)))
    print(f"  nnz={A.nnz}")

    res = milp(c=np.ones(len(cand)), constraints=LinearConstraint(A, np.ones(len(U)), np.full(len(U), np.inf)),
               integrality=np.ones(len(cand)), bounds=Bounds(0, 1),
               options={"time_limit": 300.0, "disp": False, "mip_rel_gap": 0.0})
    print(f"  status={res.status} ({res.message})")
    if res.x is None:
        print("  sem solucao primal")
        return 1
    patch = [cand[i] for i in range(len(cand)) if res.x[i] > 0.5]
    total = len(S) + len(patch)
    covn, ok = verify_pure(list(S) + patch)
    print(f"  |patch|={len(patch)}  TOTAL={total}  verificacao={covn}/{NW} {'PASS' if ok else 'FAIL'}")
    if ok and total < 256:
        print(f"  *** NOVO UPPER: K_4(6,1) <= {total} (publicado 256) ***")
        with open("/home/fabio/records-lab/results/k461_additive_patch_sol.txt", "w") as f:
            f.write(" ".join(map(str, sorted(S) + patch)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
