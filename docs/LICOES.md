
## L110. Intervalo de largura zero e' PIOR que float

Fui usar `mpmath.iv` como aritmetica intervalar para certificar bounds. Medi
antes de confiar, e todas as operacoes deram largura ZERO:

  iv.mpf(2)/iv.mpf(3) -> largura 0.00e+00
  iv.exp(iv.mpf(1))   -> largura 0.00e+00
  iv.sqrt(iv.mpf(2))  -> largura 0.00e+00
  iv.pi               -> largura 0.00e+00

Um "intervalo" degenerado AFIRMA certeza exata onde deveria haver incerteza.
float ao menos nao promete rigor; um intervalo de largura zero promete e mente.
E' a pior categoria: erro com aparencia de certificado.

**Regra:** antes de usar uma biblioteca de aritmetica rigorosa, IMPRIMA a
largura dos intervalos de operacoes que deveriam alargar (divisao, sqrt, exp,
pi). Se der zero, a biblioteca esta' degenerada nesta instalacao e nao serve
para certificar. Prefira comparacao EXATA (sympy), que nao depende de
arredondamento nenhum: sqrt(2)>7/5 decidido simbolico, 6/6 verificado.

## L111. Lean compila 'sorry' com exit code 0 -- so' #print axioms pega

Medido: um arquivo com `theorem t : 1+1=3 := by sorry` compila com exit 0.
Lean so' emite "warning: declaration uses `sorry`". Um pipeline que aceita
exit 0 como prova ACEITA MENTIRA.

O metodo que o kernel respeita:
  theorem com rfl      -> "'t' does not depend on any axioms"
  theorem com sorry    -> "'t' depends on axioms: [sorryAx]"
  theorem com decide   -> "'t' does not depend on any axioms"

**Regra:** verificador Lean so' e' valido se (a) compila, (b) a saida contem
"<nome>' does not depend on any axioms" para CADA teorema, e (c) nao aparece
sorryAx/Lean.ofReduceBool/Lean.trustCompiler. Checagem textual de "sorry" no
fonte e' contornavel; #print axioms nao e'.

## L112. Loop evolutivo sem gradiente congela -- a Camada 1 e' o que cria direcao

Rodei um loop com ilhas sobre f(N)=phi(N). Ficou PRESO em 0.2881 por 8
geracoes, sem nenhuma melhora. Causa: a mutacao perturbava coeficientes, mas
phi e' um produto sobre fatores primos -- qualquer perturbacao quebra tudo.
Regiao PLANA, sem gradiente.

O mesmo loop, sobre o politopo dual (convexo, score continuo mesmo inviavel),
atingiu o otimo do LP em 8/8 com diferenca 0.00e+00 contra o solver do scipy.

**Regra:** evolucao precisa de (a) score continuo tambem nos candidatos
inviaveis, para dar direcao, e (b) um espaço onde combinacao de dois pais
viaveis ainda e' viavel (convexidade), o que permite a media. Sem isso, o loop
so' faz busca local. E e' por isso que a Camada 1 (gerar FORMAS novas, nao
perturbacoes de uma) e' a parte que nao se pode pular.

## L113. Rejeitar e' a funcao do verificador; arredondar e' a falha

O verificador do certificado dual, ao receber `1/maxgrau * U[0.8,1.2]`,
devolveu: REFUTADO, "vertice 2 carregado 53/50 > 1". Poderia ter arredondado
53/50 para 1 (float: 1.06 -> 1.0 com tolerancia 0.1) e aprovado um certificado
FALSO.

**Regra:** um verificador que arredonda para aceitar nao e' verificador, e'
um gerador de falsos positivos com carimbo. Tolerancia zero em certificacao;
tolerancia e' para exploracao (o score pode ser continuo), nunca para a
decisao final. E quando nao consegue decidir, o status e' INCONCLUSIVO -- que
nao e' resultado e nao entra no ledger.
