"""C5 -- TESTE DE TOEPLITZ: o patamar de lags e' REALIZAVEL?

L200 diz que o otimo tem patamar: O_k = m constante numa janela k em [k1,k2].
Pelo L171 (s = 2h-1, R_k = autocorrelacao):
    O_k = (1 - k/N)(1 - R_k)/2
Exigir O_k = m na janela EQUIVALE a especificar
    R_k = 1 - 2m/(1 - k/N)          (identidade, nao aproximacao)
Fora da janela, R_k livre (sujeito a R_k >= -1).

CRITERIO EXATO DE REALIZABILIDADE (nao heuristico)
    Existe sequencia real s (0 <= h <= 1  <=>  -1 <= s <= 1) com essa
    autocorrelacao somente se a matriz de Toeplitz
        A_ij = R_{|i-j|},   i,j = 0..N-1
    e' positivamente semi-definida (teorema de Herglotz / Bochner).
Se A tem autovalor negativo, o patamar e' IMPOSSIVEL -- nenhuma construcao,
nenhum otimizador, nenhuma familia chega la'. Se A e' PSD, o patamar e'
realizavel em principio (falta a restricao -1 <= s <= 1, que e' mais fina).

Este teste separa duas coisas que estavam confundidas:
    (a) "nao achamos a construcao"  -> problema de busca
    (b) "a construcao nao existe"   -> problema de matematica
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_all
import haugland_2016 as HG


def toeplitz_R(N, R):
    idx = np.abs(np.subtract.outer(np.arange(N), np.arange(N)))
    return R[idx]


def R_ideal(N, m, k1, k2):
    """R_k = 1 - 2m/(1-k/N) na janela; fora, decai linearmente ate' -1."""
    R = np.zeros(N)
    R[0] = 1.0
    lo = 1 - 2 * m / (1 - 1 / N)          # valor no fim da janela
    for k in range(1, N):
        if k1 <= k <= k2:
            R[k] = 1 - 2 * m / (1 - k / N)
        elif k < k1:
            R[k] = 1 - (1 - lo) * k / max(k1, 1)
        else:
            # extrapola decaindo de forma convexa ate' -1 em k=N-1
            frac = (k - k2) / max(N - 1 - k2, 1)
            R[k] = lo + (-1 - lo) * frac
    return np.clip(R, -1.0, 1.0)


def R_medida(h):
    """Autocorrelacao medida de s = 2h-1 (normalizada, vies corrigido)."""
    s = 2.0 * np.asarray(h, dtype=float) - 1.0
    N = len(s)
    s = s - s.mean()
    var = float(np.dot(s, s)) / N
    if var < 1e-14:
        return np.ones(N) * 0.0
    R = np.zeros(N)
    R[0] = 1.0
    for k in range(1, N):
        R[k] = float(np.dot(s[:N - k], s[k:])) / (N - k) / var
    return R


def min_eig(A):
    return float(np.linalg.eigvalsh(A).min())


def main():
    print("=" * 100)
    print("C5 -- O PATAMAR DE LAGS E' REALIZAVEL? (teste de Toeplitz/PSD)")
    print("=" * 100)
    N = 51

    # ---- calibracao: Toeplitz da Haugland tem de ser PSD (ele existe)
    hg = np.array([float(x) for x in HG.h_values])
    Rh = R_medida(hg)
    print("  [0] CALIBRACAO: Haugland existe, logo seu Toeplitz tem de ser PSD")
    print(f"      R_k medido (k=1..8): {[round(float(Rh[k]),5) for k in range(1,9)]}")
    print(f"      min autovalor Toeplitz(Haugland) = {min_eig(toeplitz_R(N, Rh)):.3e}")
    print()

    # ---- o patamar de Haugland: O_k = m em k=2..21
    o, ks = O_all(hg)
    m_haug = float(o.max())
    print(f"  [1] Haugland: m = {m_haug:.9f}, plato k=2..21")
    print(f"      R*_k exigido pelo patamar (k=2,5,10,21):")
    for k in (2, 5, 10, 21):
        r_est = 1 - 2 * m_haug / (1 - k / N)
        print(f"        k={k:>2}: R_medido={Rh[k]:+.6f}  R*exigido={r_est:+.6f}  "
              f"diff={Rh[k]-r_est:+.2e}")
    print()

    # ---- varredura: para que (m, W) o Toeplitz e' PSD?
    print("  [2] VARREDURA: menor autovalor do Toeplitz ideal, por m e largura W")
    print(f"      (k1=1 fixo, k2=W)      {'':>10} W=5      W=10     W=15     W=20     W=25")
    for m in (0.380855628, 0.380926853, 0.3850, 0.3900, 0.3924, 0.4000):
        linha = []
        for W in (5, 10, 15, 20, 25):
            R = R_ideal(N, m, 1, W)
            linha.append(min_eig(toeplitz_R(N, R)))
        s = "  ".join(f"{v:>9.2e}" for v in linha)
        print(f"      m={m:.9f}  {s}")
    print()

    # ---- o valor critico: maior m para o qual o Toeplitz e' PSD com W=20
    print("  [3] MAIOR m com Toeplitz PSD (W=20, k1=1): o limite do patamar")
    lo_m, hi_m = 0.20, 0.60
    for _ in range(60):
        mid = 0.5 * (lo_m + hi_m)
        R = R_ideal(N, mid, 1, 20)
        if min_eig(toeplitz_R(N, R)) >= -1e-12:
            hi_m = mid
        else:
            lo_m = mid
    print(f"      m_critico (W=20) = {hi_m:.9f}")
    print(f"      recorde          = 0.380855628")
    print(f"      Haugland         = 0.380926853")
    print(f"      => o patamar ate' W=20 admite m >= {hi_m:.6f}")
    print()

    # ---- conclusao operacional
    print("=" * 100)
    print("LEITURA")
    print("=" * 100)
    print("  Se m_critico <= 0.380856, o patamar NAO e' o mecanismo do recorde:")
    print("  seria coincidencia numerica. Se m_critico >> 0.380856, o patamar e'")
    print("  folgado e o que falha e' so' a construcao (restricao -1<=s<=1).")

    os.makedirs("results", exist_ok=True)
    json.dump({"m_haugland": m_haug, "R_haugland": [float(x) for x in Rh],
               "m_critico_W20": float(hi_m),
               "min_eig_haugland": min_eig(toeplitz_R(N, Rh))},
              open("results/overlap_toeplitz.json", "w"), indent=1)
    print("\n  gravado: results/overlap_toeplitz.json")


if __name__ == "__main__":
    main()
