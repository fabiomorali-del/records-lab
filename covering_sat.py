"""K_q(n,R) por DECISAO EXATA (SAT), nao por busca.

Por que isto e' mais forte que busca: para um M candidato,
    SAT    -> uma cobertura de tamanho M EXISTE (testemunha verificada)
    UNSAT  -> nenhuma cobertura de tamanho M existe  ==>  K_q(n,R) > M   (PROVA)
Enquanto a busca so' diz "nao achei". UNSAT transforma M-1 em teorema.

Encoding:
    x_c  para cada c em Z_q^n (c e' centro da bola)
    cobertura:  para cada palavra w,  OR_{c : d(w,c) <= R} x_c
    cardinalidade: at-most-M sobre as x_c (sequencial, pysat CardEnc)

Limite pratico medido, nao suposto: numero de literais ~ q^n * |B_R|. Reporte.

CONTROLES (valores conhecidos, gamma(Q_n) = K_2(n,1)):
    n=3: 2   n=4: 4   n=5: 7   n=6: 12   n=7: 16
Cada um deve ser SAT em K e UNSAT em K-1. Se UNSAT em K-1 nao sair, o controle
nao fechou e nada acima vale.

Uso:
    python covering_sat.py --control
    python covering_sat.py --q 2 --n 9 --R 1 --M 32
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def build(q, n, R, M, enc=EncType.seqcounter):
    """Formula CNF para 'existe cobertura de Z_q^n de tamanho <= M, raio R'."""
    N = q ** n
    W = np.zeros((N, n), dtype=np.uint8)
    pw = [q ** k for k in range(n)]
    idx = np.arange(N, dtype=np.int64)
    for k in range(n):
        W[:, k] = (idx // pw[k]) % q

    pool = IDPool()
    x = [pool.id() for _ in range(N)]

    clauses = []
    # cobertura: para cada palavra w, todos os centros dentro de R
    d = np.zeros((N, N), dtype=np.int16)
    for k in range(n):
        d += (W[:, k][:, None] != W[:, k][None, :])
    for w in range(N):
        centers = np.flatnonzero(d[w] <= R)
        clauses.append([x[c] for c in centers])

    enc_res = CardEnc.atmost(lits=x, bound=M, vpool=pool, encoding=enc)
    clauses.extend(enc_res.clauses)
    lits = sum(len(c) for c in clauses)
    return pool, x, clauses, N, lits


def decide(q, n, R, M, timeout=60.0):
    t0 = time.time()
    pool, x, clauses, N, lits = build(q, n, R, M)
    enc_s = time.time() - t0
    solver = Cadical195(bootstrap_with=clauses)
    t1 = time.time()
    sat = solver.solve()
    el = time.time() - t1
    out = {"q": q, "n": n, "R": R, "M": M, "space": N, "clauses": len(clauses),
           "literals": lits, "encode_seconds": round(enc_s, 2),
           "solve_seconds": round(el, 2),
           "status": "SAT" if sat else "UNSAT"}
    if sat:
        model = set(l for l in solver.get_model() if l > 0)
        centers = [i for i in range(N) if x[i] in model]
        out["centers"] = centers
        out["size"] = len(centers)
    else:
        out["implies"] = f"K_{q}({n},{R}) > {M}"
    solver.delete()
    out["total_seconds"] = round(time.time() - t0, 2)
    return out


def verify_centers(q, n, R, centers):
    """Verificacao independente, Python puro, enumeracao completa."""
    N = q ** n
    pw = [q ** k for k in range(n)]
    def word(i):
        return tuple((i // pw[k]) % q for k in range(n))
    covered = set()
    for ci in centers:
        c = word(ci)
        for k in range(R + 1):
            for pos in itertools.combinations(range(n), k):
                choices = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in (itertools.product(*choices) if pos else [()]):
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
        if len(covered) == N:
            break
    if len(covered) == N:
        return True, f"{len(centers)} centros cobrem Z_{q}^{n} ({N}) com raio {R}"
    return False, f"faltam {N - len(covered)} de {N} palavras"


def control():
    print("CONTROLES: gamma(Q_n) = K_2(n,1)")
    known = {3: 2, 4: 4, 5: 7, 6: 12, 7: 16}
    ok_all = True
    for n, K in known.items():
        r = decide(2, n, 1, K)
        ok = r["status"] == "SAT"
        det = ""
        if ok:
            v, det = verify_centers(2, n, 1, r["centers"])
            ok &= v
        print(f"  K_2({n},1) M={K}: {r['status']} "
              f"({r['solve_seconds']}s) verif={ok}  {det[:70]}", flush=True)
        ok_all &= ok
        if K > 1:
            r2 = decide(2, n, 1, K - 1)
            print(f"    M-1={K-1}: {r2['status']} ({r2['solve_seconds']}s) "
                  f"{'PROVA de otimalidade' if r2['status']=='UNSAT' else 'NAO PROVOU'}",
                  flush=True)
            ok_all &= r2["status"] == "UNSAT"
    print("  CONTROLES:", "PASS" if ok_all else "FAIL")
    return ok_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--q", type=int, default=2)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--M", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.control:
        sys.exit(0 if control() else 1)

    M = args.M
    if M is None:
        print("informe --M")
        sys.exit(2)
    print(f"K_{args.q}({args.n},{args.R}) <= {M} ?", flush=True)
    r = decide(args.q, args.n, args.R, M)
    print(json.dumps({k: v for k, v in r.items() if k != "centers"}), flush=True)
    if r["status"] == "SAT":
        v, det = verify_centers(args.q, args.n, args.R, r["centers"])
        print(f"VERIFICADOR: {v} -- {det}")
        r["verified"] = v
        r["detail"] = det
    os.makedirs("results", exist_ok=True)
    out = args.out or f"results/covsat_q{args.q}_n{args.n}_R{args.R}_M{M}.json"
    json.dump(r, open(out, "w"), indent=1)
    print(f"salvo em {out}")


if __name__ == "__main__":
    main()
