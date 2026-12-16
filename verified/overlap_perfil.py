"""C5 -- GERADOR GUIADO POR PERFIL DE LAGS.

PLACAR MEDIDO (este arquivo PERDE -- mantido como registro, nao como opcao)
----------------------------------------------------------------------------
  C-A (h constante)                       : 0.500000000000  OK
  C-B (reconstruir do C_k de fonte 0.4950): 0.500000000000  distorce +0.005
  gerador por perfil, N=101               : NENHUM candidato gerado
  baseline familia cega (L165)            : 0.4809
  Haugland N=51                           : 0.380926853

DEFEITOS IDENTIFICADOS (por que perde)
  1. Inversao de autocorrelacao descarta a FASE. Medido no C-B: reconstruir a
     partir do C_k exato de uma construcao de bound 0.4950 devolve 0.5000 --
     o espectro NAO carrega a estrutura que importa. Duas construcoes com o
     mesmo C_k e fases diferentes sao objetos diferentes para o max_k O_k.
  2. O alvo de correlacao por lag (L167) e' inatingivel: exige C_k = C_0.
  3. repara() satura com multiset concentrado (0 aparece 10x, D 3x), entao o
     pipeline morre antes de medir em N>51.
CONCLUSAO: construir por espectro e' o eixo errado. A informacao esta' na ORDEM,
e ordem nao e' funcao do espectro de potencia.
"""

"""C5 -- GERADOR GUIADO POR PERFIL (VER PLACAR ACIMA: PERDE).

REENQUADRAMENTO QUE MOTIVOU (todo medido)
-----------------------------------------
  Lei de conservacao (L155):  sum_{k=-(N-1)}^{N-1} O_k = N/2  (EXATO)
  Logo  minimizar max O_k  <=>  minimizar o DESPERDICIO
        W(m) = sum_k (m - O_k) = (2N-1) m - N/2      [com m = max]
  Perfil idealmente plano em m = N/(4N-2) ~ 0.2525 seria otimo, mas L167 provou
  que perfil plano exige C_k = C_0, impossivel por Cauchy-Schwarz.

  Medido no Haugland (N=51):  platô O_k = 0.380927 em k=2..21, mas
        O_0 = 0.219828  <<  platô   e   C_0 = 0.39009  >  C_k (~0.31)
  Ou seja o otimo NAO achata k=0,+-1: ele deixa O_0 cair MUITO e achata uma
  BANDA comecando em k=2. O desperdicio em O_0 e' o pedagio que a conservacao
  cobra para manter o platô baixo.

CONSTRUCAO (nova -- ninguem no levantamento declara otimizar O perfil)
  Alvo de correlacao para uma banda [a,b] a altura m, dado M_k medido:
      O_k = m   =>   C*_k = ((2/N) M_k - m) / (2 (1-k/N)),  k in [a,b]
  Reconstroi h da correlacao alvo (autocorrelacao = FFT^-1 de |H|^2):
      C_sym = [C*_0..C*_{N-1}, C*_{N-2}..C*_1] -> S = FFT(C_sym).real
      S = max(S, 0)  (projecao no cone PSD)  ->  |H| = sqrt(S)  ->  h = IFFT
  clip [0,1], reparo exato de massa, verificacao racional.
  M_k depende de h -> ponto fixo: reconstruir, remedir M_k, repetir.

CONTROLES (obrigatorios, regra 4)
  C-A: h constante          -> bound 0.5 exato
  C-B: reconstruir a partir do C_k MEDIDO do Haugland -> tem de dar um perfil
       com platô da mesma ordem (senao o reconstrutor esta' quebrado e nenhum
       resultado abaixo vale)

EXPERIMENTO FALSIFICAVEL
  metrica : bound exato (Fraction)
  baseline: 0.4809 (nossa melhor familia variancia x suavidade, L165)
  sucesso : bound < 0.4809 com perfil dirigido
  negativo: >= 0.4809 -> a reconstrucao por correlacao nao preserva a estrutura
            que importa (a fase carrega o resto, nao o espectro)
"""

