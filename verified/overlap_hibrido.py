"""C5 -- HIBRIDO: O_k = m na janela  E  O_k <= m fora dela (a correcao do L201).

POR QUE ESTE ARQUIVO EXISTE
---------------------------
L197 (min mu s.a. O_k <= mu):  funciona, 0.381330143, mas o otimo fica na
    fronteira do politopo e o metodo anda devagar.
L201 (O_k = m na janela):      desce ate 0.380705059 -- ABAIXO do recorde -- e
    PAGA em k=19 com 0.410168476. A igualdade nao olha para fora da janela.
    O sistema e' subdeterminado (17 equacoes, 26 incognitas) e o otimizador
    desce m pelo espaco nulo, explodindo na vizinhanca.

FORMULACAO CORRETA (o que o L199 dizia e que eu nao tinha aplicado):
    O_k = m      para k em W            (IGUALDADE -- a janela igualada)
    O_k <= m     para todo k fora de W  (DESIGUALDADE -- a guarda)
    sum h = N/2,  0 <= h <= 1
    minimizar m
A igualdade compra a estrutura do plato; a desigualdade impede a compra
financiada pela vizinhanca. Sem a segunda linha o problema e' mal-posto.

ALGORITMO
  Igualdades e desigualdades juntas -> SLSQP (trata as duas), nao
  least_squares (que so' faz igualdade/limites). Variaveis (h_0..h_{N/2-1}, m)
  com simetria h_i = h_{N-1-i} imposta, o que reduz de 51 para 26 e forca o
  palindromo (L195 mostra que o otimo pode ser tomado palindromo).

  A janela W e' varrída: W = 2..Wmax para Wmax em 8, 12, 17, 19, 21, 25.
  Haugland tem o plato solido em k=2..18; a janela dele e' Wmax=18.
"""

import json
import os
import sys

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_val, O_grad, O_all
import haugland_2016 as HG


def expand(v, N):
    """v = primeiras ceil(N/2) celulas -> h palindromo de tamanho N."""
    k = (N + 1) // 2
    v = np.asarray(v, dtype=float)[:k]
    if N % 2 == 0:
        return np.concatenate([v, v[::-1]])[:N]
    return np.concatenate([v, v[:-1][::-1]])[:N]


def expand_grad(gv, N):
    """Gradiente de h -> gradiente em v (aditivo pela simetria)."""
    k = (N + 1) // 2
    g = np.zeros(N)
    g[:k] += np.asarray(gv, dtype=float)[:k]
    if N % 2 == 0:
        g[k:] += np.asarray(gv)[:k][::-1]
    else:
        g[k:] += np.asarray(gv)[:k][:-1][::-1]
    return g[:k]


def resolve_hibrido(N, W, m0=0.3810, seed=None, maxiter=400):
    """min m s.a.  O_k = m (k in W), O_k <= m (k not in W), sum h = N/2."""
    k = (N + 1) // 2
    todos = list(range(-(N - 1), N))
    fora = [t for t in todos if t not in W]

    if seed is None:
        hv = np.clip(0.5 + 0.3 * np.cos(np.pi * np.arange(N) / N), 0.05, 0.95)[:k]
    else:
        hv = np.asarray(seed, dtype=float)[:k]

    x0 = np.concatenate([hv, [m0]])

    def fun(x):
        return x[-1]

    def jac(x):
        g = np.zeros(k + 1)
        g[-1] = 1.0
        return g

    cons = []
    for t in W:                      # igualdade
        cons.append({
            "type": "eq",
            "fun": (lambda x, t=t: O_val(expand(x[:k], N), t) - x[-1]),
            "jac": (lambda x, t=t: np.concatenate(
                [expand_grad(O_grad(expand(x[:k], N), t), N), [-1.0]])),
        })
    for t in fora:                   # desigualdade (guarda)
        cons.append({
            "type": "ineq",
            "fun": (lambda x, t=t: x[-1] - O_val(expand(x[:k], N), t)),
            "jac": (lambda x, t=t: np.concatenate(
                [-expand_grad(O_grad(expand(x[:k], N), t), N), [1.0]])),
        })
    cons.append({
        "type": "eq",
        "fun": lambda x: np.sum(expand(x[:k], N)) - N / 2.0,
        "jac": lambda x: np.concatenate([expand_grad(np.ones(N), N), [0.0]]),
    })

    res = minimize(fun, x0, jac=jac, method="SLSQP", constraints=cons,
                   bounds=[(0.0, 1.0)] * k + [(None, None)],
                   options={"maxiter": maxiter, "ftol": 1e-14})
    h = expand(res.x[:k], N)
    return h, float(res.x[-1]), bool(res.success)


