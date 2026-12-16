"""Set cover EXATO por ILP para celulas q-arias (HiGHS via scipy).

ALVO ESCOLHIDO POR ESTRUTURA:
  K_3(8,3): esfera=12, lower=14, upper=27 (direct sum antigo). Gap 2.25x.
  K_3(8,2): esfera=51, lower=54, upper=81.
  O harvest V3R1T4S recomenda "solve the orbit set-cover exactly with CP-SAT
  or an ILP"; Marosi (arXiv:2608.19872) so' fez isso para q>=5. q<=4 orfao.

MATRIZ: A[x][w] = 1 sse d_H(x,w) <= R. Sobre Z_q^n, d e' invariante por
translacao, logo A = sum_{delta in Delta} P_delta com Delta = {peso <= R}.
Construcao O(|Delta| * q^n) entradas, sem laco de distancia.

VERIFICADOR: forca bruta pura (sem numpy).
"""
import sys
import time
from math import comb
import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import milp, LinearConstraint, Bounds


def sphere_size(n, R, q):
    return sum(comb(n, j) * (q - 1) ** j for j in range(R + 1))


def deltas(n, q, R):
    """Todos os deltas de peso de Hamming <= R em Z_q^n, codificados como inteiro."""
    out = []
    # escolhe o suporte (subconjunto de coordenadas) e valores nao-nulos
    from itertools import combinations, product
    for w in range(R + 1):
        for supp in combinations(range(n), w):
            for vals in product(range(1, q), repeat=w):
                d = 0
                for i, v in zip(supp, vals):
                    d += v * (q ** i)
                out.append(d)
    return out


def add_mod(x, d, n, q):
    """(x + d) mod q coordenada a coordenada."""
    y = 0
    for i in range(n):
        y += (((x // (q ** i)) % q) + ((d // (q ** i)) % q)) % q * (q ** i)
    return y


def build(n, q, R):
    NW = q ** n
    D = deltas(n, q, R)
    assert len(D) == sphere_size(n, R, q), (len(D), sphere_size(n, R, q))
    rows, cols = [], []
    for d in D:
        for w in range(NW):
            rows.append(add_mod(w, d, n, q))
            cols.append(w)
    A = csr_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(NW, NW))
    A.sum_duplicates()
    A.data[:] = 1
    return A


def verify_pure(code, n, q, R):
    NW = q ** n
    cov = bytearray(NW)
    for c in code:
        for d in deltas(n, q, R):
            cov[add_mod(c, d, n, q)] = 1
    return sum(cov), all(cov)


def solve(n, q, R, time_limit=280.0, verbose=True):
    NW = q ** n
    V = sphere_size(n, R, q)
    print(f"=== K_{q}({n},{R}): mundo={NW} bola={V} esfera={-(-NW // V)}", flush=True)
    A = build(n, q, R)
    print(f"  matriz {A.shape} nnz={A.nnz}", flush=True)
    cons = LinearConstraint(A.astype(np.float64), np.ones(NW), np.full(NW, np.inf))
    t0 = time.time()
    res = milp(c=np.ones(NW), constraints=cons, integrality=np.ones(NW),
               bounds=Bounds(0, 1),
               options={"time_limit": time_limit, "mip_rel_gap": 0.0,
                        "disp": verbose, "presolve": True})
    print(f"  status={res.status} ({res.message}) tempo={time.time()-t0:.1f}s")
    if res.x is None:
        print("  SEM INCUMBENT")
        return None
    sol = [j for j in range(NW) if res.x[j] > 0.5]
    cov, ok = verify_pure(sol, n, q, R)
    print(f"  |C|={len(sol)}  verificacao={cov}/{NW} {'PASS' if ok else 'FAIL'}")
    return sol if ok else None


if __name__ == "__main__":
    n = int(sys.argv[1]); q = int(sys.argv[2]); R = int(sys.argv[3])
    tl = float(sys.argv[4]) if len(sys.argv) > 4 else 280.0
    sol = solve(n, q, R, tl)
    if sol:
        path = f"/home/fabio/records-lab/results/K{q}_{n}_{R}_code.txt"
        with open(path, "w") as f:
            f.write("\n".join(map(str, sorted(sol))) + "\n")
        print(f"  escrito em {path}  |C|={len(sol)}")
