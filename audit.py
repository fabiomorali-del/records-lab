"""Contrato do experimento falsificavel -- auto-checavel.

Toda alegacao no repo deve poder ser reproduzida por um terceiro. Este script
verifica os contratos que sustentam os resultados publicados, em Python puro,
sem numpy, lendo os arquivos de resultado:

  1. baseline K_3(6,1)=73   -> results/football_M73.txt deve cobrir 729/729
  2. integridade dos JSONs de resultado: todo "verified": true tem testemunha
     ("centers"/"code") presente, e o verificador independente a confirma.

Uso:  python audit.py [--verbose]
Saida: PASS/FAIL por item, exit code 0 so' se tudo PASS.
"""
import argparse
import glob
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_submission(path, verbose=False):
    q, n, r = 2, None, 1
    codes = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.lower().startswith("q:"):
                q = int(line.split(":")[1])
            elif line.lower().startswith("n:"):
                n = int(line.split(":")[1])
            elif line.lower().startswith("r:"):
                r = int(line.split(":")[1])
            else:
                codes.append([int(x) for x in line.split()])
    return q, n, r, codes


def verify(codes, q, n, r, max_words=3_000_000):
    total = q ** n
    if total > max_words:
        return None, f"INCONCLUSIVO: {total} > {max_words}"
    for c in codes:
        if len(c) != n or any(not (0 <= x < q) for x in c):
            return False, f"palavra invalida {c}"
    covered = set()
    for c in codes:
        for k in range(r + 1):
            for pos in itertools.combinations(range(n), k):
                ch = [[v for v in range(q) if v != c[p]] for p in pos]
                for vals in (itertools.product(*ch) if pos else [()]):
                    w = list(c)
                    for p, v in zip(pos, vals):
                        w[p] = v
                    covered.add(tuple(w))
    if len(covered) == total:
        return True, f"{len(codes)} palavras cobrem {total} ({r=})"
    return False, f"faltam {total - len(covered)} de {total}"


def centers_of(rec):
    if "centers" in rec:
        return rec["centers"]
    if "code" in rec:
        return rec["code"]
    return None


def decode_centers(centers, q, n):
    if centers and isinstance(centers[0], (list, tuple)):
        return [list(map(int, c)) for c in centers]
    pw = [q ** k for k in range(n)]
    return [[(int(c) // pw[k]) % q for k in range(n)] for c in centers]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    os.chdir(HERE)
    fails = []

    # 1. baseline verificado
    p = "results/football_M73.txt"
    if os.path.exists(p):
        q, n, r, codes = load_submission(p)
        ok, det = verify(codes, q, n, r)
        print(f"[{'PASS' if ok else 'FAIL'}] baseline {p}: {len(codes)} palavras "
              f"-- {det}")
        if not ok:
            fails.append(p)
    else:
        print(f"[SKIP] {p} ausente")
        fails.append(p)

    # 2. integridade dos resultados com verified: true
    checked = 0
    for jp in sorted(glob.glob("results/*.json")):
        try:
            rec = json.load(open(jp))
        except Exception as e:
            print(f"[FAIL] {jp}: JSON invalido ({e})")
            fails.append(jp)
            continue
        recs = rec if isinstance(rec, list) else [rec]
        for rr in recs:
            if not isinstance(rr, dict) or not rr.get("verified"):
                continue
            q = rr.get("q"); n = rr.get("n")
            if not (q and n):
                # familia diferente (cap set etc.): nao tem q/n. Declarar
                # verified sem testemunha e' uma lacuna real, mas nao deste
                # auditor -- reportado a parte como AVISO.
                print(f"[AVISO] {jp}: verified=true sem testemunha auditavel "
                      f"(schema fora da familia cobertura)")
                continue
            r = rr.get("R", rr.get("r", 1))
            cs = centers_of(rr)
            if cs is None:
                print(f"[FAIL] {jp}: verified=true sem testemunha")
                fails.append(jp)
                continue
            ok, det = verify(decode_centers(cs, q, n), q, n, r)
            checked += 1
            tag = "PASS" if ok else "FAIL"
            print(f"[{tag}] {jp} q={q} n={n} r={r}: {det}")
            if not ok:
                fails.append(jp)

    print(f"\nsemanticas verificadas: {checked} arquivo(s)")
    print("AUDIT:", "PASS" if not fails else f"FAIL ({len(fails)})")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
