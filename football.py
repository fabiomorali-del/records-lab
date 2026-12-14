"""Ataca K_3(6,1) <= 72 -- problema do bolao, recorde atual 73.

ESTRATEGIA
  1. baseline: construir um codigo de 73 palavras e VERIFICAR. Sem baseline
     verificado nao ha' contra o que comparar (regra do experimento).
  2. ataque: busca tabu sobre o numero de palavras NAO cobertas, com troca de
     codeword inteiro guiada por palavra descoberta.
  3. toda alegacao passa por verify_centers() antes de ser escrita.

O verificador e' independente: enumera as 729 palavras por forca bruta.

Uso:
  python football.py --baseline          # so' constroi e verifica 73
  python football.py --secs 1800 --procs 8
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

Q, N, R = 3, 6, 1


def make_tables():
    Nw = Q ** N
    pw = [Q ** k for k in range(N)]
    W = np.zeros((Nw, N), dtype=np.uint8)
    idx = np.arange(Nw, dtype=np.int64)
    for k in range(N):
        W[:, k] = (idx // pw[k]) % Q
    d = np.zeros((Nw, Nw), dtype=np.int16)
    for k in range(N):
        d += (W[:, k][:, None] != W[:, k][None, :])
    near = d <= R          # near[c, u] = True se u coberto por c
    return W, d, near


def verify_centers(centers, q=Q, n=N, r=R):
    """Forca bruta pura, independente do numpy."""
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


def greedy(W, near, M, seed=0):
    """Constroi M palavras cobrindo o maximo de palavras por passo guloso."""
    Nw = W.shape[0]
    rng = np.random.default_rng(seed)
    cnt = np.zeros(Nw, dtype=np.int16)
    chosen = []
    for _ in range(M):
        gain = near[:, cnt == 0].sum(axis=1)
        best = np.flatnonzero(gain == gain.max())
        c = int(best[int(rng.integers(0, len(best)))])
        chosen.append(c)
        cnt += near[c]
    return chosen, cnt


def tabu_search(W, near, M, secs, seed=0, start=None, log=print):
    """Busca tabu: minimiza palavras descobertas trocando um codeword inteiro."""
    Nw = W.shape[0]
    rng = np.random.default_rng(seed)
    if start is not None and len(start) == M:
        code = list(start)
    else:
        code, _ = greedy(W, near, M, seed)

    cov = np.zeros(Nw, dtype=np.int16)
    for c in code:
        cov += near[c]

    best_unc = int((cov == 0).sum())
    best_code = list(code)
    t0 = time.time()
    it = 0
    tabu = {}          # codeword index -> iteration until tabu
    tenure = 7

    while time.time() - t0 < secs:
        it += 1
        unc = np.flatnonzero(cov == 0)
        if len(unc) == 0:
            best_unc = 0
            best_code = list(code)
            break
        u = int(unc[int(rng.integers(0, len(unc)))])

        cov_idx = np.array(code)
        # priv[i] = quantas palavras o codeword i cobre com multiplicidade 1
        # (removê-lo deixa descobertas). Menor priv = mais dispensável.
        lc = near[cov_idx]                      # (M, Nw)
        priv = ((lc) & (cov[None, :] == 1)).sum(axis=1)

        # candidatos novos codewords: palavras que cobrem u (proximas de u)
        cands = np.flatnonzero(near[:, u])
        rng.shuffle(cands)
        cands = cands[:220]

        best = None
        best_delta = 10**9
        order = np.argsort(priv)
        for i in order[:min(M, 25)]:
            if tabu.get(int(i), -1) > it:
                continue
            old = code[int(i)]
            cov_without = cov - near[old]
            for cn in cands:
                if cn == old:
                    continue
                newcov = cov_without + near[cn]
                new_unc = int((newcov == 0).sum())
                if new_unc < best_delta:
                    best_delta = new_unc
                    best = (int(i), int(cn))
                    if best_delta == 0:
                        break
            if best_delta == 0:
                break

        if best is None:
            tenure += 1
            continue

        i, cn = best
        old = code[i]
        cov = cov - near[old] + near[cn]
        code[i] = cn
        tabu[i] = it + tenure + int(rng.integers(0, 5))
        if it % 500 == 0:
            tenure = max(5, tenure - 1)

        cur = int((cov == 0).sum())
        if cur < best_unc:
            best_unc = cur
            best_code = list(code)
            log(f"    it={it} t={time.time()-t0:.0f}s descobertas={cur}")

    return {"code": best_code, "uncovered": best_unc, "iters": it,
            "seconds": round(time.time() - t0, 1)}


def _work(a):
    W, near, M, secs, seed, start = a
    return tabu_search(W, near, M, secs, seed, start, log=lambda *_: None)


def write_submission(centers, path):
    """Formato exigido pelo verificador de Cairn Commons."""
    with open(path, "w") as f:
        f.write(f"q: {Q}\nn: {N}\nr: {R}\n")
        for ci in centers:
            pw = [Q ** k for k in range(N)]
            f.write(" ".join(str((ci // pw[k]) % Q) for k in range(N)) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--secs", type=float, default=300)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--M", type=int, default=73)
    args = ap.parse_args()

    W, d, near = make_tables()
    print(f"mundo: {W.shape[0]} palavras, bola={int(near[0].sum())}, "
          f"sphere-covering={-(-729 // int(near[0].sum()))}", flush=True)

    if args.baseline:
        print("BASELINE: construindo 73 e verificando", flush=True)
        code, cov = greedy(W, near, 73, seed=0)
        unc = int((cov == 0).sum())
        print(f"  guloso puro 73: descobertas={unc}")
        ok, det = verify_centers(code)
        print(f"  verificador={ok} {det}")
        if unc:
            print("  refinando com busca tabu curta", flush=True)
            r = tabu_search(W, near, 73, 120, seed=0, start=code)
            ok, det = verify_centers(r["code"])
            print(f"  apos 120s: descobertas={r['uncovered']} verificador={ok}")
        sys.exit(0)

    import multiprocessing as mp
    print(f"ataque: M={args.M}, {args.procs} processos x {args.secs}s", flush=True)
    jobs = [(W, near, args.M, args.secs, s, None) for s in range(args.procs)]
    with mp.Pool(args.procs) as p:
        res = p.map(_work, jobs)
    res.sort(key=lambda r: r["uncovered"])
    print("\nresultados (descobertas):", [r["uncovered"] for r in res])
    for r in res:
        if r["uncovered"] == 0:
            ok, det = verify_centers(r["code"])
            print(f"VERIFICADOR: {ok} -- {det}")
            if ok:
                os.makedirs("results", exist_ok=True)
                write_submission(r["code"],
                                 f"results/football_K3_6_1_M{args.M}.txt")
                json.dump({"M": args.M, "code": r["code"], "verified": True,
                           "detail": det},
                          open(f"results/football_K3_6_1_M{args.M}.json", "w"),
                          indent=1)
                print(f"ACHADO: {args.M} palavras verificadas")
                sys.exit(0)
    print("NAO encontrado neste orcamento. Melhor descobertas =",
          res[0]["uncovered"])
    sys.exit(1)


if __name__ == "__main__":
    main()
