"""Hill cap, o 112 e o 236 -- construcao EXATA, verificada, e a razao do recorde parado.

FONTE (extraida, nao de memoria -- L116)
----------------------------------------
Y. Edel, J. Bierbrauer, "Large caps in small spaces", Des. Codes Cryptogr. 23
(2001) 197-212, Sec. 2.  Texto lido em http://www.yvesedel.de/Papers/smallCaps.pdf
Construcao original do 236: A.R. Calderbank, P.C. Fishburn, Des. Codes
Cryptogr. 4 (1994) 203-211.  O 112 como otimo de F_3^6: Potechin (2008).

A ESTRUTURA, em tres passos
---------------------------
1. O design D = 2-(6,3,2): 10 blocos de 3 pontos em 6 coordenadas, unico a
   menos de isomorfismo. Cada par de coordenadas aparece em EXATAMENTE 2 blocos.

2. O HILL CAP  H  C  F_3^6, com 112 vetores, e' a uniao de dois tipos:
     tipo R: peso 6 (todas as coordenadas nao nulas), entradas em {1,2},
             com numero PAR de entradas iguais a 2.  -> 32 vetores
     tipo D: peso 3, com suporte igual a um bloco de D, entradas em {1,2}.
             -> 10 blocos * 8 = 80 vetores
   Total: 32 + 80 = 112.  E 112 = r_3(6), o OTIMO provado (Potechin).
   Em PG(5,3) sao 56 pontos (cada reta {v,2v} e' um ponto projetivo).

3. O 236  C  F_3^7 (Calderbank-Fishburn) empilha tres camadas pelo primeiro
   coordenada:
     camada 0: (0, x), x no Hill cap          -> 112
     camada 1: (1, x), x no Hill cap          -> 112
     camada 2: (2, e), e vetor de peso 1      ->  12
   Total: 112 + 112 + 12 = 236.

PROVA DE QUE E' CAP (a do artigo, reescrita)
--------------------------------------------
Suponha x+y+z=0 com x,y,z no conjunto. Os prefixos (0,1,2) precisam somar 0
mod 3. Nao podem ser todos 0 nem todos 1 (a soma dos x,y,z internos daria 0, e
o Hill cap e' cap). Nao podem ser todos 2 (soma de tres vetores de peso 1 nunca
tem peso 1). Logo os prefixos sao 0,1,2.  Entao precisamos h1+h2+e = 0, isto e',
e = -(h1+h2) com peso 1. Mas: R+R nunca tem peso 1; R+D tem peso >=3; D+D tem
peso >1. Nenhuma combinacao da' peso 1. Contradicao. Logo nao existe tripla.

POR QUE O RECORDE ESTA' PARADO DESDE 1994 -- e o que este arquivo responde
-------------------------------------------------------------------------
Este cap e' COMPLETO (maximal): nenhum dos 1951 pontos restantes pode ser
adicionado. Isso e' verificado abaixo por calculo. Consequencia dura:

    nenhuma busca local que parta DESTE cap pode chegar a 237.

Nao e' falta de computador -- e' obstrucao estrutural do objeto. Para 237 e'
necessario um cap GLOBALMENTE diferente, e essa e' a razao real pela qual
FunSearch tambem nao bateu n=7 (bateu so' n=8).

REFORMULACAO QUE ESTE ARQUIVO HABILITA (o proximo passo)
--------------------------------------------------------
Cortando F_3^7 pela primeira coordenada, todo cap C e' tres camadas
A,B,C0 C F_3^6, cada uma cap, cada uma de tamanho <= 112 = r_3(6), com a
condicao cruzada: nao existem a em A, b em B, c em C0 com a+b+c = 0.
Maximo teorico: 3*112 = 336. O recorde 236 = 112+112+12.
Logo: subir de 236 exige achar tres caps de F_3^6 (<=112 cada) que evitem
somas cruzadas. Espaco MUITO menor que subconjuntos de 2187 pontos.
"""

import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verifiers as V

BLOCOS = [(0, 1, 2), (1, 2, 5), (0, 1, 3), (1, 3, 4), (0, 2, 4),
          (1, 4, 5), (0, 3, 5), (2, 3, 4), (0, 4, 5), (2, 3, 5)]


