"""Resolve UMA instancia (n,p) com um solver escolhido. Uso: run_sat.py n p [solver]

Deve ser chamado sob `timeout` EXTERNO (L106: s.interrupt() nao e' confiavel).
"""
import sys
import time

sys.path.insert(0, 'schur')
from sat_template import clausulas, verifica_def
import pysat.solvers as SOLV

n, p = int(sys.argv[1]), int(sys.argv[2])
nome = sys.argv[3] if len(sys.argv) > 3 else "Cadical153"

t0 = time.time()
cl, idx = clausulas(n, p)
Cls = getattr(SOLV, nome)
s = Cls(bootstrap_with=cl)
ok = s.solve()

cores = None
if ok:
    m = [l for l in s.get_model() if l > 0]
    pos = {v: set() for v in range(1, p + 1)}
    for lit in m:
        v = (lit - 1) // n + 1
        c = (lit - 1) % n
        if 1 <= v <= p:
            pos[v].add(c)
    cores = [min(pos[v]) if pos[v] else -1 for v in range(1, p + 1)]
s.delete()

dt = time.time() - t0
if ok and cores is not None:
    val, err = verifica_def(cores, n)
    m_esq = min(i + 1 for i, c in enumerate(cores) if c == n - 1)
    g = p ** (1.0 / (n - 1))
    print(f"{nome:12} n={n} p={p}: SAT {dt:7.2f}s ({len(cl):,} cl) "
          f"m={m_esq} t={m_esq-1} gamma={g:.5f} verif={'OK' if val else err}",
          flush=True)
    with open(f"schur/tpl-n{n}-p{p}.txt", "w") as f:
        f.write("".join(str(c) for c in cores))
elif ok:
    print(f"{nome:12} n={n} p={p}: SAT {dt:7.2f}s MAS cores nao extraidas!", flush=True)
else:
    print(f"{nome:12} n={n} p={p}: UNSAT {dt:7.2f}s ({len(cl):,} cl)", flush=True)
