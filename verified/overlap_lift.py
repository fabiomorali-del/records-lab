"""C5 -- TECNICA NOVA: LIFT MULTIESCALA (elevacao N -> 2N com heranca de arranjo).

O QUE ESTA TECNICA EXPLORA (derivado e medido nesta sessao)
-----------------------------------------------------------
1. O ARRANJO carrega o resultado, nao a distribuicao. Medido: permutando o
   MESMO multiset de Haugland (n=51, bound 0.381020), 300 permutacoes aleatorias
   dao mediana 0.537579, melhor 0.479844, pior 0.620096. Mesma E[h^2], mesmo
   O_0 -- e o bound varia 0.24. Logo o espaco de busca relevante e' ORDEM.

2. O otimo tem PLATO largo: em Haugland, k=2..21 ficam em 0.380927 dentro de
   1e-6 (19 constraints quase-ativas), com apenas 2 lags exatamente no maximo.
   Minimax perseguindo argmax e' portanto inutil -- e' o que meu
   overlap_dirigido.py fez e por isso ficou pior que o aleatorio (L147).

3. Formula exata por lag (verificada com desvio 0):
       O_k = (2/N)*M_k - 2*(1-k/N)*C_k
   M_k = sum_{i<N-k} h_i  (massa),  C_k = autocorrelacao normalizada.
   k=0: O_0 = 1 - 2*E[h^2]  (so' segundo momento).

HIPOTESE (falsificavel)
-----------------------
Se o otimo tem estrutura MULTIESCALA, entao um bom w de tamanho N pode ser
elevado a tamanho 2N sem perda grande:
    w'[2i] = w'[2i+1] = w[i]          (soma preservada: 2*sum = 2N*D/2)
    depois otimiza SO' as N diferencas delta_i = w'[2i+1] - w'[2i], sum(delta)=0
Isso custa O(N) variaveis, nao O(2N) -- e se o bound se mantem, o custo de ir
a N=6848 e' LINEAR em vez de quadratico.

TESTE: eleva Haugland 51 -> 102 e mede o bound ANTES e DEPOIS do ajuste.
Se ficar ~0.381, a tecnica vale. Se degradar para ~0.45, a hipotese cai e o
recorde exige design GLOBAL no N final (registro negativo com custo).
"""

import json
import os
import random
import sys
import time
from fractions import Fraction as F

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_bulk as OB
import overlap_spec as OS

D = 10 ** 6   # cabe em int64 para N ate ~10^4: 1e12 * 1e4 = 1e16 < 9.2e18


def repara(w, N, D):
    """Ajusta 2*sum(w) == N*D. Distribui o residuo em BLOCO, nao de 1 em 1.

    BUG REGISTRADO (L151): a versao anterior somava/subtraia 1 por iteracao.
    Com D=10^6 e N=102 o residuo pode ser ~10^6 e o laco virava ~10^6 voltas de
    O(N) -- travamento de minutos aparentando ser "otimizacao lenta".
    Agora: calcula o residuo e distribui uniformemente, corrigindo o ultimo
    resto com +-1. Soma e' verificada antes de retornar.
    """
    w = [int(x) for x in w]
    alvo = N * D // 2
    dif = alvo - sum(w)
    if dif:
        passo = dif // N if abs(dif) >= N else 0
        if passo:
            for i in range(N):
                nv = w[i] + passo
                w[i] = D if nv > D else (0 if nv < 0 else nv)
        resto = dif - passo * N
        i = 0
        guarda = 0
        while resto != 0 and guarda < 8 * N + 8:
            j = i % N
            if resto > 0 and w[j] < D:
                w[j] += 1
                resto -= 1
            elif resto < 0 and w[j] > 0:
                w[j] -= 1
                resto += 1
            i += 1
            guarda += 1
    return w if 2 * sum(w) == N * D else None


def eleva(w, N):
    """N -> 2N duplicando cada celula. Soma preservada."""
    w = np.asarray(w, dtype=np.int64)
    novo = np.empty(2 * N, dtype=np.int64)
    novo[0::2] = w
    novo[1::2] = w
    return novo


