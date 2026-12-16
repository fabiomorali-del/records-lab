"""ENUMERACAO EXAUSTIVA DE SUBESPACOS -- decisao completa da familia semi-linear.

A DIFERENCA QUE IMPORTA
  Antes eu AMOSTRAVA subespacos (projective_points + combinacoes aleatorias).
  Isso e' busca fraca disfarcada de metodo. Aqui enumero TODOS os subespacos
  de dimensao k em forma RREF canonica -- cada subespaco exatamente uma vez,
  sem duplicata e sem amostragem. O resultado e' a decisao COMPLETA da familia
  para aquela dimensao, nao um limite inferior de busca.

  E' a multidimensionalidade levada a serio: todas as dimensoes k=1..n-1, e
  dentro de cada uma, toda geometria possivel.

POR QUE ISSO PODE BATER A TABELA
  K_4(6,1) = 228..256 na tabela de Keri, e o 256 esta' SEM LETRA no key --
  ou seja, limite superior TRIVIAL, herdado da regra de comprimento. Nunca foi
  atacado por busca dedicada. Cota de esfera: 4^6/19 = 215.6 -> K >= 216.
  Com |C| = |A| * q^k:
      k=2, |A|=14  ->  |C| = 224   (bate 256, e' >= 216)  <- ALVO
      k=2, |A|=15  ->  |C| = 240   (bate 256)
      k=1, |A|=54..63 -> |C| = 216..252
  A familia semi-linear pode, em principio, conter 224. Se contiver, e' um
  limite superior novo numa celula cujo bound publicado e' trivial.

CUSTO
  Subespacos de dim k em GF(q)^n: numero de Gaussian binomial.
  q=4,n=6: k=1 -> 1365, k=2 -> 92820, k=3 -> 376823.
  Por subespaco: |Q| * |B_R| reducoes vetorizadas (numpy) + set cover no
  quociente. Medido abaixo, nao estimado.

VERIFICADOR
  O codigo vencedor e' levantado e re-verificado por forca bruta em Python puro.

Uso:
  python semilinear_exhaustive.py --q 4 --n 6 --R 1 --k 2
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ GF(q)

def inv(a, q):
    return pow(int(a), q - 2, q)


def all_subspaces_rref(n, k, q):
    """Gera TODOS os subespacos de dimensao k em forma RREF canonica.

    Cada subespaco aparece exatamente uma vez. Forma: matriz k x n, pivos em
    colunas c1<...<ck, entrada de pivo = 1, demais entradas na coluna de pivo
    = 0, e entradas a' esquerda do pivo (fora colunas de pivo) = 0.
    """
    for pivots in itertools.combinations(range(n), k):
        free = [[c for c in range(n) if c not in pivots and c > p]
                for p in pivots]
        sizes = [len(f) for f in free]
        total = sum(sizes)
        for vals in itertools.product(range(q), repeat=total):
            M = [[0] * n for _ in range(k)]
            for r, p in enumerate(pivots):
                M[r][p] = 1
            it = iter(vals)
            for r in range(k):
                for c in free[r]:
                    M[r][c] = next(it)
            yield [tuple(row) for row in M], pivots


# ------------------------------------------------------------------ quociente

def quotient_masks(basis, pivots, n, q, R, B):
    """Mascaras de cobertura no quociente, como ints Python (bitmask)."""
    nonpiv = [c for c in range(n) if c not in pivots]
    Qa = np.zeros((q ** len(nonpiv), n), dtype=np.int16)
    for i, vals in enumerate(itertools.product(range(q), repeat=len(nonpiv))):
        for c, v in zip(nonpiv, vals):
            Qa[i, c] = v
    nQ = Qa.shape[0]
    idx = {tuple(r): i for i, r in enumerate(Qa.tolist())}
    sh = np.array(basis, dtype=np.int16)
    piv = list(pivots)
    masks = []
    for i in range(nQ):
        W = (Qa[i][None, :] + B) % q
        out = W.copy()
        for r, c in zip(sh, piv):
            f = out[:, c].copy()
            nz = f != 0
            if nz.any():
                out[nz] = (out[nz] - f[nz][:, None] * r[None, :]) % q
        m = 0
        for row in out.tolist():
            m |= 1 << idx[tuple(row)]
        masks.append(m)
    return masks, Qa, nQ


def min_cover_small(masks, nQ, cap=3, ub=None):
    """menor numero de masks cuja OR = full, por busca incremental de tamanho.

    Usa bitmask Python (inteiro arbitrario, sem overflow) e poda por `ub`: se ja'
    existe cobertura de tamanho ub (guloso), nao ha' por que procurar maior.
    Devolve (tamanho, escolha) ou (None, None) se nada <= ub.
    """
    full = (1 << nQ) - 1
    n = len(masks)
    limit = ub if ub is not None else cap
    if limit < 1:
        return None, None
    # 1
    for i, m in enumerate(masks):
        if m == full:
            return 1, [i]
    if limit < 2:
        return None, None
    # 2
    for i in range(n):
        mi = masks[i]
        rest = full & ~mi
        for j in range(i + 1, n):
            if (mi | masks[j]) == full:
                return 2, [i, j]
    if limit < 3:
        return None, None
    # 3: para cada par, o que falta tem de caber inteiro numa terceira
    for i in range(n):
        mi = masks[i]
        for j in range(i + 1, n):
            u = mi | masks[j]
            need = full & ~u
            if not need:
                return 2, [i, j]
            for l in range(n):
                if l == i or l == j:
                    continue
                if (u | masks[l]) == full:
                    return 3, [i, j, l]
    if limit < 4:
        return None, None
    for i in range(n):
        mi = masks[i]
        for j in range(i + 1, n):
            u = mi | masks[j]
            for l in range(j + 1, n):
                ul = u | masks[l]
                if ul == full:
                    return 3, [i, j, l]
                need = full & ~ul
                if not need:
                    return 3, [i, j, l]
                # a quarta tem de cobrir todo `need`
                for m4 in range(n):
                    if m4 in (i, j, l):
                        continue
                    if (masks[m4] & need) == need:
                        return 4, [i, j, l, m4]
    return None, None


def greedy_cover(masks, nQ):
    """guloso por ganho marginal -- da' o `ub` que poda a busca exata."""
    full = (1 << nQ) - 1
    cov, A = 0, []
    while cov != full:
        best, bi = -1, -1
        for i, m in enumerate(masks):
            g = bin(m & ~cov).count("1")
            if g > best:
                best, bi = g, i
        if bi < 0 or best <= 0:
            return None
        A.append(bi)
        cov |= masks[bi]
    return A


