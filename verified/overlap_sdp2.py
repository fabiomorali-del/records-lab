"""C5 -- SDP v2: o limite do mecanismo de plato, agora nao-trivial.

O BUG DO v1 (corrigido aqui)
----------------------------
v1 usou C = S_0 e m = (N - C)/(2N), o que esta' errado em dois lugares.
Derivacao correta (L210, com S_k = sum_{i<N-k} s_i s_{i+k}):
    O_k = (1 - k/N)(1 - R_k)/2 = m
    <=> (N-k) R_k = (N-k) - 2 m N
    <=> S_k = (N-k) - 2 m N  = (N-2mN) - k
    <=> S_k + k = N(1-2m) =: C_const        (A CONSTANTE)
e S_0 = sum s_i^2 e' LIVRE (nao vale N), com
    m = (S_0 - C_const) / (2N)              (relacao correta)
Numeros em Haugland: S_0=28.5775221262, C_const=-10.2770168798,
S_k+k = 12.145461 EXATO em k=2..18, e (S_0-C)/(2N) = 0.380926853. Confere.

V1 tambem deixou G completamente livre com apenas G PSD: ai C=N e' sempre
viavel (G = C * ones e' PSD) e o SDP devolve C_max=N, m=0 em todo N. Trivial.

V2: fixa a PRIMEIRA LINHA da matriz de Gram (G_0k = S_k), que e' o que liga a
sequencia a autocovariancia. Enquanto a primeira linha e' fixa em G_0k, o resto
da matriz tem de satisfazer G PSD -- e' a relaxacao do "G = X^T X".

FORMULACAO
    variaveis: G (N x N, PSD), C, S0
    min  (S0 - C) / (2N)
    s.a. G_00 = S0
         G_0k + k = C         para k em W   (o plato, igualdade)
         G_0k + k >= C        para k fora   (nada acima do plato)
         G PSD
    Leitura: m_SDP e' o melhor m alcancavel por QUALQUER matriz de Gram PSD
    com esse plato. Se m_SDP <= recorde, a relaxacao esquece a estrutura de
    deslocamento (G != X^T X em geral) e nao prova nada. Se m_SDP > recorde,
    e' certificado de que o plato nao alcanca o recorde.

CALIBRACAO: Haugland e' viavel (G = Toeplitz(S) e' PSD), logo m_SDP <= m_Haug.
Se o SDP devolver algo > 0.380926853, ha' bug.

ATENCAO a restricao de sinal: 0<=h<=1 <=> -1<=s<=1. O SDP nao a impoe (nao e'
convexo em s). Portanto m_SDP e' um limite INFERIOR relaxado, e deve ser
reportado como tal -- nao como limite do problema original.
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


def S_from_s(s):
    N = len(s)
    return np.array([float(np.dot(s[:N - k], s[k:])) for k in range(N)])


def sdp2(N, W, verbose=False):
    G = cp.Variable((N, N), symmetric=True)
    C = cp.Variable()
    S0 = cp.Variable()
    cons = [G >> 0, G[0, 0] == S0, S0 >= 0, S0 <= N]
    for k in W:
        cons.append(G[0, k] + k == C)
    for k in range(1, N):
        if k not in list(W):
            cons.append(G[0, k] + k >= C)
    cons.append(C >= -3 * N)
    prob = cp.Problem(cp.Minimize((S0 - C) / (2.0 * N)), cons)
    for sol in (cp.CLARABEL, cp.SCS):
        try:
            prob.solve(solver=sol, verbose=verbose)
            if C.value is not None:
                return float((S0.value - C.value) / (2 * N)), float(S0.value), float(C.value), prob.status
        except Exception:
            continue
    return None, None, None, "fail"


def main():
    print("=" * 100)
    print("C5 -- SDP v2: limite do mecanismo de plato (primeira linha da Gram fixa)")
    print("=" * 100)

    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    s = 2 * hg - 1
    S = S_from_s(s)
    W = list(range(2, 19))
    m_h = float(O_all(hg)[0].max())
    C_h = S[0] - 2 * m_h * N
    print("  [0] CALIBRACAO")
    print(f"      S_0={S[0]:.10f}  C_const={C_h:.10f}  m=0.380926853")
    print(f"      max|S_k+k-C| na janela = {max(abs(S[k]+k-C_h) for k in W):.2e}")
    m_sdp, S0v, Cv, st = sdp2(N, W)
    print(f"      SDP: m={m_sdp:.9f}  S0={S0v:.6f}  C={Cv:.6f}  status={st}"
          if m_sdp is not None else f"      SDP FALHOU ({st})")
    if m_sdp is not None:
        ok = m_sdp <= m_h + 1e-6
        print(f"      Haugland={m_h:.9f}  delta={m_sdp-m_h:+.3e}  "
              f"{'OK' if ok else 'VIOLADO -> BUG'}")
    print()

    print("  [1] ESCALA EM N (W = 2..round(N/3))")
    print(f"      {'N':>5} {'Wmax':>5} {'m_SDP':>12} {'m_SDP-0.380856':>16} {'S0':>10} {'status':>10}")
    escala = []
    for N in (21, 31, 41, 51, 61, 81, 101, 151, 201):
        Wm = max(3, int(round(N / 3)))
        W = list(range(2, Wm + 1))
        r = sdp2(N, W)
        if r[0] is None:
            print(f"      {N:>5} {Wm:>5} FALHOU {r[3]}")
            continue
        ms, S0v, Cv, st = r
        escala.append({"N": N, "Wmax": Wm, "m": ms, "S0": S0v, "C": Cv})
        print(f"      {N:>5} {Wm:>5} {ms:>12.9f} {ms-0.380855628:>+16.3e} "
              f"{S0v:>10.4f} {st:>10}")
    print()

    if len(escala) >= 3:
        ns = np.array([e["N"] for e in escala], float)
        ms = np.array([e["m"] for e in escala])
        A = np.vstack([np.ones_like(ns), 1.0 / ns]).T
        coef, *_ = np.linalg.lstsq(A, ms, rcond=None)
        print("  [2] AJUSTE m(N) = a + b/N")
        print(f"      a = {coef[0]:.9f}  b = {coef[1]:+.6f}  "
              f"residuo={np.abs(ms-A@coef).max():.2e}")
        print(f"      limite N->inf: {coef[0]:.9f}   recorde=0.380855628")
        print()
        print("      Se a > 0.380856: o plato NAO alcanca o recorde, nem no limite.")
        print("      Se a <= 0.380856: o plato alcanca, e falta so' a construcao.")

    os.makedirs("results", exist_ok=True)
    json.dump({"m_haugland": m_h, "m_sdp_N51": m_sdp,
               "escala": escala}, open("results/overlap_sdp2.json", "w"), indent=1)
    print("\n  gravado: results/overlap_sdp2.json")


if __name__ == "__main__":
    main()
