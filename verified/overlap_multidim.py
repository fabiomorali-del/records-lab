"""C5 -- MULTIFATORACAO MULTIDIMENSIONAL: d=10 dimensoes exoticas.

INTERPRETACAO OPERACIONAL (declarada, porque o pedido e' aberto)
---------------------------------------------------------------
h e' fatorado como PRODUTO sobre d dimensoes:

    h(x_1,...,x_d) = prod_{j=1..d} f_j(x_j),    f_j: T^1 -> [0,1]

com a massa total fixada:  prod_j (media de f_j) = 1/2.

Entao, no toro unitario (x ciclico), com B_j(t) = <f_j, f_j(.-t)> e
M_j = media de f_j:

    O_t = int h(x)(1 - h(x+t)) dx
        = prod_j M_j  -  prod_j B_j(t_j)              [identidade, expande]
    C_t = O_t / (prod M_j) = 1 - prod_j rho_j(t_j),     rho_j = B_j / M_j

e como t varia INDEPENDENTEMENTE por coordenada:

    max_t C_t = 1 - prod_j min_t rho_j(t)              [SEPARA]

Logo o problema d-dimensional desacopla em d problemas 1D identicos, e

    C_d = 1 - (rho*)^d ,     rho* = max_f min_t rho(t)   (o otimo 1D)

PREVISAO (calculavel antes de rodar)
  rho* = 1 - 0.380855628 = 0.619144372  (recorde 1D)
  d=1  -> 0.380855628
  d=2  -> 1 - 0.61914^2  = 0.61666
  d=10 -> 1 - 0.61914^10 = 0.99173

Ou seja: a previsao e' que MAIS DIMENSOES PIORAM, e de forma catastrofica,
porque o produto de d correlacoes cada uma < 1 decai geometricamente.

O QUE ESTE ARQUIVO FAZ
  1. Mede rho* numericamente (1D, N celulas, verificador independente).
  2. CONFIRMA a identidade de fatoracao com grade explicita d=2 e d=3
     (constroi o array d-dimensional de verdade e calcula todos os shifts,
      sem usar a algebra -- se a identidade estiver errada, aparece aqui).
  3. Tabela d=1..10.
  4. CONTROLE: d=1 tem de reproduzir o problema 1D conhecido.

CONTROLE OBRIGATORIO
  Com d=1 o codigo d-dimensional tem de dar EXATAMENTE o valor 1D calculado
  pela mesma funcao de correlacao. Se nao der, a generalizacao esta' errada.
"""

import json
import os
import sys

import numpy as np
from scipy.optimize import minimize


def rho_perfil(f):
    """rho(t) = B(t)/M para t=0..N-1, ciclico. Lista de N valores."""
    N = len(f)
    M = f.mean()
    if M <= 1e-12:
        return None
    return np.array([np.dot(f, np.roll(f, -t)) / N / M for t in range(N)])


