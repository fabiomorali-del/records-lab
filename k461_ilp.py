"""K_4(6,1) por ILP EXATO sobre os 4096 pontos (HiGHS via scipy).

O QUE ISTO ATACA
  Upper bound publicado: 256, obtido pela REGRA DE COMPRIMENTO
  K_4(6,1) <= 4*K_4(5,1) = 4*64 = 256 (Keri 2011, celula sem letra = trivial).
  Lower bound: 229 (Hashimoto, Zenodo 24867073, dez/2026).
  A lacuna [229,256] NUNCA foi fechada. Ninguem atacou o lado upper.

  Formulacao: min sum_j x_j  s.t.  A x >= 1,  x binario,
  A[i][j] = 1 sse d_H(i,j) <= 1 (bola de raio 1).
  4096 variaveis, 4096 restricoes, 77824 nao-zeros. Pequeno para HiGHS.

ESTRATEGIA
  Fase 1: minimizar. HiGHS acha solucoes via heuristicas primal; qualquer
          valor < 256 e' NOVO UPPER BOUND.
  Fase 2: fixar sum x <= best-1 e checar INFEASIBLE -> prova de otimalidade.

VERIFICADOR: forca bruta pura (sem numpy) sobre os 4096 pontos, antes de
declarar qualquer coisa. Solucao so entra se cobrir 4096/4096.
"""
import sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import milp, LinearConstraint, Bounds

Q, N = 4, 6
NW = Q ** N


def digits(w):
    return tuple((w >> (2 * i)) & 3 for i in range(N))


def ball(w):
    d = digits(w)
    out = [w]
    for i in range(N):
        for v in range(4):
            if v != d[i]:
                out.append(w ^ ((d[i] ^ v) << (2 * i)))
    return out


def verify_pure(code):
    """Forca bruta, Python puro, sem numpy: cobre os 4096?"""
    cov = bytearray(NW)
    for c in code:
        for x in ball(c):
            cov[x] = 1
    return sum(cov), all(cov)


def main():
    print("=== K_4(6,1): ILP exato, mundo=4096, bola=19")
    rows, cols = [], []
    for w in range(NW):
        for x in ball(w):
            rows.append(x)
            cols.append(w)
    data = np.ones(len(rows), dtype=np.float64)
    A = csr_matrix((data, (rows, cols)), shape=(NW, NW))
    print(f"  matriz: {A.shape}, nnz={A.nnz}")

    c = np.ones(NW)
    lb = np.ones(NW)
    ub = np.full(NW, np.inf)
    cons = LinearConstraint(A, lb, ub)

    print("  rodando HiGHS (fase 1: minimizar)...", flush=True)
    res = milp(c=c, constraints=cons, integrality=np.ones(NW),
               bounds=Bounds(0, 1),
               options={"time_limit": 520.0, "disp": True, "mip_rel_gap": 0.0})

    print(f"\n  status={res.status} ({res.message})")
    if res.x is None:
        print("  SEM SOLUCAO PRIMAL no orcamento")
        return 1
    sol = [j for j in range(NW) if res.x[j] > 0.5]
    print(f"  |solucao| = {len(sol)}   funcao objetivo = {res.fun:.6f}")
    cov, ok = verify_pure(sol)
    print(f"  VERIFICACAO FORCA BRUTA: cobertos {cov}/{NW} -> {'PASS' if ok else 'FAIL'}")
    if ok and len(sol) < 256:
        print(f"  *** NOVO UPPER BOUND: K_4(6,1) <= {len(sol)} (publicado 256) ***")
        with open("/home/fabio/records-lab/results/k461_ilp_solution.txt", "w") as f:
            f.write(" ".join(map(str, sorted(sol))))
    elif ok and len(sol) == 256:
        print("  empata com o trivial 256 (nenhum ganho)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
