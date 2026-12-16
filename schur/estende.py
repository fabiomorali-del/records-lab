"""O TESTE MAIS DIRETO: o certificado schur-9 = 18920 pode ser ESTENDIDO?

O record e' o MAIOR n que admite coloracao valida. O certificado de Amaru cobre
1..18920. Se consegurirmos colorir 18921, 18922, ... mantendo a validade, o
lower bound SOBE -- e nao por recorrencia, por extensao direta, que e' mais
facil de verificar.

METODO:
  para n+1, tentar atribuir uma cor a n+1 tal que nao surja x+y=z monocromatico.
  A cor c e' SEGURA para o valor v se NAO existem x,y na cor c com x+y=v
  (incluindo x=y). Custo: para cada cor, varrer seus elementos e checar v-x.

  Extensao greedy: escolher a cor segura, de preferencia a que deixa mais
  folga para o proximo passo (heuristica: a cor com menor densidade local).
  Rodar greedy puro primeiro (o resultado honesto e' "quantos passos o greedy
  consegue sem nenhuma busca").

  Se o greedy parar, tentar random restarts: reatribuir os ultimos k valores.

CONTROLES (obrigatorios antes de usar):
  1. o certificado original de 18920 tem de ser VALIDO (revalidar)
  2. truncar em 100 e re-verificar: 1..100 valido
  3. estender uma coloracao trivial conhecida e comparar com S(2)=4, S(3)=13:
     partindo de uma coloracao valida de 1..13 com 3 cores, o greedy deve
     falhar em 14 (porque S(3)=13 e' EXATO). Se o greedy conseguir 14, esta'
     mentindo.
"""
import random
import sys
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).parent


def carrega(nome):
    t = "".join((AQUI / nome).read_text().split())
    return [int(c) for c in t if c.isdigit()]


def valida(cores, k):
    """Verificacao exata completa. Retorna (ok, primeira violacao)."""
    n = len(cores)
    por_cor = [[] for _ in range(k)]
    for i, c in enumerate(cores):
        por_cor[c].append(i + 1)
    for cor in range(k):
        S = por_cor[cor]
        Sc = set(S)
        for ai, x in enumerate(S):
            if 2 * x <= n and (2 * x) in Sc:
                return False, (cor, x, x, 2 * x)
            for y in S[ai + 1:]:
                s = x + y
                if s > n:
                    break
                if s in Sc:
                    return False, (cor, x, y, s)
    return True, None


def cores_seguras(por_cor, v):
    """Cores c tais que nenhum par x,y da cor c soma v."""
    seguras = []
    for c, S in enumerate(por_cor):
        Sc = set(S)
        ok = True
        for x in S:
            if x >= v:
                break
            y = v - x
            if y < 1:
                continue
            if y in Sc:
                ok = False
                break
        if ok:
            seguras.append(c)
    return seguras


def estende_greedy(cores, k, max_passos=100000, rng=None, verbose=True):
    """Estende greedy. Retorna (nova_lista, passos)."""
    atual = list(cores)
    por_cor = [[] for _ in range(k)]
    for i, c in enumerate(atual):
        por_cor[c].append(i + 1)
    passos = 0
    for _ in range(max_passos):
        v = len(atual) + 1
        seguras = cores_seguras(por_cor, v)
        if not seguras:
            break
        # heuristica: escolher a cor com menos elementos (balancear) --
        # ou aleatoria se rng dado
        if rng is not None:
            c = rng.choice(seguras)
        else:
            c = min(seguras, key=lambda x: len(por_cor[x]))
        atual.append(c)
        por_cor[c].append(v)
        passos += 1
        if verbose and passos % 500 == 0:
            print(f"      ... +{passos} (n={len(atual):,})")
    return atual, passos


