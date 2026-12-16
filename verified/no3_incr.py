"""SCORE INCREMENTAL: O(1) por movimento em vez de O(n^2).

DIAGNOSTICO (L194): `score_vec` leva 15ms em n=75. 1M movimentos = 4 horas.
Mas um movimento troca DOIS pontos; so' as retas que passam por esses pontos
mudam. Manter o mapa reta->conjunto-de-pontos e atualizar localmente custa
O(#retas por celula) ~ 35 em n=75.

ESTRUTURA (esta e' a parte que importa):
  - reta_id[(dx,dy,c)] = indice inteiro
  - pontos_da_reta[rid] = conjunto de pontos (ou bitset)
  - score = soma de C(k,3) sobre retas, mantido INCREMENTAL
  - move: remove p de todas as retas por p, adiciona q; atualiza score so'
    nas retas afetadas (as de p e as de q)

CORRECAO OBRIGATORIA: o score incremental tem de bater com o score completo
recalculado depois de CADA movimento, em milhares de movimentos aleatorios.
Sem isso o ganho de velocidade pode ser um bug mais rapido.

REPRESENTACAO DO OBJETO: par de permutacoes (pi, sigma) -- validade por linha
e coluna automatica (L191). Um movimento = transposicao em pi ou sigma.
"""
import itertools
import sys
import time

import numpy as np


class No3:
    """Estado incremental para o problema no-three-in-line."""

    def __init__(self, n):
        self.n = n
        self.retas = {}          # (dx,dy,c) -> set de pontos
        self.score = 0
        # indice: ponto -> lista de chaves de reta que passam por ele
        self.por_ponto = {}

    # ---------------------------------------------------------------- retas --
    def _chave(self, p, q):
        (x1, y1), (x2, y2) = p, q
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx, dy = int(dx // g), int(dy // g)
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        return (dx, dy, int(dy * x1 - dx * y1))

    def _contrib(self, k):
        return k * (k - 1) * (k - 2) // 6 if k >= 3 else 0

    def _add_ponto(self, p):
        """Adiciona p a todas as retas que passam por ele e atualiza score."""
        for q in self.pontos_atuais:
            if q == p:
                continue
            k = self._chave(p, q)
            s = self.retas.get(k)
            if s is None:
                self.retas[k] = {p, q}
                self.por_ponto.setdefault(p, []).append(k)
                self.por_ponto.setdefault(q, []).append(k)
                continue
            if p in s:
                continue
            antigo = len(s)
            s.add(p)
            if q not in self.por_ponto.setdefault(p, []):
                pass
            # registra a chave para p (uma vez por reta)
            if k not in self.por_ponto.setdefault(p, []):
                self.por_ponto[p].append(k)
            self.score += self._contrib(antigo + 1) - self._contrib(antigo)

    def _remove_ponto(self, p):
        """Remove p das retas e atualiza score."""
        for k in list(self.por_ponto.get(p, [])):
            s = self.retas.get(k)
            if s is None or p not in s:
                continue
            antigo = len(s)
            s.discard(p)
            self.score += self._contrib(antigo - 1) - self._contrib(antigo)
            if len(s) < 2:
                del self.retas[k]
                for r in list(s):
                    try:
                        self.por_ponto[r].remove(k)
                    except (KeyError, ValueError):
                        pass
        self.por_ponto[p] = []

    def reconstroi(self, pontos):
        """Recalcula tudo do zero (para auditoria)."""
        self.retas = {}
        self.por_ponto = {}
        self.score = 0
        pts = list(pontos)
        self.pontos_atuais = pts
        for i, p in enumerate(pts):
            sub = No3.__new__(No3)
            sub.n = self.n
            sub.retas = self.retas
            sub.por_ponto = self.por_ponto
            sub.score = 0
            sub.pontos_atuais = pts[:i]
            sub._add_ponto(p)
            self.score = sub.score
        return self.score

    # ------------------------------------------------------------- movimento --
    def troca(self, p, q):
        """Troca p por q (q nao pode estar presente). Devolve novo score."""
        self._remove_ponto(p)
        self.pontos_atuais = [x for x in self.pontos_atuais if x != p]
        self._add_ponto(q)
        self.pontos_atuais.append(q)
        return self.score


def score_completo(pontos):
    """Score do zero. Referencia para auditar o incremental."""
    retas = {}
    for p, q in itertools.combinations(pontos, 2):
        x1, y1 = p
        x2, y2 = q
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx, dy = int(dx // g), int(dy // g)
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        k = (dx, dy, int(dy * x1 - dx * y1))
        s = retas.get(k)
        if s is None:
            retas[k] = {p, q}
        else:
            s.add(p)
            s.add(q)
    t = 0
    for s in retas.values():
        k = len(s)
        if k >= 3:
            t += k * (k - 1) * (k - 2) // 6
    return t


def pontos_de(pi, sigma):
    n = len(pi)
    return [(i, int(pi[i])) for i in range(n)] + [(i, int(sigma[i])) for i in range(n)]


def inicial(n, rng):
    pi = np.arange(n)
    sigma = (np.arange(n) + 1) % n
    for i in range(n):
        if sigma[i] == pi[i]:
            j = (i + 1) % n
            sigma[i], sigma[j] = sigma[j], sigma[i]
    return pi.astype(np.int64), sigma.astype(np.int64)


if __name__ == "__main__":
    print("=" * 78)
    print("AUDITORIA DO SCORE INCREMENTAL (sem isso, ganho de velocidade = bug rapido)")
    print("=" * 78)
    rng = np.random.default_rng(0)
    for n in (10, 15, 30, 51, 75):
        pi, sg = inicial(n, rng)
        pts = pontos_de(pi, sg)
        est = No3(n)
        est.reconstroi(pts)
        inc = est.score
        ref = score_completo(pts)
        # 300 movimentos aleatorios, conferindo a cada um
        div = 0
        t0 = time.time()
        for _ in range(300):
            presentes = set(est.pontos_atuais)
            livres = [(i, j) for i in range(n) for j in range(n)
                      if (i, j) not in presentes]
            if not livres:
                break
            p = est.pontos_atuais[int(rng.integers(0, len(est.pontos_atuais)))]
            q = livres[int(rng.integers(0, len(livres)))]
            s_inc = est.troca(p, q)
            s_ref = score_completo(est.pontos_atuais)
            if s_inc != s_ref:
                div += 1
                if div <= 2:
                    print("    DIVERGE n=%d: inc=%d ref=%d" % (n, s_inc, s_ref))
        dt = time.time() - t0
        print("  n=%2d reconstroi inc=%7d ref=%7d %s | 300 movs: %d divergencias, %.1f us/mov"
              % (n, inc, ref, "OK" if inc == ref else "FALHA", div, 1e6 * dt / 300),
              flush=True)
