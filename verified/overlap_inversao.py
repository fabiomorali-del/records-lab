"""C5 -- INVERSao: resolver o sistema O_k = m (L200), nao minimizar o maximo.

A MUDANCA DE PROBLEMA (L200)
----------------------------
Haugland (N=51, 0.380926853) tem O_k = m CONSTANTE em k = +-2..+-18, +-20, +-21.
Isso e' um sistema de 19 EQUACOES, nao um problema de minimax:
      O_k(h) = m     para k em W        (19 a 21 equacoes)
      sum h  = N/2                     (1 equacao)
Com simetria h_i = h_{N-1-i} as incognitas sao 26 (metade de 51) mais m.
21 equacoes, 27 incognitas -> variedade de solucoes de dimensao ~6.
PERGUNTA CERTA: para um dado m, esse sistema TEM solucao com 0 <= h <= 1?
Se sim, m e' alcancavel pelo mecanismo do patamar. Se nao, m nao e'.

ALGORITMO (diferente do L197)
  Para m fixo, resolve-se o sistema (minimos quadrados com limites):
      f(h) = [O_k(h) - m para k em W, sum h - N/2]   (residuo de igualdade)
      least_squares com bounds 0<=h<=1, multiplas sementes
  Se o residuo maximo < tol, m e' ALCANCAVEL. Bissecao em m para achar o
  menor m alcancavel -- esse e' o limite do mecanismo de patamar.

DIFERENCA CONCEITUAL EM RELACAO AO L197
  L197: min mu s.a. O_k <= mu     -> restricoes de DESIGUALDADE (otimizacao)
  Aqui: O_k = m exatamente        -> restricoes de IGUALDADE (inversao)
  Geometria diferente: no L197 o otimo fica na fronteira de um politopo; aqui
  fica numa SUBVARIEDADE. Metodos distintos: SLSQP vs Levenberg-Marquardt.

CONTROLES
  m = 0.380926853 com W = 2..21: Haugland e' solucao -> residuo ~0 (tem de passar)
  m muito pequeno (0.30): esperado INFACTIVEL
"""

import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_val, O_all
import haugland_2016 as HG


def h_from_half(v, N):
    """v = primeiras ceil(N/2) celulas; devolve h palindromo de tamanho N."""
    k = (N + 1) // 2
    v = np.asarray(v, dtype=float)[:k]
    h = np.concatenate([v, v[::-1][N - k:]]) if N % 2 == 0 else \
        np.concatenate([v, v[:-1][::-1]])
    return h[:N]


def residuo(v, N, m, W):
    h = h_from_half(v, N)
    r = [O_val(h, k) - m for k in W]
    r.append(10.0 * (h.sum() - N / 2.0))     # massa com peso
    return np.array(r)


def resolve_patamar(N, m, W, n_seeds=6, seed0=0):
    """Menor residuo maximo alcancado para este m."""
    k = (N + 1) // 2
    rng = np.random.default_rng(seed0)
    melhor = (np.inf, None)
    hg = np.array([float(x) for x in HG.h_values])
    sementes = []
    if len(hg) == N:
        sementes.append(hg[:k].copy())
    sementes.append(np.full(k, 0.5))
    sementes.append(np.linspace(0.1, 0.9, k))
    for _ in range(n_seeds):
        s = np.clip(0.5 + 0.3 * rng.standard_normal(k), 0.0, 1.0)
        sementes.append(s)
    for s in sementes:
        try:
            res = least_squares(residuo, s, bounds=(0.0, 1.0),
                                args=(N, m, W), method="trf",
                                xtol=1e-15, ftol=1e-15, gtol=1e-15,
                                max_nfev=4000)
            rmax = float(np.max(np.abs(res.fun)))
            if rmax < melhor[0]:
                melhor = (rmax, h_from_half(res.x, N))
        except Exception:
            continue
    return melhor


def main():
    print("=" * 100)
    print("C5 -- INVERSAO: resolver O_k = m em vez de minimizar max O_k")
    print("=" * 100)
    N = 51
    hg = np.array([float(x) for x in HG.h_values])

    # ---- CONTROLE: Haugland tem de ser solucao em m = 0.380926853
    print("  [0] CONTROLE: em m = 0.380926853 (valor de Haugland), o sistema")
    print("      O_k = m em k=2..21 tem de ser satisfeito pela propria Haugland")
    Wc = list(range(2, 22))
    rh = residuo(hg[:(N + 1) // 2], N, 0.380926853, Wc)
    print(f"      residuo max de Haugland = {np.max(np.abs(rh[:-1])):.3e}  "
          f"(massa: {rh[-1]:.3e})")
    print()

    # ---- bissecao em m
    print("  [1] MENOR m ALCANCAVEL pelo mecanismo de patamar (W = 2..21)")
    print(f"      {'m':>12} {'residuo max':>12} {'factivel':>10}")
    lo, hi = 0.30, 0.3815
    historico = []
    for _ in range(22):
        mid = 0.5 * (lo + hi)
        rmax, h = resolve_patamar(N, mid, Wc, n_seeds=3, seed0=len(historico))
        fato = rmax < 1e-9
        historico.append({"m": mid, "rmax": rmax, "fact": bool(fato)})
        print(f"      {mid:>12.9f} {rmax:>12.3e} {'SIM' if fato else 'nao':>10}")
        if fato:
            hi = mid
        else:
            lo = mid
    print()
    print(f"  m_minimo alcancavel pelo patamar (W=2..21) = {hi:.9f}")
    print(f"  Haugland                                   = 0.380926853")
    print(f"  recorde publicado                          = 0.380855628")
    print(f"  diferenca vs Haugland: {hi-0.380926853:+.3e}")
    print(f"  diferenca vs recorde : {hi-0.380855628:+.3e}")
    print()

    # ---- verificar racionalmente se o melhor ponto e' valido
    rmax, h_best = resolve_patamar(N, hi, Wc, n_seeds=8, seed0=99)
    if h_best is not None:
        o, ks = O_all(h_best)
        print(f"  [2] ponto alcancado em m={hi:.9f}: residuo {rmax:.2e}")
        print(f"      max O_k real = {o.max():.9f}  (o patamar pediu m={hi:.9f})")
        print(f"      lags ativos: {sorted(ks[i] for i in range(len(ks)) if o[i]>o.max()-1e-9)}")
        D = 10 ** 6
        w = repara([int(round(float(x) * D)) for x in h_best], N, D)
        bv, kv, ok, _ = OS.verifica(w, D)
        print(f"      verificador racional: {float(bv):.9f}  lag*={kv}  exato={ok}")
        print()
        if float(bv) < 0.380926853 - 1e-6:
            print("  *** BATEU HAUGLAND: o mecanismo de patamar via inversao")
            print("      encontra solucao melhor. Registro como resultado novo. ***")
        else:
            print("  Inversao nao supera Haugland: o patamar so' reproduz o que ele ja' faz.")
        os.makedirs("results", exist_ok=True)
        json.dump({"m_min": float(hi), "historico": historico,
                   "rmax": float(rmax), "verificador": float(bv),
                   "h": [float(x) for x in h_best], "lag": int(kv)},
                  open("results/overlap_inversao.json", "w"), indent=1)
        print("\n  gravado: results/overlap_inversao.json")


if __name__ == "__main__":
    main()
