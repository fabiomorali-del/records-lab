"""ILP de set cover por ORBITAS (simetria ciclica C_n) para celulas q-arias.

POR QUE ISTO E' NOVO
  O harvest V3R1T4S (covering-codes-q2-q4-upper-bounds) recomenda:
  "Prescribe automorphisms (cyclic shifts, a subgroup of coordinate
  permutations, a linear subcode acting by translation ...) so the code is a
  union of orbits, then solve the orbit set-cover exactly with CP-SAT or an
  ILP."
  Marosi (arXiv:2608.19872) fez isso so' para q>=5. Ninguem publicou em q<=4.

MECANISMO
  Seja G = <shift ciclico das coordenadas> ~ C_n agindo em Z_q^n.
  Restringimos a C a ser G-invariante (uniao de orbitas G).
  Entao ha duas consequencias exatas:
    - variaveis = orbitas de G em Z_q^n (em vez de q^n)
    - restricoes = orbitas de G em Z_q^n (a mesma lista!) pois d_H e' G-invariante:
      x coberto por C  <=>  g.x coberto por C.
  A = matriz de cobertura entre orbitas, com multiplicidade: a orbita j cobre
  a orbita i sse (parte das) palavras de i estao a distancia <= R de (partes de) j.
  Como G age transitivamente em cada orbita e d e' invariante, a cobertura e'
  "tudo ou nada" entre orbitas: fixe um representante x de i; x estara coberto
  pela orbita j sse existe delta com d(x, g.y) <= R para algum g.

VERIFICADOR: forca bruta pura sobre Z_q^n (sem numpy), roda ao final.
"""
import sys
import time
from math import comb
from itertools import combinations, product
import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import milp, LinearConstraint, Bounds


def sphere_size(n, R, q):
    return sum(comb(n, j) * (q - 1) ** j for j in range(R + 1))


