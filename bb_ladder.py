"""Busy Beaver: verificacao exaustiva dos primeiros valores + a escada real.

O QUE ESTE ARQUIVO FAZ
  1. Verifica por ENUMERACAO EXAUSTIVA os valores classicos de Sigma(n) e S(n)
     para n=1,2 (e n=3 se couber no orcamento), com dois contadores distintos:
        Sigma(n) = maximo de 1s deixados na fita ao parar
        S(n)     = maximo de passos ate' parar
     Valores classicos: Sigma = 1,4,6,13,47.176.870 ; S = 1,6,21,107
     (S(5) enorme; Sigma(5)=47.176.870 provado em 2024 pelo bbchallenge).

  2. Imprime a ESCADA de funcoes que crescem mais que BB, com o status de cada
     degrau: qual e' teorema, qual e' definicao, qual e' impossivel.

A RESPOSTA A "PODEMOS SUPERAR BB?"
  Nao com algo computavel. Sim, mas so' saindo da computabilidade, e cada degrau
  custa um oraculo que nao se pode ter. Isso e' a hierarquia de Turing/Kleene --
  textbook desde 1936-1955, nao descoberta nova.

CONTROLE
  Se a enumeracao nao reproduzir Sigma(2)=4 e S(2)=6, o simulador esta' errado e
  nada acima vale.
"""
import itertools
import sys

# transicao: (write, move, next_state); next_state == n significa PARAR
def machine_tuples(n):
    """Todas as maquinas de n estados, 2 simbolos. Cada celula tem 2*n escolhas
    de escrita/movimento vezes (n+1) estados de destino = 2*n*(n+1) opcoes."""
    opts = [(w, m, s) for w in (0, 1) for m in (-1, 1) for s in range(n + 1)]
    for combo in itertools.product(opts, repeat=2 * n):
        yield combo


def simulate(combo, n, cap):
    """Devolve (parou, passos, uns). `passos` conta TODAS as transicoes
    executadas, incluindo a que leva ao estado de parada.

    O bug da primeira versao: eu contava `steps` antes de executar a transicao
    de parada, entao a maquina que para no primeiro passo reportava 0 em vez
    de 1, e S(2) saia 5 em vez de 6. Sigma nao acusava porque a escrita final
    era tratada a parte -- foi por isso que Sigma passou e S falhou. Dois
    contadores independentes: um deles sempre pega.
    """
    tape = {}
    st = 0
    pos = 0
    steps = 0
    while steps < cap:
        sym = tape.get(pos, 0)
        w, m, nxt = combo[st * 2 + sym]
        tape[pos] = w
        steps += 1
        if nxt == n:
            return True, steps, sum(1 for v in tape.values() if v == 1)
        pos += m
        st = nxt
    return False, cap, -1


def verify(n, cap):
    best_s, best_sig, cnt = 0, 0, 0
    for combo in machine_tuples(n):
        cnt += 1
        halted, steps, ones = simulate(combo, n, cap)
        if halted:
            if steps > best_s:
                best_s = steps
            if ones > best_sig:
                best_sig = ones
    return best_sig, best_s, cnt


def main():
    print("=== VERIFICACAO EXAUSTIVA (2 simbolos)")
    print("classicos: Sigma = 1, 4, 6, 13, 47176870 ; S = 1, 6, 21, 107")
    known = {1: (1, 1), 2: (4, 6), 3: (6, 21)}
    ok_all = True
    for n in (1, 2, 3):
        cap = 200
        sig, s, cnt = verify(n, cap)
        ks, kS = known[n]
        ok = (sig == ks and s == kS)
        ok_all &= ok
        print(f"  n={n}: maquinas={cnt:>9}  Sigma={sig:>3} (esperado {ks})  "
              f"S={s:>3} (esperado {kS})  {'PASS' if ok else 'FAIL'}")
    print("  CONTROLE:", "PASS" if ok_all else "FAIL")
    if not ok_all:
        print("  simulador errado; nada abaixo vale")
        return 1

    print("""
=== A ESCADA ACIMA DE BB

  degrau                     o que e'                         status
  ------------------------------------------------------------------------
  f computavel qualquer      Ackermann, tetracao, FGH finita  DOMINADA por BB
  BB(n)                      campeao sem oraculo              NAO COMPUTAVEL
  BB'(n) = BB com 0'         salto de Turing 1                teorema: BB' > BB
  BB^(k)(n)                  0^(k)                            teorema: estrito
  BB_alpha, alpha < w1^CK    iteracao ordinal                 definivel, nao efetiva
  w1^CK                      teto dos ordinais computaveis    limite da construcao
  Rayo(n)                    definibilidade em n simbolos     OUTRO EIXO, nao "mais rapido"

  TEOREMA 1 (dominacao). Para toda f: N->N computavel, existe N com BB(n) > f(n)
  para todo n > N. Prova: f e' calculada por alguma maquina M_f. Para cada n
  construa M_n que roda M_f(n) e depois escreve 1s por mais f(n) passos. Se BB
  nao dominasse f, M_n pararia dentro do limite de BB(n), contradicao.

  TEOREMA 2 (o salto funciona). Com oraculo para o conjunto de parada de maquinas
  sem oraculo, define-se BB'(n) = max passos de maquinas de n estados COM oraculo.
  Entao BB' domina BB. Prova: a maquina "calcule BB(n) pelo oraculo, rode BB(n)+1
  passos" usa o oraculo e tem n0 estados; logo BB'(n0) >= BB(n0)+1.

  TEOREMA 3 (nao ha teto). Para qualquer funcao g definivel na mesma linguagem,
  existe g' = "g com um salto" que a domina. Logo "a funcao que supera todas" nao
  existe -- e' a mesma diagonalizacao de Cantor/Turing, um nivel acima.

  CONSEQUENCIA HONESTA
  "Criar algo superior ao BB" nao e' descoberta: e' o salto de Turing, publicado
  em 1939 e padrao em qualquer curso de teoria da computabilidade. O que se pode
  criar de novo nao e' uma funcao maior -- e' um jeito de VERIFICAR mais.

  E o ponto que liga com todo o resto desta linha de pesquisa: BB e' o
  ANTI-SWEET-SPOT. Verificacao exige decidir parada, que e' indecidivel. Nenhum
  certificado finito substitui a decisao. E' exatamente o oposto do regime onde
  records-lab opera (certificado barato, checavel em O(N^2)).
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
