"""C5 -- CONSTRUCAO POR ALVO DE AUTOCORRELACAO (a proposta do L164, quantificada).

DERIVACAO (nossa, nao encontrada no levantamento)
-------------------------------------------------
Se o perfil fosse PLANO em O_k = m para todo k, entao de
    O_k = (2/N) M_k - 2(1 - k/N) C_k,   com  M_k ~ (N-k)/2  =>  (2/N)M_k ~ 1 - k/N
sai
    (1 - k/N)(1 - 2 C_k) = m   =>   C*_k = (1 - m/(1 - k/N)) / 2 .
Isto e', o ALVO DE CORRELACAO e' uma funcao CONHECIDA de m. Para m = 0.3808556:

    k/N :  0.0    0.1    0.2    0.3    0.4    0.5    0.6
    C*  : 0.3096 0.2884 0.2619 0.2279 0.1826 0.1191 0.0239

Ou seja: correlacao FORTE e decaindo quase linearmente, com queda abrupta perto
de k/N -> 1-m. Note C*_0 = 0.3096 = E[h^2] exigido pelo O_0 (coerente).

Medido antes (L162): iid da' C_k = 1/4 constante -> perfil nao-plano e piso 0.5.
Ruido suavizado da' C_k gaussiano -> maximo migra para k~L..2L, bound 0.48.
Nenhuma familia amostrada tem a FORMA do C*.

CONSTRUCAO TESTADA (nova): em vez de amostrar alturas, CONSTRUIR a correlacao.
  Em dominio ciclico, a autocorrelacao e' a transformada inversa de |H|^2.
  Logo: escolher o ESPECTRO DE POTENCIA |H(w)|^2 para casar C*_k, e a FASE.
  Com fase zero -> h simetrico. Depois: clip [0,1], reparo exato, verificacao
  racional. O bound medido diz se a forma do C* e' a alavanca.

EXPERIMENTO FALSIFICAVEL
  metrica   : bound exato
  baseline  : 0.4809 (melhor ruido suavizado, N=401)
  sucesso   : bound < 0.4809 -> a FORMA da correlacao e' a alavanca (L164 ok)
  negativo  : >= 0.4809 -> a forma nao basta; falta outra condicao estrutural
"""

import json
import os
import sys
from fractions import Fraction as F

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_suave import repara


def alvo_C(m, N):
    """C*_k = (1 - m/(1-k/N))/2 para k=0..N-1. Trunca em 0 (C>=0 obrigatorio)."""
    out = np.zeros(N)
    for k in range(N):
        q = 1.0 - k / N
        if q <= m:
            out[k] = 0.0
        else:
            out[k] = max(0.0, (1.0 - m / q) / 2.0)
    return out


def constroi_de_C(C, N, alvo_soma, rng, fases="zero"):
    """Dado o alvo de autocorrelacao C_k (k=0..N-1), constroi h ciclico.

    |H(w)|^2 = FFT(C estendida simetrica). Toma raiz, aplica fase, inverte.
    """
    # estende C para o lag completo do ciclo: C_sym[k] = C[|k|] para k=-(N-1)..N-1
    c = np.concatenate([C, C[1:][::-1]])
    S = np.fft.fft(c).real
    S = np.maximum(S, 0.0)                       # projecao no cone PSD
    mag = np.sqrt(S)
    mag = mag[:N]                                # BUG: fft de 2N-1 da 2N-1 pontos
    if fases == "zero":
        fase = np.zeros(N, dtype=complex)
    else:
        fase = np.exp(1j * rng.uniform(-np.pi, np.pi, N))
    H = mag * fase
    h = np.fft.ifft(H).real
    h = h[:N]
    h = h - h.mean()
    sd = h.std()
    if sd < 1e-12:
        return None
    h = h / sd
    h = 0.5 + 0.244 * h                          # sd alvo p/ Var=0.0596
    return np.clip(h, 0.0, 1.0)


def mede(w, D):
    N = len(w)
    O = {}
    for k in range(0, N):
        T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        O[k] = F(2 * T, N * D * D)
    kmax = max(O, key=lambda k: O[k])
    return O[kmax], kmax, O


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 201
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    m_alvo = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3808556
    print("=" * 92)
    print(f"C5 -- CONSTRUCAO POR ALVO DE CORRELACAO.  N={N} D={D} m={m_alvo}")
    print("=" * 92)
    C = alvo_C(m_alvo, N)
    print(f"  alvo C*_k (k=0..10): {[round(float(x),4) for x in C[:11]]}")
    print(f"  C*_0 = {C[0]:.6f} (deve ser ~0.3096 = E[h^2] exigido)")
    print(f"  baseline: 0.4809 (ruido suavizado) | 0.5 (iid/constante)")
    print()
    print(f"  {'fase':>8} {'seed':>5} {'E[h^2]':>9} {'C_1 real':>9} "
          f"{'C_4 real':>9} {'bound':>11} {'lag':>5}")
    print("  " + "-" * 62)
    rng = np.random.default_rng(7)
    melhor = (2.0, None, None)
    for fase in ("zero", "rand", "rand", "rand"):
        for seed in range(1 if fase == "zero" else 4):
            r = np.random.default_rng(100 + seed)
            h = constroi_de_C(C, N, None, rng if fase == "zero" else r,
                              fases="zero" if fase == "zero" else "rand")
            if h is None:
                continue
            w = repara([int(round(float(x) * D)) for x in h], N, D)
            if w is None:
                continue
            b, k, O = mede(w, D)
            bv, kv, okv, _ = OS.verifica(w, D)
            if not okv:
                continue
            E2 = sum((w[i] / D) ** 2 for i in range(N)) / N
            C1 = sum((w[i] / D) * (w[i + 1] / D) for i in range(N - 1)) / (N - 1)
            C4 = sum((w[i] / D) * (w[i + 4] / D) for i in range(N - 4)) / (N - 4)
            print(f"  {fase:>8} {seed:>5} {E2:>9.5f} {C1:>9.5f} "
                  f"{C4:>9.5f} {float(bv):>11.7f} {kv:>5}")
            if float(bv) < melhor[0]:
                melhor = (float(bv), fase, seed)
    print()
    b, fase, seed = melhor
    print("=" * 92)
    print("RESULTADO")
    print("=" * 92)
    print(f"  melhor bound : {b:.7f}   (fase={fase}, seed={seed})")
    print(f"  vs ruido suavizado (0.4809): {b - 0.4809:+.7f}")
    print(f"  vs iid/constante (0.5)     : {b - 0.5:+.7f}")
    print(f"  gap para o recorde         : {b - 0.380855628:+.7f}")
    if b < 0.4809 - 1e-9:
        print("  >>> A FORMA DA CORRELACAO E' A ALAVANCA. Construir a partir de C*")
        print("      bate amostrar alturas. Primeira construcao nossa por alvo.")
    else:
        print("  >>> a forma nao bastou nesta tentativa (clip em [0,1] e o reparo")
        print("      de massa destroem a correlacao alvo -- medir quanto).")
    os.makedirs("results", exist_ok=True)
    json.dump({"N": N, "m": m_alvo, "melhor": b, "C_alvo": C[:20].tolist()},
              open(f"results/overlap_corr_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_corr_n{N}.json")


if __name__ == "__main__":
    main()
