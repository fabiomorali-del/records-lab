"""C5 -- CONTROLE DECISIVO: reproduzir Haugland 2016 (0.380927 com n=51 bins).

POR QUE ESTE E' O TESTE QUE VALE
--------------------------------
Tenho o verificador correto (overlap_spec.verifica, calibrado: h=1/2 -> 1/2
exato para N=2..1024). Mas verificador correto nao e' pipeline util.

O teste: Haugland (arXiv:1609.08000) obteve 0.3809268534330870 com 51 passos.
Se minha busca, com o verificador certo, chega perto disso em n=51, entao o
pipeline funciona e a proxima pergunta e' "quanto maior N compra?".
Se fica em ~0.5, o GERADOR e' o problema -- e registro negativo.

Este e' o controle do principio 4 feito direito: caso de resposta conhecida,
MAIOR que o trivial (0.5), e nao escolhido por mim.

ESTRATEGIA
----------
O objetivo e' minimizar max_k O_k. Equivalente a maximizar m = min_k (margem),
onde a margem do lag k e' a folga em relacao ao maximo. Formulacao pratica:

    t = valor do bound (o maximo). Queremos o menor t tal que
        O_k <= t para todo k.
Isso e' um problema LINEAR em w para t fixo (as O_k sao quadraticas em w...
nao, cuidado: O_k = sum w_i (D - w_{i+k}) e' quadratico).

Portanto nao-linear. Uso descida por coordenada + recozimento simulado,
avaliando sempre pelo VERIFICADOR EXATO (sem float no julgamento).

Truque de eficiencia: manter A_k = sum_i w_i (D - w_{i+k}) incrementalmente.
Mudar w_j por delta altera cada A_k em delta*(D - w_{j+k}) + delta*(w_{j-k} ...
-- na verdade O_k = sum w_i D - sum w_i w_{i+k}, entao so' o termo quadratico
muda. Calculo direto O(n) por avaliacao e' aceitavel em n=51 (51 lags x 51 = 2601).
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


def bound_int(w, D, N):
    """MESMA conta do verificador, em inteiros. Retorna (T_max, k_argmax).

    T_k = sum w_i (D - w_{i+k});  O_k = 2*T_k/(N*D^2). Minimizar max T_k.
    """
    best_T = None
    best_k = None
    for k in range(-(N - 1), N):
        if k >= 0:
            T = 0
            for i in range(N - k):
                T += w[i] * (D - w[i + k])
        else:
            m = -k
            T = 0
            for j in range(N - m):
                T += w[j + m] * (D - w[j])
        if best_T is None or T > best_T:
            best_T, best_k = T, k
    return best_T, best_k


def bound_frac(w, D, N):
    T, k = bound_int(w, D, N)
    return F(2 * T, N * D * D), k


def busca(N, D, segundos, seed=0, verbose=True):
    """Recozimento sobre w inteiros, restricao sum(w) = N*D/2."""
    rng = random.Random(seed)
    alvo = N * D // 2

    # inicio: constante (h=1/2) -> bound 1/2 exato
    w = [D // 2] * N
    if 2 * sum(w) != N * D:
        w = [D // 2] * N
        w[0] += N * D // 2 - sum(w)
    cur_T, cur_k = bound_int(w, D, N)
    best_w, best_T = list(w), cur_T
    t0 = time.time()
    aceitos = 0
    tentativas = 0

    # escala de passo decrescente
    while time.time() - t0 < segundos:
        temp = max(1e-9, 1.0 - (time.time() - t0) / segundos)
        passo = max(1, int(D * 0.5 * temp))
        tentativas += 1
        # escolhe par (i,j) e move delta de i para j (preserva soma)
        i = rng.randrange(N)
        j = rng.randrange(N)
        if i == j:
            continue
        delta = rng.randint(1, passo)
        if w[i] - delta < 0 or w[j] + delta > D:
            continue
        w[i] -= delta
        w[j] += delta
        novo_T, novo_k = bound_int(w, D, N)
        # aceita se melhora, ou com prob. exp(-delta_T/escala)
        if novo_T <= cur_T:
            cur_T, cur_k = novo_T, novo_k
            aceitos += 1
            if novo_T < best_T:
                best_T = novo_T
                best_w = list(w)
                if verbose:
                    b = F(2 * novo_T, N * D * D)
                    print(f"      {float(b):.12f} em t+{time.time()-t0:.0f}s",
                          flush=True)
        else:
            escala = max(1e-12, 0.02 * best_T * temp)
            if rng.random() < pow(2.718281828, -(novo_T - cur_T) / escala):
                cur_T, cur_k = novo_T, novo_k
                aceitos += 1
            else:
                w[i] += delta
                w[j] -= delta
        # reinicia do melhor se estagnou muito
        if tentativas % 200000 == 0 and cur_T > best_T * 1.05:
            w = list(best_w)
            cur_T = best_T

    return best_w, best_T, aceitos, tentativas


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    D = int(sys.argv[3]) if len(sys.argv) > 3 else 10000

    print("=" * 78)
    print(f"C5 -- CONTROLE DECISIVO: reproduzir Haugland 2016 em n={n}, D={D}")
    print("=" * 78)
    print(f"  referencia: 0.3809268534330870 (Haugland, arXiv:1609.08000)")
    print(f"  bound trivial (h=1/2): 0.5")
    print(f"  orcamento: {seg:.0f}s")
    print()

    # controle: o inicio tem de dar 1/2
    w0 = [D // 2] * n
    if 2 * sum(w0) != n * D:
        w0[0] += n * D // 2 - sum(w0)
    b0, k0 = bound_frac(w0, D, n)
    print(f"  [controle] h=1/2 -> bound={float(b0):.12f} lag={k0} "
          f"{'OK (=1/2)' if abs(float(b0)-0.5) < 1e-12 else 'FALHOU'}")
    print()

    print("  busca:")
    w, T, ace, tent = busca(n, D, seg)
    b, k = bound_frac(w, D, n)
    ok, mot = True, "ok"
    bv, kv, okv, motv = OS.verifica(w, D)
    print()
    print("=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print(f"  bound                : {float(b):.12f}")
    print(f"  fracao               : {b}")
    print(f"  verificado (arbitro) : {okv} ({motv})")
    print(f"  lag dominante        : {k}")
    print(f"  tentativas/aceitos   : {tent:,} / {ace:,}")
    print()
    ref = 0.3809268534330870
    print(f"  Haugland 2016        : {ref:.12f}")
    print(f"  diferenca            : {float(b)-ref:+.6e}")
    if abs(float(bv) - ref) < 1e-6:
        print("  >>> CONTROLE PASSOU: reproduzimos o publicado em n=51.")
    elif float(bv) < ref:
        print("  >>> MELHOR QUE HAUGLAND. Verificar de forma independente")
        print("      antes de qualquer afirmacao (provavel bug).")
    else:
        print(f"  >>> CONTROLE FALHOU por {float(bv)-ref:+.2e}.")
        print("      O GERADOR nao atinge o conhecido em n=51 -> registro")
        print("      negativo (L117): numero em N maior nao valeria nada.")

    os.makedirs("results", exist_ok=True)
    out = f"results/overlap_busca_n{n}.json"
    json.dump({"n": n, "D": D, "bound": str(bv), "bound_float": float(bv),
               "verificado": bool(okv), "lag": kv,
               "referencia_haugland": ref,
               "delta_vs_referencia": float(bv) - ref,
               "tentativas": tent, "aceitos": ace,
               "w": w}, open(out, "w"), indent=1)
    print(f"\n  gravado: {out}")


if __name__ == "__main__":
    main()
