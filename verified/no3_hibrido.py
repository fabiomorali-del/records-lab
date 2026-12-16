"""no-three-in-line: encoding HIBRIDO exato (L217). Duas economias estruturais.

ECONOMIA 1 -- at-most-2 por reta: PAIRWISE para k<=6, contador so' para k>=7.
  Medido em n=75: das 1.336.828 retas ricas,
      k=3  869.276 (65.0%)   k=4  252.644   k=5  96.836   k=6  46.668
      k<=6 total 1.265.424 = 94.6%       k>=7  71.404
  Para "no maximo 2 de k" ha' a equivalencia EXATA
      at-most-2  <=>  toda tripla tem ao menos um ausente
  ou seja C(k,3) clausulas ternarias, SEM variavel auxiliar:
      k=3: 1 clausula      k=4: 4        k=5: 10       k=6: 20
  Subtotal k<=6: 3.781.572 clausulas ternarias puras, 0 variaveis auxiliares.
  O seqcounter que eu usava antes gerava ~9.28M clausulas + 3.9M auxiliares para
  TODAS as retas. Clausulas ternarias sem auxiliar sao o caso em que o CDCL
  propaga melhor -- nao ha' cadeia de auxiliares para atravessar.

ECONOMIA 2 -- a restricao global de cardinalidade desaparece.
  Antes: at-least-2n sobre 5625 variaveis => contador com ~5625*150 = 843.750
  clausulas. Agora: como "at-most-2 por linha" ja' esta' no CNF (linha e' reta
  rica), vale a equivalencia
      total = 2n  <=>  toda linha tem >= 2
  porque total <= 2n e' forcado pelas n linhas e cada linha <= 2. Logo basta
      at-least-2 por linha  (75 restricoes de 75 vars)
  => ~75 * 150 = 11.250 clausulas, **75x menos** que o contador global.
  E nao ha' perda: as colunas tambem sao retas ricas, entao at-most-2 por coluna
  ja' esta' no CNF e, com total = 2n, cada coluna fica com exatamente 2.

AMBAS SAO EXATAS (nao relaxacoes). Nenhuma solucao e' perdida, nenhuma e'
inventada -- ao contrario de CEGAR (L196) e reparo (L197), que enfraqueciam o
CNF, e da codificacao por permutacao (L214/L216), que era exata mas perdia
localidade. Aqui a localidade e' PRESERVADA (uma variavel = uma celula).

ESCOPO: espaco TOTAL, sem simetria forcada. UNSAT aqui e' UNSAT do problema.

CONTROLE OBRIGATORIO (regra 4): n=10,12,15,20,30 tem 2n conhecido. Se este
encoding nao os reproduzir com verificador VALIDO, ele esta' errado.
"""
import itertools
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Glucose4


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


def monta_hibrido(n, limite_pairwise=6, encoding=EncType.seqcounter,
                  verbose=False):
    pool = IDPool()

    def X(i, j):
        return pool.id(("x", i, j))

    cls = []
    R = retas_ricas(n)
    n_pw = n_cnt = 0
    t0 = time.time()
    for L in R:
        k = len(L)
        lits = [X(i, j) for (i, j) in L]
        if k <= limite_pairwise:
            # toda tripla tem ao menos um ausente: C(k,3) clausulas ternarias
            for tri in itertools.combinations(lits, 3):
                cls.append([-a for a in tri])
            n_pw += 1
        else:
            cls.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                      encoding=encoding).clauses)
            n_cnt += 1
    if verbose:
        print("    retas=%d (pairwise=%d, contador=%d) em %.1fs"
              % (len(R), n_pw, n_cnt, time.time() - t0), flush=True)

    # at-least-2 POR LINHA (equivale a total>=2n porque at-most-2 por linha ja'
    # esta' nas retas ricas)
    for i in range(n):
        lits = [X(i, j) for j in range(n)]
        cls.extend(CardEnc.atleast(lits=lits, bound=2, vpool=pool,
                                   encoding=encoding).clauses)
    return pool, cls, n_pw, n_cnt


def resolve(n, limite_pairwise=6, solver_cls=Glucose4,
            encoding=EncType.seqcounter, verbose=False):
    t0 = time.time()
    pool, cls, npw, ncnt = monta_hibrido(n, limite_pairwise, encoding, verbose)
    tcnf = time.time() - t0
    info = dict(ncls=len(cls), nvars=pool.top, tcnf=tcnf, npw=npw, ncnt=ncnt)
    s = solver_cls(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    if r is not True:
        s.delete()
        return None, dt, info, r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = [(i, j) for i in range(n) for j in range(n) if X_(pool, i, j) in pos]
    return sorted(pts), dt, info, True


def X_(pool, i, j):
    return pool.id(("x", i, j))


if __name__ == "__main__":
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica
    print("=" * 78)
    print("HIBRIDO EXATO -- controle contra 2n conhecido (regra 4)")
    print("=" * 78)
    for n in (10, 12, 15, 20, 30):
        pts, dt, info, r = resolve(n, verbose=True)
        if pts is None:
            print("  n=%2d %s %.1fs  <-- CONTROLE FALHOU"
                  % (n, "UNSAT" if r is False else "indet", dt), flush=True)
            continue
        ok, _ = verifica(pts, n)
        print("  n=%2d SAT %d pts (esperado %d) verif=%s %.1fs  [%d cl, %d vars]"
              % (n, len(pts), 2 * n, "VALIDO" if ok else "INVALIDO", dt,
                 info["ncls"], info["nvars"]), flush=True)
