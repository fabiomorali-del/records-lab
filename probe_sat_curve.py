"""Curva de custo do SAT exato de Ramsey (4,5) e (4,6), com corte duro.

Objetivo: medir o PENHASCO, nao torcer. Para cada n, tempo ate decisao ou corte.
Controles obrigatorios: (4,5) em n=24 SAT e n=25 UNSAT (R(4,5)=25 e' teorema),
logo qualquer afirmacao em (4,6) so' vale se a curva em (4,5) estiver saudavel.
"""
import json, os, sys, time, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sat.ramsey_sat import encode
from pysat.solvers import Cadical195

def _solve(n, r, b, symbreak):
    t0 = time.time()
    pool, var, clauses, units = encode(n, r, b, fix_vertex0=False)
    # Quebra de simetria SONORA: podemos permutar vertices, entao assumir que os
    # vizinhos vermelhos do vertice 0 sao exatamente 1..d. Enumerar d.
    solvers = []
    extra = list(units)
    if symbreak is not None:
        d = symbreak
        for j in range(1, n):
            extra.append([var[(0, j)] if j <= d else -var[(0, j)]])
    enc = time.time() - t0
    solver = Cadical195(bootstrap_with=clauses)
    for u in extra:
        solver.add_clause(u)
    t1 = time.time()
    sat = solver.solve()
    el = time.time() - t1
    solver.delete()
    return {"n": n, "r": r, "b": b, "d": symbreak, "vars": len(var),
            "clauses": len(clauses) + len(extra),
            "encode_seconds": round(enc, 1), "solve_seconds": round(el, 1),
            "status": "SAT" if sat else "UNSAT",
            "total_seconds": round(time.time() - t0, 1)}

def run(n, r, b, limit, symbreak=None):
    with mp.Pool(1) as p:
        res = p.apply_async(_solve, (n, r, b, symbreak))
        try:
            return res.get(timeout=limit)
        except mp.TimeoutError:
            p.terminate(); p.join()
            return {"n": n, "r": r, "b": b, "d": symbreak, "status": "LIMITE",
                    "solve_seconds": limit, "note": f"cortado em {limit}s"}

if __name__ == "__main__":
    limit = int(os.environ.get("LIMIT_S", "60"))
    out = "results/probe_sat_curve.jsonl"
    os.makedirs("results", exist_ok=True)
    with open(out, "w") as fh:
        # 1) curva sem quebra de simetria, controle (4,5)
        for n in (20, 21, 22, 23, 24, 25):
            print(f"# (4,5) n={n} sem symbreak", flush=True)
            r = run(n, 4, 5, limit); r["tag"] = "curva_4_5_sem_sym"
            print(json.dumps(r), flush=True); fh.write(json.dumps(r)+"\n"); fh.flush()
        # 2) n=25 UNSAT com quebra de simetria (d = grau vermelho do vertice 0)
        for d in (8, 10, 12, 14, 16):
            print(f"# (4,5) n=25 UNSAT com symbreak d={d}", flush=True)
            r = run(n=25, r=4, b=5, limit=limit, symbreak=d); r["tag"] = "n25_symbreak"
            print(json.dumps(r), flush=True); fh.write(json.dumps(r)+"\n"); fh.flush()
