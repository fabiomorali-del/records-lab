"""REDUCAO POR QUOCIENTE -- tecnica nova para K_q(n,R).

IDEA CENTRAL
  Em vez de escolher M palavras soltas em q^n, escolha um subespaco linear
  L <= Z_q^n de dimensao k, e force o codigo a ser uniao de cosets:

      C = A + L,   A = conjunto de representantes escolhidos,  |C| = |A| * q^k

  Como a distancia de Hamming e' invariante por translacao, uma palavra u e'
  coberta (dist <= R) por algum a+l sse

      [u - a]  pertence  S := { [w] : wt(w) <= R }     (classes mod L)

  Logo o problema original colapsa para um problema de cobertura no QUOCIENTE
  Q = Z_q^n / L, que tem q^(n-k) elementos:

      escolha A <= Q tal que  A + S = Q,   minimize |A|

  Isto e' um set cover EXATO em |Q| elementos, resolvido com SAT (CaDiCaL).
  O codigo levantado C = A + L e' entao verificado por enumeracao completa
  independente, em Python puro.

POR QUE ISTO E' DIFERENTE DE BUSCA LOCAL
  - a estrutura e' imposta, nao procurada: o espaco de busca vira o conjunto de
    SUBESPACOS L (algebra) mais um set cover exato (combinatoria exata)
  - o que se otimiza tem certificado: cada A e' uma solucao SAT re-verificavel
  - custo por celula deixa de ser "horas de LNS" e vira "milissegundos por L"

  O preco: a familia e' restrita a codigos semi-lineares. Ela NAO atinge o
  otimo quando o otimo e' nao-linear (controle: K_2(4,1)=4 e' nao-linear, a
  familia da' 8). Mas pode bater o RECORDE PUBLICADO em celulas cujo bound veio
  de busca fraca -- que e' o caso das celulas com folga grande.

CONTROLES OBRIGATORIOS (valores exatos conhecidos)
  K_2(4,1)=4    a familia da' 8   -> ESPERADO FALHAR (limite da familia)
  K_3(4,1)=9    a familia da' 9   -> deve PASSAR (Hamming ternario)
  K_3(5,1)=27   a familia da' 27  -> deve PASSAR
  Um controle que falha e' informacao sobre a familia, nao bug -- mas precisa
  estar previsto, senao o pipeline nao tem licenca.
"""
import argparse
import itertools
import signal
import json
import os
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

# limites de referencia (Keri, ultima revisao nov/2011) -> (lower, upper)
KNOWN = {
    (2, 4, 1): (4, 4), (2, 5, 1): (7, 7), (2, 6, 1): (12, 12),
    (2, 7, 1): (16, 16), (2, 8, 1): (32, 32), (2, 9, 1): (62, 62),
    (2, 10, 1): (107, 120), (2, 11, 1): (180, 192),
    (3, 4, 1): (9, 9), (3, 5, 1): (27, 27), (3, 6, 1): (71, 73),
    (3, 7, 1): (156, 186), (3, 8, 1): (402, 486), (3, 9, 1): (1060, 1269),
    (3, 10, 1): (2854, 3645),
}



class _Fuse(Exception):
    pass


def _alarm(signum, frame):
    raise _Fuse()


def solve_with_fuse(clauses, seconds):
    """Cadical com corte duro. `solve_limited` do Cadical ignora conf_budget
    (licao L108), entao o corte tem que ser por sinal, nao por orcamento."""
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


# ---------------------------------------------------------------- algebra GF(q)

def inv(a, q):
    return pow(int(a), q - 2, q)


def rref(rows, q, n):
    m = [list(int(x) % q for x in r) for r in rows]
    piv, r = [], 0
    for c in range(n):
        p = None
        for i in range(r, len(m)):
            if m[i][c] % q:
                p = i
                break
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
    basis = [tuple(x) for x in m[:r]]
    return basis, piv


def projective_points(d, q):
    """vetores nao nulos de GF(q)^d, um representante por classe escalar."""
    pts = []
    for v in itertools.product(range(q), repeat=d):
        if not any(v):
            continue
        f = inv(next(x for x in v if x), q)
        w = tuple((x * f) % q for x in v)
        if w[0] == 1 if w[0] else True:
            pass
        pts.append(w)
    return sorted(set(pts))


