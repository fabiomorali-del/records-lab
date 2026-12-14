"""TRIAGEM DE ALVOS: escolher por custo do verificador x tamanho do gap x
disponibilidade de construcao. Sem entusiasmo, com dados do open_targets.yml.

Criterios (todos objetivos, verificaveis no _data/open_targets.yml):
  V1  improve_lower_with == "witness"        -> aceita testemunha construtiva
  V2  lower_evidence == "verified"           -> bound inferior ja' certificado
  V3  gap >= 1                               -> ha' o que ganhar
  V4  lower, upper < 1e6                     -> escala verificavel a mao
  V5  familia com construcao conhecida       -> nao comecar do zero

O que aprendi hoje, medido:
  - cap set n<=6: FECHADO (r_3(6)=112 exato, Potechin 2008)          -> L77
  - circulante z(n;2): teto 5n, provado por exaustao em n=33         -> L78
  - z(33;2) 195..202: lower JA' e' a extensao de Reiman (186+9)      -> L79
  - busca cega em z(8;2): 15 contra otimo 24; sorteio puro: 0 em 2M
    => construcao estruturada > busca (Hamming 1950 de novo)

Este script imprime o ranking e para. Nao roda busca.
"""
import yaml
from collections import Counter

P = "/home/fabio/.hermes/cache/scratch/lib/leaps-in-bounds/_data/open_targets.yml"
alvos = yaml.safe_load(open(P))


def numd(a, w):
    return a.get(w, {}).get("decimal_approx")


# familias onde EU sei descrever uma construcao (nao "onde eu acho interessante")
TEM_CONSTRUCAO = {
    "ramsey": "grafo em 2 cores, verificador O(E^2); construcoes de Paley/circulantes",
    "book-ramsey": "grafo com paginas; verificador ms",
    "cap-set": "FECHADO n<=6 (L77); n>=7 exige Hill, sem construcao simples",
    "zarankiewicz": "circulante teto 5n (L78); design/Reiman p/ bound oficial",
    "binary-code": "codigos lineares/BCH/Goppa; verificador de peso minimo e' caro em geral",
    "ternary-covering-code": "codigos de cobertura; construcoes de Hamming/GF(3)",
    "no-three-in-line": "subconjunto de grade sem 3 colineares; verificador O(n^3)",
    "schur": "coloracao de [n] sem x+y=z mono; construcao = particao",
    "weak-schur": "idem com restricao",
    "unit-distance": "grafo de distancias; construcao via grade/anel ciclotomico",
    "kissing-number": "esferas; verificador de produto interno",
    "degree-diameter": "grafo de Cayley -- ja' tentei (dd_cayley.py)",
}
JA_TENTADO = {"ramsey", "cap-set", "degree-diameter"}

linhas = []
for a in alvos:
    if a.get("improve_lower_with") != "witness":
        continue
    if a.get("lower_evidence") != "verified":
        continue
    if not (a.get("gap") or 0) >= 1:
        continue
    lo, up = numd(a, "lower_bound"), numd(a, "upper_bound")
    if not (isinstance(lo, (int, float)) and isinstance(up, (int, float))):
        continue
    if not (0 < lo < 1e6 and 0 < up < 1e6):
        continue
    fam = a.get("family")
    linhas.append({
        "constante": a["constant"], "familia": fam,
        "lo": lo, "up": up, "gap": a["gap"],
        "rel": a.get("relative_gap") or 0,
        "tentado": fam in JA_TENTADO,
        "tem_construcao": fam in TEM_CONSTRUCAO,
        "nota": TEM_CONSTRUCAO.get(fam, ""),
    })

print(f"funil: {len(alvos)} alvos -> {len(linhas)} com witness+verified+escala\n")

fams = Counter(l["familia"] for l in linhas)
print("por familia (com veredito de construcao):")
for f, c in fams.most_common():
    mark = "TENTADO" if f in JA_TENTADO else ("construcao conhecida" if f in TEM_CONSTRUCAO else "?")
    print(f"  {f:<30} {c:>4}  {mark}")

# Ranking: gap relativo GRANDE (ha' o que ganhar) + escala pequena (rapido)
#          + nao tentado + construcao conhecida
rank = [l for l in linhas if not l["tentado"] and l["tem_construcao"]]
rank.sort(key=lambda l: -(l["rel"] * min(l["gap"], 50)))

print(f"\n=== RANKING: nao tentado + construcao conhecida ({len(rank)}) ===")
print(f"{'constante':<30} {'familia':<22} {'lo':>8} {'up':>8} {'gap':>5} {'rel%':>7}")
print("-" * 86)
for l in rank[:18]:
    print(f"{l['constante']:<30} {l['familia']:<22} {int(l['lo']):>8} "
          f"{int(l['up']):>8} {int(l['gap']):>5} {100*l['rel']:>6.2f}%")

print("\n=== POR FAMILIA: melhor candidato de cada ===")
vistos = set()
for l in rank:
    if l["familia"] in vistos:
        continue
    vistos.add(l["familia"])
    print(f"  {l['familia']:<24} {l['constante']:<26} gap={int(l['gap']):<5} rel={100*l['rel']:.2f}%")
    if l["nota"]:
        print(f"      construcao: {l['nota']}")