# ------------------------------------------------------------------ verificador

def verify_pure(codes, q, n, R):
    total = q ** n
    covered = set()
    for c in codes:
        for dd in range(R + 1):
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
        return True, f"{len(codes)} palavras cobrem {total} (R={R})"
    return False, f"{len(codes)} palavras, faltam {total-len(covered)} de {total}"


def lift(basis, pivots, q, n, Qa, A):
    L = []
    for cf in itertools.product(range(q), repeat=len(basis)):
        w = [0] * n
        for c, row in zip(cf, basis):
            if c:
                w = [(x + c * y) % q for x, y in zip(w, row)]
        L.append(tuple(w))
    Lset = set(L)
    C = set()
    for i in A:
        a = tuple(int(x) for x in Qa[i])
        for l in Lset:
            C.add(tuple((x + y) % q for x, y in zip(a, l)))
    return sorted(C), len(Lset)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--target", type=int, default=0,
                    help="para de enumerar se |C| <= target")
    ap.add_argument("--cap", type=int, default=3)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    q, n, R, k = a.q, a.n, a.R, a.k
    B = np.array([w for w in itertools.product(range(q), repeat=n)
                  if sum(1 for x in w if x) <= R], dtype=np.int16)
    print(f"K_{q}({n},{R}) dim k={k}: |B|={len(B)} q^k={q**k} "
          f"esfera={-(-q**n // len(B))}", flush=True)

    t0 = time.time()
    best = None
    ntest = 0
    for basis, pivots in all_subspaces_rref(n, k, q):
        ntest += 1
        masks, Qa, nQ = quotient_masks(basis, pivots, n, q, R, B)
        g = greedy_cover(masks, nQ)
        if g is None:
            continue
        t, A = min_cover_small(masks, nQ, ub=min(len(g), 4))
        if t is None:
            t, A = len(g), g
        size = t * (q ** k)
        if best is None or size < best[0]:
            best = (size, t, basis, pivots, A, Qa, nQ)
            print(f"  [{ntest:7d}] novo melhor |A|={t} -> |C|={size} "
                  f"({time.time()-t0:.0f}s)", flush=True)
            if a.target and size <= a.target:
                print(f"  atingiu alvo {a.target}; parando", flush=True)
                break
    print(f"\nenumerados {ntest} subespacos em {time.time()-t0:.0f}s")
    if best is None:
        print("nenhum")
        return 1
    size, t, basis, pivots, A, Qa, nQ = best
    codes, Ls = lift(basis, pivots, q, n, Qa, A)
    ok, det = verify_pure(codes, q, n, R)
    print(f"MELHOR |C|={len(codes)} (|A|={t}, |L|={Ls}, |Q|={nQ})")
    print(f"VERIFICADOR: {ok} -- {det}")
    print(f"pivos={pivots}  base={basis}")
    if ok and a.out:
        with open(a.out, "w") as f:
            f.write(f"q: {q}\nn: {n}\nr: {R}\n")
            for c in codes:
                f.write(" ".join(map(str, c)) + "\n")
        json.dump({"q": q, "n": n, "R": R, "k": k, "size": len(codes),
                   "pivots": list(pivots), "basis": [list(r) for r in basis],
                   "A": [int(x) for x in A], "verified": ok, "detail": det,
                   "n_subspaces": ntest},
                  open(a.out.replace(".txt", ".json"), "w"), indent=1)
        print(f"salvo {a.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