def systematic_basis(k, n, q, tail_rows):
    """G = [I_k | A] com linhas de A dadas; d >= 3 garante S maximo."""
    basis = []
    for i, a in enumerate(tail_rows):
        row = [0] * n
        row[i] = 1
        for j, val in enumerate(a):
            row[k + j] = val
        basis.append(tuple(row))
    return basis


# ---------------------------------------------------------------- quociente

def reduce_words(V, basis, piv, q):
    """representante canonico de cada linha de V modulo L (numpy)."""
    out = np.array(V, dtype=np.int16, copy=True)
    for r, c in zip(basis, piv):
        f = out[:, c].copy()
        nz = f != 0
        if nz.any():
            out[nz] = (out[nz] - f[nz][:, None] * np.array(r, dtype=np.int16)) % q
    return out


def ball_words(n, R, q):
    B = []
    for w in itertools.product(range(q), repeat=n):
        if sum(1 for x in w if x) <= R:
            B.append(w)
    return np.array(B, dtype=np.int16)


def quotient_cover(q, n, R, k, tail_rows, tmax=40, verbose=False):
    """menor A <= Q com A + S = Q, exato via SAT. Devolve (t, A_indices) ou None."""
    basis, piv = rref(systematic_basis(k, n, q, tail_rows), q, n)
    if len(basis) != k or len(set(piv)) != k:
        return None
    nonpiv = [c for c in range(n) if c not in set(piv)]
    Qw = []
    for vals in itertools.product(range(q), repeat=len(nonpiv)):
        w = [0] * n
        for c, v in zip(nonpiv, vals):
            w[c] = v
        Qw.append(w)
    Qa = np.array(Qw, dtype=np.int16)
    index = {tuple(r): i for i, r in enumerate(Qa.tolist())}
    nQ = len(Qw)

    B = ball_words(n, R, q)
    # para cada a em Q, mascara booleana das classes cobertas
    masks = np.zeros((nQ, nQ), dtype=bool)
    for i in range(nQ):
        W = (Qa[i][None, :] + B) % q
        red = reduce_words(W, basis, piv, q)
        for row in red.tolist():
            masks[i, index[tuple(row)]] = True

    # IMPORTANTE: so' precisamos de CONSTRUCAO (limite superior). Provar UNSAT e'
    # ordens de grandeza mais caro e nao serve para nada aqui. Estrategia:
    #   1. guloso -> t_ub viavel
    #   2. descer t_ub-1, t_ub-2, ... com orcamento por tentativa, parando no
    #      primeiro UNSAT ou quando o orcamento acabar.
    def feasible(t, budget=8.0):
        pool = IDPool()
        y = [pool.id() for _ in range(nQ)]
        cl = []
        for u in range(nQ):
            cl.append([y[i] for i in range(nQ) if masks[i][u]])
        cl += CardEnc.atmost(lits=y, bound=t, vpool=pool,
                             encoding=EncType.seqcounter).clauses
        m = solve_with_fuse(cl, budget)
        if not m:
            return None
        pos = set(l for l in m if l > 0)
        A = [i for i in range(nQ) if y[i] in pos]
        acc = np.zeros(nQ, dtype=bool)
        for i in A:
            acc |= masks[i]
        return A if acc.all() else None

    # guloso
    unc = np.ones(nQ, dtype=bool)
    A = []
    while unc.any():
        gain = (masks & unc[None, :]).sum(axis=1)
        if gain.max() == 0:
            return None
        i = int(np.argmax(gain))
        A.append(i)
        unc &= ~masks[i]
    t_best, A_best = len(A), A

    t = t_best - 1
    tmax = min(tmax, t_best - 1)
    tries = 0
    while t >= 1 and tries < tmax:
        tries += 1
        A = feasible(t)
        if A is None:
            break
        t_best, A_best = len(A), A
        t -= 1
    return t_best, A_best, basis, piv, Qa


# ---------------------------------------------------------------- verificador

def lift_and_verify(basis, k, q, n, Qa, A):
    """C = A + L. Monta o codigo explicitamente e conta |L|."""
    L = []
    for coeffs in itertools.product(range(q), repeat=k):
        w = [0] * n
        for cf, row in zip(coeffs, basis):
            if cf:
                w = [(a + cf * b) % q for a, b in zip(w, row)]
        L.append(tuple(w))
    Lset = set(L)
    C = set()
    for i in A:
        a = tuple(int(x) for x in Qa[i])
        for l in Lset:
            C.add(tuple((x + y) % q for x, y in zip(a, l)))
    return sorted(C), len(Lset)


