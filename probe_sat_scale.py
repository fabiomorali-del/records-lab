"""Onde o SAT exato de Ramsey explode nesta maquina.

R(4,6) >= 37 esta' ABERTO: coloracao de K36 sem K4 vermelho e sem K6 azul daria
R(4,6) >= 37. Encoding ingenuo de K36: 630 variaveis, 2.006.697 clausulas.

Cada instancia roda em SUBPROCESSO com corte duro de tempo (solve_limited nao
respeita conf_budget de forma confiavel -- medido: n=24 estourou 30 s e rodou
250 s). Sem corte duro, um alvo duro trava a bancada inteira.

CONTROLES: n=24 (4,5) deve dar SAT; n=25 (4,5) deve dar UNSAT. Se os controles
nao decidirem, nenhum numero em n=36 significa nada.
"""
import json, os, sys, time, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sat.ramsey_sat import encode
from pysat.solvers import Cadical195

def _solve(n, r, b):
    t0 = time.time()
    pool, var, clauses, units = encode(n, r, b)
    enc = time.time() - t0
    solver = Cadical195(bootstrap_with=clauses)
    for u in units:
        solver.add_clause(u)
    t1 = time.time()
    sat = solver.solve()
    el = time.time() - t1
    solver.delete()
    return {"n": n, "r": r, "b": b, "vars": len(var), "clauses": len(clauses),
            "encode_seconds": round(enc, 1), "solve_seconds": round(el, 1),
            "status": ("SAT" if sat else "UNSAT") if sat is not None else "LIMITE",
            "total_seconds": round(time.time() - t0, 1)}

def run(n, r, b, limit):
    with mp.Pool(1) as p:
        res = p.apply_async(_solve, (n, r, b))
        try:
            out = res.get(timeout=limit)
        except mp.TimeoutError:
            p.terminate(); p.join()
            out = {"n": n, "r": r, "b": b, "status": "LIMITE",
                   "solve_seconds": limit, "note": f"nao decidido em {limit}s"}
    return out

if __name__ == "__main__":
    limit = int(os.environ.get("LIMIT_S", "45"))
    targets = [(20,4,5,"CONTROLE SAT esperado (facil)"),
               (24,4,5,"CONTROLE SAT esperado (250 s medidos antes)"),
               (25,4,5,"CONTROLE UNSAT esperado -> R(4,5) <= 25"),
               (33,4,6,"SAT conhecido: R(4,6) > 33"),
               (35,4,6,"SAT conhecido: R(4,6) > 35"),
               (36,4,6,"ALVO ABERTO: SAT daria R(4,6) >= 37")]
    os.makedirs("results", exist_ok=True)
    with open("results/probe_sat_scale.jsonl","w") as fh:
        for n,r,b,tag in targets:
            print(f"# n={n} r={r} b={b}  {tag}", flush=True)
            res = run(n,r,b,limit); res["tag"] = tag
            print(json.dumps(res, ensure_ascii=False), flush=True)
            fh.write(json.dumps(res, ensure_ascii=False)+"\n"); fh.flush()
