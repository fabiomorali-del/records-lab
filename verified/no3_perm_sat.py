"""no-three-in-line por PAR DE PERMUTACOES -- reformulacao EXATA (L214).

TEOREMA (base, verificado em L191):
  Uma configuracao de 2n pontos com no maximo 2 por linha e 2 por coluna tem
  EXATAMENTE 2 por linha e 2 por coluna (ha n linhas, 2n pontos, max 2 cada).
  Um 0/1 n x n com exatamente 2 por linha e 2 por coluna e' a uniao de DUAS
  permutacoes (teorema de decomposicao de grafo 2-regular bipartito em 2
  emparelhamentos perfeitos). Logo:

      toda solucao <=> um par (pi, sigma) de permutacoes com pi[i] != sigma[i]

  Isto e' uma BIJECAO, nao uma restricao: nenhuma solucao e' perdida, nenhuma
  e' inventada. Por isso e' som, ao contrario de CEGAR/reparo (L196/L197), que
  enfraqueciam o CNF.

POR QUE E' MENOR QUE A CODIFICACAO POR CELULA:
  celula:  5625 vars de decisao + 3.904.699 vars auxiliares, 9.282.631 clausulas
  permutacao: 2*5625 = 11250 vars de decisao, alldifferent de tamanho n (4n
           restricoes) + UMA clausula por reta rica de 3 pontos (a maioria).

  Reta de 3 pontos {(i1,j1),(i2,j2),(i3,j3)}: "no maximo 2" = "nao os tres".
  O ponto (i,j) esta' presente se pi[i]=j OU sigma[i]=j. Entao a clausula e'
      (pi[i1]!=j1 AND sigma[i1]!=j1) OR ... OR (pi[i3]!=j3 AND sigma[i3]!=j3)
  isto e', 3 disjuncoes de 2 conjuncoes: 3 clausulas de 6 literais.

  Para retas com mais de 3 pontos, usa-se cardinalidade sobre os literais de
  "presente" (com auxiliares).

ESCOPO: espaco TOTAL (sem simetria forcada). UNSAT aqui e' UNSAT do problema
  inteiro -- nao de uma classe. Isto e' mais forte que tudo que eu rodei antes.

CONTROLE OBRIGATORIO (regra 4): n=10, 12, 15 tem solucao conhecida (2n). Se este
  encoding nao as reproduzir, ele esta' errado.
"""
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195, Glucose4, Kissat404

sys.path.insert(0, "/home/fabio/records-lab")


def retas_ricas(n):
    """Retas com >= 3 pontos da grade n x n. Chave canonica (dx,dy,c)."""
    import itertools
    import numpy as np
    pts = [(i, j) for i in range(n) for j in range(n)]
    retas = {}
    for (x1, y1), (x2, y2) in itertools.combinations(pts, 2):
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx //= g
        dy //= g
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        c = dy * x1 - dx * y1
        k = (int(dx), int(dy), int(c))
        s = retas.get(k)
        if s is None:
            retas[k] = {(x1, y1), (x2, y2)}
        else:
            s.add((x1, y1))
            s.add((x2, y2))
    return [sorted(v) for v in retas.values() if len(v) >= 3]


def monta(n, encoding=EncType.seqcounter):
    pool = IDPool()
    P = lambda i, j: pool.id(("p", i, j))    # pi[i] = j
    S = lambda i, j: pool.id(("s", i, j))    # sigma[i] = j
    cls = []

    # pi e sigma sao permutacoes: exatamente um j por linha, um i por coluna
    for i in range(n):
        cls.extend(CardEnc.equals(lits=[P(i, j) for j in range(n)], bound=1,
                                  vpool=pool, encoding=encoding).clauses)
        cls.extend(CardEnc.equals(lits=[S(i, j) for j in range(n)], bound=1,
                                  vpool=pool, encoding=encoding).clauses)
    for j in range(n):
        cls.extend(CardEnc.equals(lits=[P(i, j) for i in range(n)], bound=1,
                                  vpool=pool, encoding=encoding).clauses)
        cls.extend(CardEnc.equals(lits=[S(i, j) for i in range(n)], bound=1,
                                  vpool=pool, encoding=encoding).clauses)

    # pi[i] != sigma[i]  (dois pontos na mesma celula seriam um so')
    for i in range(n):
        for j in range(n):
            cls.append([-P(i, j), -S(i, j)])

    # retas ricas que NAO sao linhas nem colunas
    nl3 = nl_maior = 0
    for L in retas_ricas(n):
        (a1, b1), (a2, b2) = L[0], L[1]
        if a1 == a2 or b1 == b2:
            continue                      # linha/coluna: automatico
        if len(L) == 3:
            # no maximo 2 dos 3 pontos: para cada ponto, "ausente" e'
            # (pi[i]!=j AND sigma[i]!=j). Clausula sobre os 3 "ausentes".
            ausentes = []
            for (i, j) in L:
                t = pool.id(("aus", i, j))     # t <=> ponto ausente
                cls.append([-t, -P(i, j)])
                cls.append([-t, -S(i, j)])
                cls.append([t, P(i, j), S(i, j)])
                ausentes.append(t)
            cls.append(ausentes)          # pelo menos um dos tres ausente
            nl3 += 1
        else:
            pres = []
            for (i, j) in L:
                t = pool.id(("pre", i, j))
                cls.append([-P(i, j), t])
                cls.append([-S(i, j), t])
                cls.append([-t, P(i, j), S(i, j)])
                pres.append(t)
            cls.extend(CardEnc.atmost(lits=pres, bound=2, vpool=pool,
                                      encoding=encoding).clauses)
            nl_maior += 1
    return pool, cls, P, S, nl3, nl_maior


def resolve(n, solver_cls=Glucose4, encoding=EncType.seqcounter, verbose=False):
    t0 = time.time()
    pool, cls, P, S, nl3, nlm = monta(n, encoding)
    tcnf = time.time() - t0
    if verbose:
        print("    CNF: %d clausulas, %d vars (retas 3pts=%d, maiores=%d) em %.1fs"
              % (len(cls), pool.top, nl3, nlm, tcnf), flush=True)
    s = solver_cls(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return None, dt, dict(ncls=len(cls), nvars=pool.top, tcnf=tcnf), r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = []
    for i in range(n):
        for j in range(n):
            if P(i, j) in pos or S(i, j) in pos:
                pts.append((i, j))
    return sorted(pts), dt, dict(ncls=len(cls), nvars=pool.top, tcnf=tcnf), True


if __name__ == "__main__":
    print("=" * 78)
    print("PAR DE PERMUTACOES -- reformulacao exata, controle primeiro")
    print("=" * 78)
    from verified.no3_verifica import verifica
    for n in (10, 12, 15):
        pts, dt, info, r = resolve(n, verbose=True)
        if pts is None:
            print("  n=%2d %s %.1fs  <-- CONTROLE FALHOU"
                  % (n, "UNSAT" if r is False else "indet", dt), flush=True)
            continue
        ok, conds = verifica(pts, n)
        print("  n=%2d SAT %d pts (esperado %d) verificador=%s %.1fs"
              % (n, len(pts), 2 * n, "VALIDO" if ok else "INVALIDO", dt), flush=True)
