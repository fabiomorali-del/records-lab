"""S-TEMPLATES POR SAT -- busca de maior largura q para n cores.

REFORMULACAO (a chave deste arquivo):
  Para a cor c != especial, Definition 2.1 pede
      x+y <= p  ==> x+y nao em A_c          (linear)
      x+y >  p  ==> x+y-p nao em A_c        (wrap)
  e isso e' EXATAMENTE "A_c e' sum-free no grupo ciclico Z_p" (com o 0 = p
  representando o multiplo de p). Ou seja:

      S-template de n cores = particao de Z_p \\ {0} em n-1 conjuntos
      ciclico-sum-free, mais uma classe especial que e' linear-sum-free e
      contem p (=0).

  Nenhum dos papers de template que li enuncia assim. Isso importa porque a
  teoria de conjuntos sum-free em Z_p e' muito mais rica (Diananda-Yap,
  Deshouillers-Freiman-Sos-Temkin: os grandes sao intervalos), o que da'
  um caminho de CONSTRUCAO, nao de busca.

Escala: se S+(n) = q entao gamma >= q^(1/(n-1)). Ageron tem
  n=5 -> 111 (gamma 3.2459),  n=6 -> 380 (gamma 3.28063),  n=7 -> 1160 (gamma 3.24148)
O n=7 e' o ponto fraco declarado pelo proprio autor ("can definitely be improved
by a wide margin"), e qualquer q > 1247 em n=7 bate o recorde de gamma.

Uso:
  python sat_template.py exato <n> <p>        -> SAT/UNSAT para largura p
  python sat_template.py varre <n> <p0> <p1>  -> varre faixa
  python sat_template.py calibra              -> n=2,3,4 contra valores exatos
"""
import sys
import time

from pysat.solvers import Cadical153
from pysat.card import CardEnc, EncType


def clausulas(n, p, fix_um_nao_especial=True, usar_card=True):
    """Monta as clausulas do CNF. Retorna (cl, idx) com idx(v,c) -> var.

    Separado de build() para poder instanciar o solver em outro processo
    (o s.interrupt() do Cadical153 nao e' confiavel como timeout -- L106).
    """
    def idx(v, c):
        return (v - 1) * n + c + 1

    cl = []
    # 1. cada v tem ao menos uma cor
    for v in range(1, p + 1):
        cl.append([idx(v, c) for c in range(n)])

    if usar_card:
        # BUG CORRIGIDO: usar o mesmo top_id em todas as chamadas faz as
        # variaveis auxiliares COLIDIREM (foi o que deu UNSAT em n=3,p=9).
        # Para n <= 8 a codificacao pairwise e' minima (<=28 clausulas por v),
        # entao dispenso o CardEnc.
        for v in range(1, p + 1):
            for a in range(n):
                for b in range(a + 1, n):
                    cl.append([-idx(v, a), -idx(v, b)])
    else:
        for v in range(1, p + 1):
            for a in range(n):
                for b in range(a + 1, n):
                    cl.append([-idx(v, a), -idx(v, b)])

    # 2. p tem a cor especial
    cl.append([idx(p, n - 1)])

    # 3. sum-free (linear) e sum-free ciclico (wrap) por cor
    for c in range(n):
        especial = (c == n - 1)
        for x in range(1, p + 1):
            for y in range(x, p + 1):
                s = x + y
                if s <= p:
                    # x+y nao pode estar na mesma cor
                    cl.append([-idx(x, c), -idx(y, c), -idx(s, c)])
                else:
                    if especial:
                        continue          # cor especial nao obedece o wrap
                    w = s - p
                    if 1 <= w <= p:
                        cl.append([-idx(x, c), -idx(y, c), -idx(w, c)])

    # 4. quebra de simetria: 1 nao e' especial -> pode ser fixado na cor 0
    if fix_um_nao_especial:
        cl.append([idx(1, 0)])

    return cl, idx


def build(n, p, fix_um_nao_especial=True, usar_card=True):
    """Compatibilidade: retorna (solver, idx, ncl)."""
    cl, idx = clausulas(n, p, fix_um_nao_especial, usar_card)
    s = Cadical153(bootstrap_with=cl)
    s.set_phases([-idx(v, c) for v in range(1, p + 1) for c in range(n)])
    return s, idx, len(cl)


