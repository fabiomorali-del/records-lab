"""Verificador Lean: a unica prova que conta e' a que o KERNEL aceita.

O QUE EU MEDI ANTES DE CONFIAR (e por que a versao ingenua e' perigosa)
-----------------------------------------------------------------------
1. Um arquivo com `sorry` COMPILA com exit code 0. Lean so' emite um warning:
     Bad.lean: warning: declaration uses `sorry`
     exit=0
   Um pipeline que aceita "exit 0" como prova aceita MENTIRA como verdade.

2. Checagem textual de "sorry" e' contornavel: o termo pode ser escrito com
   escapes, ou vir de uma definicao importada.

3. O metodo que o kernel respeita e' `#print axioms`:
     Ax.lean       -> "'um_mais_um' does not depend on any axioms"
     AxBad.lean    -> "'mentira' depends on axioms: [sorryAx]"
     AxDecide.lean -> "'outro' does not depend on any axioms"

Portanto o verificador:
  (a) compila o arquivo com `lake env lean`;
  (b) EXIGE que a saida contenha, para CADA teorema declarado, a linha
      "<nome>' does not depend on any axioms";
  (c) REJEITA se aparecer `sorryAx`, `Lean.ofReduceBool` ou qualquer axioma
      listado.

CERTIFICADO exige (a)+(b)+(c). Warning de sorry e' REFUTADO, nao aceito.
"""

import re
import subprocess
import tempfile
from pathlib import Path

CERT = "CERTIFICADO"
REFUT = "REFUTADO"
INCONC = "INCONCLUSIVO"

# Axiomas que representam "prova nao construida" ou confianca no compilador
BAD_AXIOMS = ("sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler")

TEOREMA_RE = re.compile(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_'.]+)", re.M)


def _extrai_nomes(codigo):
    return TEOREMA_RE.findall(codigo)


def verifica_lean(codigo, timeout_s=300, exigir_axioms_print=True):
    """Compila e verifica ausencia de axiomas frouxos.

    codigo: texto Lean completo. Se nao contiver `#print axioms <nome>` para
    cada teorema, o proprio verificador acrescenta (exigir_axioms_print).

    Devolve (status, detalhe).
    """
    nomes = _extrai_nomes(codigo)
    if not nomes:
        return INCONC, "nenhum theorem/lemma encontrado no arquivo"

    txt = codigo
    if exigir_axioms_print:
        faltando = [n for n in nomes
                    if f"#print axioms {n}" not in txt]
        if faltando:
            txt += "\n" + "\n".join(f"#print axioms {n}" for n in faltando)

    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "Cand.lean"
        f.write_text(txt)
        try:
            r = subprocess.run(
                ["lake", "env", "lean", str(f)],
                capture_output=True, text=True,
                timeout=timeout_s, cwd=str(Path.home()), check=False,
            )
        except subprocess.TimeoutExpired:
            return INCONC, f"timeout {timeout_s}s"
        except FileNotFoundError:
            return INCONC, "lean nao encontrado no PATH"

    saida = (r.stdout or "") + (r.stderr or "")

    # (a) compilou?
    if r.returncode != 0:
        return REFUT, f"erro de compilacao: {saida[:600]}"

    # (b) nenhum axioma frouxo na saida?
    for bad in BAD_AXIOMS:
        if bad in saida:
            return REFUT, f"depende de {bad} -- prova nao construida"

    # (c) cada teorema declarado precisa aparecer como "no axioms"
    provados = 0
    for n in nomes:
        curto = n.split(".")[-1]
        if (f"'{curto}' does not depend on any axioms" in saida
                or f"'{n}' does not depend on any axioms" in saida):
            provados += 1
        else:
            return INCONC, (f"nao consegui confirmar axiomas de '{curto}'; "
                            f"saida: {saida[:400]}")

    if provados == len(nomes):
        return CERT, (f"{provados}/{len(nomes)} teoremas compilam e nao "
                      f"dependem de axiomas")
    return INCONC, f"provados {provados}/{len(nomes)}"


def verifica_lean_lema(codigo, nomes_esperados, timeout_s=300):
    """Variante: exige que nomes especificos estejam provados."""
    st, det = verifica_lean(codigo, timeout_s=timeout_s)
    if st != CERT:
        return st, det
    ausentes = [n for n in nomes_esperados if n not in det]
    if ausentes:
        return INCONC, f"lemas esperados ausentes: {ausentes}; detalhe: {det}"
    return CERT, det


if __name__ == "__main__":
    print("=" * 78)
    print("1) prova REAL (rfl)")
    print("=" * 78)
    print(" ", verifica_lean("theorem t : (1 : Nat) + 1 = 2 := rfl"))

    print()
    print("=" * 78)
    print("2) prova com 'sorry' -- DEVE ser REFUTADO (exit code e' 0!)")
    print("=" * 78)
    print(" ", verifica_lean("theorem t : (1 : Nat) + 1 = 3 := by sorry"))

    print()
    print("=" * 78)
    print("3) prova com 'decide' -- deve ser CERTIFICADO")
    print("=" * 78)
    print(" ", verifica_lean("theorem t : (2 : Nat) * 3 = 6 := by decide"))

    print()
    print("=" * 78)
    print("4) teorema FALSO -- deve ser REFUTADO por erro de compilacao")
    print("=" * 78)
    print(" ", verifica_lean("theorem t : (1 : Nat) + 1 = 3 := rfl"))

    print()
    print("=" * 78)
    print("5) arquivo sem teorema -- INCONCLUSIVO")
    print("=" * 78)
    print(" ", verifica_lean("-- nada aqui\n#check Nat"))
