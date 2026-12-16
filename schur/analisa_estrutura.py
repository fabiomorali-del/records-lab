"""ANALISE ESTRUTURAL do certificado schur-9 = 18920.

A L93 estabeleceu: o campo premia CONSTRUCAO (templates), nao busca. Antes de
tentar construir qualquer coisa, extrair a estrutura que ja' existe.

O certificado de Amaru (Synopsys) foi "found by reasoning engines and solvers" --
nao sabemos a forma. Mas podemos LER a forma:

  1. Autocorrelacao das cores: repeticoes ao longo de n indicam estrutura modular
  2. Periodo dominante (forca bruta de periodos p: quantas posicoes respeitam
     c[i] == c[i+p])
  3. Distribuicao de cores por bloco (o template classico tem blocos)
  4. "Special element" -- o menor elemento que usa a cor mais nova
  5. Como a coloracao de 8 cores se relaciona com a de 9 (torre?)

Comparo tambem com schur-8 = 5845 (Claude) e com a coloracao de 9 cores
truncada a 5845, para ver se ha' relacao de nivel.

Tudo deterministico, sem numpy.
"""
import sys
from collections import Counter
from pathlib import Path


def carrega(cam):
    t = "".join(Path(cam).read_text().split())
    return [int(c) for c in t if c.isdigit()]


def periodos(cores, max_p=None, min_frac=0.5):
    """Periodos p onde c[i] == c[i+p] para uma fracao grande das posicoes."""
    n = len(cores)
    if max_p is None:
        max_p = min(n // 4, 3000)
    achados = []
    for p in range(1, max_p + 1):
        igual = 0
        tot = n - p
        if tot <= 0:
            break
        # amostragem densa mas limitada
        passo = 1 if tot <= 40000 else tot // 40000
        for i in range(0, tot, passo):
            if cores[i] == cores[i + p]:
                igual += 1
        frac = igual / len(range(0, tot, passo))
        if frac >= min_frac:
            achados.append((p, frac))
    achados.sort(key=lambda x: -x[1])
    return achados[:10]


def blocos(cores, tam):
    """Distribuicao de cores em blocos de tamanho fixo."""
    out = []
    for s in range(0, len(cores), tam):
        seg = cores[s:s + tam]
        if not seg:
            continue
        c = Counter(seg)
        out.append((s + 1, len(seg), c.most_common(3)))
    return out


def primeira_ocorrencia(cores):
    """Menor elemento de cada cor -- o 'special element' do template."""
    prim = {}
    for i, c in enumerate(cores):
        if c not in prim:
            prim[c] = i + 1
    return prim


def verifica_prefixo_valido(cores, k):
    """Ate' onde o prefixo continua valido? (deve ser o n inteiro)"""
    n = len(cores)
    por_cor = [[] for _ in range(k)]
    for i, c in enumerate(cores):
        por_cor[c].append(i + 1)
    primeiro_erro = None
    for cor in range(k):
        S = por_cor[cor]
        Sc = set(S)
        for ai, x in enumerate(S):
            if 2 * x <= n and (2 * x) in Sc:
                primeiro_erro = min(primeiro_erro or 10**9, 2 * x)
            for y in S[ai + 1:]:
                s = x + y
                if s > n:
                    break
                if s in Sc:
                    primeiro_erro = min(primeiro_erro or 10**9, s)
    return primeiro_erro


def main():
    cam = sys.argv[1] if len(sys.argv) > 1 else "schur/schur-9-lower-18920.txt"
    cores = carrega(cam)
    n = len(cores)
    k = max(cores) + 1
    print("=" * 72)
    print(f"ANALISE: {cam}")
    print(f"  n = {n:,}   cores = {k}")
    print("=" * 72)

    prim = primeira_ocorrencia(cores)
    print("\nMenor elemento de cada cor ('special element'):")
    for c in sorted(prim):
        print(f"  cor {c}: primeiro em {prim[c]:,}")
    especiais = sorted(prim.values())
    print(f"  -> menor elemento da cor mais alta: {prim[k-1]:,}")
    print(f"  -> {prim[k-1]/n*100:.1f}% de n")

    print("\nFrequencia por cor:")
    cnt = Counter(cores)
    for c in sorted(cnt):
        print(f"  cor {c}: {cnt[c]:>6,}  ({100*cnt[c]/n:>5.2f}%)")

    print("\nPeriodos dominantes (fracao de c[i]==c[i+p]):")
    ps = periodos(cores)
    if not ps:
        print("  nenhum periodo com >= 50% de coincidencia")
    for p, f in ps:
        print(f"  p = {p:>5,}  fracao = {f:.4f}")
        # decompor p em potencias de 3
        resto, partes = p, []
        for q in (6561, 2187, 729, 243, 81, 27, 9, 3, 1):
            if resto >= q:
                partes.append(f"{resto//q}x{q}")
                resto %= q
        if partes:
            print(f"          = {' + '.join(partes)}")

    print("\nBlocos de 243 (3^5):")
    for ini, tam, top in blocos(cores, 243)[:6]:
        print(f"  [{ini:>6,}..{ini+tam-1:>6,}] dominantes: {top}")

    # comparacao com schur-8
    print("\n" + "=" * 72)
    print("RELACAO COM schur-8 = 5845")
    print("=" * 72)
    try:
        c8 = carrega("schur/schur-8-lower-5845.txt")
    except FileNotFoundError:
        print("  (schur-8 nao encontrado)")
        return
    print(f"  schur-8: n={len(c8):,}, cores={max(c8)+1}")
    pref = cores[:len(c8)]
    igual = sum(1 for a, b in zip(pref, c8) if a == b)
    print(f"  posicoes onde as 9 cores do schur-9 (prefixo) == schur-8: "
          f"{igual:,}/{len(c8):,} ({100*igual/len(c8):.2f}%)")
    # as 8 primeiras cores do schur-9 sao as do schur-8?
    mapa = Counter()
    for a, b in zip(pref, c8):
        mapa[(a, b)] += 1
    print("  pares mais comuns (cor_9, cor_8):")
    for (a, b), c in mapa.most_common(6):
        print(f"    ({a},{b}): {c:,}")

    print(f"\n  Menor elemento de cada cor no schur-8: {primeira_ocorrencia(c8)}")


if __name__ == "__main__":
    main()
