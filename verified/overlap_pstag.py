"""C5 -- HIBRIDO P-STAG: plateau-aware staggered transfer com lacunas EXATAS.

O QUE ESTE ARQUIVO TENTA, E COM QUE BASE
----------------------------------------
Base medida nesta sessao (nao suposta):
  (a) sum_k O_k = N/2 EXATO -> o otimo e' water-filling, nao pico (L155).
  (b) Haugland n=51 tem 38 de 101 lags dentro de 1e-4..1e-10 do maximo, e a
      contagem e' estavel de D=1e12 a D=1e15 (resolucao nao e' limitante).
      O certificado Lean de 9408 celulas tem 3102/9408 = 33% em 1e-6 (L158).
      Logo o ativo NAO e' pequeno: e' ~1/3 dos lags.
  (c) LSE sobre incrementos exatos e' estado da arte publicado (BalAlperen,
      U8 do compendio). Nao e' ideia nossa -- e' o que a busca densa revelou.
  (d) O lift dobrando e' ponto fixo exato: 0.380927030014 de n=51 a n=816,
      delta 0.00e+00 (L152).

PORTANTO o hibrido correto nao e' "outra tecnica exotica". E':
  1. LACUNAS EXATAS: g_k = T_max - T_k em inteiros Python (arbitrarios).
  2. PROPOSTA: transferencia escalonada (u,v) -> (u+d, v-d) em pares
     adjacentes com paridade alternada -- preserva a soma e so' altera o grau
     de liberdade interno do par.
  3. AVALIACAO: LSE sobre as lacunas (float so' aqui): tau*log sum exp(g_k/tau).
     Com g_k exato, tau pode ir a ~1e-15 sem cancelamento.
  4. CONFIRM-REJECT: o movimento so' entra se o verificador EXATO em inteiros
     aprovar e o maximo nao subir. Nada nao-verificado sobrevive.
  5. PLATO: aceitar movimentos que mantem o maximo (o ativo tem 1/3 dos lags);
     o progresso vem de baixar o PLATO, nao o pico.

EXPERIMENTO FALSIFICAVEL
------------------------
  metrica unica : bound (max sobre os 2N-1 lags), fracao exata
  baseline      : Haugland elevado por dobra = 0.380927030014 em n=102
  orcamento     : argv segundos
  sucesso       : bound < baseline (estritamente, verificado)
  negativo      : bound == baseline -> o transfer escalonado nao move o otimo
                  elevado; registrar com o custo (L117)
"""

import json
import os
import sys
import time
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/fabio/.hermes/cache/scratch/c5ref")
import overlap_spec as OS
import overlap_lift as OL


def T_todos(w, D):
    """T_k exato para os 2N-1 lags."""
    N = len(w)
    T = {}
    for k in range(-(N - 1), N):
        if k >= 0:
            T[k] = sum(w[i] * (D - w[i + k]) for i in range(N - k))
        else:
            m = -k
            T[k] = sum(w[j + m] * (D - w[j]) for j in range(N - m))
    return T


def delta_T(w, D, p, q, d):
    """Variacao EXATA de todos os T_k ao fazer w[p] += d, w[q] -= d."""
    N = len(w)
    out = {}
    wp, wq = w[p], w[q]
    for k in range(-(N - 1), N):
        velho = 0
        novo = 0
        if k >= 0:
            rng = range(0, N - k)
            for i in rng:
                j = i + k
                if i == p or j == p or i == q or j == q:
                    velho += w[i] * (D - w[j])
                    a, b = w[i], w[j]
                    if i == p:
                        a = wp + d
                    elif i == q:
                        a = wq - d
                    if j == p:
                        b = wp + d
                    elif j == q:
                        b = wq - d
                    novo += a * (D - b)
        else:
            m = -k
            for j in range(0, N - m):
                i = j + m
                if i == p or j == p or i == q or j == q:
                    velho += w[i] * (D - w[j])
                    a, b = w[i], w[j]
                    if i == p:
                        a = wp + d
                    elif i == q:
                        a = wq - d
                    if j == p:
                        b = wp + d
                    elif j == q:
                        b = wq - d
                    novo += a * (D - b)
        if velho != novo:
            out[k] = novo - velho
    return out


def lse(T, tau):
    """tau*log(sum exp((T_k - M)/tau)). M = max INTERNO, sempre <= 0.

    BUG REGISTRADO (L159): a versao anterior recebia M de fora; se o dict
    passado tinha maximo maior que M, z ficava positivo e exp estourava
    (OverflowError). M tem de ser calculado DENTRO, nunca emprestado.
    """
    import math
    M = max(T.values())
    tot = 0.0
    for v in T.values():
        z = (M - v) / tau
        if z < -700.0:
            continue
        if z > 0.0:
            z = 0.0
        tot += math.exp(z)
    return M - tau * math.log(max(tot, 1e-300))


