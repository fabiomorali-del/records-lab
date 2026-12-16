"""K_3(6,1) <= 72 por vizinhanca EXAUSTIVA do 73 verificado.

IDEIA
  Tenho um codigo de 73 palavras VERIFICADO em results/football_M73.txt.
  Para obter 72 basta  73 - k + (k-1) = 72  para qualquer k >= 2:
  remover k palavras e achar k-1 que cubram o que faltou.

  k=2:  C(73,2) = 2628 pares, e para cada par basta testar se UMA palavra
        cobre as descobertas. Custo: trivial, numpy puro. EXAUSTIVO.
  k=3:  C(73,3) = 62196 trios, e para cada um achar 2 palavras. Resolvido por
        SAT pequeno (pool de candidatas que cobrem ao menos uma descoberta).

  Isto e' exaustivo dentro da vizinhanca, nao amostragem: se nenhum par
  (remover 2, adicionar 1) fecha, entao NAO EXISTE codigo de 72 a distancia
  "2-remove-1-add" do 73. Isso e' um fato negativo preciso e barato.

  Vantagem sobre LNS: o LNS nunca parte do 73 otimo local; parte de guloso.
  Aqui a semente e' o melhor objeto conhecido, entao a busca e' local no
  sentido literal.

VERIFICADOR: forca bruta Python puro antes de qualquer alegacao.
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np

Q, N, R = 3, 6, 1
NW = Q ** N


def word(i):
    return tuple((i // (Q ** k)) % Q for k in range(N))


def idx_of(w):
    return sum(int(x) * (Q ** k) for k, x in enumerate(w))


def load_code(path):
    codes = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.lower().startswith(("q:", "n:", "r:")):
                continue
            codes.append(idx_of([int(x) for x in line.split()]))
    return codes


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
    """codes: lista de indices inteiros. Enumeracao completa, Python puro."""
    total = q ** n
    words = [word(i) for i in codes]
    covered = set()
    for c in words:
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


def try_k2(code, near, verbose=True):
    """Exaustivo: remove 2, procura 1 palavra que cubra tudo."""
    M = len(code)
    arr = np.array(code)
    cov = near[arr].sum(axis=0)          # multiplicidade de cobertura
    hits = []
    for i in range(M):
        for j in range(i + 1, M):
            c2 = cov - near[code[i]] - near[code[j]]
            unc = np.flatnonzero(c2 == 0)
            if len(unc) == 0:
                hits.append((i, j, None))
                continue
            # candidata: cobre TODAS as descobertas
            ok = near[:, unc].all(axis=1)
            cands = np.flatnonzero(ok)
            # a candidata nao pode ser uma das removidas (contagem muda)
            cands = [int(c) for c in cands if c not in (code[i], code[j])]
            if cands:
                hits.append((i, j, cands[0]))
    if verbose:
        print(f"  k=2: {M*(M-1)//2} pares testados, {len(hits)} solucao(oes)",
              flush=True)
    return hits


def try_k3(code, near, limit=None, verbose=True):
    """Remove 3, procura 2 que cubram tudo (via cobertura combinada)."""
    M = len(code)
    arr = np.array(code)
    cov = near[arr].sum(axis=0)
    hits = []
    ntest = 0
    for i, j, k in itertools.combinations(range(M), 3):
        ntest += 1
        if limit and ntest > limit:
            break
        c3 = cov - near[code[i]] - near[code[j]] - near[code[k]]
        unc = np.flatnonzero(c3 == 0)
        if len(unc) == 0:
            hits.append((i, j, k, []))
            continue
        # pool: cobre ao menos uma descoberta
        pool = np.flatnonzero(near[:, unc].any(axis=1))
        pool = [int(p) for p in pool if p not in (code[i], code[j], code[k])]
        if not pool:
            continue
        P = np.array(pool)
        pm = near[np.ix_(P, unc)]
        # par de candidatas cuja uniao cobre tudo
        found = False
        for a in range(len(P)):
            need = ~pm[a]
            if not need.any():
                hits.append((i, j, k, [int(P[a])]))
                found = True
                break
            rest = pm[:, need].all(axis=1)
            idxs = np.flatnonzero(rest)
            for b in idxs:
                if int(b) != a:
                    hits.append((i, j, k, [int(P[a]), int(P[b])]))
                    found = True
                    break
            if found:
                break
    if verbose:
        print(f"  k=3: {ntest} trios testados, {len(hits)} solucao(oes)",
              flush=True)
    return hits


def build_solution(code, remove_idx, add):
    out = [code[i] for i in range(len(code)) if i not in set(remove_idx)]
    out += list(add or [])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", default="results/football_M73.txt")
    ap.add_argument("--kmax", type=int, default=3)
    ap.add_argument("--k3limit", type=int, default=0)
    ap.add_argument("--out", default="results/football_M72.txt")
    a = ap.parse_args()

    if not os.path.exists(a.seed):
        print(f"falta {a.seed}; rode football_lns.py --M 73 antes")
        return 2
    code = load_code(a.seed)
    _, near = tables()
    ok, det = verify_pure(code)
    print(f"semente: {len(code)} palavras, verificador={ok} ({det})")
    if not ok:
        print("semente invalida; abortando")
        return 2
    print(f"bola={int(near[0].sum())}  mundo={NW}")

    for k in range(2, a.kmax + 1):
        print(f"\n=== vizinhanca: remover {k}, adicionar {k-1} "
              f"(total {len(code)-1})", flush=True)
        if k == 2:
            hits = try_k2(code, near)
        elif k == 3:
            hits = try_k3(code, near, limit=a.k3limit or None)
        else:
            print(f"  k={k} nao implementado")
            continue
        if not hits:
            print(f"  NEGATIVO EXATO: nenhum codigo de {len(code)-1} a distancia "
                  f"{k}-remove-{k-1}-add da semente")
            continue
        for h in hits[:5]:
            rem, add = h[:k], h[k] if len(h) > k else None
            sol = build_solution(code, rem, add)
            ok2, det2 = verify_pure(sol)
            print(f"  candidato rem={rem} add={add}: {len(sol)} palavras, "
                  f"verificador={ok2} -- {det2}")
            if ok2:
                with open(a.out, "w") as f:
                    f.write(f"q: {Q}\nn: {N}\nr: {R}\n")
                    for c in sol:
                        f.write(" ".join(map(str, word(c))) + "\n")
                json.dump({"size": len(sol), "verified": True, "detail": det2,
                           "from": a.seed, "remove": list(rem),
                           "add": list(add or [])},
                          open(a.out.replace(".txt", ".json"), "w"), indent=1)
                print(f"\nACHADO VERIFICADO: {len(sol)} palavras -> {a.out}")
                return 0
    print("\nsem solucao nesta vizinhanca")
    return 1


if __name__ == "__main__":
    sys.exit(main())
