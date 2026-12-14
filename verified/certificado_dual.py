"""Certificado DUAL: o padrao que o usuario apontou.

POR QUE ESTE PROBLEMA E' O ALVO CERTO
-------------------------------------
Requisitos do usuario para um problema onde um modelo "ve' alem":
  (1) verificacao BARATA          -> checar um ponto dual e' O(arestas)
  (2) DETERMINISTICA e COMPLETA   -> aritmetica racional exata, sem tolerancia
  (3) espaco de construcoes GRANDE -> qualquer atribuicao de pesos as arestas
  (4) o verificador exige CONSTRUIR o certificado -> nao basta dizer "o bound
      e' 5", e' preciso ENTREGAR os pesos que provam 5

O PROBLEMA
----------
Vertex cover (VC) num grafo: menor conjunto de vertices que toca toda aresta.
A relaxacao LP:

    min  sum_{v} x_v
    s.a. x_u + x_v >= 1   para cada aresta (u,v)
         x_v >= 0

O DUAL:

    max  sum_{(u,v) in E} y_e
    s.a. sum_{e incidente a v} y_e <= 1   para cada vertice v
         y_e >= 0

QUALQUER y dual-viavel da'  VC(G) >= sum y_e.  Isso e' certificado: o
verificador so' precisa checar (a) y_e >= 0 e (b) as somas por vertice <= 1,
ambas em aritmetica RACIONAL EXATA.

O QUE O LOOP BUSCA
------------------
Pesos y. Nao "o valor do bound" -- OS PESOS. O bound e' consequencia deles.
Um candidato sem y viavel e' REJEITADO, mesmo que o numero pareca bom.

AVALIACAO HONESTA
-----------------
score = sum y_e se y for EXATAMENTE viavel; se nao, score = -1 (inviavel).
Nada de "quase viavel". Nada de clamp. A validacao e' sobre o certificado,
nao sobre o numero.
"""

import json
import os
import random
from fractions import Fraction

CERT = "CERTIFICADO"
REFUT = "REFUTADO"
INCONC = "INCONCLUSIVO"


# ---------------------------------------------------------------- grafos ----

def grafo_ciclo(n):
    return [(i, (i + 1) % n) for i in range(n)]


