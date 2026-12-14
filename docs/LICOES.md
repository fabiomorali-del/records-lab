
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

## L114. "nao entendo o que estou criando" e' o risco central, nao um detalhe

Registrado a pedido do proprio autor do projeto, que disse: "nao entendo
praticamente quase nada de tudo que estou criando aqui". Isso nao e' modestia:
e' o modo de falha dominante de projeto assistido por IA. A maquina produz
candidato plausivel em volume; quem nao entende o dominio nao consegue separar
plausivel de correto, e a arquitetura falha pelo lado do humano, nao do codigo.

Evidencia acumulada: 4 linhas tentadas como descoberta, 4 rebaixadas a classico
(Harvey 1976; Tao/EG 2016; Farkas 1895; FunSearch 2023), mais erros tecnicos que
SO' foram pegos por verificacao (mpmath.iv degenerado, Lean compilando sorry com
exit 0, contagem de mono'mios errada duas vezes).

**Regra:** o verificador protege contra erro de CALCULO. Nao protege contra
pergunta sem valor. Antes de cada rodada, exija uma frase respondivel: "o que
mudaria no mundo se isto fosse verdade, e quem ja' mediu isto?". Se a resposta
for vaga, o alvo esta' errado -- nao o metodo.

## L115. ERRADO -> INCONCLUSIVO: nao exija do metodo o que ele nao promete

No bound de cap sets, n=3 da' bound 30 > 27 = 3^3. Classifiquei como REFUTADO
e o controle "falhou" 6/7. Mas o metodo polinomial e' ASSINTOTICO: abaixo de
n=4 ele nao promete bound nao-trivial. Exigir bound util em n=3 e' exigir do
metodo o que ele nao promete -- o erro era meu, nao do bound.

Corrigido com N_MIN_VALIDO = 4 e status INCONCLUSIVO (por dominio) em vez de
REFUTADO. Controle passou a 4/4.

**Regra:** quando um teste "falha", a primeira pergunta e' se o teste estava no
dominio do metodo. Fora do dominio o veredito correto e' INCONCLUSIVO, nao
REFUTADO. Confundir os dois faz o pesquisador jogar fora metodo bom -- ou, pior,
consertar um metodo bom ate' ele passar num teste que nao valia.
