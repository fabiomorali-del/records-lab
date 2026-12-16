"""C5 -- A CURVA DE TROCA: m(plato) vs lag externo. O objeto que faltava.

IDENTIDADE QUE ABRE ISTO (verificada a 5.6e-17)
----------------------------------------------
    O_k = D_k / N,   D_k := sum_{i<N-k} (1 - s_i s_{i+k})/2
ou seja O_k e' EXATAMENTE a taxa de DISCORDANCIA (normalizada por N, nao por
N-k) a distancia k. Com s em {-1,+1} (h em {0,1}) D_k e' CONTAGEM inteira.

Logo o plato e' literalmente: "a mesma contagem de discordancia a 17 distancias
consecutivas". Isso e' um problema de TEORIA DE CODIGOS/DIFERENCAS, nao de
otimizacao continua:
    - s: +-1 sequencia balanceada
    - D_k: numero de pares discordantes a distancia k
    - min max_k D_k / N

HAUGLAND MEDIDO: so' 3 celulas em 1.0 e 10 em 0.0; as outras 38 sao valores
continuos. Ou seja ele NAO e' 0/1: e' um ponto interior. Mas a identidade acima
mostra que podemos procurar primeiro em {-1,+1} (onde D_k e' inteiro e contavel)
e depois fazer continuacao (relaxar 0/1 -> [0,1]).

A CURVA DE TROCA (o objeto novo)
--------------------------------
Para cada largura de plato W, e para m_alvo decrescente:
    min   max_{k fora de W} O_k
    s.a.  O_k <= m_alvo        para k em W
          sum s = 0,  0 <= h <= 1
Se o maximo externo CRESCE quando m_alvo cai, existe uma curva m_plato vs
m_externo, e o bound verdadeiro e' min_t max(m_plato, m_externo(t)). Haugland e'
um ponto dessa curva. Medir a curva diz se ele e' o joelho ou se ha' ganho
andando ao longo dela -- que e' a pergunta que nenhum dos 154+ testes fez.

POR QUE ISSO E' DIFERENTE
  L204 (geracao de restricoes) minimiza o max GLOBAL: nao distingue plato de
  externo. Aqui separo os dois e meco a FRONTEIRA entre eles. E' a diferenca
  entre otimizar e MAPEAR o problema.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
from overlap_lift import repara
from overlap_restricoes import O_val, O_all
import haugland_2016 as HG


def D_from_s(s):
    """D_k = sum_{i<N-k} (1 - s_i s_{i+k})/2, k=0..N-1."""
    N = len(s)
    return np.array([float(np.sum((1 - s[:N - k] * s[k:]) / 2.0)) for k in range(N)])


def verifica_identidade():
    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    s = 2 * hg - 1
    o, ks = O_all(hg)
    D = D_from_s(s)
    pior = 0.0
    for k in range(N):
        pior = max(pior, abs(o[ks.index(k)] - D[k] / N))
    return pior


def prof(h, N):
    s = 2 * h - 1
    D = D_from_s(s)
    return D / N      # = O_k


def continua_de_01(seq01):
    """De {-1,+1} para [0,1]: h = (1 + (1-2eps) s)/2, eps pequeno, massa reparada."""
    N = len(seq01)
    h = (1.0 + seq01) / 2.0
    for _ in range(300):
        d = N / 2.0 - h.sum()
        if abs(d) < 1e-13:
            break
        h = np.clip(h + d * ((1.0 - h) if d > 0 else h), 0.0, 1.0)
    return h


def avalia(h, N, W, D_deg=10 ** 6):
    w = repara([int(round(float(x) * D_deg)) for x in h], N, D_deg)
    if w is None:
        return None, None, None
    bv, kv, ok, _ = OS.verifica(w, D_deg)
    p = prof(np.array(w) / D_deg, N)
    interno = max(p[k] for k in W)
    externo = max(p[k] for k in range(1, N) if k not in W)
    return float(bv), float(interno), float(externo)


def main():
    print("=" * 100)
    print("C5 -- IDENTIDADE O_k = D_k/N  e a CURVA DE TROCA plato-vs-externo")
    print("=" * 100)

    print("  [0] IDENTIDADE  O_k = D_k/N  (D_k = pares discordantes a distancia k)")
    p = verifica_identidade()
    print(f"      erro maximo sobre os {51} lags: {p:.3e}")
    print(f"      {'CONFIRMADA (exata)' if p < 1e-14 else 'FALHOU'}")
    print()

    N = 51
    hg = np.array([float(x) for x in HG.h_values])
    s = 2 * hg - 1
    D = D_from_s(s)
    print(f"  [1] PLATO de Haugland em termos de D_k (contagem de discordancia)")
    print(f"      D_k = {D[2]:.8f} constante em k=2..18  (= m*N = {0.380926853*N:.8f})")
    print(f"      valores distintos na janela: {len(set(np.round(D[2:19],10)))}")
    print()

    # ---- curva de troca: para cada largura de janela, o trade-off
    print("  [2] CURVA DE TROCA em Haugland: m_interno vs m_externo por largura W")
    print(f"      {'Wmax':>5} {'m interno':>12} {'m externo':>12} {'max':>12} {'lag ext':>8}")
    curva = []
    for Wmax in (4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 30, 35, 40):
        W = list(range(2, Wmax + 1))
        interno = max(D[k] / N for k in W)
        ext_vals = [(k, D[k] / N) for k in range(1, N) if k not in W]
        kx, ex = max(ext_vals, key=lambda t: t[1])
        curva.append({"Wmax": Wmax, "int": interno, "ext": ex, "lag": kx,
                      "max": max(interno, ex)})
        print(f"      {Wmax:>5} {interno:>12.9f} {ex:>12.9f} {max(interno,ex):>12.9f} {kx:>8}")
    print()

    # ---- busca estrutural em {-1,+1}: o plato como problema de codigos
    print("  [3] BUSCA EM {-1,+1}: quantas sequencias balanceadas tem plato plano?")
    print("      (D_k inteiro; procurar D_k = const em janela por recozimento em +-1)")
    rng = np.random.default_rng(2024)
    melhor01 = (9.0, None)
    for rein in range(6):
        sv = np.r_[np.ones(N // 2), -np.ones(N - N // 2)]
        rng.shuffle(sv)
        cur = max(D_from_s(sv)) / N
        T = 0.02
        for it in range(6000):
            i, j = rng.integers(0, N, 2)
            if sv[i] == sv[j]:
                continue
            sv2 = sv.copy()
            sv2[i], sv2[j] = sv2[j], sv2[i]
            novo = max(D_from_s(sv2)) / N
            if novo < cur or rng.random() < np.exp(-(novo - cur) / T):
                sv, cur = sv2, novo
            T *= 0.9995
        h = continua_de_01(sv)
        b, inte, exte = avalia(h, N, list(range(2, 19)))
        if b is not None and b < melhor01[0]:
            melhor01 = (b, sv.copy())
        print(f"      rein {rein}: 0/1 bound={cur:.9f} -> continuo={b if b else 0:.9f} "
              f"(int={inte:.6f} ext={exte:.6f})" if b else f"      rein {rein}: {cur:.9f}")
    print()
    if melhor01[1] is not None:
        print(f"      MELHOR 0/1 -> continuo: {melhor01[0]:.9f}  "
              f"(Haugland 0.380926853, delta {melhor01[0]-0.380926853:+.3e})")
        s01 = melhor01[1]
        D01 = D_from_s(s01)
        print(f"      D_k/ N em k=2..12: {[round(D01[k]/N,6) for k in range(2,13)]}")
    print()

    print("=" * 100)
    print("  Leitura da curva: se m_externo sobe monotonicamente quando Wmax cai,")
    print("  Haugland (Wmax=18) esta' no joelho e nao ha' ganho andando na curva.")
    print("  Se houver regiao onde max(interno,externo) < 0.380926853, ha' ganho.")
    print("=" * 100)

    os.makedirs("results", exist_ok=True)
    json.dump({"identidade_erro": p, "curva": curva,
               "melhor01": melhor01[0] if melhor01[1] is not None else None},
              open("results/overlap_curva_troca.json", "w"), indent=1)
    print("\n  gravado: results/overlap_curva_troca.json")


if __name__ == "__main__":
    main()