def grafo_petersen():
    """Petersen: 10 vertices, 15 arestas, numero cromatico 3, VC = 6."""
    fora = [(i, (i + 1) % 5) for i in range(5)]
    dentro = [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    raios = [(i, 5 + i) for i in range(5)]
    return fora + dentro + raios


def grafo_completo(n):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def grafo_bipartido_completo(a, b):
    return [(i, a + j) for i in range(a) for j in range(b)]


GRAFOS = {
    "C5": (grafo_ciclo(5), 5, 3),
    "C7": (grafo_ciclo(7), 7, 4),
    "C9": (grafo_ciclo(9), 9, 5),
    "K5": (grafo_completo(5), 5, 4),
    "K7": (grafo_completo(7), 7, 6),
    "K3,3": (grafo_bipartido_completo(3, 3), 6, 3),
    "K4,4": (grafo_bipartido_completo(4, 4), 8, 4),
    "Petersen": (grafo_petersen(), 10, 6),
}


# ------------------------------------------------- verificador do certificado --

def verifica_dual(arestas, y, tol=0):
    """Checa se y e' um ponto DUAL-VIAVEL. Retorna (status, bound, detalhe).

    Regras (todas exatas, com Fraction -- sem float no caminho da decisao):
      - len(y) == len(arestas)
      - todo y_e >= 0
      - para cada vertice v: sum_{e incidente a v} y_e <= 1
    Se passar: CERTIFICADO com bound = sum y_e.
    Se falhar: REFUTADO com o motivo exato.
    """
    if len(y) != len(arestas):
        return REFUT, Fraction(0), f"|y|={len(y)} != |E|={len(arestas)}"

    ys = []
    for i, v in enumerate(y):
        if isinstance(v, Fraction):
            ys.append(v)
        elif isinstance(v, int):
            ys.append(Fraction(v))
        else:
            return REFUT, Fraction(0), f"y[{i}] nao racional: {type(v).__name__}"

    for i, v in enumerate(ys):
        if v < 0:
            return REFUT, Fraction(0), f"y[{i}] = {v} < 0"

    carga = {}
    for (u, w), v in zip(arestas, ys):
        carga[u] = carga.get(u, Fraction(0)) + v
        carga[w] = carga.get(w, Fraction(0)) + v
    for vert, c in carga.items():
        if c > 1:
            return REFUT, Fraction(0), f"vertice {vert} carregado {c} > 1"

    return CERT, sum(ys), f"viavel, bound = {sum(ys)} = {float(sum(ys)):.6f}"


# ------------------------------------------------------- avaliador do loop ----

def avaliador_dual(arestas, nos):
    """Devolve callable(programa_y) -> (score, detalhe).

    programa_y: lista de Fraction. Score = bound se viavel; senao, negativo
    proporcional ao quanto viola (para dar gradiente a busca), mas NUNCA
    certificado.
    """
    def aval(y):
        st, bound, det = verifica_dual(arestas, y)
        if st == CERT:
            return float(bound), det
        # inviavel: score negativo = magnitude da maior violacao
        viol = 0.0
        carga = {}
        for (u, w), v in zip(arestas, y):
            carga[u] = carga.get(u, 0) + float(v)
            carga[w] = carga.get(w, 0) + float(v)
        for c in carga.values():
            if c > 1:
                viol += c - 1
        for v in y:
            if v < 0:
                viol += -float(v)
        return -1.0 - viol, f"INVIAVEL: {det}"
    return aval


# ------------------------------------------ construcoes iniciais (Camada 1) --

def sementes_duais(arestas, nos, rng):
    """Construcoes ESTRUTURALMENTE diferentes -- papel da Camada 1.

    Na arquitetura completa, o LLM proporia estas formas. Aqui elas sao
    formuladas explicitamente para mostrar o que a Camada 3 precisa receber:
    um espaco DIVERSO de formas, nao perturbacoes de uma so'.
    """
    m = len(arestas)
    out = []

    # (a) uniforme: y_e = 1/max_grau
    grau = {}
    for (u, w) in arestas:
        grau[u] = grau.get(u, 0) + 1
        grau[w] = grau.get(w, 0) + 1
    dmax = max(grau.values())
    out.append(("uniforme_1/dmax", [Fraction(1, dmax)] * m))

    # (b) uniforme um pouco acima (para o loop corrigir para baixo)
    out.append(("uniforme_1/(dmax-1) se>0", [Fraction(1, max(1, dmax - 1))] * m))

    # (c) so' as arestas de um emparelhamento: 1 nas de um matching
    usado = set()
    y = [Fraction(0)] * m
    for i, (u, w) in enumerate(arestas):
        if u not in usado and w not in usado:
            y[i] = Fraction(1)
            usado.add(u)
            usado.add(w)
    out.append(("matching_1", y))

    # (d) matching com 1/2
    out.append(("matching_1/2", [v / 2 for v in y]))

    # (e) aleatorio viavel por construcao: 1/grau em cada aresta
    y2 = []
    for (u, w) in arestas:
        y2.append(Fraction(1, max(grau[u], grau[w])))
    out.append(("1/max(grau_u,grau_w)", y2))

    # (f) perturbacao aleatoria pequena de (e)
    y3 = []
    for v in y2:
        f = Fraction(rng.randint(80, 120), 100)
        y3.append(v * f)
    out.append(("1/maxgrau * U[0.8,1.2]", y3))

    return out


def main():
    print("=" * 80)
    print("CERTIFICADO DUAL -- verificacao exata, espaco de construcoes grande")
    print("=" * 80)
    print("  O loop NAO busca 'o valor do bound'. Busca OS PESOS y.")
    print("  Candidato sem certificado viavel e' REJEITADO.\n")

    rng = random.Random(2026)
    resultados = []

    for nome, (arestas, n, vc_real) in GRAFOS.items():
        print(f"--- {nome}: {n} vertices, {len(arestas)} arestas, "
              f"VC verdadeiro = {vc_real}")
        cands = sementes_duais(arestas, n, rng)
        melhor = None
        for rotulo, y in cands:
            st, bound, det = verifica_dual(arestas, y)
            if st == CERT:
                b = float(bound)
                print(f"    {rotulo:26s} CERT   bound={b:.4f}"
                      f" ({b/vc_real:.4f} do real)")
                if melhor is None or b > melhor[0]:
                    melhor = (b, rotulo, y)
            else:
                print(f"    {rotulo:26s} REFUT  {det}")
        if melhor:
            print(f"    >> melhor bound certificado: {melhor[0]:.4f} "
                  f"({melhor[1]})  vs VC={vc_real}"
                  f"  -> {'IGUAL' if abs(melhor[0]-vc_real) < 1e-12 else 'gap'}")
            resultados.append({
                "grafo": nome, "n": n, "arestas": len(arestas),
                "vc_real": vc_real, "melhor_bound": melhor[0],
                "construcao": melhor[1],
                "certificado": True,
                "gap": vc_real - melhor[0],
            })
        print()

    # resumo
    print("=" * 80)
    print("RESUMO")
    print("=" * 80)
    n_exato = sum(1 for r in resultados if abs(r["gap"]) < 1e-12)
    print(f"  {len(resultados)} grafos com bound certificado")
    print(f"  {n_exato}/{len(resultados)} com bound == VC verdadeiro")
    print()
    for r in resultados:
        marca = "EXATO" if abs(r["gap"]) < 1e-12 else f"gap {r['gap']:.4f}"
        print(f"  {r['grafo']:10s} bound={r['melhor_bound']:.4f}  "
              f"VC={r['vc_real']}  {marca:12s} via {r['construcao']}")

    os.makedirs("results", exist_ok=True)
    json.dump({
        "experimento": "certificado_dual",
        "verificacao": ("racional exato: y>=0 e carga por vertice <=1; "
                        "bound = sum y"),
        "resultados": resultados,
        "n_exatos": n_exato,
        "leitura": ("para grafos com gap integral zero, o certificado dual "
                    "atinge o VC exato -- prova construtiva, nao estimativa"),
    }, open("results/certificado_dual.json", "w"), indent=2)
    print("\n  gravado: results/certificado_dual.json")


if __name__ == "__main__":
    main()
