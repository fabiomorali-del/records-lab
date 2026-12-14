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


def anneal(n, secs, seed=0, lam=1.0):
    rng = np.random.default_rng(seed)
    st = State(n)
    best = np.zeros(st.P, dtype=bool)
    best_c = np.inf
    best_size = 0

    t0 = time.time()
    T0, T1 = 1.2, 0.02
    sweeps = 0
    since_best = 0
    while time.time() - t0 < secs:
        frac = (time.time() - t0) / secs
        T = T0 * (T1 / T0) ** frac
        sweeps += 1

        # proposta: adicionar ponto (preferindo os que fecham poucas retas),
        # ou remover um ponto (preferindo os que fecham muitas)
        if rng.random() < 0.55 or st.size == 0:
            cand = rng.integers(0, st.P)
            if st.inside[cand]:
                continue
            d = st.delta_add(cand) * lam
            if d >= 0 or rng.random() < np.exp(d / T):
                st.add(cand)
        else:
            m = st.members()
            if m.size == 0:
                continue
            cand = m[rng.integers(0, m.size)]
            d = st.delta_remove(cand) * lam
            if d >= 0 or rng.random() < np.exp(d / T):
                st.remove(cand)

        c = st.conflicts()
        if c < best_c - 1e-12 or (c == best_c and st.size > best_size):
            if c == 0.0:
                best_c, best_size, best = 0.0, st.size, st.inside.copy()
                since_best = 0
            elif c < best_c:
                best_c = c
            else:
                pass
        since_best += 1

        # reinicio quando o passeio se afasta: volta ao melhor valido
        if since_best > 40000:
            st = State(n)
            if best_size:
                for p in np.flatnonzero(best):
                    st.add(int(p))
            since_best = 0

    ok, detail = V.verify_cap(n, [tuple(int(x) for x in st.coords[p])
                                  for p in np.flatnonzero(best)])
    return {"n": n, "best": int(best_size), "known": KNOWN.get(n),
            "conflicts_at_best": best_c, "sweeps": sweeps,
            "seconds": round(time.time() - t0, 2),
            "verified": bool(ok), "detail": detail,
            "points": [[int(x) for x in st.coords[p]] for p in np.flatnonzero(best)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ledger", action="store_true")
    args = ap.parse_args()

    known = KNOWN.get(args.n)
    print(f"n={args.n}  |F_3^n|={3**args.n}  conhecido={known}  {args.secs}s  seed={args.seed}")
    res = anneal(args.n, args.secs, seed=args.seed, lam=args.lam)
    print(f"\nRESULTADO n={args.n}: {res['best']} pontos | conhecido {known} | "
          f"{res['sweeps']} passes | {res['seconds']}s")
    print(f"VERIFICADOR: {'PASS' if res['verified'] else 'FAIL'} -- {res['detail']}")
    if known is not None:
        d = res["best"] - known
        print(f"diferenca vs conhecido: {d:+d}"
              + ("  <= BATEU" if d >= 0 else ""))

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
            "measured": {"size": res["best"], "sweeps": res["sweeps"]},
            "seconds": res["seconds"],
            "method": "recozimento com score continuo |S| - conflitos",
            "seed": args.seed,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        print("ledger atualizado")
    sys.exit(0 if res["verified"] else 1)


if __name__ == "__main__":
    main()
