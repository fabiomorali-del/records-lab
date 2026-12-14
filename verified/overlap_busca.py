"""Busca C5 -- passo de funcao (step function), fitness VERIFICADO exato.

ESTRATEGIA, e o que a literatura diz funcionar
----------------------------------------------
A familia que bateu o recorde 5 vezes em 2026 e' FUNCAO DEGRAU: n bins,
h_i em [0,1], sum h_i = n/2, e
    bound = 1 - (2/n) * min_k A_k,   A_k = sum_i h_i h_{i+k}
Diminuir `bound` = maximizar `min_k A_k` (a autocorrelacao MINIMA -- pior lag).

AlphaEvolve e os sucessores usam degrau + otimizacao continua. O ganho deles em
relacao a Haugland e' 3e-6 a 5e-5 -- QUARTA/QUINTA casa, nao revolucao.

CONTROLE: h_i = 1/2 reproduz o bound trivial 1/2 EXATAMENTE (verified na
rodada anterior, n=2..100). Se este arquivo nao reproduzir isso com o fitness,
o fitness esta errado.

O QUE ESTE ARQUIVO NAO E'
-------------------------
Nao e' busca de ponto dual (o lado do LOWER bound). Este e' o upper side, cujo
certificado e' a propria funcao degrau -- por isso verificacao e' O(n^2) racional.

BUSCA
-----
  coordenada a coordenada com passo racional, restrito a sum h_i = n/2:
    aumentar h_i em d, diminuir h_j em d (par), aceitar se min_k A_k sobe.
  multi-start; n escolhido para comparar com Haugland (n=51 -> 0.380927).
"""

import json
import os
import sys
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap as OV


def min_corr(h):
    """min_k A_k. Compartilhado com a busca -- o ARBITRO e' OV.bound_exato."""
    n = len(h)
    m = None
    for k in range(n):
        s = sum(h[i] * h[(i + k) % n] for i in range(n))
        if m is None or s < m:
            m = s
    return m


def busca(n, segundos, den=20, seed=0):
    """Sobe min_k A_k por trocas de pares. Fitness = arbiter.
    Retorna (h, bound, verificado)."""
    import random
    rng = random.Random(seed)
    alvo = F(n, 2)

    def normaliza(h):
        # ajusta para sum == n/2 mexendo no maior elemento
        diff = alvo - sum(h)
        if diff == 0:
            return h
        imax = max(range(n), key=lambda i: h[i])
        h2 = list(h)
        h2[imax] = h2[imax] + diff
        if h2[imax] < 0 or h2[imax] > 1:
            return None
        return h2

    melhor_h, melhor_b, melhor_ok = None, None, False
    # candidatos iniciais: degraus aleatorios validos
    for tent in range(6):
        if tent == 0:
            h = [F(1, 2)] * n
        elif tent == 1:
            # padrao Haugland-like: alterna 1 e 0 com metade
            h = [F(1) if i % 2 == 0 else F(0) for i in range(n)]
            h = normaliza(h)
            if h is None:
                h = [F(1, 2)] * n
        else:
            h = [F(rng.randint(0, den), den) for _ in range(n)]
            h = normaliza(h)
            if h is None:
                continue
        b, m, lag, val, mot = OV.bound_exato(h)
        if not val:
            continue
        if melhor_b is None or b < melhor_b:
            melhor_h, melhor_b, melhor_ok = list(h), b, True

        import time
        t0 = time.time()
        atual, corr = list(h), min_corr(h)
        passo = F(1, 4)
        while time.time() - t0 < segundos / 6:
            melhorou = False
            for d in (passo, -passo, passo / 2, -passo / 2):
                for i in range(n):
                    for j in range(i + 1, n):
                        if d > 0:
                            if atual[i] + d > 1 or atual[j] - d < 0:
                                continue
                        else:
                            if atual[i] + d < 0 or atual[j] - d > 1:
                                continue
                        novo = list(atual)
                        novo[i] += d
                        novo[j] -= d
                        c2 = min_corr(novo)
                        if c2 > corr:
                            atual, corr = novo, c2
                            melhorou = True
            if not melhorou:
                passo = passo / 2
                if passo < F(1, 40):
                    break
        b2, m2, lag2, val2, mot2 = OV.bound_exato(atual)
        if val2 and (melhor_b is None or b2 < melhor_b):
            melhor_h, melhor_b, melhor_ok = list(atual), b2, True
    return melhor_h, melhor_b, melhor_ok


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    print("=" * 76)
    print(f"BUSCA C5 -- degrau n={n}  ({seg:.0f}s)")
    print("=" * 76)
    print("  referencia: 0.380927 (Haugland 2016, n=51) | "
          "0.3808556285 (Samar 2026)")
    print(f"  controle: h=1/2 tem de dar 1/2 exato")
    print()

    # controle explicito
    hc = [F(1, 2)] * n
    bc, mc, lagc, valc, _ = OV.bound_exato(hc)
    print(f"  [controle] h=1/2 -> bound={bc} = {float(bc):.10f} "
          f"{'OK' if valc and bc == F(1,2) else 'FALHOU'}")
    print()

    h, b, ok = busca(n, seg)
    if h is None:
        print("  nenhum ponto valido encontrado")
        return
    b2, m2, lag2, val2, mot2 = OV.bound_exato(h)
    print(f"  resultado: bound = {b2}")
    print(f"             float = {float(b2):.12f}")
    print(f"             valido (arbitro) = {val2} ({mot2})")
    print(f"             min_k A_k = {float(m2/n):.12f} (alvo ~0.3095)")
    print()
    comp = {"Haugland 2016": 0.380927, "AlphaEvolve 2025": 0.380924,
            "TTT 2026": 0.380876, "Samar 2026": 0.3808556283}
    fb = float(b2)
    for nome, ref in comp.items():
        d = fb - ref
        marca = ""
        if d < -1e-12:
            marca = " <-- MELHOR (verificar!)"
        print(f"  vs {nome:<18} {ref:.10f}  delta={d:+.3e}{marca}")

    os.makedirs("results", exist_ok=True)
    out = f"results/overlap_busca_n{n}.json"
    json.dump({"n": n, "bound": str(b2), "bound_float": fb,
               "valido": bool(val2), "min_corr_over_n": float(m2 / n),
               "h": [str(x) for x in h],
               "referencia": comp}, open(out, "w"), indent=1)
    print(f"\n  gravado: {out}")


if __name__ == "__main__":
    main()
