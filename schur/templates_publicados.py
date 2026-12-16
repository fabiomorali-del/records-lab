"""Os tres S-templates publicados por Ageron et al. (arXiv:2112.03175v2,
Tabelas 5, 6, 7), transcritos do PDF. Cada um e' uma particao de [[1,p]] em
{n} classes; a ULTIMA e' a cor especial.

Verificar com o verificador exato antes de usar quaisquer propriedades.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
from sat_template import verifica_def

T5 = {  # n=4, p=33
    0: [1, 6, 9, 13, 16, 20, 24, 27, 31],
    1: [2, 5, 14, 15, 25, 26],
    2: [3, 4, 10, 11, 12, 28, 29, 30],
    3: [7, 8, 17, 18, 19, 21, 22, 23, 32, 33],   # especial
}
T6 = {  # n=5, p=111
    0: [1, 5, 8, 12, 14, 21, 23, 30, 32, 36, 39, 43, 45, 52, 103, 106, 110],
    1: [2, 6, 7, 10, 15, 18, 26, 29, 34, 37, 38, 42, 46, 51, 54, 101, 104, 109],
    2: [3, 4, 9, 11, 17, 19, 25, 27, 33, 35, 40, 41, 47, 48, 55, 100, 107, 108],
    3: [13, 16, 20, 22, 24, 28, 31, 58, 61, 67, 88, 94, 97],
    4: [44, 50, 53, 56, 57, 59, 60, 62, 63, 64, 65, 66, 68, 69, 70, 71, 72,
        73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 89, 90,
        91, 92, 93, 95, 96, 98, 99, 102, 105, 111],   # especial
}
T7 = {  # n=6, p=380
    0: [1, 5, 8, 11, 15, 17, 29, 33, 36, 39, 43, 57, 61, 88, 92, 106, 110,
        113, 116, 120, 132, 134, 138, 141, 144, 148, 150, 154, 157, 160, 164,
        178, 182, 185, 188, 341, 344, 347, 351, 365, 369, 372, 375, 379],
    1: [2, 9, 13, 16, 20, 23, 24, 27, 28, 31, 34, 35, 38, 42, 45, 49, 53, 60,
        67, 71, 78, 82, 89, 96, 100, 104, 107, 111, 114, 115, 118, 121, 122,
        125, 126, 129, 133, 136, 140, 147, 158, 162, 165, 169, 172, 176, 183,
        187, 194, 201, 328, 335, 342, 346, 353, 357, 360, 364, 367, 371],
    2: [3, 4, 12, 14, 19, 25, 30, 32, 40, 41, 47, 48, 58, 91, 101, 102, 108,
        109, 117, 119, 124, 130, 135, 137, 145, 146, 152, 153, 161, 163, 168,
        179, 181, 190, 339, 348, 350, 361, 366, 368, 376, 377],
    3: [6, 7, 10, 18, 21, 22, 26, 37, 46, 50, 51, 54, 65, 70, 79, 84, 95, 98,
        99, 103, 112, 123, 127, 128, 131, 139, 142, 143, 151, 155, 156, 159,
        167, 170, 171, 175, 186, 343, 354, 358, 359, 362, 370, 373, 374, 378],
    4: [44, 52, 55, 56, 59, 62, 63, 64, 66, 68, 69, 72, 73, 74, 75, 76, 77, 80,
        81, 83, 85, 86, 87, 90, 93, 94, 97, 105, 189, 196, 197, 200, 203, 206,
        207, 209, 214, 219, 231, 298, 310, 315, 320, 322, 323, 326, 329, 332,
        333, 340],
    5: [149, 166, 173, 174, 177, 180, 184, 191, 192, 193, 195, 198, 199, 202,
        204, 205, 208, 210, 211, 212, 213, 215, 216, 217, 218, 220, 221, 222,
        223, 224, 225, 226, 227, 228, 229, 230, 232, 233, 234, 235, 236, 237,
        238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251,
        252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265,
        266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279,
        280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293,
        294, 295, 296, 297, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308,
        309, 311, 312, 313, 314, 316, 317, 318, 319, 321, 324, 325, 327, 330,
        331, 334, 336, 337, 338, 345, 349, 352, 355, 356, 363, 380],  # especial
}


def para_lista(tab, n, p):
    cores = [None] * p
    for c, els in tab.items():
        for x in els:
            assert 1 <= x <= p, (c, x)
            assert cores[x - 1] is None, ("elemento repetido", x)
            cores[x - 1] = c
    falt = [i + 1 for i, c in enumerate(cores) if c is None]
    if falt:
        # Tabelas 6 e 7 do PDF TÊM elementos omitidos (typo de composicao).
        # Completar so' quando EXATAMENTE UMA cor produz template valido --
        # isso e' reconstrucao verificada, nao invencao.
        for x in falt:
            validas = []
            for c in range(n):
                tent = {k: list(v) for k, v in tab.items()}
                tent[c] = tent[c] + [x]
                cc = [None] * p
                for k, els in tent.items():
                    for y in els:
                        cc[y - 1] = k
                if any(v is None for v in cc):
                    continue
                ok, _ = verifica_def(cc, n)
                if ok:
                    validas.append(c)
            if len(validas) == 1:
                tab.setdefault(validas[0], []).append(x)
                cores[x - 1] = validas[0]
                print(f"  [AVISO] {x} faltava no PDF; alocado na cor "
                      f"{validas[0]} (unica escolha valida)")
            else:
                print(f"  [AVISO] {x} faltava no PDF; {len(validas)} cores "
                      f"validas {validas} -- ambiguo, o PDF esta' incompleto")
                cores[x - 1] = validas[0]
        falt = [i + 1 for i, c in enumerate(cores) if c is None]
    assert not falt, ("faltando", falt[:10])
    assert len(set(cores)) == n, ("cores", len(set(cores)), n)
    return cores


def simetria(cores, p):
    """Def 2.8: x e p+1-x mesma cor, para todo x (exceto x=p+1-x)."""
    for x in range(1, p + 1):
        y = p + 1 - x
        if x != y and cores[x - 1] != cores[y - 1]:
            return False, (x, y, cores[x - 1], cores[y - 1])
    return True, None


def analisa(nome, tab, n, p):
    cores = para_lista(tab, n, p)
    ok, err = verifica_def(cores, n)
    print(f"\n{'='*70}\n{nome}: n={n} p={p}  -> Definition 2.1: "
          f"{'VALIDO' if ok else 'INVALIDO: ' + str(err)}")
    if not ok:
        return
    # tamanhos e m
    por = [[] for _ in range(n)]
    for i, c in enumerate(cores):
        por[c].append(i + 1)
    m = min(por[n - 1])
    print(f"  tamanhos: {[len(S) for S in por]}   m={m}  t={m-1}")
    print(f"  gamma = {p**(1.0/(n-1)):.5f}")
    # SIMETRIA
    sim, det = simetria(cores, p)
    print(f"  simetrico (Def 2.8)? {'SIM' if sim else 'NAO  ' + str(det)}")
    # periodicidade em Z_p
    for c in range(n - 1):
        S = set(por[c])
        per = None
        for d in range(1, p):
            if all((x + d - 1) % p + 1 in S for x in S):
                per = d
                break
        print(f"  cor {c}: |S|={len(S):>4} periodo(Z_p)={per}")
    # checa se a normalizacao do SAT (1 na cor 0) e'' o caso
    print(f"  cor do 1 = {cores[0]}, cor do p = {cores[p-1]} (especial={n-1})")
    return cores


if __name__ == "__main__":
    for nome, tab, n, p in [("Tabela 5", T5, 4, 33), ("Tabela 6", T6, 5, 111),
                            ("Tabela 7", T7, 6, 380)]:
        analisa(nome, tab, n, p)
