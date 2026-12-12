"""Run a target, verify the result independently, append to the ledger.

Usage:
    python3 run.py verify          # self-test the verifiers
    python3 run.py list            # show targets and known bounds
    python3 run.py run <target> [seconds] [workers]
"""

import json
import os
import sys
import time
from multiprocessing import Pool

import verifiers as V

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "results", "ledger.jsonl")

# target -> (kind, params, best_known_description)
TARGETS = {
    "r46": ("ramsey", dict(n=36, r=4, b=6),
            "R(4,6) >= 36 known; a valid K_36 colouring would give >= 37"),
    "r55": ("ramsey", dict(n=43, r=5, b=5),
            "R(5,5) >= 43 known; a valid K_43 colouring would give >= 44"),
    "r45": ("ramsey", dict(n=25, r=4, b=5),
            "R(4,5) = 25 proven; K_24 valid, K_25 must fail (sanity check)"),
    "r45n24": ("ramsey", dict(n=24, r=4, b=5),
               "CONTROL: R(4,5)=25 is proven, so a valid K_24 colouring EXISTS. "
               "If the searcher cannot reach cost 0 here, r46 numbers are meaningless."),
    "cap6": ("capset", dict(n=6), "max cap in F_3^6 is 112 (proven)"),
    "cap7": ("capset", dict(n=7), "236 <= r_3(7) <= 291; >236 is a record"),
    "cap8": ("capset", dict(n=8), "best known 512 (FunSearch); >512 is a record"),
}


def _ramsey_worker(args):
    from search.ramsey import RamseySearch
    n, r, b, seed, seconds, target = args
    s = RamseySearch(n, r, b, seed=seed)
    best, adj, it = s.search(seconds=seconds, target=target)
    return best, adj, it


def _cap_worker(args):
    from search.capset import search
    n, seed, seconds, target = args
    best, S, it = search(n, seconds=seconds, seed=seed, target=target)
    return best, S, it


def run_target(name, seconds=60.0, workers=1, seed=0):
    kind, params, known = TARGETS[name]
    t0 = time.time()
    if kind == "ramsey":
        n, r, b = params["n"], params["r"], params["b"]
        # target cost 0 == a valid colouring
        jobs = [(n, r, b, seed + i, seconds, 0) for i in range(workers)]
        with Pool(workers) as pool:
            res = pool.map(_ramsey_worker, jobs)
        best = min(res, key=lambda x: x[0])
        cost, adj, it = best
        edges = [(u, v) for u in range(n) for v in range(u + 1, n) if (adj[u] >> v) & 1]
        ok, detail = V.verify_ramsey(n, edges, r, b)
        measured = {"cost": cost, "edges": len(edges), "iterations": it}
    else:
        n = params["n"]
        known_best = {"cap6": 112, "cap7": 236, "cap8": 512}[name]
        jobs = [(n, seed + i, seconds, known_best + 1) for i in range(workers)]
        with Pool(workers) as pool:
            res = pool.map(_cap_worker, jobs)
        best = max(res, key=lambda x: x[0])
        size, S, it = best
        ok, detail = V.verify_cap(n, S)
        measured = {"size": size, "iterations": it}

    elapsed = time.time() - t0
    record = {
        "target": name,
        "known": known,
        "verified": ok,
        "detail": detail,
        "measured": measured,
        "seconds": round(elapsed, 1),
        "workers": workers,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\n{name}: {detail}")
    print(f"  verified={ok}  measured={measured}  wall={elapsed:.0f}s  workers={workers}")
    return record


def main():
    if len(sys.argv) < 2 or sys.argv[1] == "list":
        print("targets:")
        for k, (kind, params, known) in TARGETS.items():
            print(f"  {k:<6} {kind:<7} {params}  -- {known}")
        return 0
    if sys.argv[1] == "verify":
        return 0 if V._selftest() else 1
    if sys.argv[1] == "run":
        name = sys.argv[2]
        seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
        workers = int(sys.argv[4]) if len(sys.argv) > 4 else 1
        run_target(name, seconds, workers)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
