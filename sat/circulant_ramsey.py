"""Ataque ALGEBRICO a Ramsey: coloracao CIRCULANTE via SAT exato.

POR QUE ESTE ALVO E' O CERTO (o padrao que o usuario pediu)
-----------------------------------------------------------
(1) verificacao BARATA          -> C(n,r)+C(n,b) checagens de subconjunto
(2) DETERMINISTICA e COMPLETA   -> booleano exato, sem tolerancia, sem heuristica
(3) espaco de construcoes GRANDE -> coloracoes de K_n
(4) o verificador exige CONSTRUIR o certificado -> nao basta dizer "existe";
    e' preciso ENTREGAR a coloracao, e ela e' reverificada do zero.

O QUE MUDA EM RELACAO AO r46 MIN-CONFLICTS (que falhou com cost=82)
-------------------------------------------------------------------
Encoding INGENUO de K_36: C(36,2)=630 variaveis booleanas.
Encoding CIRCULANTE: a coloracao depende SO' da diferenca d = min(|u-v|,n-|u-v|).
  Diferencas 1..n//2 -> apenas floor(n/2) variaveis. Para n=36: 18 variaveis.

Isso e' 35x menos variaveis e, mais importante, restringe a busca a uma familia
onde recordes de Ramsey historicamente moram (Paley, circulantes de Exoo).
COMO o preco: se UNSAT, NAO prova nada sobre K_36 geral (a coloracao poderia
nao ser circulante). E' busca de UM LADO: SAT => recorde; UNSAT => silencio
honesto. Essa assimetria e' aceitavel porque o resultado afirmado e' construtivo.

REDUCAO DE CLAUSULAS
--------------------
A coloracao e' invariante por translacao, entao todo r-subconjunto e' uma
translacao de uma "forma" {0,a,b,...}. Logo basta enumerar formas que contem 0:
  K_r vermelho proibido -> C(n-1, r-1) clausulas de negacoes
  K_b azul proibido     -> C(n-1, b-1) clausulas de positivos
Para n=36, r=4, b=6: C(35,3)=6545 e C(35,5)=324632 clausulas sobre 18 vars.

Uso:
    python3 sat/circulant_ramsey.py --n 36 --r 4 --b 6
    python3 sat/circulant_ramsey.py --sweep 36 40 --r 4 --b 6
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"


# --------------------------------------------------------------------- CNF ----
def diff_class(u: int, v: int, n: int) -> int:
    """Diferenca nao-orientada em Z_n, em 1..n//2."""
    d = abs(u - v) % n
    return min(d, n - d)


def encode(n: int, r: int, b: int):
    """Retorna (n_vars, clauses, meta). Variavel v_d (1-index) = diferenca d RED.

    d vai de 1..n//2. d == n-d quando n par e d == n/2.
    """
    half = n // 2
    def var(d: int) -> int:
        return d  # 1..half

    clauses: list[list[int]] = []
    dedup: set[tuple[int, ...]] = set()

    # Formas de tamanho k que contem 0: {0} U combinacao de (k-1) de 1..n-1
    def shapes(k: int):
        for rest in itertools.combinations(range(1, n), k - 1):
            yield (0,) + rest

    # K_r VERMELHO proibido: ao menos uma das arestas da forma e' AZUL.
    for shape in shapes(r):
        lits = []
        for u, v in itertools.combinations(shape, 2):
            d = diff_class(u, v, n)
            if d == 0:
                raise ValueError("vertice repetido na forma")
            lits.append(-var(d))
        c = tuple(sorted(set(lits)))
        if len(c) == 0:
            return None, None, "clausula vazia (forma degenerada)"
        if c not in dedup:
            dedup.add(c)
            clauses.append(list(c))

    n_red_clauses = len(clauses)

    # K_b AZUL proibido: ao menos uma das arestas da forma e' VERMELHA.
    for shape in shapes(b):
        lits = []
        for u, v in itertools.combinations(shape, 2):
            d = diff_class(u, v, n)
            lits.append(var(d))
        c = tuple(sorted(set(lits)))
        if len(c) == 0:
            return None, None, "clausula vazia"
        if c not in dedup:
            dedup.add(c)
            clauses.append(list(c))

    meta = {
        "n": n, "r": r, "b": b,
        "vars": half,
        "clauses_red": n_red_clauses,
        "clauses_blue": len(clauses) - n_red_clauses,
        "clauses": len(clauses),
    }
    return half, clauses, meta