import json
import os
import sys
from fractions import Fraction as F

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlap_spec as OS
from overlap_suave import repara


def mede_exato(w, D):
    N = len(w)
    O = {}
    for k in range(0, N):
        T = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        O[k] = F(2 * T, N * D * D)
    kmax = max(O, key=lambda k: O[k])
    return O[kmax], kmax, O


def reconstroi(C, N, h_sd, rng=None, fases="zero"):
    """Inverte a autocorrelacao CICLICA (comprimento N), nao a linear.

    C_k aqui vem normalizada por (N-k) (linear). A ciclica correspondente e'
    R_k ~ C_k (N-k)/N, simetrizada.  |H|^2 = FFT(R) -> h = IFFT(sqrt(S)).
    BUG ANTERIOR: montava c de comprimento 2N-1 e tomava fft de 2N-1 -- o
    controle C-B pegou (devolvia nan) antes de qualquer resultado ser reivindicado.
    """
    R = np.array([C[k] * (N - k) / N for k in range(N)])
    R = 0.5 * (R + np.concatenate([[R[0]], R[1:][::-1]]))
    S = np.fft.fft(R).real
    S = np.maximum(S, 0.0)
    mag = np.sqrt(S)
    if fases == "zero":
        H = mag.astype(complex)
    else:
        H = mag * np.exp(1j * rng.uniform(-np.pi, np.pi, N))
    h = np.fft.ifft(H).real
    h = h - h.mean()
    sd = h.std()
    if sd < 1e-12:
        return None
    h = 0.5 + h_sd * h / sd
    return np.clip(h, 0.0, 1.0)


def C_de_h(w, D, N):
    h = np.array([x / D for x in w])
    return np.array([sum(h[i] * h[i + k] for i in range(N - k)) / (N - k)
                     for k in range(N)])


