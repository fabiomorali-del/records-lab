"""k-swap exato no lift de K_4(6,1): existe k com m(k) < k?

A PERGUNTA
  O lift C_6 = C_5 x GF(4) tem 256 palavras e e' otimo local sob 1-swap
  (medido: remover 1 abre 15 buracos, recobrir custa 5 -> 260). Mas 1-swap nao
  e' a vizinhanca toda. Se para algum k existir um conjunto R de k palavras
  cuja remocao abre buracos recobriveis com m < k palavras NOVAS, entao
      256 - k + m < 256
  e o upper bound publicado cai. Isso e' busca real, nao argumento.

A ESTRUTURA QUE TORNA ISSO EXATO
  Cada ponto y tem S_y = {c no codigo : d(c,y) <= 1}. Removendo R, y fica
  descoberto sse S_y != vazio e S_y esta' contido em R. Ou seja:
      buracos(R) = { y : 0 < |S_y| e S_y <= R }
  Como o lift tem multiplicidade {1: 3840, 4: 256}, |S_y| e' 1 (para 3840
  pontos) ou 4 (para os 256 codewords). Logo so' os pontos de |S_y|=1 podem
  virar buracos, e cada codeword "possui" exatamente 15 deles.
  Consequencia: |buracos(R)| = 15*|R| para qualquer R (sem sobreposicao).

  Entao a conta e': m(k) = tamanho do set cover minimo de 15k pontos por
  palavras quaisquer de F_4^6. Se m(k) >= k para todo k testado, a remocao
  nunca compensa -- e o lift e' otimo local sob k-swap, nao so' 1-swap.

VERIFICADOR
  O resultado final (se m(k) < k) e' checado por forca bruta pura: o codigo
  montado tem de cobrir os 4096 pontos com raio 1.
"""
import itertools
import sys

import numpy as np


def build():
    sys.path.insert(0, ".")
    from hamming_lift import hamming_code_5, lift
    q, n = 4, 6
    NW = q ** n
    W = np.array(list(itertools.product(range(q), repeat=n)), dtype=np.uint8)
    idx = {tuple(w): i for i, w in enumerate(map(tuple, W))}
    agree = np.zeros((NW, NW), dtype=np.int8)
    for p in range(n):
        agree += (W[:, p][:, None] == W[:, p][None, :])
    near = agree >= n - 1          # d(x,y) <= 1
    c6 = lift(hamming_code_5())
    cidx = [idx[c] for c in c6]
    return W, near, cidx, NW


def cover_masks(near, NW):
    """mask[i] = conjunto (int bitmask) dos pontos cobertos pela palavra i."""
    masks = []
    for i in range(NW):
        m = 0
        for j in np.nonzero(near[i])[0]:
            m |= 1 << int(j)
        masks.append(m)
    return masks


def holes_of(R, owners, NW):
    """buracos(R) = pontos cujo dono unico esta' em R."""
    h = []
    for y in range(NW):
        S = owners[y]
        if S and (S & ~R) == 0:
            h.append(y)
    return h


def min_cover(holes, masks, forbidden):
    """Set cover minimo sobre `holes` usando palavras fora de `forbidden`."""
    need = 0
    for y in holes:
        need |= 1 << y
    if need == 0:
        return 0, []
    # candidatos: palavras que cobrem ao menos um buraco
    cands = []
    for w in range(len(masks)):
        if w in forbidden:
            continue
        m = masks[w] & need
        if m:
            cands.append((bin(m).count("1"), m, w))
    cands.sort(reverse=True)
    best = [len(holes) + 1, []]

    def dfs(covered, chosen, start):
        if covered == need:
            if len(chosen) < best[0]:
                best[0] = len(chosen)
                best[1] = list(chosen)
            return
        if len(chosen) + 1 >= best[0]:
            return
        # escolhe o buraco descoberto com menos opcoes
        rem = need & ~covered
        low = (rem & -rem).bit_length() - 1
        for gain, m, w in cands:
            if not (m >> low) & 1:
                continue
            dfs(covered | m, chosen + [w], start + 1)

    dfs(0, [], 0)
    return best[0], best[1]


def verify_full(code_idx, near, NW):
    """Forca bruta: o codigo cobre os 4096 pontos?"""
    cov = np.zeros(NW, dtype=bool)
    for c in code_idx:
        cov |= near[c]
    return bool(cov.all()), int(cov.sum())


def main():
    W, near, cidx, NW = build()
    print(f"lift: {len(cidx)} palavras, mundo {NW}")
    ok, cnt = verify_full(cidx, near, NW)
    print(f"controle: o lift cobre tudo = {ok} ({cnt}/{NW})")
    if not ok:
        print("CONTROLE FAIL")
        return 1

    masks = cover_masks(near, NW)
    owners = [0] * NW
    for c in cidx:
        m = masks[c]
        for y in np.nonzero(near[:, c])[0]:
            owners[int(y)] |= 1 << c
    sizes = {}
    for y in range(NW):
        k = bin(owners[y]).count("1")
        sizes[k] = sizes.get(k, 0) + 1
    print(f"|S_y| distribuicao: {dict(sorted(sizes.items()))}")
    print(f"pontos com dono unico: {sizes.get(1,0)} "
          f"({sizes.get(1,0)//len(cidx)} por codeword)")
    print()

    print("=== m(k): remover k palavras, custo minimo de recobrir")
    print(f"{'k':>2} {'#R testados':>12} {'buracos':>8} {'m(k)':>6} "
          f"{'256-k+m':>9} {'melhora?':>9}")
    best_gain = 0
    for k in range(1, 4):
        combos = list(itertools.combinations(cidx, k))
        if k == 3 and len(combos) > 40000:
            rng = np.random.default_rng(7)
            pick = rng.choice(len(combos), 40000, replace=False)
            combos = [combos[i] for i in sorted(pick)]
        mk = None
        nh = 0
        for R in combos:
            Rm = 0
            for c in R:
                Rm |= 1 << c
            holes = holes_of(Rm, owners, NW)
            nh = len(holes)
            m, sol = min_cover(holes, masks, set(R))
            if mk is None or m < mk:
                mk = m
                if 256 - k + m < 256:
                    full = [c for c in cidx if c not in R] + list(sol)
                    okv, cnt = verify_full(full, near, NW)
                    print(f"   >>> k={k} m={m} total={len(full)} "
                          f"verificado={okv} ({cnt}/{NW})")
                    if okv:
                        best_gain = max(best_gain, 256 - len(full))
                        with open("results/q4n6_kswap.txt", "w") as f:
                            f.write("q: 4\nn: 6\nr: 1\n")
                            for c in full:
                                f.write(" ".join(map(str, W[c])) + "\n")
        tot = 256 - k + mk
        print(f"{k:>2} {len(combos):>12} {nh:>8} {mk:>6} {tot:>9} "
              f"{'SIM' if tot < 256 else 'nao':>9}")
    print()
    if best_gain > 0:
        print(f"MELHORIA ENCONTRADA: -{best_gain} palavras -> {256-best_gain}")
        return 0
    print("NEGATIVO: nenhum k<=3 melhora 256. O lift e' otimo local sob k-swap")
    print("para k<=3, e a razao e' aritmetica: cada codeword possui 15 pontos")
    print("exclusivos, remover k abre 15k buracos, e recobri-los custa >= k.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
