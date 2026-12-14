"""Códigos de cobertura q-ários K_q(n,R) -- buscador + verificador independente.

CONTRATO
  O buscador (numpy, incremental) NUNCA decide. Toda construção candidata passa
  por verify(), que e' Python puro, enumera o espaco inteiro e nao compartilha
  uma linha com o buscador. Se verify() rejeitar, o candidato e' descartado.

POR QUE ESTE ALVO (filtro aplicado, docs/LICOES.md L118-L120)
  verificacao   enumeracao completa de q^n palavras: barata, deterministica,
                COMPLETA (nao ha' amostragem, nao ha' heuristica no veredito)
  espaco        imenso (escolha de M palavras em q^n)
  folga         tabela de Keri sem revisao desde nov/2011; Marosi (ago/2026)
                melhorou 83 celulas e registrou que nenhuma busca de limite
                superior esta' esgotada

CONTROLES OBRIGATORIOS antes de qualquer alegacao
  K_2(3,1)=2   K_2(4,1)=4   K_2(5,1)=7   K_3(3,1)=5   K_3(4,1)=9
  Se o pipeline nao reproduz estes, nada que ele disser vale.

Uso:
    python covering.py --control
    python covering.py --q 6 --n 8 --R 4 --M 166 --secs 300
"""
import argparse
import itertools
import json
import os
import sys
import time

import numpy as np


# =========================================================== VERIFICADOR ====
# Python puro. Enumera todas as palavras e confere cobertura por forca bruta.
# Nao importa numpy, nao conhece a representacao do buscador.

def verify(code, q, n, R, max_words=3_000_000):
    """Confere que `code` cobre Z_q^n com raio R.

    Retorna (ok, detail). Se q^n > max_words, recusa verificar (INCONCLUSIVO)
    em vez de fingir que verificou.
    """
    code = [tuple(int(x) for x in c) for c in code]
    if len(set(code)) != len(code):
        return False, "codewords repetidos"
    for c in code:
        if len(c) != n:
            return False, f"comprimento errado {c}"
        if any(not (0 <= x < q) for x in c):
            return False, f"simbolo fora de Z_{q}: {c}"
    total = q ** n
    if total > max_words:
        return None, (f"INCONCLUSIVO: q^n={total} > {max_words}, "
                      f"verificacao completa recusada")

    covered = set()
    for c in code:
        # todas as palavras dentro de distancia R de c: escolher quais posicoes
        # mudam (<= R) e, para cada uma, um valor diferente
        for k in range(0, R + 1):
            for pos in itertools.combinations(range(n), k):
                choices = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in itertools.product(*choices) if pos else [()]:
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
        if len(covered) == total:
            break
    if len(covered) == total:
        return True, (f"cobertura completa: {len(code)} palavras cobrem "
                      f"Z_{q}^{n} (={total}) com raio {R}")
    return False, (f"falta cobertura: {total - len(covered)} de {total} "
                   f"palavras nao cobertas")


def ball_size(q, n, R):
    from math import comb
    return sum(comb(n, i) * (q - 1) ** i for i in range(min(R, n) + 1))


