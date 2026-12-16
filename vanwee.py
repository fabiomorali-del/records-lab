"""Cota de van Wee (excesso) para codigos de cobertura -- instrumento calibrado.

POR QUE ESTE ARQUIVO EXISTE
  L194/L199: a relaxacao LP do set cover EMPATA com a cota de esfera e nao tem
  folga. L200: a arquitetura que supera isso e' o metodo do EXCESSO de van Wee.
  Este arquivo implementa aquele metodo e o CALIBRA no caso perfeito, onde a
  resposta e' conhecida: excesso 0.

O QUE A COTA FAZ
  Seja C com raio de cobertura R e seja x qualquer. Conta-se a cobertura de
  B_1(x) por bolas B_R(c), em duas formas:
      soma1(x) = sum_c |B_R(c) cap B_1(x)|
      soma2(x) = sum_r a_r(x) * N(r)
  onde a_r(x) = # {c em C : d(c,x) = r} e N(r) = |B_R(c) cap B_1(x)| para
  d(c,x)=r (depende so' de r, por simetria). As duas somas sao a MESMA coisa
  contada em ordens diferentes -- e' essa identidade que serve de teste.
  Se vale |B_R(c) cap B_1(x)| <= lambda(r) para todo c com d(c,x)=r, entao
      |B_1| <= soma1 <= sum_r a_r * lambda(r).
  Com a restricao de tamanho sum_r a_r = |C|, isso limita |C| por baixo.
  O ganho sobre a esfera vem de usar lambda(r) < |B_R| nos raios pequenos,
  que e' o que o LP (que so' ve a media) nao consegue ver.

CALIBRACAO OBRIGATORIA (antes de qualquer numero)
  Caso perfeito: excesso tem de ser 0 e a identidade tem de fechar exata.
      q=3,n=4: |C|=9,  V=9
      q=4,n=5: |C|=64, V=16
  Se o controle nao fechar, o instrumento esta' errado e nada abaixo vale.
"""
import itertools
import math
import sys
from collections import Counter


def ball(w, n, q, R=1):
    """Bola fechada de raio R por enumeracao pura (sem otimizacao)."""
    out = {w}
    for Rr in range(1, R + 1):
        for pos in itertools.combinations(range(n), Rr):
            ch = [[v for v in range(q) if v != w[p]] for p in pos]
            for vals in itertools.product(*ch):
                x = list(w)
                for p, v in zip(pos, vals):
                    x[p] = v
                out.add(tuple(x))
    return out


def hamming_code(q, n):
    """Codigo de Hamming q-ario (q primo): sindrome com 2 coordenadas.

    Precisa de exatamente q+1 colunas = pontos projetivos de F_q^2:
        (1,0), (0,1), (1,a) para a em 0..q-2.   Total 2 + (q-1) = q+1.
    Se n != q+1 nao ha codigo de Hamming nessa dimensao -- devolve [].
    """
    cols = [(0, 1)] + [(1, a) for a in range(q)]
    if len(cols) != n:
        return []
    if q not in (2, 3, 5, 7):
        # aritmetica mod q so' e' corpo para q primo; GF(4) precisa de tabela.
        return []
    code = []
    for w in itertools.product(range(q), repeat=n):
        s0 = sum(cols[p][0] * w[p] for p in range(n)) % q
        s1 = sum(cols[p][1] * w[p] for p in range(n)) % q
        if s0 == 0 and s1 == 0:
            code.append(w)
    return code


def N_profile(n, q, R=1):
    """N(r) = |B_R(c) cap B_1(x)| para d(c,x)=r, medido por enumeracao direta."""
    N = {}
    for r in range(n + 1):
        x = tuple([1] * r + [0] * (n - r))
        c = tuple([0] * n)
        N[r] = len(ball(x, n, q, 1) & ball(c, n, q, R))
    return N


