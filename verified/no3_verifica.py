"""NO-THREE-IN-LINE: verificador exato e independente.

ALVO: no-three-in-line-75 (leapsinbounds, atualizado 2026-11-05)
      lo=148 (verified) | up=150 (verified) | gap=2
      MathWorld 2026-12-11: 2n pontos conhecidos para todo 2<=n<=78 EXCETO
      n=75 e n=77. Flammenkamp (2026-10-28) lista n=74 e n=78, pulando 75-77.
      => n=75 esta' ABERTO. 150 pontos em grade 75x75.

ESTRUTURA (isto e' o que torna o problema tratavel, nao um palpite):
  2n pontos em n x n, no maximo 2 por linha e 2 por coluna. Com 2n pontos e n
  linhas, EXATAMENTE 2 por linha e EXATAMENTE 2 por coluna. Logo o objeto e'
  um grafo bipartido 2-regular (uniao de ciclos) -- nao um subconjunto livre.
  Isso e' o "operador algebrico fechado" da regra 2: o espaco de busca vira
  uniao de ciclos, e o movimento preserva a estrutura por construcao.

VERIFICADOR -- duas implementacoes independentes, sem codigo em comum:
  A: determinante inteiro por tripla (O(m^3), exato)
  B: reta normalizada por par, contagem por reta (O(m^2), exato)
  Se A e B discordarem, o veredito e' INVALIDO e nada e' reportado.
"""
import itertools
import sys

import numpy as np


def verifica_A(pontos, n):
    """Implementacao A: determinante por tripla. Exata, O(m^3)."""
    pts = [(int(x), int(y)) for x, y in pontos]
    if len(pts) != len(set(pts)):
        return False, "pontos repetidos", -1
    for x, y in pts:
        if not (0 <= x < n and 0 <= y < n):
            return False, "ponto fora da grade: (%d,%d)" % (x, y), -1
    m = len(pts)
    ruins = 0
    for a, b, c in itertools.combinations(range(m), 3):
        (x1, y1), (x2, y2), (x3, y3) = pts[a], pts[b], pts[c]
        # determinante da matriz 3x3 com coluna de 1s
        d = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        if d == 0:
            ruins += 1
    if ruins:
        return False, "%d triplas colineares" % ruins, ruins
    return True, "ok", 0


def verifica_B(pontos, n):
    """Implementacao B: reta normalizada por par (independente de A)."""
    from fractions import Fraction
    pts = [(int(x), int(y)) for x, y in pontos]
    if len(pts) != len(set(pts)):
        return False, "pontos repetidos", -1
    retas = {}
    for (x1, y1), (x2, y2) in itertools.combinations(pts, 2):
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx, dy = dx // g, dy // g
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        # termo independente normalizado: dy*x - dx*y
        c = dy * x1 - dx * y1
        retas.setdefault((dx, dy, c), set()).add((x1, y1))
        retas[(dx, dy, c)].add((x2, y2))
    ruins = sum(1 for s in retas.values() if len(s) >= 3)
    if ruins:
        return False, "%d retas com >=3 pontos" % ruins, ruins
    return True, "ok", 0


def verifica(pontos, n, exigir_2n=True):
    """Veredito NOMEADO (regra 18): todas as condicoes, nao so' uma."""
    conds = []
    pts = [(int(x), int(y)) for x, y in pontos]
    conds.append(("tamanho==%d" % (2 * n if exigir_2n else len(pts)),
                  len(pts) == (2 * n if exigir_2n else len(pts)), len(pts)))
    conds.append(("sem repetidos", len(pts) == len(set(pts)), len(set(pts))))
    dentro = all(0 <= x < n and 0 <= y < n for x, y in pts)
    conds.append(("dentro de [0,n)^2", dentro, ""))
    # contagem por linha/coluna
    rl = {}
    cl = {}
    for x, y in pts:
        rl[x] = rl.get(x, 0) + 1
        cl[y] = cl.get(y, 0) + 1
    conds.append(("<=2 por linha", all(v <= 2 for v in rl.values()),
                  max(rl.values()) if rl else 0))
    conds.append(("<=2 por coluna", all(v <= 2 for v in cl.values()),
                  max(cl.values()) if cl else 0))
    if dentro and len(pts) == len(set(pts)):
        okA, motA, nA = verifica_A(pts, n)
        okB, motB, nB = verifica_B(pts, n)
        conds.append(("verificador A (triplas)", okA, motA))
        conds.append(("verificador B (retas)", okB, motB))
        conds.append(("A e B concordam", (okA == okB) and (nA == nB),
                      (nA, nB)))
    else:
        conds.append(("verificadores", False, "pre-condicoes falharam"))
    ok = all(c[1] for c in conds)
    return ok, conds


def imprime(pontos, n, titulo=""):
    ok, conds = verifica(pontos, n)
    print("  %s n=%d pontos=%d -> %s" % (titulo, n, len(pontos),
                                          "VALIDO" if ok else "INVALIDO"))
    for nome, val, det in conds:
        print("     %-24s %-6s %s" % (nome, "ok" if val else "FALHA", det))
    return ok


# ---------------------------------------------------------------- controle ----
def parabola_modular(p):
    """Construcao classica de Erdos: (x, x^2 mod p) para p primo.
    Da' p pontos (nao 2p) sem 3 colineares. Serve de CONTROLE do verificador:
    se o verificador rejeitar isto, ele esta' errado."""
    return [(x, (x * x) % p) for x in range(p)]


if __name__ == "__main__":
    print("=" * 74)
    print("VERIFICADOR no-three-in-line -- controle com objeto de tamanho conhecido")
    print("=" * 74)
    # controle 1: parabola modular (p pontos, sabidamente sem 3 colineares)
    for p in (7, 11, 13):
        pts = parabola_modular(p)
        okA, m, _ = verifica_A(pts, p)
        okB, m2, _ = verifica_B(pts, p)
        print("  parabola p=%2d: %d pontos  A=%s B=%s  %s"
              % (p, len(pts), okA, okB, m))
    # controle 2: um objeto SABIDAMENTE RUIM (3 colineares) deve ser rejeitado
    ruim = [(0, 0), (1, 1), (2, 2)]
    okA, m, nru = verifica_A(ruim, 5)
    okB, m2, nru2 = verifica_B(ruim, 5)
    print("  objeto ruim (3 na diagonal): A=%s B=%s  A_count=%s B_count=%s"
          % (okA, okB, nru, nru2))
    assert not okA and not okB, "verificador nao rejeitou objeto ruim!"
    # controle 3: 2n=20 em n=10 (sabidamente existe)
    print("\n  verificador rejeita objeto ruim: OK (assert passou)")
    print("  => verificador pronto. Proximo: gerador + controle em n conhecido.")
