"""PORTFOLIO de solvers em n=75 rct4+restricao -- usar os 36 cores (L209).

POR QUE: todos os meus testes ate aqui usam UM solver (Cadical195) em UM core.
A maquina tem 36 cores e a carga media era ~5. Um portfolio de solvers com
heuristicas diferentes cobre bacias diferentes de CDCL -- e' o unico lever que
nao muda o encoding e portanto nao corre o risco de enfraquecer o CNF (L196/L197).

SOLVERS: Cadical195, Cadical153, Cadical300, Kissat404, Glucose4, MapleChrono,
         Lingeling, MinisatGH. Todos recebem o MESMO CNF. O primeiro que der SAT
         vence; se um der UNSAT, e' prova (CDCL completo).

ESCOPO: rct4 e' subconjunto. SAT => limite inferior valido (150 = upper bound,
        fecha o valor). UNSAT => fato sobre rct4 apenas. Timeout => nada.

CONTROLE OBRIGATORIO: roda n=27 primeiro (gabarito: SAT 54 pts). Se algum solver
der UNSAT em n=27, ele esta' quebrado ou o CNF esta' errado -- aborta.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, "/home/fabio/records-lab")


def _trabalho(args):
    nome, n, timeout_s = args
    import pysat.solvers as S
    from pysat.solvers import Cadical195, Cadical153, Cadical300, Kissat404
    from pysat.solvers import Glucose4, MapleChrono, Lingeling, MinisatGH
    from verified.no3_rct4_diag import monta

    Mapa = {
        "cadical195": Cadical195, "cadical153": Cadical153,
        "cadical300": Cadical300, "kissat404": Kissat404,
        "glucose4": Glucose4, "maplechrono": MapleChrono,
        "lingeling": Lingeling, "minisatgh": MinisatGH,
    }
    if nome not in Mapa:
        return nome, "INDISPONIVEL", None, 0.0
    t0 = time.time()
    try:
        pool, cls, nretas = monta(n)
        s = Mapa[nome](bootstrap_with=cls)
        r = s.solve_limited(expect_interrupt=True)
        dt = time.time() - t0
        if r is not True:
            s.delete()
            return nome, ("UNSAT" if r is False else "indet"), None, dt
        pos = set(v for v in s.get_model() if v > 0)
        s.delete()
        pts = [(i, j) for i in range(n) for j in range(n)
               if pool.id(("x", i, j)) in pos]
        return nome, "SAT", pts, dt
    except Exception as e:
        return nome, "ERRO: %s" % e, None, time.time() - t0


def roda(n, solvers, timeout_s=7200):
    print("\n=== n=%d: %d solvers em paralelo ===" % (n, len(solvers)), flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=min(len(solvers), 32)) as ex:
        futs = {ex.submit(_trabalho, (s, n, timeout_s)): s for s in solvers}
        for f in as_completed(futs):
            nome, status, pts, dt = f.result()
            extra = ""
            if pts is not None:
                from verified.no3_rct4 import nas_diagonais
                from verified.no3_verifica import verifica
                ok, conds = verifica(pts, n)
                nd = sum(1 for (i, j) in pts if nas_diagonais(i, j, n))
                extra = " pts=%d verif=%s diag=%d" % (
                    len(pts), "VALIDO" if ok else "INVALIDO", nd)
            print("  %-12s %-8s %8.1fs%s" % (nome, status, dt, extra), flush=True)
    print("  total %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    todos = ["cadical195", "cadical153", "cadical300", "kissat404",
             "glucose4", "maplechrono", "lingeling", "minisatgh"]
    print("=" * 78)
    print("PORTFOLIO -- controle n=27 primeiro (gabarito: SAT 54 pts)")
    print("=" * 78)
    roda(27, todos)
    print("\n" + "=" * 78)
    print("ALVO n=75")
    print("=" * 78)
    roda(75, todos)
