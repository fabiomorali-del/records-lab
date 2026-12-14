"""C5 -- otimizador MINIMAX DIRIGIDO (L144): a proposta vem do lag ativo.

POR QUE ESTE ARQUIVO
--------------------
O recozimento com pares aleatorios (overlap_haugland.py) chegou a 0.38619 em
n=51 contra 0.38093 de Haugland: gap de 1.4%, descendo ainda. Diagnostico
(L143): nao e' classe, e' convergencia. E (L144): max_k O_k e' minimax, so' um
lag governa, e proposta aleatoria quase nunca o toca.

AQUI: identifica k* = argmax O_k e move w para reduzir O_{k*} diretamente,
depois checa que nenhum outro lag virou o novo maximo.

O PROBLEMA LOCAL
----------------
  O_k = (2/(N D^2)) * T_k,   T_k = sum_{i=0}^{N-1-k} w_i (D - w_{i+k})
Reduzir T_{k*} significa: para pares (i, i+k*) com w_i alto, reduzir w_i
(aumenta a folga) ou aumentar w_{i+k*} (idem). Mas reduzir w_i em d e' reduzir
a contribuicao em d*(D - w_{i+k*}), e AUMENTAR w_{i+k*} em e reduz T em
w_i * e. Ambos com restricao sum w = N D/2 -- entao cada movimento precisa de
compensacao em outro indice, e a compensacao pode piorar OUTRO lag.

ESCOLHA GREEDY: para o lag ativo k*, calcular a derivada discreta de T_{k*}
para mover d de w_j para w_l, escolher o melhor par (j,l) que reduza T_{k*},
aplicar com passo grande, e recomputar. Aceitar se o maximo global nao subiu.

E' descida por coordenada NO LAG ATIVO -- o gradiente que faltava.
"""

import json
import os
import random
import sys
import time
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS


def todos_T(w, D, N):
    """T_k para k = -(N-1)..N-1. O(N^2)."""
    T = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            s = 0
            for i in range(N - k):
                s += w[i] * (D - w[i + k])
        else:
            m = -k
            s = 0
            for j in range(N - m):
                s += w[j + m] * (D - w[j])
        T[k] = s
    return T


def bound_de_T(T, N, D):
    return F(2 * max(T.values()), N * D * D), max(T, key=lambda k: T[k])


def delta_T_k(w, D, N, k, i, d):
    """Variacao de T_k quando w_i muda em d (sem mexer em mais nada)."""
    velho = 0
    if k >= 0:
        if i < N - k:
            velho += w[i] * (D - w[i + k])
        if i - k >= 0:
            velho += w[i - k] * (D - w[i])
    else:
        m = -k
        if i >= m:
            velho += w[i] * (D - w[i - m])
        if i + m < N:
            velho += w[i + m] * (D - w[i])
    # novo
    w[i] += d
    novo = 0
    if k >= 0:
        if i < N - k:
            novo += w[i] * (D - w[i + k])
        if i - k >= 0:
            novo += w[i - k] * (D - w[i])
    else:
        m = -k
        if i >= m:
            novo += w[i] * (D - w[i - m])
        if i + m < N:
            novo += w[i + m] * (D - w[i])
    w[i] -= d
    return novo - velho


