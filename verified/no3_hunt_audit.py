"""AUDITORIA DA BUSCA: o estado incremental tem de casar com (pi,sigma) sempre."""
import sys

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_hunt import busca, troca_valida, aplica
from verified.no3_incr import No3, pontos_de, inicial, score_completo


def audita(n, sweeps, seed=0):
    """Roda a busca e confere, a cada passo, que o estado == score de (pi,sigma)."""
    rng = np.random.default_rng(seed)
    pi, sg = inicial(n, rng)
    est = No3(n, pontos_de(pi, sg))
    cur = est.score
    div = 0
    T0, T1 = 3.0, 0.05
    for sw in range(sweeps):
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        t = troca_valida(pi, sg, n, rng)
        if t is None:
            continue
        qual, i, j = t
        arr = pi if qual == 0 else sg
        p_ant, p_nov = (i, int(arr[i])), (i, int(arr[j]))
        q_ant, q_nov = (j, int(arr[j])), (j, int(arr[i]))
        est.troca(p_ant, p_nov)
        est.troca(q_ant, q_nov)
        s = est.score
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T, 1e-9)):
            aplica(pi, sg, t)
            cur = s
        else:
            est.troca(q_nov, q_ant)
            est.troca(p_nov, p_ant)
            cur = est.score
        # AUDITORIA: estado tem de casar com (pi,sigma)
        ref = score_completo(pontos_de(pi, sg))
        if est.score != ref:
            div += 1
            if div <= 2:
                print("    DIVERGE sw=%d inc=%d ref=%d" % (sw, est.score, ref))
        # integridade do objeto
        assert sorted(pi.tolist()) == list(range(n)), "pi deixou de ser permutacao"
        assert sorted(sg.tolist()) == list(range(n)), "sigma deixou de ser permutacao"
        assert all(pi[k] != sg[k] for k in range(n)), "pi[k]==sigma[k]"
    return div


if __name__ == "__main__":
    print("=" * 74)
    print("AUDITORIA DA BUSCA (estado incremental vs (pi,sigma))")
    print("=" * 74)
    for n in (10, 15, 20):
        d = audita(n, 400, seed=0)
        print("  n=%2d 400 passos: %d divergencias %s"
              % (n, d, "OK" if d == 0 else "FALHA"), flush=True)
