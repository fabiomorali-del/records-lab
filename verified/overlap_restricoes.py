"""C5 -- GERACAO DE RESTRICOES para o minimax (o metodo que faltava).

DIAGNOSTICO DO FRACASSO ANTERIOR
--------------------------------
overlap_otimo.py rodou 154 partidas de SLSQP sobre max_k O_k h e NAO moveu
Haugland (0.380926853). overlap_minimax.py (descida por coordenada) ficou imovel
em 14 iteracoes. overlap_cascata.py (logsumexp) convergiu para 0.38119, PIOR.

Razao: no otimo o maximo e' ativado por um PLATO de lags, nao por um. Medido em
Haugland: O_k = 0.380927 constante em k=2..21 (VINTE lags ativos). Um maximo com
20 ativadores e' um joelho de codimensao 19; o subgradiente e' um simplexo de
dimensao 19 e SLSQP sobre a funcao nao-suave estaciona no primeiro ponto em que
os 20 lags empatam -- inclusive em pontos ruins. Logsumexp "conserta" isso mas
equaliza TODOS os lags, inclusive os que deveriam ficar perto de zero: por isso
convergiu ACIMA.

METODO CORRETO (constraint generation / plano de corte para minimax)
    variaveis: (h, mu)
    min   mu
    s.a.  O_k(h) <= mu          para k em K  (K cresce iterativamente)
          sum h = N/2
          0 <= h <= 1
A cada rodada resolve-se com K pequeno (problema suave, mu explicito) e depois
VARREM-SE os 2N-1 lags; os violadores entram em K. Convergencia garantida:
o valor sobe monotonicamente para o minimax verdadeiro, e para no otimo.

Isto e' o analogo do segundo algoritmo de Remez, mas ONE-SIDED: as restricoes
ativas tem todas o mesmo sinal (mu - O_k >= 0), logo NAO ha alternancia de
sinal -- que era a objecao registrada no L164 contra usar Remez em C5. A
objecao estava certa para Remez classico (equioscilacao) e errada para
geracao de restricoes one-sided. Sao coisas diferentes.

CONTROLES OBRIGATORIOS (L177, L191)
    h = 0.5 constante  -> 0.5
    cosseno A=0.33     -> 0.3923736
    Haugland           -> deve reproduzir 0.380926853 ou melhorar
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


# ---------------------------------------------------------------- O_k e gradiente
def O_val(h, k):
    N = len(h)
    if k >= 0:
        return (2.0 / N) * float(np.dot(h[:N - k], 1.0 - h[k:]))
    m = -k
    return (2.0 / N) * float(np.dot(h[m:], 1.0 - h[:N - m]))


def O_grad(h, k):
    N = len(h)
    g = np.zeros(N)
    if k >= 0:
        g[:N - k] += 1.0 - h[k:]
        g[k:] -= h[:N - k]
    else:
        m = -k
        g[m:] += 1.0 - h[:N - m]
        g[:N - m] -= h[m:]
    return g * (2.0 / N)


def O_all(h):
    N = len(h)
    ks = list(range(-(N - 1), N))
    return np.array([O_val(h, k) for k in ks]), ks


# ---------------------------------------------------------------- controle de gradiente
def checa_gradiente(N=21, seed=0):
    rng = np.random.default_rng(seed)
    h = rng.uniform(0, 1, N)
    pior = 0.0
    for k in (0, 1, 3, -1, -4, N - 1, -(N - 1)):
        g = O_grad(h, k)
        eps = 1e-7
        gn = np.zeros(N)
        for j in range(N):
            hp = h.copy(); hp[j] += eps
            hm = h.copy(); hm[j] -= eps
            gn[j] = (O_val(hp, k) - O_val(hm, k)) / (2 * eps)
        err = float(np.max(np.abs(g - gn)))
        pior = max(pior, err)
    return pior


# ---------------------------------------------------------------- o solver
def resolve_K(h0, K, N, mu0=None):
    """min mu  s.a.  O_k(h) <= mu (k in K), sum h = N/2, 0<=h<=1."""
    n = N + 1
    if mu0 is None:
        mu0 = max(O_val(h0, k) for k in K)
    x0 = np.concatenate([h0, [mu0]])

    def fun(x):
        return x[-1]

    def jac(x):
        g = np.zeros(n)
        g[-1] = 1.0
        return g

    cons = []
    for k in K:
        def c(x, k=k):
            return x[-1] - O_val(x[:N], k)
        def dc(x, k=k):
            g = -O_grad(x[:N], k)
            return np.concatenate([g, [1.0]])
        cons.append({"type": "ineq", "fun": c, "jac": dc})

    cons.append({"type": "eq",
                 "fun": lambda x: np.sum(x[:N]) - N / 2.0,
                 "jac": lambda x: np.concatenate([np.ones(N), [0.0]])})

    res = minimize(fun, x0, jac=jac, method="SLSQP", constraints=cons,
                   bounds=[(0.0, 1.0)] * N + [(None, None)],
                   options={"maxiter": 500, "ftol": 1e-14})
    return np.clip(res.x[:N], 0.0, 1.0), float(res.x[-1])


def geracao_restricoes(h0, N, max_iter=40, tol=1e-12, verbose=True):
    """K cresce a partir do lag mais violado. Devolve (h, mu, hist)."""
    o, ks = O_all(h0)
    k_best = ks[int(np.argmax(o))]
    K = [k_best]
    h = h0.copy()
    mu = float(o.max())
    hist = [(0, mu, len(K), k_best)]
    if verbose:
        print(f"      it  0  mu={mu:.9f}  |K|={len(K):>2}  "
              f"novo={k_best:>4}")
    for it in range(1, max_iter + 1):
        h, mu_try = resolve_K(h, K, N, mu0=mu)
        o, ks = O_all(h)
        mu = float(o.max())
        viol = [ks[i] for i in range(len(ks)) if o[i] > mu - 1e-12]
        novos = [k for k in viol if k not in K]
        if verbose:
            print(f"      it {it:>2}  mu={mu:.9f}  |K|={len(K):>2}  "
                  f"viol={len(viol):>3}  novos={len(novos)}")
        hist.append((it, mu, len(K), None))
        if not novos or max(o) - mu_try < tol:
            break
        # adiciona os violadores mais fortes (limita o crescimento de K)
        ordem = sorted(viol, key=lambda k: -o[ks.index(k)])
        K = sorted(set(K + ordem[:max(2, len(ordem))]))
    o, ks = O_all(h)
    return h, float(o.max()), ks[int(np.argmax(o))], hist


def main():
    print("=" * 100)
    print("C5 -- GERACAO DE RESTRICOES (o metodo que faltava para o platô ativo)")
    print("=" * 100)

    print("  [0] GRADIENTE ANALITICO vs DIFERENCA FINITA")
    print(f"      erro max = {checa_gradiente():.2e}   (criterio: < 1e-6)")
    print()

    import haugland_2016 as HG

    casos = {}

    # ---- CONTROLE 1: constante
    N = 51
    h = np.full(N, 0.5)
    v, k = max(O_all(h)[0]), N - 1
    print(f"  [C1] h=0.5 constante      -> {O_all(h)[0].max():.9f} "
          f"(esperado 0.500000000)")
    casos["const"] = float(O_all(h)[0].max())

    # ---- CONTROLE 2: cosseno
    i = np.arange(N)
    hc = np.clip(0.5 + 0.33 * np.cos(2 * np.pi * (i + 0.5) / N), 0, 1)
    print(f"  [C2] cosseno A=0.33       -> {O_all(hc)[0].max():.9f} "
          f"(esperado 0.392373600)")
    casos["cos"] = float(O_all(hc)[0].max())

    # ---- CONTROLE 3: Haugland
    hg = np.array([float(x) for x in HG.h_values])
    print(f"  [C3] Haugland N={len(hg)}       -> {O_all(hg)[0].max():.9f} "
          f"(esperado 0.380926853)")
    casos["haugland"] = float(O_all(hg)[0].max())
    print()

    # ---- RODADA: Haugland com geracao de restricoes
    print("  [A] HAUGLAND + GERACAO DE RESTRICOES (N=51)")
    hA, muA, kA, histA = geracao_restricoes(hg.copy(), len(hg))
    print(f"      -> mu={muA:.9f}  lag ativo={kA}")
    print(f"      delta vs Haugland: {muA-casos['haugland']:+.9f}")
    print()

    # ---- RODADA: cosseno + geracao
    print("  [B] COSSENO + GERACAO DE RESTRICOES (N=51)")
    hB, muB, kB, histB = geracao_restricoes(hc.copy(), len(hc))
    print(f"      -> mu={muB:.9f}  lag ativo={kB}")
    print(f"      delta vs cosseno: {muB-casos['cos']:+.9f}")
    print()

    # ---- RODADA: ruido longo (nossa melhor familia) + geracao
    print("  [C] COSSENO THETA=2 + GERACAO (N=51)")
    hC0 = np.clip(0.5 + 0.33 * np.cos(np.pi * 2.0 * (i + 0.5) / N), 0, 1)
    hC, muC, kC, _ = geracao_restricoes(hC0, N)
    print(f"      -> mu={muC:.9f}")
    print()

    # ---- O MELHOR
    cand = {"A_haugland": (muA, hA), "B_cosseno": (muB, hB), "C_long": (muC, hC)}
    nome = min(cand, key=lambda t: cand[t][0])
    mu_best, h_best = cand[nome]
    print("=" * 100)
    print(f"  MELHOR: {nome}  mu={mu_best:.9f}   "
          f"(Haugland 0.380926853, recorde 0.380855628)")
    print(f"  delta vs Haugland: {mu_best-casos['haugland']:+.9f}")
    print("=" * 100)

    # ---- VERIFICACAO RACIONAL EXATA do melhor
    D = 10 ** 6
    w = repara([int(round(float(x) * D)) for x in h_best], N, D)
    bv, kv, ok, _ = OS.verifica(w, D)
    print(f"  verificador racional: {float(bv):.9f}  lag*={kv}  exato={ok}")
    print(f"  divergencia float vs racional: "
          f"{abs(float(bv)-mu_best):.2e}")
    print()
    print("  estrutura do melhor (valores unicos / blocos):")
    u = np.unique(np.round(h_best, 6))
    print(f"      {len(u)} valores unicos: {u[:12]}")
    print(f"      #(h>0.99)={int((h_best>0.99).sum())}  "
          f"#(h<0.01)={int((h_best<0.01).sum())}  "
          f"#(0.01<=h<=0.99)={int(((h_best>=0.01)&(h_best<=0.99)).sum())}")

    os.makedirs("results", exist_ok=True)
    json.dump({"const": casos["const"], "cos": casos["cos"],
               "haugland": casos["haugland"], "melhor": nome,
               "mu_melhor": mu_best, "verificador": float(bv),
               "h_melhor": [float(x) for x in h_best],
               "hist_A": histA, "hist_B": histB},
              open("results/overlap_restricoes.json", "w"), indent=1)
    print("\n  gravado: results/overlap_restricoes.json")


if __name__ == "__main__":
    main()
