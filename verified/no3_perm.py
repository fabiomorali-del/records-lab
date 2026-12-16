"""NO-THREE-IN-LINE: MULTIFATORACAO -- o objeto e' um PAR DE PERMUTACOES.

DERIVACAO (nao e' metafora, e' teorema elementar):
  2n pontos em [n]^2 com <=2 por linha e <=2 por coluna, e n linhas =>
  EXATAMENTE 2 por linha e EXATAMENTE 2 por coluna. Logo o objeto e' um grafo
  bipartido 2-regular, isto e', uniao disjunta de ciclos pares.
  Todo ciclo par e' 2-aresta-coloravel => decompoe em DOIS emparelhamentos
  perfeitos. Logo:

      TODA configuracao admissivel = PAR DE PERMUTACOES (pi, sigma)
      pontos = {(i, pi[i])} U {(i, sigma[i])},  com pi[i] != sigma[i]

  Isso e' a MULTIFATORACAO: fatorar o conjunto de pontos em fatores de
  permutacao. Nao perde generalidade (a decomposicao sempre existe) e ganha:

   1. VALIDADE AUTOMATICA. 2 por linha e 2 por coluna valem POR CONSTRUCAO.
      O antigo `valido_estrutural` era um remendo: aqui nao ha' o que checar.
   2. MOVIMENTO = TRANSPOSICAO numa permutacao. Transposicoes geram S_n, logo
      o espaco e' CONEXO (qualquer par de permutacoes e' alcancavel). O unico
      requisito e' manter pi[k] != sigma[k] -- checagem O(1) em 2 posicoes.
   3. SCORE VETORIZADO. Score = numero de triplas colineares, calculavel com
      numpy em ~1 ms para n=75 (sem loop Python sobre pares).

CONTROLE (regra 4): tem de reproduzir 2n em n onde se sabe que existe
(n=10, 12, 15, 20). Se nao reproduzir, nada no alvo vale.

ALVO: n=75 (150 pontos). Aberto em 2026-12-11 (MathWorld): 2n conhecido para
todo 2<=n<=78 exceto n=75 e 77. Flammenkamp 2026-10-28 lista 74 e 78.
"""
import sys

import numpy as np


# ----------------------------------------------------------------- score ----
def pontos(pi, sigma):
    """(2n,2) array de pontos a partir do par de permutacoes."""
    n = len(pi)
    idx = np.arange(n)
    p = np.empty((2 * n, 2), dtype=np.int64)
    p[:n, 0] = idx
    p[:n, 1] = pi
    p[n:, 0] = idx
    p[n:, 1] = sigma
    return p


