"""Cota inferior CERTIFICADA para K_q(n,R) por ponto dual racional exato.

POR QUE ESTE ARQUIVO EXISTE
  Em codigos de cobertura o upper bound e' barato (uma construcao, verificada por
  forca bruta). O lower bound e' caro: exige certificado. Todo ganho do
  AlphaEvolve/FunSearch e' no lado do UPPER. O lado que trava a tabela e' o LOWER.

  A relaxacao LP do set cover de cobertura:
      min  sum_w x_w          s.t.  sum_{w: d(v,w)<=R} x_w >= 1  para todo v
  O dual:
      max  sum_v y_v          s.t.  sum_{v: d(v,w)<=R} y_v <= 1  para todo w,  y>=0
  Qualquer y >= 0 viavel no dual da' LOWER BOUND valido: K_q(n,R) >= sum y.

  O PONTO CRITICO: float nao e' prova. Um LP resolvido em double devolve
  228.0000001 que pode ser 227.9999999. Para virar CERTIFICADO o y tem de ser
  RACIONAL e a viabilidade checada em aritmetica EXATA (Fraction). Este arquivo
  faz isso: resolve em float, reconstroi y como racional, checa A^T y <= 1
  exatamente, e so' entao reporta a cota.

  Se a checagem exata falhar, a cota e' rebaixada por escalonamento ate' ficar
  viavel -- e o valor rebaixado e' o que vale. Nunca o float.

ALVO: K_4(6,1). Tabela de Keri: 228..256. O 228 vem de "improved sphere-covering"
  (letra y). O 256 e' TRIVIAL (regra de comprimento sobre K_4(5,1)=64, sem letra).
  Cota de esfera pura: 4096/19 = 215.6 -> 216.

CONTROLES (resposta exata conhecida, tem de reproduzir):
  K_2(4,1)=4   K_2(5,1)=7   K_3(4,1)=9   K_3(5,1)=27   K_4(4,1)=24
"""
import argparse
import itertools
import json
import sys
import time
from fractions import Fraction

import numpy as np


