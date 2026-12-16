"""C5 -- SUPERPOSICAO COM INTERFERENCIA CONTROLADA (a versao certa da soma).

O QUE FOI MEDIDO E POR QUE ESTE ARQUIVO EXISTE
  overlap_soma.py: soma de rank-1 ALEATORIOS nao bate o posto-1.
      n=7/N=49 : r=1 0.453464 -> r=4 0.470351 (pior)
      n=9/N=81 : r=1 0.451173 -> r=4 0.463948 (pior)
  Diagnostico: nas copias aleatorias os TERMOS CRUZADOS
      A_t = sum_{j,k} lambda_j lambda_k C_{jk}(t)
  somam contribuicoes de sinal arbitrario. Em media somam positivo, o que
  AUMENTA A_t e portanto AUMENTA O_t = 1/2 - A_t. A mistura achata a amplitude
  dos termos diagonais e nao compensa.

  A pergunta que a soma aleatoria NAO responde: os termos cruzados podem ser
  feitos NEGATIVOS de proposito? Se sim, a superposicao com INTERFERENCIA
  DESTRUTIVA pode preencher o pico que L171 exige (R_k linear decrescente)
  sem pagar o custo da amplitude.

CONSTRUCAO
      h_i = 1/2 + c * sum_{j=1..r} s_j * w((i - p_j) mod N)
  w = nucleo suave localizado (von Mises), s_j em {-1, +1}, p_j posicoes.
  h clipado em [0,1] e massa forçada por repara. Tudo verificado exato.

BUSCA
  r em {2,3,4,6,8}; c em grade; posicoes em grade regular (espacamento L/r)
  e sinais alternados (o padrao de interferencia mais destrutivo em t=L/2).
  Ainda: refino local nas posicoes do melhor.

CONTROLES
  C-A constante -> 0.5 exato.
  C-B o melhor candidato tem de ser confirmado pelo verificador RACIONAL com
      diff < 1e-6, senao o numero nao vale.
  C-C r=1 com mesmo nucleo serve de referencia (superposicao trivial).
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_lift import repara


def bound_float(h):
    N = len(h)
    melhor = -1.0
    for k in range(-(N - 1), N):
        if k >= 0:
            T = float(np.dot(h[:N - k], 1.0 - h[k:]))
        else:
            m = -k
            T = float(np.dot(h[m:], 1.0 - h[:N - m]))
        O = 2.0 * T / N
        if O > melhor:
            melhor = O
    return melhor


def nucleo(N, kappa):
    """von Mises centrado, em [0,1], ciclico."""
    t = 2 * np.pi * np.arange(N) / N
    v = np.exp(kappa * np.cos(t))
    v -= v.min()
    if v.max() > 1e-12:
        v /= v.max()
    return v


def monta(N, w, c, pos, sinais):
    h = np.full(N, 0.5)
    for p, s in zip(pos, sinais):
        h += c * s * np.roll(w, int(p))
    return h


def massa(h, alvo=0.5):
    h = np.clip(h, 0.0, 1.0)
    for _ in range(80):
        d = alvo - h.mean()
        if abs(d) < 1e-13:
            break
        h = h + d * (1.0 - h) if d > 0 else h + d * h
        h = np.clip(h, 0.0, 1.0)
    return h


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 101
    print("=" * 96)
    print(f"C5 -- SUPERPOSICAO COM INTERFERENCIA CONTROLADA. N={N}")
    print("=" * 96)
    print("  referencia: cosseno nosso 0.3923736 | Haugland 0.380926853")
    print("  soma aleatoria (medida): r=1 0.4535 -> r=4 0.4704 (pior)")
    print()

    hc = np.full(N, 0.5)
    print(f"  [C-A] constante: {bound_float(hc):.9f} "
          f"{'OK' if abs(bound_float(hc)-0.5) < 1e-12 else 'FALHOU'}")
    print()

    melhor_global = (9.0, None)

    print(f"  {'r':>3} {'c':>6} {'kappa':>6} {'padrao':>10} {'bound':>11}")
    print("  " + "-" * 42)
    for r in (1, 2, 3, 4, 6, 8):
        for kappa in (2.0, 6.0, 14.0, 30.0):
            w = nucleo(N, kappa)
            for c in (0.20, 0.30, 0.40, 0.50):
                # padrao A: espacamento uniforme, sinais alternados
                passo = N / r
                pos = [(j * passo) % N for j in range(r)]
                for padrao, sinais in (("alternado", [(-1) ** j for j in range(r)]),
                                       ("todos+", [1] * r)):
                    if r == 1 and padrao == "alternado":
                        continue
                    h = massa(monta(N, w, c, pos, sinais))
                    v = bound_float(h)
                    if v < melhor_global[0]:
                        melhor_global = (v, {"r": r, "c": c, "kappa": kappa,
                                             "padrao": padrao,
                                             "pos": pos, "sinais": sinais,
                                             "h": h.copy()})
                        print(f"  {r:>3} {c:>6.2f} {kappa:>6.1f} {padrao:>10} "
                              f"{v:>11.7f}  <<")
    print()

    v, cfg = melhor_global
    print("=" * 96)
    print("MELHOR DA GRADE + REFINO LOCAL")
    print("=" * 96)
    print(f"  r={cfg['r']} c={cfg['c']} kappa={cfg['kappa']} padrao={cfg['padrao']}")
    print(f"  bound float inicial: {v:.9f}")

    # refino: perturba posicoes e c
    rng = np.random.default_rng(11)
    w = nucleo(N, cfg["kappa"])
    hbest = cfg["h"].copy()
    vbest = v
    for _ in range(2500):
        c = cfg["c"] * rng.uniform(0.8, 1.25)
        pos = [(p + rng.integers(-2, 3)) % N for p in cfg["pos"]]
        sinais = list(cfg["sinais"])
        if rng.random() < 0.35 and len(sinais) > 1:
            j = rng.integers(len(sinais))
            sinais[j] *= -1
        h = massa(monta(N, w, c, pos, sinais))
        vv = bound_float(h)
        if vv < vbest:
            vbest, hbest = vv, h.copy()
    print(f"  bound float refinado: {vbest:.9f}")

    # CONTROLE C-B: verificacao racional exata
    D = 10 ** 6
    wq = repara([int(round(float(x) * D)) for x in hbest], N, D)
    if wq is None:
        print("  repara falhou")
        return
    bv, kv, okv, _ = OS.verifica(wq, D)
    print(f"  verificado racional : {float(bv):.9f}  lag*={kv}  D={D}")
    print(f"  {'OK' if abs(float(bv)-vbest) < 1e-6 else 'DIVERGE -- descartar'}")
    print()
    print(f"  cosseno nosso      : 0.3923736")
    print(f"  Haugland           : 0.380926853")
    print(f"  diferenca          : {float(bv)-0.3923736:+.9f}")
    print()
    if float(bv) < 0.3923736 - 1e-6:
        print("  >>> INTERFERENCIA CONTROLADA BATE O COSSENO. Superposicao com")
        print("      sinais alternados e' a alavanca (nao a soma aleatoria).")
        np.save(f"results/interf_h_n{N}.npy", hbest)
    else:
        print("  >>> interferencia controlada NAO bate o cosseno simples.")
        print("      Os termos cruzados nao chegam a cancelar o suficiente para")
        print("      compensar a perda de amplitude. Registrado como negativo.")
    os.makedirs("results", exist_ok=True)
    json.dump({"N": N, "config": {k: vv for k, vv in cfg.items() if k != "h"},
               "float": float(vbest), "exato": float(bv), "lag": int(kv)},
              open(f"results/overlap_interf_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_interf_n{N}.json")


if __name__ == "__main__":
    main()
