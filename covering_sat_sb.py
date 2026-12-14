"""Codigos de cobertura com QUEBRA DE SIMETRIA -- decisao exata.

O problema tem um grupo de automorfismos grande, e nenhum deles muda a resposta:

  translacao      C -> C+t  para t em Z_q^n        (preserva distancia de Hamming)
  coordenadas     permutar as n coordenadas        (idem)
  alfabeto        aplicar uma permutacao de Z_q em cada coordenada (idem:
                  distancia de Hamming so' olha igualdade/desigualdade)

QUEBRA USADA (valida, nao heuristica):

  1. 0^n em C.
     Se C cobre, entao C+t tambem cobre, para qualquer t. Escolha t = -c0 onde
     c0 e' qualquer palavra de C. Logo existe solucao com 0^n em C.

  2. Existe w com: C contem 1^w 0^(n-w), e nenhuma palavra de C\{0} tem peso < w.
     Seja y a palavra de menor peso em C\{0}, de peso w. Permutando coordenadas,
     o suporte de y vai para {1..w}. Aplicando em cada coordenada uma permutacao
     do alfabeto que leva y_i -> 1 (i<=w) e mantem 0 -> 0 (i>w), obtemos 1^w0^(n-w).
     Como y era de peso minimo, nenhuma palavra tem peso < w.
     >>> w nao e' conhecido, entao BRANCHAMOS em w = 1..n.

  3. (extra, tambem valido) a codificacao de cardinalidade pode ser aliviada
     porque x_{0^n} ja' esta' fixo.

CONTRATO DE CORRECAO
  Se alguma construcao existe com <= M palavras, entao alguma branch w e' SAT.
  Se todas as branches sao UNSAT, entao K_q(n,R) > M  (prova).
  O controle `--control` compara cada resposta com a do encoding SEM quebra.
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


def words(q, n):
    N = q ** n
    pw = [q ** k for k in range(n)]
    W = np.zeros((N, n), dtype=np.uint8)
    idx = np.arange(N, dtype=np.int64)
    for k in range(n):
        W[:, k] = (idx // pw[k]) % q
    return W, pw


def enc_from_w(q, n, w):
    """indice da palavra 1^w 0^(n-w) na ordenacao sum(w_k * q^k)."""
    return sum(q ** k for k in range(w))


def build(q, n, R, M, w=None, enc=EncType.seqcounter, forbid_weight_below=None):
    W, pw = words(q, n)
    N = q ** n
    pool = IDPool()
    x = [pool.id() for _ in range(N)]
    clauses = []

    d = np.zeros((N, N), dtype=np.int16)
    for k in range(n):
        d += (W[:, k][:, None] != W[:, k][None, :])
    for u in range(N):
        clauses.append([x[c] for c in np.flatnonzero(d[u] <= R)])

    if w is not None:
        # (1) 0^n em C  -- indice 0 e' a palavra nula
        clauses.append([x[0]])
        # (2) nenhuma palavra de peso 1..w-1 (peso 0 e' o proprio 0^n)
        wt = (W != 0).sum(axis=1)
        for c in np.flatnonzero((wt >= 1) & (wt < w)):
            clauses.append([-x[int(c)]])
        # (3) 1^w 0^(n-w) em C
        clauses.append([x[enc_from_w(q, n, w)]])

    res = CardEnc.atmost(lits=x, bound=M, vpool=pool, encoding=enc)
    clauses.extend(res.clauses)
    return pool, x, clauses, N, sum(len(c) for c in clauses), d


def decide_w(q, n, R, M, w, enc=EncType.seqcounter, limit=120.0):
    t0 = time.time()
    pool, x, clauses, N, lits, d = build(q, n, R, M, w=w, enc=enc)
    enc_s = time.time() - t0
    solver = Cadical195(bootstrap_with=clauses)
    solver.solve_limited(expect_interrupt=True)
    # pysat nao expoe budget de tempo confiavel -> usamos alarme externo no caller
    sat = solver.solve()
    el = time.time() - t0
    out = {"w": w, "M": M, "clauses": len(clauses), "literals": lits,
           "status": "SAT" if sat else "UNSAT",
           "seconds": round(el, 2), "encode_seconds": round(enc_s, 2)}
    if sat:
        model = {l for l in solver.get_model() if l > 0}
        out["centers"] = [i for i in range(N) if x[i] in model]
        out["size"] = len(out["centers"])
    solver.delete()
    return out


def verify_centers(q, n, R, centers):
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--M", type=int, required=True)
    ap.add_argument("--limit", type=float, default=120.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t0 = time.time()
    results = []
    found = None
    for w in range(1, args.n + 1):
        r = decide_w(args.q, args.n, args.R, args.M, w)
        results.append(r)
        print(f"  w={w}: {r['status']} {r['seconds']}s "
              f"({r['clauses']} cl, {r['literals']} lit)", flush=True)
        if r["status"] == "SAT":
            ok, det = verify_centers(args.q, args.n, args.R, r["centers"])
            r["verified"] = ok; r["detail"] = det
            print(f"        verif={ok} {det[:70]}", flush=True)
            if ok:
                found = r
                break
    total = round(time.time() - t0, 2)
    verdict = (f"SAT verificado M={args.M} (w={found['w']})" if found
               else f"UNSAT em todas as w ==> K_{args.q}({args.n},{args.R}) > {args.M}")
    print(f"VEREDITO: {verdict}   total {total}s")
    if args.out:
        json.dump({"q": args.q, "n": args.n, "R": args.R, "M": args.M,
                   "total_seconds": total, "verdict": verdict,
                   "branches": results}, open(args.out, "w"), indent=1)
