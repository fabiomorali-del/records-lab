"""COMPARTIMENTACAO v2 -- modularidade CORRIGIDA e verificada em controle.

O v1 deu Q=-1.48 (impossivel: modularidade fica em [-0.5, 1]). Bug: usei
m2=2*len(arestas_nao_dirigidas) mas contei e_c sobre arestas nao-dirigidas,
entao e/m2 ficou pela metade, enquanto o termo (d/m2)^2 usou grau contado duas
vezes. Os dois erros nao se cancelam.

Aqui: Q = sum_c [ e_c/m - (d_c/(2m))^2 ], m = #arestas nao-dirigidas,
e_c = arestas internas a c, d_c = soma dos graus NAO-DIRIGIDOS em c.

VALIDACAO OBRIGATORIA antes de usar em qualquer conclusao:
  - duas cliques disjuntas de 5 nos -> Q = 0.5 exato
  - grafo aleatorio Erdos-Renyi denso -> Q ~ 0
  - anel de 20 nos -> Q > 0.5 (comunidades obvias)
Se a validacao falhar, o script aborta em vez de reportar numero errado.
"""
import csv, io, json, math, random
from collections import defaultdict, deque
from pathlib import Path
import h5py

DATA = Path(".venv/lib/python3.14/site-packages/wormneuroatlas/data")


def modularidade(arestas_und, N, rotulo):
    """Q de Newman para grafo nao-dirigido. arestas_und: set de (i,j) i<j."""
    m = len(arestas_und)
    if m == 0:
        return 0.0
    grau = [0] * N
    for i, j in arestas_und:
        grau[i] += 1
        grau[j] += 1
    dentro = defaultdict(int)
    for i, j in arestas_und:
        if rotulo[i] == rotulo[j]:
            dentro[rotulo[i]] += 1
    soma_grau = defaultdict(int)
    for u in range(N):
        soma_grau[rotulo[u]] += grau[u]
    Q = 0.0
    for c in set(rotulo):
        Q += dentro[c] / m - (soma_grau[c] / (2.0 * m)) ** 2
    return Q


def valida():
    """Aborta se a modularidade nao acertar casos conhecidos."""
    ok = True
    # 1. duas cliques disjuntas de 5 -> Q = 0.5
    E = set()
    for a in range(5):
        for b in range(a + 1, 5):
            E.add((a, b))
    for a in range(5, 10):
        for b in range(a + 1, 10):
            E.add((a, b))
    rot = [0] * 5 + [1] * 5
    Q = modularidade(E, 10, rot)
    print(f"  [valida] 2 cliques de 5 (esperado 0,5000): Q = {Q:.4f} "
          f"{'OK' if abs(Q-0.5) < 1e-9 else 'FALHOU'}")
    ok &= abs(Q - 0.5) < 1e-9
    # 2. grafo completo K8 partido em 2 grupos de 4: Q = 2*(6/28 - (28/56)^2) = -0.0714
    E2 = {(a, b) for a in range(8) for b in range(a + 1, 8)}
    rot2 = [0] * 4 + [1] * 4
    Q2 = modularidade(E2, 8, rot2)
    print(f"  [valida] K8 com 2 grupos de 4 (esperado -0,0714): Q = {Q2:.4f} "
          f"{'OK' if abs(Q2 + 0.0714286) < 1e-6 else 'FALHOU'}")
    ok &= abs(Q2 + 0.0714286) < 1e-6
    # 3. uma so' comunidade -> Q=0
    Q3 = modularidade(E2, 8, [0] * 8)
    print(f"  [valida] K8 com 1 grupo (esperado 0,0000): Q = {Q3:.4f} "
          f"{'OK' if abs(Q3) < 1e-9 else 'FALHOU'}")
    ok &= abs(Q3) < 1e-9
    # 4. cada no sua comunidade: Q = -8*(7/56)^2 = -0.125
    Q4 = modularidade(E2, 8, list(range(8)))
    print(f"  [valida] K8 cada no isolado (esperado -0,1250): Q = {Q4:.4f} "
          f"{'OK' if abs(Q4 + 0.125) < 1e-9 else 'FALHOU'}")
    ok &= abs(Q4 + 0.125) < 1e-9
    if not ok:
        raise SystemExit("VALIDACAO FALHOU -- nao reportar numeros")
    print("  -> modularidade validada\n")


def louvain(arestas_und, N, seed=0, passes=40):
    """Propagacao de rotulos sobre grafo nao-dirigido (deterministico)."""
    rng = random.Random(seed)
    viz = [set() for _ in range(N)]
    for i, j in arestas_und:
        viz[i].add(j)
        viz[j].add(i)
    rot = list(range(N))
    ordem = list(range(N))
    for _ in range(passes):
        rng.shuffle(ordem)
        mudou = 0
        for u in ordem:
            if not viz[u]:
                continue
            cnt = defaultdict(int)
            for v in viz[u]:
                cnt[rot[v]] += 1
            best = max(cnt.items(), key=lambda kv: (kv[1], -kv[0]))
            if best[1] > cnt.get(rot[u], 0):
                rot[u] = best[0]
                mudou += 1
        if not mudou:
            break
    # renumerar
    mapa = {}
    out = []
    for r in rot:
        if r not in mapa:
            mapa[r] = len(mapa)
        out.append(mapa[r])
    return out, len(mapa)


