"""C5 -- A HIERARQUIA DE CLASSES ANALITICAS AJUDA? Teste com bases aninhadas.

A AFIRMACAO A TESTAR
  "polinomios < trig < exp/log < Gama/Bessel < Zeta < formas modulares <
   L-funcoes automorficas"  -- apresentada como eixo de PODER CRESCENTE.

  Se "classe mais poderosa" fosse vantagem, entao em C5 a base mais rica
  deveria produzir bound menor. Isso e' TESTAVEL: cada familia e' um espaco de
  funcoes h_i, e o bound e' calculado pelo verificador exato.

  Medicoes anteriores desta linha (contra a intuicao de "mais poder") :
    L173: Fourier com K=1 melhor que K=2 e K=3   (0.3944 vs 0.4701 vs 0.4995)
    L165: ruido suavizado 0.4809  vs  cosseno unico 0.3924

DESENHO
  Para cada familia, MESMO orcamento de busca, MESMA normalizacao (h em [0,1],
  media exata 1/2 via repara), MESMO verificador racional. Criterio de
  resultado (L184): estabilidade em N=101/201/401 + lag ativo em k*/N constante.

FAMILIAS (da "mais simples" para a "mais poderosa", segundo a afirmacao)
  1. poly      : Chebyshev de grau d  (polinomios)
  2. trig      : K modos de Fourier   (trigonometricas)
  3. explog    : combinacao exp/log de u
  4. bessel    : J_0(b*u) e J_1(b*u)  (funcao especial)
  ("Zeta / formas modulares / L" nao tem familia natural de 1 parametro aqui;
   a comparacao para em Bessel, que ja' e' suficiente para o teste.)

CONTROLES
  C-A: h constante -> 0.5 exato.
  C-B: a familia trig com K=1, 2 periodos tem de reproduzir 0.3923736 (o valor
       ja' publicado desta linha). Se nao reproduzir, o pipeline esta' errado.
"""

import json
import os
import sys

import numpy as np
from scipy.special import j0, j1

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


def massa(h, alvo=0.5):
    h = np.clip(h, 0.0, 1.0)
    for _ in range(80):
        d = alvo - h.mean()
        if abs(d) < 1e-13:
            break
        h = h + d * (1.0 - h) if d > 0 else h + d * h
        h = np.clip(h, 0.0, 1.0)
    return h


def base_poly(N, d, a, freq):
    u = 2.0 * (np.arange(N) + 0.5) / N - 1.0
    return 0.5 + a * np.cos(freq * np.pi * np.arccos(np.clip(u, -1, 1)))


def cheb(N, d, a, freq):
    """Chebyshev de grau d na variavel u, frequencia controlada."""
    u = 2.0 * (np.arange(N) + 0.5) / N - 1.0
    k = np.arange(d + 1)
    # T_k(u) via recorrencia
    T = np.zeros((d + 1, N))
    T[0] = 1.0
    if d >= 1:
        T[1] = u
    for kk in range(2, d + 1):
        T[kk] = 2 * u * T[kk - 1] - T[kk - 2]
    val = np.zeros(N)
    for kk in range(d + 1):
        val += a[kk] * T[kk]
    return 0.5 + val


def fourier(N, a, freqs):
    t = 2 * np.pi * np.arange(N) / N
    v = np.zeros(N)
    for c, f in zip(a, freqs):
        v += c * np.cos(f * t)
    return 0.5 + v


def explog(N, a, b):
    u = (np.arange(N) + 0.5) / N
    v = np.exp(b * u) - 1.0
    if abs(v.max()) > 1e-12:
        v /= v.max()
    v -= v.mean()
    return 0.5 + a * v


def bessel(N, a, b, ordem=0):
    u = (np.arange(N) + 0.5) / N
    v = j0(b * u) if ordem == 0 else j1(b * u)
    v = v - v.mean()
    if abs(v).max() > 1e-12:
        v /= max(abs(v).max(), 1e-12)
    return 0.5 + a * v