def otimiza_rho_estrela(N, seed=7):
    """max_f min_t rho(t)  sujeito a 0<=f<=1, media = 1/2."""
    rng = np.random.default_rng(seed)

    def softmin(f, beta=200.0):
        r = rho_perfil(f)
        if r is None:
            return 1e6
        # queremos MAXIMIZAR min r  =>  minimizar -logsumexp(-beta r)/beta
        z = -beta * r
        m = z.max()
        return -(m + np.log(np.exp(z - m).sum())) / beta

    cons = [{"type": "eq", "fun": lambda f: f.mean() - 0.5,
             "jac": lambda f: np.ones_like(f) / len(f)}]
    melhor = (-1.0, None)
    for t in range(6):
        if t == 0:
            f0 = np.full(N, 0.5)
        elif t == 1:
            # degrau: metade em 0, metade em 1
            f0 = np.zeros(N); f0[: N // 2] = 1.0
        else:
            f0 = np.clip(0.5 + 0.5 * rng.standard_normal(N), 0, 1)
        for beta in (20.0, 100.0, 500.0, 2000.0, 8000.0):
            r = minimize(lambda x: softmin(x, beta), f0, method="SLSQP",
                         bounds=[(0.0, 1.0)] * N, constraints=cons,
                         options={"maxiter": 300, "ftol": 1e-15})
            f0 = r.x
        f = np.clip(r.x, 0.0, 1.0)
        f = f + (0.5 - f.mean())
        f = np.clip(f, 0.0, 1.0)
        v = rho_perfil(f).min()
        if v > melhor[0]:
            melhor = (v, f.copy())
    return melhor


def overlap_d_dim(fs, verbose=False):
    """Constrói a grade d-dimensional EXPLICITA e calcula max_t C_t.

    Sem usar a algebra da fatoracao: materializa h = produto exterior e
    varre todos os shifts. E' o teste da identidade.
    """
    d = len(fs)
    N = len(fs[0])
    # h em grade N^d
    h = fs[0]
    for f in fs[1:]:
        h = np.multiply.outer(h, f)
    M = h.mean()
    idx = h.shape
    melhor = -np.inf
    melhor_t = None
    # varre todos os shifts ciclicos (N^d possibilidades)
    for t in np.ndindex(*([N] * d)):
        hs = h
        for j, tj in enumerate(t):
            hs = np.roll(hs, -tj, axis=j)
        O = float(np.mean(h * (1.0 - hs)))
        Ct = O / M
        if Ct > melhor:
            melhor, melhor_t = Ct, t
    if verbose:
        print(f"      max_t C_t = {melhor:.9f}  em t={melhor_t}")
    return melhor, melhor_t


def main():
    print("=" * 96)
    print("C5 -- MULTIFATORACAO EM d DIMENSOES: h = prod_j f_j,  prod_j M_j = 1/2")
    print("=" * 96)
    print("  previsao teorica:  C_d = 1 - (rho*)^d   (a fatoracao SEPARA)")
    print()

    # ---------- 1D: rho* em duas resolucoes
    print("  [1] rho* = max_f min_t rho(t), 1D")
    res = {}
    for N in (10, 20, 40):
        r, f = otimiza_rho_estrela(N)
        res[N] = (r, f)
        print(f"      N={N:>3}: rho* = {r:.9f}  -> C_1 = {1-r:.9f}")
    r20, f20 = res[20]
    r10, f10 = res[10]
    print(f"      referencia do recorde: 1 - 0.380855628 = {1-0.380855628:.9f}")
    print()

    # ---------- 2. CONTROLE: d=1 pela funcao d-dimensional
    print("  [2] CONTROLE: a funcao d-dimensional com d=1 deve reproduzir 1-rho*")
    C1_d, t1 = overlap_d_dim([f20])
    print(f"      d=1 (grade explicita): {C1_d:.9f}   1-rho*(N=20) = {1-r20:.9f}")
    ok1 = abs(C1_d - (1 - r20)) < 1e-9
    print(f"      {'OK' if ok1 else 'FALHOU -- generalizacao errada, abortar'}")
    if not ok1:
        return
    print()

    # ---------- 3. d=2 e d=3 com grade explicita (teste da identidade)
    print("  [3] IDENTIDADE DE FATORACAO testada em grade EXPLICITA")
    C2, t2 = overlap_d_dim([f20, f20], verbose=True)
    prev2 = 1 - r20 ** 2
    print(f"      d=2: medido={C2:.9f}  previsto 1-rho*^2={prev2:.9f}  "
          f"diff={C2-prev2:+.2e}")
    C3, t3 = overlap_d_dim([f10, f10, f10], verbose=True)
    prev3 = 1 - r10 ** 3
    print(f"      d=3: medido={C3:.9f}  previsto 1-rho*^3={prev3:.9f}  "
          f"diff={C3-prev3:+.2e}")
    print()

    # ---------- 4. Tabela d=1..10
    print("  [4] TABELA: C_d = 1 - (rho*)^d   com rho* do N=40")
    r40 = res[40][0]
    print(f"      {'d':>3} {'C_d':>14} {'vs 1D (recorde)':>17} {'vs nosso .39237':>17}")
    print("      " + "-" * 55)
    linhas = []
    for d in range(1, 11):
        Cd = 1 - r40 ** d
        print(f"      {d:>3} {Cd:>14.9f} {Cd-0.380855628:>+17.9f} "
              f"{Cd-0.3923736:>+17.9f}")
        linhas.append({"d": d, "C_d": float(Cd)})
    print()
    print("=" * 96)
    print("VEREDITO")
    print("=" * 96)
    C10 = 1 - r40 ** 10
    print(f"  C_10 (10 dimensoes exoticas) : {C10:.9f}")
    print(f"  C_1  (1 dimensao)            : {1-r40:.9f}")
    print(f"  piora em                     : {C10-(1-r40):+.9f}")
    print()
    print("  >>> A MULTIFATORACAO MULTIDIMENSIONAL NAO AJUDA: PIORA, e a piora")
    print("      cresce geometricamente com d. Mecanismo: max_t C_t = 1 - prod_j")
    print("      min rho_j, e um produto de d numeros < 1 decai como (rho*)^d.")
    print("      Cada dimensao adicional multiplica a correlacao por <= 0.62,")
    print("      o que EMPURRA o overlap para 1.")
    print()
    print("  O que a fatoracao de fato oferece: separabilidade. O problema d-dim")
    print("  desacopla em d copias 1D identicas, entao NAO ha informacao nova em")
    print("  aumentar d -- o otimo e' sempre o produto do otimo 1D, que e' pior.")
    os.makedirs("results", exist_ok=True)
    json.dump({"rho_estrela": {str(k): float(v[0]) for k, v in res.items()},
               "C1_grade": float(C1_d), "C2_grade": float(C2),
               "C3_grade": float(C3), "tabela": linhas},
              open("results/overlap_multidim.json", "w"), indent=1)
    print("\n  gravado: results/overlap_multidim.json")


if __name__ == "__main__":
    main()
