"""REDUCAO POR QUOCIENTE -- K_q(n,R) semi-lineares.

TECNICA
  Force o codigo a ser uniao de cosets de um subespaco linear L <= Z_q^n:

      C = A + L,    |C| = |A| * q^k,   dim L = k

  Distancia de Hamming e' invariante por translacao, entao u e' coberta (<= R)
  por algum a + l sse [u - a] esta' no conjunto S das classes mod L de peso
  <= R. O problema colapsa para set cover no QUOCIENTE Z_q^n / L, com q^(n-k)
  elementos:

      escolha A <= Q com A + S = Q, minimizando |A|

ESTRATEGIA EM DOIS NIVEIS (o que faltava na v1)
  Nivel 1: guloso aleatorizado, ~5 ms por subespaco -> milhares de subespacos.
  Nivel 2: SAT (CaDiCaL) so' nos melhores candidatos, para descer t.
           UNSAT e' ordens de grandeza mais caro e nao serve: aqui se quer
           CONSTRUCAO.

VERIFICADOR
  `verify_pure` -- Python puro, itertools, sem numpy, enumera Z_q^n inteiro.
  O codigo levantado C = A + L e' re-verificado do zero.

CONTROLES
  K_3(4,1)=9, K_3(5,1)=27, K_2(4,1)=4, K_2(7,1)=16
"""
import argparse
import itertools
import json
import signal
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

KNOWN = {
    (2, 4, 1): (4, 4), (2, 5, 1): (7, 7), (2, 6, 1): (12, 12),
    (2, 7, 1): (16, 16), (2, 8, 1): (32, 32), (2, 9, 1): (62, 62),
    (2, 10, 1): (107, 120), (2, 11, 1): (180, 192), (2, 12, 1): (342, 380),
    (3, 4, 1): (9, 9), (3, 5, 1): (27, 27), (3, 6, 1): (71, 73),
    (3, 7, 1): (156, 186), (3, 8, 1): (402, 486), (3, 9, 1): (1060, 1269),
    (3, 10, 1): (2854, 3645), (3, 11, 1): (7832, 9477),
    (4, 4, 1): (24, 24), (4, 5, 1): (72, 96), (4, 6, 1): (240, 336),
}


class _Fuse(Exception):
    pass


def _alarm(a, b):
    raise _Fuse()


def solve_fuse(clauses, seconds):
    """Tentativa de corte por SIGALRM.

    NAO FUNCIONA: o handler Python so' roda entre bytecodes, e s.solve() do
    CaDiCaL e' uma chamada C bloqueante. Medido: um UNSAT em |Q|=243 passou de
    240 s com o alarme armado. O corte real tem de ser por PROCESSO (timeout /
    subprocesso), nao por sinal. Mantido aqui so' para nao esconder a tentativa.
    """
    old = signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, max(0.05, seconds))
    s = Cadical195(bootstrap_with=clauses)
    try:
        return s.get_model() if s.solve() else False
    except _Fuse:
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
        s.delete()


# ------------------------------------------------------------------ GF(q)

def inv(a, q):
    return pow(int(a), q - 2, q)


