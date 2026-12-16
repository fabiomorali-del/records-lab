"""C5 -- OTIMO DO EIXO VARIANCIA x SUAVIDADE: onde exatamente esta' o joelho.

RESULTADO ANTERIOR (medido, N=201, D=1e6, verificado racional)
  a=0.2  E[h^2]=0.260  O_0=0.480  C_1=0.258  bound=0.4800
  a=0.4  E[h^2]=0.290  O_0=0.420  C_1=0.288  bound=0.4742  <- melhor
  a=0.6  E[h^2]=0.340  O_0=0.320  C_1=0.339  bound=0.5240  <- estoura

MECANISMO VISIVEL NA TABELA: enquanto C_1 < E[h^2] o bound = O_0 (a variancia
manda). Quando C_1 alcanca E[h^2] (isto e', a correlacao entre vizinhas fica
tão alta quanto o segundo momento), o PLATO dos k!=0 assume e o bound explode.

Logo o otimo do eixo nao esta' em "variancia maxima" nem "suavidade maxima":
esta' no JOELHO onde C_1 alcanca E[h^2] com O_0 ainda baixo.

HIPOTESE REFINADA (falsificavel)
  existe a* tal que, para h = 1/2 + (a/2)*s com s de variancia 1 e correlacao
  fixa, o bound minimo sobre a e':
        min_a max( 1 - 2E[h^2](a),  1/2 - (1/2)C_1(a) )
  e o minimo ocorre quando os dois ramos SE IGUALAM:
        1 - 2E[h^2] = 1/2 - C_1/2
  Teste: varrer a fino em N grande e ver (i) onde o bound minimo fica,
  (ii) se nesse ponto os dois ramos estao de fato empatados.

CONTROLE (L139): a=0 tem de dar 0.5 exato (h constante).
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_suave import padrao_suave, repara


def analisa(w, D):
    N = len(w)
    mx = None
    for k in range(-(N - 1), N):
        if k >= 0:
            T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        else:
            m = -k
            T = sum(w[j + m] * (D - w[j]) for j in range(N - m))
        if mx is None or T > mx:
            mx = T
    E2 = sum((w[i] / D) ** 2 for i in range(N)) / N
    C1 = sum((w[i] / D) * (w[i + 1] / D) for i in range(N - 1)) / (N - 1)
    return 2 * mx / (N * D * D), E2, C1


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 401
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    L = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    print("=" * 92)
    print(f"C5 -- JOELHO do eixo variancia x suavidade.  N={N}  D={D}  L={L}")
    print("=" * 92)
    print(f"  referencia: 0.380855628   baseline estrutura-zero: 0.5")
    print()
    print(f"  {'a':>6} {'E[h^2]':>9} {'ramo O_0':>10} {'C_1':>9} "
          f"{'ramo plato':>11} {'bound':>11} {'quem manda':>11}")
    print("  " + "-" * 76)
    rng = np.random.default_rng(20261214)
    s = padrao_suave(N, L, rng)
    if s is None:
        print("  padrao degenerado")
        return
    # CONTROLE a=0
    w0 = repara([int(round(0.5 * D))] * N, N, D)
    b0, E20, C10 = analisa(w0, D)
    print(f"  {'0.0':>6} {E20:>9.5f} {1-2*E20:>10.5f} {C10:>9.5f} "
          f"{0.5-C10/2:>11.5f} {b0:>11.7f} {'constante':>11}  [CONTROLE]")
    if abs(b0 - 0.5) > 1e-12:
        print("  CONTROLE FALHOU: abortar")
        return

    linhas = []
    melhor = (2.0, None)
    for a in np.arange(0.05, 0.95, 0.025):
        h = np.clip(0.5 + (a / 2.0) * s, 0.0, 1.0)
        w = repara([int(round(float(x) * D)) for x in h], N, D)
        if w is None:
            continue
        b, E2, C1 = analisa(w, D)
        bv, kv, okv, _ = OS.verifica(w, D)
        if not okv:
            continue
        ramo0 = 1 - 2 * E2
        ramopl = 0.5 - C1 / 2
        quem = "O_0" if ramo0 >= ramopl else "plato"
        print(f"  {a:>6.3f} {E2:>9.5f} {ramo0:>10.5f} {C1:>9.5f} "
              f"{ramopl:>11.5f} {float(bv):>11.7f} {quem:>11}")
        linhas.append({"a": float(a), "E_h2": E2, "ramo_O0": float(ramo0),
                       "C_1": C1, "ramo_plato": float(ramopl),
                       "bound": float(bv), "lag": kv})
        if float(bv) < melhor[0]:
            melhor = (float(bv), float(a))
    print()
    b, a = melhor
    print("=" * 92)
    print("RESULTADO")
    print("=" * 92)
    print(f"  melhor bound : {b:.7f}  em a = {a:.3f}")
    print(f"  ganho sobre 0.5        : {0.5 - b:+.7f}")
    print(f"  gap para o recorde     : {b - 0.380855628:+.7f}")
    # verifica o joelho: os ramos empatam no otimo?
    lin = [l for l in linhas if abs(l["a"] - a) < 1e-9][0]
    dif = lin["ramo_O0"] - lin["ramo_plato"]
    print(f"  no otimo: ramo O_0 = {lin['ramo_O0']:.5f}, "
          f"ramo plato = {lin['ramo_plato']:.5f}, diferenca = {dif:+.5f}")
    if abs(dif) < 0.01:
        print("  >>> JOELHO CONFIRMADO: os dois ramos empatam no minimo.")
        print("      A parede e' o balanceamento exato variancia x correlacao.")
    else:
        print("  >>> desempate: o ramo dominante e' "
              f"{'O_0' if dif > 0 else 'plato'}. O joelho nao esta' na varredura.")
    os.makedirs("results", exist_ok=True)
    json.dump(linhas, open(f"results/overlap_joelho_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_joelho_n{N}.json")


if __name__ == "__main__":
    main()
