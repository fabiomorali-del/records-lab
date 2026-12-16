"""QUAL CLASSE DE SIMETRIA ADMITE 2n EM n IMPAR? Teste por SAT (completo).

MOTIVO: rot4 e' impossivel para n impar (L194, aritmetica de orbita). Mas o
alvo n=75 e' impar. Entao preciso de uma classe que FUNCIONE em impar e que
exista. Em vez de adivinhar, meco: para n impar conhecido (11, 13, 15), em qual
classe ha' solucao com 2n pontos?

CLASSES (todas preservam a proibicao de 3 colineares):
  rot2 : rotacao de 180. Orbitas de tamanho 2 (e centro fixo se n impar).
         |S| = 2k + [n impar] -> 2n serve quando n e' impar (2n = 2(n-1)+2.
         Espera: centro fixo conta 1; 2n pontos = 1 + 2k.
  diag : reflexao na diagonal principal. Pontos da diagonal sao fixos (n deles).
         |S| = 2k + d onde d = pontos na diagonal, 0<=d<=2.
  hori : reflexao horizontal (x -> n-1-x). Fixos: linha do meio se n impar.
  vert : idem vertical (y -> n-1-y).
  rct4 : rot4 fora das diagonais -- minha implementacao deu UNSAT errado (L194),
         entao NAO uso aqui. Se aparecer UNSAT em n com 2n conhecido, e' bug meu.

METODO: para cada classe, adiciona as restricoes de simetria ao CNF e resolve.
Se SAT, o witness e' verificado por DOIS verificadores independentes. Se UNSAT
em n onde 2n e' conhecido, marco como BUG (nao como resultado).
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195


def retas_ricas(n):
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


def mapa_sim(n, classe):
    """Mapa ponto -> imagem, so' onde a restricao x[p]==x[mapa[p]] vale."""
    m = {}
    for i in range(n):
        for j in range(n):
            if classe == "rot2":
                q = (n - 1 - i, n - 1 - j)
            elif classe == "diag":
                q = (j, i)
            elif classe == "hori":
                q = (n - 1 - i, j)
            elif classe == "vert":
                q = (i, n - 1 - j)
            else:
                raise ValueError(classe)
            if q != (i, j):
                m[(i, j)] = q
    return m


def monta(n, classe=None):
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    retas = retas_ricas(n)
    for L in retas:
        cls.extend(CardEnc.atmost(lits=[X(i, j) for (i, j) in L], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    todos = [X(i, j) for i in range(n) for j in range(n)]
    cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                               encoding=EncType.seqcounter).clauses)
    npares = 0
    if classe:
        m = mapa_sim(n, classe)
        vistos = set()
        for p, q in m.items():
            if p in vistos or q in vistos:
                continue
            vistos.add(p)
            vistos.add(q)
            a, b = X(*p), X(*q)
            cls.append([-a, b])
            cls.append([a, -b])
            npares += 1
    return pool, cls, len(retas), npares


def resolve(n, classe=None):
    t0 = time.time()
    pool, cls, nr, npares = monta(n, classe)
    s = Cadical195(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return None, dt, r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = [(i, j) for i in range(n) for j in range(n) if X_id(pool, i, j) in pos]
    return pts, dt, r


def X_id(pool, i, j):
    return pool.id(("x", i, j))


if __name__ == "__main__":
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    print("=" * 78)
    print("QUAL CLASSE ADMITE 2n EM n IMPAR? (n=11,13,15 conhecidos)")
    print("=" * 78)
    classes = [None, "rot2", "diag", "hori", "vert"]
    print("\n  %-5s %-5s %8s %10s %s" % ("n", "classe", "status", "tempo", "verificador"))
    for n in (11, 13):
        for c in classes:
            pts, dt, r = resolve(n, c)
            if pts is None:
                st = "UNSAT" if r is False else "indet"
                print("  %-5d %-5s %8s %9.1fs" % (n, str(c), st, dt), flush=True)
            else:
                ok, _ = verifica(pts, n)
                print("  %-5d %-5s %8s %9.1fs %s (%d pts)"
                      % (n, str(c), "SAT", dt, "VALIDO" if ok else "INVALIDO",
                         len(pts)), flush=True)
