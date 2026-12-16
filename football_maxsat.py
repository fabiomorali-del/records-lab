"""K_3(6,1) <= 72: LNS EXATO via MaxSAT -- janela heuristica, decisao otima.

POR QUE A VERSAO ANTERIOR FALHOU (medido: M=73 deu 27 descobertas)
  Eu removia w palavras e pedia ao SAT: "escolha w palavras que cubram tudo que
  ficou descoberto". Mas "tudo que ficou descoberto" incluia as ~27 palavras que
  JA' estavam descobertas antes da remocao. w=2 palavras nao cobrem 27: o
  subproblema era inviavel por construcao, o SAT devolvia UNSAT, o movimento era
  rejeitado sempre, e o laco degenerava em reinicio guloso.

FORMULACAO CORRETA (MaxSAT, nao SAT)
  Janela = w palavras removidas.
  HARD: toda palavra que a janela cobria exclusivamente tem de voltar a ser
        coberta pelas w substitutas.   (senao o movimento e' inviavel)
  SOFT: cada palavra atualmente descoberta que passar a ser coberta ganha
        peso 1.  Maximizar isso e' o objetivo real.
  HARD: no maximo w substitutas (e no minimo 1).

  Resolvido com RC2 (MaxSAT exato do pysat). O subproblema tem ~|unc| clausulas
  soft e ~300 variaveis: milissegundos. O custo esta' no numpy.

  Assim o movimento e' sempre viavel (basta repor o que a janela fazia) e o
  otimizador procura o melhor substituto DENTRO da vizinhanca. E' a interface
  (D5) feita direito: heuristica escolhe ONDE, exatidao decide O QUE.

VERIFICADOR: forca bruta, Python puro, antes de qualquer alegacao.
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np
from pysat.examples.rc2 import RC2
from pysat.formula import IDPool, WCNF
from pysat.solvers import Cadical195

Q, N, R = 3, 6, 1
NW = Q ** N


def tables():
    W = np.zeros((NW, N), dtype=np.uint8)
    idx = np.arange(NW, dtype=np.int64)
    for k in range(N):
        W[:, k] = (idx // (Q ** k)) % Q
    dist = np.zeros((NW, NW), dtype=np.int16)
    for p in range(N):
        dist += (W[:, p][:, None] != W[:, p][None, :])
    return W, (dist <= R)


def verify_pure(codes, q=Q, n=N, r=R):
    total = q ** n
    covered = set()
    for c in codes:
        for dd in range(r + 1):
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
        return True, f"{len(codes)} palavras cobrem {total} (R={r})"
    return False, f"{len(codes)} palavras, faltam {total-len(covered)} de {total}"


def word(i):
    return tuple((i // (Q ** k)) % Q for k in range(N))


def rebuild(cov, near, need, keep, rng):
    """reparo guloso com termo continuo (o que fechou 73 em 15 s)."""
    cov = cov.copy()
    keep = list(keep)
    while len(keep) < need:
        gain = near[:, cov == 0].sum(axis=1)
        cont = (near @ np.clip(3 - cov, 0, None)).astype(np.float64)
        if gain.max() > 0:
            g = gain * 1000.0 + cont + rng.random(NW) * 400.0
        else:
            g = cont + rng.random(NW) * 0.3
        if keep:
            g[np.array(keep)] = -1e18
        c = int(np.argmax(g))
        keep.append(c)
        cov += near[c]
    return keep, cov


def window_maxsat(near, cov, code, w, rng, cap=700, maxsat_budget=None):
    """Remove w palavras; devolve w substitutas otimas por MaxSAT, ou None."""
    M = len(code)
    idx = np.array(code)
    lc = near[idx]
    # privacidade: quantas palavras cada codeword cobre sozinho
    priv = (lc & (cov[None, :] == 1)).sum(axis=1)
    order = np.argsort(priv)
    win = set(int(x) for x in order[:w])

    base = np.zeros(NW, dtype=np.int16)
    keep = []
    for i, c in enumerate(code):
        if i in win:
            continue
        keep.append(c)
        base += near[c]

    need = np.flatnonzero(base == 0)          # o que a janela deixou descoberto
    unc = np.flatnonzero(cov == 0)            # o que ja' estava descoberto
    if len(need) == 0 and len(unc) == 0:
        return keep, base
    # pool: cobre alguma palavra de need, ou alguma de unc
    target = np.union1d(need, unc)
    pool = np.flatnonzero(near[:, target].any(axis=1))
    if len(pool) > cap:
        gain = near[np.ix_(pool, target)].sum(axis=1)
        pool = pool[np.argsort(-gain)[:cap]]
    if len(pool) == 0:
        return None
    pm = near[np.ix_(pool, target)]
    col = {int(t): j for j, t in enumerate(target)}

    vp = IDPool()
    y = [vp.id() for _ in pool]
    hard = []
    # HARD: repor tudo que a janela cobria
    for u in need:
        j = col[int(u)]
        cl = [y[i] for i in range(len(pool)) if pm[i, j]]
        if not cl:
            return None
        hard.append(cl)
    # SOFT: cobrir o que ja' estava descoberto
    soft = []
    z = []
    for u in unc:
        j = col[int(u)]
        cl = [y[i] for i in range(len(pool)) if pm[i, j]]
        if not cl:
            continue
        zz = vp.id()
        z.append((zz, cl))
        soft.append(zz)
    # cardinalidade: no maximo w
    from pysat.card import CardEnc, EncType
    hard += CardEnc.atmost(lits=y, bound=w, vpool=vp,
                           encoding=EncType.seqcounter).clauses
    for zz, cl in z:
        hard.append([-zz] + cl)              # zz -> alguma cobre

    wcnf = WCNF()
    for cl in hard:
        wcnf.append(cl, weight=wcnf.topw)
    for zz in soft:
        wcnf.append([zz], weight=1)

    with RC2(wcnf, solver='cadical195') as rc2:
        model = rc2.compute()
        if model is None:
            return None
    pos = {l for l in model if l > 0}
    A = [int(pool[i]) for i in range(len(pool)) if y[i] in pos]
    if not A:
        return None
    newcode = keep + A
    newcov = base.copy()
    for c in A:
        newcov += near[c]
    if (newcov == 0).sum() > (cov == 0).sum():
        return None                          # nunca piorar (guarda)
    return newcode, newcov


def island(args):
    near, seed, M, secs, mode = args
    rng = np.random.default_rng(seed)
    code, cov = rebuild(np.zeros(NW, np.int16), near, M, [], rng)
    best_code, best_unc = list(code), int((cov == 0).sum())
    t0 = time.time()
    it = 0
    w = 2
    fails = 0
    while time.time() - t0 < secs:
        it += 1
        res = window_maxsat(near, cov, code, w, rng)
        if res is None:
            fails += 1
            if fails % 5 == 0:
                w = 2 if w >= 4 else w + 1
            if fails % 25 == 0:
                code, cov = rebuild(np.zeros(NW, np.int16), near, M, [], rng)
                u = int((cov == 0).sum())
                if u < best_unc:
                    best_unc, best_code = u, list(code)
            continue
        code, cov = res
        u = int((cov == 0).sum())
        if u < best_unc:
            best_unc, best_code = u, list(code)
        if u == 0:
            break
        w = 2 if u <= 3 else 3
    return {"code": best_code, "uncovered": best_unc, "iters": it,
            "seconds": round(time.time() - t0, 1), "mode": mode}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--M", type=int, default=72)
    ap.add_argument("--secs", type=float, default=240)
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args()
    _, near = tables()
    print(f"M={a.M} bola={int(near[0].sum())} {a.procs}p x {a.secs}s "
          f"(LNS MaxSAT)", flush=True)
    import multiprocessing as mp
    jobs = [(near, s, a.M, a.secs, s % 3) for s in range(a.procs)]
    with mp.Pool(a.procs) as p:
        res = p.map(island, jobs)
    res.sort(key=lambda r: r["uncovered"])
    print("descobertas:", [r["uncovered"] for r in res], flush=True)
    print("iteracoes:", [r["iters"] for r in res], flush=True)
    for r in res:
        if r["uncovered"] == 0:
            ok, det = verify_pure(r["code"])
            print(f"VERIFICADOR: {ok} -- {det}")
            if ok:
                os.makedirs("results", exist_ok=True)
                fn = f"results/football_maxsat_M{a.M}.txt"
                with open(fn, "w") as f:
                    f.write(f"q: {Q}\nn: {N}\nr: {R}\n")
                    for c in r["code"]:
                        f.write(" ".join(map(str, word(c))) + "\n")
                json.dump(r, open(fn.replace(".txt", ".json"), "w"), indent=1)
                print(f"ACHADO VERIFICADO: {a.M} palavras -> {fn}")
                return 0
    print("nao fechou; melhor =", res[0]["uncovered"])
    return 1


if __name__ == "__main__":
    sys.exit(main())