def main():
    print("=" * 100)
    print("C5 -- HIBRIDO: plato igualado na janela + guarda fora dela")
    print("=" * 100)
    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    base_h = float(O_all(hg)[0].max())
    print(f"  referencia: Haugland = {base_h:.9f}   recorde = 0.380855628")
    print()

    # controle: Haugland satisfaz a estrutura com W = 2..18?
    print("  [CONTROLE] Haugland contra a estrutura proposta")
    for Wmax in (8, 12, 18, 21):
        W = list(range(2, Wmax + 1))
        r = [O_val(hg, t) - base_h for t in W]
        print(f"      W=2..{Wmax:<2}: max|O_k - m| na janela = {np.max(np.abs(r)):.3e}")
    print("      (a janela 2..18 tem de dar ~0; acima disso nao, pois +-19 desce)")
    print()

    print("  [1] VARREDURA DA JANELA (26 variaveis + m no SLSQP)")
    print(f"      {'Wmax':>5} {'m pedido':>11} {'max O_k REAL':>13} {'janela ok':>10} "
          f"{'#ativ':>6} {'delta':>11}")
    resultados = []
    rng = np.random.default_rng(4)
    for Wmax in (8, 12, 14, 16, 18, 20, 22):
        W = list(range(2, Wmax + 1))
        melhor = (9.0, None, None)
        sementes = [None]
        sementes += [np.clip(0.5 + 0.3 * rng.standard_normal((N + 1) // 2), 0, 1)
                     for _ in range(2)]
        for s in sementes:
            try:
                h, m, ok = resolve_hibrido(N, W, m0=base_h * 0.999, seed=s,
                                           maxiter=300)
                o, ks = O_all(h)
                real = float(o.max())
                if real < melhor[0]:
                    melhor = (real, h, ks)
            except Exception:
                continue
        real, h, ks = melhor
        if h is None:
            print(f"      {Wmax:>5}   (falhou)")
            continue
        o, ks = O_all(h)
        jan = float(np.max(np.abs([O_val(h, t) - real for t in W])))
        na = int((o > real - 1e-9).sum())
        resultados.append({"Wmax": Wmax, "real": real, "janela": jan, "ativos": na})
        print(f"      {Wmax:>5} {real:>11.9f} {real:>13.9f} {jan:>10.1e} "
              f"{na:>6} {real-base_h:>+11.7f}")
    print()

    if not resultados:
        print("  NENHUM resultado; abortando verificacao.")
        return

    # melhor global
    melhor = min(resultados, key=lambda r: r["real"])
    print(f"  melhor na varredura: Wmax={melhor['Wmax']} -> {melhor['real']:.9f}")
    print()

    # verificacao racional do melhor ponto
    W = list(range(2, melhor["Wmax"] + 1))
    h, m, ok = resolve_hibrido(N, W, m0=base_h * 0.999, maxiter=400)
    o, ks = O_all(h)
    real = float(o.max())
    D = 10 ** 7
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    bv, kv, okv, _ = OS.verifica(w, D)
    print(f"  [2] VERIFICACAO RACIONAL: {float(bv):.9f}  lag*={kv}  exato={okv}")
    print(f"      float={real:.9f}  div={abs(float(bv)-real):.2e}")
    print(f"      Haugland = {base_h:.9f}")
    print(f"      delta    = {float(bv)-base_h:+.9f}")
    print()
    if float(bv) < base_h - 1e-7:
        print("  *** SUPERA HAUGLAND -- registra e confirma em outro N ***")
    else:
        print("  Nao supera. O hibrido reproduz ou fica acima de Haugland.")

    os.makedirs("results", exist_ok=True)
    json.dump({"haugland": base_h, "varredura": resultados,
               "melhor": melhor, "verificador": float(bv),
               "h": [float(x) for x in h]},
              open("results/overlap_hibrido.json", "w"), indent=1)
    print("\n  gravado: results/overlap_hibrido.json")


if __name__ == "__main__":
    main()
