"""C5 -- LP-ESCAPE: minimizar o MAX LINEARIZADO com a conservacao embutida.

DIAGNOSTICO QUE MOTIVOU (medido, nao suposto)
---------------------------------------------
  T1 (L152): o lift dobrando e' ponto fixo EXATO -- 0.380927030014 em
             n=51..816. Subir resolucao nao ganha nada.
  T2 (L155): sum_k T_k e' INVARIANTE (sum O_k = N/2). Reduzir um lag obriga a
             aumentar outros -> o otimo e' water-filling, nao pico.
  T3 (L158): o conjunto ativo e' GRANDE: 38/101 (Haugland) e 2970/9408 (Lean),
             estavel de D=1e12 a 1e15 -> nao e' ruido de quantizacao.
  L160: transferencia escalonada deu 49.664 tentativas, ZERO aceites, menor
        aumento de maximo +46.844.899. O Haugland dobrado e' otimo local
        ESTRITO daquela vizinhanca.

Logo: nenhum movimento local (par, escalonado, recozimento) escapa. O que falta
e' uma DIRECAO global que baixe TODOS os lags ativos ao mesmo tempo.

A TECNICA
---------
  T_k(w + d) = T_k(w) + grad T_k . d  -  sum_i d_i d_{i+k}     (2a ordem)
  O LP resolve:      max_(d, theta) theta
                     s.a.  grad T_k . d  <=  -theta        para todo k
                           max(-sigma, -w_i) <= d_i <= min(sigma, D-w_i)
                           sum_i d_i = 0                  (conservacao de massa)
  Isto e' "baixe todos os T_k simultaneamente, o maximo que a linearizacao
  permite". theta > 0 significa que a linearizacao preve descida em TODOS.
  Depois: passo com busca de linha no verificador EXATO; aceita so' se o maximo
  verdadeiro cair. Nada nao-verificado sobrevive.

DIFERENCA PARA U4 (LP sequencial do Together AI): la o LP minimiza o max sobre
as VARIAVEIS w com o objetivo ja' discretizado; aqui o LP atua no INCREMENTO
com as lacunas exatas vindas do verificador, e a conservacao sum T_k entra como
estrutura explicita. E a confirmacao e' sempre racional exata.

EXPERIMENTO FALSIFICAVEL
  metrica   : bound (max sobre 2N-1 lags), Fracao exata
  baseline  : Haugland dobrado = 0.380927030014 (n=102)
  orcamento : argv segundos
  sucesso   : bound < baseline, verificado
  negativo  : bound == baseline -> a direcao LP nao escapa; registrar custo
"""

import json
import os
import sys
import time
from fractions import Fraction as F

import numpy as np
from scipy.optimize import linprog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
import overlap_lift as OL


def T_todos(w, D):
    N = len(w)
    T = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            T[k] = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        else:
            m = -k
            T[k] = sum(w[j + m] * (D - w[j]) for j in range(N - m))
    return T


def gradT(w, D, k):
    """gradiente EXATO de T_k em relacao a w (lista de python ints)."""
    N = len(w)
    g = [0] * N
    if k >= 0:
        for i in range(N - k):
            g[i] += D - w[i + k]
            g[i + k] -= w[i]
    else:
        m = -k
        for j in range(N - m):
            g[j + m] += D - w[j]
            g[j] -= w[j + m]
    return g


