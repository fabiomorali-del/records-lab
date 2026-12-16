"""VERIFICADOR EXATO de coloracoes de Schur.

Numero de Schur S(k) = maior n tal que {1,...,n} admite coloracao com k cores
sem solucao monocromatica de x + y = z  (x, y >= 1, x + y <= n; x == y PERMITIDO).

O certificado do leapsinbounds e' uma string de digitos: o i-esimo digito e' a
cor do inteiro i+1. Para schur-9-lower-18920: 18920 digitos, cores 0..8.

VERIFICADOR: O(n^2) no pior caso, mas com poda por cor. Para n=18920 e 9 cores
cada cor tem ~2100 elementos, entao verificar tudo e' ~9 * 2100^2 = 4e7 ops --
instantaneo. Completo: se achar UMA violacao, o certificado e' invalido; se
nao achar nenhuma, o lower bound esta' PROVADO (basta exibir a coloracao).

Isso e' o tipo de verificador que o contrato exige: barato, deterministico,
completo, e recusa.

Uso:
    python verifica_schur.py <arquivo> <k_esperado> <n_esperado>
"""
import sys
from pathlib import Path


def carrega(caminho):
    t = Path(caminho).read_text().strip()
    # o arquivo pode ter o coloring numa linha so', ou em varias
    t = "".join(t.split())
    cores = [int(c) for c in t if c.isdigit()]
    return cores


def verifica(cores, k, n_exato=None, max_viol=5):
    """Retorna (ok, violacoes, stats). Exato e completo."""
    n = len(cores)
    if n_exato is not None and n != n_exato:
        return False, [("tamanho", n, n_exato)], {"n": n}
    fora = [(i + 1, c) for i, c in enumerate(cores) if c < 0 or c >= k]
    if fora:
        return False, [("cor fora do intervalo", fora[:5])], {"n": n}

    # agrupar por cor para podar
    por_cor = [[] for _ in range(k)]
    for i, c in enumerate(cores):
        por_cor[c].append(i + 1)   # valores 1..n

    violacoes = []
    checagens = 0
    for cor in range(k):
        S = por_cor[cor]
        Sc = set(S)
        # para cada x em S, para cada y em S com y >= x, testar x+y em S
        for ai in range(len(S)):
            x = S[ai]
            if 2 * x <= n and (2 * x) in Sc:
                violacoes.append((cor, x, x, 2 * x))
                checagens += 1
                if len(violacoes) >= max_viol:
                    return False, violacoes, {"n": n, "checagens": checagens}
            for bi in range(ai + 1, len(S)):
                y = S[bi]
                s = x + y
                if s > n:
                    break          # S ordenado: y cresce, s so' cresce
                checagens += 1
                if s in Sc:
                    violacoes.append((cor, x, y, s))
                    if len(violacoes) >= max_viol:
                        return False, violacoes, {"n": n, "checagens": checagens}
    # BUG CORRIGIDO: antes retornava True sempre. Se houve qualquer violacao
    # (mesmo menos que max_viol), o certificado e' INVALIDO.
    return len(violacoes) == 0, violacoes, {"n": n, "checagens": checagens}


def conta_cores(cores):
    return len(set(cores))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cam = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else None
    n_esp = int(sys.argv[3]) if len(sys.argv) > 3 else None

    cores = carrega(cam)
    n = len(cores)
    usado = conta_cores(cores)
    print(f"arquivo: {cam}")
    print(f"  n (inteiros coloridos) : {n:,}")
    print(f"  cores distintas usadas : {usado}"
          + (f"  (esperado <= {k})" if k else ""))
    if k is None:
        k = usado
    if core_invalida := [c for c in set(cores) if c >= k]:
        print(f"  ERRO: cores {core_invalida} >= k={k}")
        return 1

    # controle de sanidade do verificador: uma coloracao sabidamente RUIM
    # (tudo de uma cor) tem de ser REJEITADA. Se nao for, o verificador mente.
    ruim = [0] * 20
    ok_ruim, v_ruim, _ = verifica(ruim, 9)
    print(f"\n  [controle] coloracao toda de uma cor (1..20) e' rejeitada? "
          f"{'SIM' if not ok_ruim else 'NAO -- VERIFICADOR QUEBRADO'}")
    if ok_ruim:
        return 1
    print(f"    violacao encontrada: {v_ruim[0]}")

    # controle 2: coloracao VALIDA conhecida para S(2)=4: 1,4 cor0 ; 2,3 cor1
    val = [0, 1, 1, 0]
    ok_val, v_val, _ = verifica(val, 2, n_exato=4)
    print(f"  [controle] coloracao valida de 1..4 com 2 cores aceita? "
          f"{'SIM' if ok_val else 'NAO -- VERIFICADOR QUEBRADO'}")
    if not ok_val:
        return 1
    # e 1..5 com 2 cores tem de falhar (S(2)=4 e' exato)
    ok5, _, _ = verifica([0, 1, 1, 0, 0], 2)
    print(f"  [controle] 1..5 com 2 cores rejeitada (S(2)=4)? "
          f"{'SIM' if not ok5 else 'NAO -- VERIFICADOR QUEBRADO'}")
    if ok5:
        return 1

    print(f"\n  verificando {n:,} inteiros com {k} cores...")
    ok, viol, stats = verifica(cores, k, n_exato=n_esp)
    print(f"  checagens de par: {stats.get('checagens', 0):,}")
    if ok:
        print(f"\n  >>> VALIDO. A coloracao de 1..{n:,} com {k} cores nao tem")
        print(f"      solucao monocromatica x+y=z. Logo S({k}) >= {n:,}.")
        return 0
    else:
        print(f"\n  >>> INVALIDO. {len(viol)} violacao(oes), primeiras:")
        for v in viol[:5]:
            print(f"      {v}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
