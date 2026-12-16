"""C5 -- HAUGLAND E' OTIMO EM N=51?  Otimizacao DIRETA no espaco de alturas.

PERGUNTA (original, ninguem no levantamento reivindica resposta)
---------------------------------------------------------------
Para N=51 fixo, o espaco de construcoes e' exatamente
      h in [0,1]^51  com  sum h = 51/2.
Haugland (2016) deu h com bound 0.380926853. E' o otimo GLOBAL deste problema
finito, ou apenas um bom ponto? A literatura publica limites assintoticos (N ->
infinito), nao o otimo por N.

POR QUE ISSO IMPORTA
  L168 mediu que o arranjo de Haugland e' PICO ISOLADO: 400 permutacoes
  palindromicas do mesmo multiset dao 0.475..0.620. Isso diz que busca por
  vizinhanca de PERMUTACAO morre. Mas nao diz nada sobre o espaco CONTINUO
  [0,1]^51 -- mover alturas (nao trocar posicoes) e' outra vizinhanca.

OBJETIVO EXATO
  O_k = (2/N) sum_{i<N-k} h_i (1 - h_{i+k})       [k = 0..N-1]
  f(h) = max_k O_k

GRADIENTE ANALITICO (para nao gastar em diferencas finitas)
  dO_k/dh_j = (2/N)[ 1_{j<N-k} - h_{j+k} 1_{j<N-k} - h_{j-k} 1_{0<=j-k<N-k} ]

METODO
  max suave (logsumexp com beta) + SLSQP com sum h = N/2 e 0<=h<=1.
  Multistart: Haugland, cosseno nosso, caixa, ruido, esparsos.
  Todo candidato melhor e' re-verificado com o verificador RACIONAL EXATO.

VEREDITO
  melhor < 0.380926853 (verificado)  ->  Haugland NAO e' otimo em N=51; achado nosso
  melhor >= 0.380926853             ->  evidencia de otimalidade (nao prova)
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


def perfil(h):
    """Perfil dos 2N-1 lags, IDENTICO a overlap_spec.verifica.

    BUG GRAVE DA VERSAO ANTERIOR: iterava so' k>=0. A especificacao usa os
    N lags positivos E os N-1 negativos, com papeis trocados:

      k >= 0:  T_k = sum_{i<N-k}  h_i (1 - h_{i+k})
      k = -m:  T_k = sum_{j<N-m}  h_{j+m} (1 - h_j)      <- NAO e' o mesmo soma

    Com so' metade das restricoes, o otimizador concentrou massa no fim do
    vetor e zerou todos os lags k>=0 (deu 0.0098), enquanto o verificador
    calibrado dizia 0.98 no MESMO ponto. Eu estava otimizando outro problema.
    Controle obrigatorio: perfil(h).max() == verifica(h) em todo candidato.
    """
    N = len(h)
    O = np.empty(2 * N - 1)
    for k in range(-(N - 1), N):
        if k >= 0:
            T = np.dot(h[:N - k], 1.0 - h[k:])
        else:
            m = -k
            T = np.dot(h[m:], 1.0 - h[:N - m])
        O[k + N - 1] = 2.0 * T / N
    return O


def fmax(h):
    return perfil(h).max()


def fsuave(h, beta=400.0):
    O = perfil(h) * beta
    m = O.max()
    return (m + np.log(np.exp(O - m).sum())) / beta


def grad_suave(h, beta=400.0):
    """gradiente do max suave via pesos softmax sobre os 2N-1 lags.

    k >= 0:  O_k = (2/N) sum_{i<N-k} h_i (1 - h_{i+k})
             d/dh_j = (2/N)[ 1_{j<N-k} - h_{j+k} - h_{j-k} ]  (indices validos)
    k = -m:  O_k = (2/N) sum_{j<N-m} h_{j+m} (1 - h_j)
             d/dh_p = (2/N)[ 1_{p-m<N-m, p>=m} - h_{p-m} - h_{p+m} ]
    """
    N = len(h)
    O = perfil(h)
    w = np.exp(beta * (O - O.max()))
    w /= w.sum()
    G = np.zeros(N)
    for idx, k in enumerate(range(-(N - 1), N)):
        if w[idx] < 1e-12:
            continue
        g = np.zeros(N)
        if k >= 0:
            g[:N - k] += 1.0                  # +1 para j=i
            g[k:] -= h[:N - k]                # -h_{j-k}, j=i+k
            g[:N - k] -= h[k:]                # -h_{j+k}, j=i
        else:
            m = -k
            g[m:] += 1.0                      # +1 para p=j+m
            g[:N - m] -= h[m:]                # -h_{p-m}, p=j+m
            g[m:] -= h[:N - m]                # -h_{p+m}, p=j+m
        G += w[idx] * (2.0 / N) * g
    return G


def roda(N, restarts=160, seed=20261216):
    print("=" * 96)
    print(f"C5 -- HAUGLAND E' OTIMO EM N={N}?  otimizacao direta em [0,1]^{N}")
    print("=" * 96)
    alvo = N / 2.0
    cons = [{"type": "eq", "fun": lambda h: h.sum() - alvo,
             "jac": lambda h: np.ones_like(h)}]
    bnds = [(0.0, 1.0)] * N

    # ---- sementes
    seeds = []
    try:
        import haugland_2016 as HG
        if len(HG.h_values) == N:
            seeds.append(("haugland", np.array(HG.h_values, dtype=float)))
    except Exception:
        pass
    i = np.arange(N)
    seeds.append(("cosseno", 0.5 + 0.33 * np.cos(2 * np.pi * (i + 0.5) / N)))
    s = np.zeros(N); s[:N // 2] = 1.0
    seeds.append(("caixa", s))
    rng = np.random.default_rng(seed)
    seeds.append(("ruido", np.clip(0.5 + 0.25 * rng.standard_normal(N), 0, 1)))

    melhor = (9.0, None, None)
    for nome, h0 in seeds:
        h0 = np.clip(h0, 0.0, 1.0)
        h0 = h0 + (alvo - h0.sum()) / N
        h0 = np.clip(h0, 0.0, 1.0)
        r = minimize(fsuave, h0, jac=grad_suave, method="SLSQP",
                     bounds=bnds, constraints=cons,
                     options={"maxiter": 400, "ftol": 1e-14})
        h = np.clip(r.x, 0.0, 1.0)
        h = h + (alvo - h.sum()) / N
        h = np.clip(h, 0.0, 1.0)
        v = fmax(h)
        print(f"  semente {nome:>9}: f = {v:.9f}")
        if v < melhor[0]:
            melhor = (v, h.copy(), nome)

    # ---- multistart aleatorio
    print(f"  multistart aleatorio ({restarts} partidas)...")
    for t in range(restarts):
        if t % 3 == 0:
            h0 = np.clip(0.5 + 0.35 * rng.standard_normal(N), 0, 1)
        elif t % 3 == 1:
            # inicio esparso: poucas celulas altas
            h0 = np.zeros(N)
            idx = rng.choice(N, size=max(2, N // 3), replace=False)
            h0[idx] = rng.uniform(0.5, 1.0, size=len(idx))
        else:
            # degrau: k blocos
            h0 = np.zeros(N)
            nb = rng.integers(2, 7)
            for b in range(nb):
                a0 = rng.integers(0, N)
                h0[a0:a0 + rng.integers(1, N // 2)] = rng.uniform(0, 1)
        h0 = h0 + (alvo - h0.sum()) / N
        h0 = np.clip(h0, 0.0, 1.0)
        r = minimize(fsuave, h0, jac=grad_suave, method="SLSQP",
                     bounds=bnds, constraints=cons,
                     options={"maxiter": 300, "ftol": 1e-13})
        h = np.clip(r.x, 0.0, 1.0)
        h = h + (alvo - h.sum()) / N
        h = np.clip(h, 0.0, 1.0)
        v = fmax(h)
        if v < melhor[0] - 1e-12:
            melhor = (v, h.copy(), f"rand{t}")
            print(f"    novo melhor {v:.9f} ({f'rand{t}'})")

    v, h, nome = melhor
    print()
    print("=" * 96)
    print("VERIFICACAO RACIONAL EXATA DO MELHOR")
    print("=" * 96)
    D = 10 ** 6
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    if w is None:
        print("  repara falhou; tentando D maior")
        D = 10 ** 9
        w = repara([int(round(float(x) * D)) for x in h], N, D)
    if w is None:
        print("  NAO FOI POSSIVEL QUANTIZAR")
        return
    bv, kv, okv, info = OS.verifica(w, D)
    print(f"  melhor float  : {v:.9f}  (semente {nome})")
    print(f"  verificado    : {float(bv):.9f}  lag*={kv}  D={D}")
    print(f"  Haugland ref  : 0.380926853")
    print(f"  recorde       : 0.380855628")
    print()
    if okv and float(bv) < 0.380926853 - 1e-9:
        print("  >>> HAUGLAND NAO E' OTIMO EM N=%d. Achado nosso: %.9f" %
              (N, float(bv)))
        print("      ganho sobre Haugland: %+.9f" % (float(bv) - 0.380926853))
        np.save(f"results/melhor_h_n{N}.npy", np.array(h))
        print(f"      alturas gravadas: results/melhor_h_n{N}.npy")
    else:
        print(f"  >>> nenhuma melhora verificada em {len(seeds)+restarts} partidas.")
        print("      Evidencia (nao prova) de que Haugland e' otimo local forte.")
    json.dump({"N": N, "float": float(v), "verificado": float(bv),
               "lag": int(kv), "haugland": 0.380926853, "semente": nome},
              open(f"results/overlap_otimo_n{N}.json", "w"), indent=1)
    return float(bv)


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else 160
    os.makedirs("results", exist_ok=True)
    roda(N, restarts)