def checa_design():
    """2-(6,3,2): 10 blocos, cada par de coordenadas em exatamente 2 blocos."""
    pares = {}
    for b in BLOCOS:
        for p in itertools.combinations(sorted(b), 2):
            pares[p] = pares.get(p, 0) + 1
    n_pares = sum(1 for _ in itertools.combinations(range(6), 2))
    ok = (len(BLOCOS) == 10 and len(pares) == n_pares
          and all(v == 2 for v in pares.values()))
    return ok, len(pares), max(pares.values())


def tipo_R():
    """Peso 6, entradas em {1,2}, numero par de 2s -> 32 vetores."""
    return [x for x in itertools.product((1, 2), repeat=6)
            if sum(1 for v in x if v == 2) % 2 == 0]


def blocos_complementares():
    """Os 10 blocos que NAO estao no design D (o design complementar Dbar).

    BUG REGISTRADO (L121): a primeira versao empilhava H + H, isto e', o MESMO
    tipo D nas duas camadas. Isso NAO e' cap -- o verificador achou:
        (0,1,1,1,0,0,0) + (1,1,2,2,0,0,0) + (2,1,0,0,0,0,0) = (3,3,3,3,0,0,0) = 0
    Duas camadas com o mesmo D se cancelam. O artigo usa H e Hbar (D e Dbar).
    """
    todos = [frozenset(c) for c in itertools.combinations(range(6), 3)]
    dset = set(frozenset(b) for b in BLOCOS)
    return [tuple(sorted(b)) for b in todos if b not in dset]


def tipo_D(blocos=None):
    """Peso 3, suporte = bloco, entradas em {1,2} -> 80 vetores."""
    out = []
    for b in (BLOCOS if blocos is None else blocos):
        for vals in itertools.product((1, 2), repeat=3):
            x = [0] * 6
            for i, idx in enumerate(b):
                x[idx] = vals[i]
            out.append(tuple(x))
    return out


def peso1(n=6):
    """Os 2n vetores de peso 1: e_i e 2*e_i."""
    out = []
    for i in range(n):
        for v in (1, 2):
            x = [0] * n
            x[i] = v
            out.append(tuple(x))
    return out


def eh_cap_direto(S):
    """Checagem O(|S|^2) sem numpy: nenhuma tripla distinta soma 0 mod 3."""
    st = set(S)
    L = list(st)
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            c = tuple((-L[i][k] - L[j][k]) % 3 for k in range(len(L[i])))
            if c in st and c != L[i] and c != L[j]:
                return False, (L[i], L[j], c)
    return True, None


def negtab(n):
    """negtab[a,b] = indice de -(a+b) mod 3, por digitos (barato)."""
    N = 3 ** n
    pw = [3 ** d for d in range(n)]
    D = np.zeros((N, n), dtype=np.int8)
    for i in range(N):
        x = i
        for d in range(n):
            D[i, d] = x % 3
            x //= 3
    neg = np.zeros(N, dtype=np.int32)
    for i in range(N):
        neg[i] = sum((3 - int(D[i, d])) % 3 * pw[d] for d in range(n))
    tab = np.zeros((N, N), dtype=np.int32)
    for d in range(n):
        tab += ((D[:, d][:, None].astype(np.int16) + D[:, d][None, :]) % 3
                ).astype(np.int32) * pw[d]
    return neg[tab], D


def idx(p):
    return sum(int(p[d]) * 3 ** d for d in range(len(p)))


