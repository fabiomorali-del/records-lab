"""Cap sets em F_3^n por recozimento sobre conjuntos, com score CONTINUO.

Por que nao prioridade: rodei a versao de funcao de prioridade evolutiva e ela
empacou em 40 pontos em n=5 (otimo 45) por 3307 geracoes sem uma melhora --
regiao plana, exatamente a L112. Score discreto nao da direcao.

Aqui o score tem gradiente em TODO ponto do espaco, inclusive nos invalidos:

    score(S) = |S| - lambda * conflitos(S)
    conflitos(S) = numero de triplas colineares (a+b+c=0) contidas em S

que e' o numero de retas fechadas dividido por 6 (cada tripla e' contada por
6 pares ordenados). Mantido incrementalmente: adicionar/remover um ponto custa
O(|S|), nao O(|S|^2).

O resultado final so' conta se `verifiers.verify_cap` (independente, ingenuo,
O(|S|^3)) concordar. O score interno nunca e' usado como certificado.

Uso:
    python3 capset_anneal.py --n 5 --secs 60          # CONTROLE: tem que dar 45
    python3 capset_anneal.py --n 6 --secs 120         # CONTROLE: tem que dar 112
    python3 capset_anneal.py --n 7 --secs 900 --ledger  # alvo: recorde 236
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifiers as V
from capset_evol import tables, KNOWN, append_ledger


class State:
    """Conjunto com contagem incremental de retas fechadas."""

    def __init__(self, n):
        self.n = n
        self.coords, _, self.forbid = tables(n)
        self.P = self.coords.shape[0]
        self.inside = np.zeros(self.P, dtype=bool)
        self.blk = np.zeros(self.P, dtype=np.int32)  # pares ordenados que fecham em c
        self.size = 0

    def members(self):
        return np.flatnonzero(self.inside)

    def conflicts(self):
        """Triplas colineares contidas em S (cada uma contada 6x em blk)."""
        if self.size == 0:
            return 0.0
        return float(self.blk[self.inside].sum()) / 6.0

    def add(self, p):
        f = self.forbid
        m = self.members()
        if m.size:
            self.blk[f[p, m]] += 1  # pares (p, q) com q em S
            self.blk[f[m, p]] += 1  # pares (q, p)
        self.inside[p] = True
        self.size += 1

    def remove(self, p):
        f = self.forbid
        m = self.members()
        m = m[m != p]
        if m.size:
            self.blk[f[p, m]] -= 1
            self.blk[f[m, p]] -= 1
        self.inside[p] = False
        self.size -= 1

    def delta_add(self, p):
        # blk[p] conta cada tripla {x,y,p} com x,y em S DUAS vezes (pares (x,y)
        # e (y,x)), logo o numero de triplas novas e' blk[p]/2 -- nao /6.
        return 1 - (self.blk[p] / 2.0)

    def delta_remove(self, p):
        return -1 + (self.blk[p] / 2.0)


def anneal(n, secs, seed=0, lam=1.0, T0=0.3, T1=0.01, p_add=0.5, target=None):
    """Recozimento com score continuo. T0/T1/p_add calibrados em n=5 por busca
    de grade (docs/LICOES.md L114). target interrompe ao atingir."""
    rng = np.random.default_rng(seed)
    st = State(n)
    best = np.zeros(st.P, dtype=bool)
    best_size = 0

    t0 = time.time()
    sweeps = 0
    since_best = 0
    while time.time() - t0 < secs:
        frac = (time.time() - t0) / secs
        T = T0 * (T1 / T0) ** frac
        sweeps += 1

        if rng.random() < p_add or st.size == 0:
            cand = int(rng.integers(0, st.P))
            if not st.inside[cand]:
                d = st.delta_add(cand) * lam
                if d >= 0 or rng.random() < np.exp(d / T):
                    st.add(cand)
        else:
            m = st.members()
            if m.size:
                cand = int(m[rng.integers(0, m.size)])
                d = st.delta_remove(cand) * lam
                if d >= 0 or rng.random() < np.exp(d / T):
                    st.remove(cand)

        if st.conflicts() == 0.0 and st.size > best_size:
            best_size, best = st.size, st.inside.copy()
            since_best = 0
            if target is not None and best_size >= target:
                break
        since_best += 1

        # reinicio quando o passeio se afasta: volta ao melhor valido
        if since_best > 60000:
            st = State(n)
            if best_size:
                for p in np.flatnonzero(best):
                    st.add(int(p))
            since_best = 0

    ok, detail = V.verify_cap(n, [tuple(int(x) for x in st.coords[p])
                                  for p in np.flatnonzero(best)])
    return {"n": n, "best": int(best_size), "known": KNOWN.get(n),
            "sweeps": sweeps, "seconds": round(time.time() - t0, 2),
            "verified": bool(ok), "detail": detail, "seed": seed,
            "points": [[int(x) for x in st.coords[p]] for p in np.flatnonzero(best)]}


def _worker(args):
    return anneal(*args)


def best_of_restarts(n, secs, restarts, seed0=0, procs=None, target=None):
    """Melhor de K reinicios independentes, em paralelo. Sempre verificado."""
    import multiprocessing as mp
    procs = procs or min(restarts, os.cpu_count() or 1)
    jobs = [(n, secs, seed0 + i, 1.0, 0.3, 0.01, 0.5, target) for i in range(restarts)]
    with mp.Pool(procs) as pool:
        out = pool.map(_worker, jobs)
    out.sort(key=lambda r: (-r["best"], r["seed"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ledger", action="store_true")
    ap.add_argument("--restarts", type=int, default=8)
    ap.add_argument("--procs", type=int, default=None)
    args = ap.parse_args()

    known = KNOWN.get(args.n)
    print(f"n={args.n}  |F_3^n|={3**args.n}  conhecido={known}  "
          f"{args.secs}s x {args.restarts} reinicios  seed0={args.seed}")
    runs = best_of_restarts(args.n, args.secs, args.restarts,
                           seed0=args.seed, procs=args.procs, target=known)
    res = runs[0]
    sizes = [r["best"] for r in runs]
    print(f"\nRESULTADO n={args.n}: MELHOR {res['best']} | conhecido {known} | "
          f"{res['seconds']}s")
    print(f"todos os reinicios: {sorted(sizes, reverse=True)}")
    print(f"VERIFICADOR: {'PASS' if res['verified'] else 'FAIL'} -- {res['detail']}")
    if known is not None:
        d = res["best"] - known
        print(f"diferenca vs conhecido: {d:+d}" + ("  <= BATEU" if d >= 0 else ""))
    res["all_sizes"] = sizes
    res["restarts"] = args.restarts
    good = sum(1 for r in runs if r["verified"])

    out = args.out or f"results/capset_anneal_n{args.n}.json"
    os.makedirs("results", exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=2)
    print(f"salvo em {out}")
    if args.ledger:
        append_ledger({
            "target": f"capset_anneal_n{args.n}",
            "known": f"known best {known}; >{known} would be a record",
            "verified": res["verified"],
            "detail": res["detail"],
            "measured": {"size": res["best"], "sizes": sizes,
                         "restarts": args.restarts,
                         "verified_restarts": good,
                         "seconds_per_run": args.secs},
            "method": "recozimento com score continuo |S| - conflitos, "
                      "melhor de K reinicios paralelos",
            "seed": args.seed,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        print("ledger atualizado")
    sys.exit(0 if res["verified"] else 1)


if __name__ == "__main__":
    main()