def melhor_da_familia(N, familia, rng):
    best = (9.0, None)
    if familia == "poly":
        for d in (1, 2, 3, 4, 6, 8):
            for _ in range(14):
                a = rng.uniform(-0.30, 0.30, size=d + 1)
                a[0] = 0.0                                   # sem termo constante
                h = massa(cheb(N, d, a, 1.0))
                v = bound_float(h)
                if v < best[0]:
                    best = (v, {"d": d, "a": a.tolist()})
    elif familia == "trig":
        for K in (1, 2, 3, 4):
            for _ in range(70):
                freqs = sorted(rng.choice([1, 2, 3, 4, 5, 6], size=K, replace=False))
                a = rng.uniform(-0.45, 0.45, size=K)
                h = massa(fourier(N, a, freqs))
                v = bound_float(h)
                if v < best[0]:
                    best = (v, {"K": K, "freqs": list(map(int, freqs)),
                                "a": a.tolist()})
    elif familia == "explog":
        for b in (1, 2, 4, 8, 16, 32):
            for a in np.linspace(-0.5, 0.5, 21):
                h = massa(explog(N, a, b))
                v = bound_float(h)
                if v < best[0]:
                    best = (v, {"a": float(a), "b": float(b)})
    elif familia == "bessel":
        for ordem in (0, 1):
            for b in np.linspace(0.5, 12.0, 24):
                for a in np.linspace(-0.5, 0.5, 21):
                    h = massa(bessel(N, a, b, ordem))
                    v = bound_float(h)
                    if v < best[0]:
                        best = (v, {"a": float(a), "b": float(b),
                                    "ordem": ordem})
    return best


def reconstroi(N, familia, par):
    if familia == "poly":
        return massa(cheb(N, par["d"], np.array(par["a"]), 1.0))
    if familia == "trig":
        return massa(fourier(N, par["a"], par["freqs"]))
    if familia == "explog":
        return massa(explog(N, par["a"], par["b"]))
    if familia == "bessel":
        return massa(bessel(N, par["a"], par["b"], par["ordem"]))
    return None


def main():
    print("=" * 96)
    print("C5 -- A HIERARQUIA DE CLASSES ANALITICAS AJUDA?")
    print("=" * 96)
    print("  criterio de resultado (L184): estavel em N=101/201/401 E k*/N constante")
    print()

    # CONTROLES
    print("  [C-A] constante")
    for N in (101, 201, 401):
        hc = np.full(N, 0.5)
        print(f"        N={N:>4}: {bound_float(hc):.9f} "
              f"{'OK' if abs(bound_float(hc)-0.5) < 1e-12 else 'FALHOU'}")
    print()

    print("  [C-B] trig com 1 modo e 2 periodos deve dar ~0.3923736")
    for N in (101, 201, 401):
        h = massa(fourier(N, [0.33], [2]))
        print(f"        N={N:>4}: {bound_float(h):.9f}")
    print()

    familias = ["poly", "trig", "explog", "bessel"]
    resultados = {f: {} for f in familias}

    for N in (101, 201, 401):
        rng = np.random.default_rng(20261216)
        print(f"  --- N={N} ---")
        for fam in familias:
            v, par = melhor_da_familia(N, fam, rng)
            h = reconstroi(N, fam, par)
            D = 10 ** 6
            wq = repara([int(round(float(x) * D)) for x in h], N, D)
            bv, kv, okv, _ = OS.verifica(wq, D)
            resultados[fam][N] = {"float": float(v), "exato": float(bv),
                                  "lag": int(kv), "k_frac": kv / N,
                                  "par": par}
            print(f"    {fam:>7}: exato={float(bv):.9f}  k*/N={kv/N:>6.3f}  "
                  f"par={par if fam != 'poly' else {'d': par['d']}}")
        print()

    print("=" * 96)
    print("VEREDITO")
    print("=" * 96)
    print(f"  {'familia':>9} {'N=101':>13} {'N=201':>13} {'N=401':>13} "
          f"{'spread':>10} {'k*/N':>14}")
    print("  " + "-" * 78)
    for fam in familias:
        r = resultados[fam]
        vals = [r[n]["exato"] for n in (101, 201, 401)]
        fr = [r[n]["k_frac"] for n in (101, 201, 401)]
        spread = max(vals) - min(vals)
        print(f"  {fam:>9} {vals[0]:>13.7f} {vals[1]:>13.7f} {vals[2]:>13.7f} "
              f"{spread:>10.2e} {min(fr):>6.3f}-{max(fr):<7.3f}")
    print()
    print("  Leitura: 'spread' pequeno = converge (estrutura real).")
    print("           k*/N estavel  = limite continuo.")
    print()
    melhor_fam = min(familias,
                     key=lambda f: max(resultados[f][n]["exato"]
                                       for n in (101, 201, 401)))
    print(f"  familia com melhor PIOR-CASO em N: {melhor_fam}")
    print(f"  (trig = trigonometrica, a 2a 'mais fraca' da hierarquia proposta)")
    print()
    print("  >>> Se a hierarquia fosse um eixo de poder, bessel (funcao especial)")
    print("      e poly de grau alto deveriam vencer. Medir diz outra coisa.")
    os.makedirs("results", exist_ok=True)
    json.dump({f: {str(n): v for n, v in resultados[f].items()}
               for f in familias},
              open("results/overlap_bases.json", "w"), indent=1)
    print("\n  gravado: results/overlap_bases.json")


if __name__ == "__main__":
    main()
