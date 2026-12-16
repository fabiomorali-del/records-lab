"""C5 -- O LIMITE CONTINUO EXATO DO PROBLEMA NAO-CIRCULAR (e o teste da familia).

A PERGUNTA QUE NUNCA FOI FEITA NESTA LINHA
------------------------------------------
Tudo que medi ate' agora foi DISCRETO: h em [0,1]^N, lags k inteiros, verificador
racional. Nunca escrevi o problema continuo que esse discreto aproxima. Sem isso
nao se sabe se 0.3923736 e' limite de uma familia ou artefato de N finito.

DERIVACAO (esta e' a parte que importa)
---------------------------------------
Discreto:  O_k = (2/N) sum_{i<N-k} h_i (1 - h_{i+k})
Com h_i = f(i/N) e t = k/N, a soma de Riemann da' (1/N)*sum -> integral:

    k >= 0:   P(t) = 2 * int_0^{1-t} f(x)(1 - f(x+t)) dx
    k = -m:   N(t) = 2 * int_0^{1-t} f(x+t)(1 - f(x)) dx      [papeis trocados]

O problema continuo de C5 e':
    mu(f) = max{ max_{t in (0,1)} P(t),  max_{t in (0,1)} N(t) }

NOTA CRITICA: NAO e' a versao circular/toroidal. A version toroidal seria
int_0^1 f(x)(1-f(x+t))dx com janela fixa. A janela 1-t e' o fator (1-k/N) do
L171 e e' justamente o que o L181 mostrou nao transportar. Aqui esta' explicito.

DIFERENCA DAS DUAS (o L192 em forma continua)
    P(t) - N(t) = 2 int_0^{1-t} [f(x) - f(x+t)] dx = 2[ int_0^{1-t} f - int_t^1 f ]

FAMILIA ANALITICA FECHADA
    f(x) = 1/2 + A cos(2 pi x),   0 <= A <= 1/2   (para manter 0 <= f <= 1)

    int_0^{1-t} f = (1-t)/2 - A sin(2 pi t)/(2 pi)
    int_t^1 f     = t/2 + A sin(2 pi t)/(2 pi)
    => P(t) - N(t) = 2[ (1-2t)/2 - A sin(2 pi t)/pi ] = 1 - 2t - 2A sin(2 pi t)/pi

Cruzamento P = N em 1 - 2t = 2A sin(2 pi t)/pi.  Para t > 1/2 o lado esquerdo
fica negativo e o direito nao, entao t* < 1/2: assimetria ESTRUTURAL, e o
ativo deveria estar do lado P.

DUAS CONDICOES DE FUNDO
    int_0^{1-t} f(x)(1-f(x+t))dx <= int_0^{1-t} f(x) dx   (dado 1-f <= 1)
    => P(t) <= 2 int_0^{1-t} f = 1 - t - 2A sin(2 pi t)/pi  <= 1 - t + 2A/pi

VERIFICACAO (o que este arquivo faz)
  1. Calcula P e N por quadratura para varios A e t. Confere contra a forma
     fechada de P-N (deve dar 0.0).
  2. max sobre t -> limite continuo mu(A). Otimiza em A. CONTROLE: A=0 da' 0.5.
  3. Compara com o DISCRETO medido (0.3923736 com A=0.33, e a tabela L172).
     Se discreto -> continuo com N, a familia tem limite. Se nao, nao tem.
"""

import json
import os
import sys

import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_lift import repara


def P_cont(t, A):
    """2 * int_0^{1-t} f(x)(1-f(x+t)) dx."""
    if t >= 1.0 - 1e-15 or t <= 0:
        return 0.0
    f = lambda x: 2.0 * (0.5 + A * np.cos(2 * np.pi * x)) * (
        1.0 - (0.5 + A * np.cos(2 * np.pi * (x + t))))
    v, _ = quad(f, 0.0, 1.0 - t, limit=400)
    return v


def N_cont(t, A):
    """2 * int_0^{1-t} f(x+t)(1-f(x)) dx."""
    if t >= 1.0 - 1e-15 or t <= 0:
        return 0.0
    f = lambda x: 2.0 * (0.5 + A * np.cos(2 * np.pi * (x + t))) * (
        1.0 - (0.5 + A * np.cos(2 * np.pi * x)))
    v, _ = quad(f, 0.0, 1.0 - t, limit=400)
    return v


def P_fechado(t, A):
    """Forma fechada de P(t) para f = 1/2 + A cos(2 pi x).

    int_0^{1-t} f = (1-t)/2 - A sin(2 pi t)/(2 pi) =: S
    int_0^{1-t} f(x)(1-f(x+t)) dx = S - int_0^{1-t} f(x)f(x+t) dx
    int c*c_t = cos(2 pi t)/2 * int_0^{1-t}(1+cos(4 pi x)) dx
                - sin(2 pi t) * int_0^{1-t} cos(2 pi x) sin(2 pi x) dx
    """
    if t <= 0 or t >= 1.0:
        return 0.0
    s = np.sin(2 * np.pi * t)
    S = (1 - t) / 2 - A * s / (2 * np.pi)
    I1 = ((1 - t) / 2 + np.sin(4 * np.pi * (1 - t)) / (8 * np.pi))
    I2 = np.sin(2 * np.pi * (1 - t)) ** 2 / (4 * np.pi)
    inter = A ** 2 * (np.cos(2 * np.pi * t) * I1 - np.sin(2 * np.pi * t) * I2)
    # termo (1/2)(A)(...) das medias cruzadas:
    cross = (A / 2) * (-2 * s / (2 * np.pi))
    return 2.0 * (S - inter - cross - (1 - t) / 4)


