"""K_3(6,1) <= 72: LNS com score continuo (ruin & recreate) sobre 729 palavras.

Por que LNS e nao troca de um codeword: com M=73 e 729 palavras, o otimo e'
altamente estruturado. Mover um codeword por vez so' desce por escadas pequenas.
Remover um BLOCO de codewords e reparar guloso e' movimento de outra escala.

SCORE CONTINUO (da' gradiente onde a contagem inteira e' plana):
    score = #descobertas*1000 + sum_{w: cov[w]<=2} (3-cov[w])
  o segundo termo premia configuracoes com poucas palavras "quase descobertas",
  que e' onde a contagem inteira nao ve diferenca mas a vizinhanca ve'.

VERIFICADOR independente, forca bruta, antes de qualquer alegacao.
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

Q, N, R = 3, 6, 1
NW = Q ** N


def make_tables():
    pw = [Q ** k for k in range(N)]
    W = np.zeros((NW, N), dtype=np.uint8)
    idx = np.arange(NW, dtype=np.int64)
    for k in range(N):
        W[:, k] = (idx // pw[k]) % Q
    near = np.zeros((NW, NW), dtype=bool)
    dist = np.zeros((NW, NW), dtype=np.int16)
    for p in range(N):
        dist += (W[:, p][:, None] != W[:, p][None, :])
    near = dist <= R
    return W, near


def verify_centers(centers, q=Q, n=N, r=R):
    Nw = q ** n
    pw = [q ** k for k in range(n)]
    def word(i):
        return tuple((i // pw[k]) % q for k in range(n))
    covered = set()
    for ci in centers:
        c = word(ci)
        for k in range(r + 1):
            for pos in itertools.combinations(range(n), k):
                ch = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in (itertools.product(*ch) if pos else [()]):
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
    if len(covered) == Nw:
        return True, f"{len(centers)} palavras cobrem Z_{q}^{n} ({Nw}) com raio {r}"
    return False, f"faltam {Nw - len(covered)} de {Nw}"


def score_of(cov):
    unc = int((cov == 0).sum())
    low = int(np.clip(3 - cov, 0, None)[cov <= 2].sum())
    return unc * 1000 + low, unc


def greedy_fill(W, near, cov, M, need, rng):
    """Adiciona codewords guloso+ruido ate' completar M."""
    code = []
    cov = cov.copy()
    while len(code) < need:
        gain = near[:, cov == 0].sum(axis=1)
        if gain.max() == 0:
            # nada mais ganha: escolhe o que mais reduz 'quase descobertas'
            w = np.clip(3 - cov, 0, None)
            gain = (near.astype(np.int32) @ w).astype(float)
            gain += rng.random(NW) * 0.5
        else:
            gain = gain + rng.random(NW) * 0.35
        c = int(np.argmax(gain))
        code.append(c)
        cov += near[c]
    return code, cov


def lns(W, near, M, secs, seed=0, log=print):
    rng = np.random.default_rng(seed)
    code, cov = greedy_fill(W, near, np.zeros(NW, np.int16), M, M, rng)
    s, unc = score_of(cov)
    best_s, best_unc, best_code = s, unc, list(code)
    t0 = time.time()
    it = 0
    kick = 1

    while time.time() - t0 < secs:
        it += 1
        k = int(rng.integers(kick, kick + 15))
        idx = rng.choice(len(code), size=min(k, len(code)), replace=False)
        cov = cov.copy()
        for i in idx:
            cov -= near[code[i]]
        keep = [code[i] for i in range(len(code)) if i not in set(idx)]

        # recria no ponto de melhor score
        while len(keep) < M:
            gain = near[:, cov == 0].sum(axis=1)
            w = np.clip(3 - cov, 0, None)
            cont = (near.astype(np.int32) @ w).astype(float)
            if gain.max() > 0:
                gain = gain * 1000.0 + cont
            else:
                gain = cont
            gain[keep] = -1
            gain += rng.random(NW) * (400.0 if gain.max() > 500 else 0.3)
            c = int(np.argmax(gain))
            keep.append(c)
            cov += near[c]
        code = keep
        s, unc = score_of(cov)
        temp = max(0.002, 0.25 * (1 - (time.time() - t0) / secs))
        if s < best_s or rng.random() < np.exp(-(s - best_s) / (temp * 2000 + 1e-9)):
            best_s, best_unc, best_code = s, unc, list(code)
            if unc <= 2:
                log(f"    it={it} t={time.time()-t0:.0f}s descobertas={unc} "
                    f"score={s}")
        if unc == 0:
            break
        if it % 400 == 0 and kick < 25:
            kick += 1

    return {"code": best_code, "uncovered": best_unc, "score": best_s,
            "iters": it, "seconds": round(time.time() - t0, 1)}


def _work(a):
    W, near, M, secs, seed = a
    return lns(W, near, M, secs, seed, log=lambda *_: None)


def write_submission(centers, path):
    with open(path, "w") as f:
        f.write(f"q: {Q}\nn: {N}\nr: {R}\n")
        for ci in centers:
            f.write(" ".join(str((ci // (Q ** k)) % Q) for k in range(N)) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--M", type=int, default=73)
    ap.add_argument("--secs", type=float, default=240)
    ap.add_argument("--procs", type=int, default=8)
    args = ap.parse_args()

    W, near = make_tables()
    print(f"bola={int(near[0].sum())}  M={args.M}  "
          f"{args.procs}p x {args.secs}s", flush=True)
    import multiprocessing as mp
    jobs = [(W, near, args.M, args.secs, s) for s in range(args.procs)]
    with mp.Pool(args.procs) as p:
        res = p.map(_work, jobs)
    res.sort(key=lambda r: (r["uncovered"], r["score"]))
    print("descobertas por processo:", [r["uncovered"] for r in res], flush=True)
    for r in res:
        if r["uncovered"] == 0:
            ok, det = verify_centers(r["code"])
            print(f"VERIFICADOR: {ok} -- {det}")
            if ok:
                os.makedirs("results", exist_ok=True)
                write_submission(r["code"], f"results/football_M{args.M}.txt")
                json.dump(r, open(f"results/football_M{args.M}.json", "w"), indent=1)
                print(f"ACHADO: M={args.M} VERIFICADO")
                return 0
    print(f"nao fechou; melhor descobertas={res[0]['uncovered']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
