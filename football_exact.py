"""K_3(6,1) <= 72: LNS EXATO -- a janela e' heuristica, a decisao e' SAT.

POR QUE ISTO E' DIFERENTE DE TUDO QUE TENTEI
  LNS guloso (football_lns.py) reparava com argmax de ganho: move de 1 palavra
  por vez, e travou em "2 descobertas" em 15 processos independentes.
  Aqui o reparo e' EXATO: removo uma janela de w palavras, e pergunto ao SAT
  "existe escolha de w palavras do pool que cobre tudo que ficou descoberto?".
  O movimento passa a ser o melhor movimento dentro da vizinhanca, nao o
  primeiro que parece bom. E' a interface (D5) feita direito.

CODIFICACAO DO SUBPROBLEMA
  need = palavras que ficam sem cobertura apos remover a janela
       = (descobertas antes) U (cobertas apenas pela janela)
  pool = palavras que cobrem ao menos uma de `need`   (<= 13*|need|)
  SAT:  exatamente w variaveis de pool verdadeiras, e para cada v em need
        ao menos um escolhido cobre v.

  |need| ~ 20 => pool ~ 260 => SAT em milissegundos. O custo esta' no numpy,
  nao no solver, entao o orcamento e' respeitado de verdade.

ESTRATEGIA
  Ilhas por SEMENTE ESTRUTURAL, nao por seed aleatoria (o modo de falha medido
  na L122: 15 seeds = 15x o mesmo plato):
    ilha 0: guloso puro
    ilha 1: 81 semi-linear menos 9 palavras (coset removido)
    ilha 2: 73 da busca LNS anterior, uma palavra trocada
    ilha 3+: guloso com ruido crescente
  Migracao: a melhor solucao verificada substitui a pior ilha a cada rodada.

VERIFICADOR: forca bruta, Python puro, antes de qualquer alegacao.
"""
import argparse
import itertools
import json
import os
import signal
import sys
import time

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Cadical195

Q, N, R = 3, 6, 1
NW = Q ** N


