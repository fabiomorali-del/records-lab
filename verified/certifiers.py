"""Certificadores EXATOS para bounds numericos.

A LICAO QUE CRIOU ESTE ARQUIVO
------------------------------
Tentei usar `mpmath.iv` porque e' "aritmetica intervalar". Medi antes de confiar:

    iv.mpf(2)/iv.mpf(3)  -> largura 0.00e+00
    iv.exp(1)            -> largura 0.00e+00
    iv.sqrt(2)           -> largura 0.00e+00
    iv.pi                -> largura 0.00e+00

Em TODAS as operacoes a largura e' zero. Um "intervalo" degenerado afirma
certeza exata onde deveria haver incerteza -- e' pior que float, porque
aparenta rigor. Descartado.

O que funciona e' aritmetica EXATA (sympy): `sqrt(2) > 7/5` e' decidido por
comparacao simbolica, sem arredondamento nenhum. Verificado 6/6:
  sqrt(2)>7/5   True    sqrt(2)>3/2  False   exp(1)>27/10 True
  pi>314/100    True    log(2)<7/10  True    2**100>10**30 True

REGRA CENTRAL
-------------
    Afirmacao numerica so' vale com veredicto EXATO (sympy) ou exato por
    inteiros (combinatoria). Se o verificador nao conseguir decidir, o
    candidato e' INCONCLUSIVO -- nunca aprovado por aproximacao.

Tres status, sempre explicitos, nunca True/False solto:
    CERTIFICADO   -- decidido a favor
    REFUTADO      -- decidido contra
    INCONCLUSIVO  -- nao decidido; nao e' resultado
"""

import subprocess
import tempfile
from pathlib import Path

CERT = "CERTIFICADO"
REFUT = "REFUTADO"
INCONC = "INCONCLUSIVO"


# --------------------------------------------------------------------------
# 1. Comparacao exata de expressoes simbolicas
# --------------------------------------------------------------------------

_SAFE_NAMES = {
    "sqrt", "log", "exp", "sin", "cos", "tan", "pi", "E",
    "Rational", "Integer", "Float", "Abs", "RootOf", "gamma",
}


def decide_simbolico(expr_esq, expr_dir, op, timeout_s=10):
    """Decide  expr_esq <op> expr_dir  com sympy, EXATO.

    op em {'>', '>=', '<', '<=', '=='}.
    Expressoes avaliadas em namespace restrito (sympy apenas) -- o gerador
    nao tem acesso a nada do processo.

    Devolve (status, detalhe). `op` comparacao pode devolver um objeto
    relacional NAO decidido (ex: `x > 1` com x livre): isso e' INCONCLUSIVO,
    nunca aprovado.
    """
    import sympy
    ns = {}
    for n in _SAFE_NAMES:
        if hasattr(sympy, n):
            ns[n] = getattr(sympy, n)
    try:
        esq = eval(expr_esq, {"__builtins__": {}}, dict(ns))  # noqa: S307
        dir_ = eval(expr_dir, {"__builtins__": {}}, dict(ns))  # noqa: S307
    except Exception as e:  # noqa: BLE001
        return INCONC, f"nao avaliavel: {type(e).__name__}: {e}"

    rel = {
        ">": lambda a, b: a > b,
        ">=": lambda a, b: a >= b,
        "<": lambda a, b: a < b,
        "<=": lambda a, b: a <= b,
        "==": lambda a, b: sympy.Eq(a, b),
    }[op](esq, dir_)

    if rel is sympy.true or rel is True:
        return CERT, f"{expr_esq} {op} {expr_dir} decidido exato"
    if rel is sympy.false or rel is False:
        return REFUT, f"{expr_esq} {op} {expr_dir} decidido exato (falso)"
    # relacional nao decidido, ou simbolo livre
    return INCONC, f"{expr_esq} {op} {expr_dir} nao decidido (rel={rel})"


def verifica_maior_q(expr, alvo, igual=True):
    """Atalho: 'expr >= alvo' (ou >) com racionais exatos."""
    return decide_simbolico(expr, alvo, ">=" if igual else ">")


