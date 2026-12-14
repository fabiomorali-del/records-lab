"""Onde a classe das Cayley abelianas tem forca?

Para cada (d,k), procura a MAIOR ordem N com Cayley abeliano de grau <= d e
diametro <= k, descendo de N_max. Toda construcao passa pelo verificador BFS
independente. Compara com a tabela publicada (Wikipedia, out/2026).

Nao busca recorde: busca o mapa de onde vale a pena buscar recorde.
"""
import sys, json, os, time
sys.path.insert(0,'/home/fabio/records-lab')
from dd_cayley import abelian_groups, search_group, moore, verify

# tabela publicada: melhor grafo CONHECIDO (qualquer classe), out/2026
TABLE = {(4,3):41,(4,4):104,(5,3):76,(5,4):252,(6,3):126,(6,4):441,
         (7,3):176,(7,4):684,(8,3):253,(8,4):1100}

def best_abelian(d,k,nmax,secs_per_group=3.0):
    for N in range(nmax, 1, -1):
        for mods in abelian_groups(N):
            r = search_group(mods, d, k, secs=secs_per_group, seed=N)
            if r and r["order"] == N:
                ok, det = verify(mods, [tuple(x) for x in r["S"]], d, k)
                if ok:
                    return N, list(mods), det
    return None, None, None

if __name__ == "__main__":
    out = []
    for (d,k),pub in TABLE.items():
        t0=time.time()
        N, mods, det = best_abelian(d,k,pub,3.0)
        rec = {"d":d,"k":k,"abelian_best":N,"public_best":pub,
               "moore":moore(d,k),"moduli":mods,
               "ratio": (N/pub if N else None),
               "seconds":round(time.time()-t0,1)}
        out.append(rec)
        print(f"(d={d},k={k}) abeliano={N} publicado={pub} Moore={moore(d,k)} "
              f"ratio={rec['ratio']} {det if det else ''}", flush=True)
    json.dump(out, open("results/probe_dd_sweep.json","w"), indent=2)
