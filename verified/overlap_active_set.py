"""C5 -- MEDICAO DO CONJUNTO ATIVO nos certificados reais (nosso + SOTA).

POR QUE ESTE ARQUIVO EXISTE
---------------------------
Em vez de inventar mais uma tecnica, MEDE-SE a estrutura dos certificados que
sao o estado da arte. A pergunta e' falsificavel e unica:

    Quantos lags ficam a distancia < delta do maximo?

MOTIVO: o "active-set escape" (Cumes 2026) foi publicado como 1 breakpoint
ativo contra milhares. Se os certificados de C5 tiverem ~30% dos lags quase
ativos, entao esse metodo e' o caminho OBVIO e o nosso trabalho de busca
(annealing, dirigido, LSE) estava resolvendo o sintoma errado.

FONTES MEDIDAS
--------------
  Haugland 2016 (n=51): T_k exato via nosso verificador em inteiros.
  Hallllllll/erdos36-minimum-overlap-lean4 (n=9408): bloco `events_*` do
    Data.lean, que contem os T_k exatos do certificado Lean-checked.

RESULTADO ESPERADO (registrar de qualquer forma, L117)
------------------------------------------------------
  se active-set pequeno  -> a estrutura e' de poucos lags e o escape serve
  se active-set grande   -> agua sobre area fixa: e' water-filling, e o
                            metodo tem de mudar o CONJUNTO, nao os valores
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_bulk as OB
import overlap_lift as OL

DELTAS = (1e-4, 1e-6, 1e-8, 1e-10, 1e-12)


def perfil_ativo(T, nome):
    mx = max(T.values())
    n = len(T)
    print(f"  {nome}: {n} lags, T_max = {mx:,}")
    out = {}
    for d in DELTAS:
        lim = mx * (1 - d)
        c = sum(1 for v in T.values() if v >= lim)
        out[d] = c
        print(f"    < {d:g}:  {c:>6} lags  ({c/n:6.2%})")
    # fracao de massa: os ativos capturam quanto do total?
    tot = sum(T.values())
    ativos = [v for v in T.values() if v >= mx * (1 - 1e-8)]
    print(f"    soma dos ativos / soma total: {sum(ativos)/tot:.4%}")
    return out


def main():
    print("=" * 78)
    print("C5 -- CONJUNTO ATIVO nos certificados reais")
    print("=" * 78)

    # 1) Haugland n=51
    import haugland_2016 as HG
    D = 10 ** 6
    w = OL.repara([int(round(float(x) * D)) for x in HG.h_values], 51, D)
    T = OB.fast_T(w, D)
    print("\n[1] Haugland 2016 (verificado por nos: 0.380927)")
    perfil_ativo(T, "Haugland")

    # 2) certificado Lean n=9408 (blocos events_*)
    p = "/home/fabio/.hermes/cache/scratch/c5ref/Data.lean"
    if not os.path.exists(p):
        print("\n[2] certificado Lean ausente -- pular")
        return
    s = open(p).read()
    ev = {}
    for m in re.finditer(r"def events_(\d+) : Tree :=(.*?)\n\ndef ", s, re.S):
        ev[int(m.group(1))] = [int(x) for x in
                               re.findall(r"Tree\.leaf (\d+)", m.group(2))]
    flat = []
    for k in sorted(ev):
        flat.extend(ev[k])
    T2 = {i: v for i, v in enumerate(flat)}
    print(f"\n[2] Hallllllll erdos36 lean4 (n=9408, bound < 0.38085601259)")
    prof = perfil_ativo(T2, "Lean cert")
    print("    (valor do bound nao recomputado: precisamos da escala D do")
    print("     certificado; o perfil de T_k e' independente da escala)")

    os.makedirs("results", exist_ok=True)
    json.dump({"haugland": {str(k): v for k, v in
                            perfil_ativo(T, "H").items()},
               "lean9408": {str(k): v for k, v in prof.items()}},
              open("results/overlap_active_set.json", "w"), indent=1)
    print("\n  gravado: results/overlap_active_set.json")


if __name__ == "__main__":
    main()
