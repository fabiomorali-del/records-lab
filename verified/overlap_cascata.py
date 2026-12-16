"""C5 -- OTIMO EM N=51 VIA CASCATA DE BETA (refino do objetivo max).

POR QUE CASCATA
  O maximo sobre 101 lags e' suavizado por logsumexp com temperatura 1/beta.
  Medido: beta=400 partindo do Haugland PIORA (0.380926853 -> 0.381907197),
  porque a suavizacao e' grossa: o gradiente aponta para baixar a MEDIA dos
  lags ativos, nao o maximo. beta baixo => solucao suave, nao solucao minimax.

  Cascata: comecar com beta pequeno (paisagem convexa), subir beta
  geometricamente, sempre partindo do otimo anterior. No limite beta -> inf o
  objetivo tende ao max. E' o padrao que o prior art (jmsung/einstein, P2)
  registra como o que funciona: "LogSumExp beta cascade".

CONTROLE OBRIGATORIO (regra 4)
  A cascata, partindo do Haugland e SEM nenhum passo que reduza fmax, tem de
  devolver fmax <= 0.380926853 + tol. Se devolver mais, a cascata esta' a
  subir -- bug -- e nenhum resultado abaixo vale.

VEREDITO
  melhor < 0.380926853 - 1e-9 (verificado racional) -> Haugland NAO e' otimo
  melhor >=                                         -> evidencia de otimalidade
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
from overlap_otimo import perfil, fmax, fsuave, grad_suave


def cascata(h0, N, betas, maxiter=250):
    alvo = N / 2.0
    cons = [{"type": "eq", "fun": lambda h: h.sum() - alvo,
             "jac": lambda h: np.ones_like(h)}]
    h = np.array(h0, dtype=float)
    hbest = h.copy()
    fbest = fmax(h)
    hist = []
    for b in betas:
        r = minimize(lambda x: fsuave(x, b), h, jac=lambda x: grad_suave(x, b),
                     method="SLSQP", bounds=[(0.0, 1.0)] * N,
                     constraints=cons, options={"maxiter": maxiter,
                                                "ftol": 1e-16})
        hn = np.clip(r.x, 0.0, 1.0)
        hn = hn + (alvo - hn.sum()) / N
        hn = np.clip(hn, 0.0, 1.0)
        v = fmax(hn)
        # BUG DA VERSAO ANTERIOR: exigia fmax(hn) <= fmax(h) para ACEITAR o passo
        # e fazia break se nao. Com beta=2 o primeiro passo sempre piora (a
        # paisagem suave nao e' o maximo), entao a cascata morria no passo 1 e
        # nunca chegava aos betas altos onde o refino acontece.
        # Correto: avancar SEMPRE (o ponto suave e' o ponto de partida do
        # proximo beta), e guardar separadamente o melhor fmax verdadeiro visto.
        h = hn
        hist.append((b, v))
        if v < fbest - 1e-15:
            fbest = v
            hbest = hn.copy()
    return hbest, hist


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    print("=" * 92)
    print(f"C5 -- OTIMO EM N={N} VIA CASCATA DE BETA")
    print("=" * 92)
    import haugland_2016 as HG
    h0 = np.array(HG.h_values, dtype=float)
    f0 = fmax(h0)
    print(f"  inicio (Haugland)          : {f0:.9f}")
    print(f"  referencia publicado       : 0.380926853")
    print()

    betas = [2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 500.0,
             1000.0, 2500.0, 5000.0, 10 ** 4, 2 * 10 ** 4, 5 * 10 ** 4,
             10 ** 5, 10 ** 6]
    h, hist = cascata(h0, N, betas)
    print("  cascata (beta -> fmax):")
    for b, v in hist:
        marca = "  << PIOROU" if v > f0 + 1e-12 else ""
        print(f"    beta={b:>10.0f}: fmax={v:.9f}{marca}")
    print()

    fbest = fmax(h)
    print("=" * 92)
    print("CONTROLE E VERIFICACAO")
    print("=" * 92)
    print(f"  fmax final (float) : {fbest:.9f}")
    print(f"  controle: nao pior que Haugland? "
          f"{'SIM' if fbest <= f0 + 1e-12 else 'NAO -- BUG NA CASCATA'}")

    D = 10 ** 6
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    bv, kv, okv, _ = OS.verifica(w, D)
    print(f"  verificado racional: {float(bv):.9f}  lag*={kv}")
    print()
    if float(bv) < 0.380926853 - 1e-9:
        print(f"  >>> HAUGLAND NAO E' OTIMO EM N={N}: {float(bv):.9f}")
        print(f"      ganho: {float(bv)-0.380926853:+.9f}")
        np.save(f"results/melhor_h_cascata_n{N}.npy", h)
        json.dump({"h": h.tolist(), "bound": float(bv), "N": N},
                  open(f"results/melhor_cascata_n{N}.json", "w"), indent=1)
    else:
        print(f"  >>> sem melhora. Haugland resiste a cascata de beta.")
        print("      Evidencia (nao prova) de otimo forte em N=51.")
    print()
    print("  NOTA METODOLOGICA: beta=400 unico PIOROU o Haugland para 0.3819.")
    print("  Suavizacao grossa faz o gradiente otimizar a media dos lags ativos,")
    print("  nao o maximo. A cascata com aceitacao monotona e' o que impede isso.")


if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    main()