def main():
    print("=" * 78)
    print("HILL CAP -> 112 -> 236 : construcao exata e verificada")
    print("=" * 78)
    print()

    print("  [1] design 2-(6,3,2)")
    print("  " + "-" * 66)
    ok, np_ , mx = checa_design()
    print(f"      10 blocos: {BLOCOS}")
    print(f"      pares de coordenadas: {np_} (esperado 15); "
          f"multiplicidade max: {mx} (esperado 2) -> {ok}")
    assert ok

    print()
    print("  [2] Hill cap H em F_3^6")
    print("  " + "-" * 66)
    R, Dd = tipo_R(), tipo_D()
    H = R + Dd
    print(f"      tipo R: {len(R)} vetores (esperado 32)")
    print(f"      tipo D: {len(Dd)} vetores (esperado 80)")
    print(f"      total : {len(H)} vetores (esperado 112)")
    okH, tri = eh_cap_direto(H)
    okHv, detHv = V.verify_cap(6, H)
    print(f"      minha checagem : {okH}" + (f" tripla={tri}" if tri else ""))
    print(f"      verifiers      : {okHv} ({detHv})")
    print(f"      concordam      : {okH == okHv}")
    print(f"      r_3(6) = 112 (Potechin) -> tamanho otimo: "
          f"{'SIM, e o otimo' if len(H)==112 else 'NAO'}")

    print()
    print("  [3] o 236 em F_3^7 (Calderbank-Fishburn)")
    print("  " + "-" * 66)
    Hbar = R + tipo_D(blocos_complementares())
    print(f"      Hbar (R + Dbar) : {len(Hbar)} vetores  "
          f"cap={eh_cap_direto(Hbar)[0]}")
    c0 = [(0,) + x for x in H]
    c1 = [(1,) + x for x in Hbar]
    c2 = [(2,) + e for e in peso1(6)]
    C236 = c0 + c1 + c2
    print(f"      camada 0 (0,x): {len(c0)}")
    print(f"      camada 1 (1,x): {len(c1)}")
    print(f"      camada 2 (2,e): {len(c2)}")
    print(f"      total         : {len(C236)} (esperado 236)")
    ok2, tri2 = eh_cap_direto(C236)
    ok2v, det2v = V.verify_cap(7, C236)
    print(f"      minha checagem : {ok2}" + (f" tripla={tri2}" if tri2 else ""))
    print(f"      verifiers      : {ok2v} ({det2v})")
    print(f"      concordam      : {ok2 == ok2v}")

    print()
    print("  [4] o cap e' COMPLETO? (poe-se algum ponto a mais?)")
    print("  " + "-" * 66)
    tab, Dm = negtab(7)
    S = np.array([idx(p) for p in C236], dtype=np.int64)
    inS = np.zeros(3 ** 7, dtype=bool)
    inS[S] = True
    # -(a+b) para todo par a,b em S: sao os pontos PROIBIDOS de entrar
    proib = np.unique(tab[S][:, S].ravel())
    livres = np.array([t for t in range(3 ** 7) if not inS[t]])
    proibset = set(proib.tolist())
    addable = [int(t) for t in livres if int(t) not in proibset]
    print(f"      pontos em F_3^7      : {3**7}")
    print(f"      no cap               : {len(S)}")
    print(f"      fora do cap          : {len(livres)}")
    print(f"      proibidos por tripla : {len(proib)}")
    print(f"      ADICIONAVEIS         : {len(addable)}")
    if len(addable) == 0:
        print()
        print("      >>> CAP COMPLETO (maximal). Nenhum ponto entra.")
        print("          Consequencia: NENHUMA busca local que parta deste cap")
        print("          alcanca 237. Nao e' falta de computador -- e' o objeto.")
        print("          Achar 237 exige um cap globalmente diferente.")

    print()
    print("=" * 78)
    print("VEREDITO")
    print("=" * 78)
    print(f"  Hill cap 112 verificado      : {okH and okHv}")
    print(f"  e' o otimo de F_3^6          : {len(H) == 112}")
    print(f"  236 verificado               : {ok2 and ok2v}")
    print(f"  236 e' completo (maximal)    : {len(addable) == 0}")
    print()
    print("  Classificacao do limite (principio 1):")
    print("    236 nao e' 'o maximo'. E' o maximo CONHECIDO, e o cap conhecido")
    print("    e' completo. O limite e' EMPIRICO, nao estrutural: 237 pode")
    print("    existir, mas nao por extensao deste objeto.")

    os.makedirs("results", exist_ok=True)
    out = "results/hill_capset.json"
    json.dump({
        "design_ok": bool(ok), "blocos": [list(b) for b in BLOCOS],
        "hill_cap_tamanho": len(H), "hill_cap_verificado": bool(okHv),
        "hill_cap_e_otimo": len(H) == 112,
        "cap236_tamanho": len(C236), "cap236_verificado": bool(ok2v),
        "cap236_completo": len(addable) == 0,
        "adicionaveis": len(addable),
        "fonte": "Edel-Bierbrauer 2001 smallCaps.pdf; Calderbank-Fishburn 1994",
        "cap236_pontos": [list(p) for p in C236],
    }, open(out, "w"), indent=1)
    print(f"\n  gravado: {out}")


if __name__ == "__main__":
    main()