def main():
    N0 = 51
    niveis = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    D = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    seg = float(sys.argv[3]) if len(sys.argv) > 3 else 120

    import haugland_2016 as HG
    w = OL.repara([int(round(float(x) * D)) for x in HG.h_values], N0, D)
    for _ in range(niveis):
        w = OL.repara(list(OL.eleva(w, len(w))), 2 * len(w), D)
    N = len(w)
    T = T_todos(w, D)
    b0, k0, ok0, _ = OS.verifica(w, D)
    print("=" * 80)
    print(f"C5 P-STAG -- hibrido plateau-aware, N={N}, D={D}, {seg:.0f}s")
    print("=" * 80)
    print(f"  baseline (Haugland x2^{niveis}): {float(b0):.15f} lag={k0}")
    print(f"  recorde publicado             : 0.380855628331948071 (N=9.633.792)")
    print(f"  ativo (<=1e-6 do max)         : "
          f"{sum(1 for v in T.values() if v >= max(T.values())*(1-1e-6))}/{len(T)}")
    print()
    # CONTROLE (L139): delta_T incremental vs recomputacao completa
    import random as _r
    _rng = _r.Random(0)
    _bad = 0
    for _ in range(6):
        _p = _rng.randrange(N - 1)
        _dmax = min(w[_p], D - w[_p + 1])
        if _dmax <= 0:
            continue
        _d = max(1, _dmax // 4)
        _dd = delta_T(w, D, _p, _p + 1, _d)
        _w2 = list(w); _w2[_p] += _d; _w2[_p + 1] -= _d
        _T2 = T_todos(_w2, D)
        for _k, _inc in _dd.items():
            if T[_k] + _inc != _T2[_k]:
                _bad += 1
        if set(_dd) != {k for k in T if T[k] != _T2[k]}:
            _bad += 1
    print(f"  [controle] delta_T incremental: "
          f"{'OK' if _bad == 0 else 'FALHOU (' + str(_bad) + ')'}")
    if _bad:
        print("  abortando: delta_T incorreto invalidaria tudo.")
        return

    tau_escala = float(max(T.values()))
    tau = tau_escala * 1e-3
    melhor_w, melhor_T = list(w), dict(T)
    t0 = time.time()
    ace = tent = 0
    melh = False
    while time.time() - t0 < seg:
        for paridade in (0, 1):
            for p in range(paridade, N - 1, 2):
                q = p + 1
                dmax = min(w[p], D - w[q])
                if dmax <= 0:
                    continue
                for frac in (1, 2, 4, 8, 16):
                    d = dmax // frac
                    if d <= 0:
                        continue
                    tent += 1
                    dd = delta_T(w, D, p, q, d)
                    Tn = dict(T)
                    for k, inc in dd.items():
                        Tn[k] += inc
                    mx = max(Tn.values())
                    mxo = max(T.values())
                    if mx > mxo:
                        continue
                    if lse(Tn, tau) + 1e-9 < lse(T, tau):
                        w[p] += d
                        w[q] -= d
                        T = Tn
                        ace += 1
                        if mx < max(melhor_T.values()):
                            melhor_T, melhor_w = dict(T), list(w)
                            melh = True
                            print(f"      {float(F(2*mx, N*D*D)):.15f} "
                                  f"em t+{time.time()-t0:.0f}s", flush=True)
                        break
                if time.time() - t0 >= seg:
                    break
            if time.time() - t0 >= seg:
                break
        tau *= 0.85
        if tau < max(T.values()) * 1e-12:
            break
    print()
    bv, kv, okv, motv = OS.verifica(melhor_w, D)
    print("=" * 80)
    print("RESULTADO")
    print("=" * 80)
    print(f"  baseline : {float(b0):.15f}")
    print(f"  final    : {float(bv):.15f}  lag={kv}  verificado={okv}")
    print(f"  melhora  : {float(b0)-float(bv):+.3e}")
    print(f"  tent/ace : {tent:,}/{ace:,}   tempo {time.time()-t0:.0f}s")
    print(f"  recorde  : 0.380855628331948071   gap {float(bv)-0.380855628331948071:+.3e}")
    if float(bv) < float(b0) - 1e-15:
        print("  >>> SUCESSO: o transfer escalonado com lacunas exatas MOVE o")
        print("      otimo elevado. Escalar N agora tem base empirica.")
    else:
        print("  >>> NEGATIVO: nao moveu. O otimo de Haugland elevado e' estavel")
        print("      sob transfer escalonado nesse orcamento (L117: custo registrado).")
    os.makedirs("results", exist_ok=True)
    json.dump({"N": N, "D": D, "baseline": float(b0), "final": float(bv),
               "verificado": bool(okv), "tent": tent, "ace": ace,
               "w": melhor_w}, open(f"results/overlap_pstag_n{N}.json", "w"),
              indent=1)
    print(f"\n  gravado: results/overlap_pstag_n{N}.json")


if __name__ == "__main__":
    main()
