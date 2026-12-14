"""C5 -- TECNICA EXOTICA: SMOOTH-MAX (log-sum-exp) sobre um total CONSERVADO.

MOTIVO (derivado e medido nesta sessao)
---------------------------------------
1. LEI DE CONSERVACAO (exata, verificada em N=4,8,16,51 e Haugland):
       sum_{k=-(N-1)}^{N-1} O_k = N/2
   Consequencia imediata: max_k O_k >= N/(4N-2) -> 1/4 (o limite trivial de
   Erdos, redescoberto numa linha). Reduzir um lag OBRIGA a aumentar outros.

2. O OTIMO E' UM PLATO, nao um pico. Em Haugland (n=51) os lags k=2..21 ficam
   em 0.380927 dentro de 1e-6 -- 19 quase-ativos, 2 exatamente no maximo.
   O total fixo N/2 e' water-filling: o otimo achata a distribuicao.

3. Por isso o meu overlap_dirigido.py falhou (L147): perseguir o argmax de um
   minimax com 19 constraints empatadas nao fornece direcao -- ele travou em
   0.449 contra 0.386 do recozimento aleatorio.

A TECNICA
---------
Substituir max_k O_k por um suave:
       L_lambda(w) = (1/lambda) * log( sum_k exp(lambda * O_k) )
L_lambda <= max O_k <= L_lambda + log(2N-1)/lambda, entao minimizar L_lambda e'
minimizar o max a menos de log(#lags)/lambda. Vantagem: o GRADIENTE e'
    dL/dw_j = sum_k softmax_k(lambda) * dO_k/dw_j
e as softmax repartem o peso entre TODOS os lags quase-ativos -- exatamente o
que falta no argmax. O platô deixa de ser um obstaculo e passa a ser sinal.

Derivadas exatas (inteiros dobrados para float so' na busca; o veredito e'
sempre o verificador racional exato):
    k >= 0:  T_k = sum_{i<N-k} w_i (D - w_{i+k})
             dT_k/dw_j = (D - w_{j+k}) [j <= N-1-k]  -  w_{j-k} [j >= k]
    k = -m:  T_k = sum_{p=m}^{N-1} w_p (D - w_{p-m})
             dT_k/dw_j = (D - w_{j-m}) [j >= m]  -  w_{j+m} [j+m < N]
    O_k = 2 T_k / (N D^2)

Loop: passo de gradiente -> repara sum(w)=N*D/2 -> clip [0,D] -> verifica
exato em inteiros a cada bloco. Rejeicao automatica de qualquer w nao verificado.
"""

import json
import os
import sys
import time
from fractions import Fraction as F

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
import overlap_lift as OL


def lag_matrix(N):
    """Para cada k (2N-1), indices de pesos para dO_k/dw como dois vetores.

    Retorna lista de (k, idx_mais, idx_menos): dT_k/dw[idx_mais[i]] += D-w[idx_mais[i]+k]
    e dT_k/dw[idx_menos[i]] -= w[idx_menos[i]-k]. Implementado direto.
    """
    return range(-(N - 1), N)


def todos_O(w, D):
    """O_k float para todos os 2N-1 lags. w float."""
    N = w.size
    A = np.correlate(w, w, "full")            # int64 seguro aqui: w<=1e6, N<=4096
    cs = np.concatenate(([0.0], np.cumsum(w)))
    O = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            O[k] = 2.0 * (D * cs[N - k] - A[N - 1 + k]) / (N * D * D)
        else:
            m = -k
            O[k] = 2.0 * (D * (cs[N] - cs[m]) - A[N - 1 + m]) / (N * D * D)
    return O


def gradLSE(w, D, lam):
    """Gradiente de L_lambda e valor. O(N^2) em numpy."""
    N = w.size
    O = todos_O(w, D)
    ks = list(O)
    vals = np.array([O[k] for k in ks])
    mx = vals.max()
    ex = np.exp(lam * (vals - mx))
    Z = ex.sum()
    L = mx + np.log(Z) / lam
    p = ex / Z                                  # softmax sobre os lags
    g = np.zeros(N)
    escala = 2.0 / (N * D * D)
    for kk, k in enumerate(ks):
        if p[kk] < 1e-12:
            continue
        pk = p[kk] * escala
        if k >= 0:
            # dT/dw_j = (D - w_{j+k}) para j <= N-1-k ; -w_{j-k} para j >= k
            m = N - k
            if m > 0:
                g[:m] += pk * (D - w[k:N])
            if k > 0 and N - k > 0:
                g[k:] -= pk * w[0:N - k]
        else:
            m = -k
            if N - m > 0:
                g[m:] += pk * (D - w[0:N - m])
            if N - m > 0:
                g[0:N - m] -= pk * w[m:N]
    return L, g


