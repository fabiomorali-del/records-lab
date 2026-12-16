"""rct4 codificado nas ORBITAS, nao nas celulas (L205).

POR QUE: a codificacao anterior usa 5625 variaveis de celula + clausulas de
ligacao de simetria, gerando 3.904.699 variaveis e 9.28M clausulas em n=75. Mas
sob rct4 a simetria e' POR CONSTRUCAO: escolher uma orbita escolhe as 4 celulas.
Entao a variavel natural e' a ORBITA, e a simetria deixa de ser clausula.

ESTRUTURA (derivada em L201, validada em L202/L204):
  Celulas fora das duas diagonais longas: 5476, em 1369 orbitas rot4 de tamanho 4.
  Celulas nas diagonais longas: 149, livres (a relaxacao rct4 as deixa soltas).
  |S| = 2n = 150 => b = pontos nas diagonais = 150 - 4a, logo b ≡ 2 (mod 4).
  Cada diagonal e' reta rica (at most 2 pontos) => b <= 4 => **b = 2**.
  Logo: exatamente 37 orbitas de tamanho 4 + exatamente 2 celulas diagonais.

  Restricao de reta: para cada reta rica L, somar as multiplicidades das orbitas
  que tocam L (cada celula de L pertence a uma orbita) e exigir <= 2. Expande-se
  a multiplicidade em literais duplicados; CardEnc.atmost conta posicoes, entao
  duplicata conta como multiplicidade -- semanticamente correto.

TAMANHO ESPERADO (n=75): ~1518 variaveis reais contra 5625 celulas e 3.904.699
variaveis na codificacao por celula. Reducao de ~2500x em variaveis.

ESCOPO (regra 21): rct4 e' SUBCONJUNTO do espaco. Encontrar 150 pontos =>
limite inferior valido, e como 150 e' o upper bound publicado, fecha o valor.
NAO encontrar => inconclusivo sobre o espaco total.

CONTROLE OBRIGATORIO (regra 4): n=27, 29, 31 tem solucao rct4 DOCUMENTADA
(Flammenkamp) com 2n pontos e diag=2. Se este encoding nao reproduzir isso, ele
esta' errado e n=75 nao vale nada. O controle roda primeiro, sempre.
"""
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_rct4 import nas_diagonais, retas_ricas


def orbitas(n):
    """Devolve (orbitas_off, diag_cells): lista de tuplas de 4 celulas, e lista
    de celulas diagonais soltas. Celulas fora das diagonais formam orbitas rot4
    limpas de tamanho 4 (provado no docstring: rot90 de celula off-diagonal nao
    cai em diagonal)."""
    visto = set()
    off = []
    for i in range(n):
        for j in range(n):
            if nas_diagonais(i, j, n) or (i, j) in visto:
                continue
            o = [(i, j)]
            a, b = i, j
            for _ in range(3):
                a, b = b, n - 1 - a
                o.append((a, b))
            for c in o:
                visto.add(c)
            off.append(tuple(o))
    diag = [(i, j) for i in range(n) for j in range(n) if nas_diagonais(i, j, n)]
    # invariantes do controle (regra 11c): conferir por fora
    assert len(off) == (n * n - (2 * n - 1)) // 4, (len(off), n)
    assert len(diag) == 2 * n - 1, (len(diag), n)
    assert all(len(o) == 4 for o in off)
    assert all(not nas_diagonais(a, b, n) for o in off for (a, b) in o)
    return off, diag


def monta(n):
    t0 = time.time()
    off, diag = orbitas(n)
    pool = IDPool()

    # id de grupo por celula: orbita off (0..len(off)-1) ou diagonal
    grupo = {}
    for k, o in enumerate(off):
        for c in o:
            grupo[c] = ("o", k)
    for c in diag:
        grupo[c] = ("d", c)

    def V(key):
        return pool.id(key)

    off_ids = [V(("o", k)) for k in range(len(off))]
    diag_ids = [V(("d", c)) for c in diag]

    cls = []
    R = retas_ricas(n)
    for L in R:
        lits = [V(grupo[c]) for c in L]
        cls.extend(CardEnc.atmost(lits=lits, bound=2, vpool=pool,
                                  encoding=EncType.seqcounter).clauses)

    alvo_off = (2 * n - 2) // 4          # 37 em n=75
    assert 4 * alvo_off + 2 == 2 * n, (alvo_off, n)
    cls.extend(CardEnc.equals(lits=off_ids, bound=alvo_off, vpool=pool,
                              encoding=EncType.seqcounter).clauses)
    cls.extend(CardEnc.equals(lits=diag_ids, bound=2, vpool=pool,
                              encoding=EncType.seqcounter).clauses)
    return pool, cls, off, diag, grupo, len(R), time.time() - t0


def resolve(n):
    t0 = time.time()
    pool, cls, off, diag, grupo, nretas, tcnf = monta(n)
    s = Cadical195(bootstrap_with=cls)
    r = s.solve_limited(expect_interrupt=True)
    dt = time.time() - t0
    info = dict(nretas=nretas, tcnf=tcnf, nvars=pool.top, ncls=len(cls),
                norbitas=len(off), ndiag=len(diag))
    if r is not True:
        s.delete()
        return None, dt, info, r
    pos = set(v for v in s.get_model() if v > 0)
    s.delete()
    pts = []
    for k, o in enumerate(off):
        if pool.id(("o", k)) in pos:
            pts.extend(o)
    for c in diag:
        if pool.id(("d", c)) in pos:
            pts.append(c)
    return sorted(pts), dt, info, True


def veredito(pts, n, info):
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
        ("total == 2n", len(pts) == 2 * n, "medido %d de %d" % (len(pts), 2 * n)),
        ("pontos nas diagonais == 2", ndiag == 2, "medido %d" % ndiag),
        ("orbitas off selecionadas == %d" % ((2 * n - 2) // 4),
         (len(pts) - ndiag) % 4 == 0 and (len(pts) - ndiag) // 4 == (2 * n - 2) // 4,
         "medido %d" % ((len(pts) - ndiag) // 4)),
        ("ESCOPO: subconjunto rct4", True,
         "encontrar=limite inferior valido; nao encontrar=inconclusivo"),
    ]
    return all(l[1] for l in lin), conds, lin


if __name__ == "__main__":
    print("=" * 78)
    print("rct4 nas ORBITAS -- controle contra gabarito externo primeiro")
    print("=" * 78)
    falhou = False
    for n in (27, 29, 31):
        pts, dt, info, r = resolve(n)
        esperado = 2 * n
        if pts is None:
            print("  n=%2d %s %.1fs  <-- CONTROLE FALHOU (gabarito diz SAT)"
                  % (n, "UNSAT" if r is False else "indet", dt), flush=True)
            falhou = True
            continue
        ok, conds, lin = veredito(pts, n, info)
        print("  n=%2d SAT %d pts (esperado %d) verif=%s diag=%d %.1fs  [%d vars, %d cl, %d retas]"
              % (n, len(pts), esperado,
                 "VALIDO" if conds[0][1] else "INVALIDO",
                 sum(1 for (i, j) in pts if nas_diagonais(i, j, n)),
                 dt, info["nvars"], info["ncls"], info["nretas"]), flush=True)
        if not ok or len(pts) != esperado:
            falhou = True
            for nome, val, extra in lin:
                if not val:
                    print("      FALHA: %s %s" % (nome, extra), flush=True)
    print("\nCONTROLE %s" % ("FALHOU -- nao rodar n=75" if falhou else "PASSOU"), flush=True)
