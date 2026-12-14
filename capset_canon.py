"""Cap sets em F_3^n com a SIMETRIA DE TRANSLACAO quocientada.

O ponto que faltava: se x+y+z = 0 entao (x+t)+(y+t)+(z+t) = 3t = 0 em F_3.
Ou seja, transladar um cap set preserva a propriedade. Logo TODO cap set tem um
transladado que contem a origem, e o maximo e' atingido entre os que contem 0.

Restringir a busca a {S : 0 in S} NAO perde nenhuma solucao otima, e reduz o
espaco efetivo por |F_3^n| = 3^n (2187x em n=7). O recozimento anterior gastava
a maior parte do esforco explorando transladados do mesmo conjunto -- por isso
saturava em ~84 enquanto o otimo em n=6 e' 112.

Consequencia automatica: 0 in S e p in S impedem 2p in S (a reta {0,p,2p}),
entao pares {p, 2p} ficam mutuamente exclusivos sem codigo extra -- a contagem
de conflito ja' cuida disso.

Score continuo: |S| - conflitos(S), conflitos = numero de triplas colineares.
Verificacao final SEMPRE por verifiers.verify_cap (independente, O(|S|^3)).

Uso:
    python capset_canon.py --n 5 --secs 45 --restarts 8     # CONTROLE: 45
    python capset_canon.py --n 6 --secs 150 --restarts 8    # CONTROLE: 112
    python capset_canon.py --n 7 --secs 900 --restarts 8    # alvo: > 236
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


class CanonState:
    """Conjunto cap com a origem fixa. Contagem de conflito incremental."""

    def __init__(self, n):
        self.n = n
        self.coords, _, self.forbid = tables(n)
        self.P = self.coords.shape[0]
        self.inside = np.zeros(self.P, dtype=bool)
        self.blk = np.zeros(self.P, dtype=np.int32)
        self.size = 1
        self.inside[0] = True  # origem fixa (indice 0 e' o ponto (0,...,0))

    def members(self):
        return np.flatnonzero(self.inside)

    def conflicts(self):
        if self.size == 0:
            return 0.0
        return float(self.blk[self.inside].sum()) / 6.0

    def add(self, p):
        f = self.forbid
        m = self.members()
        if m.size:
            self.blk[f[p, m]] += 1
            self.blk[f[m, p]] += 1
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
        # blk[p] conta cada tripla {x,y,p}, x,y in S, DUAS vezes (pares xy e yx)
        return 1 - (self.blk[p] / 2.0)

    def delta_remove(self, p):
        return -1 + (self.blk[p] / 2.0)


def anneal(n, secs, seed=0, T0=0.3, T1=0.01, p_add=0.5, target=None):
    rng = np.random.default_rng(seed)
    st = CanonState(n)
    best = st.inside.copy()
    best_size = 1
    t0 = time.time()
    sweeps = 0
    since_best = 0

    while time.time() - t0 < secs:
        frac = (time.time() - t0) / secs
        T = T0 * (T1 / T0) ** frac
        sweeps += 1

        if rng.random() < p_add:
            cand = int(rng.integers(1, st.P))  # a origem nunca entra por movimento
            if not st.inside[cand]:
                d = st.delta_add(cand)
                if d >= 0 or rng.random() < np.exp(d / T):
                    st.add(cand)
        else:
            m = st.members()
            if m.size > 1:
                cand = int(m[1 + rng.integers(0, m.size - 1)])  # nunca remove a origem
                d = st.delta_remove(cand)
                if d >= 0 or rng.random() < np.exp(d / T):
                    st.remove(cand)

        if st.conflicts() == 0.0 and st.size > best_size:
            best_size, best = st.size, st.inside.copy()
            since_best = 0
            if target is not None and best_size >= target:
                break
        since_best += 1

        if since_best > 60000:
            st = CanonState(n)
            for p in np.flatnonzero(best):
                if p != 0:
                    st.add(int(p))
            since_best = 0

    ok, detail = V.verify_cap(n, [tuple(int(x) for x in st.coords[p])
                                  for p in np.flatnonzero(best)])
    return {"n": n, "best": int(best_size), "known": KNOWN.get(n),
            "sweeps": sweeps, "seconds": round(time.time() - t0, 2),
            "verified": bool(ok), "detail": detail, "seed": seed,
            "points": [[int(x) for x in st.coords[p]] for p in np.flatnonzero(best)]}


def _worker(a):
    return anneal(*a)


def best_of_restarts(n, secs, restarts, seed0=0, procs=None, target=None):
    import multiprocessing as mp
    procs = procs or min(restarts, os.cpu_count() or 1)
    jobs = [(n, secs, seed0 + i, 0.3, 0.01, 0.5, target) for i in range(restarts)]
    with mp.Pool(procs) as pool:
        out = pool.map(_worker, jobs)
    out.sort(key=lambda r: (-r["best"], r["seed"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--secs", type=float, default=120)
    ap.add_argument("--restarts", type=int, default=8)
    ap.add_argument("--procs", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ledger", action="store_true")
    args = ap.parse_args()

    known = KNOWN.get(args.n)
    print(f"n={args.n}  |F_3^n|={3**args.n}  conhecido={known}  "
          f"{args.secs}s x {args.restarts} reinicios  (origem fixa: quociente 3^n)",
          flush=True)
    runs = best_of_restarts(args.n, args.secs, args.restarts,
                            seed0=args.seed, procs=args.procs, target=known)
    res = runs[0]
    sizes = [r["best"] for r in runs]
    print(f"\nRESULTADO n={args.n}: MELHOR {res['best']} | conhecido {known}")
    print(f"reinicios: {sorted(sizes, reverse=True)}")
    print(f"VERIFICADOR: {'PASS' if res['verified'] else 'FAIL'} -- {res['detail']}")
    if known is not None:
        print(f"diferenca vs conhecido: {res['best'] - known:+d}")

    res["all_sizes"] = sizes
    out = args.out or f"results/capset_canon_n{args.n}.json"
    os.makedirs("results", exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=2)
    print(f"salvo em {out}")
    if args.ledger:
        append_ledger({
            "target": f"capset_canon_n{args.n}",
            "known": f"known best {known}; >{known} would be a record",
            "verified": res["verified"],
            "detail": res["detail"],
            "measured": {"size": res["best"], "sizes": sizes,
                         "restarts": args.restarts},
            "seconds": res["seconds"],
            "method": "recozimento com quociente por translacao (origem fixa)",
            "seed": args.seed,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        print("ledger atualizado")
    sys.exit(0 if res["verified"] else 1)


if __name__ == "__main__":
    main()
