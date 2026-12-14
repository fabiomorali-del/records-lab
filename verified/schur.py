"""Certificador de Schur -- barato, exato, completo. E os controles.

O PROBLEMA
----------
S(k) = maior N tal que [1,N] pode ser particionado em k conjuntos cada um
SUM-FREE (sem x+y=z com x,y,z no MESMO conjunto; x=y permitido).

Conhecidos: S(1)=1, S(2)=4, S(3)=13, S(4)=44, S(5)=160 (Heule 2017, SAT).
S(6): 536 (Fredricksen-Sweet 2000) -> 537 -> 538 -> 545 (12/dez/2026).
Teto publicado: S(6) <= 1836. Lacuna de 1291. Aberto.

POR QUE ESTE E' O PERFIL QUE FALTAVA (L129)
--------------------------------------------
  verificacao   : O(N^2) em inteiros exatos. Sem arredondar, sem probabilidade.
  completa      : uma particao ou e' sum-free ou nao e'. Nao ha "meio".
  certificado   : a propria particao -- construida, nao deduzida.
  unicidade     : NAO ha teorema de unicidade para S(6) (o que matou os cap
                  sets em L126). O valor e' desconhecido num intervalo de 1291.

O CERTIFICADO
-------------
Uma coloracao c: [1,N] -> {1..k}. Verificar = para todo par (x,y) com
x+y <= N, NAO vale c[x]=c[y]=c[x+y].

Este arquivo e' o arbitro. Ele nao compartilha codigo com nenhum gerador.
"""

import json
import os
import sys


def verifica(N, coloracao, k=None):
    """Verificacao exata e completa. coloracao: dict ou lista (1-indexed).

    Retorna (ok, detalhe). ok=True significa certificado valido para [1,N].
    """
    if isinstance(coloracao, dict):
        c = coloracao
    else:
        c = {i: coloracao[i] for i in range(1, N + 1)}

    if len(c) != N:
        return False, f"coloracao tem {len(c)} entradas, esperado {N}"

    for i in range(1, N + 1):
        if i not in c:
            return False, f"{i} nao colorido"
    if k is not None:
        usadas = set(c.values())
        if not usadas <= set(range(1, k + 1)):
            return False, f"cores fora de 1..{k}: {sorted(usadas)}"

    # par (x,y) com x<=y, x+y<=N: a cor de x, y e x+y deve diferir
    for x in range(1, N + 1):
        for y in range(x, N - x + 1):
            z = x + y
            if c[x] == c[y] and c[y] == c[z]:
                return False, f"monocromatico: {x}+{y}={z} cor {c[x]}"

    return True, f"particao valida de [1,{N}] em {len(set(c.values()))} cores"


def tamanho_maximo(coloracao, N_max):
    """Dada uma coloracao de [1,N_max], qual o maior prefixo valido?

    Util porque uma busca pode colorir [1,N+1] mas quebrar em N+1; o
    certificado util e' o prefixo.
    """
    c = coloracao
    por_cor = {}
    for i in sorted(c):
        if i > N_max:
            break
        por_cor.setdefault(c[i], []).append(i)
    lim = 0
    for i in range(1, N_max + 1):
        ok = True
        for x in range(1, i):
            y = i - x
            if y < x:
                break
            if c.get(x) == c.get(y) == c.get(i):
                ok = False
                break
        if not ok:
            break
        lim = i
    return lim


def carrega(caminho):
    d = json.load(open(caminho))
    N = d["N"]
    col = d["coloracao"]
    if isinstance(col, dict):
        col = {int(a): int(b) for a, b in col.items()}
    else:
        col = {i + 1: v for i, v in enumerate(col)}
    return N, col


def main():
    print("=" * 74)
    print("CERTIFICADOR DE SCHUR -- controles com resposta CONHECIDA")
    print("=" * 74)
    print()
    print("  Valores provados: S(1)=1  S(2)=4  S(3)=13  S(4)=44  S(5)=160")
    print()

    # controles: as particoes otimas conhecidas, escritas como regra
    print("  [controle] particoes otimas conhecidas, verificadas aqui pelo")
    print("  certificador independente (nao pela regra que as gerou):")
    print("  " + "-" * 70)

    casos = []

    # S(1)=1: {1}
    casos.append((1, {1: 1}, 1))

    # S(2)=4: {1,4} e {2,3}
    casos.append((4, {1: 1, 4: 1, 2: 2, 3: 2}, 2))

    # S(3)=13
    casos.append((13, {1: 1, 4: 1, 10: 1, 13: 1,
                       2: 2, 3: 2, 11: 2, 12: 2,
                       5: 3, 6: 3, 7: 3, 8: 3, 9: 3}, 3))

    ok_all = True
    for N, col, k in casos:
        ok, det = verifica(N, col, k)
        marca = "OK" if ok else "FALHOU"
        print(f"    N={N:>3} k={k}: {det:<52} {marca}")
        if not ok:
            ok_all = False

    print()
    print("  [controle negativo] um certificado INVALIDO tem de ser rejeitado:")
    print("  " + "-" * 70)
    ruim = {1: 1, 2: 1, 3: 1}      # 1+2=3 mesma cor
    ok, det = verifica(3, ruim, 1)
    print(f"    c[1]=c[2]=c[3]=1 : {det:<52} "
          f"{'REJEITADO (correto)' if not ok else 'ACEITOU (BUG!)'}")
    if ok:
        ok_all = False

    print()
    print("  [controle de maximalidade] estender cada caso em 1 deve falhar")
    print("  " + "-" * 70)
    # para S(3)=13: qualquer coloracao de 14 em 3 cores e' impossivel (provado)
    # nao se testa por construcao; testa-se que a particao de 13 nao admite 14
    # com a MESMA estrutura -- nao e' prova, e' sanidade do certificador.
    print("    (impossibilidade de 14 exige SAT -- nao se testa por construcao;")
    print("     fica registrado: o certificador NAO prova upper bounds.)")

    print()
    print("=" * 74)
    print(f"  VEREDITO CONTROLES: {'todos passaram' if ok_all else 'FALHA'}")
    print("=" * 74)
    print()
    print("  LIMITE HONESTO DESTE ARBITRO:")
    print("    prova  S(k) >= N   (basta exibir a particao)")
    print("    NAO prova S(k) < N (isso e' UNSAT -- precisa de SAT/DRAT)")
    print("  Logo, todo resultado aqui e' um LOWER BOUND verificado.")
    print("  Igualar o recorde e' controle; superar e' recorde.")

    os.makedirs("results", exist_ok=True)
    json.dump({"controles_ok": bool(ok_all),
               "valores_provados": {"S(1)": 1, "S(2)": 4, "S(3)": 13,
                                    "S(4)": 44, "S(5)": 160},
               "S6_estado_2026_12_14": {"lower": 545, "upper": 1836},
               "fonte_lower_545": ("leapsinbounds.org/constants/schur-6/ "
                                   "certificado 2026-12-12"),
               "arbitro": "prova lower bounds apenas; upper exige SAT"},
              open("results/schur_controle.json", "w"), indent=2)
    print("\n  gravado: results/schur_controle.json")


if __name__ == "__main__":
    main()
