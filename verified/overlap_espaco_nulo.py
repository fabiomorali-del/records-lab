"""C5 -- BUSCA NO ESPACO NULO do plato (8 dimensoes que ninguem explorou).

O QUE FOI MEDIDO ANTES
----------------------
Haugland (N=51) tem plato O_k = m em k=+-2..+-18 (17 lags). Jacobiano das
igualdades do plato + massa, em 26 variaveis (simetria): rank 18, NULIDADE 8,
sv_min = 1.93e-02 (bem condicionado). Logo existe uma variedade de dimensao 8
ao longo da qual o plato e a massa sao preservados em primeira ordem.

Partindo exatamente de Haugland o SLSQP hibrido da' delta = +0.000000000
(estacionario). Mas estacionario em primeira ordem NAO e' minimo local: os
lags de fora tem derivada direcional NAO NULA ao longo do espaco nulo
(|proj| entre 2.1e-02 e 6.4e-02). Existe, portanto, direcao que muda o bound
externo sem tocar no plato -- e a pergunta e' se alguma delas DESCE.

TECNICA
  Base ortonormal Z (26 x 8) do espaco nulo do Jacobiano.
  h(a) = h_Haugland + reshape(Z @ a),  a em R^8 (com simetria aplicada)
  Para cada a: reconstroi h, normaliza massa exatamente, quantiza, roda o
  VERIFICADOR RACIONAL e devolve o bound verdadeiro. Nada de proxy.
  Busca: (1) descida coordenada em a; (2) recozimento leve; (3) multistart.

POR QUE ISSO E' DIFERENTE DO L197/L201
  L197 mexia em h livremente e o SLSQP voltava ao mesmo ponto (joelho).
  Aqui so' mexo em direcoes que PRESERVAM o plato por construcao, entao nao ha
  joelho: o plato esta' congelado e o objetivo efetivo e' so' o maximo externo.
  Se Haugland for um minimo local genuino, isso aparece como "nenhuma direcao
  do nulo desce". Se nao for, achamos uma direcao.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_val, O_grad, O_all
from overlap_hibrido import expand, expand_grad
import haugland_2016 as HG


def base_nula(h, W, N):
    """Base ortonormal do espaco nulo do Jacobiano (plato + massa)."""
    k = (N + 1) // 2
    J = [expand_grad(O_grad(h, t), N) for t in W]
    J.append(expand_grad(np.ones(N), N))
    J = np.array(J)
    U, S, Vt = np.linalg.svd(J)
    r = int((S > 1e-10 * S[0]).sum())
    return Vt[r:].T, r, S


def aplica(h, Z, a, N):
    """h + Z a, com simetria, reprojetado para sum = N/2 exato e [0,1]."""
    k = (N + 1) // 2
    v = h[:k] + Z @ a
    v = np.clip(v, 0.0, 1.0)
    hh = expand(v, N)
    # massa exata: empurrao proporcional
    for _ in range(200):
        d = N / 2.0 - hh.sum()
        if abs(d) < 1e-14:
            break
        hh = np.clip(hh + d * ((1.0 - hh) if d > 0 else hh), 0.0, 1.0)
    return hh


def bound_racional(h, N, D=10 ** 6):
    w = repara([int(round(float(x) * D)) for x in h], N, D)
    if w is None:
        return 9.0, None
    bv, kv, ok, _ = OS.verifica(w, D)
    return float(bv), kv


def main():
    print("=" * 100)
    print("C5 -- BUSCA NO ESPACO NULO DO PLATO (Haugland e minimo local de verdade?)")
    print("=" * 100)
    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    W = list(range(2, 19))

    Z, r, S = base_nula(hg, W, N)
    print(f"  Jacobiano: rank={r}, nulidade={Z.shape[1]}, "
          f"sv_min={S[r-1]:.2e}, sv_max={S[0]:.2e}")
    print(f"  dimensao do espaco nulo: {Z.shape[1]}")
    print()

    b0, k0 = bound_racional(hg, N)
    print(f"  referencia Haugland (verificador racional): {b0:.12f}  lag*={k0}")
    print()

    # ---- 1. derivadas direcionais do bound externo
    print("  [1] DIRECOES DO NULO: alguma e' de descida do bound externo?")
    o, ks = O_all(hg)
    fora = [t for t in ks if t not in W and t != 0]
    amostra = np.linspace(-0.02, 0.02, 9)
    achou = False
    for j in range(Z.shape[1]):
        vals = []
        for s in amostra:
            a = np.zeros(Z.shape[1])
            a[j] = s
            h = aplica(hg, Z, a, N)
            b, _ = bound_racional(h, N, D=10 ** 5)
            vals.append(b)
        melhor = min(vals)
        flag = ""
        if melhor < b0 - 1e-9:
            flag = "  <<< DESCE"
            achou = True
        print(f"      dir {j}: min={melhor:.9f}  max={max(vals):.9f}  "
              f"delta_min={melhor-b0:+.2e}{flag}")
    print()
    if not achou:
        print("      Nenhuma das 8 direcoes puras desce em passo curto.")
    print()

    # ---- 2. descida coordenada em a (passo adaptativo)
    print("  [2] DESCIDA COORDENADA EM a (8 dims, verificador racional a cada ponto)")
    a = np.zeros(Z.shape[1])
    melhor = b0
    h_best = hg.copy()
    passo = 0.02
    for it in range(40):
        melhorou = False
        for j in range(Z.shape[1]):
            for sgn in (+1, -1):
                a2 = a.copy()
                a2[j] += sgn * passo
                h = aplica(hg, Z, a2, N)
                b, kk = bound_racional(h, N, D=10 ** 6)
                if b < melhor - 1e-10:
                    melhor, h_best, a = b, h, a2
                    melhorou = True
        if not melhorou:
            passo *= 0.5
            if passo < 1e-5:
                break
        if it % 5 == 0 or melhorou:
            print(f"      it{it:>3} melhor={melhor:.9f} passo={passo:.2e} "
                  f"delta={melhor-b0:+.2e}")
    print(f"      FINAL: {melhor:.9f}  delta vs Haugland = {melhor-b0:+.9f}")
    print()

    # ---- 3. o plato se manteve?
    print("  [3] O PLATO SE MANTEVE no melhor ponto? (senao a busca saiu da variedade)")
    o2, ks2 = O_all(h_best)
    jan = [O_val(h_best, t) for t in W]
    print(f"      janela: min={min(jan):.9f} max={max(jan):.9f} "
          f"spread={max(jan)-min(jan):.2e}")
    print(f"      max externo = {max(o2[i] for i in range(len(ks2)) if ks2[i] not in W):.9f}")
    print(f"      max global  = {o2.max():.9f}")
    print()

    print("=" * 100)
    if melhor < b0 - 1e-7:
        print(f"  *** DESCEU: Haugland NAO e' minimo local. {melhor:.9f} "
               f"({melhor-b0:+.2e}) ***")
        print("      Direcao nova encontrada no espaco nulo do plato.")
    else:
        print(f"  Haugland e' MINIMO LOCAL no espaco nulo do plato tambem.")
        print(f"      8 direcoes exploradas, descida coordenada, passo ate' 1e-5:")
        print(f"      nenhuma melhora sobre {b0:.12f}.")
    print("=" * 100)

    os.makedirs("results", exist_ok=True)
    json.dump({"haugland": b0, "final": float(melhor),
               "delta": float(melhor - b0), "nulidade": int(Z.shape[1]),
               "h_melhor": [float(x) for x in h_best],
               "plato_spread": float(max(jan) - min(jan))},
              open("results/overlap_espaco_nulo.json", "w"), indent=1)
    print("\n  gravado: results/overlap_espaco_nulo.json")


if __name__ == "__main__":
    main()