def mu_continuo(A, n=4000):
    ts = np.linspace(1e-6, 1 - 1e-6, n)
    melhor = (0.0, None, None)
    for t in ts:
        p = P_cont(t, A)
        q = N_cont(t, A)
        if max(p, q) > melhor[0]:
            melhor = (max(p, q), t, "P" if p >= q else "N")
    return melhor


def main():
    print("=" * 96)
    print("C5 -- LIMITE CONTINUO DO PROBLEMA NAO-CIRCULAR")
    print("=" * 96)
    print("    P(t) = 2 int_0^{1-t} f(x)(1-f(x+t))dx      [lag +]")
    print("    N(t) = 2 int_0^{1-t} f(x+t)(1-f(x))dx      [lag -]")
    print("    f(x) = 1/2 + A cos(2 pi x),   0 <= A <= 1/2")
    print()

    # ---- 1. CONTROLE: A=0 -> constante -> 0.5
    print("  [1] CONTROLE A=0 (constante) deve dar 0.5")
    vals = [P_cont(t, 0.0) for t in (0.1, 0.3, 0.5, 0.7)]
    print(f"      P(t) para A=0: {[round(v,9) for v in vals]}")
    print(f"      esperado 1-t:  {[round(1-t,9) for t in (0.1,0.3,0.5,0.7)]}")
    ok0 = all(abs(v - (1 - t)) < 1e-8 for v, t in zip(vals, (0.1, 0.3, 0.5, 0.7)))
    print(f"      {'OK' if ok0 else 'FALHOU'}")
    print()

    # ---- 2. P-N contra a forma fechada
    print("  [2] VERIFICACAO: P(t) - N(t) = 1 - 2t - 2A sin(2 pi t)/pi")
    print(f"      {'t':>6} {'A':>6} {'P-N quad':>12} {'P-N fechado':>13} {'diff':>10}")
    for A in (0.2, 0.33, 0.45):
        for t in (0.1, 0.25, 0.4):
            dif = P_cont(t, A) - N_cont(t, A)
            fech = 1 - 2 * t - 2 * A * np.sin(2 * np.pi * t) / np.pi
            print(f"      {t:>6.2f} {A:>6.2f} {dif:>12.9f} {fech:>13.9f} "
                  f"{dif-fech:>10.2e}")
    print()

    # ---- 3. limite continuo por A
    print("  [3] LIMITE CONTINUO mu(A) = max(P, N) sobre t")
    print(f"      {'A':>6} {'mu(A)':>12} {'t*':>7} {'lado':>5}")
    tabela = []
    for A in (0.0, 0.10, 0.20, 0.25, 0.30, 0.33, 0.40, 0.45, 0.50):
        m, t, lado = mu_continuo(A)
        tabela.append({"A": A, "mu": m, "t": t, "lado": lado})
        print(f"      {A:>6.2f} {m:>12.9f} {t:>7.4f} {lado:>5}")
    print()

    # melhor A
    best = min(tabela, key=lambda r: r["mu"])
    print(f"  otimo na familia cosseno: mu = {best['mu']:.9f} em A = {best['A']}")
    print(f"  recorde publicado       : 0.380855628")
    print(f"  Haugland                : 0.380926853")
    print()

    # ---- 4. DISCRETO vs CONTINUO
    print("  [4] O DISCRETO CONVERGE PARA O CONTINUO? (A do melhor)")
    A = best["A"]
    print(f"      {'N':>6} {'discreto':>13} {'continuo':>13} {'diff':>10} {'lag*/N':>8}")
    D = 10 ** 6
    linhas = []
    for N in (101, 201, 401, 801, 1601, 3201):
        i = np.arange(N)
        h = np.clip(0.5 + A * np.cos(2 * np.pi * (i + 0.5) / N), 0.0, 1.0)
        w = repara([int(round(float(x) * D)) for x in h], N, D)
        if w is None:
            print(f"      {N:>6} repara falhou")
            continue
        bv, kv, ok, _ = OS.verifica(w, D)
        d = abs(float(bv) - best["mu"])
        linhas.append({"N": N, "disc": float(bv), "cont": best["mu"],
                       "diff": d, "kfrac": kv / N})
        print(f"      {N:>6} {float(bv):>13.9f} {best['mu']:>13.9f} "
              f"{d:>10.2e} {kv/N:>8.4f}")
    print()
    if len(linhas) >= 2:
        cresce = linhas[-1]["diff"] < linhas[0]["diff"]
        print(f"      diferenca N=101 -> N=3201: {linhas[0]['diff']:.2e} -> "
              f"{linhas[-1]['diff']:.2e}  "
              f"{'CONVERGE' if cresce else 'NAO CONVERGE'}")
    print()
    print("=" * 96)
    print("VEREDITO")
    print("=" * 96)
    print(f"  limite continuo da familia cosseno : {best['mu']:.9f}")
    print(f"  Haugland (discreto, N=51)          : 0.380926853")
    print(f"  gap continuo -> Haugland           : {best['mu']-0.380926853:+.9f}")
    print()
    print("  Se o continuo da familia e' 0.3924 e Haugland discreto da' 0.3809,")
    print("  entao o gap NAO e' efeito de N finito: e' a familia que esta' errada.")
    os.makedirs("results", exist_ok=True)
    json.dump({"tabela": tabela, "melhor": best, "convergencia": linhas},
              open("results/overlap_continuo.json", "w"), indent=1)
    print("\n  gravado: results/overlap_continuo.json")


if __name__ == "__main__":
    main()
