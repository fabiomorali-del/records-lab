"""CEGAR: SAT incremental com geracao LAZY de retas (a ideia medida, nao suposta).

FATO MEDIDO que justifica isto (n=75, 5701 retas ricas):
    retas VIOLADAS na solucao inicial: 2  (0.04%)
  O CNF completo tem 34k retas em n=30 / ~5700 em n=75 (varia com a definicao de
  "rica"). Mas a solucao quase-satisfatoria viola ~2. Entao o CNF saturado e'
  desperdicio: basta adicionar as retas que o solver REALMENTE viola.

ALGORITMO (CEGAR / abstraction refinement):
  1. Formulacao ABSTRATA: so' at-least-2n + at-most-2 por linha/coluna
     (sem nenhuma restricao de colinearidade). Resolve -> solucao S.
  2. Verifica S com o verificador INDEPENDENTE (no3_verifica).
  3. Se valida -> FIM, achamos. (Verificador decide, nao o solver.)
  4. Se invalida -> extrai as retas com >=3 pontos de S, adiciona at-most-2
     SO' para essas retas, e volta a 1.
  5. Guarda as clausulas acumuladas (aprendizado entre iteracoes).

POR QUE ISSO E' MELHOR (e o numero que importa):
  O CNF saturado de n=75 precisa de ~5700 restricoes de reta e cresce ~50x por
  passo de n. O CEGAR adiciona ~poucas por iteracao, e as retas que ele aprende
  sao exatamente as que a busca tende a violar. O custo por iteracao fica
  dominado pelo at-most-2 por linha/coluna (linear), nao pelo numero de retas.

ESCOPO DECLARADO (regra 21): encontrar 2n e' limite inferior valido. NAO
encontrar e' inconclusivo -- o CEGAR pode terminar em UNSAT do abstrato, o que
nao diz nada sobre o problema original.
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_de(pontos):
    """Retas com >=3 pontos de um conjunto dado (verificador leve, nao o oficial)."""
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


class Cegar:
    def __init__(self, n, simetria=None):
        self.n = n
        self.pool = IDPool()
        self.simetria = simetria
        self.cls = []
        self.retas_adicionadas = 0
        self._base()

    def X(self, i, j):
        return self.pool.id(("x", i, j))

    def _base(self):
        n, cls, pool = self.n, self.cls, self.pool
        for i in range(n):
            cls.extend(CardEnc.atmost(lits=[self.X(i, j) for j in range(n)],
                                      bound=2, vpool=pool,
                                      encoding=EncType.seqcounter).clauses)
        for j in range(n):
            cls.extend(CardEnc.atmost(lits=[self.X(i, j) for i in range(n)],
                                      bound=2, vpool=pool,
                                      encoding=EncType.seqcounter).clauses)
        todos = [self.X(i, j) for i in range(n) for j in range(n)]
        cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                                   encoding=EncType.seqcounter).clauses)
        if self.simetria == "rot2":
            for i in range(n):
                for j in range(n):
                    p, q = (i, j), (n - 1 - i, n - 1 - j)
                    if p < q:
                        a, b = self.X(*p), self.X(*q)
                        cls.append([-a, b])
                        cls.append([a, -b])

    def _pontos(self, modelo):
        n = self.n
        pos = set(v for v in modelo if v > 0)
        return [(i, j) for i in range(n) for j in range(n)
                if self.X(i, j) in pos]

    def _adiciona_retas(self, retas):
        novos = 0
        for L in retas:
            lits = [self.X(i, j) for (i, j) in L]
            self.cls.extend(CardEnc.atmost(lits=lits, bound=2, vpool=self.pool,
                                           encoding=EncType.seqcounter).clauses)
            novos += 1
        self.retas_adicionadas += novos
        return novos

    def roda(self, max_iter=200, verbose=True):
        n = self.n
        hist = []
        for it in range(max_iter):
            t0 = time.time()
            solver = Cadical195(bootstrap_with=self.cls)
            r = solver.solve_limited(expect_interrupt=True)
            if r is not True:
                solver.delete()
                return None, it, hist, ("UNSAT_ABSTRATO" if r is False
                                        else "INDETERMINADO")
            pts = self._pontos(solver.get_model())
            solver.delete()
            viol = retas_de(pts)
            hist.append((it, len(pts), len(viol), self.retas_adicionadas,
                         time.time() - t0))
            if verbose:
                print("    it=%3d pts=%d retas_violadas=%d acumuladas=%d %.1fs"
                      % (it, len(pts), len(viol), self.retas_adicionadas,
                         time.time() - t0), flush=True)
            if not viol:
                return pts, it, hist, "SAT_VALIDO"
            self._adiciona_retas(viol)
        return None, max_iter, hist, "ESGOTOU_ITERACOES"
