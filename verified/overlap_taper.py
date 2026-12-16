"""C5 -- COMPACTIFICACAO: taper de borda na familia cosseno (a ideia que falta).

O QUE MOTIVOU (dado medido, nao metafora)
-----------------------------------------
Nossa melhor familia (L172), estavel em 6 resolucoes:
      h_i = 1/2 + 0.33 cos(2 pi 2 (i+1/2)/N)        bound = 0.3923736
Ela comeca ALTA nas duas pontas: h_0 = 0.83, h_{N-1} = 0.83.

Haugland (0.380926853) faz o OPOSTO: blocos de ZERO nas pontas.
      h[0..4] = 0,  h[46..50] = 0,  3 celulas em 1.0, 38 intermediarias
      (palindromo: h[i] = h[N-1-i] verificado)

Nunca testamos a familia cosseno COM taper de borda. Esta e' a hipotese.

FAMILIA (1 parametro novo, p; p=0 reproduz o valor conhecido)
      h_i = 1/2 + a * cos(2 pi theta x_i) * sin(pi x_i)^p ,   x_i = (i+1/2)/N

      p = 0  -> cosseno puro            (CONTROLE: tem de dar 0.3923736)
      p = 1  -> comprime a borda suavemente, h -> 1/2 nas pontas
      p = 2  -> comprime mais forte

x in (0,1) garante sin > 0, entao a potencia e' bem definida.

DIAGNOSTICO ESTRUTURAL INCLUIDO (fato novo sobre os lags negativos)
  A especificacao tem 2N-1 lags:
      k=+m:  T = sum_{i<N-m} h_i (1 - h_{i+m})
      k=-m:  T = sum_{j<N-m} h_{j+m} (1 - h_j)
  Subtraindo:
      T_{+m} - T_{-m} = sum_{i<N-m} h_i - sum_{i>=m} h_i
                      = (massa das m primeiras celulas) - (massa das m ultimas)
  Logo os lags negativos NAO sao redundantes em geral -- eles COBRAM desequilibrio
  de massa entre as duas pontas. Para construcao palindromica sao exatamente
  redundantes (Haugland e' palindromo). Isso explica por que o otimizador do
  L177 conseguiu explorar amassamento de um lado: ele so' via k>=0.

CRITERIO DE RESULTADO (L184, obrigatorio)
  bound < 0.3923736  E  estavel em N=101/201/401  E  k*/N constante.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara


def bound_float(h):
    N = len(h)
    melhor = -1.0; km = None
    for k in range(-(N - 1), N):
        if k >= 0:
            T = float(np.dot(h[:N - k], 1.0 - h[k:]))
        else:
            m = -k
            T = float(np.dot(h[m:], 1.0 - h[:N - m]))
        O = 2.0 * T / N
        if O > melhor:
            melhor, km = O, k
    return melhor, km


def massa(h, alvo=0.5):
    h = np.clip(h, 0.0, 1.0)
    for _ in range(80):
        d = alvo - h.mean()
        if abs(d) < 1e-13:
            break
        h = h + d * (1.0 - h) if d > 0 else h + d * h
        h = np.clip(h, 0.0, 1.0)
    return h


def h_taper(N, a, theta, p):
    x = (np.arange(N) + 0.5) / N
    return massa(0.5 + a * np.cos(2 * np.pi * theta * x) * np.sin(np.pi * x) ** p)


def diagnostico_lags(w, D, N):
    """T_{+m} - T_{-m} = (massa primeiras m) - (massa ultimas m)."""
    linhas = []
    for m in (2, 5, 10):
        Tp = sum(w[i] * (D - w[i + m]) for i in range(N - m))
        Tm = sum(w[j + m] * (D - w[j]) for j in range(N - m))
        esq = int(sum(w[:m]) - sum(w[N - m:]))
        # previsao: (T+ - T-)*D = D*(S_ini - S_fim)  [em unidades inteiras]

        linhas.append((m, Tp, Tm, Tp - Tm, esq))
    return linhas


def main():
    print("=" * 96)
    print("C5 -- COMPACTIFICACAO: taper de borda na familia cosseno")
    print("=" * 96)

    # CONTROLE p=0
    print("  [CONTROLE] p=0 tem de reproduzir a familia ja' medida")
    for N in (101, 201, 401):
        h = h_taper(N, 0.33, 2.0, 0.0)
        v, k = bound_float(h)
        print(f"      N={N:>4}: {v:.9f}  lag*={k}")
    print()

    # DIAGNOSTICO dos lags negativos
    print("  [DIAGNOSTICO] lags negativos cobram desequilibrio das pontas")
    import haugland_2016 as HG
    D = 10 ** 6
    N = len(HG.h_values)
    wq = repara([int(round(float(x) * D)) for x in HG.h_values], N, D)
    print(f"      Haugland palindromo? {list(wq) == list(wq[::-1])}")
    print(f"      {'m':>3} {'T_+m':>14} {'T_-m':>14} {'T+ - T-':>10} "
          f"{'S_ini-S_fim':>13}")
    for m, Tp, Tm, dif, esq in diagnostico_lags(wq, D, N):
        print(f"      {m:>3} {Tp:>14} {Tm:>14} {dif:>10} {esq:>13}")
    print("      -> palindromo forca T+ = T- (diferenca 0): lags negativos")
    print("         redundantes para construcao simetrica, e restricao real")
    print("         para assimetrica.")
    print()

    # VARREDURA
    print(f"  {'a':>5} {'theta':>6} {'p':>5} {'bound':>11} {'lag*':>6} {'k*/N':>7}")
    print("  " + "-" * 46)
    melhor = (9.0, None)
    linhas = []
    for N in (101, 201, 401):
        if N != 101:
            continue
        for a in (0.28, 0.33, 0.38, 0.44, 0.50):
            for theta in (1.8, 2.0, 2.2):
                for p in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0):
                    h = h_taper(N, a, theta, p)
                    v, k = bound_float(h)
                    linhas.append({"a": a, "theta": theta, "p": p,
                                   "bound": float(v), "lag": int(k)})
                    if v < melhor[0]:
                        melhor = (v, (a, theta, p, k))
                        print(f"  {a:>5.2f} {theta:>6.2f} {p:>5.1f} {v:>11.7f} "
                              f"{k:>6} {k/N:>7.3f}  <<")

    v, (a, theta, p, k) = melhor
    print()
    print("=" * 96)
    print("CONVERGENCIA DO MELHOR (criterio L184)")
    print("=" * 96)
    print(f"  (a, theta, p) = ({a}, {theta}, {p})")
    print(f"  {'N':>5} {'float':>12} {'exato':>12} {'lag*':>6} {'k*/N':>7}")
    vals = []
    for N in (101, 201, 401, 801):
        h = h_taper(N, a, theta, p)
        vf, kf = bound_float(h)
        Dq = 10 ** 6
        wq = repara([int(round(float(x) * Dq)) for x in h], N, Dq)
        bv, kv, ok, _ = OS.verifica(wq, Dq)
        vals.append(float(bv))
        print(f"  {N:>5} {vf:>12.9f} {float(bv):>12.9f} {kv:>6} {kv/N:>7.3f}")
    spread = max(vals) - min(vals)
    print()
    print(f"  spread = {spread:.2e}   (criterio: < 1e-3 para ser estrutura)")
    print(f"  cosseno sem taper (referencia): 0.392373600")
    print()
    if min(vals) < 0.3923736 - 1e-5 and spread < 1e-3:
        print("  >>> TAPER MELHORA E CONVERGE. Compactificacao de borda e' alavanca.")
    elif min(vals) < 0.3923736 - 1e-5:
        print("  >>> melhora local mas NAO converge: ruido de busca (L184).")
    else:
        print("  >>> taper NAO melhora o cosseno. A borda alta nao e' o problema.")
    os.makedirs("results", exist_ok=True)
    json.dump({"melhor": {"a": a, "theta": theta, "p": p, "bound": float(v)},
               "convergencia": vals, "spread": float(spread), "scan": linhas},
              open("results/overlap_taper.json", "w"), indent=1)
    print("\n  gravado: results/overlap_taper.json")


if __name__ == "__main__":
    main()