def build(q, n, R):
    NW = q ** n
    W = np.zeros((NW, n), dtype=np.uint8)
    idx = np.arange(NW, dtype=np.int64)
    for k in range(n):
        W[:, k] = (idx // (q ** k)) % q
    A = np.zeros((NW, NW), dtype=np.float64)
    for p in range(n):
        A += (W[:, p][:, None] == W[:, p][None, :]).astype(np.float64)
    A = (A >= n - R).astype(np.float64)   # d(v,w) <= R  <=>  concordam em >= n-R
    return W, A


def lp_bound(A):
    from scipy.sparse import csr_matrix
    from scipy.optimize import linprog
    NW = A.shape[0]
    # primal: min 1'x  s.t.  -A x <= -1,  x >= 0
    res = linprog(c=np.ones(NW), A_ub=csr_matrix(-A), b_ub=-np.ones(NW),
                  bounds=(0, None), method="highs")
    if not res.success:
        return None, None, res.message
    # dual: max 1'y s.t. A^T y <= 1, y >= 0
    dres = linprog(c=-np.ones(NW), A_ub=csr_matrix(A.T), b_ub=np.ones(NW),
                   bounds=(0, None), method="highs")
    y = dres.x if dres.success else None
    return res.fun, y, "ok"


def exact_certify(A, y, den_cap=10 ** 9):
    """Reconstroi y como racional, checa viabilidade EXATA, devolve cota racional.

    Se A^T y > 1 em alguma coordenada, escala y para baixo pelo fator exato
    necessario -- a cota resultante continua valida e e' a que vale.
    """
    NW = A.shape[0]
    yf = np.asarray(y, dtype=np.float64)
    yf = np.where(yf < 1e-12, 0.0, yf)
    # reconstrucao racional com denominador comum
    fr = [Fraction(float(v)).limit_denominator(den_cap) for v in yf]
    D = 1
    for f in fr:
        D = D * f.denominator // np.gcd(D, f.denominator) if False else D
    # denominador comum via lcm (inteiro puro)
    from math import gcd
    D = 1
    for f in fr:
        d = f.denominator
        D = D * d // gcd(D, d)
    ints = np.array([int(f * D) for f in fr], dtype=object)
    # violacao exata: max_w (A^T y)_w  em inteiros/D
    At = np.asarray(A.T, dtype=np.int64)
    viol = 0
    for w in range(NW):
        s = int(np.dot(At[w], ints))
        if s > viol:
            viol = s
    # escalonamento exato: se viol > D, dividir por viol/D
    scale = Fraction(D, viol) if viol > D else Fraction(1)
    total = Fraction(int(sum(ints)), D) * scale
    return {
        "bound": total,
        "bound_float": float(total),
        "denominator": D,
        "max_violation_ratio": float(Fraction(viol, D)),
        "exact_feasible": viol <= D,
        "nnz_dual": int(sum(1 for i in ints if i)),
        "y_frac": [str(f * scale) for f in fr],
    }


def verify_bound(A, yf, bound):
    """Verificacao INDEPENDENTE da cota, por caminho diferente:
    constroi y como Fraction a partir de strings, recheca viabilidade e soma."""
    NW = A.shape[0]
    y = [Fraction(s) for s in yf]
    At = np.asarray(A.T, dtype=np.int64)
    for w in range(NW):
        s = Fraction(0)
        for v in np.nonzero(At[w])[0]:
            s += y[int(v)]
        if s > 1:
            return False, f"viola em w={w}: {s} > 1"
    tot = sum(y)
    if tot != bound:
        return False, f"soma {tot} != cota {bound}"
    return True, f"dual viavel exato, cota {tot} = {float(tot):.10f}"


def sphere(q, n, R):
    from math import comb
    V = sum(comb(n, j) * (q - 1) ** j for j in range(R + 1))
    return -(-q ** n // V), V


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--R", type=int, default=1)
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()

    if a.control:
        known = {(2, 4, 1): 4, (2, 5, 1): 7, (3, 4, 1): 9, (3, 5, 1): 27,
                 (4, 4, 1): 24}
        print("=== CONTROLES (K exato conhecido; LP deve dar <= K)")
        ok_all = True
        for (q, n, R), K in known.items():
            _, A = build(q, n, R)
            t0 = time.time()
            lp, y, msg = lp_bound(A)
            sp, V = sphere(q, n, R)
            cert = exact_certify(A, y)
            v, det = verify_bound(A, cert["y_frac"], cert["bound"])
            ok = v and cert["bound"] <= K
            ok_all &= ok
            print(f"  K_{q}({n},{R})={K}: LP={lp:.6f} esfera={sp} "
                  f"cert={cert['bound_float']:.6f} exato={cert['exact_feasible']} "
                  f"indep={v} <=K:{cert['bound']<=K} ({time.time()-t0:.1f}s)")
        print("CONTROLES:", "PASS" if ok_all else "FAIL")
        return 0 if ok_all else 1

    _, A = build(a.q, a.n, a.R)
    sp, V = sphere(a.q, a.n, a.R)
    print(f"K_{a.q}({a.n},{a.R})  mundo={a.q**a.n}  bola={V}  esfera={sp}")
    t0 = time.time()
    lp, y, msg = lp_bound(A)
    print(f"  LP float = {lp:.10f}  ({time.time()-t0:.1f}s)  [{msg}]")
    cert = exact_certify(A, y)
    v, det = verify_bound(A, cert["y_frac"], cert["bound"])
    print(f"  CERTIFICADO RACIONAL = {cert['bound']} = {cert['bound_float']:.10f}")
    print(f"  denominador={cert['denominator']}  nnz={cert['nnz_dual']}  "
          f"viol_ratio={cert['max_violation_ratio']:.12f}")
    print(f"  viabilidade exata={cert['exact_feasible']}  verificacao independente={v}")
    if not v:
        print(f"  FALHOU: {det}")
        return 1
    print(f"  COTA CERTIFICADA: K_{a.q}({a.n},{a.R}) >= {cert['bound_float']:.10f}")
    out = f"results/lpbound_q{a.q}n{a.n}R{a.R}.json"
    json.dump({**cert, "q": a.q, "n": a.n, "R": a.R, "lp_float": lp,
               "sphere": sp, "verified": True, "detail": det},
              open(out, "w"), indent=1)
    print(f"  -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
