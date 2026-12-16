"""C5 -- SDP v3: o limite do mecanismo de plato (formulacao correta).

DERIVACAO VERIFICADA (a que passou na calibracao)
-------------------------------------------------
O_k = (2/N) sum_{i<N-k} h_i (1-h_{i+k}),  h=(1+s)/2, s balanceado
    = (1/(2N)) [ (N-k) - S_k ],       S_k := sum_{i<N-k} s_i s_{i+k}
    = ((N-k) - S_k)/(2N) = (1-k/N)(1 - S_k/(N-k))/2   -> R_k = S_k/(N-k)
(confere com Haugland: S_2/(49)=0.207051=1-2m/(1-2/51))

PLATO  O_k = m (k em W):
    (N-k) - S_k = 2mN   <=>   S_k + k = N(1-2m) =: C   (constante)
Haugland N=51: C=12.145461 exato em k=2..18; m=(N-C)/(2N)=0.380926853.

SDP (relaxacao)
    vars: S_0,...,S_{N-1}  (autocovariancia),  C
    max  C
    s.a. Toeplitz(S) >> 0                 (G = X^T X)
         S_k + k == C            k em W   (plato igualado)
         S_k + k >= C            k fora   (nada acima do plato)
         S_0 <= N                         (|s_i|<=1 => sum s^2 <= N)
         |S_k| <= S_0                    (Cauchy-Schwarz no Gram)
    m_SDP = (N - C_max)/(2N)

Leitura: e' uma RELAXACAO (esquece |s_i|<=1 por coordenada, so' mantem a media
S_0<=N). Logo m_SDP <= m_verdadeiro: se m_SDP > recorde, e' certificado (nenhuma
sequencia real com plato alcanca o recorde); se m_SDP < recorde, nao prova nada.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import cvxpy as cp
from overlap_restricoes import O_all
import haugland_2016 as HG


def toeplitz(S):
    N = len(S)
    return np.array([[S[abs(i - j)] for j in range(N)] for i in range(N)])


def S_from_s(s):
    N = len(s)
    return np.array([float(np.dot(s[:N - k], s[k:])) for k in range(N)])


def sdp3(N, W, solver=cp.CLARABEL):
    S = cp.Variable(N)
    C = cp.Variable()
    cons = [S[0] >= 0, S[0] <= N, C >= 0, C <= N]
    for k in range(1, N):
        cons.append(S[k] <= S[0])
        cons.append(S[k] >= -S[0])
    for k in W:
        cons.append(S[k] + k == C)
    for k in range(1, N):
        if k not in W:
            cons.append(S[k] + k >= C)
    cons.append(S[0] >= C)   # k=0: O_0 <= m
    # MASSA: (sum_i s_i)^2 = 0  <=>  S_0 + 2 sum_{k>=1} S_k = 0  (linear em S!)
    # sem isso s=1 (constante) e' viavel e da' C=N, m=0 (SDP trivial).
    cons.append(S[0] + 2.0 * cp.sum(S[1:]) == 0)
    M = cp.Variable((N, N), symmetric=True)
    for i in range(N):
        for j in range(i, N):
            cons.append(M[i, j] == S[abs(i - j)])
    cons.append(M >> 0)
    prob = cp.Problem(cp.Maximize(C), cons)
    try:
        prob.solve(solver=solver)
    except Exception:
        try:
            prob.solve(solver=cp.SCS, eps=1e-9)
        except Exception as e:
            return None, None, str(e)
    if C.value is None:
        return None, None, prob.status
    return float(C.value), S.value, prob.status


def main():
    print("=" * 100)
    print("C5 -- SDP v3: limite do mecanismo de plato (Toeplitz(S) PSD)")
    print("=" * 100)
    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    s = 2 * hg - 1
    S = S_from_s(s)
    W = list(range(2, 19))
    m_h = float(O_all(hg)[0].max())
    C_h = N * (1 - 2 * m_h)
    print("  [0] CALIBRACAO")
    print(f"      C_Haugland=N(1-2m) = {C_h:.9f}")
    print(f"      max|S_k+k-C| janela = {max(abs(S[k]+k-C_h) for k in W):.2e}")
    ev = np.linalg.eigvalsh(toeplitz(S))
    print(f"      Toeplitz(S) PSD? min_eig={ev[0]:+.6f}")
    C_sdp, Sv, st = sdp3(N, W)
    if C_sdp is None:
        print(f"      SDP FALHOU: {st}")
        return
    m_sdp = (N - C_sdp) / (2 * N)
    print(f"      SDP: C_max={C_sdp:.9f}  m_SDP={m_sdp:.9f}  status={st}")
    print(f"      Haugland={m_h:.9f}  delta={m_sdp-m_h:+.3e}  "
          f"{'OK (nao supera a construcao)' if m_sdp <= m_h+1e-5 else 'VIOLADO -> BUG'}")
    print(f"      vs recorde 0.380855628: {m_sdp-0.380855628:+.3e}")
    print()

    print("  [1] ESCALA EM N (W = 2..round(N/3))")
    print(f"      {'N':>5} {'Wmax':>5} {'C_max':>12} {'m_SDP':>13} {'m-0.380856':>13} {'status':>12}")
    escala = []
    for N in (21, 31, 41, 51, 61, 81, 101, 151, 201):
        Wm = max(3, int(round(N / 3)))
        W = list(range(2, Wm + 1))
        Cm, Sv, stt = sdp3(N, W)
        if Cm is None:
            print(f"      {N:>5} {Wm:>5} FALHOU {stt}")
            continue
        ms = (N - Cm) / (2 * N)
        escala.append({"N": N, "Wmax": Wm, "C": Cm, "m": ms})
        print(f"      {N:>5} {Wm:>5} {Cm:>12.6f} {ms:>13.9f} {ms-0.380855628:>+13.3e} {stt:>12}")
    print()

    if len(escala) >= 3:
        ns = np.array([e["N"] for e in escala], float)
        ms = np.array([e["m"] for e in escala])
        for nome, feats in [("a+b/N", np.vstack([np.ones_like(ns), 1/ns]).T),
                            ("a+b/N^2", np.vstack([np.ones_like(ns), 1/ns**2]).T)]:
            coef, *_ = np.linalg.lstsq(feats, ms, rcond=None)
            res = np.abs(ms - feats @ coef).max()
            print(f"  [2] AJUSTE {nome:<8}: a={coef[0]:.9f} b={coef[1]:+.4f} residuo={res:.2e}")
        print(f"      Haugland(N=51)={m_h:.9f}  recorde=0.380855628")

    os.makedirs("results", exist_ok=True)
    json.dump({"m_haugland": m_h, "C_haugland": C_h,
               "C_sdp_N51": C_sdp, "m_sdp_N51": m_sdp, "escala": escala},
              open("results/overlap_sdp3.json", "w"), indent=1)
    print("\n  gravado: results/overlap_sdp3.json")


if __name__ == "__main__":
    main()
