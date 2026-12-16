"""C5 -- SOMA DE RAMOS (mistura) vs PRODUTO: o complemento exato do L180.

MOTIVACAO
  L180 mediu que o PRODUTO sobre d coordenadas SEPARA (max_t C = 1 - prod_j min rho_j)
  e por isso PIORA geometricamente: um produto de d correlacoes < 1 decai como
  (rho*)^d. Produto = exatamente o pior movimento.

  O complemento: e se as dimensoes entrarem por SOMA em vez de produto?
      h = sum_{j=1..r} lambda_j * (f_j (x) g_j),   lambda >= 0, sum lambda = 1
  Entao (com A_t = <h, h(.-t)> e O_t = 1/2 - A_t na normalizacao de massa 1/2):
      A_t = sum_{j,k} lambda_j lambda_k <f_j(x)g_j, f_k(x+t_x) g_k(x+t_y)>
  Aparecem TERMOS CRUZADOS lambda_j lambda_k. O max_t NAO separa: r>=2 pode
  preencher o pico que o r=1 deixa. Isto e' o que se quer medir.

POR QUE ISSO E' DIFERENTE DE "MAIS UM OTIMIZADOR"
  A estrutura de posto e' uma RESTRICAO no conjunto de sequencias testadas, nao
  um metodo de descida. Se o melhor de posto r cai monotonicamente com r ate'
  o irrestrito, entao "quantos ramos" e' um parametro de EXPRESSIVIDADE
  mensuravel -- e o produto (r=1 forcado) fica identificado como o extremo ruim.

DESENHO (composicao: N = n^2, grade 2D achatada)
  n em {7, 9}  ->  N em {49, 81}
  Para cada r em {1,2,3,4}:
    amostra aleatoria de (f_j, g_j) como funcoes SUAVES (poucos modos de Fourier,
    nao ruido branco), lambda uniforme no simplex.
    Mede o bound com o perfil EXATO do C5 (janela nao-ciclica, 2N-1 lags).
    Reporta min/mediana/max da amostra.
  Sementes estruturadas incluidas:
    - bloco-repetido: g constante (h = f repetido) -- o "block-repeat" do prior art
    - cosseno achatado (nao e' posto baixo: serve de alvo irrestrito)
    - indicador

CONTROLES (obrigatorios)
  C-A: h constante 0.5 -> bound 0.5 exato.
  C-B: o verificador RACIONAL EXATO tem de concordar com o float no melhor
       candidato de cada r (diff < 1e-6).

VEREDITO
  min bound decresce com r  -> soma desfaz a degradacao do produto; "numero de
                               ramos" e' a variavel de expressividade
  min bound nao muda com r  -> a estrutura de posto e' irrelevante aqui e o
                               problema e' essencialmente 1D mesmo assim
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_lift import repara


def bound_float(h):
    """perfil exato do C5 (2N-1 lags, janela nao-ciclica). Rapido, float."""
    N = len(h)
    melhor = -1.0
    for k in range(-(N - 1), N):
        if k >= 0:
            T = float(np.dot(h[:N - k], 1.0 - h[k:]))
        else:
            m = -k
            T = float(np.dot(h[m:], 1.0 - h[:N - m]))
        O = 2.0 * T / N
        if O > melhor:
            melhor = O
    return melhor


def suave(n, nmodos, rng):
    """funcao suave em T^1 discreto: soma de poucos modos de Fourier, em [0,1]."""
    t = np.arange(n) / n
    v = np.zeros(n)
    for _ in range(nmodos):
        j = rng.integers(1, 4)
        v += rng.uniform(-1, 1) * np.cos(2 * np.pi * j * t + rng.uniform(0, 2 * np.pi))
    v = v - v.min()
    if v.max() > 1e-12:
        v = v / v.max()
    return v


def monta(n, r, lambdas, fs, gs, modo="linha"):
    """h[u,v] = sum_j lambda_j f_j[u] g_j[v]; achata em N=n^2."""
    H = np.zeros((n, n))
    for lam, f, g in zip(lambdas, fs, gs):
        H += lam * np.outer(f, g)
    H = np.clip(H, 0.0, 1.0)
    if modo == "linha":
        return H.reshape(-1)
    return H.T.reshape(-1)


def normaliza_massa(h, alvo):
    """desloca h para media exata, respeitando [0,1] (aproximacao; o exato vem do repara)."""
    h = np.clip(h, 0.0, 1.0)
    for _ in range(60):
        d = alvo - h.mean()
        if abs(d) < 1e-12:
            break
        if d > 0:
            h = h + d * (1.0 - h)
        else:
            h = h + d * h
        h = np.clip(h, 0.0, 1.0)
    return h


def main():
    ns = [int(x) for x in (sys.argv[1:] or ["7", "9"])]
    print("=" * 96)
    print("C5 -- SOMA DE RAMOS (mistura) vs PRODUTO  [complemento do L180]")
    print("=" * 96)
    print("  h = sum_j lambda_j (f_j (x) g_j) achatado de grade n x n, N = n^2")
    print("  bound = perfil exato do C5 (2N-1 lags, janela (1-k/N))")
    print()

    for n in ns:
        N = n * n
        alvo = 0.5
        print(f"  --- n={n}, N={N} ---")

        # CONTROLE C-A
        hc = np.full(N, 0.5)
        print(f"    [C-A] constante: bound = {bound_float(hc):.9f} "
              f"{'OK' if abs(bound_float(hc)-0.5) < 1e-12 else 'FALHOU'}")

        # alvos irrestritos no mesmo N
        i = np.arange(N)
        hv = [("cosseno", 0.5 + 0.33 * np.cos(2 * np.pi * 2.0 * (i + 0.5) / N)),
              ("cosseno1", 0.5 + 0.33 * np.cos(2 * np.pi * 1.0 * (i + 0.5) / N)),
              ("ind", np.r_[np.ones(N // 2), np.zeros(N - N // 2)])]
        print(f"    alvos IRRESTRITOS (nao posto-baixo):")
        for nome, h in hv:
            print(f"      {nome:>9}: {bound_float(np.clip(h,0,1)):.9f}")

        # sementes estruturadas
        f = suave(n, 3, np.random.default_rng(1))
        g_const = np.full(n, 0.5)
        h_rep = monta(n, 1, [1.0], [f], [g_const * 2])  # g constante -> bloco repetido
        print(f"    bloco-repetido (g const): {bound_float(normaliza_massa(h_rep, alvo)):.9f}")
        print()

        rng = np.random.default_rng(20261216)
        tabela = {}
        amostras = 220
        print(f"    {'r':>3} {'min':>11} {'mediana':>11} {'max':>11} {'melhor modo':>12}")
        print("    " + "-" * 52)
        melhores = {}
        for r in (1, 2, 3, 4):
            vals = []
            best = (9.0, None, None)
            for _ in range(amostras):
                lambdas = rng.dirichlet(np.ones(r) * 1.5)
                fs = [suave(n, rng.integers(1, 4), rng) for _ in range(r)]
                gs = [suave(n, rng.integers(1, 4), rng) for _ in range(r)]
                for modo in ("linha", "coluna"):
                    h = monta(n, r, lambdas, fs, gs, modo)
                    h = normaliza_massa(h, alvo)
                    v = bound_float(h)
                    vals.append(v)
                    if v < best[0]:
                        best = (v, h.copy(), modo)
            vals = np.array(vals)
            tabela[r] = {"min": float(vals.min()), "med": float(np.median(vals)),
                         "max": float(vals.max())}
            melhores[r] = best
            print(f"    {r:>3} {vals.min():>11.7f} {np.median(vals):>11.7f} "
                  f"{vals.max():>11.7f} {best[2]:>12}")

        # CONTROLE C-B + verificacao exata do melhor de cada r
        print()
        print(f"    verificacao RACIONAL EXATA do melhor de cada r (N={N})")
        D = 10 ** 6
        exatos = {}
        for r in (1, 2, 3, 4):
            v, h, modo = melhores[r]
            w = repara([int(round(float(x) * D)) for x in h], N, D)
            if w is None:
                print(f"      r={r}: repara falhou")
                continue
            bv, kv, okv, _ = OS.verifica(w, D)
            exatos[r] = float(bv)
            print(f"      r={r}: float={v:.9f}  exato={float(bv):.9f}  "
                  f"diff={float(bv)-v:+.1e}  lag*={kv}  "
                  f"{'OK' if abs(float(bv)-v) < 1e-6 else 'DIVERGE'}")
        print()

        # veredito por n
        r1 = exatos.get(1)
        r4 = exatos.get(4, exatos.get(3))
        if r1 and r4:
            print(f"    r=1 (produto) {r1:.9f}  ->  r=4 (soma) {r4:.9f}   "
                  f"ganho {r4-r1:+.9f}")
            if r4 < r1 - 1e-6:
                print(f"    >>> SOMA DESFAZ a degradacao do produto em n={n}.")
            else:
                print(f"    >>> soma NAO bate produto em n={n} (o maximo cruzado nao")
                print(f"        compensa a perda de amplitude da mistura).")
        print()

        os.makedirs("results", exist_ok=True)
        json.dump({"n": n, "N": N, "tabela": tabela, "exatos": exatos},
                  open(f"results/overlap_soma_n{n}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