# ------------------------------------------------------- VERIFICADOR (do zero) --
def verify_coloring(n: int, r: int, b: int, red_diffs: set[int]) -> tuple[bool, str]:
    """Reverifica a coloracao do ZERO, sem olhar para o encoder.

    Exaustivo: para TODO r-subconjunto procura K_r vermelho; para TODO
    b-subconjunto procura K_b azul. Sem atalho, sem simetria.
    """
    if not red_diffs:
        return False, "sem diferencas vermelhas"
    for d in red_diffs:
        if not (1 <= d <= n // 2):
            return False, f"diferenca fora de faixa: {d}"

    def is_red(u: int, v: int) -> bool:
        return diff_class(u, v, n) in red_diffs

    red_hits = 0
    first_red: tuple[int, ...] | None = None
    for S in itertools.combinations(range(n), r):
        if all(is_red(u, v) for u, v in itertools.combinations(S, 2)):
            red_hits += 1
            if red_hits == 1:
                first_red = S
    if red_hits:
        return False, f"{red_hits} K_{r} vermelho(s), ex: {first_red}"

    for S in itertools.combinations(range(n), b):
        if all(not is_red(u, v) for u, v in itertools.combinations(S, 2)):
            return False, f"K_{b} azul presente, ex: {S}"

    return True, f"valid 2-colouring of K{n}: no red K{r}, no blue K{b}"


# --------------------------------------------------------------------- solve --
def solve(n: int, r: int, b: int, timeout_s: int | None = None) -> dict:
    from pysat.solvers import Cadical195

    t0 = time.time()
    nv, clauses, meta = encode(n, r, b)
    if nv is None:
        return {"n": n, "r": r, "b": b, "status": "ENCODE_ERROR",
                "detail": meta}
    enc_s = time.time() - t0

    t1 = time.time()
    with Cadical195(bootstrap_with=clauses) as s:
        sat = s.solve()
        model = s.get_model() if sat else None
    solve_s = time.time() - t1

    out: dict = {**meta, "encode_seconds": round(enc_s, 2),
                 "solve_seconds": round(solve_s, 2),
                 "total_seconds": round(time.time() - t0, 2)}

    if not sat:
        out["status"] = "UNSAT"
        out["implies"] = ("nenhuma coloracao CIRCULANTE deste tipo; "
                          "NAO prova nada sobre K_n geral")
        return out

    if not model:
        out["status"] = "SAT_SEM_MODELO"
        return out
    red_diffs = {v for v in model if v > 0}
    ok, detail = verify_coloring(n, r, b, red_diffs)
    out["status"] = "SAT" if ok else "SAT_INVALIDO"
    out["verified"] = ok
    out["detail"] = detail
    out["red_diffs"] = sorted(red_diffs)
    if ok:
        out["implies"] = f"R({r},{b}) >= {n + 1}"
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=36)
    ap.add_argument("--r", type=int, default=4)
    ap.add_argument("--b", type=int, default=6)
    ap.add_argument("--sweep", nargs=2, type=int, metavar=("FROM", "TO"))
    ap.add_argument("--timeout", type=int, default=None)
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    ns = (range(args.sweep[0], args.sweep[1] + 1)
          if args.sweep else [args.n])

    for n in ns:
        print(f"\n=== n={n} r={args.r} b={args.b} (circulante) ===", flush=True)
        res = solve(n, args.r, args.b, args.timeout)
        print(json.dumps({k: v for k, v in res.items()
                          if k not in ("red_diffs",)}, indent=1), flush=True)
        if res.get("verified"):
            print("  RED_DIFFS:", res["red_diffs"], flush=True)
            print("  >>>", res["implies"], flush=True)
        with open(RESULTS / "circulant_ramsey.jsonl", "a") as f:
            f.write(json.dumps(res) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