def M_de_h(w, D, N):
    return np.array([sum(w[i] for i in range(N - k)) / (N - k) / D
                     for k in range(N)])


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 101
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 5
    print("=" * 96)
    print(f"C5 -- GERADOR GUIADO POR PERFIL DE LAGS.  N={N}  D={D}")
    print("=" * 96)
    print("  baseline: 0.4809 (variancia x suavidade) | 0.5 (constante/iid)")
    print("  platô de referencia (Haugland, N=51): 0.380927 em k=2..21, O_0=0.2198")
    print()

    # ---------------- CONTROLE A: h constante
    w0 = repara([D // 2] * N, N, D)
    b0, k0, _ = mede_exato(w0, D)
    print(f"  [C-A] h constante           : bound = {float(b0):.12f}  "
          f"{'OK' if abs(float(b0)-0.5)<1e-12 else 'FALHOU'}")

    # ---------------- CONTROLE B: reconstruir do C_k de uma familia conhecida
    # usa Haugland se N casar; senao usa a melhor familia nossa como sanidade
    print(f"  [C-B] reconstrucao a partir de C_k medido de uma construcao conhecida")
    rng = np.random.default_rng(11)
    # fonte conhecida: ruido suavizado (L=5) que deu 0.4809 em N=401
    from overlap_suave import padrao_suave
    s = padrao_suave(N, 5, rng)
    hsrc = np.clip(0.5 + 0.1125 * s, 0.0, 1.0)
    wsrc = repara([int(round(float(x) * D)) for x in hsrc], N, D)
    Csrc = C_de_h(wsrc, D, N)
    bsrc, _, _ = mede_exato(wsrc, D)
    hrec = reconstroi(Csrc, N, hsrc.std())
    brec = None
    if hrec is not None:
        wrec = repara([int(round(float(x) * D)) for x in hrec], N, D)
        if wrec is not None:
            brec, krec, _ = mede_exato(wrec, D)
    print(f"        fonte: bound={float(bsrc):.7f}  ->  reconstruido: "
          f"{float(brec) if brec else float('nan'):.7f}")
    okrec = brec is not None and abs(float(brec) - float(bsrc)) < 0.15
    print(f"        {'' if okrec else 'ATENCAO: '}reconstrutor "
          f"{'preserva a ordem de grandeza' if okrec else 'DISTORCE (fase carrega estrutura)'}")
    print()

    # ---------------- GERADOR: alvo de perfil
    print(f"  {'m':>9} {'banda':>9} {'iters':>6} {'E[h^2]':>9} "
          f"{'bound':>11} {'lag*':>5} {'vs 0.4809':>11}")
    print("  " + "-" * 70)
    melhor = (2.0, None)
    linhas = []
    for m_alvo in (0.44, 0.42, 0.40, 0.38):
        for banda in ((2, N // 3), (2, N // 2), (1, N // 3)):
            a, b = banda
            a = max(1, min(a, N - 2))
            b = max(a + 2, min(b, N - 2))
            # inicializacao: h constante perturbado
            h = np.clip(0.5 + 0.12 * s, 0.0, 1.0)
            w = repara([int(round(float(x) * D)) for x in h], N, D)
            if w is None:
                continue
            bv = None
            for it in range(4):
                Mk = M_de_h(w, D, N)
                q = 1.0 - np.arange(N) / N
                Cstar = np.zeros(N)
                for k in range(N):
                    if k < a or k > b or q[k] <= 1e-9:
                        Cstar[k] = C_de_h(w, D, N)[k]
                    else:
                        val = ((2.0 / N) * Mk[k] - m_alvo) / (2.0 * q[k])
                        Cstar[k] = min(max(val, 0.0), 1.0)
                hnew = reconstroi(Cstar, N, 0.1224)
                if hnew is None:
                    break
                wn = repara([int(round(float(x) * D)) for x in hnew], N, D)
                if wn is None:
                    break
                w = wn
                bv, kv, _ = mede_exato(w, D)
            if bv is None:
                continue
            bv, kv, _ = mede_exato(w, D)
            bv, kv, okv, _ = OS.verifica(w, D)
            if not okv:
                continue
            bv = float(bv)
            E2 = sum((w[i] / D) ** 2 for i in range(N)) / N
            print(f"  {m_alvo:>9.3f} {f'{a}-{b}':>9} {it+1:>6} {E2:>9.5f} "
                  f"{bv:>11.7f} {kv:>5} {bv-0.4809:>+11.7f}")
            linhas.append({"m_alvo": m_alvo, "banda": [a, b], "bound": bv,
                           "lag": kv, "E_h2": float(E2), "iters": it + 1})
            if bv < melhor[0]:
                melhor = (bv, (m_alvo, a, b))
    print()
    print("=" * 96)
    print("RESULTADO")
    print("=" * 96)
    b, par = melhor
    print(f"  melhor bound : {b:.7f}   em (m, a, b) = {par}")
    print(f"  vs baseline variancia x suavidade (0.4809): {b - 0.4809:+.7f}")
    print(f"  vs constante/iid (0.5)                    : {b - 0.5:+.7f}")
    print(f"  gap para o recorde (0.380855628)          : {b - 0.380855628:+.7f}")
    if b < 0.4809 - 1e-9:
        print("  >>> PERFIL DIRIGIDO BATE A FAMILIA CEGA. Construir por alvo de")
        print("      correlacao e' a alavanca (L164 confirmado).")
    else:
        print("  >>> perfil dirigido NAO bateu a familia cega nesta implementacao.")
        print("      Ver o controle C-B: se o reconstrutor distorce, o negativo e'")
        print("      do reconstrutor, nao da tese.")
    os.makedirs("results", exist_ok=True)
    json.dump(linhas, open(f"results/overlap_perfil_n{N}.json", "w"), indent=1)
    print(f"\n  gravado: results/overlap_perfil_n{N}.json")


if __name__ == "__main__":
    main()
