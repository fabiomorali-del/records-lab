"""LNS q-ario no espaco cheio -- K_q(n,R) por busca local forte.

ALVO PRINCIPAL: K_4(6,1).
  Tabela de Keri (nov/2011): 228..256. O 256 e' LIMITE SUPERIOR TRIVIAL -- vem
  so' da regra de comprimento K_q(n+1,R) <= q*K_q(n,R) aplicada a K_4(5,1)=64
  (codigo de Hamming quaternario, perfeito). Ninguem atacou essa celula.
  Cota de esfera: 4^6/19 = 215.6 -> K >= 216.
  Logo QUALQUER codigo verificado com <= 255 palavras e' melhoria do bound
  superior publicado, e com 28 palavras de folga declarada.

  A confirmacao de que o bound e' trivial esta' no proprio key da tabela: as
  celulas marcadas com letra (z, y, o, m...) vem de trabalho publicado; as SEM
  LETRA sao triviais. K_4(6,1) R=1 aparece como "228-256" sem letra no upper.

METODO
  LNS (ruin & recreate) no espaco cheio com score continuo:
      score = 10000*descobertas + sum_{cov<=2}(2-cov)
  o segundo termo da' gradiente onde a contagem inteira e' plana (L117/L122).
  Ilhas com kicks crescentes, paralelo por processo.

VERIFICADOR
  Forca bruta, Python puro, itertools, sem numpy. O codigo vencedor e' escrito
  em formato de submissao (q:/n:/r: + uma palavra por linha) so' depois de
  passar pelo verificador.

CONTROLES OBRIGATORIOS (antes de qualquer alegacao)
  K_3(5,1)=27   K_4(5,1)=64   K_3(4,1)=9
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np


def make(q, n, R):
    NW = q ** n
    W = np.zeros((NW, n), dtype=np.uint8)
    idx = np.arange(NW, dtype=np.int64)
    for k in range(n):
        W[:, k] = (idx // (q ** k)) % q
    dist = np.zeros((NW, NW), dtype=np.int16)
    for p in range(n):
        dist += (W[:, p][:, None] != W[:, p][None, :])
    return W, (dist <= R)


def words_of(codes, q, n):
    return [tuple((int(c) // (q ** k)) % q for k in range(n)) for c in codes]


def verify_pure(codes, q, n, R):
    total = q ** n
    covered = set()
    for c in words_of(codes, q, n):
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


def score_of(cov):
    unc = int((cov == 0).sum())
    low = int(np.clip(2 - cov, 0, None)[cov <= 1].sum())
    return unc * 10000 + low, unc


def rebuild(cov, near, need, keep, rng):
    cov = cov.copy()
    keep = list(keep)
    NW = near.shape[0]
    while len(keep) < need:
        g0 = near[:, cov == 0].sum(axis=1)
        cont = (near @ np.clip(2 - cov, 0, None)).astype(np.float64)
        if g0.max() > 0:
            g = g0 * 10000.0 + cont + rng.random(NW) * 3000.0
        else:
            g = cont + rng.random(NW) * 0.5
        if keep:
            g[np.array(keep)] = -1e18
        c = int(np.argmax(g))
        keep.append(c)
        cov += near[c]
    return keep, cov


def island(args):
    near, q, n, R, M, secs, seed, kick0 = args
    rng = np.random.default_rng(seed)
    NW = near.shape[0]
    code, cov = rebuild(np.zeros(NW, np.int16), near, M, [], rng)
    s, unc = score_of(cov)
    best_s, best_unc, best_code = s, unc, list(code)
    t0 = time.time()
    it = 0
    kick = kick0
    while time.time() - t0 < secs:
        it += 1
        k = int(rng.integers(max(1, kick // 2), kick + 1))
        drop = set(int(x) for x in rng.choice(len(code),
                                             size=min(k, len(code)),
                                             replace=False))
        base = np.zeros(NW, np.int16)
        keep = []
        for i, c in enumerate(code):
            if i in drop:
                continue
            keep.append(c)
            base += near[c]
        code, cov = rebuild(base, near, M, keep, rng)
        s, unc = score_of(cov)
        T = max(0.002, 0.30 * (1 - (time.time() - t0) / secs))
        if s <= best_s or rng.random() < np.exp(-(s - best_s) / (T * 20000 + 1e-9)):
            best_s, best_unc, best_code = s, unc, list(code)
        if unc == 0:
            break
        if it % 250 == 0 and kick < 30:
            kick += 1
    return {"code": best_code, "uncovered": best_unc, "score": best_s,
            "iters": it, "seconds": round(time.time() - t0, 1)}


def write_sub(codes, q, n, R, path):
    with open(path, "w") as f:
        f.write(f"q: {q}\nn: {n}\nr: {R}\n")
        for c in words_of(codes, q, n):
            f.write(" ".join(map(str, c)) + "\n")


def run(q, n, R, M, secs, procs, seed0=0, quiet=False):
    _, near = make(q, n, R)
    ball = int(near[0].sum())
    sphere = -(-q ** n // ball)
    if not quiet:
        print(f"K_{q}({n},{R}) M={M}  mundo={q**n} bola={ball} "
              f"esfera={sphere}  {procs}p x {secs}s", flush=True)
    import multiprocessing as mp
    jobs = [(near, q, n, R, M, secs, seed0 + s, 3 + (s % 4))
            for s in range(procs)]
    with mp.Pool(procs) as p:
        res = p.map(island, jobs)
    res.sort(key=lambda r: (r["uncovered"], r["score"]))
    if not quiet:
        print("  descobertas:", [r["uncovered"] for r in res], flush=True)
    return res, near


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--M", type=int, default=255)
    ap.add_argument("--secs", type=float, default=240)
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    if a.control:
        print("=== CONTROLES")
        ok_all = True
        for (q, n, R, M) in ((3, 4, 1, 9), (3, 5, 1, 27), (4, 5, 1, 64)):
            res, _ = run(q, n, R, M, 60, 6)
            best = res[0]
            ok = best["uncovered"] == 0
            det = ""
            if ok:
                v, det = verify_pure(best["code"], q, n, R)
                ok = v
            print(f"  K_{q}({n},{R}) M={M}: descobertas={best['uncovered']} "
                  f"verif={ok} {det[:60]}")
            ok_all &= ok
        print("CONTROLES:", "PASS" if ok_all else "FAIL")
        return 0 if ok_all else 1

    res, _ = run(a.q, a.n, a.R, a.M, a.secs, a.procs)
    for r in res:
        if r["uncovered"] == 0:
            ok, det = verify_pure(r["code"], a.q, a.n, a.R)
            print(f"VERIFICADOR INDEPENDENTE: {ok} -- {det}")
            if ok:
                os.makedirs("results", exist_ok=True)
                fn = a.out or f"results/qary_q{a.q}n{a.n}R{a.R}_M{a.M}.txt"
                write_sub(r["code"], a.q, a.n, a.R, fn)
                json.dump({**r, "q": a.q, "n": a.n, "R": a.R, "M": a.M,
                           "verified": True, "detail": det},
                          open(fn.replace(".txt", ".json"), "w"), indent=1)
                print(f"ACHADO VERIFICADO: {a.M} palavras -> {fn}")
                return 0
    print(f"nao fechou em M={a.M}; melhor descobertas={res[0]['uncovered']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