# ============================================================== BUSCADOR ====
class Space:
    """Aritmetica vetorizada sobre Z_q^n."""

    def __init__(self, q, n, R):
        self.q, self.n, self.R = q, n, R
        self.N = q ** n
        self.pw = np.array([q ** k for k in range(n)], dtype=np.int64)
        self.W = np.zeros((self.N, n), dtype=np.uint8)
        idx = np.arange(self.N, dtype=np.int64)
        for k in range(n):
            self.W[:, k] = (idx // self.pw[k]) % q
        # mascara por (posicao, valor): True onde palavra[pos] == valor
        self.cmask = np.zeros((n, q, self.N), dtype=bool)
        for p in range(n):
            for v in range(q):
                self.cmask[p, v] = (self.W[:, p] == v)

    def to_idx(self, word):
        return int(sum(int(w) * int(p) for w, p in zip(word, self.pw)))

    def dist(self, word):
        d = np.zeros(self.N, dtype=np.int16)
        for p in range(self.n):
            d += self.cmask[p, int(word[p])] == False  # != e' vector de bool
        return d

    def dist_fast(self, word):
        d = (self.W != np.array(word, dtype=np.uint8)).sum(axis=1)
        return d.astype(np.int16)

    def coverage(self, code_words):
        cnt = np.zeros(self.N, dtype=np.int16)
        for w in code_words:
            cnt += (self.dist_fast(w) <= self.R)
        return cnt

    def move_delta(self, cnt, word, p, newv):
        """Delta exato de cobertura ao trocar a coordenada p de `word` por newv.

        d(w,c') = d(w,c) - [w_p = oldv] + [w_p = newv]. Como oldv != newv, uma
        palavra nao pode entrar e sair ao mesmo tempo: se w_p == oldv ela sai
        (d sobe 1), se w_p == newv ela entra (d desce 1), caso contrario nada
        muda. Portanto:
            saem = {w : d_old == R and w_p == oldv}
            entram = {w : d_new == R and w_p == newv}
        onde d_new = d_old - 1 apenas no conjunto w_p == newv.
        """
        oldv = int(word[p])
        assert oldv != newv, "movimento nulo"
        d_old = self.dist_fast(word)
        in_old = self.cmask[p, oldv]          # w_p == oldv
        in_new = self.cmask[p, newv]          # w_p == newv

        leave = in_old & (d_old == self.R)
        # para w com w_p == newv, d_new = d_old - 1
        enter = in_new & ((d_old - 1) == self.R)

        cnt_after = cnt - leave
        gained = int(((cnt_after == 0) & leave).sum())
        cnt_after = cnt_after + enter
        lost = int(((cnt_after == 1) & enter).sum())
        return lost - gained, cnt_after


def focused_search(q, n, R, M, secs, seed=0, start=None, log=print):
    """Busca local focada: escolhe palavra descoberta, tenta mover codeword
    que esta' a distancia R+1 dela um passo na direcao dela."""
    sp = Space(q, n, R)
    rng = np.random.default_rng(seed)

    if start is not None and len(start) == M:
        code = [tuple(int(x) for x in c) for c in start]
    else:
        seen = set()
        code = []
        while len(code) < M:
            w = tuple(int(x) for x in rng.integers(0, q, n))
            if w not in seen:
                seen.add(w)
                code.append(w)

    cnt = sp.coverage(code)
    uncovered = int((cnt == 0).sum())
    best = uncovered
    best_code = list(code)
    t0 = time.time()
    it = 0
    stall = 0

    while time.time() - t0 < secs and uncovered > 0:
        it += 1
        unc_idx = np.flatnonzero(cnt == 0)
        u = sp.W[int(unc_idx[int(rng.integers(0, len(unc_idx)))])]

        # codewords a distancia exatamente R+1 de u (ou os mais proximos)
        dists = [int((np.array(c, dtype=np.uint8) != u).sum()) for c in code]
        cand_ids = [i for i, d in enumerate(dists) if d == R + 1]
        if not cand_ids:
            m = min(dists)
            cand_ids = [i for i, d in enumerate(dists) if d == m]

        best_move = None
        best_delta = 0
        for i in cand_ids:
            c = code[i]
            for p in range(n):
                if c[p] == u[p]:
                    continue
                delta, _ = sp.move_delta(cnt, c, p, int(u[p]))
                if delta < best_delta or (delta == best_delta and best_move is None):
                    best_delta = delta
                    best_move = (i, p, int(u[p]))
                if best_delta < 0:
                    break
            if best_delta < -3:
                break

        if best_move is None or best_delta >= 0:
            # estagnou: recoloca um codeword aleatorio sobre a palavra descoberta
            i = int(rng.integers(0, M))
            newc = tuple(int(x) for x in u)
            if newc in code:
                stall += 1
                if stall > 200:
                    break
                continue
            # recomputa cnt removendo a bola antiga e somando a nova
            old = code[i]
            cnt -= (sp.dist_fast(old) <= R)
            cnt += (sp.dist_fast(newc) <= R)
            code[i] = newc
            uncovered = int((cnt == 0).sum())
        else:
            i, p, v = best_move
            _, cnt = sp.move_delta(cnt, code[i], p, v)
            nc = list(code[i]); nc[p] = v
            code[i] = tuple(nc)
            uncovered = int((cnt == 0).sum())

        if uncovered < best:
            best, best_code = uncovered, list(code)
            stall = 0
            log(f"    it={it} t={time.time()-t0:.0f}s descobertas={uncovered}")

    return {"code": best_code, "uncovered": best, "iters": it,
            "seconds": round(time.time() - t0, 1), "M": M}


def _worker(a):
    return focused_search(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--q", type=int, default=6)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--R", type=int, default=4)
    ap.add_argument("--M", type=int, default=None)
    ap.add_argument("--secs", type=float, default=120)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.control:
        print("CONTROLES")
        ok_all = True
        known = [((2, 3, 1), 2), ((2, 4, 1), 4), ((2, 5, 1), 7),
                 ((3, 3, 1), 5), ((3, 4, 1), 9)]
        for (q, n, R), K in known:
            print(f"  K_{q}({n},{R}) conhecido = {K}", flush=True)
            res = focused_search(q, n, R, K, secs=20, seed=1, log=lambda *_: None)
            good, det = verify(res["code"], q, n, R)
            print(f"    busca: descobertas={res['uncovered']} "
                  f"({res['seconds']}s)  verificador={good}  {det[:80]}", flush=True)
            ok_all &= bool(good)
            # e M-1 deve ser impossivel (senao o controle nao discrimina)
            if K > 1:
                r2 = focused_search(q, n, R, K - 1, secs=20, seed=2,
                                    log=lambda *_: None)
                g2, _ = verify(r2["code"], q, n, R)
                print(f"    M-1={K-1}: verificador={g2} "
                      f"(esperado nao-verificar)  descobertas={r2['uncovered']}",
                      flush=True)
                ok_all &= (g2 is not True)
        print("  CONTROLES:", "PASS" if ok_all else "FAIL")
        sys.exit(0 if ok_all else 1)

    bs = ball_size(args.q, args.n, args.R)
    N = args.q ** args.n
    M = args.M or -(-N // bs)
    print(f"K_{args.q}({args.n},{args.R})  |espaco|={N}  |bola|={bs}  "
          f"sphere-covering={M}  alvo M={M}  {args.secs}s", flush=True)
    if N > 5_000_000:
        print("AVISO: q^n grande, busca pode ser lenta", flush=True)

    res = focused_search(args.q, args.n, args.R, M, args.secs, seed=args.seed)
    print(f"\ndescobertas={res['uncovered']}  iters={res['iters']}  "
          f"{res['seconds']}s", flush=True)
    ok, det = verify(res["code"], args.q, args.n, args.R)
    print(f"VERIFICADOR: {ok} -- {det}")

    os.makedirs("results", exist_ok=True)
    out = args.out or f"results/covering_q{args.q}_n{args.n}_R{args.R}_M{M}.json"
    json.dump({"q": args.q, "n": args.n, "R": args.R, "M": M,
               "uncovered": res["uncovered"], "iters": res["iters"],
               "seconds": res["seconds"], "verified": ok, "detail": det,
               "sphere_covering": -(-N // bs),
               "code": res["code"]}, open(out, "w"), indent=1)
    print(f"salvo em {out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
