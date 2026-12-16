"""SCORE INCREMENTAL CORRETO: O(n) por movimento em vez de O(n^2 log n).

TENTATIVA 1 (descartada, medida): 300 de 300 movimentos divergiram do score
completo, score negativo, e MAIS LENTO (52ms vs 15ms em n=75). O `reconstroi`
usava um truque com objeto `sub` que nao funcionava. Registro aqui porque
"ganho de velocidade" sem auditoria teria virado um bug mais rapido.

ESTRUTURA CORRETA (e o ponto matematico que a viabiliza):
  A chave normalizada (dx,dy,c) de uma reta e' UNICA e SIMETRICA:
  chave(p,q) == chave(q,p), porque a normalizacao de sinal canonico remove a
  ordem. Isso permite manter `chave -> conjunto de pontos` sem duplicar.

INVARIANTE:  score(estado) == soma sobre retas de C(|reta|,3)
             retas[k] tem sempre >= 2 pontos (senao a reta nao existe)
             por_ponto[p] contem toda chave cuja reta passa por p (pode ter
             obsoletas; o codigo tolera e limpa)

AUDITORIA: o score incremental tem de bater com o recalculado do zero depois de
CADA movimento, em milhares de movimentos. Sem isso, velocidade e' suspeita.
"""
import itertools
import sys
import time

import numpy as np


def _chave(p, q):
    """Chave normalizada e SIMETRICA da reta por p e q."""
    (x1, y1), (x2, y2) = p, q
    dx, dy = x2 - x1, y2 - y1
    g = np.gcd(abs(dx), abs(dy))
    dx, dy = int(dx // g), int(dy // g)
    if dx < 0 or (dx == 0 and dy < 0):
        dx, dy = -dx, -dy
    return (dx, dy, int(dy * x1 - dx * y1))


def _c3(k):
    return k * (k - 1) * (k - 2) // 6 if k >= 3 else 0


class No3:
    def __init__(self, n, pontos):
        self.n = n
        self.retas = {}
        self.por_ponto = {}
        self.score = 0
        self.pontos = []
        for p in pontos:
            self.add(p)

    def add(self, p):
        if p in self.pontos:
            return self.score
        ks = self.por_ponto.setdefault(p, set())
        for q in self.pontos:
            k = _chave(p, q)
            if k in ks:
                continue
            s = self.retas.get(k)
            if s is None:
                self.retas[k] = {p, q}
                ks.add(k)
                self.por_ponto.setdefault(q, set()).add(k)
                continue
            antes = len(s)
            s.add(p)
            ks.add(k)
            self.por_ponto.setdefault(q, set()).add(k)
            self.score += _c3(antes + 1) - _c3(antes)
        self.pontos.append(p)
        return self.score

    def remove(self, p):
        if p not in self.pontos:
            return self.score
        for k in list(self.por_ponto.get(p, ())):
            s = self.retas.get(k)
            if s is None or p not in s:
                continue
            antes = len(s)
            s.discard(p)
            self.score += _c3(antes - 1) - _c3(antes)
            if len(s) < 2:
                del self.retas[k]
                for r in list(s):
                    self.por_ponto.get(r, set()).discard(k)
        self.por_ponto[p] = set()
        self.pontos = [x for x in self.pontos if x != p]
        return self.score

    def troca(self, p, q):
        self.remove(p)
        self.add(q)
        return self.score


def score_completo(pontos):
    retas = {}
    for p, q in itertools.combinations(pontos, 2):
        k = _chave(p, q)
        s = retas.get(k)
        if s is None:
            retas[k] = {p, q}
        else:
            s.add(p)
            s.add(q)
    return sum(_c3(len(s)) for s in retas.values())


def pontos_de(pi, sigma):
    n = len(pi)
    return [(i, int(pi[i])) for i in range(n)] + \
           [(i, int(sigma[i])) for i in range(n)]


def inicial(n, rng):
    pi = np.arange(n)
    sigma = (np.arange(n) + 1) % n
    for i in range(n):
        if sigma[i] == pi[i]:
            j = (i + 1) % n
            sigma[i], sigma[j] = sigma[j], sigma[i]
    return pi.astype(np.int64), sigma.astype(np.int64)


if __name__ == "__main__":
    print("=" * 80)
    print("AUDITORIA: score incremental vs recalculado, a CADA movimento")
    print("=" * 80)
    rng = np.random.default_rng(0)
    tudo_ok = True
    for n in (10, 15, 30, 51, 75):
        pi, sg = inicial(n, rng)
        pts = pontos_de(pi, sg)
        est = No3(n, pts)
        inc0 = est.score
        ref0 = score_completo(pts)
        ok0 = inc0 == ref0
        if not ok0:
            tudo_ok = False
        div = 0
        t0 = time.time()
        MOV = 200
        for _ in range(MOV):
            presentes = set(est.pontos)
            # candidato livre: sorteia uma celula vazia
            for _try in range(50):
                i = int(rng.integers(0, n))
                j = int(rng.integers(0, n))
                if (i, j) not in presentes:
                    break
            else:
                continue
            q = (i, j)
            p = est.pontos[int(rng.integers(0, len(est.pontos)))]
            s_inc = est.troca(p, q)
            if s_inc != score_completo(est.pontos):
                div += 1
            if len(est.pontos) != 2 * n:
                div += 1000     # invariante de tamanho violado
        dt = time.time() - t0
        if div:
            tudo_ok = False
        print("  n=%2d inc0=%7d ref0=%7d %s | %d movs: %d divergencias, %6.1f us/mov"
              % (n, inc0, ref0, "OK" if ok0 else "FALHA", MOV, div,
                 1e6 * dt / MOV), flush=True)

    print("\n  VEREDITO: %s" % ("incremental CONFIAVEL" if tudo_ok
                               else "incremental INVALIDO -- nao usar"))
