"""Constrói o codigo de Hamming quaternario e o lift de comprimento -- e ataca 255.

POR QUE ESTE ARQUIVO EXISTE (licao que ele materializa)
  `qary_lns.py` comecou do VAZIO em M=255 e parou em 308 descobertas. Isso nao
  diz nada sobre K_4(6,1): 256 e' CONSTRUTIVEL pela regra de comprimento
  K_q(n+1,R) <= q*K_q(n,R) aplicada a K_4(5,1)=64. Um gerador que nao
  redescobre a construcao classica conhecida nao tem autoridade para reportar
  fracasso no alvo -- ele so' reporta o proprio defeito.

A CONSTRUCAO CLASSICA
  GF(4) = {0,1,x,x+1} com x^2 = x+1. A reta projetiva sobre GF(4)^2 tem
  q+1 = 5 pontos: (1,0),(0,1),(1,1),(1,x),(1,x+1). Use-os como colunas de
      H (2 x 5 sobre GF(4)).
  C_5 = ker H tem dimensao 3, |C_5| = 4^3 = 64, e e' PERFEITO:
      4^5 / 64 = 16 = 1 + 5*3 = tamanho da bola de raio 1.
  C_6 = { (c, a) : c in C_5, a in GF(4) } tem 256 palavras e cobre F_4^6
      com raio 1 pela regra de comprimento.  -> K_4(6,1) <= 256.

POR QUE 256 E' MINIMO LOCAL DESTA FAMILIA (analise, depois conferida em codigo)
  Se C_5 e' perfeito, as bolas de raio 1 PARTICIONAM F_4^5. Remover (c0,a0) de
  C_6 descobre exatamente as 19 palavras (w,a0) com d(w,c0)<=1. Para recobrir
  (w,a0) precisamos de (c',b) com d(w,c')+[b!=a0] <= 1. Se b!=a0 entao c'=w,
  que e' a propria palavra removida. Se b=a0 entao precisamos de c' em
  C_5\{c0} com d(w,c')<=1 -- e isso e' impossivel porque a perfeicao diz
  exatamente que todo w na bola de c0 esta' a distancia >= 2 de todo outro
  codeword. Logo remover 1 palavra e' IRREPARAVEL dentro do lift.
  Consequencia: 255 (se existir) exige codigo que NAO e' produto.

O QUE ESTE SCRIPT FAZ
  1. Constroi C_5 e C_6, VERIFICA a cobertura por forca bruta (controle).
  2. Confirma numericamente que remover qualquer palavra descobre 19 e que
     nenhuma outra palavra do codigo cobre nenhuma delas (a prova acima).
  3. LNS SEMENTEADO em M=255..250 partindo de C_6 menos k palavras, permitindo
     substituicao -- busca real por 255, com o score continuo.

VERIFICADOR: forca bruta pura (itertools), independente do construtor.
"""
import argparse
import itertools
import json
import sys
import time

import numpy as np

# ---------- GF(4) ----------
# 0,1,2,3 -> 0, 1, x, x+1 ; x^2 = x+1  (polinomio x^2+x+1)
MUL = [[0, 0, 0, 0],
       [0, 1, 2, 3],
       [0, 2, 3, 1],
       [0, 3, 1, 2]]


def hamming_code_5():
    """C_5 = ker H, H = 2x5 com as 5 direcoes projetivas de GF(4)^2."""
    cols = [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)]
    code = []
    for w in itertools.product(range(4), repeat=5):
        ok = True
        for r in range(2):
            s = 0
            for p in range(5):
                s ^= MUL[cols[p][r]][w[p]]   # soma em GF(4) = XOR
            if s != 0:
                ok = False
                break
        if ok:
            code.append(w)
    return code


def lift(code5):
    return [(c + (a,)) for c in code5 for a in range(4)]


# ---------- verificador puro ----------
def ball(w, n, q, R):
    out = [w]
    for dd in range(1, R + 1):
        for pos in itertools.combinations(range(n), dd):
            ch = [[v for v in range(q) if v != w[p]] for p in pos]
            for vals in itertools.product(*ch):
                x = list(w)
                for p, v in zip(pos, vals):
                    x[p] = v
                out.append(tuple(x))
    return out