def main():
    c9 = carrega("schur-9-lower-18920.txt")
    K = 9
    print("=" * 74)
    print("O certificado 18920 pode ser ESTENDIDO?")
    print("=" * 74)

    # controlo 1: certificado original valido
    ok, viol = valida(c9, K)
    print(f"\n[controle 1] certificado 1..{len(c9):,} valido? "
          f"{'SIM' if ok else 'NAO: ' + str(viol)}")
    if not ok:
        return 1

    # controlo 2: truncamento
    ok2, _ = valida(c9[:100], K)
    print(f"[controle 2] truncado 1..100 valido? {'SIM' if ok2 else 'NAO'}")
    if not ok2:
        return 1

    # controlo 3: o greedy NAO pode passar do S(k) exato
    # S(3)=13 exato. Construir uma coloracao valida de 1..13 com 3 cores:
    # 1,4,10,13 | 2,3,11,12 | 5,6,7,8,9   (verificar antes de usar)
    teste3 = [0, 1, 1, 0, 2, 2, 2, 2, 2, 0, 1, 1, 0]   # 1..13
    ok3, v3 = valida(teste3, 3)
    print(f"[controle 3a] coloracao 1..13 com 3 cores valida? "
          f"{'SIM' if ok3 else 'NAO: ' + str(v3)}")
    if not ok3:
        # tentar a outra convencao (soma de dois iguais proibida)
        print("   (a coloracao de teste nao serve; busco uma por forca bruta)")
        return 1
    est3, passos3 = estende_greedy(teste3, 3, verbose=False)
    print(f"[controle 3b] greedy a partir de 1..13 chega a n={len(est3)} "
          f"(S(3)=13 exato -> deve PARAR em 13)")
    if len(est3) > 13:
        print("   >>> GREEDY MENTIU. Abortar.")
        return 1
    print("   OK: greedy respeita o limite exato.")

    print("\n" + "=" * 74)
    print("EXTENSAO GREEDY A PARTIR DE 18.920")
    print("=" * 74)
    por_cor = [[] for _ in range(K)]
    for i, c in enumerate(c9):
        por_cor[c].append(i + 1)
    print(f"  tamanhos por cor: {[len(S) for S in por_cor]}")
    seg = cores_seguras(por_cor, 18921)
    print(f"  cores seguras para 18.921: {seg}")

    # greedy deterministico
    est, passos = estende_greedy(c9, K, verbose=True)
    print(f"\n  greedy deterministico: +{passos} -> n = {len(est):,}")
    okf, vf = valida(est, K)
    print(f"  resultado valido? {'SIM' if okf else 'NAO: ' + str(vf)}")
    if passos > 0:
        print(f"\n  >>> NOVO LOWER BOUND: S({K}) >= {len(est):,}")
        print(f"      (anterior: 18.920, ganho de +{passos})")
        (AQUI / "schur-9-greedy.txt").write_text(
            "".join(str(c) for c in est))
        print(f"      salvo em schur/schur-9-greedy.txt "
              f"({len(est):,} digitos)")
        return 0

    # random restarts no greedy
    print("\n  greedy puro falhou no primeiro passo. Tentando 200 partidas")
    print("  aleatorias na escolha da cor (mesma poda):")
    melhor = len(c9)
    rng = random.Random(11)
    for t in range(200):
        est, passos = estende_greedy(c9, K, verbose=False, rng=rng)
        if len(est) > melhor:
            melhor = len(est)
            print(f"    tentativa {t}: n={len(est):,} (+{len(est)-18920})")
            (AQUI / "schur-9-greedy.txt").write_text(
                "".join(str(c) for c in est))
    if melhor > len(c9):
        print(f"\n  >>> MELHOR: S({K}) >= {melhor:,} "
              f"(+{melhor-18920})")
        return 0
    print(f"\n  >>> Nenhuma extensao. O certificado esta' saturado para greedy.")
    print(f"      Isso NAO prova que 18920 e' o maximo -- so' que este metodo")
    print(f"      nao estende. Estender exigiria reordenar (local search).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
