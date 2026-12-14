"""Relatorio do pipeline Camada 1+2+3 para cap sets.

Nao e' um buscador de recorde. E' um MEDIDOR DE PAREDE: quanto do otimo uma
familia de geradores alcanca, em quanto tempo, com verificador independente.

Uso:
    python camada13_relatorio.py --n 6 --secs 60 --seeds 4
"""
import argparse
import itertools
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifiers as V

KNOWN = {3: 9, 4: 20, 5: 45, 6: 112, 7: 236, 8: 512}


def decresce(n, rng):
    pts = list(itertools.product(range(3), repeat=n))
    rng.shuffle(pts)
    S = set(pts)
    while True:
        graus = {}
        L = list(S)
        for i in range(len(L)):
            a = L[i]
            g = 0
            for j in range(i + 1, len(L)):
                b = L[j]
                c = tuple((-(a[k] + b[k])) % 3 for k in range(n))
                if c in S:
                    g += 1
            graus[a] = g
        if not any(g > 0 for g in graus.values()):
            break
        S.discard(max(graus, key=lambda p: (graus[p], rng.random())))
    return S


def hibrido(n, rng, rodadas):
    """Decresce ate' cap, depois tenta trocar 1 ponto por 1 (removendo conflitos)."""
    S = decresce(n, rng)
    melhor = set(S)
    todos = list(itertools.product(range(3), repeat=n))
    for _ in range(rodadas):
        fora = [p for p in todos if p not in S]
        if not fora:
            break
        p = rng.choice(fora)
        rem = set()
        for a in S:
            c = tuple((-(a[k] + p[k])) % 3 for k in range(n))
            if c in S:
                rem.add(a)
                rem.add(c)
        novo = (S - rem) | {p}
        if len(novo) >= len(S):
            S = novo
            if len(S) > len(melhor):
                melhor = set(S)
    return melhor


def tarefa(arg):
    n, secs, metodo, seed = arg
    rng = random.Random(seed)
    t0 = time.time()
    melhor = set()
    tentativas = 0
    while time.time() - t0 < secs:
        tentativas += 1
        rodadas = 200 if metodo == "hibrido" else 0
        S = hibrido(n, rng, rodadas) if metodo == "hibrido" else decresce(n, rng)
        if len(S) > len(melhor):
            melhor = S
    # CAMADA 2: verificador independente
    ok, det = V.verify_cap(n, [tuple(int(x) for x in p) for p in melhor])
    return {"n": n, "metodo": metodo, "seed": seed, "tamanho": len(melhor),
            "verificado": bool(ok), "detalhe": det, "tentativas": tentativas,
            "seconds": round(time.time() - t0, 2),
            "pontos": [[int(x) for x in p] for p in melhor]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--secs", type=float, default=60)
    ap.add_argument("--seeds", type=int, default=4)
    a = ap.parse_args()

    tarefas = [(a.n, a.secs, m, 300 + s)
               for m in ("decresce", "hibrido") for s in range(a.seeds)]
    print(f"MEDIDOR DE PAREDE  n={a.n}  otimo conhecido={KNOWN.get(a.n)}  "
          f"{len(tarefas)} tarefas x {a.secs}s")
    print()
    import multiprocessing as mp
    with mp.Pool(min(12, os.cpu_count() or 1)) as pool:
        out = pool.map(tarefa, tarefas)

    por = {}
    for r in out:
        por.setdefault(r["metodo"], []).append(r)
    print(f"{'metodo':<10} {'tamanhos':<28} {'melhor':>7} {'%otimo':>7} "
          f"{'verif':>6} {'tent':>6}")
    print("-" * 72)
    resumo = {}
    for m, rs in por.items():
        ts = sorted((r["tamanho"] for r in rs), reverse=True)
        best = max(rs, key=lambda r: r["tamanho"])
        pct = 100.0 * ts[0] / KNOWN[a.n]
        resumo[m] = {"tamanhos": ts, "melhor": ts[0], "pct": round(pct, 1),
                     "verificado": best["verificado"],
                     "tentativas": sum(r["tentativas"] for r in rs),
                     "segundos_total": sum(r["seconds"] for r in rs)}
        print(f"{m:<10} {str(ts):<28} {ts[0]:>7} {pct:>6.1f}% "
              f"{'PASS' if best['verificado'] else 'FAIL':>6} "
              f"{sum(r['tentativas'] for r in rs):>6}")

    os.makedirs("results", exist_ok=True)
    p = f"results/camada13_relatorio_n{a.n}.json"
    json.dump({"n": a.n, "otimo": KNOWN[a.n], "resumo": resumo,
               "runs": out}, open(p, "w"), indent=2)
    print(f"\nsalvo em {p}")

    # ledger
    lp = "results/ledger.jsonl"
    with open(lp, "a") as f:
        f.write(json.dumps({
            "target": f"camada13_n{a.n}",
            "known": f"otimo {KNOWN[a.n]}",
            "verified": all(r["verificado"] for r in out),
            "detail": f"pipeline camada1+2+3; melhor {max(r['tamanho'] for r in out)}",
            "measured": resumo,
            "seconds": sum(r["seconds"] for r in out),
            "method": "decrescimento + troca 1-por-1, verificador verifiers.verify_cap",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }) + "\n")
    print("ledger atualizado")


if __name__ == "__main__":
    main()
