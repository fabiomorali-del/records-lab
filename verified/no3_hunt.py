"""BUSCA em n=75 com score incremental auditado (L195: 2.0 ms/troca).

CONTROLE (regra 4) antes do alvo: tem de reproduzir 2n em n onde existe.
Objeto = par de permutacoes (pi, sigma) -- validade por linha/coluna automatica.
Movimento = transposicao em pi ou sigma, com pi[i] != sigma[i].
"""
import sys
import time

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_incr import No3, pontos_de, inicial


def troca_valida(pi, sg, n, rng):
    """Escolhe uma transposicao valida. Devolve (qual, i, j) ou None."""
    qual = 0 if rng.random() < 0.5 else 1
    i = int(rng.integers(0, n))
    j = int(rng.integers(0, n))
    if i == j:
        return None
    arr = pi if qual == 0 else sg
    out = sg if qual == 0 else pi
    if arr[i] == out[j] or arr[j] == out[i]:
        return None
    return (qual, i, j)


def aplica(pi, sg, t):
    qual, i, j = t
    arr = pi if qual == 0 else sg
    arr[i], arr[j] = arr[j], arr[i]


def busca(n, sweeps, seed=0, T0=3.0, T1=0.05, pi=None, sg=None):
    rng = np.random.default_rng(seed)
    if pi is None:
        pi, sg = inicial(n, rng)
    else:
        pi, sg = pi.copy(), sg.copy()
    est = No3(n, pontos_de(pi, sg))
    cur = est.score
    best = cur
    bpi, bsg = pi.copy(), sg.copy()
    for sw in range(sweeps):
        if best == 0:
            break
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        t = troca_valida(pi, sg, n, rng)
        if t is None:
            continue
        antes = (est.pontos[:], cur)
        # aplica a troca no estado: remove os 2 pontos da linha, poe os novos
        qual, i, j = t
        arr = pi if qual == 0 else sg
        p_ant = (i, int(arr[i]))
        p_nov = (i, int(arr[j]))
        q_ant = (j, int(arr[j]))
        q_nov = (j, int(arr[i]))
        est.troca(p_ant, p_nov)
        est.troca(q_ant, q_nov)
        s = est.score
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T, 1e-9)):
            aplica(pi, sg, t)
            cur = s
            if cur < best:
                best, bpi, bsg = cur, pi.copy(), sg.copy()
        else:
            # ROLLBACK INCREMENTAL (nao reconstruir: isso seria O(n^2))
            est.troca(q_nov, q_ant)
            est.troca(p_nov, p_ant)
            cur = est.score
    return best, bpi, bsg
