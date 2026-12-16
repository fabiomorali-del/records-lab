"""C5 -- RELAXACAO SDP: certificado de limite para o mecanismo de plato.

A IDEIA (do L210 + L211)
------------------------
L210: no plato, S_k + k = C  (C constante), com S_k = sum_{i<N-k} s_i s_{i+k}.
      e m = (N - C)/(2N).
L211: a matriz de Gram dos deslocamentos e' G_ij = S_|i-j|, e G = X^T X e' PSD.
      (Toeplitz de S, NAO de R.)

Logo, com G a matriz de Gram (N x N), C escalar:
      G_ij = C - |i-j|        para |i-j| na janela W   (IGUALDADE, o plato)
      G_ij >= C - |i-j|       fora da janela           (o resto abaixo)
      G PSD
      maximizar C
e m_SDP = (N - C_max)/(2N).

DUAS LEITURAS DO RESULTADO (ambas uteis)
----------------------------------------
  m_SDP <= recorde  ->  a relaxacao e' FRACA: o SDP esquece que G tem de vir de
                        uma sequencia s com -1<=s<=1 e estrutura de deslocamento.
                        Nao prova nada sobre o problema original.
  m_SDP >  recorde  ->  CERTIFICADO: nenhuma matriz de Gram PSD tem plato tao
                        bom. Como toda construcao real gera uma Gram PSD, nenhuma
                        construcao com esse plato chega ao recorde. Isso seria
                        um limite PROVADO para o mecanismo de plato (o primeiro
                        limite desta linha que nao e' numerico).

CALIBRACAO OBRIGATORIA
  Haugland em N=51 tem G PSD (min_eig=+5.358) e C=12.145461.
  Logo C_max >= 12.145461 OBRIGATORIAMENTE. Se o SDP devolver menos, esta' errado.

ESCALA EM N
  Roda para N = 21..201 e devolve m_SDP(N). Comparar com o m de Haugland (N=51)
  e com o recorde responde a P4 da comissao: como o limite melhora com N.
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


def sdp_plato(N, W, C_ref=None, verbose=False):
    """max C  s.a.  G_ij = C-|i-j| em W,  G_ij >= C-|i-j| fora,  G PSD."""
    C = cp.Variable()
    G = cp.Variable((N, N), symmetric=True)
    D = np.abs(np.subtract.outer(np.arange(N), np.arange(N)))
    cons = [G >> 0]
    inW = np.isin(D, list(W))
    # igualdade na janela (inclui d=0 => G_ii = C)
    idx = np.where(inW)
    cons.append(G[idx] == C - D[idx])
    out = np.where(~inW)
    if len(out[0]):
        cons.append(G[out] >= C - D[out])
    # limite superior trivial: G_ii = C <= N (pois sum s^2 <= N)
    cons.append(C <= N)
    cons.append(C >= 0)
    prob = cp.Problem(cp.Maximize(C), cons)
    try:
        prob.solve(solver=cp.CLARABEL, verbose=verbose)
    except Exception:
        try:
            prob.solve(solver=cp.SCS, verbose=False, eps=1e-9)
        except Exception as e:
            return None, None, str(e)
    if C.value is None:
        return None, None, prob.status
    return float(C.value), G.value, prob.status


def main():
    print("=" * 100)
    print("C5 -- RELAXACAO SDP: limite para o mecanismo de plato")
    print("=" * 100)

    # ---- CALIBRACAO em N=51
    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    s = 2 * hg - 1
    S = S_from_s(s)
    W = list(range(2, 19))
    C_haug = float(S[0])
    m_haug = (N - C_haug) / (2 * N)
    G_haug = S[np.abs(np.subtract.outer(np.arange(N), np.arange(N)))]
    ev = np.linalg.eigvalsh(G_haug)
    print("  [0] CALIBRACAO com Haugland (N=51, W=2..18)")
    print(f"      C_Haugland = S_0 = {C_haug:.10f}")
    print(f"      m equivalente (N-C)/(2N) = {m_haug:.9f}  "
          f"(max O_k medido = {float(O_all(hg)[0].max()):.9f})")
    print(f"      G_Haugland PSD? min_eig = {ev[0]:+.6f}  "
          f"{'SIM' if ev[0] > -1e-9 else 'NAO'}")
    # confere a condicao na janela
    dif = [S[k] + k - C_haug for k in W]
    print(f"      max|S_k + k - C| na janela = {max(abs(d) for d in dif):.2e}")
    print(f"      => C_max do SDP tem de ser >= {C_haug:.6f}")
    print()

    C_max, G, st = sdp_plato(N, W)
    if C_max is None:
        print(f"  SDP FALHOU: {st}")
        return
    m_sdp = (N - C_max) / (2 * N)
    print(f"  [1] SDP em N=51: C_max = {C_max:.9f}  ->  m_SDP = {m_sdp:.9f}")
    print(f"      status: {st}")
    print(f"      vs Haugland C={C_haug:.6f}: {'OK (>=)' if C_max >= C_haug-1e-6 else 'VIOLADO -> BUG'}")
    print(f"      vs recorde 0.380855628: {m_sdp-0.380855628:+.3e}  "
          f"{'CERTIFICADO (acima)' if m_sdp > 0.380855628 else 'relaxacao FRACA (abaixo)'}")
    print()

    # ---- ESCALA EM N
    print("  [2] ESCALA EM N (mesma fracao de plato W/N ~ 1/3)")
    print(f"      {'N':>5} {'W':>9} {'C_max':>12} {'m_SDP':>12} {'m_SDP-1/2':>12} {'status':>12}")
    escala = []
    for N in (21, 31, 41, 51, 61, 81, 101, 151):
        Wm = max(2, int(round(N / 3)))
        W = list(range(2, Wm + 1))
        Cm, Gv, stt = sdp_plato(N, W)
        if Cm is None:
            print(f"      {N:>5} 2..{Wm:<6} {'FALHOU':>12} {stt:>12}")
            continue
        ms = (N - Cm) / (2 * N)
        escala.append({"N": N, "Wmax": Wm, "C": Cm, "m": ms})
        print(f"      {N:>5} 2..{Wm:<6} {Cm:>12.6f} {ms:>12.9f} {ms-0.5:>12.9f} {stt:>12}")
    print()

    # ---- tendencia
    if len(escala) >= 3:
        ns = np.array([e["N"] for e in escala], dtype=float)
        ms = np.array([e["m"] for e in escala])
        # ajuste m = a + b/N
        A = np.vstack([np.ones_like(ns), 1.0 / ns]).T
        coef, *_ = np.linalg.lstsq(A, ms, rcond=None)
        pred = A @ coef
        print(f"  [3] AJUSTE m(N) = a + b/N")
        print(f"      a = {coef[0]:.9f}   b = {coef[1]:+.6f}")
        print(f"      residuo max do ajuste = {np.abs(ms-pred).max():.2e}")
        print(f"      limite previsto em N->inf: {coef[0]:.9f}")
        print(f"      Haugland N=51 = 0.380926853 | recorde = 0.380855628")
        print()
        print("      Leitura: se a convergir para <= 0.380856, o mecanismo de plato")
        print("      alcanca o recorde no limite e o problema e' so' de escala em N.")
        print("      Se a ficar ACIMA, o plato nao e' o mecanismo do recorde.")

    os.makedirs("results", exist_ok=True)
    json.dump({"C_haugland": C_haug, "m_haugland": m_haug,
               "C_max_N51": C_max, "m_sdp_N51": m_sdp,
               "escala": escala},
              open("results/overlap_sdp.json", "w"), indent=1)
    print("\n  gravado: results/overlap_sdp.json")


if __name__ == "__main__":
    main()
