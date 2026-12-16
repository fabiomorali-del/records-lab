"""Código ADITIVO (F2-linear sobre F4) para K_4(6,1) + residual fiber patching.

POR QUE ESTE ALVO
  - K_4(6,1): lower 229 (Hashimoto 2026), upper 256 (TRIVIAL: regra de comprimento
    sobre K_4(5,1)=64, tabela de Keri 2011, sem letra). O upper de 256 nunca foi
    atacado por ninguém: está lá desde 2011 como o bound trivial.
  - O método que "pegamos do melhor": residual fiber patching (Hashimoto 2026)
    com subfield F2 < F4. Ele usou para q=8,9 em K_q(n,R); não usou em q=4.
  - Um código F2-linear (aditivo) de dimensão 7 em F4^6 tem 128 palavras e
    opera em 32 COSETS (2^12/2^7 = 2^5). As palavras de peso <= 1 (19 delas:
    1 + 6*3) geram no máximo 19 cosets cobertos. Sobram >= 13 cosets inteiros
    descobertos = 13*128 = 1664 palavras. O patch precisa cobrir 1664 palavras
    com bolas de raio 1 (19 cada): piso ceil(1664/19) = 88.
    128 + 88 = 216 = cota de esfera. Se achar <= 127 palavras de patch, TOTAL
    <= 255 -> MELHORA o upper bound publicado (e 229 <= K <= 255).

  NÃO É OTIMIZAÇÃO DE CÓDIGO PRONTO. É a estrutura do fórmula de cosets:
  cada palavra do patch cobre 19 palavras; 13 cosets inteiros sao alvo.

VERIFICADOR: forca bruta pura sobre os 4096 pontos, Python puro (itertools), sem
numpy. O código vencedor só é aceito se cobrir os 4096.
"""
import itertools
import sys

Q, N = 4, 6
NW = Q ** N


def digits(w):
    """F2^12 -> F4^6: cada digito e' um par de bits (0,0)=0,(0,1)=1,(1,0)=2,(1,1)=3."""
    return tuple((w >> (2 * i)) & 3 for i in range(N))


def ball(w):
    """bola de raio 1 em F4^6."""
    d = digits(w)
    out = {w}
    for i in range(N):
        for v in range(4):
            if v != d[i]:
                out.add(w ^ ((d[i] ^ v) << (2 * i)))
    return out


BALL = [None] * NW
BALLSET = [None] * NW


def build_ball_table():
    for w in range(NW):
        b = ball(w)
        BALL[w] = tuple(b)
        BALLSET[w] = frozenset(b)


def additive_span(basis):
    """Span F2 dos vetores (XOR)."""
    S = {0}
    for b in basis:
        S |= {x ^ b for x in S}
    return S


def covered_of(code):
    cov = set()
    for c in code:
        cov |= BALLSET[c]
    return cov


def greedy_patch(U, forbidden):
    """Greedy set cover sobre U com bolas de qualquer palavra fora de `forbidden`."""
    rem = set(U)
    patch = []
    while rem:
        best, bestn = None, -1
        for w in range(NW):
            if w in forbidden:
                continue
            k = len(BALLSET[w] & rem)
            if k > bestn:
                bestn, best = k, w
        if bestn <= 0:
            return None
        patch.append(best)
        rem -= BALLSET[best]
    return patch


def verify(code):
    covered = set()
    for c in code:
        covered |= BALLSET[c]
    return len(covered) == NW


def main():
    build_ball_table()
    import random
    random.seed(20261216)

    best = None
    print("=== BUSCA: codigos aditivos dim 7 (128 palavras) em F4^6")
    print("    objetivo: 128 + |patch| <= 255  (upper 256 publicado)")

    # (a) subespacos do lift de Hamming (256 palavras, F4-linear -> F2-linear)
    sys.path.insert(0, "/home/fabio/records-lab")
    from hamming_lift import hamming_code_5, lift
    c6 = lift(hamming_code_5())
    w6 = [sum(d << (2 * i) for i, d in enumerate(w)) for w in c6]
    # subespacos de dimensao 7 do span de c6
    for trial in range(60):
        basis = [random.choice(w6) for _ in range(7)]
        S = additive_span(basis)
        if len(S) != 128:
            continue
        cov = covered_of(S)
        U = set(range(NW)) - cov
        if best is None or len(U) < best[0]:
            best = (len(U), S, "sub-lift")
    print(f"  (a) sub-espacos do lift: melhor |U| = {best[0]}")

    # (b) subespacos aleatorios de F2^12 de dimensao 7
    b2 = None
    for trial in range(400):
        basis = []
        S = {0}
        while len(S) < 128:
            v = random.randrange(NW)
            S |= {x ^ v for x in S}
        if len(S) != 128:
            continue
        cov = covered_of(S)
        U = set(range(NW)) - cov
        if b2 is None or len(U) < b2[0]:
            b2 = (len(U), S, "aleatorio")
    print(f"  (b) sub-espacos aleatorios dim 7: melhor |U| = {b2[0]}")
    if b2[0] < best[0]:
        best = b2

    U_min, S, tag = best
    print(f"\n=== MELHOR CORE: |U|={U_min} ({tag}), 128 palavras")
    patch = greedy_patch(U_min and (set(range(NW)) - covered_of(S)), S)
    total = 128 + len(patch)
    print(f"  patch greedy: {len(patch)} palavras -> TOTAL {total}")
    print(f"  verificado: {verify(S | set(patch))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
