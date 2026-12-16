"""C5 -- TESE DO L164: a unica alavanca e' o trade-off variancia x suavidade.

ESTRUTURA QUE MOTIVOU (toda medida nesta sessao)
------------------------------------------------
  O_k = (2/N) M_k - 2(1-k/N) C_k,   M_k = sum_{i<N-k} h_i,  C_k = corr. normalizada

  k=0 : O_0 = 1 - 2 E[h^2]  ->  quer VARIANCIA GRANDE (E[h^2] alto) para O_0 cair
  k!=0: O_k cai quando C_k sobe -> quer SUAVIDADE (autocorrelacao alta)

  E os dois estao em conflito: por Cauchy-Schwarz C_k <= C_0 = E[h^2], e para
  C_k ficar perto de C_0 em k>0 e' preciso h suave -- mas h suave tem variancia
  pequena. h em [0,1] limita a variancia a 1/4 (maximo em h in {0,1}).

  Medido antes: iid -> C_k = 1/4 exato (k!=0) -> O_k -> 0.5. Constante -> 0.5.
  Entao O piso de 0.5 visto ate' agora e' o piso do CASO SEM ESTRUTURA.

FAMILIA TESTADA (2 parametros, ambos com significado)
  h_i = 1/2 + (a/2) * s_i
    a in [0,1]  : amplitude (controla E[h^2] = 1/4 + a^2/4)
    L           : comprimento de correlacao de s (controla o decaimento de C_k)
  s = ruido branco filtrado por nucleo gaussiano PERIODICO de largura L,
      centrado (media 0) e normalizado (variancia 1).
  Depois: clip em [0,1] e reparo exato de sum(w) = N*D/2. Sempre verificado.

EXPERIMENTO FALSIFICAVEL
  metrica   : bound = max_k O_k, Fracao exata (verificador racional)
  baseline  : 0.500000 (constante e iid)   |   alvo 0.380855628
  orcamento : varredura 2D, dezenas de segundos
  sucesso   : algum (a, L) da' bound < 0.5 -- prova que o eixo variancia/suavidade
              e' a alavanca real
  negativo  : todo o grid fica >= 0.5 -> L164 insuficiente; o piso de 0.5 nao e'
              variancia x suavidade e sim algo mais forte
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS


def repara(w, N, D):
    w = [int(x) for x in w]
    alvo = N * D // 2
    dif = alvo - sum(w)
    if dif:
        passo = dif // N
        if passo:
            for i in range(N):
                nv = w[i] + passo
                w[i] = D if nv > D else (0 if nv < 0 else nv)
        resto = dif - passo * N
        i = 0
        g = 0
        while resto != 0 and g < 8 * N + 8:
            j = i % N
            if resto > 0 and w[j] < D:
                w[j] += 1
                resto -= 1
            elif resto < 0 and w[j] > 0:
                w[j] -= 1
                resto += 1
            i += 1
            g += 1
    return w if 2 * sum(w) == N * D else None


def padrao_suave(N, L, rng):
    """Ruido branco filtrado por gaussiana PERIODICA de largura L. Media 0, var 1."""
    z = rng.standard_normal(N)
    t = np.arange(N)
    d = np.minimum(t, N - t)          # distancia ciclica
    k = np.exp(-0.5 * (d / max(L, 1e-9)) ** 2)
    k /= k.sum()
    s = np.real(np.fft.ifft(np.fft.fft(z) * np.fft.fft(k)))
    s -= s.mean()
    sd = s.std()
    if sd < 1e-12:
        return None
    return s / sd


def bound_e_C(w, D):
    """bound exato + C_k (float, so' diagnostico) + E[h^2]."""
    N = len(w)
    melhor = None
    O = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        else:
            m = -k
            T = sum(w[j + m] * (D - w[j]) for j in range(N - m))
        val = 2 * T
        O[k] = val
        if melhor is None or val > melhor:
            melhor = val
    E2 = sum((w[i] / D) ** 2 for i in range(N)) / N
    C = {}
    for k in (0, 1, 2, 4, 8):
        if k < N:
            C[k] = sum((w[i] / D) * (w[i + k] / D)
                       for i in range(N - k)) / (N - k)
    # melhor = 2*Tmax, e O = 2*T/(N D^2) -> bound = melhor/(N*D^2)
    return melhor / (N * D * D), E2, C


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    print("=" * 88)
    print(f"C5 -- TESE DO L164: variancia x suavidade.  N={N}  D={D}")
    print("=" * 88)
    print(f"  baseline (constante e iid) : 0.500000")
    print(f"  alvo (recorde)             : 0.380855628")
    print()
    print(f"  {'a':>5} {'L':>6} {'E[h^2]':>9} {'O_0':>9} {'C_1':>8} "
          f"{'C_4':>8} {'bound':>11}")
    print("  " + "-" * 64)
    linhas = []
    melhor = (2.0, None)
    rng = np.random.default_rng(20261214)
    for a in (0.2, 0.4, 0.6, 0.8, 1.0):
        for L in (1, 2, 3, 5, 8, 13, 21, 34):
            s = padrao_suave(N, L, rng)
            if s is None:
                continue
            h = 0.5 + (a / 2.0) * s
            h = np.clip(h, 0.0, 1.0)
            w = repara([int(round(x * D)) for x in h], N, D)
            if w is None:
                continue
            b, E2, C = bound_e_C(w, D)
            bv, kv, okv, _ = OS.verifica(w, D)
            if not okv:
                continue
            O0 = 1 - 2 * E2
            linhas.append({"a": a, "L": L, "E_h2": float(E2), "O_0": float(O0),
                           "C_1": C[1], "C_4": C[4], "bound": float(bv),
                           "lag": kv})
            print(f"  {a:>5.1f} {L:>6} {E2:>9.5f} {O0:>9.5f} {C[1]:>8.4f} "
                  f"{C[4]:>8.4f} {float(bv):>11.7f}")
            if float(bv) < melhor[0]:
                melhor = (float(bv), (a, L))
    print()
    print("=" * 88)
    print("RESULTADO")
    print("=" * 88)
    b, par = melhor
    print(f"  melhor bound na varredura : {b:.7f}   em (a, L) = {par}")
    print(f"  baseline                  : 0.500000")
    print(f"  ganho sobre o baseline    : {0.5 - b:+.7f}")
    print(f"  gap para o recorde        : {b - 0.380855628:+.7f}")
    print()
    if b < 0.4999:
        print("  >>> TESE CONFIRMADA: o eixo variancia x suavidade MOVE o bound")
        print("      abaixo de 0.5. E' a primeira familia nossa que supera o piso")
        print("      do caso sem estrutura (constante e iid).")
    else:
        print("  >>> TESE REFUTADA: nenhum (a,L) saiu de 0.5. O piso nao e'")
        print("      simplesmente variancia x suavidade gaussiana.")
    os.makedirs("results", exist_ok=True)
    json.dump(linhas, open(f"results/overlap_suave_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_suave_n{N}.json")


if __name__ == "__main__":
    main()
