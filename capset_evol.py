"""Cap sets em F_3^n por evolucao de FUNCAO DE PRIORIDADE.

Diferenca essencial para capset.py: la' o search constroi o conjunto ponto a ponto
em ordem aleatoria e depois faz busca local. Aqui a populacao e' de PROGRAMAS
(funcoes de prioridade), nao de conjuntos -- exatamente o que FunSearch fez para
sair de "nenhuma construcao melhor" em dimensao 8.

    prioridade: F_3^n -> R        (genoma = pesos sobre uma base de features)
    greedy:     ordena os pontos por prioridade decrescente; aceita p se p nao
                fecha reta com dois pontos ja aceitos.
    verificacao: verifiers.verify_cap (independente, O(|S|^3), sem numpy).

CONTROLES OBRIGATORIOS antes de qualquer alegacao em n=7:
    n=5 -> 45   (otimo provado; se o loop nao chega, nada em n=7 significa nada)
    n=6 -> 112  (otimo provado)

Uso:
    python3 capset_evol.py --n 5 --secs 60 --selftest
    python3 capset_evol.py --n 7 --secs 600 --ledger
"""
import argparse
import itertools
import json
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifiers as V

KNOWN = {3: 9, 4: 20, 5: 45, 6: 112, 7: 236, 8: 512}
# n=7: recorde conhecido 236 (nosso melhor local anterior era 146).


# ------------------------------------------------------------------ tabelas --
_CACHE = {}


