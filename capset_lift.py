"""Camada 1 para cap sets: LIFTING (gerar forma a partir de cap menor).

A L112/L116 dizem que busca local satu­ra em ~84 (n=6) qualquer que seja o
movimento, porque o otimo 112 exige CONSTRUCAO. Este arquivo testa a hipotese
de forma mensuravel: um cap bom em F_3^(n-1), embutido em F_3^n e completado,
serve de ponto de partida melhor que o vazio?

Lifting testado (todos verificados por verifiers.verify_cap):
  A. embed   : S x {0}  (ultima coordenada 0)
  B. rampa   : S x {c(s)} com c(s) = (s_1 + 2*s_2 + ...) mod 3  (forma afim)
  C. aleatorio: S x {c(s)} com c sorteado em {0,1,2} por ponto

Depois de embutir, roda o mesmo recozimento com origem fixa para completar.
Compara com partida fria (CanonState vazio) no MESMO orcamento.

Uso:
    python capset_lift.py --n 6 --secs 100 --restarts 6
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
from capset_canon import CanonState


def load_best(n):
    """Melhor cap conhecido deste repo para dimensao n (ou None)."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "results", f"capset_anneal_n{n}.json")
    if not os.path.exists(p):
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "results", f"capset_canon_n{n}.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    return [tuple(x) for x in d.get("points", [])] or None


def index_of(n, pt):
    """Indice linear de um ponto em F_3^n (mesma convencao de tables())."""
    i = 0
    for k, x in enumerate(pt):
        i += int(x) * (3 ** k)
    return i


def lift_points(n, base, mode, rng):
    """Embutir cap de F_3^(n-1) em F_3^n. Retorna lista de pontos."""
    out = []
    for s in base:
        if mode == "embed":
            c = 0
        elif mode == "rampa":
            c = (sum((k + 1) * s[k] for k in range(len(s)))) % 3
        else:
            c = int(rng.integers(0, 3))
        out.append(tuple(s) + (c,))
    return out


def warm_start(n, secs, seed, base, mode="rampa", T0=0.3, T1=0.01, p_add=0.5,
               target=None):
    rng = np.random.default_rng(seed)
    st = CanonState(n)
    if base:
        pts = lift_points(n, base, mode, rng)
        # ordena por delta para inserir sem criar conflito quando possivel
        for p in pts:
            idx = index_of(n, p)
            if not st.inside[idx]:
                st.add(idx)
    best = np.zeros(st.P, dtype=bool)
    best_size = 0
    if st.conflicts() == 0.0 and st.size > best_size:
        best_size, best = st.size, st.inside.copy()
    start_size = best_size

    t0 = time.time()
    sweeps = 0
    since_best = 0
    while time.time() - t0 < secs:
        frac = (time.time() - t0) / secs
        T = T0 * (T1 / T0) ** frac
        sweeps += 1
        if rng.random() < p_add:
            cand = int(rng.integers(1, st.P))
            if not st.inside[cand]:
                d = st.delta_add(cand)
                if d >= 0 or rng.random() < np.exp(d / T):
                    st.add(cand)
        else:
            m = st.members()
            if m.size > 1:
                cand = int(m[1 + rng.integers(0, m.size - 1)])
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
            # reinicio volta ao melhor, nao ao start
            st = CanonState(n)
            for p in np.flatnonzero(best):
                if p != 0:
                    st.add(int(p))
            since_best = 0

    ok, detail = V.verify_cap(n, [tuple(int(x) for x in st.coords[p])
                                  for p in np.flatnonzero(best)])
    return {"n": n, "mode": mode, "best": int(best_size), "start": int(start_size),
            "sweeps": sweeps, "verified": bool(ok), "detail": detail,
            "seed": seed, "seconds": round(time.time() - t0, 2),
            "points": [[int(x) for x in st.coords[p]] for p in np.flatnonzero(best)]}


def _worker(a):
    return warm_start(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--secs", type=float, default=100)
    ap.add_argument("--restarts", type=int, default=6)
    args = ap.parse_args()

    known = KNOWN.get(args.n)
    base = load_best(args.n - 1)
    print(f"n={args.n}  conhecido={known}  base de n-1: "
          f"{len(base) if base else 'AUSENTE'}", flush=True)
    if not base:
        print("sem base: rode capset_anneal.py --n %d antes" % (args.n - 1))
        sys.exit(2)

    jobs = []
    for mode in ("frio", "embed", "rampa", "aleatorio"):
        for s in range(args.restarts):
            jobs.append((args.n, args.secs, 100 + s,
                         None if mode == "frio" else base, mode))
    import multiprocessing as mp
    with mp.Pool(min(8, os.cpu_count() or 1)) as pool:
        out = pool.map(_worker, jobs)

    res = {}
    for r in out:
        res.setdefault(r["mode"], []).append(r)
    print()
    summary = {}
    for mode, runs in res.items():
        sizes = sorted((r["best"] for r in runs), reverse=True)
        best = max(runs, key=lambda r: r["best"])
        summary[mode] = {"sizes": sizes, "best": best["best"],
                         "start": best["start"], "verified": best["verified"]}
        print(f"  {mode:<10} {sizes}  melhor={best['best']} "
              f"(partida {best['start']}) {'PASS' if best['verified'] else 'FAIL'}",
              flush=True)

    best_mode = max(summary, key=lambda m: summary[m]["best"])
    best_run = max(res[best_mode], key=lambda r: r["best"])
    print(f"\nMELHOR: modo={best_mode} {best_run['best']} | conhecido {known} | "
          f"{best_run['best'] - known:+d}")
    print(f"VERIFICADOR: {best_run['detail']}")

    os.makedirs("results", exist_ok=True)
    out_p = f"results/capset_lift_n{args.n}.json"
    json.dump({"summary": summary, "best": best_run}, open(out_p, "w"), indent=2)
    print(f"salvo em {out_p}")
    append_ledger({
        "target": f"capset_lift_n{args.n}",
        "known": f"known best {known}",
        "verified": best_run["verified"],
        "detail": best_run["detail"],
        "measured": {"best": best_run["best"], "mode": best_mode,
                     "summary": {k: v["sizes"] for k, v in summary.items()}},
        "seconds": best_run["seconds"],
        "method": "lifting de cap (n-1) + recozimento; comparado com partida fria",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })
    print("ledger atualizado")


if __name__ == "__main__":
    main()