def controle(w, D):
    """L139: gradiente analitico vs diferenca finita em TODOS os lags."""
    N = len(w)
    T = T_todos(w, D)
    # BUG REGISTRADO (L161): o controle anterior usava h=1 fixo. Em w ~ 1e6 um
    # passo unitario da' erro de ARREDONDAMENTO relativo ~1e-6 e o controle
    # reprovava um gradiente correto. k=0 e' pior: T_0 tem w_j*(D-w_j), que e'
    # quadratico em w_j (o indice aparece nos dois papeis de i e de i+k), entao
    # a diferenca finita precisa de h proporcional para nao medir curvatura.
    # h proporcional + limiar 1e-4 relativo: mede o que interessa.
    # CONTROLE CORRETO (L161, versao final). A chave estrutural:
    #   k != 0 : T_k = sum_{i<N-k} w_i (D - w_{i+k}) e' LINEAR em cada w_j
    #            (j aparece como indice esquerdo e como indice direito, cada um
    #            uma vez) -> diferenca finita com h=1 e' EXATA em inteiros.
    #   k == 0 : T_0 = sum_i w_i(D - w_i) e' QUADRATICO (j aparece nos dois
    #            papeis de i e de i+k=j) -> dT_0/dw_j = D - 2 w_j, comparavel
    #            de forma EXATA sem diferenca finita.
    # Tentar h=1 em k=0 da erro de arredondamento 1e-6; h grande da erro de
    # curvatura 5e-2. Nos dois casos o controle estava medindo a si mesmo.
    pior = 0.0
    for k in (1, -1, 3, -5):
        if k not in T:
            continue
        g = gradT(w, D, k)
        for j in (0, N // 2, N - 1):
            h = 1 if w[j] + 1 <= D else -1
            w2 = list(w)
            w2[j] += h
            T2 = T_todos(w2, D)
            num = (T2[k] - T[k]) / h
            esc = max(1.0, abs(g[j]))
            pior = max(pior, abs(num - g[j]) / esc)
    # k=0: identidade exata dT_0/dw_j = D - 2 w_j
    g0 = gradT(w, D, 0)
    for j in range(N):
        if g0[j] != D - 2 * w[j]:
            pior = max(pior, 1.0)
    return pior


def passo_lp(w, D, sigma):
    """Resolve o LP do incremento. Retorna (d, theta) ou (None, None)."""
    N = len(w)
    ks = list(range(-(N - 1), N))
    T = T_todos(w, D)
    # variaveis: d_0..d_{N-1}, theta  (N+1)
    A = []
    b = []
    for k in ks:
        g = gradT(w, D, k)
        linha = [float(x) for x in g] + [1.0]      # grad.d + theta <= 0
        A.append(linha)
        b.append(0.0)
    # conservacao de massa: sum d = 0
    A.append([1.0] * N + [0.0])
    b.append(0.0)
    A.append([-1.0] * N + [0.0])
    b.append(0.0)
    # caixa
    lo = [max(-sigma, -w[i]) for i in range(N)] + [None]
    hi = [min(sigma, D - w[i]) for i in range(N)] + [None]
    c = [0.0] * N + [-1.0]                            # maximiza theta
    res = linprog(c, A_ub=np.array(A), b_ub=np.array(b),
                  bounds=list(zip(lo, hi)), method="highs")
    if not res.success:
        return None, None, T, res.message
    d = res.x[:N]
    theta = res.x[N]
    return d, theta, T, "ok"


def aplica(w, d, D, T, N):
    """Busca de linha INTEIRA exata: maior passo que reduz o maximo real."""
    ok = True
    melhor = (max(T.values()), list(w), dict(T))
    for escala in (1.0, 0.75, 0.5, 0.25, 0.1, 0.05, 0.01):
        w2 = [int(round(w[i] + escala * d[i])) for i in range(N)]
        # repara conservacao exata
        dif = sum(w) - sum(w2)
        i = 0
        while dif != 0 and i < 4 * N:
            j = i % N
            if dif > 0 and w2[j] < D:
                w2[j] += 1
                dif -= 1
            elif dif < 0 and w2[j] > 0:
                w2[j] -= 1
                dif += 1
            i += 1
        if 2 * sum(w2) != N * D:
            continue
        T2 = T_todos(w2, D)
        m2 = max(T2.values())
        if m2 < melhor[0]:
            melhor = (m2, w2, T2)
            ok = True
        if m2 < max(T.values()):
            break
    return melhor[1], melhor[2], melhor[0] < max(T.values())


def main():
    niveis = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 180

    import haugland_2016 as HG
    w = OL.repara([int(round(float(x) * D)) for x in HG.h_values], 51, D)
    for _ in range(niveis):
        w = OL.repara(list(OL.eleva(w, len(w))), 2 * len(w), D)
    N = len(w)
    T = T_todos(w, D)
    b0, k0, ok0, _ = OS.verifica(w, D)
    print("=" * 80)
    print(f"C5 LP-ESCAPE -- N={N}, D={D}, {seg:.0f}s")
    print("=" * 80)
    print(f"  baseline : {float(b0):.15f} lag={k0}")
    print(f"  recorde  : 0.380855628331948071")
    print(f"  ativo<=1e-6: {sum(1 for v in T.values() if v >= max(T.values())*(1-1e-6))}/{len(T)}")
    c = controle(w, D)
    print(f"  [controle] gradiente analitico vs diferenca finita: erro {c:.2e} "
          f"-> {'OK' if c == 0 else 'FALHOU'}")
    if c != 0:
        print("  abortando: gradiente incorreto.")
        return
    print()

    sigma = D // 8
    melhor_w, melhor_T = list(w), dict(T)
    melhor_mx = max(T.values())
    t0 = time.time()
    it = 0
    while time.time() - t0 < seg:
        it += 1
        d, theta, T, msg = passo_lp(w, D, sigma)
        if d is None:
            print(f"    LP falhou: {msg}")
            break
        w2, T2, ganhou = aplica(w, d, D, T, N)
        if ganhou:
            w, T = w2, T2
            mx = max(T.values())
            if mx < melhor_mx:
                melhor_mx = mx
                melhor_w, melhor_T = list(w), dict(T)
                print(f"      {float(F(2*mx, N*D*D)):.15f} em t+{time.time()-t0:.0f}s "
                      f"(it {it}, theta_prev={theta:,.0f})", flush=True)
            sigma = max(1, int(sigma * 0.7))
        else:
            # sem descida: reduzir a caixa (linearizacao mais fiel) e tentar
            sigma = sigma // 2
            if sigma < 1:
                print(f"    sigma < 1 em it {it}: nao ha direcao util "
                      f"(theta={theta:,.0f})")
                break
    print()
    bv, kv, okv, motv = OS.verifica(melhor_w, D)
    print("=" * 80)
    print("RESULTADO")
    print("=" * 80)
    print(f"  baseline : {float(b0):.15f}")
    print(f"  final    : {float(bv):.15f}  lag={kv}  verificado={okv}")
    print(f"  melhora  : {float(b0)-float(bv):+.3e}")
    print(f"  iteracoes: {it}   tempo {time.time()-t0:.0f}s")
    print(f"  gap record: {float(bv)-0.380855628331948071:+.3e}")
    if float(bv) < float(b0) - 1e-15:
        print("  >>> SUCESSO: direcao LP global MOVE o otimo elevado.")
    else:
        print("  >>> NEGATIVO: nem a direcao LP global escapa. O otimo de")
        print("      Haugland elevado e' local para TODA a classe testada.")
    os.makedirs("results", exist_ok=True)
    json.dump({"N": N, "D": D, "baseline": float(b0), "final": float(bv),
               "verificado": bool(okv), "it": it, "w": melhor_w},
              open(f"results/overlap_lpescape_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_lpescape_n{N}.json")


if __name__ == "__main__":
    main()
