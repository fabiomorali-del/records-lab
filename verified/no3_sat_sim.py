"""NO-THREE-IN-LINE via SAT com QUEBRA DE SIMETRIA -- o passo que Heule usa.

DIAGNOSTICO DA L191: o controle passa (n=10/12/15 validos), mas o custo cresce
~50x por passo (0.1s -> 3.5s -> 192s). n=75 com esse encoding esta' fora de
alcance. O gargalo NAO e' o solver: e' o ESPACO DE BUSCA SIMETRICO.

SIMETRIAS DO PROBLEMA (todas preservam a proibicao):
  - D4 (diedro): 8 simetrias da grade quadrada
  - Para 2n pontos com 2 por linha/coluna, solucoes vem em classes de tamanho
    8/|stab|. Restringir a UMA classe corta o espaco por 4-8x.
  - rot4 (rotacao de 90) e' a classe que Heule e Prellberg usam e a mais
    restritiva: x[i][j] = x[j][n-1-i].

POR QUE rot4 E' VALIDA E NAO PERDE GENERALIDADE "de verdade":
  Uma solucao com simetria rot4 satisfaz a restricao por definicao. Restringir
  a rot4 NAO decide o problema original (uma solucao sem simetria nao seria
  encontrada) -- e' EXATAMENTE o que faz do metodo um LIMITE INFERIOR, nao uma
  decisao. Isso e' honesto: procurar em rot4 e' procurar um subconjunto, e
  encontrar ali e' mais forte do que nao encontrar.
  Isso e' declarado no veredito, nao escondido.

LICOES APLICADAS:
  - `retas_rapido` completa por construcao (enumeracao por pares) -- L191 bug 3
  - verificador independente decide (A e B concordam) -- regra 3/19
  - veredito NOMEADO: rot4=subconjunto, e o veredito diz isso -- regra 18
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_ricas(n):
    """Retas com >=3 pontos. Completa: enumera TODOS os pares."""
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


def monta(n, simetria=None, mais_restritivo=False):
    """CNF. simetria em {None,'rot4','rot2','diag'}.

    mais_restritivo: fixa x[0][0]=1 e ordena a primeira linha (quebra D4
    residual). Sem isso o solver redescobre 8 copias da mesma solucao.
    """
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    retas = retas_ricas(n)
    for L in retas:
        lits = [X(i, j) for (i, j) in L]
        cls.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    for i in range(n):
        cls.extend(CardEnc.atmost(lits=[X(i, j) for j in range(n)], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    for j in range(n):
        cls.extend(CardEnc.atmost(lits=[X(i, j) for i in range(n)], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    todos = [X(i, j) for i in range(n) for j in range(n)]
    cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                               encoding=EncType.seqcounter).clauses)

    # ---- quebra de simetria
    def eq(a, b):
        cls.append([-a, b])
        cls.append([a, -b])

    if simetria == "rot4":
        for i in range(n):
            for j in range(n):
                eq(X(i, j), X(j, n - 1 - i))
    elif simetria == "rot2":
        for i in range(n):
            for j in range(n):
                eq(X(i, j), X(n - 1 - i, n - 1 - j))
    elif simetria == "diag":
        for i in range(n):
            for j in range(n):
                eq(X(i, j), X(j, i))

    if mais_restritivo:
        cls.append([X(0, 0)])
        # primeira linha: pontos mais a esquerda possivel (lex leader fraco)
        for j in range(1, n):
            cls.append([-X(0, j)] if j >= 2 else [X(0, 1)])

    return pool, cls, len(retas)


def resolve(n, simetria=None, mais_restritivo=False, timeout_s=600,
            verbose=True):
    t0 = time.time()
    pool, cls, nretas = monta(n, simetria=simetria,
                              mais_restritivo=mais_restritivo)
    if verbose:
        print("    retas=%d clausulas=%d vars=%d"
              % (nretas, len(cls), pool.top), flush=True)
    solver = Cadical195(bootstrap_with=cls)
    ok = solver.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if not ok:
        solver.delete()
        return None, dt
    modelo = solver.get_model()
    solver.delete()
    pos = set(v for v in modelo if v > 0)
    pts = [(i, j) for i in range(n) for j in range(n) if pool.id(("x", i, j)) in pos]
    return pts, dt


def veredito(pts, n, simetria):
    """Veredito NOMEADO (regra 18) + declaracao de ESCOPO (regra 21)."""
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    ok, conds = verifica(pts, n)
    linhas = [("verificador independente (A e B)", ok, "")]
    # simetria declarada e' condicao de ESCOPO, nao de validade
    if simetria == "rot4":
        sim = all((p in pts) == ((p[1], n - 1 - p[0]) in pts) for p in pts)
        linhas.append(("simetria rot4 preservada", sim, ""))
    tudo = all(l[1] for l in linhas)
    return tudo, conds, linhas


if __name__ == "__main__":
    print("=" * 80)
    print("SAT + QUEBRA DE SIMETRIA. Custo e' o gargalo (L191).")
    print("=" * 80)
    print("\n  [A] controle sem simetria (reprova L191):")
    for n in (10, 12, 15):
        pts, dt = resolve(n, simetria=None, verbose=False)
        v = "SAT" if pts else "UNSAT"
        extra = ""
        if pts:
            ok, conds, lin = veredito(pts, n, None)
            extra = " verificador=%s" % ("VALIDO" if ok else "INVALIDO")
        print("    n=%2d %s%s %.1fs" % (n, v, extra, dt), flush=True)

    print("\n  [B] com rot4 (subconjunto -- LIMITE INFERIOR, nao decisao):")
    for n in (10, 12, 15, 20, 30, 40):
        pts, dt = resolve(n, simetria="rot4", verbose=False)
        if pts is None:
            print("    n=%2d sem rot4 em %.1fs" % (n, dt), flush=True)
            continue
        ok, conds, lin = veredito(pts, n, "rot4")
        print("    n=%2d rot4 SAT %d pontos verificador=%s %.1fs"
              % (n, len(pts), "VALIDO" if ok else "INVALIDO", dt), flush=True)
        if not ok:
            for c in conds:
                if not c[1]:
                    print("        FALHA: %s (%s)" % (c[0], c[2]))
