"""rct4 em n=75 com a restricao estrutural derivada (L200b).

ESTRUTURA DERIVADA (nao suposta):
  Em n impar, rct4 exige que os pontos fora das duas diagonais longas venham em
  orbitas rot4 de tamanho 4. Logo, se |S| = 2n = 150:
      pontos nas diagonais b = 150 mod 4 = 2.
  Como cada diagonal longa e' uma reta rica (at most 2 pontos), b <= 4, logo
  b = 2: **exatamente 2 pontos nas 149 celulas das diagonais**, e 148 pontos
  em **37 orbitas de tamanho 4** fora delas.

  Isso reduz as variaveis de decisao de 5625 celulas para 1369 orbitas + 2
  pontos = 1371 (4.10x). O ganho NAO e' so' de tamanho: a restricao
  `CardEnc.equals(diagonais, 2)` e' informacao que o solver nao deduz da
  simetria sozinha (ela vem da combinacao simetria x cardinalidade).

ESCOPO (regra 21): procurar em rct4 = procurar SUBCONJUNTO do espaco.
  Encontrar 150 pontos => limite inferior valido (e 150 e' o upper bound, entao
  fecha o valor). NAO encontrar => inconclusivo sobre o espaco total.

CONTROLE OBRIGATORIO: n=27 e n=31 (Flammenkamp documenta solucoes rct4 ali).
  Se o encoding com a restricao de diagonais falhar nesses, o encoding esta'
  errado e n=75 nao vale nada (regra 4).
"""
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_rct4 import nas_diagonais, retas_ricas


def monta(n, forca_diag=True):
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    R = retas_ricas(n)
    for L in R:
        cls.extend(CardEnc.atmost(lits=[X(i, j) for (i, j) in L], bound=2,
                                  vpool=pool,
                                  encoding=EncType.seqcounter).clauses)
    todos = [X(i, j) for i in range(n) for j in range(n)]
    cls.extend(CardEnc.atleast(lits=todos, bound=2 * n, vpool=pool,
                               encoding=EncType.seqcounter).clauses)

    # rct4: x[i][j] == x[j][n-1-i] fora das diagonais
    for i in range(n):
        for j in range(n):
            if nas_diagonais(i, j, n) or nas_diagonais(j, n - 1 - i, n):
                continue
            a, b = X(i, j), X(j, n - 1 - i)
            cls.append([-a, b])
            cls.append([a, -b])

    # restricao estrutural derivada: exatamente 2 pontos nas diagonais
    if forca_diag and (2 * n) % 4 == 2:
        diag = [X(i, j) for i in range(n) for j in range(n)
                if nas_diagonais(i, j, n)]
        cls.extend(CardEnc.equals(lits=diag, bound=2, vpool=pool,
                                  encoding=EncType.seqcounter).clauses)

    return pool, cls, len(R)


def resolve(n, forca_diag=True, timeout_s=None):
    t0 = time.time()
    pool, cls, nretas = monta(n, forca_diag)
    tcnf = time.time() - t0
    s = Cadical195(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return None, dt, tcnf, nretas, r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = [(i, j) for i in range(n) for j in range(n) if X_(pool, i, j) in pos]
    return pts, dt, tcnf, nretas, True


def X_(pool, i, j):
    return pool.id(("x", i, j))


def veredito(pts, n):
    from verified.no3_verifica import verifica
    ok, conds = verifica(pts, n)
    s = set(pts)
    sim = all(((i, j) in s) == ((j, n - 1 - i) in s)
              for i in range(n) for j in range(n)
              if not nas_diagonais(i, j, n)
              and not nas_diagonais(j, n - 1 - i, n))
    ndiag = sum(1 for (i, j) in pts if nas_diagonais(i, j, n))
    lin = [
        ("verificador independente", ok, ""),
        ("simetria rct4 fora das diagonais", sim, ""),
        ("pontos nas diagonais == 2", ndiag == 2, "medido %d" % ndiag),
        ("total de pontos == 2n", len(pts) == 2 * n, "medido %d" % len(pts)),
        ("ESCOPO: subconjunto rct4", True,
         "encontrar=limite inferior; nao encontrar=inconclusivo"),
    ]
    return all(l[1] for l in lin), conds, lin


if __name__ == "__main__":
    print("=" * 78)
    print("rct4 + restricao estrutural de diagonais (exatamente 2)")
    print("=" * 78)
    print("\n[CONTROLE] onde Flammenkamp documenta solucao rct4:")
    for n in (27, 31):
        pts, dt, tcnf, nr, r = resolve(n)
        if pts is None:
            print("  n=%2d %s %.1fs (CNF %.1fs, %d retas)  <-- ENCODING SUSPEITO"
                  % (n, "UNSAT" if r is False else "indet", dt, tcnf, nr),
                  flush=True)
            continue
        ok, conds, lin = veredito(pts, n)
        print("  n=%2d SAT %d pts verif=%s diag=%d rct4=%s %.1fs"
              % (n, len(pts), "VALIDO" if conds[0][1] else "INVALIDO",
                 sum(1 for (i, j) in pts if nas_diagonais(i, j, n)),
                 "ok" if lin[1][1] else "FALHA", dt), flush=True)
