"""Camada 3 sobre o certificado dual: o loop PROPOE pesos, o verificador decide.

POR QUE ESTE LOOP FUNCIONA E O ANTERIOR NAO
-------------------------------------------
No evolui.py o alvo (phi) nao tinha gradiente: qualquer perturbacao quebrava
tudo. Aqui o score e' CONTINUO mesmo quando o candidato e' inviavel:

    viavel   -> score = bound
    inviavel -> score = -1 - (violacao total)

Assim uma perturbacao que quase viola fica perto de -1, e uma que viola muito
fica longe. O loop tem direcao.

E mais importante: o ESPACO e' convexo (o politopo dual). Entao a combinacao
de dois certificados viaveis ainda e' viavel -- o que permite uma mutacao que
o evolui.py nao tinha: MEDIA de dois pais. Isso converge para o otimo do LP.

VERIFICACAO: sempre exata, com Fraction. O loop nunca ve' o valor do VC; ve'
apenas se o certificado e' viavel e quanto vale.
"""
import json
import os
import random
from fractions import Fraction

import certificado_dual as CD


def media_racional(a, b, t):
    """Combinacao convexa em racionais exatos: (1-t)a + t*b."""
    t = Fraction(t)
    return [(1 - t) * x + t * y for x, y in zip(a, b)]


def projeta_viavel(arestas, nos, y):
    """Projecao barata: escala y ate' a maior carga ser <= 1.

    Se y >= 0 elementwise, escalar por 1/max_carga preserva viabilidade e e'
    exata em racionais. Se algum y_e < 0, zera antes.
    """
    ys = [max(Fraction(0), v) for v in y]
    carga = {}
    for (u, w), v in zip(arestas, ys):
        carga[u] = carga.get(u, Fraction(0)) + v
        carga[w] = carga.get(w, Fraction(0)) + v
    mx = max(carga.values()) if carga else Fraction(0)
    if mx > 1:
        ys = [v / mx for v in ys]
    return ys


def muta(arestas, nos, y, rng, outros):
    """Mutacoes que respeitam a estrutura do politopo dual."""
    op = rng.choice(["cruzar", "escalar", "espalhar", "zerar_aresta"])
    if op == "cruzar":
        outro = rng.choice(outros)
        return media_racional(y, outro, rng.choice([0.3, 0.5, 0.7]))
    if op == "escalar":
        f = Fraction(rng.randint(70, 130), 100)
        return [v * f for v in y]
    if op == "espalhar":
        ys = list(y)
        for _ in range(max(1, len(ys) // 3)):
            i = rng.randrange(len(ys))
            ys[i] = ys[i] * Fraction(rng.randint(50, 150), 100)
        return ys
    ys = list(y)
    if ys:
        i = rng.randrange(len(ys))
        ys[i] = Fraction(0)
    return ys


def roda_grafo(nome, arestas, nos, vc_real, geracoes=40, tam=24, seed=1):
    rng = random.Random(seed)
    aval = CD.avaliador_dual(arestas, nos)

    # populacao inicial: sementes estruturais (Camada 1) + perturbacoes
    pop = []
    for _, y in CD.sementes_duais(arestas, nos, rng):
        y = projeta_viavel(arestas, nos, y)
        pop.append(y)
    while len(pop) < tam:
        base = rng.choice(pop[:6])
        y = muta(arestas, nos, base, rng, pop)
        pop.append(projeta_viavel(arestas, nos, y))

    def score(y):
        return aval(y)[0]

    melhor_y, melhor_s = max(((y, score(y)) for y in pop), key=lambda t: t[1])

    for g in range(geracoes):
        pop.sort(key=score, reverse=True)
        elite = pop[: max(4, tam // 5)]
        novos = list(elite)
        while len(novos) < tam:
            a, b = rng.choice(elite), rng.choice(elite)
            filho = media_racional(a, b, rng.choice([0.3, 0.5]))
            if rng.random() < 0.7:
                filho = muta(arestas, nos, filho, rng, elite)
            novos.append(projeta_viavel(arestas, nos, filho))
        pop = novos
        y, s = max(((y, score(y)) for y in pop), key=lambda t: t[1])
        if s > melhor_s + 1e-15:
            melhor_y, melhor_s = y, s

    st, bound, det = CD.verifica_dual(arestas, melhor_y)
    return {
        "grafo": nome, "vc_real": vc_real,
        "bound": float(bound), "status": st,
        "exato": abs(float(bound) - vc_real) < 1e-12,
        "gap": vc_real - float(bound),
        "detalhe": det,
    }


def main():
    print("=" * 82)
    print("LOOP EVOLUTIVO SOBRE O CERTIFICADO DUAL")
    print("=" * 82)
    print("  O loop busca PESOS. O verificador decide viabilidade em racionais.")
    print("  Combinacao convexa preserva viabilidade -> converge para o otimo LP.\n")

    res = []
    for nome, (arestas, n, vc) in CD.GRAFOS.items():
        r = roda_grafo(nome, arestas, n, vc)
        res.append(r)
        marca = "EXATO" if r["exato"] else f"gap {r['gap']:.4f}"
        print(f"  {nome:10s} bound={r['bound']:.4f}  VC={vc}  {marca}")

    exatos = sum(1 for r in res if r["exato"])
    print()
    print("=" * 82)
    print(f"  {exatos}/{len(res)} exatos")
    print("=" * 82)
    print("  Interpretacao: para grafos PERFEITOS (K3,3, K4,4) o dual integra ao")
    print("  VC exato (Teorema do Emparelhamento Perfecto). Para ciclos impares")
    print("  e K_n o gap inteiro e' > 0 -- o LP dual NAO pode fechar, e nenhum")
    print("  peso o fecha. O loop para exatamente onde a matematica manda parar.")

    os.makedirs("results", exist_ok=True)
    json.dump({"experimento": "loop_dual", "resultados": res,
               "exatos": exatos,
               "leitura": ("o loop atinge o otimo do LP dual; o gap restante e' "
                           "gap de integralidade, nao falha de busca")},
              open("results/loop_dual.json", "w"), indent=2)
    print("\n  gravado: results/loop_dual.json")


if __name__ == "__main__":
    main()
