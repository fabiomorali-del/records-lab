"""NO-THREE-IN-LINE via SAT -- procedimento COMPLETO (o que Heule usou).

POR QUE ESTE ARQUIVO EXISTE (e por que o recozimento falhou):
  `no3_perm.py` (par de permutacoes + transposicoes) empaca em 2 triplas para
  n=12 e 4-6 para n=15, independente de orcamento. Isso e' assinatura de
  HEURISTICA COM HORIZONTE, nao de orcamento curto.

  A licao da trilha de googologia (BB(n) nao-computavel) aplicada ao contrario:
  n=75 e' FINITO, logo "existe configuracao de 150 pontos?" e' DECIDIVEL. Um
  procedimento completo nao tem o platô de um heuristico. E' o que Heule fez
  para n=65..76 (MathWorld 2026-12-11: "Heule's solutions were found using a
  Boolean satisfiability solver").

  Nao ha' aqui nada de exotico: a escolha e' entre BUSCA (com horizonte) e
  DECISAO (sem horizonte). Para alvo fixo e finito, decisao domina.

ENCODING:
  var x[i,j] = 1 se ponto (i,j) selecionado. n^2 variaveis.
  (a) at-most-2 por RETA RICA (retas com >=3 pontos da grade)
  (b) at-most-2 por linha e por coluna  (implica total <= 2n)
  (c) at-least-2n total  => com (b), exatamente 2 por linha e por coluna
  (d) quebra de simetria opcional (rot4): reduz o espaco por ~4-8x

CONTROLE (regra 4): tem de dar SAT para n onde 2n existe (10,12,15,20,30) e
o witness tem de passar no verificador independente. Sem isso nada no alvo vale.
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_ricas(n):
    """Retas da grade [n]^2 com >=3 pontos. Cada uma e' lista de (i,j)."""
    vistos = {}
    for i1 in range(n):
        for j1 in range(n):
            for i2 in range(i1, n):
                for j2 in range(n):
                    if (i1, j1) >= (i2, j2):
                        continue
                    di, dj = i2 - i1, j2 - j1
                    g = np.gcd(abs(di), abs(dj))
                    di //= g
                    dj //= g
                    if di < 0 or (di == 0 and dj < 0):
                        di, dj = -di, -dj
                    # anda para tras ate' sair da grade
                    a, b = i1, j1
                    while 0 <= a - di < n and 0 <= b - dj < n:
                        a -= di
                        b -= dj
                    # anda para frente coletando
                    pts = []
                    c, d = a, b
                    while 0 <= c < n and 0 <= d < n:
                        pts.append((c, d))
                        c += di
                        d += dj
                    if len(pts) >= 3:
                        vistos[tuple(pts)] = True
    return [list(k) for k in vistos]


def retas_rapido(n):
    """Versao O(n^2 * dirs): enumera direcoes primitivas e desloca."""
    out = {}
    for di in range(0, n):
        for dj in range(1, n):
            if di == 0 and dj == 0:
                continue
            if np.gcd(di, dj) != 1:
                continue
            # pontos de partida: borda esquerda (j=0) e borda de cima (i=0)
            starts = [(i, 0) for i in range(n)] + [(0, j) for j in range(1, n)]
            for (si, sj) in starts:
                pts = []
                c, d = si, sj
                while 0 <= c < n and 0 <= d < n:
                    pts.append((c, d))
                    c += di
                    d += dj
                if len(pts) >= 3:
                    out[tuple(pts)] = True
            # direcao (di, -dj) para cobrir inclinacao negativa
            if di > 0:
                for (si, sj) in [(i, 0) for i in range(n)] + \
                                [(n - 1, j) for j in range(1, n)]:
                    pts = []
                    c, d = si, sj
                    while 0 <= c < n and 0 <= d < n:
                        pts.append((c, d))
                        c += di
                        d -= dj
                    if len(pts) >= 3:
                        out[tuple(pts)] = True
    # retas horizontais e verticais
    for i in range(n):
        out[tuple((i, j) for j in range(n))] = True
    for j in range(n):
        out[tuple((i, j) for i in range(n))] = True
    return [list(k) for k in out]


def monta(n, rot4=False, verbose=False):
    """Formula CNF: existe conjunto de 2n pontos sem 3 colineares?"""
    pool = IDPool()
    def X(i, j):
        return pool.id(("x", i, j))
    clausulas = []
    retas = retas_rapido(n)
    if verbose:
        print("    retas ricas: %d" % len(retas), flush=True)
    # (a) at-most-2 por reta rica
    for L in retas:
        lits = [X(i, j) for (i, j) in L]
        cnf = CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                             encoding=EncType.seqcounter)
        clausulas.extend(cnf.clauses)
    # (b) at-most-2 por linha e coluna (ja' coberto por (a) para n>=3, mas
    #     explicito acelera o solver)
    for i in range(n):
        lits = [X(i, j) for j in range(n)]
        clausulas.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                        encoding=EncType.seqcounter).clauses)
    for j in range(n):
        lits = [X(i, j) for i in range(n)]
        clausulas.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                        encoding=EncType.seqcounter).clauses)
    # (c) at-least-2n total
    todos = [X(i, j) for i in range(n) for j in range(n)]
    clausulas.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                                     encoding=EncType.seqcounter).clauses)
    # (d) quebra de simetria rot4: x[i][j] == x[j][n-1-i] (rotacao 90)
    if rot4:
        for i in range(n):
            for j in range(n):
                a, b = X(i, j), X(j, n - 1 - i)
                clausulas.append([-a, b])
                clausulas.append([a, -b])
    return pool, clausulas


def resolve(n, rot4=False, timeout=300, verbose=True):
    t0 = time.time()
    pool, cls = monta(n, rot4=rot4, verbose=verbose)
    if verbose:
        print("    CNF: %d clausulas, %d vars" % (len(cls), pool.top),
              flush=True)
    solver = Cadical195(bootstrap_with=cls)
    ok = solver.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if not ok:
        solver.delete()
        return None, dt
    modelo = solver.get_model()
    solver.delete()
    positivos = set(v for v in modelo if v > 0)
    pts = []
    for i in range(n):
        for j in range(n):
            if pool.id(("x", i, j)) in positivos:
                pts.append((i, j))
    return pts, dt


if __name__ == "__main__":
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    print("=" * 78)
    print("SAT (procedimento COMPLETO) -- CONTROLE antes do alvo (regra 4)")
    print("=" * 78)
    for n in (10, 12, 15, 20, 30):
        for rot4 in (False, True):
            pts, dt = resolve(n, rot4=rot4, timeout=120, verbose=False)
            if pts is None:
                print("  n=%2d rot4=%-5s UNSAT/timeout %.1fs" % (n, rot4, dt),
                      flush=True)
                continue
            ok, conds = verifica(pts, n)
            print("  n=%2d rot4=%-5s SAT %d pontos verificador=%s %.1fs"
                  % (n, rot4, len(pts), "VALIDO" if ok else "INVALIDO", dt),
                  flush=True)
            if not ok:
                for c in conds:
                    if not c[1]:
                        print("      FALHA: %s (%s)" % (c[0], c[2]))
            break
