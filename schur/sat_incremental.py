"""SAT INCREMENTAL COM FASE INICIAL: estender o template conhecido (n=6, p=380)
para p=381, 382, ...

Por que isso e' o caminho: o template de 380 JA' EXISTE e e' verificado
(`templates_publicados.T7`). Em vez de pedir ao solver o problema do zero,
inicializamos as fases com a solucao conhecida; o solver so' precisa consertar
o que a nova posicao 381 quebra. Isso e' o análogo SAT do "local search on the
S-template conditions" que o Ageron descreve.

Meta: q=381 com n=6 da' gamma = 381^(1/5) = 3.28235 > 3.28123 (recorde, que e'
4095^(1/7) do template do Claude). Um SAT aqui quebra o recorde de TAXA.
"""
import sys
import time
import threading

sys.path.insert(0, '/home/fabio/records-lab/schur')
from pysat.solvers import Cadical153
from templates_publicados import T7, para_lista
from sat_template import verifica_def


def build(n, p):
    def idx(v, c):
        return (v - 1) * n + c + 1

    cl = []
    for v in range(1, p + 1):
        cl.append([idx(v, c) for c in range(n)])
        for a in range(n):
            for b in range(a + 1, n):
                cl.append([-idx(v, a), -idx(v, b)])
    cl.append([idx(p, n - 1)])          # p tem cor especial
    for c in range(n):
        esp = (c == n - 1)
        for x in range(1, p + 1):
            for y in range(x, p + 1):
                s = x + y
                if s <= p:
                    cl.append([-idx(x, c), -idx(y, c), -idx(s, c)])
                elif not esp:
                    w = s - p
                    if 1 <= w <= p:
                        cl.append([-idx(x, c), -idx(y, c), -idx(w, c)])
    return cl, idx


def resolve(n, p, hint=None, timeout=900):
    cl, idx = build(n, p)
    s = Cadical153(bootstrap_with=cl)
    fases = []
    if hint is not None:
        # fase: literal POSITIVO para a cor atribuida, NEGATIVO para as outras
        for v in range(1, p + 1):
            cv = hint[v - 1] if v <= len(hint) else 0
            for c in range(n):
                fases.append(idx(v, c) if c == cv else -idx(v, c))
    else:
        fases = [-idx(v, c) for v in range(1, p + 1) for c in range(n)]
        for v in range(1, n + 1):
            fases.append(idx(v, v - 1))
    s.set_phases(fases)

    tim = None
    if timeout:
        tim = threading.Timer(timeout, s.interrupt)
        tim.daemon = True
        tim.start()
    t0 = time.time()
    try:
        ok = s.solve()
    finally:
        if tim:
            tim.cancel()
    dt = time.time() - t0
    cores = None
    if ok:
        pos = {v: set() for v in range(1, p + 1)}
        for lit in s.get_model():
            if lit > 0:
                v = (lit - 1) // n + 1
                c = (lit - 1) % n
                if v <= p:
                    pos[v].add(c)
        cores = [min(pos[v]) if pos[v] else -1 for v in range(1, p + 1)]
    s.delete()
    return ok, cores, dt, len(cl)


if __name__ == "__main__":
    cores380 = para_lista({k: list(v) for k, v in T7.items()}, 6, 380)
    print("=" * 74)
    print("SAT INCREMENTAL: estender n=6 p=380 (conhecido) para 381, 382, 383")
    print("=" * 74)
    print(f"  base: p=380 verificado, gamma=380^(1/5)={380**(1/5):.5f}")
    print(f"  meta: p=381 -> gamma={381**(1/5):.5f} "
          f"(recorde 4095^(1/7)={4095**(1/7):.5f})")
    hint = cores380
    for p in (381, 382, 383, 385):
        ok, cores, dt, ncl = resolve(6, p, hint=hint, timeout=420)
        marca = ""
        if ok:
            v, e = verifica_def(cores, 6)
            m = min(i + 1 for i, c in enumerate(cores) if c == 5)
            g = p ** (1 / 5)
            marca = (f"  m={m} t={m-1} gamma={g:.5f}"
                     f" {'<<< RECORDE' if g > 4095**(1/7) else ''}"
                     f" verif={'OK' if v else e}")
            open(f"/home/fabio/records-lab/schur/tpl-n6-p{p}.txt", "w").write(
                "".join(str(c) for c in cores))
            hint = cores
        print(f"  p={p}: {'SAT' if ok else 'UNSAT/timeout'} {dt:>7.1f}s "
              f"({ncl:,} cl){marca}", flush=True)
        if not ok and dt > 400:
            print("  (timeout do solver -- nao e' UNSAT provado)")
            break
