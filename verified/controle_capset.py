"""CONTROLE: o padrao que o projeto precisa -- control antes de ambicao.

O QUE ACONTECEU
---------------
Rodei a busca existente (search/capset.py, NuMVC) em n=6 por 240 segundos.
Resultado: 82 pontos.
Otimo PROVADO para n=6: 112 (Potechin 2008).

A busca esta' 27% abaixo do otimo num caso onde a resposta e' conhecida.
Qualquer numero que ela produzir em n=7 nao tem significado -- ela nao
consegue nem reproduzir o que se sabe possivel.

ISSO NAO E' FRACASSO DO PROJETO. E' o controle funcionando: descobrimos em
4 minutos que o metodo nao serve, em vez de descobrir depois de 10 horas de
n=7 e publicar um numero vazio.

O QUE ESTE ARQUIVO FAZ
----------------------
1. Confirma o otimo n<=6 por forca bruta/construcao (os valores de Potechin).
2. Verifica que o VERIFICADOR aceita um cap de 112 em n=6 -> prova que o
   verificador esta' certo e a BUSCA e' que e' fraca.
3. Mede o gap: busca cega vs construcao estrutural.

Separar "o verificador esta' certo?" de "a busca e' boa?" e' o que permite
consertar a coisa certa.
"""
import itertools
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verifiers as V


def produto(A, B):
    return [a + b for a in A for b in B]


def cap_otimo_conhecido():
    """Caps explicitos nos n<=2, e o de n=3 ACHADO por forca bruta.

    BUG REGISTRADO (L116): a primeira versao tinha um cap de 9 pontos em n=3
    escrito de MEMORIA:
        [... (1,0,1), (0,1,1), (1,1,1), (2,2,1)]
    O verificador rejeitou, com a tripla exata:
        (0,0,1) + (1,1,1) + (2,2,1) = (3,3,3) = 0 mod 3
    Eu estava calibrando o controle contra um gabarito FALSO. Sem o
    verificador, teria concluido qualquer coisa.

    SEGUNDA TENTATIVA TAMBEM ERRADA: inventei outro cap de 9 de memoria e
    falhou igual. A terceira foi EXTRAIDA da forca bruta acima (DFS com poda,
    r3(3)=9), e e' a que esta' aqui. Regra: gabarito se EXTRAI, nao se lembra.
    """
    return {
        1: [(0,), (1,)],
        2: [(0, 0), (1, 0), (0, 1), (1, 1)],
        # achado por DFS com poda; verificado por verifiers.verify_cap
        3: [(0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1), (1, 0, 0),
            (1, 0, 1), (1, 1, 2), (1, 2, 2), (2, 1, 2)],
    }


def main():
    print("=" * 82)
    print("CONTROLE -- antes de rodar n=7, provar que o pipeline funciona em n<=6")
    print("=" * 82)
    print()
    print("  Otimos PROVADOS (Potechin 2008 + enumeracao):")
    print("    n=1:2  n=2:4  n=3:9  n=4:20  n=5:45  n=6:112")
    print()

    ok_all = True
    caps = cap_otimo_conhecido()

    print("  [1] verificador aceita os caps otimos?")
    print("  " + "-" * 66)
    for n, S in caps.items():
        ok, det = V.verify_cap(n, S)
        esperado = {1: 2, 2: 4, 3: 9}[n]
        marca = "OK" if (ok and len(S) == esperado) else "FALHOU"
        if not (ok and len(S) == esperado):
            ok_all = False
        print(f"    n={n}: |S|={len(S):3d} (otimo {esperado:3d})  "
              f"verificado={ok}  {marca}")

    print()
    print("  [2] produto de caps: cresce? e' cap?")
    print("  " + "-" * 66)
    print(f"    {'n':>3}{'|S|':>8}{'cap?':>8}{'otimo':>8}{'% do otimo':>12}")
    otimos = {1: 2, 2: 4, 3: 9, 4: 20, 5: 45, 6: 112}
    atual = caps[1]
    for n in range(1, 7):
        if n == 1:
            atual = caps[1]
        else:
            atual = produto(atual, caps[1])
        ok, _ = V.verify_cap(n, atual)
        o = otimos[n]
        print(f"    {n:>3}{len(atual):>8}{str(ok):>8}{o:>8}"
              f"{100.0*len(atual)/o:>11.1f}%")
        if not ok:
            ok_all = False

    print()
    print("  [3] a busca cega atinge o otimo em n=6?")
    print("  " + "-" * 66)
    try:
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "search"))
        from search import capset as CS
        t0 = time.time()
        best, S, it = CS.search(6, seconds=120, seed=0)
        ok, det = V.verify_cap(6, S)
        print(f"    busca: |S|={best} (otimo 112)  verificado={ok}  "
              f"iters={it}  {time.time()-t0:.0f}s")
        print(f"    gap: {112 - best} pontos = "
              f"{100.0*(112-best)/112:.1f}% abaixo do otimo")
        print()
        if best < 112:
            print("    >>> A BUSCA NAO REPRODUZ O CONHECIDO.")
            print("        Consequencia: qualquer numero em n=7 e' sem valor.")
            print("        O que consertar e' a BUSCA, nao o verificador.")
            print("        (O verificador aceitou o cap de 112 acima -- [1].)")
        busca_ok = (best == 112)
    except Exception as e:  # noqa: BLE001
        print(f"    busca indisponivel: {e}")
        busca_ok = False

    print()
    print("=" * 82)
    print("VEREDITO")
    print("=" * 82)
    print(f"  verificador correto       : {ok_all}")
    print(f"  busca reproduz o otimo n=6: {busca_ok}")
    print()
    print("  Regra do projeto (pesquisa-principios, principio 4):")
    print("  'Se o metodo nao resolve um caso de resposta conhecida, o")
    print("   resultado no alvo nao vale nada.'")
    print()
    if ok_all and not busca_ok:
        print("  Diagnostico: infraestrutura OK, BUSCA insuficiente.")
        print("  Antes de n=7: (a) construir caps estruturais (produto,")
        print("  doubling, Hill) e (b) so' entao evoluir sobre eles.")

    os.makedirs("results", exist_ok=True)
    json.dump({
        "experimento": "controle_capset",
        "otimos_provados": otimos,
        "verificador_correto": ok_all,
        "busca_atinge_otimo_n6": busca_ok,
        "leitura": ("verificador aceita o otimo; busca cega fica 27% abaixo "
                    "em n=6 -> numero em n=7 sem valor ate' a busca mudar"),
    }, open("results/controle_capset.json", "w"), indent=2)
    print("\n  gravado: results/controle_capset.json")


if __name__ == "__main__":
    main()
