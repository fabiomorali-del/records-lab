"""Busca TABU sobre orbitas rct4 -- mecanismo DIFERENTE do CDCL (L208).

POR QUE ESTE ARQUIVO EXISTE (regra 21: nomear o escopo antes de somar evidencia):
  O CDCL saturado roda ha horas em n=75 sem veredito. Todos os meus testes de
  otimalidade ate aqui sao LOCAIS numa unica bacia (CDCL com o mesmo encoding).
  Este arquivo e' a tentativa de uma BACIA DIFERENTE, para que o "n=75 nao fecha"
  nao seja um artfato de um unico metodo.

REPRESENTACAO (derivada em L201, validada em L202/L204/L207):
  Em rct4 com n impar e |S| = 2n:
    37 orbitas rot4 de tamanho 4 (fora das diagonais)
  + exatamente 2 celulas nas diagonais.
  A configuracao e' um SUBCONJUNTO de 37 orbitas + 2 celulas diagonais. Movimento
  = troca uma orbita (ou uma celula diagonal) por outra. O tamanho e' INVARIANTE
  POR CONSTRUCAO (37+2 pontos fixos => sempre 150), entao o otimizador so' pode
  violar a condicao de reta -- nunca a cardinalidade. Isso evita o modo de falha
  da L196/L197 (CNF enfraquecido).

AUDITORIA OBRIGATORIA (regra 25c / L195): o score incremental tem de bater com o
  recalculado do zero a cada movimento, e o tamanho tem de ficar 150. Sem isso o
  resultado e' ruido. Este arquivo aborta se a auditoria falhar.

ESCOPO (regra 21): rct4 e' SUBCONJUNTO. Achar 150 pontos => limite inferior
  valido, e como 150 = upper bound publicado, fecha o valor. Nao achar =>
  inconclusivo sobre o espaco total. Nada aqui prova impossibilidade.

CONTROLE (regra 4): n=27, 29, 31 tem solucao rct4 DOCUMENTADA. Se a busca tabu
  nao acha 2n ali, ela e' fraca e n=75 nao vale nada. O controle roda primeiro.
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_incr import No3, score_completo
from verified.no3_rct4 import nas_diagonais
from verified.no3_orbita import orbitas


class Tabu:
    def __init__(self, n, rng):
        self.n = n
        self.rng = rng
        self.off, self.diag = orbitas(n)
        self.k_off = (2 * n - 2) // 4          # 37 em n=75
        assert 4 * self.k_off + 2 == 2 * n
        self.sel_off = set(rng.choice(len(self.off), self.k_off, replace=False).tolist())
        self.sel_diag = set(rng.choice(len(self.diag), 2, replace=False).tolist())
        self.est = No3(n, self.pontos())

    def pontos(self):
        pts = []
        for k in self.sel_off:
            pts.extend(self.off[k])
        for k in self.sel_diag:
            pts.append(self.diag[k])
        return pts

    def tamanho_ok(self):
        return len(self.est.pontos) == 2 * self.n

    def move_diag(self, k_out, k_in):
        p = self.diag[k_out]
        q = self.diag[k_in]
        self.sel_diag.discard(k_out)
        self.sel_diag.add(k_in)
        self.est.troca(p, q)

    def move_off(self, k_out, k_in):
        """Troca a orbita k_out pela k_in: 4 celulas saem, 4 entram."""
        saem = self.off[k_out]
        entram = self.off[k_in]
        self.sel_off.discard(k_out)
        self.sel_off.add(k_in)
        for p in saem:
            self.est.remove(p)
        for q in entram:
            self.est.add(q)


def busca(n, iters, tenure=20, seed=0, audita=True, log=None):
    rng = np.random.default_rng(seed)
    T = Tabu(n, rng)
    tabu_off = {}
    tabu_diag = {}
    melhor = T.est.score
    melhor_estado = (set(T.sel_off), set(T.sel_diag))
    t0 = time.time()
    sem_melhora = 0

    for it in range(iters):
        # ---- candidatos: trocar 1 orbita por 1 fora (amostra) + diagonais
        cand = []
        for _ in range(8):
            k_out = int(rng.choice(list(T.sel_off)))
            for _ in range(12):
                k_in = int(rng.integers(0, len(T.off)))
                if k_in not in T.sel_off:
                    break
            else:
                continue
            if tabu_off.get(k_in, -1) > it and T.est.score < melhor:
                continue
            cand.append(("off", k_out, k_in))
        for _ in range(3):
            d_out = int(rng.choice(list(T.sel_diag)))
            for _ in range(12):
                d_in = int(rng.integers(0, len(T.diag)))
                if d_in not in T.sel_diag:
                    break
            else:
                continue
            if tabu_diag.get(d_in, -1) > it and T.est.score < melhor:
                continue
            cand.append(("diag", d_out, d_in))

        best = None
        best_s = None
        for tipo, a, b in cand:
            if tipo == "off":
                saem, entram = T.off[a], T.off[b]
                for p in saem:
                    T.est.remove(p)
                for q in entram:
                    T.est.add(q)
                s = T.est.score
                for q in entram:
                    T.est.remove(q)
                for p in saem:
                    T.est.add(p)
            else:
                p, q = T.diag[a], T.diag[b]
                T.est.troca(p, q)
                s = T.est.score
                T.est.troca(q, p)
            if best_s is None or s < best_s:
                best_s, best = s, (tipo, a, b)

        if best is None:
            break
        tipo, a, b = best
        if tipo == "off":
            T.move_off(a, b)
            tabu_off[a] = it + tenure
        else:
            T.move_diag(a, b)
            tabu_diag[a] = it + tenure

        if audita:
            ref = score_completo(T.est.pontos)
            if ref != T.est.score:
                raise AssertionError(
                    "AUDITORIA FALHOU it=%d: incremental %d vs completo %d"
                    % (it, T.est.score, ref))
            if not T.tamanho_ok():
                raise AssertionError("tamanho != 2n em it=%d" % it)

        if T.est.score < melhor:
            melhor = T.est.score
            melhor_estado = (set(T.sel_off), set(T.sel_diag))
            sem_melhora = 0
        else:
            sem_melhora += 1
        if log and (it % log == 0 or T.est.score == 0):
            print("  it=%5d score=%6d melhor=%6d (%.1fs)"
                  % (it, T.est.score, melhor, time.time() - t0), flush=True)
        if T.est.score == 0:
            break
        if sem_melhora > iters // 2:
            break

    # reconstroi o melhor estado e verifica
    T.sel_off, T.sel_diag = melhor_estado
    pts = T.pontos()
    return pts, melhor, time.time() - t0


if __name__ == "__main__":
    print("=" * 78)
    print("TABU sobre orbitas rct4 -- controle contra gabarito externo primeiro")
    print("=" * 78)
    for n in (27, 29, 31):
        achou = False
        for seed in range(4):
            pts, melhor, dt = busca(n, 4000, seed=seed, log=2000)
            if melhor == 0:
                from verified.no3_verifica import verifica
                ok, conds = verifica(pts, n)
                ndiag = sum(1 for (i, j) in pts if nas_diagonais(i, j, n))
                print("  n=%2d seed=%d ACHOU score=0 pts=%d verif=%s diag=%d %.1fs"
                      % (n, seed, len(pts), "VALIDO" if ok else "INVALIDO",
                         ndiag, dt), flush=True)
                achou = True
                break
            print("  n=%2d seed=%d melhor=%d %.1fs" % (n, seed, melhor, dt), flush=True)
        if not achou:
            print("  n=%2d NAO ACHOU em 4 seeds  <-- comparar: exato e' 63-1021s"
                  % n, flush=True)