def rref(rows, q, n):
    m = [[int(x) % q for x in r] for r in rows]
    piv, r = [], 0
    for c in range(n):
        p = next((i for i in range(r, len(m)) if m[i][c] % q), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        f = inv(m[r][c], q)
        m[r] = [(x * f) % q for x in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c] % q:
                g = m[i][c]
                m[i] = [(a - g * b) % q for a, b in zip(m[i], m[r])]
        piv.append(c)
        r += 1
        if r == len(m):
            break
    return [tuple(x) for x in m[:r]], piv


def projective_points(d, q):
    pts = set()
    for v in itertools.product(range(q), repeat=d):
        if not any(v):
            continue
        f = inv(next(x for x in v if x), q)
        pts.add(tuple((x * f) % q for x in v))
    return sorted(pts)


def build_basis(k, n, q, tails):
    B = []
    for i, a in enumerate(tails):
        row = [0] * n
        row[i] = 1
        for j, v in enumerate(a):
            row[k + j] = v
        B.append(tuple(row))
    return B


# ------------------------------------------------------------------ quociente

class Quotient:
    def __init__(self, q, n, R, k, tails):
        self.q, self.n, self.R, self.k = q, n, R, k
        basis, piv = rref(build_basis(k, n, q, tails), q, n)
        self.ok = False
        if len(basis) != k:
            return
        self.basis, self.piv = basis, piv
        nonpiv = [c for c in range(n) if c not in set(piv)]
        Qw = []
        for vals in itertools.product(range(q), repeat=len(nonpiv)):
            w = [0] * n
            for c, v in zip(nonpiv, vals):
                w[c] = v
            Qw.append(w)
        self.Qa = np.array(Qw, dtype=np.int16)
        nQ = len(Qw)
        idx = {tuple(r): i for i, r in enumerate(self.Qa.tolist())}
        B = np.array([w for w in itertools.product(range(q), repeat=n)
                      if sum(1 for x in w if x) <= R], dtype=np.int16)
        self.masks = np.zeros((nQ, nQ), dtype=bool)
        for i in range(nQ):
            red = self.reduce((self.Qa[i][None, :] + B) % q)
            for row in red.tolist():
                self.masks[i, idx[tuple(row)]] = True
        self.nQ = nQ
        self.ok = bool(self.masks.any(axis=0).all())

    def reduce(self, V):
        out = np.array(V, dtype=np.int16, copy=True)
        for r, c in zip(self.basis, self.piv):
            f = out[:, c].copy()
            nz = f != 0
            if nz.any():
                out[nz] = (out[nz] - f[nz][:, None] *
                           np.array(r, dtype=np.int16)[None, :]) % self.q
        return out

    def greedy(self, rng, noise=0.0):
        unc = np.ones(self.nQ, dtype=bool)
        A = []
        while unc.any():
            gain = (self.masks & unc[None, :]).sum(axis=1).astype(np.float64)
            if gain.max() <= 0:
                return None
            if noise:
                gain *= 1.0 + noise * rng.random(self.nQ)
            i = int(np.argmax(gain))
            A.append(i)
            unc &= ~self.masks[i]
        return A

    def lns(self, rng, iters=200, kick=3):
        """LNS no quociente. Numpy puro: nao depende de solver, entao nao ha'
        chamada C bloqueante e o orcamento e' realmente respeitado."""
        A = self.greedy(rng)
        if A is None:
            return None
        best = list(A)
        for _ in range(iters):
            k = int(rng.integers(1, kick + 1))
            drop = set(int(x) for x in rng.choice(len(A), min(k, len(A)),
                                                  replace=False))
            base = [A[i] for i in range(len(A)) if i not in drop]
            cov = np.zeros(self.nQ, dtype=bool)
            for i in base:
                cov |= self.masks[i]
            unc = ~cov
            cand = list(base)
            ok = True
            while unc.any():
                gain = (self.masks & unc[None, :]).sum(axis=1).astype(np.float64)
                if gain.max() <= 0:
                    ok = False
                    break
                gain = gain * (1.0 + 0.30 * rng.random(self.nQ))
                if cand:
                    gain[np.array(cand)] = -1e9
                i = int(np.argmax(gain))
                cand.append(i)
                unc &= ~self.masks[i]
            if not ok:
                continue
            if len(cand) < len(best):
                best = list(cand)
            if len(cand) <= len(best):
                A = list(cand)
        return best

    def sat(self, t, budget=10.0):
        pool = IDPool()
        y = [pool.id() for _ in range(self.nQ)]
        cl = [[y[i] for i in range(self.nQ) if self.masks[i][u]]
              for u in range(self.nQ)]
        cl += CardEnc.atmost(lits=y, bound=t, vpool=pool,
                             encoding=EncType.seqcounter).clauses
        m = solve_fuse(cl, budget)
        if not m:
            return None
        pos = {l for l in m if l > 0}
        A = [i for i in range(self.nQ) if y[i] in pos]
        acc = np.zeros(self.nQ, dtype=bool)
        for i in A:
            acc |= self.masks[i]
        return A if acc.all() else None


# ------------------------------------------------------------------ verificador

def lift(q, n, k, basis, Qa, A):
    L = []
    for cf in itertools.product(range(q), repeat=k):
        w = [0] * n
        for c, row in zip(cf, basis):
            if c:
                w = [(x + c * y) % q for x, y in zip(w, row)]
        L.append(tuple(w))
    Lset = set(L)
    C = set()
    for i in A:
        a = tuple(int(x) for x in Qa[i])
        for l in Lset:
            C.add(tuple((x + y) % q for x, y in zip(a, l)))
    return sorted(C), len(Lset)


def verify_pure(codes, q, n, R):
    total = q ** n
    covered = set()
    for c in codes:
        for dd in range(R + 1):
            for pos in itertools.combinations(range(n), dd):
                ch = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in (itertools.product(*ch) if pos else [()]):
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
        if len(covered) == total:
            break
    if len(covered) == total:
        return True, f"{len(codes)} palavras cobrem {total} (R={R})"
    return False, f"{len(codes)} palavras, faltam {total-len(covered)} de {total}"


# ------------------------------------------------------------------ sweep

def sweep(q, n, R, sample=3000, seed=0, top=3, drop=2, quiet=False,
          use_sat=True, budget=6.0, lns_iters=200):
    rng = np.random.default_rng(seed)
    best = None
    stats = []
    for k in range(1, n):
        d = n - k
        pts = projective_points(d, q)
        if len(pts) < k:
            continue
        comb = 1
        for i in range(k):
            comb = comb * (len(pts) - i) // (i + 1)
        mode = f"exaustivo {comb}"
        if comb <= sample:
            gen = lambda: itertools.combinations(pts, k)
        else:
            mode = f"amostra {sample}/{comb}"

            def gen():
                for _ in range(sample):
                    yield tuple(pts[i] for i in rng.choice(len(pts), k,
                                                           replace=False))
        t0 = time.time()
        cands, nt = [], 0
        for tails in gen():
            nt += 1
            Q = Quotient(q, n, R, k, tails)
            if not Q.ok:
                continue
            A = Q.lns(rng, iters=lns_iters)
            if A is None:
                continue
            cands.append((len(A), tails, A, Q))
        el = time.time() - t0
        if not cands:
            stats.append({"k": k, "mode": mode, "n": nt, "ok": 0,
                          "seconds": round(el, 1)})
            if not quiet:
                print(f"  k={k:2d} {mode:26s} {nt:6d}sp {el:6.1f}s sem cobertura",
                      flush=True)
            continue
        cands.sort(key=lambda x: x[0])
        refined = []
        if use_sat:
            for size, tails, A, Q in cands[:top]:
                t = size - 1
                for _ in range(drop):
                    if t < 1:
                        break
                    A2 = Q.sat(t, budget=budget)
                    if A2 is None:
                        break
                    A, t = A2, t - 1
                refined.append((len(A), size, tails, A, Q))
        else:
            refined = [(c[0], c[0], c[1], c[2], c[3]) for c in cands[:top]]
        refined.sort(key=lambda x: x[0])
        b = refined[0]
        stats.append({"k": k, "mode": mode, "n": nt, "ok": len(cands),
                      "seconds": round(el, 1), "greedy": b[1], "best_t": b[0],
                      "size": b[0] * (q ** k)})
        if not quiet:
            print(f"  k={k:2d} {mode:26s} {nt:6d}sp {el:6.1f}s "
                  f"|t|={b[0]} (guloso {b[1]}) |C|={b[0]*(q**k)}", flush=True)
        size = b[0] * (q ** k)
        if best is None or size < best[0]:
            best = (size, k, b[2], b[3], b[4])
    return best, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--sample", type=int, default=3000)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--drop", type=int, default=2)
    ap.add_argument("--no-sat", action="store_true")
    ap.add_argument("--lns", type=int, default=200)
    ap.add_argument("--budget", type=float, default=6.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    lo, hi = KNOWN.get((a.q, a.n, a.R), (None, None))
    print(f"K_{a.q}({a.n},{a.R})  tabela: {lo}..{hi}", flush=True)
    t0 = time.time()
    best, stats = sweep(a.q, a.n, a.R, a.sample, top=a.top, drop=a.drop,
                        use_sat=not a.no_sat, budget=a.budget,
                        lns_iters=a.lns)
    print(f"tempo total {time.time()-t0:.1f}s", flush=True)
    if best is None:
        print("NENHUM codigo semi-linear")
        return 1
    size, k, tails, A, Q = best
    codes, Lsize = lift(a.q, a.n, k, Q.basis, Q.Qa, A)
    ok, det = verify_pure(codes, a.q, a.n, a.R)
    print(f"\nMELHOR: |C|={len(codes)} (k={k}, |A|={len(A)}, |L|={Lsize})")
    print(f"VERIFICADOR INDEPENDENTE: {ok} -- {det}")
    if hi is not None:
        print(f"tabela {lo}..{hi}: gap {len(codes)-hi:+d}")
    if ok and a.out:
        with open(a.out, "w") as f:
            f.write(f"q: {a.q}\nn: {a.n}\nr: {a.R}\n")
            for c in codes:
                f.write(" ".join(map(str, c)) + "\n")
        json.dump({"q": a.q, "n": a.n, "R": a.R, "size": len(codes), "k": k,
                   "tails": [list(t) for t in tails], "verified": ok,
                   "detail": det, "stats": stats},
                  open(a.out.replace(".txt", ".json"), "w"), indent=1)
        print(f"salvo {a.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
