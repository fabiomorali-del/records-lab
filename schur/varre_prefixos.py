"""Varre TODOS os prefixos de uma coloracao como candidatos a S-template.

EXATO (sem SAT, sem heuristica). Algoritmo incremental O(p) em inteiros grandes:

  M_c(p) = bitmask de A_c inter [1,p]
  D_c(p) = bitmask das somas x+y com x,y em M_c(p)   (x+y <= 2p)

  ao inserir y = p na cor c(p):
      M_c |= 1<<y ;  D_c |= M_c << y      (pares novos (x,y), x em M_c(p))
  as outras cores nao mudam.

  linear-sum-free(c,p) <=> (D_c & M_c) == 0
  wrap-free(c,p)       <=> ((D_c >> p) & M_c) == 0
  template(p,s)        <=> p em A_s
                           & linear-sum-free(s,p)
                           & wrap-free(c,p) para todo c != s

  (prova: wrap = existe x+y>p com x,y em A_c e x+y-p em A_c
          <=> existe z em M_c com p+z em D_c ; (D_c >> p) tem bit z
          <=> (D_c >> p) & M_c != 0.)

Calibracao: em schur-8 o maximo TEM de ser 4095 (medido por forca bruta
O(p^2) em L108). Se nao for, o metodo esta' errado.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).parent


def carrega(arq):
    p = Path(arq)
    if not p.is_absolute():
        p = AQUI / p
    return [int(ch) for ch in p.read_text().strip()]


def varre(cores, n, pmin=1, pmax=None, verbose=True):
    P = len(cores)
    if pmax is None:
        pmax = P
    pmax = min(pmax, P)
    M = [0] * n
    D = [0] * n
    validos = []
    for p in range(1, pmax + 1):
        c = cores[p - 1]
        M[c] |= 1 << p
        D[c] |= M[c] << p
        if p < pmin:
            continue
        # candidatos a cor especial: as cores cujo conjunto contem p
        for s in range(n):
            if not ((M[s] >> p) & 1):
                continue
            if D[s] & M[s]:
                continue                       # soma linear dentro de A_s
            ok = True
            for c2 in range(n):
                if c2 == s:
                    continue
                if (D[c2] >> p) & M[c2]:
                    ok = False
                    break
            if ok:
                validos.append((p, s))
                if verbose:
                    print(f"  p={p}: TEMPLATE, especial em {s}, "
                          f"taxa={p**(1.0/(n-1)):.6f}", flush=True)
    return validos


def main():
    arq = sys.argv[1]
    n = int(sys.argv[2])
    pmin = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    pmax = int(sys.argv[4]) if len(sys.argv) > 4 else None
    cores = carrega(arq)
    print(f"{arq}: {len(cores)} elementos, n={n}")
    v = varre(cores, n, pmin, pmax)
    print(f"total de p validos: {len(v)}")
    if v:
        p, s = max(v)
        print(f"MAXIMO = {p} (especial {s})  taxa = {p**(1.0/(n-1)):.6f}")
    return v


if __name__ == "__main__":
    main()