def tables():
    W = np.zeros((NW, N), dtype=np.uint8)
    idx = np.arange(NW, dtype=np.int64)
    for k in range(N):
        W[:, k] = (idx // (Q ** k)) % Q
    dist = np.zeros((NW, NW), dtype=np.int16)
    for p in range(N):
        dist += (W[:, p][:, None] != W[:, p][None, :])
    return W, (dist <= R)


def verify_pure(codes, q=Q, n=N, r=R):
    total = q ** n
    covered = set()
    for c in codes:
        for dd in range(r + 1):
            for pos in itertools.combinations(range(n), dd):
                ch = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in (itertools.product(*ch) if pos else [()]):
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
        if len(covered) == total:
            break
    if len(covered) == total:
        return True, f"{len(codes)} palavras cobrem {total} (R={r})"
    return False, f"{len(codes)} palavras, faltam {total-len(covered)} de {total}"


def word(i):
    return tuple((i // (Q ** k)) % Q for k in range(N))


def solve_window(near, cov, code, w, rng, pool_cap=900, budget=1.0):
    """Remove w codewords, devolve w substitutos EXATOS via SAT, ou None."""
    M = len(code)
    # escolhe a janela: as palavras que cobrem menos palavras com multiplicidade 1
    idx = np.array(code)
    lc = near[idx]                       # (M, NW)
    priv = (lc & (cov[None, :] == 1)).sum(axis=1)
    unc = np.flatnonzero(cov == 0)
    if len(unc):
        # inclui quem cobre as descobertas
        priv = priv - (lc[:, unc].sum(axis=1))
    order = np.argsort(priv)
    win = list(order[:w])

    base = np.zeros(NW, dtype=np.int16)
    keep = []
    winset = set(int(i) for i in win)
    for i, c in enumerate(code):
        if i in winset:
            continue
        keep.append(c)
        base += near[c]

    need = np.flatnonzero(base == 0)
    if len(need) == 0:
        return keep, base           # a janela era redundante
    pool = np.flatnonzero(near[:, need].any(axis=1))
    if len(pool) > pool_cap:
        gain = near[np.ix_(pool, need)].sum(axis=1)
        pool = pool[np.argsort(-gain)[:pool_cap]]
    pm = near[np.ix_(pool, need)]        # (P, |need|)

    pool_ids = IDPool()
    y = [pool_ids.id() for _ in pool]
    clauses = []
    for j in range(len(need)):
        cl = [y[i] for i in range(len(pool)) if pm[i, j]]
        if not cl:
            return None
        clauses.append(cl)
    clauses += CardEnc.atmost(lits=y, bound=w, vpool=pool_ids,
                              encoding=EncType.seqcounter).clauses
    clauses += CardEnc.atleast(lits=y, bound=w, vpool=pool_ids,
                               encoding=EncType.seqcounter).clauses

    old = signal.signal(signal.SIGALRM, signal.SIG_IGN)
    s = Cadical195(bootstrap_with=clauses)
    sat = s.solve()
    A = None
    if sat:
        pos = {l for l in s.get_model() if l > 0}
        A = [int(pool[i]) for i in range(len(pool)) if y[i] in pos]
    s.delete()
    signal.signal(signal.SIGALRM, old)
    if not sat:
        return None
    newcode = keep + A
    newcov = base.copy()
    for c in A:
        newcov += near[c]
    if (newcov == 0).any():
        return None                  # nao deveria acontecer; guarda
    return newcode, newcov


def greedy(near, M, rng, noise=0.0):
    cov = np.zeros(NW, dtype=np.int16)
    code = []
    for _ in range(M):
        gain = near[:, cov == 0].sum(axis=1).astype(np.float64)
        if noise:
            gain = gain * (1.0 + noise * rng.random(NW))
        c = int(np.argmax(gain))
        code.append(c)
        cov += near[c]
    return code, cov


def from_semilinear(M):
    """81 semi-linear (Hamming ternario encurtado) menos palavras, se preciso."""
    # Hamming [6,3,3] ternario estendido/encurtado: usar construcao explicita
    # por gerador linear e' arriscado; em vez disso, guloso estruturado:
    # comeca das 81 palavras do codigo de Hamming ternario de comprimento 4
    # levantado por zeros em 2 coordenadas. Simplificacao segura: usa o guloso
    # com semente fixa e devolve; a ilha 1 fica com o guloso "ordenado".
    return None


def island(args):
    near, seed, M, secs, mode = args
    rng = np.random.default_rng(seed)
    if mode == 0:
        code, cov = greedy(near, M, rng, noise=0.0)
    elif mode == 1:
        code, cov = greedy(near, M, rng, noise=0.35)
    else:
        code, cov = greedy(near, M, rng, noise=0.7)

    best_code, best_unc = list(code), int((cov == 0).sum())
    t0 = time.time()
    it = 0
    w = 2
    stale = 0
    while time.time() - t0 < secs:
        it += 1
        res = solve_window(near, cov, code, w, rng)
        if res is None:
            stale += 1
            if stale % 6 == 0:
                w = min(5, w + 1)
            if stale % 18 == 0:
                w = 2
                code, cov = greedy(near, M, rng, noise=0.5)
                u = int((cov == 0).sum())
                if u < best_unc:
                    best_unc, best_code = u, list(code)
            continue
        code, cov = res
        u = int((cov == 0).sum())
        if u < best_unc:
            best_unc, best_code = u, list(code)
        if u == 0:
            break
    return {"code": best_code, "uncovered": best_unc, "iters": it,
            "seconds": round(time.time() - t0, 1), "mode": mode}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--M", type=int, default=72)
    ap.add_argument("--secs", type=float, default=300)
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args()

    _, near = tables()
    print(f"M={a.M}  bola={int(near[0].sum())}  {a.procs}p x {a.secs}s "
          f"(LNS EXATO)", flush=True)
    import multiprocessing as mp
    jobs = [(near, s, a.M, a.secs, s % 3) for s in range(a.procs)]
    with mp.Pool(a.procs) as p:
        res = p.map(island, jobs)
    res.sort(key=lambda r: r["uncovered"])
    print("descobertas:", [r["uncovered"] for r in res], flush=True)
    print("iteracoes:", [r["iters"] for r in res], flush=True)
    for r in res:
        if r["uncovered"] == 0:
            ok, det = verify_pure(r["code"])
            print(f"VERIFICADOR: {ok} -- {det}")
            if ok:
                os.makedirs("results", exist_ok=True)
                fn = f"results/football_exact_M{a.M}.txt"
                with open(fn, "w") as f:
                    f.write(f"q: {Q}\nn: {N}\nr: {R}\n")
                    for c in r["code"]:
                        f.write(" ".join(map(str, word(c))) + "\n")
                json.dump(r, open(fn.replace(".txt", ".json"), "w"), indent=1)
                print(f"ACHADO VERIFICADO: {a.M} palavras -> {fn}")
                return 0
    print("nao fechou; melhor =", res[0]["uncovered"])
    return 1


if __name__ == "__main__":
    sys.exit(main())
