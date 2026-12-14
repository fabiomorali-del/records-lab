"""Problema do bolao (football pool): K_3(n,1), decisao exata.

3^6 = 729 palavras. Bola R=1: 1 + 6*2 = 13. Sphere-covering = ceil(729/13) = 57.
A tabela (Keri, sem revisao desde nov/2011) tem o melhor limite superior
conhecido para n=6 bem acima de 57. Este probe procura a FRONTEIRA SAT/UNSAT
por decisao exata: cada UNSAT em M-1 e' PROVA de K > M-1, nao ausencia de busca.

Custo por instancia e' limitado por corte duro em subprocesso.
"""
import json, os, sys, time, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from covering_sat import decide, verify_centers

LIMIT = int(os.environ.get("LIMIT_S", "180"))

def run(M):
    with mp.Pool(1) as p:
        r = p.apply_async(decide, (3, 6, 1, M))
        try:
            return r.get(timeout=LIMIT)
        except mp.TimeoutError:
            p.terminate(); p.join()
            return {"q":3,"n":6,"R":1,"M":M,"status":"LIMITE",
                    "note":f"nao decidido em {LIMIT}s"}

if __name__ == "__main__":
    res = []
    for M in [57, 60, 65, 70, 73]:
        print(f"# M={M}", flush=True)
        r = run(M)
        if r["status"] == "SAT":
            ok, det = verify_centers(3, 6, 1, r["centers"])
            r["verified"] = ok; r["detail"] = det
            print(f"  SAT size={r['size']} verif={ok} {det}", flush=True)
        else:
            print(f"  {r['status']} {r.get('solve_seconds','')}s", flush=True)
        res.append(r)
        os.makedirs("results", exist_ok=True)
        json.dump(res, open("results/probe_football.json","w"), indent=1)