def extrai(modelo, idx, n, p):
    cores = [None] * (p + 1)
    pos = {v: set() for v in range(1, p + 1)}
    for lit in modelo:
        if lit > 0:
            v = (lit - 1) // n + 1
            c = (lit - 1) % n
            if 1 <= v <= p:
                pos[v].add(c)
    for v in range(1, p + 1):
        if len(pos[v]) == 1:
            cores[v] = pos[v].pop()
        else:
            cores[v] = -1
    return cores[1:]


def testa(n, p, fix=True, timeout=None):
    """timeout por timer em thread + s.interrupt() (Cadical nao tem set_timeout)."""
    import threading
    t0 = time.time()
    s, idx, ncl = build(n, p, fix_um_nao_especial=fix)
    timer = None
    if timeout:
        def _kill():
            s.interrupt()
        timer = threading.Timer(timeout, _kill)
        timer.daemon = True
        timer.start()
    try:
        ok = s.solve()
    finally:
        if timer is not None:
            timer.cancel()
    dt = time.time() - t0
    cores = extrai(s.get_model(), idx, n, p) if ok else None
    s.delete()
    return ok, cores, dt, ncl


def verifica_def(cores, n):
    """Verificacao EXATA e independente da Definition 2.1."""
    p = len(cores)
    if cores[p - 1] != n - 1:
        return False, "p sem cor especial"
    por = [[] for _ in range(n)]
    for i, c in enumerate(cores):
        por[c].append(i + 1)
    for c in range(n):
        S = set(por[c])
        esp = (c == n - 1)
        for x in por[c]:
            for y in por[c]:
                s = x + y
                if s <= p and s in S:
                    return False, f"cor {c}: soma {x}+{y}={s}"
                if not esp and s > p and (s - p) in S:
                    return False, f"cor {c}: wrap {x}+{y}-{p}={s-p}"
    return True, None


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "calibra"

    if cmd == "exato":
        n, p = int(sys.argv[2]), int(sys.argv[3])
        lim = float(sys.argv[4]) if len(sys.argv) > 4 else None
        ok, cores, dt, ncl = testa(n, p, timeout=lim)
        print(f"n={n} p={p}: {'SAT' if ok else 'UNSAT/desconhecido'} "
              f"({dt:.2f}s, {ncl:,} clausulas)")
        if ok:
            v, e = verifica_def(cores, n)
            print(f"  verificacao independente: {'VALIDA' if v else 'INVALIDA ' + str(e)}")
            m = min(i + 1 for i, c in enumerate(cores) if c == n - 1)
            print(f"  m={m}  t={m-1}  taxa={p**(1.0/(n-1)):.5f}")
            open(f"schur/tpl-n{n}-p{p}.txt", "w").write(
                "".join(str(c) for c in cores))

    elif cmd == "calibra":
        print("=" * 72)
        print("CALIBRACAO: valores EXATOS conhecidos (Ageron: (2),(3),(4) nao")
        print("podem ser melhoradas) -> S+(2)=3, S+(3)=9, S+(4)=33")
        print("=" * 72)
        casos = [(2, 3, True), (2, 4, False), (3, 9, True), (3, 10, False),
                 (4, 33, True), (4, 34, False)]
        ok_all = True
        for n, p, esperado in casos:
            ok, cores, dt, ncl = testa(n, p)
            bate = (ok == esperado)
            ok_all &= bate
            print(f"  n={n} p={p:>2}: {'SAT' if ok else 'UNSAT'} "
                  f"(esperado {'SAT' if esperado else 'UNSAT'}) "
                  f"[{'OK' if bate else 'DIVERGIU'}] {dt:.2f}s")
        print("\n" + ("CALIBRADO" if ok_all else "FALHOU -- nao usar"))
        if not ok_all:
            sys.exit(1)

    elif cmd == "varre":
        n, p0, p1 = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
        lim = float(sys.argv[5]) if len(sys.argv) > 5 else 120.0
        for p in range(p0, p1 + 1):
            ok, cores, dt, ncl = testa(n, p, timeout=lim)
            print(f"  n={n} p={p}: {'SAT' if ok else 'UNSAT/timeout'} {dt:.1f}s",
                  flush=True)
            if ok:
                v, e = verifica_def(cores, n)
                m = min(i + 1 for i, c in enumerate(cores) if c == n - 1)
                print(f"      m={m} taxa={p**(1.0/(n-1)):.5f} verif={'OK' if v else e}")
                open(f"schur/tpl-n{n}-p{p}.txt", "w").write(
                    "".join(str(c) for c in cores))
            if dt > lim * 0.95:
                print("      (timeout -- interrompendo a varredura ascendente)")
                break


if __name__ == "__main__":
    main()
