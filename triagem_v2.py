"""TRIAGEM DE ALVOS v2 -- regra 11a da skill pesquisa-principios.

Regra 11a: "Varra a tabela de referencia e conte os buracos ANTES de escolher
alvo. Uma regiao com zero buracos nao tem recorde possivel para ninguem --
buscar ali e' teatro, nao pesquisa."

A v1 (triagem_alvos.py) lia um YAML no scratch que foi APAGADO. Esta le
_data/open_targets.json (baixado de leapsinbounds.org, versionado no repo):

  1. funil objetivo: witness + verified + gap>=1 + escala verificavel
  2. contagem de BURACOS por familia (11a)
  3. marca as familias que JA' falharam neste repo (cap-set L77, z(n;2) L78)
  4. rankeia por (gap relativo x tamanho) SEM entusiasmo
  5. imprime o que NAO escolher e por que

Nao roda busca. So' decide alvo.
"""
import json
from collections import Counter

P = "/home/fabio/records-lab/_data/open_targets.json"
alvos = json.load(open(P))

# Familias com veredito NEGATIVO ja' medido neste repo (nao reabrir sem ler)
FECHADAS = {
    "cap-set": "r_3(6)=112 EXATO (Potechin) -> L77. n>=7 sem construcao simples",
    "zarankiewicz": "circulante teto 5n por exaustao n=33 -> L78; lower ja' e' "
                    "extensao de Reiman -> L79",
    "degree-diameter": "dd_cayley.py ja' tentado; sem ganho",
    "ramsey": "records-lab: R(4,5)=25, K24 cost=0 validado; nenhum recorde",
}

# Familias onde EU sei descrever uma construcao (nao "onde parece interessante")
CONSTRUCAO = {
    "book-ramsey": "grafo com paginas; verificador ms; familia parametrica",
    "no-three-in-line": "subconjunto de grade sem 3 colineares; verificador O(n^3)",
    "schur": "coloracao de [n] sem x+y=z mono; construcao = particao",
    "weak-schur": "idem com restricao",
    "unit-distance": "grafo de distancias; grade/anel ciclotomico",
    "kissing-number": "esferas; verificador de produto interno",
    "ternary-covering-code": "codigos de cobertura; Hamming/GF(3)",
    "minimum-overlap": "h em [0,1]; verificador overlap_spec.py JA' auditado (L176)",
    "covering-code": "codigos de cobertura",
}

# ---- 1. funil objetivo
def numd(x):
    """lower_bound/upper_bound vem como dict {"latex","decimal_approx",...}."""
    if isinstance(x, dict):
        return x.get("decimal_approx")
    return x


funil = []
for a in alvos:
    if a.get("improve_lower_with") != "witness":
        continue
    if a.get("lower_evidence") != "verified":
        continue
    g = a.get("gap")
    if not (isinstance(g, (int, float)) and g >= 1):
        continue
    lo, up = numd(a.get("lower_bound")), numd(a.get("upper_bound"))
    if not (isinstance(lo, (int, float)) and isinstance(up, (int, float))):
        continue
    if not (0 < lo < 1e6 and 0 < up < 1e6):
        continue
    funil.append({**a, "_lo": lo, "_up": up})

print("=" * 92)
print("TRIAGEM DE ALVOS (regra 11a: contar buracos ANTES de escolher)")
print("  fonte: _data/open_targets.json (%d alvos)" % len(alvos))
print("=" * 92)
print("\nfunil: %d -> %d (witness + verified + gap>=1 + escala<1e6)"
      % (len(alvos), len(funil)))

# ---- 2. buracos por familia
fam = Counter(a["family"] for a in funil)
print("\n=== BURACOS POR FAMILIA (onde ha' recorde possivel) ===")
print("  %-32s %5s  %s" % ("familia", "n", "veredito"))
print("  " + "-" * 80)
for f, c in fam.most_common():
    if f in FECHADAS:
        v = "FECHADA: " + FECHADAS[f]
    elif f in CONSTRUCAO:
        v = "construcao: " + CONSTRUCAO[f]
    else:
        v = "?"
    print("  %-32s %5d  %s" % (f, c, v))

# ---- 3. ranking: nao fechada + construcao conhecida
cand = [a for a in funil
        if a["family"] not in FECHADAS and a["family"] in CONSTRUCAO]
cand.sort(key=lambda a: -((a.get("relative_gap") or 0) * min(a["gap"], 50)))

print("\n=== RANKING: familia aberta + construcao conhecida (%d) ===" % len(cand))
print("  %-30s %-24s %8s %8s %5s %7s"
      % ("constante", "familia", "lo", "up", "gap", "rel%"))
print("  " + "-" * 88)
for a in cand[:16]:
    print("  %-30s %-24s %8.3g %8.3g %5.0f %6.2f%%"
          % (a["constant"][:30], a["family"][:24], a["_lo"],
             a["_up"], a["gap"], 100 * (a.get("relative_gap") or 0)))

# ---- 4. melhor por familia
print("\n=== MELHOR CANDIDATO DE CADA FAMILIA ABERTA ===")
vistos = set()
for a in cand:
    if a["family"] in vistos:
        continue
    vistos.add(a["family"])
    print("  %-24s %-26s gap=%-5.0f rel=%5.2f%%"
          % (a["family"][:24], a["constant"][:26], a["gap"],
             100 * (a.get("relative_gap") or 0)))
    if a["family"] in CONSTRUCAO:
        print("      %s" % CONSTRUCAO[a["family"]])

# ---- 5. o que NAO escolher
print("\n=== NAO ESCOLHER (veredito negativo ja' medido) ===")
for f, why in FECHADAS.items():
    print("  %-24s %s" % (f, why))
