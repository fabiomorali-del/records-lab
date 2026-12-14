"""CAYLEY sobre grupo abeliano finito: onde os recordes de Ramsey realmente moram.

POR QUE CIRCULANTE PURO FALHOU (medido)
---------------------------------------
`circulant_ramsey.py` provou UNSAT em 0.03 s para n=35,36,37 com r=4,b=6.
Rapido assim = a familia e' vazia, nao que o problema seja dificil. Faz
sentido: Z_n so' tem n classes de diferenca e nenhuma multiplicidade. A
coloracao conhecida de K_36 (R(4,6) >= 36) nao e' circulante.

A GENERALIZACAO CORRETA
-----------------------
Cayley sobre grupo abeliano G = Z_{n1} x ... x Z_{nk} de ordem n.
Vertices = elementos de G. Coloração = funcao no CONJUNTO DE GERADORES
S subset G (S nao contem 0, S fechado sob inverso para grafo nao-orientado).
aresta {g,h} vermelha  <=>  h-g in S.

Isso tem MUITO mais graus de liberdade que circulante: cada classe de
diferenca aparece com multiplicidade igual ao numero de elementos de G nela.
Alem disso, se |S| e' escolhido com densidade ~ (log n)/n, ha' espaco para
evitar K_r e K_b simultaneamente -- e' a construcao de Exoo/Radziszowski.

ENCODING
--------
variavel x_g (g != 0, e -g identificado) = aresta de diferenca g e' VERMELHA.
Para G = Z_2^k (grupo de bits), "diferenca" e' XOR e todo elemento e'
auto-inverso: x_g com g e {1..2^k-1}, sem identificacao.

Proibicoes (mesma reducao por translacao do circulante):
  para toda forma {0,a,b,...} de tamanho r: ao menos uma aresta AZUL
  para toda forma de tamanho b: ao menos uma aresta VERMELHA
Mas em Z_2^k a forma e' um conjunto de elementos e a "diferenca" e' XOR de
pares, entao nao ha' a reducao por classe de diferenca -- e' direto.

Uso:
    python3 sat/cayley_ramsey.py --order 36 --r 4 --b 6 --group z2k
    python3 sat/cayley_ramsey.py --order 36 --r 4 --b 6 --group cyclic
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"


# ------------------------------------------------------------------ grupos ----
def z2k_elements(k: int) -> list[int]:
    """G = (Z/2)^k identificado com ints 0..2^k-1; operacao = XOR."""
    return list(range(1 << k))


def cyclic_elements(n: int) -> list[int]:
    return list(range(n))


class Group:
    def __init__(self, elems: list[int], op, inv, name: str):
        self.elems = elems
        self.op = op
        self.inv = inv
        self.name = name
        self.idx = {e: i for i, e in enumerate(elems)}

    def __len__(self) -> int:
        return len(self.elems)


def make_group(kind: str, order: int) -> Group:
    if kind == "z2k":
        if order & (order - 1):
            raise ValueError("--group z2k exige ordem potencia de 2")
        els = z2k_elements(order.bit_length() - 1)
        return Group(els, lambda a, b: a ^ b, lambda a: a, f"(Z/2)^{order.bit_length()-1}")
    if kind == "cyclic":
        els = cyclic_elements(order)
        return Group(els, lambda a, b: (a + b) % order,
                     lambda a: (-a) % order, f"Z/{order}")
    raise ValueError(kind)


# --------------------------------------------------------- classes de aresta --
def edge_classes(g: Group) -> list[tuple[int, int]]:
    """Representantes {d, -d} para classe de diferenca (grupo nao-orientado).

    Retorna lista de (rep, rep_inv) com rep <= rep_inv para deduplicar.
    """
    zero = g.elems[0]
    seen: set[frozenset[int]] = set()
    out = []
    for e in g.elems:
        if e == zero:
            continue
        cls = frozenset({e, g.inv(e)})
        if cls in seen:
            continue
        seen.add(cls)
        out.append(tuple(sorted(cls)))
    return out


def class_of(g: Group, u: int, v: int, cls_lookup: dict) -> int:
    d = g.op(g.inv(u), v)  # v - u
    key = frozenset({d, g.inv(d)})
    return cls_lookup[key]


# --------------------------------------------------------------------- CNF ----
def encode(g: Group, r: int, b: int):
    n = len(g)
    classes = edge_classes(g)
    cls_lookup = {frozenset(c): i + 1 for i, c in enumerate(classes)}
    nv = len(classes)

    clauses: list[list[int]] = []
    dedup: set[tuple[int, ...]] = set()

    def add_shape(k: int, red_forbidden: bool) -> int:
        """Formas que contem o elemento identidade (reducao por translacao)."""
        added = 0
        zero = g.elems[0]
        rest = [e for e in g.elems if e != zero]
        for combo in itertools.combinations(rest, k - 1):
            shape = (zero,) + combo
            lits = []
            for u, v in itertools.combinations(shape, 2):
                c = class_of(g, u, v, cls_lookup)
                # red_forbidden: K_r vermelho proibido -> alguma aresta AZUL (-c)
                # senao: K_b azul proibido -> alguma aresta VERMELHA (+c)
                lits.append(-c if red_forbidden else c)
            key = tuple(sorted(set(lits)))
            if not key:
                return -1
            if key not in dedup:
                dedup.add(key)
                clauses.append(list(key))
                added += 1
        return added

    n_red = add_shape(r, True)
    if n_red < 0:
        return None, None, None, "clausula vazia (r=%d degenerado)" % r
    n_blue = add_shape(b, False)
    if n_blue < 0:
        return None, None, None, "clausula vazia (b=%d degenerado)" % b

    meta = {"n": n, "group": g.name, "r": r, "b": b, "vars": nv,
            "edge_classes": nv, "clauses_red": n_red,
            "clauses_blue": n_blue, "clauses": len(clauses)}
    return nv, clauses, (classes, cls_lookup), meta


# ---------------------------------------------------- VERIFICADOR (do zero) ----
def verify_coloring(g: Group, r: int, b: int, red: set[int],
                    classes: list[tuple[int, int]]) -> tuple[bool, str]:
    """Reverifica do ZERO: enumera TODOS os subconjuntos de ordem r e b."""
    elems = g.elems

    def is_red(u: int, v: int) -> bool:
        d = g.op(g.inv(u), v)
        for i, cls in enumerate(classes):
            if d in cls:
                return (i + 1) in red
        raise RuntimeError("diferenca nao mapeada -- bug no grupo")

    for S in itertools.combinations(elems, r):
        if all(is_red(u, v) for u, v in itertools.combinations(S, 2)):
            return False, f"K_{r} vermelho presente, ex: {S}"
    for S in itertools.combinations(elems, b):
        if all(not is_red(u, v) for u, v in itertools.combinations(S, 2)):
            return False, f"K_{b} azul presente, ex: {S}"
    return True, "valid 2-colouring of K{}: no red K{}, no blue K{}".format(
        len(g), r, b)


def solve(kind: str, order: int, r: int, b: int) -> dict:
    from pysat.solvers import Cadical195

    g = make_group(kind, order)
    t0 = time.time()
    nv, clauses, payload, meta = encode(g, r, b)
    if nv is None:
        return {"n": order, "group": kind, "r": r, "b": b,
                "status": "ENCODE_ERROR", "detail": meta}
    classes, _ = payload
    enc_s = time.time() - t0

    t1 = time.time()
    with Cadical195(bootstrap_with=clauses) as s:
        sat = s.solve()
        model = s.get_model() if sat else None
    solve_s = time.time() - t1

    out = dict(meta)
    out.update({"encode_seconds": round(enc_s, 2),
                "solve_seconds": round(solve_s, 2),
                "total_seconds": round(time.time() - t0, 2)})

    if not sat or not model:
        out["status"] = "UNSAT"
        out["implies"] = ("nenhuma coloracao CAYLEY deste grupo; "
                          "NAO prova nada sobre K_n geral")
        return out

    red = {v for v in model if v > 0}
    ok, detail = verify_coloring(g, r, b, red, classes)
    out["status"] = "SAT" if ok else "SAT_INVALIDO"
    out["verified"] = ok
    out["detail"] = detail
    out["red_classes"] = sorted(red)
    if ok:
        out["implies"] = f"R({r},{b}) >= {len(g) + 1}"
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=["z2k", "cyclic"], default="cyclic")
    ap.add_argument("--order", type=int, default=36)
    ap.add_argument("--r", type=int, default=4)
    ap.add_argument("--b", type=int, default=6)
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    res = solve(args.group, args.order, args.r, args.b)
    print(json.dumps(res, indent=1))
    with open(RESULTS / "cayley_ramsey.jsonl", "a") as f:
        f.write(json.dumps(res) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