def verify_pure(codes, q, n, R):
    """forca bruta, itertools, sem numpy."""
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
            return True, f"{len(codes)} palavras cobrem {total}"
    return len(covered) == total, f"{len(set(codes))} palavras, faltam {total-len(covered)} de {total}"


# ---------------------------------------------------------------- busca

def sweep(q, n, R, kmax=0, sample=4000, tmax=40, seed=0, quiet=False):
    rng = np.random.default_rng(seed)
    best = None
    stats = {}
    for k in range(1, (kmax or n)):
        d = n - k
        pts = projective_points(d, q)
        need = k
        if len(pts) < need:
            continue
        total_comb = 1
        for i in range(need):
            total_comb = total_comb * (len(pts) - i) // (i + 1)
        if total_comb <= sample:
            combos = itertools.combinations(pts, need)
            mode = f"exaustivo {total_comb}"
        else:
            combos = (tuple(pts[i] for i in rng.choice(len(pts), need, replace=False))
                      for _ in range(sample))
            mode = f"amostra {sample} de C({len(pts)},{need})"
        nfound, ntry, t0 = 0, 0, time.time()
        bestk = None
        seen = set()
        for rows_ in combos:
            ntry += 1
            basis, piv = rref(systematic_basis(k, n, q, rows_), q, n)
            if len(basis) != k:
                continue
            key = tuple(basis)
            if key in seen:
                continue
            seen.add(key)
            res = quotient_cover(q, n, R, k, rows_, tmax)
            if res is None:
                continue
            t, A, basis, piv, Qa = res
            size = t * (q ** k)
            nfound += 1
            if bestk is None or size < bestk[0]:
                bestk = (size, t, k, rows_, basis, A, Qa)
        el = time.time() - t0
        stats[k] = {"k": k, "combos": mode, "tentativas": ntry,
                    "subespacos_distintos": len(seen), "cobertos": nfound,
                    "segundos": round(el, 1),
                    "melhor": bestk[0] if bestk else None}
        if not quiet:
            print(f"  k={k:2d} {mode:28s} distintos={len(seen):6d} "
                  f"ok={nfound:6d} {el:6.1f}s  melhor={bestk[0] if bestk else '-'}",
                  flush=True)
        if bestk and (best is None or bestk[0] < best[0]):
            best = bestk
    return best, stats


def write_certificate(codes, q, n, R, path):
    with open(path, "w") as f:
        f.write(f"q: {q}\nn: {n}\nr: {R}\n")
        for c in codes:
            f.write(" ".join(str(x) for x in c) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--kmax", type=int, default=0)
    ap.add_argument("--sample", type=int, default=4000)
    ap.add_argument("--tmax", type=int, default=40)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    key = (args.q, args.n, args.R)
    lo, hi = KNOWN.get(key, (None, None))
    print(f"K_{args.q}({args.n},{args.R})  tabela: {lo}..{hi}", flush=True)
    best, stats = sweep(args.q, args.n, args.R, args.kmax, args.sample,
                        args.tmax)
    if best is None:
        print("NENHUM codigo semi-linear encontrado")
        return 1
    size, t, k, rows_, basis, A, Qa = best
    codes, Lsize = lift_and_verify(basis, k, args.q, args.n, Qa, A)
    ok, det = verify_pure(codes, args.q, args.n, args.R)
    print(f"\nMELHOR: |C|={len(codes)}  (k={k}, t={t}, |L|={Lsize})")
    print(f"VERIFICADOR INDEPENDENTE: {ok} -- {det}")
    if hi is not None:
        verdict = "BATE/SUPERA O RECORDE" if len(codes) < hi else "nao supera"
        print(f"contra tabela ({hi}): {verdict}")
    if ok and args.out:
        write_certificate(codes, args.q, args.n, args.R, args.out)
        json.dump({"q": args.q, "n": args.n, "R": args.R, "size": len(codes),
                   "k": k, "t": t, "verified": ok, "detail": det,
                   "stats": stats},
                  open(args.out.replace(".txt", ".json"), "w"), indent=1)
        print(f"salvo {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