def tables(n):
    """(coords, feat, forbid) para F_3^n. Tudo precomputado uma vez."""
    if n in _CACHE:
        return _CACHE[n]
    P = 3 ** n
    idx = np.arange(P)
    coords = np.zeros((P, n), dtype=np.int8)
    for k in range(n):
        coords[:, k] = (idx // (3 ** k)) % 3

    # tabela de proibicao: forbid[a, b] = indice de -(a+b) mod 3
    forbid = np.zeros((P, P), dtype=np.int32)
    for k in range(n):
        x = coords[:, k].astype(np.int16)
        neg = (-(x[:, None] + x[None, :])) % 3
        forbid += neg.astype(np.int32) * (3 ** k)

    # features: 1, p_k, p_j*p_k, e hashes senoidais (quebram simetria)
    feats = [np.ones(P)]
    names = ["1"]
    for k in range(n):
        feats.append(coords[:, k].astype(np.float64))
        names.append(f"p{k}")
    for j in range(n):
        for k in range(j + 1, n):
            feats.append((coords[:, j] * coords[:, k]).astype(np.float64))
            names.append(f"p{j}p{k}")
    rng = random.Random(1234)
    for h in range(8):
        v = np.array([rng.randrange(1, 3) for _ in range(n)], dtype=np.int16)
        proj = (coords @ v) % 97
        feats.append(np.sin(2 * np.pi * proj / 97.0))
        names.append(f"hash{h}")
    F = np.stack(feats, axis=1)  # (P, d)

    _CACHE[n] = (coords, F, forbid)
    return _CACHE[n]


# -------------------------------------------------------------------- greedy --
def greedy_from_priority(prio, n, tiebreak):
    """Conjunto cap produzido pela ordem de prioridade (deterministico)."""
    _, _, forbid = tables(n)
    P = prio.shape[0]
    order = np.lexsort((tiebreak, -prio))
    seen = np.zeros(P, dtype=bool)
    accepted = []
    for p in order:
        if seen[p]:
            continue
        accepted.append(p)
        # proibir -(p+b) para todo b ja' aceito (inclui b = p, pois -(2p)=p)
        seen[forbid[p, accepted]] = True
    return accepted


def evaluate(w, n, tiebreak, want_points=False):
    _, F, _ = tables(n)
    prio = F @ w
    pts = greedy_from_priority(prio, n, tiebreak)
    if want_points:
        return len(pts), pts
    return len(pts)


def score_continuous(w, n, tiebreak):
    """Score com direcao: tamanho domina, mas dentro do mesmo tamanho a
    evolucao ainda tem gradiente (L112: loop sem gradiente congela).

    O termo fraco (<1) ordena solucoes do mesmo tamanho pela prioridade media
    dos pontos aceitos -- empurra a ordem no sentido de aceitar pontos cedo,
    o que deixa lugar para mais pontos depois.
    """
    _, F, _ = tables(n)
    prio = F @ w
    pts = greedy_from_priority(prio, n, tiebreak)
    if not pts:
        return 0.0
    z = prio[pts]
    s = z.std()
    norm = (z.mean() / (prio.std() + 1e-9)) if prio.std() > 1e-9 else 0.0
    tie = 0.5 * (1.0 / (1.0 + np.exp(-norm)))  # 0..0.5
    return len(pts) + tie


# ---------------------------------------------------------------- evolucao ---
def evolve(n, secs, seed=0, pop=24, islands=4, elite=3, verbose=True, log=print):
    coords, F, _ = tables(n)
    d = F.shape[1]
    rng = np.random.default_rng(seed)
    tiebreak = rng.random(coords.shape[0])  # desempate fixo: reprodutivel

    isl = []
    for _ in range(islands):
        members = []
        for _ in range(pop):
            w = rng.normal(0, 1, d)
            members.append([w, evaluate(w, n, tiebreak)])
        isl.append(members)

    t0 = time.time()
    gen = 0
    best_w, best_s, best_pts = None, -1, None
    history = []
    while time.time() - t0 < secs:
        gen += 1
        for ii in range(islands):
            members = sorted(isl[ii], key=lambda m: -m[1])
            newpop = [m[:] for m in members[:elite]]
            while len(newpop) < pop:
                # torneio
                a = members[rng.integers(0, len(members))]
                b = members[rng.integers(0, len(members))]
                pa = a[0] if a[1] >= b[1] else b[0]
                c = members[rng.integers(0, len(members))]
                dd = members[rng.integers(0, len(members))]
                pb = c[0] if c[1] >= dd[1] else dd[0]
                if rng.random() < 0.5:
                    alpha = rng.random()
                    child = alpha * pa + (1 - alpha) * pb
                else:
                    mask = rng.random(d) < 0.5
                    child = np.where(mask, pa, pb)
                scale = 0.05 + 0.45 * rng.random()
                child = child + rng.normal(0, scale, d) * (rng.random(d) < 0.4)
                s = evaluate(child, n, tiebreak)
                newpop.append([child, s])
            isl[ii] = newpop

        # migracao: melhor de cada ilha vai para a proxima
        champions = [max(m, key=lambda x: x[1]) for m in isl]
        for ii in range(islands):
            dst = (ii + 1) % islands
            if isl[dst][0][1] < champions[ii][1]:
                isl[dst][0] = champions[ii][:]

        cur = max((m for m in isl for m in m), key=lambda x: x[1])
        if cur[1] > best_s:
            s, pts = evaluate(cur[0], n, tiebreak, want_points=True)
            ok, detail = V.verify_cap(n, [tuple(int(x) for x in coords[p]) for p in pts])
            if not ok:
                log(f"  !! REJEITADO pelo verificador: {detail}")
            else:
                best_w, best_s, best_pts = cur[0].copy(), s, pts
                history.append((gen, s, round(time.time() - t0, 1)))
                if verbose:
                    log(f"  gen {gen:4d}  {time.time()-t0:6.1f}s  melhor={s}  "
                        f"(conhecido {KNOWN.get(n,'?')})")
    return {"n": n, "best": best_s, "known": KNOWN.get(n), "gen": gen,
            "seconds": round(time.time() - t0, 2), "history": history,
            "points": [[int(x) for x in coords[p]] for p in best_pts]}


# ------------------------------------------------------------------- testes --
def selftest():
    """Baseline aleatorio documentado. NAO e' o controle do loop -- o controle e'
    rodar `--n 5 --secs 60` e exigir 45. Aqui so' se verifica que o greedy
    nao esta' degenerado e que o verificador rejeita."""
    print("SELF-TEST")
    ok = True
    # melhor que 40 pesos aleatorios consegue: n=3 deve dar o otimo 9,
    # n=4 historicamente 17-18 (o otimo 20 exige evolucao, ver results/)
    for n, floor in [(3, 9), (4, 17)]:
        coords, F, _ = tables(n)
        rng = np.random.default_rng(0)
        tb = rng.random(coords.shape[0])
        best = max(evaluate(rng.normal(0, 1, F.shape[1]), n, tb) for _ in range(40))
        print(f"  n={n}: aleatorio melhor={best} piso={floor} "
              f"{'OK' if best >= floor else 'ABAIXO'}")
        ok &= best >= floor
    bad, _ = V.verify_cap(3, [(0, 0, 0), (1, 0, 0), (2, 0, 0)])
    print(f"  verificador rejeita reta: {not bad}")
    ok &= not bad
    print("  SELF-TEST:", "PASS" if ok else "FAIL")
    return ok


def append_ledger(rec):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "ledger.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ledger", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(0 if selftest() else 1)

    known = KNOWN.get(args.n)
    print(f"n={args.n}  pontos={3**args.n}  conhecido={known}  {args.secs}s  seed={args.seed}")
    res = evolve(args.n, args.secs, seed=args.seed)
    ok, detail = V.verify_cap(args.n, [tuple(p) for p in res["points"]])
    print(f"\nRESULTADO n={args.n}: {res['best']} pontos | conhecido {known} | "
          f"{res['gen']} geracoes | {res['seconds']}s")
    print(f"VERIFICADOR: {'PASS' if ok else 'FAIL'} -- {detail}")

    rec = {
        "target": f"capset_priority_n{args.n}",
        "known": f"known best {known}; >{known} would be a record",
        "verified": bool(ok),
        "detail": detail,
        "measured": {"size": res["best"], "generations": res["gen"],
                     "history": res["history"]},
        "seconds": res["seconds"],
        "method": "evolucao de funcao de prioridade (genoma) + greedy",
        "seed": args.seed,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out = args.out or f"results/capset_evol_n{args.n}.json"
    with open(out, "w") as f:
        json.dump({**res, "verified": bool(ok), "detail": detail}, f, indent=2)
    print(f"salvo em {out}")
    if args.ledger:
        append_ledger(rec)
        print("ledger atualizado")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
