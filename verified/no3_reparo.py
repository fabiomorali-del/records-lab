"""REPARO: quase-solucao (recozimento) + SAT incremental nas retas violadas.

MOTIVO (medido, L196): o recozimento chega a **2 triplas** em n=75 e para.
CEGAR do zero foi 100x pior porque partia de solucao aleatoria violando 2 retas
DIFERENTES a cada iteracao. A diferenca aqui e' partir de uma solucao com 2
triplas e FIXAR quase tudo, deixando o SAT mexer so' numa vizinhanca.

DESENHO:
  1. recozimento -> quase-solucao S (2 triplas tipicamente)
  2. identifica as retas violadas V (|V| ~ 2)
  3. SAT com:
       - x[p] = 1 para pontos de S FORA de V  (assumptions: fixos)
       - x[p] = 0 para celulas de V que nao estao em S? NAO -- deixa livre
       - at-most-2 nas retas de V (as unicas que importam)
       - at-most-2 por linha/coluna (mantem a estrutura)
       - at-least-2n
  4. se SAT -> verificador independente decide
  5. se UNSAT -> libera mais pontos (aumenta a vizinhanca) e repete

ESCOPO: encontrar e' limite inferior valido; nao encontrar e' inconclusivo.
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_violadas(pontos):
    retas = {}
    for p, q in itertools.combinations(pontos, 2):
        (x1, y1), (x2, y2) = p, q
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx, dy = int(dx // g), int(dy // g)
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        k = (dx, dy, int(dy * x1 - dx * y1))
        s = retas.get(k)
        if s is None:
            retas[k] = {p, q}
        else:
            s.add(p)
            s.add(q)
    return [sorted(v) for v in retas.values() if len(v) >= 3]


def repara(n, pontos, raio=0, verbose=True, timeout_s=300):
    """SAT com quase tudo fixo. raio = quantas linhas em volta ficam livres."""
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    presentes = set(pontos)
    viol = retas_violadas(pontos)
    # celulas envolvidas nas violacoes
    envol = set()
    for L in viol:
        envol.update(L)
    # vizinhanca livre: linhas das celulas envolvidas +- raio
    linhas_livres = set()
    for (i, j) in envol:
        for d in range(-raio, raio + 1):
            linhas_livres.add(i + d)
    linhas_livres = {x for x in linhas_livres if 0 <= x < n}
    if not linhas_livres:
        linhas_livres = set(i for (i, j) in envol)

    fixos_1 = [p for p in pontos if p[0] not in linhas_livres]
    for (i, j) in fixos_1:
        cls.append([X(i, j)])

    # at-most-2 por linha/coluna so' nas linhas livres (as outras ja estao fixas)
    for i in range(n):
        cls.extend(CardEnc.atmost(lits=[X(i, j) for j in range(n)], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    for j in range(n):
        cls.extend(CardEnc.atmost(lits=[X(i, j) for i in range(n)], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    # at-most-2 SO' nas retas violadas
    for L in viol:
        cls.extend(CardEnc.atmost(lits=[X(i, j) for (i, j) in L], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    # total
    todos = [X(i, j) for i in range(n) for j in range(n)]
    cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                               encoding=EncType.seqcounter).clauses)

    t0 = time.time()
    s = Cadical195(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return None, dt, len(viol), len(linhas_livres), r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = [(i, j) for i in range(n) for j in range(n) if X(i, j) in pos]
    return pts, dt, len(viol), len(linhas_livres), r


if __name__ == "__main__":
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    from verified.no3_hunt import busca
    print("=" * 76)
    print("REPARO: quase-solucao do recozimento + SAT nas retas violadas")
    print("=" * 76)
    for n in (10, 12, 15, 20):
        b, pi, sg = busca(n, sweeps=4000, seed=0)
        pts = [(i, int(pi[i])) for i in range(n)] + \
              [(i, int(sg[i])) for i in range(n)]
        print("\n  n=%2d recozimento score=%d" % (n, b), flush=True)
        achou = False
        for raio in (0, 1, 2, 3):
            r_pts, dt, nviol, nliv, r = repara(n, pts, raio=raio, verbose=False)
            if r_pts is None:
                print("    raio=%d UNSAT/indet (viol=%d, linhas_livres=%d) %.1fs"
                      % (raio, nviol, nliv, dt), flush=True)
                continue
            ok, _ = verifica(r_pts, n)
            print("    raio=%d SAT verif=%s (viol=%d, linhas_livres=%d) %.1fs"
                  % (raio, "VALIDO" if ok else "INVALIDO", nviol, nliv, dt),
                  flush=True)
            if ok:
                achou = True
                break
        if not achou:
            print("    -> reparo NAO fechou n=%d" % n, flush=True)