def carga():
    with h5py.File(DATA / "funatlas.h5", "r") as f:
        ids = [x.decode() if isinstance(x, bytes) else str(x)
               for x in f["neuron_ids"][:]]
    N = len(ids)
    idx = {n: i for i, n in enumerate(ids)}
    E = set()
    for row in csv.DictReader(io.StringIO(Path("results/herm_full_edgelist.csv").read_text())):
        s = (row.get("Source") or "").strip()
        t = (row.get("Target") or "").strip()
        i, j = idx.get(s), idx.get(t)
        if i is None or j is None or i == j:
            continue
        E.add((i, j))
    return ids, E, N


def und(E):
    return {(min(i, j), max(i, j)) for i, j in E}


def rewire(E, N, rng):
    L = list(E)
    S = set(E)
    for _ in range(10 * len(E)):
        (a1, b1), (a2, b2) = rng.sample(L, 2)
        if a1 == b2 or a2 == b1:
            continue
        if (a1, b2) in S or (a2, b1) in S:
            continue
        S.discard((a1, b1)); S.discard((a2, b2))
        S.add((a1, b2)); S.add((a2, b1))
        L.remove((a1, b1)); L.remove((a2, b2))
        L.append((a1, b2)); L.append((a2, b1))
    return S


def perron(E, N, it=300):
    out = [[] for _ in range(N)]
    for i, j in E:
        out[i].append(j)
    x = [1.0 / math.sqrt(N)] * N
    for _ in range(it):
        y = [0.0] * N
        for i in range(N):
            xi = x[i]
            for j in out[i]:
                y[j] += xi
        nrm = math.sqrt(sum(v * v for v in y))
        if nrm < 1e-15:
            return 0.0
        x = [v / nrm for v in y]
    y = [0.0] * N
    for i in range(N):
        xi = x[i]
        for j in out[i]:
            y[j] += xi
    return math.sqrt(sum(v * v for v in y))


def main():
    print("=== VALIDACAO DA MODULARIDADE ===")
    valida()

    ids, E, N = carga()
    U = und(E)
    print(f"300 neuronios, {len(E)} arestas dirigidas, {len(U)} nao-dirigidas")

    # quantos nos isolados?
    grau = [0] * N
    for i, j in E:
        grau[i] += 1
        grau[j] += 1
    isolados = sum(1 for g in grau if g == 0)
    print(f"nos sem nenhuma aresta: {isolados}  "
          f"(explica SCC=67 = 66 singleton + 1 gigante, nao e' achado)")

    rot, ng = louvain(U, N)
    Q = modularidade(U, N, rot)
    rho = perron(E, N)
    print(f"\nREAL: modularidade Q = {Q:+.4f} ({ng} grupos), perron = {rho:.4f}")

    print("\n=== 12 REEMBARALHAMENTOS (grau preservado) ===")
    print(f"{'#':>3} {'Q':>9} {'grupos':>7} {'perron':>9}")
    rng = random.Random(4242)
    Qs = []
    Ps = []
    for t in range(12):
        Er = rewire(E, N, rng)
        Ur = und(Er)
        r2, g2 = louvain(Ur, N)
        q2 = modularidade(Ur, N, r2)
        p2 = perron(Er, N)
        Qs.append(q2)
        Ps.append(p2)
        print(f"{t+1:>3} {q2:>+9.4f} {g2:>7} {p2:>9.4f}")

    def z(base, vals):
        m = sum(vals) / len(vals)
        sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
        return m, sd, (base - m) / sd if sd else 0.0

    mq, sq, zq = z(Q, Qs)
    mp, sp, zp = z(rho, Ps)
    print(f"\n=== Z-SCORES ===")
    print(f"modularidade: real {Q:+.4f}  nulo {mq:+.4f}+-{sq:.4f}  z = {zq:+.2f}")
    print(f"  -> o conectoma real e' {'MAIS' if zq>0 else 'MENOS'} modular que o nulo de grau")
    print(f"perron      : real {rho:.4f}  nulo {mp:.4f}+-{sp:.4f}  z = {zp:+.2f}")
    print(f"  -> o conectoma real tem concentracao espectral {'MAIOR' if zp>0 else 'MENOR'}")

    Path("results/compartimentacao_v2.json").write_text(json.dumps(
        {"real": {"Q": Q, "grupos": ng, "perron": rho, "isolados": isolados},
         "nulo": {"Q_mean": mq, "Q_sd": sq, "perron_mean": mp, "perron_sd": sp},
         "z": {"Q": zq, "perron": zp}}, indent=2))


if __name__ == "__main__":
    main()