def to_digits(x, n, q):
    return tuple((x // (q ** i)) % q for i in range(n))


def from_digits(d, q):
    x = 0
    for i, v in enumerate(d):
        x += v * (q ** i)
    return x


def shift(d):
    """rotação ciclica das coordenadas."""
    return d[1:] + d[:1]


def orbits(n, q):
    NW = q ** n
    seen = [-1] * NW
    orb_list = []          # cada: lista de palavras
    rep = []               # representante (minimo)
    for x in range(NW):
        if seen[x] >= 0:
            continue
        d = to_digits(x, n, q)
        members = set()
        cur = d
        for _ in range(n):
            members.add(from_digits(cur, q))
            cur = shift(cur)
        oid = len(orb_list)
        for m in members:
            seen[m] = oid
        orb_list.append(sorted(members))
        rep.append(min(members))
    return orb_list, rep


def hamming(a, b, n, q):
    x, y = to_digits(a, n, q), to_digits(b, n, q)
    return sum(1 for i in range(n) if x[i] != y[i])


def build_orbit_matrix(n, q, R):
    """A[i][j] = 1 sse a palavra representante da orbita i e' coberta por alguma
    palavra da orbita j (dist <= R). Coerente por invariancia de G."""
    orb_list, rep = orbits(n, q)
    O = len(orb_list)
    deltas_list = []
    # precomputa todos os deltas de peso <= R
    for w in range(R + 1):
        for supp in combinations(range(n), w):
            for vals in product(range(1, q), repeat=w):
                d = [0] * n
                for i, v in zip(supp, vals):
                    d[i] = v
                deltas_list.append(tuple(d))
    # para cada (i,j): existe delta e g com rep_i = g.rep_j + delta (mod q)?
    rows, cols = [], []
    # conjuntos de palavras por orbita
    memsets = [set(m) for m in orb_list]
    # para cada orbita j, a cobertura de uma palavra y e' y + delta; queremos
    # se algum elemento de orb_i esta' em {c + delta : c in orb_j, delta}
    # inverso: para cada i, j, checa se rep_i - rep_j (mod q) tem algum delta
    for i in range(O):
        ri = orb_list[i]
        # conjunto de distancias <= R alcancavel: para cada j, verifique se
        # alguma palavra de orb_i esta' perto de alguma de orb_j
        # otimizacao: para cada x em orb_i, para cada delta, y = x - delta;
        # oid(y) da' os j que cobrem x (e portanto i).
        for x in ri:
            xd = to_digits(x, n, q)
            for dl in deltas_list:
                y = tuple((xd[t] - dl[t]) % q for t in range(n))
                j = orb_id_of(y, n, q)
                rows.append(i)
                cols.append(j)
    A = csr_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(O, O))
    A.sum_duplicates()
    A.data[:] = 1
    return A, orb_list, rep, O


_ORB_CACHE = {}


def orb_id_of(d, n, q):
    return _ORB_CACHE[(n, q)][from_digits(d, q)]


def prep(n, q):
    orb_list, rep = orbits(n, q)
    NW = q ** n
    oid = [-1] * NW
    for i, members in enumerate(orb_list):
        for m in members:
            oid[m] = i
    _ORB_CACHE[(n, q)] = oid
    return orb_list, rep, oid


def verify_pure(code, n, q, R):
    NW = q ** n
    cov = bytearray(NW)
    D = []
    for w in range(R + 1):
        for supp in combinations(range(n), w):
            for vals in product(range(1, q), repeat=w):
                d = [0] * n
                for i, v in zip(supp, vals):
                    d[i] = v
                D.append(tuple(d))
    for c in code:
        cd = to_digits(c, n, q)
        for dl in D:
            cov[from_digits(tuple((cd[t] + dl[t]) % q for t in range(n)), q)] = 1
    return sum(cov), all(cov)


def solve_orbit(n, q, R, time_limit=280.0):
    NW = q ** n
    V = sphere_size(n, R, q)
    print(f"=== K_{q}({n},{R}) ORBITAL: mundo={NW} bola={V} esfera={-(-NW // V)}", flush=True)
    orb_list, rep, oid = prep(n, q)
    O = len(orb_list)
    print(f"  orbitas={O} (reducao {NW/O:.1f}x)", flush=True)
    A, _, _, _ = build_orbit_matrix(n, q, R)
    print(f"  matriz {A.shape} nnz={A.nnz}", flush=True)
    # custo de escolher a orbita j = |orb_j|
    sizes = np.array([len(m) for m in orb_list], dtype=float)
    cons = LinearConstraint(A.astype(np.float64), np.ones(O), np.full(O, np.inf))
    t0 = time.time()
    res = milp(c=sizes, constraints=cons, integrality=np.ones(O),
               bounds=Bounds(0, 1),
               options={"time_limit": time_limit, "mip_rel_gap": 0.0, "disp": False})
    print(f"  status={res.status} ({res.message}) tempo={time.time()-t0:.1f}s", flush=True)
    if res.x is None:
        print("  SEM INCUMBENT")
        return None
    code = []
    for j in range(O):
        if res.x[j] > 0.5:
            code.extend(orb_list[j])
    code = sorted(set(code))
    covn, ok = verify_pure(code, n, q, R)
    print(f"  |C|={len(code)}  verificacao={covn}/{NW} {'PASS' if ok else 'FAIL'}")
    return code if ok else None


if __name__ == "__main__":
    n = int(sys.argv[1]); q = int(sys.argv[2]); R = int(sys.argv[3])
    tl = float(sys.argv[4]) if len(sys.argv) > 4 else 280.0
    code = solve_orbit(n, q, R, tl)
    if code:
        path = f"/home/fabio/records-lab/results/K{q}_{n}_{R}_orbit.txt"
        with open(path, "w") as f:
            f.write("\n".join(map(str, code)) + "\n")
        print(f"  escrito em {path}  |C|={len(code)}")