def ajusta(w, D, segundos, rng, temp0=0.05):
    """Otimiza SO' as N diferencas (w[2i], w[2i+1]) com soma de cada par fixa.

    Cada movimento transfere d de um lado do par para o outro -- preserva a
    soma total E a soma de cada par (portanto M_k muda pouco, mexe em C_k).
    """
    w = np.asarray(w, dtype=np.int64).copy()
    M = w.size
    N = M // 2
    melhor = w.copy()
    bm, _ = OB.bound_fast(list(melhor), D)
    t0 = time.time()
    tent = ace = 0
    while time.time() - t0 < segundos:
        frac = 1.0 - (time.time() - t0) / segundos
        passo = max(1, int(D * temp0 * frac))
        i = rng.randrange(N)
        d = rng.randint(1, passo)
        a, b = 2 * i, 2 * i + 1
        lado = rng.random() < 0.5
        if lado:
            if w[a] + d > D or w[b] - d < 0:
                continue
            w[a] += d
            w[b] -= d
        else:
            if w[b] + d > D or w[a] - d < 0:
                continue
            w[b] += d
            w[a] -= d
        tent += 1
        bb, kk = OB.bound_fast(list(w), D)
        if bb <= bm:
            if bb < bm:
                bm, melhor = bb, w.copy()
            ace += 1
        else:
            # recozimento fraco
            delta = float(bb) - float(bm)
            if rng.random() < pow(2.718281828, -delta / max(1e-9, 0.01 * frac)):
                ace += 1
            else:
                if lado:
                    w[a] -= d
                    w[b] += d
                else:
                    w[b] -= d
                    w[a] += d
    return melhor, bm, ace, tent


def main():
    niveis = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    import haugland_2016 as HG
    h = [float(x) for x in HG.h_values]
    N0 = len(h)
    w = repara([int(round(x * D)) for x in h], N0, D)
    if w is None:
        print("  ERRO: nao foi possivel reparar a soma de Haugland nesse D")
        return
    w = np.array(w, dtype=np.int64)
    N = N0

    print("=" * 84)
    print(f"C5 -- LIFT MULTIESCALA: Haugland n={N0} elevado {niveis} vezes")
    print("=" * 84)
    b, k = OB.bound_fast(list(w), D)
    print(f"  base Haugland n={N:<5} bound={float(b):.9f} lag={k}")
    print(f"  referencia n=51: 0.380926853433 | recorde n=6848: 0.380855634696")
    print()
    print(f"  {'nivel':>5} {'N':>6} {'apos elevacao':>15} {'apos ajuste':>14} "
          f"{'ganho':>11} {'seg':>5}")
    print("  " + "-" * 62)
    hist = []
    rng = random.Random(0)
    for t in range(niveis):
        w = eleva(w, N)
        N *= 2
        wr = repara(list(w), N, D)
        if wr is None:
            print(f"  nivel {t+1}: reparo impossivel -- parar")
            return
        w = np.array(wr, dtype=np.int64)
        b0, _ = OB.bound_fast(list(w), D)
        t0 = time.time()
        w, b1, ace, tent = ajusta(w, D, seg, rng)
        dt = time.time() - t0
        bv, kv, okv, mot = OS.verifica([int(x) for x in w], D)
        hist.append({"N": N, "apos_elevacao": float(b0),
                     "apos_ajuste": float(bv), "lag": kv})
        print(f"  {t+1:>5} {N:>6} {float(b0):>15.9f} {float(bv):>14.9f} "
              f"{float(b0)-float(bv):>11.2e} {dt:>5.0f}")
        if not okv:
            print(f"    !!! verificador reprovou: {mot}")
            return
    print()
    ref = 0.380855634696
    final = hist[-1]["apos_ajuste"]
    print(f"  final N={hist[-1]['N']}: {final:.9f}  (recorde {ref:.9f}, "
          f"delta {final-ref:+.3e})")
    if final < 0.3815:
        print("  >>> HIPOTESE VIVA: o lift preservou o bound. N pode crescer")
        print("      com custo linear -- caminho para N=6848 aberto.")
    elif final < 0.40:
        print("  >>> degradacao moderada: o lift perde parte da estrutura.")
        print("      Ajustar por mais tempo em cada nivel para decidir.")
    else:
        print("  >>> HIPOTESE CAIU: o lift destroi a estrutura. O recorde exige")
        print("      design GLOBAL no N final. Registro negativo com custo.")
    os.makedirs("results", exist_ok=True)
    json.dump(hist, open("results/overlap_lift.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_lift.json")


if __name__ == "__main__":
    main()
