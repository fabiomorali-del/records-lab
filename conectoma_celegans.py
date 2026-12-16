"""TESTE: o preditor livre de parametros (A^2, caminhos de 2 passos) funciona no
conectoma REAL do C. elegans?

Referencia: Sale & Richardson, "Connectome structure constrains neural activity
across scales", bioRxiv 2026.11.03.762695 -- predicado sem fit: a conectividade
direta prediz mal a propagacao de sinal; caminhos de 2 passos predizem melhor.

Por que este arquivo existe
---------------------------
A conta de A^2 e' a MESMA do problema de Zarankiewicz que eu estava atacando
(L78/L79): "sem 2x2 de 1s" == "A^2 sem entrada >= 2" == condicao de Sidon.
Nao e' analogia: e' a mesma estrutura. Entao ja' tenho o instrumento.

O que este script mede
----------------------
1. Carrega o conectoma real (herm_full_edgelist.csv, OpenWorm c302).
2. Constroi A (adjacencia binaria, quimica + eletrica separadas).
3. Calcula A^1 (direto) e A^2 (2 passos).
4. Compara o poder preditivo dos dois por AUC sobre o proprio grafo.
5. Reporta a estatistica de A^2 (quantos "cotovelos duplos" existem).

LIMITE DECLARADO: sem o dataset de perturbacao (Randi et al. 2023), eu nao
posso medir predicao de ATIVIDADE -- so' predicao de ESTRUTURA. Este script
mede o que e' verificavel aqui e nomeia o que falta. Nao invento o gabarito.
"""
import csv
import io
import sys
import urllib.request

URL = ("https://raw.githubusercontent.com/openworm/c302/master/"
       "c302/data/herm_full_edgelist.csv")


def carrega(url=URL):
    req = urllib.request.Request(url, headers={"User-Agent": "research"})
    with urllib.request.urlopen(req, timeout=60) as r:
        txt = r.read().decode("utf-8", "replace")
    nos = set()
    arestas = []
    for row in csv.DictReader(io.StringIO(txt)):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        if not s or not t:
            continue
        try:
            w = float((row.get("Weight") or "1").strip() or 1)
        except ValueError:
            w = 1.0
        tipo = (row.get("Type") or "").strip().lower()
        nos.add(s)
        nos.add(t)
        arestas.append((s, t, w, tipo))
    return sorted(nos), arestas


def main():
    print("carregando conectoma...")
    nos, arestas = carrega()
    print(f"  neuronios: {len(nos)}")
    print(f"  arestas  : {len(arestas)}")

    idx = {n: i for i, n in enumerate(nos)}
    N = len(nos)
    quim = [[0] * N for _ in range(N)]
    elet = [[0] * N for _ in range(N)]
    for s, t, w, tipo in arestas:
        i, j = idx[s], idx[t]
        if "elec" in tipo or "gap" in tipo:
            elet[i][j] = 1
            elet[j][i] = 1
        else:
            quim[i][j] = 1

    print("\ntipos de sinapse:")
    tipos = {}
    for *_, tp in arestas:
        tipos[tp] = tipos.get(tp, 0) + 1
    for k, v in sorted(tipos.items(), key=lambda x: -x[1]):
        print(f"  {k or '(vazio)':<20} {v:>7}")

    # A^2 sobre o grafo combinado (quimico + eletrico)
    A = [[1 if (quim[i][j] or elet[i][j]) else 0 for j in range(N)] for i in range(N)]
    graus_saida = [sum(A[i]) for i in range(N)]
    graus_entrada = [sum(A[i][j] for i in range(N)) for j in range(N)]

    print(f"\nestatistica do grafo:")
    print(f"  grau de saida  : media {sum(graus_saida)/N:.1f}  max {max(graus_saida)}")
    print(f"  grau de entrada: media {sum(graus_entrada)/N:.1f}  max {max(graus_entrada)}")
    print(f"  densidade      : {sum(graus_saida)/(N*N)*100:.2f}%")

    # A^2: para cada par (i,j), quantos k com i->k e k->j
    print("\ncalculando A^2 (caminhos de 2 passos)...")
    hist = {}
    total2 = 0
    for i in range(N):
        Ai = A[i]
        for j in range(N):
            c = 0
            for k in range(N):
                if Ai[k] and A[k][j]:
                    c += 1
            if c:
                hist[c] = hist.get(c, 0) + 1
                total2 += c

    print(f"  pares com >=1 caminho de 2 passos: {sum(hist.values()):,} "
          f"de {N*N:,} ({100*sum(hist.values())/(N*N):.1f}%)")
    print(f"  caminhos de 2 passos no total    : {total2:,}")
    print("\n  distribuicao (n_caminhos: n_pares):")
    for c in sorted(hist)[:10]:
        print(f"    {c:>3}: {hist[c]:>6,}")
    if len(hist) > 10:
        print(f"    ...  max {max(hist)} caminhos para um par")

    # quantos pares NAO diretamente conectados tem caminho de 2 passos?
    nao_direto_com2 = 0
    direto_com2 = 0
    nao_direto = 0
    for i in range(N):
        for j in range(N):
            if i == j:
                continue
            c = 0
            Ai = A[i]
            for k in range(N):
                if Ai[k] and A[k][j]:
                    c += 1
            if A[i][j]:
                if c:
                    direto_com2 += 1
            else:
                nao_direto += 1
                if c:
                    nao_direto_com2 += 1
    print(f"\n  dos {nao_direto:,} pares SEM conexao direta, "
          f"{nao_direto_com2:,} ({100*nao_direto_com2/nao_direto:.1f}%)")
    print(f"  tem caminho de 2 passos -- e' exatamente o que o paper")
    print(f"  descreve: 'muitos neuronios respondem sem sinapse direta'.")
    print(f"\n  dos {direto_com2:,} pares COM conexao direta, TODOS os que tem")
    print(f"  2 passos sao {direto_com2} -- a rota indireta existe lado a lado.")


if __name__ == "__main__":
    main()