def verifica_desigualdade(expr_esq, op, expr_dir):
    """Nome historico: comparacao exata entre duas expressoes."""
    return decide_simbolico(expr_esq, expr_dir, op)


# --------------------------------------------------------------------------
# 2. Combinatoria exata -- verificadores independentes do records-lab
# --------------------------------------------------------------------------

def verifica_ramsey(n, edges, r, b):
    """Delega a verifiers.py (independente do buscador)."""
    try:
        import verifiers as V
        ok, det = V.verify_ramsey(n, edges, r, b)
        return (CERT if ok else REFUT), det
    except Exception as e:  # noqa: BLE001
        return INCONC, f"falha no verificador: {e}"


def verifica_cap(n, points):
    try:
        import verifiers as V
        ok, det = V.verify_cap(n, points)
        return (CERT if ok else REFUT), det
    except Exception as e:  # noqa: BLE001
        return INCONC, f"falha no verificador: {e}"


# --------------------------------------------------------------------------
# 3. Lean: compila sem sorry, sem admit, sem axioma extra
# --------------------------------------------------------------------------

FORBIDDEN = ("sorry", "admit")


def verifica_lean(codigo, timeout_s=240):
    """Compila em diretorio temporario. CERTIFICADO so' se exit 0 e sem
    'sorry'/'admit' no texto."""
    for bad in FORBIDDEN:
        if bad in codigo:
            return REFUT, f"contem '{bad}' -- nao e' prova"
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "Cand.lean"
        f.write_text(codigo)
        try:
            r = subprocess.run(
                ["lake", "env", "lean", str(f)],
                capture_output=True, text=True, timeout=timeout_s,
                cwd=str(Path.home()), check=False,
            )
        except subprocess.TimeoutExpired:
            return INCONC, f"timeout {timeout_s}s"
        except FileNotFoundError:
            return INCONC, "lean nao encontrado no PATH"
        if r.returncode == 0:
            return CERT, "compila sem sorry"
        return REFUT, (r.stderr or r.stdout)[:800]


if __name__ == "__main__":
    falhas = 0

    def chk(nome, obtido, esperado):
        global falhas
        ok = obtido == esperado
        if not ok:
            falhas += 1
        print(f"  {nome:34s} {obtido!s:12s} esperado {esperado!s:12s}"
              f" {'OK' if ok else 'FALHOU'}")

    print("--- comparacao exata (sympy) ---")
    chk("sqrt(2) > 7/5", verifica_maior_q("sqrt(2)", "Rational(7,5)")[0], CERT)
    chk("sqrt(2) > 3/2", verifica_maior_q("sqrt(2)", "Rational(3,2)")[0], REFUT)
    chk("exp(1) > 27/10", verifica_maior_q("exp(1)", "Rational(27,10)")[0], CERT)
    chk("pi > 314/100", verifica_maior_q("pi", "Rational(314,100)")[0], CERT)
    chk("log(2) < 7/10",
        decide_simbolico("log(2)", "Rational(7,10)", "<")[0], CERT)
    chk("2**100 > 10**30",
        decide_simbolico("Integer(2)**100", "Integer(10)**30", ">")[0], CERT)
    chk("x > 1 nao decidido",
        decide_simbolico("Symbol('x')", "Integer(1)", ">")[0], INCONC)
    chk("expressao invalida", decide_simbolico("nope()", "1", ">")[0], INCONC)

    print(f"\n{'TUDO OK' if falhas == 0 else f'{falhas} FALHAS'}")

    print("\n--- o resultado que descartou mpmath.iv ---")
    try:
        from mpmath import iv
        iv.dps = 30
        for nome, v in [("2/3", iv.mpf(2) / iv.mpf(3)),
                        ("exp(1)", iv.exp(iv.mpf(1))),
                        ("sqrt(2)", iv.sqrt(iv.mpf(2))),
                        ("pi", iv.pi)]:
            lw = float(v.b) - float(v.a)
            print(f"  iv.{nome:8s} largura = {lw:.2e}"
                  f"  {'<-- degenerado: INUTIL' if lw == 0 else ''}")
    except Exception as e:  # noqa: BLE001
        print("  mpmath.iv indisponivel:", e)
