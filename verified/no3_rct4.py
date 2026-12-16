"""rct4: a simetria dos impares. rot4 e' IMPOSSIVEL para n=75 (aritmetica).

PROVA DA IMPOSSIBILIDADE DE rot4 EM n IMPAR (isto e' teorema, nao obstaculo):
  Seja S com 2n pontos e simetria rot4 (rotacao de 90 graus). O centro da grade
  e' ponto fixo. As demais orbitas tem tamanho 4. Logo |S| = 1 + 4k.
  Para n impar, 2n e' par mas 2n = 1+4k exigiria 2n ≡ 1 (mod 4).
  n=75 -> 150 ≡ 2 (mod 4) -> IMPOSSIVEL. Idem 65,67,69,71,73.
  Verificado: (2n-1) % 4 == 1 para n=15,65,73,75.

  Isto explica POR QUE Heule usa rct4 nos impares 65,67,69,71,73 e rot4 nos
  pares 70,72,76 (MathWorld 2026-12-11). Nao e' preferencia, e' aritmetica.

rct4 = "rotacao, com EXCECAO nas diagonais longas":
  x[i][j] = x[j][n-1-i]   para todo (i,j) FORA das duas diagonais longas.
  Nas diagonais longas a restricao e' relaxada (senao forca o centro).
  Isso permite |S| = 2n em n impar porque as diagonais podem carregar 2 pontos
  cada sem o ponto fixo central obrigatorio.

ESCOPO DECLARADO (regra 21): procurar em rct4 e' procurar SUBCONJUNTO do espaco.
  - Encontrar 150 pontos em rct4 para n=75 => LIMITE INFERIOR VALIDO (prova
    que 150 e' alcancavel; a igualdade com o upper bound fecha o valor).
  - NAO encontrar NAO prova nada sobre o espaco total.
  O veredito diz isso explicitamente. Nao ha' como vender UNSAT como resultado.
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_ricas(n):
    """Retas com >=3 pontos. Completa por construcao (L191 bug 3 corrigido)."""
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


def nas_diagonais(i, j, n):
    """(i,j) esta' numa das duas diagonais longas da grade?"""
    return (i == j) or (i + j == n - 1)


def monta_rct4(n):
    """CNF com simetria rct4 (rot4 fora das diagonais longas)."""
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

    # ---- rct4: x[i][j] == x[j][n-1-i] APENAS fora das diagonais longas
    pares = 0
    for i in range(n):
        for j in range(n):
            if nas_diagonais(i, j, n):
                continue
            if nas_diagonais(j, n - 1 - i, n):
                continue
            a, b = X(i, j), X(j, n - 1 - i)
            cls.append([-a, b])
            cls.append([a, -b])
            pares += 1
    return pool, cls, len(retas), pares


def resolve_rct4(n, timeout_s=1200, verbose=True):
    t0 = time.time()
    pool, cls, nretas, npares = monta_rct4(n)
    if verbose:
        print("    retas=%d pares_rct4=%d clausulas=%d vars=%d"
              % (nretas, npares, len(cls), pool.top), flush=True)
    solver = Cadical195(bootstrap_with=cls)
    ok = solver.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if not ok:
        solver.delete()
        return None, dt
    modelo = solver.get_model()
    solver.delete()
    pos = set(v for v in modelo if v > 0)
    pts = [(i, j) for i in range(n) for j in range(n)
           if pool.id(("x", i, j)) in pos]
    return pts, dt


def veredito(pts, n):
    """Veredito NOMEADO + ESCOPO (regras 18 e 21)."""
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    ok, conds = verifica(pts, n)
    lin = [("verificador independente A e B", ok, "")]
    # rct4 preservada fora das diagonais?
    s = set(pts)
    sim = all(((i, j) in s) == ((j, n - 1 - i) in s)
              for i in range(n) for j in range(n)
              if not nas_diagonais(i, j, n)
              and not nas_diagonais(j, n - 1 - i, n))
    lin.append(("simetria rct4 (fora das diagonais)", sim, ""))
    lin.append(("ESCOPO: subconjunto rct4, nao espaco total", True,
                "encontrar=limite inferior valido; nao encontrar=inconclusivo"))
    return all(l[1] for l in lin), conds, lin


if __name__ == "__main__":
    print("=" * 80)
    print("rct4 -- a simetria dos impares. rot4 e' IMPOSSIVEL para n=75.")
    print("=" * 80)
    print("\n  [aritmetica] rot4 exige |S| = 1+4k; para n impar 2n ≡ 2 (mod 4):")
    for n in (15, 65, 73, 75):
        print("    n=%2d 2n=%3d (2n-1)%%4=%d -> rot4 %s"
              % (n, 2 * n, (2 * n - 1) % 4,
                 "possivel" if (2 * n - 1) % 4 == 0 else "IMPOSSIVEL"),
              flush=True)

    print("\n  [controle] rct4 deve dar SAT em n impar conhecido (15, 25):")
    for n in (15, 25, 35):
        pts, dt = resolve_rct4(n, verbose=False)
        if pts is None:
            print("    n=%2d rct4 UNSAT/inconclusivo %.1fs" % (n, dt), flush=True)
            continue
        ok, conds, lin = veredito(pts, n)
        print("    n=%2d rct4 SAT %d pontos verificador=%s %.1fs"
              % (n, len(pts), "VALIDO" if ok else "INVALIDO", dt), flush=True)
        if not ok:
            for c in conds:
                if not c[1]:
                    print("        FALHA: %s (%s)" % (c[0], c[2]))