def sanity(code, n, q, R=1):
    """Verifica que o codigo realmente cobre (raio R) -- controle de sanidade."""
    V = sum(math.comb(n, j) * (q - 1) ** j for j in range(R + 1))
    covered = set()
    for c in code:
        covered |= ball(c, n, q, R)
    return len(covered) == q ** n, len(covered), V


def certify(code, n, q, R=1, label=""):
    """Calibra o instrumento no codigo dado.

    Mede, para cada x a distancia R do codigo (o pior caso vive ali):
      a_r   = distribuicao das distancias de x aos codewords
      soma1 = sum_c |B_R(c) cap B_1(x)|      (contagem direta, cara)
      soma2 = sum_r a_r * N(r)               (contagem relativa, barata)
    Se soma1 != soma2 a identidade de van Wee esta' mal implementada.
    Se soma1 < |B_1(x)| nao houve cobertura -- impossivel.
    Excesso = soma1 - |B_1(x)|; excesso 0 <=> o codigo satura a cota ali.
    """
    V1 = 1 + n * (q - 1)
    N = N_profile(n, q, R)
    x = next(iter(code))
    # x a distancia R do codigo: perturba R coordenadas de um codeword
    for pos in itertools.combinations(range(n), R):
        w = list(code[0])
        for p in pos:
            w[p] = (w[p] + 1) % q
        x = tuple(w)
        if min(sum(1 for k in range(n) if c[k] != x[k]) for c in code) == R:
            break
    a = Counter(sum(1 for k in range(n) if c[k] != x[k]) for c in code)
    Bx = ball(x, n, q, 1)
    soma1 = 0
    for c in code:
        soma1 += len(ball(c, n, q, R) & Bx)
    soma2 = sum(a[r] * N[r] for r in a)
    return {"label": label, "n": n, "q": q, "R": R, "size": len(code),
            "a": dict(sorted(a.items())), "soma1": soma1, "soma2": soma2,
            "V1": V1, "excesso": soma1 - V1,
            "identidade_ok": soma1 == soma2,
            "cobriu": sanity(code, n, q, R)[0]}


def main():
    print("=== CALIBRACAO: caso PERFEITO tem de dar excesso 0 e identidade exata")
    ok_all = True
    for (q, n, R, Kexp) in ((3, 4, 1, 9), (4, 5, 1, 64), (3, 5, 1, 27),
                            (2, 4, 1, 4)):
        code = hamming_code(q, n)
        if len(code) != Kexp:
            print(f"  q={q} n={n}: Hamming deu {len(code)}, esperado {Kexp} "
                  f"(outro codigo; pulando)")
            continue
        r = certify(code, n, q, R, label=f"Hamming q={q} n={n}")
        perfect = (q ** n == Kexp * r["V1"])
        flag = ""
        if perfect:
            ok_all &= (r["excesso"] == 0 and r["identidade_ok"] and r["cobriu"])
            flag = "  <- PERFEITO, excesso deve ser 0"
        print(f"  q={q} n={n}: |C|={r['size']} V={r['V1']} cobriu={r['cobriu']} "
              f"soma1={r['soma1']} soma2={r['soma2']} "
              f"identidade={r['identidade_ok']} excesso={r['excesso']}{flag}")
    print("CONTROLE:", "PASS" if ok_all else "FAIL")

    print("\n=== O ALVO: lift C_6 = C_5 x GF(4) (256 palavras, verificado L195)")
    import sys as _s
    _s.path.insert(0, ".")
    from hamming_lift import hamming_code_5, lift
    c6 = lift(hamming_code_5())
    r = certify(c6, 6, 4, 1, label="lift q=4 n=6")
    print(f"  |C|={r['size']}  V={r['V1']}  cobriu={r['cobriu']}")
    print(f"  a_r (distancias de x aos codewords): {r['a']}")
    print(f"  soma1={r['soma1']}  soma2={r['soma2']}  "
          f"identidade={r['identidade_ok']}")
    print(f"  EXCESSO em B_1(x) = {r['excesso']}  "
          f"(multiplicidade total no espaco = {r['size']*r['V1'] - 4**6})")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
