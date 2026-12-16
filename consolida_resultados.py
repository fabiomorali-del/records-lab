"""Consolida os numeros medidos das L85-L92 num unico JSON verificavel.

Le os results/*.json produzidos pelos scripts e monta um resumo com procedencia.
Nao inventa numero: so' le o que existe e marca o que falta.
"""
import json
from pathlib import Path

R = Path("results")
saida = {}

def le(nome):
    p = R / nome
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception as e:
        return {"__erro__": str(e)}

arquivos = [
    "preditor_2passos.json",
    "preditor_2passos_controles.json",
    "preditores_busca.json",
    "p4_significancia.json",
    "rewiring.json",
    "familia_normalizacao.json",
    "c4_zarankiewicz.json",
    "compartimentacao_v2.json",
    "falsificacao_modulos.json",
    "evolucao_controle.json",
    "holdout_evolucao.json",
]

print("=" * 70)
print("INVENTARIO DE RESULTADOS -- o que existe de fato no disco")
print("=" * 70)
for a in arquivos:
    d = le(a)
    if d is None:
        print(f"  AUSENTE   {a}")
        saida[a] = None
    else:
        tam = len(json.dumps(d))
        print(f"  OK        {a}  ({tam} bytes)")
        saida[a] = d

print()
print("=" * 70)
print("NUMEROS-CHAVE (lidos dos arquivos, nao de memoria)")
print("=" * 70)

p2 = saida.get("preditor_2passos.json")
if p2:
    print("\nL85 -- preditor com gabarito real:")
    print(f"  pontos: {p2.get('n_pontos'):,}  positivos: {p2.get('n_positivos'):,}")
    for k, v in (p2.get("auc") or {}).items():
        print(f"  {k:<34} {v:.4f}")
    print(f"  delta A2-A1: {p2.get('delta_A2_minus_A1'):+.4f}")
    print(f"  bootstrap A2 95%: {p2.get('boot_95')}")

p4 = saida.get("p4_significancia.json")
if p4:
    print("\nL86 -- normalizacao P4 e significancia:")
    print(f"  A^2={p4.get('a0'):.4f}  P4={p4.get('a4'):.4f}  delta={p4.get('delta'):+.4f}")
    print(f"  bootstrap pareado 95%: {p4.get('boot95')}")
    print(f"  p empirico: {p4.get('p')}   alfa Bonferroni: {p4.get('alpha_bonf')}")

c4 = saida.get("c4_zarankiewicz.json")
if c4:
    print("\nL87 -- C4 e espectro:")
    print(f"  C4 real: {c4['real']['c4']:,}")
    print(f"  C4 nulo: {c4['nulo']['c4_mean']:,.0f}")
    print(f"  z(C4) = {c4['z']['c4']:+.2f}   z(perron) = {c4['z']['perron']:+.2f}")

ec = saida.get("evolucao_controle.json")
if ec:
    print("\nL89 -- evolucao: real vs aleatorios:")
    print(f"  real: {ec['real']['inicial']:.4f} -> {ec['real']['final']:.4f}")
    for i, a in enumerate(ec.get("aleatorios", []), 1):
        print(f"  aleat{i}: {a['inicial']:.4f} -> {a['final']:.4f}")
    print(f"  media aleatorios: {ec.get('media_aleatorios'):.4f} "
          f"+- {ec.get('sd_aleatorios'):.4f}")

ho = saida.get("holdout_evolucao.json")
if ho:
    print("\nL91 -- HOLDOUT (o resultado que fecha a linha):")
    for r in ho.get("resultados", []):
        print(f"  split {r['seed']}: treino evo={r['train_evo']:.4f} "
              f"real={r['train_real']:.4f} | TESTE evo={r['test_evo']:.4f} "
              f"real={r['test_real']:.4f} | delta={r['test_evo']-r['test_real']:+.4f}")
    print(f"  media delta TESTE: {ho.get('media_delta_teste'):+.4f} "
          f"+- {ho.get('sd_delta_teste'):.4f}")
    print(f"  media delta TREINO: {ho.get('media_delta_treino'):+.4f}")

Path("results/RESUMO-L85-L92.json").write_text(json.dumps(saida, indent=2))
print("\nsalvo results/RESUMO-L85-L92.json")
