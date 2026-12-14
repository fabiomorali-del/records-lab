"""Fronteira de escala do SAT para codigos de cobertura.

Nao busca recorde: mede ATE' ONDE a decisao exata funciona nesta maquina, por
(q,n,R), com o valor de M na fronteira conhecida. Cada resultado e' um ponto do
mapa: SAT+verificado ou UNSAT(prova) ou LIMITE(custo).
"""
import json, os, sys, time, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from covering_sat import decide, verify_centers

def run(q,n,R,M,limit):
    with mp.Pool(1) as p:
        r = p.apply_async(decide, (q,n,R,M))
        try:
            return r.get(timeout=limit)
        except mp.TimeoutError:
            p.terminate(); p.join()
            return {"q":q,"n":n,"R":1 if R==1 else R,"M":M,"status":"LIMITE",
                    "note":f"cortado em {limit}s"}

CASES = [
  # (q,n,R,M,tag) -- M escolhido na fronteira conhecida ou no sphere-covering
  (2,7,1,16,"controle SAT"), (2,7,1,15,"controle UNSAT/prova"),
  (2,8,1,32,"gamma(Q8) conhecido 32"),
  (2,8,1,31,"UNSAT daria prova de otimalidade de gamma(Q8)"),
  (2,9,1,62,"gamma(Q9) conhecido ~62"),
  (3,5,1,27,"football pool K_3(5,1)"),
  (3,5,1,26,"UNSAT daria prova"),
  (3,6,1,73,"football pool K_3(6,1) tabela"),
  (4,4,1,24,"quaternario"),
  (5,4,1,50,"q=5"),
]

if __name__ == "__main__":
    limit = int(os.environ.get("LIMIT_S","120"))
    res=[]
    os.makedirs("results", exist_ok=True)
    for q,n,R,M,tag in CASES:
        print(f"# {tag}: K_{q}({n},{R}) M={M}", flush=True)
        r = run(q,n,R,M,limit); r["tag"]=tag
        if r["status"]=="SAT":
            ok,det = verify_centers(q,n,R,r["centers"]); r["verified"]=ok; r["detail"]=det
            print(f"  SAT {r['solve_seconds']}s verif={ok} {det[:70]}", flush=True)
        elif r["status"]=="UNSAT":
            print(f"  UNSAT {r['solve_seconds']}s ==> PROVA {r.get('implies')}", flush=True)
        else:
            print(f"  LIMITE em {limit}s", flush=True)
        res.append(r)
        json.dump(res, open("results/probe_covsat_scale.jsonl","w"), indent=1)