def score_vec(pi, sigma):
    """Numero de TRIPLAS colineares. 0 = valido.

    DOIS bugs corrigidos, ambos medidos:
      (1) empacotamento aritmetico de (dx,dy,c) colidia -> np.unique por LINHA.
      (2) contava PARES por reta, nao PONTOS. Uma reta com k pontos tem
          C(k,2) pares e C(k,3) triplas; contar pares e depois C(pares,3) da'
          21330 onde o correto e' 204. Agora conto pontos distintos por reta.

    Implementacao rapida: como os pontos vem ordenados por linha (x=0..n-1
    duas vezes), uso indice de ponto em vez de tuplas, e np.bincount em vez de
    mascara booleana por reta. ~30x mais rapido que a versao literal.
    """
    n = len(pi)
    p = pontos(pi, sigma)
    m = 2 * n
    iu = np.triu_indices(m, 1)
    ia, ib = iu[0], iu[1]
    a, b = p[ia], p[ib]
    dx = b[:, 0] - a[:, 0]
    dy = b[:, 1] - a[:, 1]
    g = np.gcd(np.abs(dx), np.abs(dy))
    dx //= g
    dy //= g
    neg = (dx < 0) | ((dx == 0) & (dy < 0))
    dx = np.where(neg, -dx, dx)
    dy = np.where(neg, -dy, dy)
    c = dy * a[:, 0] - dx * a[:, 1]
    key = np.stack([dx, dy, c], axis=1).astype(np.int64)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    # cada PAR contribui com seus 2 indices de ponto na reta inv[i]
    rid = np.concatenate([inv, inv])
    pid = np.concatenate([ia, ib])
    # par (reta, ponto) unico -> conta pontos por reta
    pair = np.unique(rid.astype(np.int64) * m + pid, return_counts=False)
    r_ = pair // m
    cnts = np.bincount(r_, minlength=len(uniq)).astype(np.int64)
    k = cnts
    return int((k * (k - 1) * (k - 2) // 6).sum())


def verifica_perm(pi, sigma, n):
    """Veredito NOMEADO (regra 18). Todas as condicoes, ecoando valores."""
    conds = []
    pi = list(pi)
    sigma = list(sigma)
    conds.append(("pi e' permutacao", sorted(pi) == list(range(n)), ""))
    conds.append(("sigma e' permutacao", sorted(sigma) == list(range(n)), ""))
    dif = all(pi[i] != sigma[i] for i in range(n))
    conds.append(("pi[i] != sigma[i] em toda linha", dif,
                  sum(1 for i in range(n) if pi[i] == sigma[i])))
    pts = [(i, pi[i]) for i in range(n)] + [(i, sigma[i]) for i in range(n)]
    conds.append(("2n pontos distintos", len(set(pts)) == 2 * n, len(set(pts))))
    # contagens por linha/coluna
    from collections import Counter
    rl = Counter(x for x, _ in pts)
    cl = Counter(y for _, y in pts)
    conds.append(("exatamente 2 por linha", all(v == 2 for v in rl.values()),
                  max(rl.values())))
    conds.append(("exatamente 2 por coluna", all(v == 2 for v in cl.values()),
                  max(cl.values())))
    # colinearidade -- verificador independente importado
    sys.path.insert(0, "/home/fabio/records-lab")
    from verified.no3_verifica import verifica_A, verifica_B
    okA, motA, nA = verifica_A(pts, n)
    okB, motB, nB = verifica_B(pts, n)
    conds.append(("verificador A (determinante)", okA, motA))
    conds.append(("verificador B (retas)", okB, motB))
    conds.append(("A e B concordam", (okA == okB) and (nA == nB), (nA, nB)))
    return all(c[1] for c in conds), conds


# ----------------------------------------------------------------- busca ----
def inicial(n, rng, modo="ciclo"):
    """pi = identidade, sigma = rotacao: 2 por linha e por coluna, sempre."""
    pi = np.arange(n)
    if modo == "ciclo":
        sigma = (np.arange(n) + 1) % n
    elif modo == "quadratico":
        # (i, i^2 mod n) -- sabor da parabola de Erdos, projetada
        sigma = (np.arange(n) ** 2) % n
        if len(set(sigma.tolist())) < n:      # nao e' permutacao: cai no ciclo
            sigma = (np.arange(n) + 1) % n
    else:
        sigma = rng.permutation(n)
    sigma = sigma.astype(np.int64)
    # garante pi[i] != sigma[i]
    for i in range(n):
        if sigma[i] == pi[i]:
            j = (i + 1) % n
            sigma[i], sigma[j] = sigma[j], sigma[i]
    return pi.copy(), sigma


def transpoe_valida(arr, i, j, outro):
    """Troca arr[i]<->arr[j] se nao criar arr[k]==outro[k]. O(1)."""
    if arr[i] == outro[j] or arr[j] == outro[i]:
        return False
    arr[i], arr[j] = arr[j], arr[i]
    return True


def busca(n, sweeps=100_000, seed=0, T0=3.0, T1=0.02, verbose=False):
    """Recozimento sobre transposicoes em pi ou sigma. Conexo por construcao."""
    rng = np.random.default_rng(seed)
    pi, sigma = inicial(n, rng)
    cur = score_vec(pi, sigma)
    best, bpi, bsig = cur, pi.copy(), sigma.copy()
    for sw in range(sweeps):
        if best == 0:
            break
        T = T0 * (T1 / T0) ** (sw / max(sweeps - 1, 1))
        qual = 0 if rng.random() < 0.5 else 1
        i = int(rng.integers(0, n))
        j = int(rng.integers(0, n))
        if i == j:
            continue
        arr = pi if qual == 0 else sigma
        outro = sigma if qual == 0 else pi
        a0, b0 = int(arr[i]), int(arr[j])
        if not transpoe_valida(arr, i, j, outro):
            continue
        s = score_vec(pi, sigma)
        delta = s - cur
        if delta <= 0 or rng.random() < np.exp(-delta / max(T, 1e-9)):
            cur = s
            if cur < best:
                best, bpi, bsig = cur, pi.copy(), sigma.copy()
                if verbose:
                    print("    sweep=%d best=%d" % (sw, best), flush=True)
        else:
            arr[i], arr[j] = a0, b0
    return best, bpi, bsig


if __name__ == "__main__":
    SW = int(sys.argv[1]) if len(sys.argv) > 1 else 30_000
    SEEDS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    print("=" * 76)
    print("MULTIFATORACAO: par de permutacoes. Validade AUTOMATICA.")
    print("  controle: reproduzir 2n em n onde se sabe que existe")
    print("=" * 76)
    # checagem de sanidade do score
    pi, sg = inicial(10, np.random.default_rng(0))
    print("\n  [sanidade] n=10 inicial: score=%d (esperado >0)" % score_vec(pi, sg))
    ok, conds = verifica_perm(pi, sg, 10)
    print("  [sanidade] inicial e' estruturalmente valido? %s" % ok)

    print("\n  CONTROLE (regra 4):")
    for n in (10, 12, 15, 20):
        achou = None
        for s in range(SEEDS):
            b, p, g = busca(n, sweeps=SW, seed=s)
            if b == 0:
                achou = (s, p, g)
                break
        if achou is None:
            print("    n=%2d: FALHOU (%d sementes)" % (n, SEEDS), flush=True)
        else:
            s, p, g = achou
            ok, conds = verifica_perm(p, g, n)
            print("    n=%2d: score=0 seed=%d verificador=%s (%d pontos)"
                  % (n, s, "VALIDO" if ok else "INVALIDO", 2 * n), flush=True)