def passo_dirigido(w, D, N, T, rng, max_passo):
    """Escolhe (i,j,d) que reduz T_{k*} e aceita se o maximo global nao sobe."""
    kstar = max(T, key=lambda k: T[k])
    ordem = sorted(range(N), key=lambda i: -w[i])
    melhor = None
    # candidatos: mover de i (alto) para j (baixo), nos indices que tocam k*
    cands = []
    # BUG REGISTRADO (L146): com kstar=0 o candidato era (i, i) -- mover de um
    # indice para ele mesmo e' NO-OP. 24.366 rondas sem efeito, w intocado.
    # k=0 e' degenerado (O_0 = int h(1-h), que independe do arranjo) e nao
    # fornece direcao. Se o lag ativo for 0, ataca o SEGUNDO maior lag.
    if kstar == 0:
        restantes = sorted(T, key=lambda k: -T[k])
        kstar = restantes[1] if len(restantes) > 1 else 0
    if kstar > 0:
        for i in range(N):
            if i + kstar < N:
                cands.append((i, i + kstar))
    elif kstar < 0:
        m = -kstar
        for j in range(N - m):
            cands.append((j + m, j))
    else:
        # k=0 com N=2: sem direcao util
        return T, None
    rng.shuffle(cands)
    for (i, j) in cands[: max(1, len(cands) // 2)]:
        if w[i] <= 0:
            continue
        dmax = min(max_passo, w[i], D - w[j])
        if dmax <= 0:
            continue
        # delta em T_kstar ao mover d de i para j:
        # w_i -= d  e  w_j += d
        ganho = -(delta_T_k(w, D, N, kstar, i, -dmax)
                  + delta_T_k(w, D, N, kstar, j, +dmax))
        if ganho <= 0:
            continue
        w[i] -= dmax
        w[j] += dmax
        T2 = todos_T(w, D, N)
        novo_max = max(T2.values())
        if novo_max <= max(T.values()):
            T = T2
            if melhor is None or ganho > melhor[0]:
                melhor = (ganho, i, j, dmax)
            continue
        # reverter
        w[i] += dmax
        w[j] -= dmax
        # tenta passo menor
        for frac in (2, 4, 8):
            d = max(1, dmax // frac)
            w[i] -= d
            w[j] += d
            T2 = todos_T(w, D, N)
            if max(T2.values()) <= max(T.values()):
                T = T2
                melhor = (ganho // frac, i, j, d)
                break
            w[i] += d
            w[j] -= d
    return T, melhor


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    D = int(sys.argv[3]) if len(sys.argv) > 3 else 100000

    print("=" * 78)
    print(f"C5 -- MINIMAX DIRIGIDO (L144) em n={n}, D={D}")
    print("=" * 78)
    print(f"  alvo: Haugland 2016 n=51 -> 0.380926853433")
    print(f"  inicio: h=1/2 -> 0.5")
    print()

    rng = random.Random(0)
    w = [D // 2] * n
    ajuste = n * D // 2 - sum(w)
    w[0] += ajuste
    T = todos_T(w, D, n)
    b, k = bound_de_T(T, n, D)
    print(f"  [inicio] bound={float(b):.12f} lag={k}")

    t0 = time.time()
    melhor_w, melhor_T = list(w), dict(T)
    ronda = 0
    max_passo_inicial = D // 4
    while time.time() - t0 < seg:
        ronda += 1
        max_passo = max(1, max_passo_inicial // (1 + ronda // 20))
        T, mov = passo_dirigido(w, D, n, T, rng, max_passo)
        if mov is None:
            if max_passo <= 1:
                break
            continue
        b_atual, k_atual = bound_de_T(T, n, D)
        b_melhor, _ = bound_de_T(melhor_T, n, D)
        if b_atual < b_melhor:
            melhor_w, melhor_T = list(w), dict(T)
            print(f"      {float(b_atual):.12f} lag={k_atual} "
                  f"em t+{time.time()-t0:.0f}s (ronda {ronda})", flush=True)

    bv, kv, okv, motv = OS.verifica(melhor_w, D)
    print()
    print("=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print(f"  bound (da busca)   : {float(b):.12f}")
    print(f"  melhor bound       : {float(bv):.12f}")
    print(f"  verificado (arbitro): {okv} ({motv})")
    print(f"  lag dominante      : {kv}")
    print(f"  rondas             : {ronda:,}  tempo: {time.time()-t0:.0f}s")
    ref = 0.3809268534330870
    print()
    print(f"  Haugland 2016      : {ref:.12f}")
    print(f"  diferenca          : {float(bv)-ref:+.6e}")
    if float(bv) <= ref:
        print("  >>> IGUALOU/SUPEROU. Verificar de forma independente antes de")
        print("      qualquer afirmacao (e comparar com 0.3808548994 de 2026,")
        print("      que e' o recorde real: superar HAUGLAND nao e' recorde).")
    else:
        print(f"  gap restante: {float(bv)-ref:+.2e}")

    os.makedirs("results", exist_ok=True)
    json.dump({"n": n, "D": D, "bound": str(bv), "bound_float": float(bv),
               "verificado": bool(okv), "lag": kv,
               "referencia_haugland": ref,
               "referencia_2026": 0.38085489942873515833,
               "delta_haugland": float(bv) - ref,
               "delta_2026": float(bv) - 0.38085489942873515833,
               "rondas": ronda, "w": melhor_w},
              open(f"results/overlap_dirigido_n{n}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_dirigido_n{n}.json")


if __name__ == "__main__":
    main()
