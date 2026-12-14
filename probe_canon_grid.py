"""Grade de (T0, p_add) para o recozimento com origem fixa, controle n=5 (otimo 45)."""
import sys, itertools, json
sys.path.insert(0,'/home/fabio/records-lab')
import multiprocessing as mp
from capset_canon import anneal

def job(a):
    T0, p_add, seed = a
    r = anneal(5, 30, seed=seed, T0=T0, T1=0.01, p_add=p_add, target=45)
    return (T0, p_add, r["best"], r["verified"])

if __name__ == "__main__":
    jobs = [(T0, pa, s) for T0 in (0.15, 0.3, 0.6) for pa in (0.4, 0.5, 0.6) for s in (1, 2)]
    with mp.Pool(8) as pool:
        res = pool.map(job, jobs)
    agg = {}
    for T0, pa, b, ok in res:
        agg.setdefault((T0, pa), []).append(b)
    for k in sorted(agg):
        v = agg[k]
        print(f"T0={k[0]:<5} p_add={k[1]}: {sorted(v, reverse=True)} media {sum(v)/len(v):.1f}", flush=True)
    json.dump({str(k): v for k, v in agg.items()}, open("results/probe_canon_grid.json","w"), indent=2)
