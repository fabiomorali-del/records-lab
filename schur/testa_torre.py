"""TESTE DECISIVO: o certificado schur-9 e' o schur-8 MULTIPLICADO por u mod M?

A construcao de torre documentada no certificado de schur-8 diz:

  "A level with modulus N = 3M + r takes the coloring c of 1,...,M-1 of the level
   below (sum-free modulo M), starts from x -> c(ux mod M) on 1,...,M-1, puts a
   new color from M on, and looks for a transition zone of length r by local
   search on the S-template conditions"

Niveis conhecidos:
  nivel 6: M =   529, coloring de 1.. 528
  nivel 7: M =  1751, coloring de 1..1750   (1751 = 3*529 + 164)
  nivel 8: M =  5846, coloring de 1..5845   (5846 = 3*1751 + 593)   <- schur-8
  nivel 9: M = 18920, coloring de 1..18919  (18920 = 3*5846 + 1382) <- schur-9

HIPOTESE: existe u (unidade mod 5846) e uma permutacao de cores pi tal que
    c9(x) = pi( c8( u*x mod 5846 ) )   para todo x em 1..5845

TESTE (invariante a permutacao de rotulos -- so' usa IGUALDADE de cores):
    se c9(x) == c9(y) entao c8(ux) == c8(uy)
Isso vale para QUALQUER pi, porque pi e' injetora. Portanto o teste nao depende
de descobrir a permutacao.

Custo: ~2,3e6 operacoes para varrer todos os u. Se nenhum u passar, a hipotese
de torre multiplicativa esta' REFUTADA para este par de certificados, e o
certificado de Amaru nao e' uma extensao do de Claude.

IMPORTANTE: este teste pode falhar. Se falhar, reporto o fracasso, nao invento
uma historia.
"""
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).parent


def carrega(nome):
    t = "".join((AQUI / nome).read_text().split())
    return [int(c) for c in t if c.isdigit()]


def main():
    c8 = carrega("schur-8-lower-5845.txt")
    c9 = carrega("schur-9-lower-18920.txt")
    M8 = 5846
    assert len(c8) == 5845, len(c8)
    assert len(c9) == 18920, len(c9)

    print("=" * 74)
    print("TESTE DA TORRE MULTIPLICATIVA: c9(x) = pi(c8(u*x mod 5846)) ?")
    print("=" * 74)
    print(f"  c8: {len(c8):,} posicoes, cores {min(c8)}..{max(c8)}")
    print(f"  c9: {len(c9):,} posicoes, cores {min(c9)}..{max(c9)}")
    print(f"  M8 = {M8},  18920 = 3*{M8} + {18920 - 3*M8}")

    # --- amostra de pares (x,y) com c9(x)==c9(y), ambos em 1..5845 -------
    grupos = defaultdict(list)
    for x in range(1, 5846):
        grupos[c9[x - 1]].append(x)
    rng = random.Random(7)
    pares = []
    for cor, lst in sorted(grupos.items()):
        if len(lst) < 2:
            continue
        for _ in range(40):
            a, b = rng.sample(lst, 2)
            pares.append((a, b))
    print(f"\n  pares amostrados com c9(x)==c9(y): {len(pares):,}")
    print(f"  distribuicao das cores de c9 em 1..5845: "
          f"{sorted(Counter(c9[:5845]).items())}")

    # --- varrer u -------------------------------------------------------
    melhor = []
    for u in range(1, M8):
        ok = 0
        tot = 0
        for a, b in pares:
            va = (u * a) % M8
            vb = (u * b) % M8
            if va == 0 or vb == 0:
                continue
            tot += 1
            if c8[va - 1] == c8[vb - 1]:
                ok += 1
        if tot >= len(pares) * 0.8:
            frac = ok / tot
            melhor.append((frac, u, tot))
    melhor.sort(reverse=True)

    print(f"\n  top 8 candidatos (fracao de pares preservados):")
    for frac, u, tot in melhor[:8]:
        print(f"    u = {u:>5}  fracao = {frac:.4f}  (de {tot:,} pares)")

    if not melhor:
        print("  NENHUM candidato. Hipoteses de torre multiplicativa refutada.")
        return 1

    # --- verificar completo nos melhores ---------------------------------
    print("\n" + "=" * 74)
    print("VERIFICACAO COMPLETA dos melhores candidatos")
    print("=" * 74)
    achou = False
    for frac, u, _ in melhor[:5]:
        mapa = {}
        viol = 0
        usado9 = set()
        for x in range(1, 5846):
            v = (u * x) % M8
            if v == 0:
                continue
            a, b = c9[x - 1], c8[v - 1]
            usado9.add(a)
            if a in mapa and mapa[a] != b:
                viol += 1
            else:
                mapa[a] = b
        inj = len(set(mapa.values())) == len(mapa)
        print(f"\n  u = {u}: violacoes de funcao = {viol}, "
              f"cores de c9 cobertas = {len(usado9)}, "
              f"pi injetora = {inj}")
        print(f"    mapa c9 -> c8: {dict(sorted(mapa.items()))}")
        if viol == 0:
            achou = True
            print(f"    >>> FUNCAO PERFEITA. u = {u} define a torre.")
            # o que c9 faz DEPOIS de 5845?
            print(f"\n    cores de c9 em 5846..18920:")
            faixas = []
            ini = 5846
            for i in range(5846, 18921):
                c = c9[i - 1]
                if i < 18920 and c9[i] == c:
                    continue
                faixas.append((ini, i, c))
                ini = i + 1
            print(f"    numero de faixas de cor constante: {len(faixas)}")
            for a, b, c in faixas[:14]:
                print(f"      [{a:>6,}..{b:>6,}] cor {c}"
                      + (f"   (len {b-a+1:,})" if b - a > 2 else ""))
            if len(faixas) > 14:
                print(f"      ... mais {len(faixas)-14} faixas")

    if not achou:
        print("\n" + "=" * 74)
        print("VEREDITO: nenhum u da' funcao perfeita.")
        print("O certificado de schur-9 NAO e' uma multiplicacao do de schur-8.")
        print("A relacao de torre, se existe, usa outro M ou outra construcao.")
        print("=" * 74)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