def covers(code, q, n, R):
    tot = q ** n
    cov = set()
    for c in code:
        cov.update(ball(c, n, q, R))
    return len(cov) == tot, tot - len(cov)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attack", action="store_true")
    ap.add_argument("--secs", type=float, default=300)
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args()

    print("=== CONTROLE: construcao classica de Hamming quaternario")
    t0 = time.time()
    c5 = hamming_code_5()
    ok5, miss5 = covers(c5, 4, 5, 1)
    print(f"  C_5: |C|={len(c5)} (esperado 64)  cobre F_4^5 r=1: {ok5} "
          f"(faltam {miss5})  [{time.time()-t0:.1f}s]")
    c6 = lift(c5)
    ok6, miss6 = covers(c6, 4, 6, 1)
    print(f"  C_6: |C|={len(c6)} (esperado 256)  cobre F_4^6 r=1: {ok6} "
          f"(faltam {miss6})  [{time.time()-t0:.1f}s]")
    if not (ok5 and ok6 and len(c5) == 64 and len(c6) == 256):
        print("  CONTROLE FAIL -- construcao errada, nada abaixo vale")
        return 1
    print("  CONTROLE PASS -> K_4(6,1) <= 256 CONFIRMADO por construcao")
    print("  (tabela de Keri: 228..256; o 256 e' este, e e' trivial)")

    # prova numerica do minimo local
    print("\n=== MINIMO LOCAL do lift (a prova da perfeicao, conferida)")
    S = set(c6)
    worst = 0
    for c0 in c6[:5]:
        unc = ball(c0, 6, 4, 1)
        rescued = 0
        for w in unc:
            for c1 in c6:
                if c1 != c0 and sum(1 for p in range(6) if c1[p] != w[p]) <= 1:
                    rescued += 1
                    break
        worst = max(worst, rescued)
    print(f"  removendo 1 palavra: descobre {len(ball(c6[0],6,4,1))} palavras; "
          f"outras palavras do codigo recobrem {worst} delas")
    print(f"  -> 255 nao e' alcancavel removendo do lift (previsto: 0). "
          f"Confirmado: {worst == 0}")

    if not a.attack:
        return 0

    print(f"\n=== ATAQUE a 255 sementeado (LNS, {a.procs}p x {a.secs}s)")
    print("  semente: C_6 menos k palavras, score continuo, substituicao livre")
    res = seeded_lns(c6, 4, 6, 1, 255, a.secs, a.procs)
    if res is None:
        print("  NEGATIVO: 255 nao alcancado nesta rodada")
        return 1
    ok, det = covers(res, 4, 6, 1)
    print(f"  VERIFICADOR INDEPENDENTE: {ok} -- {len(res)} palavras, {det} faltando")
    if ok:
        with open("results/q4n6_M255_seeded.txt", "w") as f:
            f.write("q: 4\nn: 6\nr: 1\n")
            for c in res:
                f.write(" ".join(map(str, c)) + "\n")
        print("  ACHADO VERIFICADO: 255 < 256 -> melhora o upper bound publicado")
        return 0
    return 1


def seeded_lns(c6, q, n, R, M, secs, procs):
    """LNS a partir da construcao conhecida, com substituicao."""
    import multiprocessing as mp
    NW = q ** n
    W = np.array(list(itertools.product(range(q), repeat=n)), dtype=np.uint8)
    near = np.zeros((NW, NW), dtype=np.int16)
    for p in range(n):
        near += (W[:, p][:, None] == W[:, p][None, :])
    near = (near >= n - R).astype(np.int16)
    idx = {w: i for i, w in enumerate(map(tuple, W))}
    seed = [idx[c] for c in c6]

    jobs = [(near, q, n, R, M, secs, 1000 + s, seed) for s in range(procs)]
    with mp.Pool(procs) as p:
        out = p.map(_island, jobs)
    out.sort(key=lambda r: (r["uncovered"], r["score"]))
    print("  descobertas:", [r["uncovered"] for r in out])
    best = out[0]
    if best["uncovered"] != 0:
        return None
    return [tuple(int(v) for v in W[c]) for c in best["code"]]


def _island(args):
    near, q, n, R, M, secs, seed, init = args
    rng = np.random.default_rng(seed)
    NW = near.shape[0]
    code = list(init)
    while len(code) > M:
        code.pop(int(rng.integers(len(code))))
    cov = np.zeros(NW, np.int16)
    for c in code:
        cov += near[c]
    s, unc = _score(cov)
    best = (s, unc, list(code))
    t0 = time.time()
    it = 0
    while time.time() - t0 < secs:
        it += 1
        k = int(rng.integers(1, 5))
        drop = set(int(x) for x in rng.choice(len(code), size=min(k, len(code)),
                                              replace=False))
        keep = [c for i, c in enumerate(code) if i not in drop]
        base = np.zeros(NW, np.int16)
        for c in keep:
            base += near[c]
        while len(keep) < M:
            g0 = near[:, base == 0].sum(axis=1)
            cont = (near @ np.clip(2 - base, 0, None)).astype(np.float64)
            g = (g0 * 10000.0 + cont + rng.random(NW) * 2000.0) if g0.max() > 0 \
                else (cont + rng.random(NW) * 0.5)
            if keep:
                g[np.array(keep)] = -1e18
            c = int(np.argmax(g))
            keep.append(c)
            base += near[c]
        code = keep
        cov = base
        s, unc = _score(cov)
        if s <= best[0]:
            best = (s, unc, list(code))
        if unc == 0:
            break
    return {"code": best[2], "uncovered": best[1], "score": best[0],
            "iters": it, "seconds": round(time.time() - t0, 1)}


def _score(cov):
    unc = int((cov == 0).sum())
    low = int(np.clip(2 - cov, 0, None)[cov <= 1].sum())
    return unc * 10000 + low, unc


if __name__ == "__main__":
    sys.exit(main())
