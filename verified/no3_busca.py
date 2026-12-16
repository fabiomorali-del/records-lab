"""NO-THREE-IN-LINE: gerador estrutural + CONTROLE (regra 4).

ESTRUTURA EXPLORADA (o que torna isto viavel, nao palpite):
  2n pontos em n x n, <=2 por linha e <=2 por coluna => EXATAMENTE 2 por linha
  e 2 por coluna. Logo o objeto e' um grafo bipartido 2-regular = uniao de
  ciclos pares. Uma configuracao e' uma PERMUTACAO dupla:
      pi, sigma : linhas -> colunas, com {pi(i)} U {sigma(i)} = colunas usadas
  Representacao: para cada linha i, o par (a_i, b_i) de colunas, com a_i<b_i,
  e cada coluna aparece exatamente 2 vezes no total.

MOVIMENTO (a chave -- L188 mostrou que movimento importa mais que ponto de
partida): troca 2x2 que preserva as contagens por linha e coluna:
      (i: a,b) (j: c,d)  ->  (i: a,d) (j: c,b)
Isso e' um "switch" no grafo 2-regular. Preserva a estrutura POR CONSTRUCAO
(as contagens ficam intactas), entao nunca gera objeto invalido por linha/
coluna -- so' a colinearidade pode falhar.

CONTROLE OBRIGATORIO (regra 4): o gerador tem de reproduzir 2n em n onde se
sabe que existe (n=10, 12, 20). Se nao reproduzir, nada no alvo vale.

CUSTO DO VERIFICADOR: exato O(m^2) por reta. Para busca incremental, uso
conflito de triplas por reta com atualizacao local.
"""
import itertools
import sys

import numpy as np

sys.path.insert(0, "/home/fabio/records-lab")
from verified.no3_verifica import verifica, verifica_A, verifica_B


def retas_de(pontos):
    """Mapeia reta normalizada -> conjunto de pontos. Base do score."""
    retas = {}
    for (x1, y1), (x2, y2) in itertools.combinations(pontos, 2):
        dx, dy = x2 - x1, y2 - y1
        g = np.gcd(abs(dx), abs(dy))
        dx, dy = int(dx // g), int(dy // g)
        if dx < 0 or (dx == 0 and dy < 0):
            dx, dy = -dx, -dy
        c = dy * x1 - dx * y1
        k = (dx, dy, c)
        s = retas.get(k)
        if s is None:
            retas[k] = {(x1, y1), (x2, y2)}
        else:
            s.add((x1, y1))
            s.add((x2, y2))
    return retas


def score(pontos):
    """Numero de TRIPLAS colineares (0 = valido). Menor = melhor.

    Bug corrigido: antes eu contava RETAS com >=3 pontos, que e' inteiro
    grosseiro e produz platô de score=2 (nunca desce). Triplas dao gradiente.
    """
    retas = retas_de(pontos)
    t = 0
    for s in retas.values():
        k = len(s)
        if k >= 3:
            t += k * (k - 1) * (k - 2) // 6
    return t


def score_retas(pontos):
    """Retas com >=3 pontos. Diagnostico apenas (nao usar como objetivo)."""
    retas = retas_de(pontos)
    return sum(1 for s in retas.values() if len(s) >= 3)


def pontos_de(pares):
    """pares: lista de (a_i, b_i) por linha -> conjunto de pontos."""
    return [(i, a) for i, (a, b) in enumerate(pares)] + \
           [(i, b) for i, (a, b) in enumerate(pares)]


def valido_estrutural(pares, n):
    """Cada coluna aparece exatamente 2 vezes; a_i != b_i."""
    cnt = np.zeros(n, dtype=int)
    for a, b in pares:
        if a == b:
            return False
        cnt[a] += 1
        cnt[b] += 1
    return bool((cnt == 2).all())


def inicial_ciclos(n, rng):
    """Partida: uniao de ciclos -- pares (i, i) e (i, i+1) ciclico.
    Da' exatamente 2 por linha e 2 por coluna por construcao."""
    # linha i usa colunas i e i+1 (mod n): cada coluna j aparece em j e j-1
    return [(i, (i + 1) % n) for i in range(n)]


def switch(pares, i, j, rng):
    """Troca 2x2 que preserva contagens por linha e coluna.

    Bug corrigido: a versao anterior so' testava 2 das 4 formas de troca, o que
    confinava a busca a poucos ciclos (minimo 7 triplas em 200 passeios). As 4
    formas incluem trocar o PAR INTEIRO (a<->b), que e' o que muda a topologia.
    """
    a, b = pares[i]
    c, d = pares[j]
    opcoes = [(a, d, c, b), (a, c, d, b), (b, d, c, a), (b, c, d, a)]
    rng.shuffle(opcoes)
    for na, nb, nc, nd in opcoes:
        if na == nb or nc == nd:
            continue
        novo = list(pares)
        novo[i] = (min(na, nb), max(na, nb))
        novo[j] = (min(nc, nd), max(nc, nd))
        if valido_estrutural(novo, len(pares)):
            return novo
    return None


def busca(n, sweeps=200_000, seed=0, T0=2.0, T1=0.01, alvo=None):
    """Recozimento sobre switches. Devolve (melhor_score, melhores_pares)."""
    rng = np.random.default_rng(seed)
    pares = inicial_ciclos(n, rng)
    pts = pontos_de(pares)
    cur = score(pts)
    best, best_pares = cur, list(pares)
    for sw in range(sweeps):
        if best == 0:
            break
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        i, j = int(rng.integers(0, n)), int(rng.integers(0, n))
        if i == j:
            continue
        novo = switch(pares, i, j, rng)
        if novo is None:
            continue
        s = score(pontos_de(novo))
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T, 1e-9)):
            pares, cur = novo, s
            if cur < best:
                best, best_pares = cur, list(novo)
    return best, best_pares


if __name__ == "__main__":
    print("=" * 74)
    print("CONTROLE (regra 4): reproduzir 2n em n onde se SABE que existe?")
    print("=" * 74)
    SW = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000
    for n in (10, 12, 15, 20):
        achou = None
        for s in range(3):
            b, p = busca(n, sweeps=SW, seed=s)
            if b == 0:
                achou = (s, p)
                break
        if achou is None:
            print("  n=%2d: FALHOU (score>0 em 3 sementes)" % n, flush=True)
        else:
            s, p = achou
            pts = pontos_de(p)
            ok, conds = verifica(pts, n)
            print("  n=%2d: score=0 seed=%d  verificador=%s (%d pontos)"
                  % (n, s, "VALIDO" if ok else "INVALIDO", len(pts)), flush=True)