def repara_float(w, N, D):
    """Projeta em sum=N*D/2 e [0,D] (projecao simples com deslocamento)."""
    alvo = N * D / 2.0
    w = np.clip(w, 0.0, D)
    for _ in range(40):
        dif = alvo - w.sum()
        if abs(dif) < 1e-6:
            break
        livre = ((w > 1e-9) & (w < D - 1e-9))
        if not livre.any():
            break
        w[livre] += dif / livre.sum()
        w = np.clip(w, 0.0, D)
    return w


def para_inteiro(w, N, D):
    """Converte para inteiros validos, distribuindo o residuo."""
    return OL.repara([int(round(x)) for x in w], N, D)


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 102
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 200
    lam = float(sys.argv[4]) if len(sys.argv) > 4 else 4000.0

    import haugland_2016 as HG
    h = [float(x) for x in HG.h_values]
    base = OL.repara([int(round(x * D)) for x in h], 51, D)
    w = np.array(base, dtype=np.float64)
    while w.size < N:
        w = np.repeat(w, 2)                     # lift exato (ponto fixo, L152)
    w = repara_float(w, N, D)
    wi = para_inteiro(w, N, D)
    b0, k0 = OS.verifica(wi, D)[:2]
    print("=" * 84)
    print(f"C5 -- SMOOTH-MAX (LSE) lambda={lam:g}  N={N}  D={D}  {seg:.0f}s")
    print("=" * 84)
    print(f"  inicio (Haugland elevado): {float(b0):.12f} lag={k0}")
    print(f"  alvo publicado: 0.380855634696143889 (37.632 celulas)")
    print(f"  lei de conservacao: sum_k O_k = N/2 = {N/2:.6f} (max >= {N/(4*N-2):.6f})")
    print()

    melhor_w, melhor_b = list(wi), b0
    t0 = time.time()
    passo = 0
    eta = 1.0            # passo RELATIVO: o deslocamento e' eta*D/|g|*g
    desloc = D * 0.02    # maxima mudanca (em unidades de w) por passo
    melhor_L = None
    while time.time() - t0 < seg:
        passo += 1
        L, g = gradLSE(w, D, lam)
        gn = np.linalg.norm(g)
        if gn > 0:
            # BUG REGISTRADO (L153): antes era eta*(D*0.02)*(D*0.05)/|g| -> passo
            # de ~1e9 em D=1e6, w virava lixo em 1 passo e repara_float nao
            # conseguia projetar (todos clipados), travando o reparo inteiro.
            w = w - (eta * desloc) * g / gn
        w = repara_float(w, N, D)
        if melhor_L is None or L < melhor_L:
            melhor_L = L
        if passo % 25 == 0:
            wi = para_inteiro(w, N, D)
            if wi is None:
                continue
            b, k, ok, mot = OS.verifica(wi, D)
            if not ok:
                continue                        # rejeicao automatica
            if b < melhor_b:
                melhor_b, melhor_w = b, list(wi)
                print(f"      {float(b):.12f} lag={k} em t+{time.time()-t0:.0f}s "
                      f"(passo {passo}, L={L:.8f})", flush=True)
        # esfriamento
        if passo % 200 == 0:
            eta *= 0.7
            lam *= 1.5
    wi = para_inteiro(w, N, D)
    b, k, ok, mot = OS.verifica(wi, D) if wi else (None, None, False, "reparo")
    if ok and b < melhor_b:
        melhor_b, melhor_w = b, list(wi)

    print()
    print("=" * 84)
    print("RESULTADO")
    print("=" * 84)
    bv, kv, okv, motv = OS.verifica(melhor_w, D)
    print(f"  bound inicial (lift) : {float(b0):.12f}")
    print(f"  bound final          : {float(bv):.12f}   lag={kv}")
    print(f"  verificado           : {okv} ({motv})")
    print(f"  melhora              : {float(b0)-float(bv):+.3e}")
    print(f"  passos               : {passo:,}  tempo {time.time()-t0:.0f}s")
    ref = 0.380855634696
    print(f"  recorde 2026         : {ref:.12f}")
    print(f"  gap vs recorde       : {float(bv)-ref:+.6f}")
    if float(bv) < float(b0):
        print("  >>> A TECNICA MOVE o bound a partir de um otimo conhecido. E'")
        print("      ganho em cima de Haugland elevado -- registrar como melhora")
        print("      de metodo, nao como recorde.")
    else:
        print("  >>> nao moveu. Registro negativo com custo (L117): o otimo de")
        print("      Haugland elevado e' estavel sob smooth-max nesse lambda.")

    os.makedirs("results", exist_ok=True)
    json.dump({"N": N, "D": D, "lam": lam, "inicial": float(b0),
               "final": float(bv), "verificado": bool(okv), "lag": kv,
               "passos": passo, "w": melhor_w},
              open(f"results/overlap_lse_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_lse_n{N}.json")


if __name__ == "__main__":
    main()
