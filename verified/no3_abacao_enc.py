"""ABLACAO 2x2 do encoding hibrido (L217). Isolei o que eu misturei.

ERRO QUE ESTE ARQUIVO CORRIGE: no `no3_hibrido.py` eu mudei TRES coisas ao mesmo
tempo em relacao ao baseline `no3_sat.py`:
  (1) at-most-2 por reta: seqcounter -> pairwise para k<=6
  (2) restricao global: at-least-2n sobre 5625 vars -> at-least-2 por linha
  (3) solver: Cadical195 -> Glucose4
Resultado: n=12 foi 43.6 s contra 3.7 s do baseline. **Nao sei qual das tres
causou.** Atribuir a melhora/piora sem isolar e' exatamente o erro que a regra 12
proibe.

DESENHO FATORIAL 2x2, solver FIXO (Glucose4), n=12 e n=15:
  A: pairwise(k<=6) + at-least-2-por-linha
  B: seqcounter     + at-least-2-por-linha
  C: pairwise(k<=6) + at-least-2n global
  D: seqcounter     + at-least-2n global        <- baseline de fato
Comparar A vs B isola (1). A vs C isola (2). D e' o controle absoluto.

CONTROLE: todos tem de dar SAT com 2n pontos VALIDOS. Se algum der UNSAT, o
encoding esta' errado (a equivalencia "total=2n <=> toda linha>=2" so' vale
porque at-most-2 por linha ja' esta' no CNF).
"""
import itertools
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Glucose4

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_hibrido import retas_ricas


def monta(n, pairwise, global_card, limite=6):
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    for L in retas_ricas(n):
        lits = [X(i, j) for (i, j) in L]
        if pairwise and len(L) <= limite:
            for tri in itertools.combinations(lits, 3):
                cls.append([-a for a in tri])
        else:
            cls.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                      encoding=EncType.seqcounter).clauses)
    if global_card:
        todos = [X(i, j) for i in range(n) for j in range(n)]
        cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                                   encoding=EncType.seqcounter).clauses)
    else:
        for i in range(n):
            lits = [X(i, j) for j in range(n)]
            cls.extend(CardEnc.atleast(lits=lits, bound=2, vpool=pool,
                                       encoding=EncType.seqcounter).clauses)
    return pool, cls


def roda(n, pairwise, global_card, rotulo):
    t0 = time.time()
    pool, cls = monta(n, pairwise, global_card)
    tcnf = time.time() - t0
    s = Glucose4(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return "%s n=%d %s (CNF %.1fs, %d cl, %d vars)" % (
            rotulo, n, "UNSAT" if r is False else "indet", tcnf,
            len(cls), pool.top)
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    from verified.no3_verifica import verifica
    pts = [(i, j) for i in range(n) for j in range(n)
           if pool.id(("x", i, j)) in pos]
    ok, _ = verifica(pts, n)
    return "%s n=%2d %7.1fs  %d pts  %s  [%7d cl, %6d vars, CNF %.1fs]" % (
        rotulo, n, dt, len(pts), "VALIDO" if ok else "INVALIDO",
        len(cls), pool.top, tcnf)


if __name__ == "__main__":
    print("=" * 78)
    print("ABLACAO 2x2 -- solver FIXO Glucose4. Isola pairwise vs card-global")
    print("=" * 78)
    for n in (12, 15, 20):
        print(roda(n, True, False, "A pairwise+por-linha"), flush=True)
        print(roda(n, False, False, "B seqcnt  +por-linha"), flush=True)
        print(roda(n, True, True, "C pairwise+global   "), flush=True)
        print(roda(n, False, True, "D seqcnt  +global   "), flush=True)
        print("", flush=True)
