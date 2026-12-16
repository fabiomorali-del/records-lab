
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

## L116. Recozimento com score continuo passa nos controles faceis e QUEBRA em n=6

Implementei `capset_anneal.py`: score `|S| - conflitos(S)`, onde conflitos e' o
numero de triplas colineares (mantido incremental, O(|S|) por movimento). Dois
bugs meus achados por medicao, nao por leitura:

  1. `blk[p]` conta cada tripla que contem p DUAS vezes (pares (x,y) e (y,x)),
     logo a penalidade e' `blk/2`, nao `blk/6`. Com /6 o passeio nao tinha
     direcao: 33 pontos em 60 s.
  2. Temperaturas iniciais altas (T0=1.2, 2.0) e p_add=0.55 deram media 41-43
     em n=5. Busca de grade: T0=0.3, T1=0.01, p_add=0.5 => 44/45, e com 8
     reinicios paralelos o melhor de 8 bate 45 (n=5, otimo provado).

MEDIDO:
  n=5  8 reinicios x 60 s -> 45, 45, 45, 42, 41, 40, 40, 40   PASSA (otimo 45)
  n=6  8 reinicios x 150 s -> 84, 84, 84, 84, 84, 83, 83, 83  FALHA (otimo 112)

**Regra:** passe no controle de n=5 NAO autoriza nada. n=6 e' o segundo controle
e e' onde o metodo cai: -28 pontos (-25%). Aumentar tempo/reinicios nao deve ser
a primeira resposta -- o que falta e' o movimento que muda a ESTRUTURA do
conjunto (troca coordenada grande, kick de bloco), nao mais sorteio.

Um otimo provado em n=5 e' um teste de brinquedo (243 pontos). Escalar o
tamanho do problema, nao o tempo, e' o que revela se o metodo tem algo.

## L116. Gabarito se EXTRAI da maquina, nao se lembra

Escrevi de memoria um "cap set de 9 pontos em F_3^3" para servir de controle.
O verificador rejeitou, com a tripla exata:
    (0,0,1) + (1,1,1) + (2,2,1) = (3,3,3) = 0 mod 3   <- colineares
Tentei de novo, de memoria, e errei de novo. So' parou quando extrai o cap
real de uma DFS com poda (r3(3)=9) e colei a saida.

**Regra:** valor de gabarito (otimo conhecido, constante de literatura, lista de
exemplo) entra no codigo por EXTRACAO -- saida de programa ou citacao verbatim --
nunca por lembranca. Se a lembranca for usada, ela precisa ser conferida pelo
proprio verificador ANTES de servir de controle. Um controle com gabarito errado
calibra o projeto inteiro para o lugar errado, e o pior: passa a parecer rigor.

## L117. O controle que reprova o METODO (e nao o alvo) e' o mais valioso

Rodei a busca existente em n=6, onde o otimo PROVADO e' 112 (Potechin 2008).
Ela achou 80-82 em 240s: 27-29% abaixo.

Separar quem falhou foi o que deu valor ao teste:
  verificador -> aceita os otimos n<=3 (inclusive o extraido da DFS)
  BUSCA       -> nao reproduz 112 em n=6

Sem essa separacao eu nao saberia o que consertar, e rodar n=7 teria produzido
um numero sem significado (valido, porem irrelevante). Custo do controle: 4min.
Custo de pular: horas + risco de publicar vazio.

**Regra:** todo alvo novo exige, antes, um caso com resposta conhecida E MAIOR
que o trivial. Se o metodo nao o reproduz, o alvo esta' bloqueado -- nao por
azar, por insuficiencia medida. Registre qual componente falhou (gerador,
busca, verificador) separadamente.

## L118. Quatro "descobertas" no mesmo dia, quatro classicos: o sinal e' o VOLUME

No mesmo dia foram tentadas e rebaixadas: lei de ruido multiplicativo (Harvey
1976), bound de cap sets (Tao/EG 2016), certificado dual para vertex cover
(Farkas 1895 / Kelly 1981), loop com ilhas (FunSearch 2023), limite de deteccao
N^(1/4) (composicao de classicos).

O sinal nao e' "eu errei": e' que TAXA de rebaixamento ~100% significa que o
GERADOR de hipoteses esta' apontando para territorio cultivado. Hipotese boa e'
a que sobrevive a busca de prior art ANTES de virar experimento.

**Regra:** meca essa taxa. Se mais de metade das hipoteses de uma linha morre
no prior art, mude de linha -- nao de tecnica. E o sinal mais barato de que o
alvo esta' errado, e mais confiavel que qualquer resultado preliminar.

E testei a hipotese acima (LNS: ruin & recreate, remover bloco e reconstruir
guloso -- movimento que muda estrutura). MEDIDO, n=6, 100 s x 3 seeds:

  recozimento (movimento ponto-a-ponto):  84, 84, 84, 84, 84, 83, 83, 83
  LNS kickfrac=0.15:                      80, 81, 80
  LNS kickfrac=0.25:                      79, 79, 79
  LNS kickfrac=0.40:                      78, 78, 78
  (controle n=5 recozimento: 45 45 45 ... ; LNS n=5: 40, 45, 40)

LNS e' PIOR que recozimento, e piora quanto maior o bloco removido. A hipotese
"falta movimento estrutural" estava ERRADA como explicacao do platô: adicionar
um movimento estrutural nao destravou nada.

**Diagnostico correto:** o platô em ~84 nao e' falha de movimento nem de
temperatura. Todas as abordagens locais (greedy aleatorio 39, recozimento 84,
LNS 78-81) ficam num mesmo patamar MUITO abaixo do otimo 112, e o otimo exige
uma CONSTRUCAO algebrica (produto de conjuntos pequenos), nao busca no espaco
de pontos. E' exatamente a assimetria que a L112 descreve: sem Camada 1 (gerar
FORMAS novas) nao ha' busca local que chegue la'.

**Regra:** quando 3 metodos locais diferentes saturam no mesmo valor, o teto e'
estrutural, nao do metodo. Pare de calibrar hiperparametros e mude o espaco de
busca (no caso: buscar a construcao, nao o conjunto).

## L119. A formula certa no comentario nao protege a implementacao errada

Escrevi uma demo para explicar `A+B+C=0` em F_3^n. O comentario dizia a
definicao correta; o codigo fazia outra coisa:

    C = a + b            # ERRADO -- o terceiro ponto e' -(a+b)
    (0,0,0)+(1,0,0) -> imprimiu C=(1,0,0), degenerado

Com isso, mais dois erros em cascata: contei "325 retas" em F_3^3 (o certo e'
117) e acusei violacao num conjunto S que o verificador APROVA.

**Regra:** toda afirmacao numerica em material EXPOSITIVO passa pelo mesmo
verificador do codigo de pesquisa. Explicacao nao e' territorio livre. Se a
demo diz "13 retas por ponto", o programa imprime 13 e confere com
3^(n-1)(3^n-1)/2 -- ou nao entra no texto.

## L120. Trocar de espaco de busca e' diferente de buscar mais forte

Medido no MESMO controle (n=6, otimo provado 112):
    NuMVC existente                  : 82   (73%)
    vizinhanca completa + produto    : 83   (74%)   +3 em 200s = ruido
    funcoes de prioridade (lin+quad) : 78   (70%)

Buscar mais forte em conjuntos nao move a agulha. O FunSearch tambem NAO bateu
n=7 (tabela dele: 236, igual a 1994) -- bateu so' n=8 (496->512). Ou seja: nao
bater 236 com busca local e' o resultado ESPERADO, nao uma falha nossa.

**Regra:** antes de aumentar orcamento, verifique se o espaco de busca admite a
solucao. Se toda vizinha de um cap de 100 e' outro cap de ~100, hill-climbing
esta' no espaco errado -- e nenhuma hora extra conserta isso. Mude de espaco
(conjuntos -> programas) ou de semente (vazio -> estrutural), e MEÇA no
controle qual dos dois moveu.

## L117. Duas intervencoes estruturais falharam: o plato de 84 nao e' de busca

Terceira e quarta tentativa de destravar n=6 (otimo 112), cada uma com uma
hipotese diferente e um controle:

  H1 "falta quociente de simetria": fixei a origem (todo cap tem transladado
     contendo 0, pois (x+t)+(y+t)+(z+t)=3t=0). Espaco cai por 3^n = 729x.
     MEDIDO n=5: 41 41 41 40 40 40 40 40 (antes: 45 45 45 42...). PIOR.
     Grade de T0/p_add em 9 configuracoes: melhor media 43, mediana 40.
     A translacao nao era desperdicio: e' grau de liberdade que da' mobilidade
     ao passeio. Cortar espaco travou o movimento.

  H2 "falta Camada 1 (gerar forma)": lifting de cap de n-1 (45 pontos) para n=6
     por 3 modos -- embed (S x {0}), rampa afim, aleatorio. MEDIDO n=6, 100 s,
     4 seeds por modo:
        frio       83 83 82 81
        embed      83 82 82 82
        rampa      84 83 83 81
        aleatorio  83 83 83 82
     Nenhuma diferenca. O recozimento apaga a vantagem inicial em ~100 s.
     Lifting como implementado NAO e' a Camada 1 que falta.

**Regra:** quatro intervencoes estruturais diferentes (LNS, quociente de
translacao, lifting embed/rampa/aleatorio) convergem ao mesmo 83-84. Quando
N intervencoes independentes saturam no mesmo valor, o limite NAO e' do
mecanismo de busca -- e' do espaco de representacao. Continuar tentando
mecanismos e' gastar tempo. O que muda o resultado e' outro espaco:
(a) construcoes algebricas como produto de caps (o que FunSearch fazia), ou
(b) formulacao exata (SAT/ILP) que decide em vez de amostrar.

## L116b. Registro honesto do custo

Tempo de parede gasto em cap sets nesta sessao: ~2h30 de CPU em 8 nucleos,
para sair de 39 (greedy puro) a 84 (recozimento) contra otimo 112. Nenhum
recorde. O ganho real foi conhecimento negativo: 4 mecanismos medidos e
descartados, com numeros.

## L121. O 236 e' recursivo: H + Hbar, nunca H + H -- e o verificador pegou

O Calderbank-Fishburn 236 nao e' aleatorio: e' TRES CAMADAS em F_3^7 pela
primeira coordenada,
    {(0,x) : x in H} U {(1,x) : x in Hbar} U {(2,e) : e de peso 1}
onde H e Hbar sao o HILL CAP de F_3^6 (tipo R + tipo D, e tipo R + tipo Dbar).
D e Dbar sao os dois designs 2-(6,3,2) complementares -- 10 blocos cada, 20
triplas ao todo, e cada par de coordenadas em exatamente 2 blocos de cada.

Meu primeiro codigo empilhou H + H (mesmo D nas duas camadas). NAO e' cap:
    (0,1,1,1,0,0,0) + (1,1,2,2,0,0,0) + (2,1,0,0,0,0,0) = (3,3,3,3,0,0,0) = 0
Duas camadas com o MESMO design se cancelam; com D e Dbar, nao.

**Regra:** quando um artigo descreve "tipo D" e "tipo Dbar" e a extracao de texto
perde a barra, o erro nao aparece na leitura -- aparece na construcao. Nao leia a
estrutura como prosa: construa e deixe o verificador arbitrar. Foi o que separou
112+112+12 (falha) de H+Hbar (236 verificado).

## L122. O recorde esta' parado porque o cap conhecido e' COMPLETO

Medido, nao suposto: os 1951 pontos de F_3^7 fora do 236 sao TODOS proibidos por
alguma tripla com dois pontos do cap. Adicionaveis: 0.

Consequencia dura, e e' a resposta para "por que ninguem bate 236 desde 1994":
    NENHUMA busca local que parta do cap de 236 pode chegar a 237.
Nao e' falta de computador nem de tempo. E' o objeto.

E o mesmo motivo pelo qual o FunSearch (Nature 2023) nao bateu n=7 e bateu n=8:
em n=8 o cap deles nao estava completo; em n=7 todos os caps conhecidos estao.

**Regra:** antes de culpar o orcamento, teste se o otimo conhecido e' maximal.
Se for completo, busca local esta' estruturalmente bloqueada, e mais tempo nao
muda nada. Isso reclassifica o limite de "empirico fraco" para "empirico duro"
dentro daquela familia -- sem virar impossibilidade, porque 237 pode existir num
cap globalmente diferente.

## L123. Cortar por coordenada troca o espaco de busca de 10^658 para 10^134

Toda tripla colinear em F_3^7 soma 0 nas SETE coordenadas, logo tambem na
primeira. Entao cortando por x1 = 0,1,2 todo cap C vira tres camadas A,B,C0 de
F_3^6, cada uma cap, cada uma de tamanho <= r_3(6) = 112, com a condicao
cruzada: nao existem a in A, b in B, c in C0 com a+b+c=0.

    teto teorico   : 3 * 112 = 336
    recorde        : 112 + 112 + 12 = 236
    lacuna         : 100 pontos

O espaco de busca cai de 2^2187 (~10^658) para ~(C(729,112))^3 ~ 10^134. Ainda
impossivel por forca bruta, mas e' um espaco com ESTRUTURA: cada camada e' um
cap proximo do otimo de dimensao menor, e a condicao cruzada e' verificavel em
O(|A||B|).

**Regra:** antes de inventar heuristica, procure uma FATIA que preserve a
condicao. Cortar por coordenada transforma um problema de 7 dimensoes sem
estrutura em tres de 6 dimensoes com acoplamento explicito. O ganho nao e' de
constante -- e' de mudanca de espaco, e e' onde o proximo passo deve ir.

## L124. O 236 e' saturado POR CONTA, nao por azar: 717 de 729 pontos sao bloqueados

Medido, variando as camadas e recomputando:
    A=H , B=H     -> |-(A+B)| = 729/729 -> disponiveis 0 -> total 224
    A=H , B=Hbar  -> |-(A+B)| = 717/729 -> disponiveis 12 -> total 236  <-- recorde
    A=Hbar,B=H    -> 717/729            -> disponiveis 12 -> total 236
    A=Hbar,B=Hbar -> 729/729            -> disponiveis 0 -> total 224

Tres fatos que isso prova:
1. H+H e' PESSIMO: -(H+H) cobre TODOS os 729 pontos de F_3^6 e a terceira
   camada e' obrigatoriamente VAZIA. Total 224, pior que 236. (Explica tambem
   por que o primeiro codigo, que usava H+H, falhava por outro motivo ainda.)
2. O par (H,Hbar) e' o que MAXIMIZA o espaco restante: sobram exatamente 12
   pontos, e o cap maximo neles e' 12. O 236 esta' justo.
3. As duas escolhas viaveis sao (H,Hbar) e (Hbar,H) -- ambas 236. Nao ha
   terceira combinacao com Hill cap que chegue a 236.

**Regra:** quando um recorde parece "quase trivialmente 1 a mais", conte o que
ele BLOQUEIA. Aqui 3*112 = 336 era o teto ingenuo; o acoplamento cruzado corta
100 pontos. Recorde saturado por estrutura nao se bate aumentando esforco; so'
trocando o ingrediente.

## L125. Toda melhoria de 236 exige um cap de F_3^6 DIFERENTE do Hill cap

A fatia reduz o problema a: escolher A,B,C caps de F_3^6 com |A|,|B|,|C| <= 112
e sem a+b+c=0 entre camadas. Com A=B=H ou A=B=Hbar, C e' forcado a 0.
Com A=H, B=Hbar, C e' forcado a caber nos 12 livres -> 236 exatos.

Logo para passar de 236 e' OBRIGATORIO que alguma camada seja um cap de F_3^6
que NAO seja o Hill cap nem seu complementar. E ha' uma barreira medida:
o Hill cap e' COMPLETO em F_3^6 (617 pontos fora, 0 adicionaveis), entao ele
e' maximo -- qualquer alternativa precisa ser uma familia diferente de 112-caps.

**Regra:** nao rode busca em recombinacao de Hill caps. O espaco viavel de
melhoria nao esta' ali, e 300s de ruina-e-reconstrucao (7094 iters) devolveram
236 cravado, como previsto. O proximo passo tem que ser GERAR caps de F_3^6
distintos do Hill cap -- e isso e' um problema de construcao, nao de busca.

## L118. SAT exato de Ramsey: o penhasco medido, e B esta' morto neste hardware

Testei a opcao B (decisao exata). Resultado negativo com numero, que e' o que
importa.

Encoding ingenuo de coloracao de K_n (sem K4 vermelho, sem K6 azul): 630
variaveis e 2.006.697 clausulas para n=36 -- pequeno em bytes, impensavel em
dificuldade.

CURVA MEDIDA, (4,5), CaDiCaL, sem quebra de simetria:

    n=20  0.0 s   SAT
    n=21  0.0 s   SAT
    n=22  0.0 s   SAT
    n=23  0.7 s   SAT
    n=24  9.9 s   SAT
    n=25  >60 s   NAO DECIDE (resposta conhecida: UNSAT, e' teorema)

Fator medido 23->24: 14.1x por vertice. Extrapolacao (ordem de grandeza):
n=25 ~1 h, n=27 ~8 h, n=28 ~5 dias, n=30 ~2.5 anos, n=36 ~2e7 anos.

Quebra de simetria (fixar o grau vermelho do vertice 0 em d) NAO ajudou: d=8,
10, 12, 14, 16 todos cortados em 60 s no n=25.

**Regra:** o controle n=25 (UNSAT conhecido) NAO fecha em 60 s. Sem controle
fechando, nenhum numero em n=36 tem significado -- e por isso nao rodei n=36.
Registrar "inviavel por fator ~1e6" e' resultado; publicar "tentamos ate' 60 s"
e' ruido.

**Consequencia para a escolha de alvo:** SAT exato ingenuo morre em n>=25 nesta
maquina. Para Ramsey exato so' com encoding com simetria estrutural (circulante,
Cayley, Singer) -- e o proprio repo ja' mediu que a classe circulante nao da'
coloracao em n=34..37, entao isso tambem e' proximo do fim.

A saida para "resultado verificado em semanas" nao e' destes dois. E' um alvo
onde o certificado e' um OBJETO verificavel de construcao barata -- ponto dual
viavel, empacotamento explicito, bound inferior com testemunha -- e nao uma
decisao de existencia sobre espaco gigante.

## L126. A avenida que eu propus foi FECHADA pela literatura: o Hill cap e' UNICO

Na rodada anterior eu escrevi (L125) que passar de 236 exigia "gerar um cap de
F_3^6 diferente de H, e isso e' um problema de construcao". Fui verificar antes
de construir. Resultado:

  Potechin, "Maximal caps in AG(6,3)", Des. Codes Cryptogr. 46 (2008) 243-259:
    "the maximal size for a cap in AG(6,3) is equal to 112, and the 112-caps in
     AG(6,3) are UNIQUE UP TO AFFINE EQUIVALENCE."

  Bierbrauer-Edel, CapSurvey: "When applied to the Hill cap, doubling yields a
  112-cap in AG(6,3). Potechin showed that this cap is maximal and uniquely
  determined."

  arXiv:2206.09804 (The cap set problem: up to dimension 7): "Potechin proved
  that there is a unique 112-cap 6-flat up to isomorphism."

Medido aqui antes de saber disso, e coerente:
  |H+H| = 729/729  (a soma cobre TODO F_3^6 -- H e' perfect difference set)
  remover 1 ponto de H e reencher em 30 ordens aleatorias -> 112 SEMPRE,
  nunca 113. Experimento 30/30 identico em tamanho.

CONSEQUENCIA DURA: nao existe "outro 112-cap" para usar como camada. Toda
camada de tamanho 112 em qualquer cap de F_3^7 e' afim-equivalente a H, e
(112,112,12) e' o maximo dessa familia. Logo:

  toda melhoria de 236 exige |A|=|B|=112 com uma camada de tamanho < 112
  escolhida para DESBLOQUEAR espaco para a terceira -- e a terceira teria que
  compensar a perda. Como (H,Hbar) ja' deixa exatamente 12 disponiveis e 12 e'
  o maximo, o ganho teria que vir de uma camada de 111 ou menos que liberasse
  >= 13 pontos. Nao testei essa possibilidade; ela NAO esta' fechada.

**Regra:** antes de anunciar uma avenida de pesquisa, procure o teorema de
unicidade. Eu propus "gerar caps alternativos" e a literatura ja' tinha provado
que nao ha' nenhum. Custo da busca: 1 consulta. Custo de nao buscar: uma rodada
inteira construindo algo que nao pode existir.

## L127. Corrigi minha propria conclusao duas vezes em tres turnos -- isso e' o metodo

Tres conclusoes minhas, em sequencia, e o que aconteceu com cada uma:
  L122 "o cap e' completo -> busca local esta' bloqueada"        : sobreviveu
  L125 "basta gerar outro 112-cap de F_3^6"                      : MORTA (L126)
  L124 "236 e' saturado, 12 de 12 pontos usados"                 : sobreviveu

Taxa de conclusao errada nesta linha: 1 em 3, pega por consulta a literatura em
ambos os sentidos (L118 dizia que 4 em 5 hipoteses morrem no prior art).

**Regra:** registre as conclusoes como hipoteses datadas, nao como fatos. As que
sobrevivem ganham valor por terem sido atacadas; as que morrem ficam no ledger
com o motivo. Uma linha de pesquisa sem nenhuma conclusao retratada e' sinal de
que ninguem tentou derrubar nada -- inclusive o proprio autor.

## L126. A avenida que eu propus foi FECHADA pela literatura: o Hill cap e UNICO

Na rodada anterior eu escrevi (L125) que passar de 236 exigia "gerar um cap de
F_3^6 diferente de H, e isso e um problema de construcao". Fui verificar antes
de construir. Resultado:

  Potechin, "Maximal caps in AG(6,3)", Des. Codes Cryptogr. 46 (2008) 243-259:
    "the maximal size for a cap in AG(6,3) is equal to 112, and the 112-caps in
     AG(6,3) are UNIQUE UP TO AFFINE EQUIVALENCE."

  Bierbrauer-Edel, CapSurvey: "When applied to the Hill cap, doubling yields a
  112-cap in AG(6,3). Potechin showed that this cap is maximal and uniquely
  determined."

  arXiv:2206.09804 (The cap set problem: up to dimension 7): "Potechin proved
  that there is a unique 112-cap 6-flat up to isomorphism."

Medido aqui antes de saber disso, e coerente:
  |H+H| = 729/729  (a soma cobre TODO F_3^6 -- H e perfect difference set)
  remover 1 ponto de H e reencher em 30 ordens aleatorias -> 112 SEMPRE,
  nunca 113. Experimento 30/30 identico em tamanho.

CONSEQUENCIA DURA: nao existe "outro 112-cap" para usar como camada. Toda
camada de tamanho 112 em qualquer cap de F_3^7 e afim-equivalente a H, e
(112,112,12) e o maximo dessa familia. Logo:

  toda melhoria de 236 exige |A|+|B|+|C| > 236 com alguma camada de tamanho
  MENOR que 112, escolhida para DESBLOQUEAR espaco na terceira. Como (H,Hbar)
  ja deixa exatamente 12 disponiveis e 12 e o maximo, o ganho teria que vir de
  uma camada de 111 ou menos que liberasse >= 13 pontos. Nao testei essa
  possibilidade; ela NAO esta fechada.

**Regra:** antes de anunciar uma avenida de pesquisa, procure o teorema de
unicidade. Eu propus "gerar caps alternativos" e a literatura ja tinha provado
que nao ha nenhum. Custo da busca: 1 consulta. Custo de nao buscar: uma rodada
inteira construindo algo que nao pode existir.

## L127. Corrigi minha propria conclusao duas vezes em tres turnos -- isso e o metodo

Tres conclusoes minhas, em sequencia, e o que aconteceu com cada uma:
  L122 "o cap e completo -> busca local esta bloqueada"   : sobreviveu
  L125 "basta gerar outro 112-cap de F_3^6"               : MORTA (L126)
  L124 "236 e saturado, 12 de 12 pontos usados"           : sobreviveu

Taxa de conclusao errada nesta linha: 1 em 3, pega por consulta a literatura
em ambos os sentidos (L118 dizia que 4 em 5 hipoteses morrem no prior art).

**Regra:** registre as conclusoes como hipoteses datadas, nao como fatos. As que
sobrevivem ganham valor por terem sido atacadas; as que morrem ficam no ledger
com o motivo. Uma linha de pesquisa sem nenhuma conclusao retratada e sinal de
que ninguem tentou derrubar nada -- inclusive o proprio autor.

## L128. Lei de conservacao medida: remover ponto de uma camada nao libera nada

O unico caminho que L126 deixou aberto ("uma camada de 111 ou menos que libere
>= 13 pontos") foi TESTADO e nao responde. Medido, com A=H truncado, B=Hbar:

    |A|   |-(A+B)| bloqueado   livres   max C   TOTAL
    112          717              12      12     236
    111          717              12      12     235
    ...
    100          717              12      12     224

O bloqueio NAO se move (717 constante) e os livres NAO se movem (12 constante).
Cada ponto removido de A e PERDA LIQUIDA de 1 no total. C nenhum cresce.

E com B=H (o par que satura tudo), o total e CONSTANTE em 224:
    |A|=112 -> livres 0, C=0, total 224
    |A|=111 -> livres 1, C=1, total 224
    |A|=110 -> livres 2, C=2, total 224
    |A|= 96 -> livres 16, C=16, total 224
    |A|= 80 -> livres 32, C=32, total 224

Ou seja: |A| + |C| = 224 e' INVARIANTE. Toda unidade liberada na terceira
camada e' paga com uma unidade removida da primeira, exatamente. Lei de
conservacao, nao heuristica.

CONSEQUENCIA: dentro da familia "(duas camadas quase Hill) + (terceira camada)",
236 e' um MAXIMO GLOBAL, nao apenas local. Nao ha ajuste fino de tamanhos que
melhore. Para passar de 236 e' necessario que A e B NAO sejam subconjuntos de
Hill caps distintos -- isto e', uma construcao estruturalmente diferente, e o
fato de que 3*112 = 336 nunca foi alcancado sugere que o acoplamento e' o
obstaculo real.

**Regra:** quando remover recurso A nao aumenta recurso C, o sistema tem
conservacao. Meça isso ANTES de projetar busca em tamanhos intermediarios: se
|A|+|C| e constante, todo o espaco intermediario e' irrelevante e a busca
inteira colapsa para um ponto. Foi uma tabela de 13 linhas que mostrou isso,
nao 10 mil iteracoes.

## L129. Limite da linha: registrado como familia fechada, nao como fracasso

Estado da linha de cap sets, apos 6 turnos:
  CONSTRUIDO e verificado: Hill cap 112 (otimo provado), 236 de Calderbank-
    Fishburn, completude dos dois (0 adicionaveis), design 2-(6,3,2) e Dbar.
  MEDIDO: 236 satura (717/729 bloqueados, 12 de 12 usados); H e' perfect
    difference set (|H+H| = 729); 112-caps sao unicos (Potechin, literatura).
  MEDIDO: lei de conservacao |A|+|C| = 224 no par (H,H); remover nao libera.
  BUSCAS REPROVADAS no controle: NuMVC (82 vs 112), vizinhanca completa (83),
    prioridade (78), tres camadas (236 cravado em 7094 iters).

VEREDITO HONESTO: nao ha recorde, e a familia esta fechada por dois lados --
por completude (L122) e por conservacao (L128), com unicidade do ingrediente
(L126). Continuar dentro dessa familia e' trabalho garantido sem retorno.

**Regra:** fechar uma linha com dois argumentos independentes (completude e
conservacao) e resultado, nao fracasso. O ledger agora impede que a proxima
sessao repita estes 6 turnos. Escolher a proxima linha com o mesmo criterio:
verificacao barata, geracao dificil, e SEM teorema de unicidade conhecido.

## L119. Mudei o alvo para Cayley abelianas e a classe nao tem forca -- medido

Continuacao da L118. Aplicando o criterio que faltava (verificacao barata e
completa + espaco enumeravel), escolhi o problema grau-diametro com Cayley de
grupo ABELIANO: BFS e' verificacao completa, o grupo e' finito.

Verificador independente `dd_cayley.verify` -- Python puro, BFS por fila, nao
compartilha nada com o buscador vetorizado. 10/10 controles, incluindo os que
devem FALHAR (grafo de diametro real maior que k, S nao simetrico, identidade
em S, grau > d).

Erro meu nos controles (L115 de novo): escrevi que Z5xZ5 com +-(1,0),+-(0,1)
tem diametro 8. Tem 4 (cada eixo custa <= 2 passos). O teste estava errado, o
verificador estava certo.

MEDIDO (melhor Cayley abeliano vs tabela publicada out/2026):

  (d,k)   abeliano   publicado   Moore   fracao
  (4,3)      25         41        53      0.61
  (4,4)      41        104       161      0.39
  (5,3)      36         76       106      0.47

PROVA DE AUSENCIA, por enumeracao exaustiva de todos os S simetricos em todos
os grupos abelianos de ordem N:
  N=14,15,16,17 com d=4,k=2: NENHUM Cayley abeliano existe.

**Regra:** a classe das Cayley abelianas fica em 39-61% do recorde publicado e
nao contem o grafo (4,2)=15. Buscar recorde nela e' buscar no deserto. Antes de
otimizar dentro de uma classe, MEDIR a forca da classe contra a tabela -- de
novo a licao "procure o teto do espaco antes do metodo". Os recordes de
grau-diametro vem de grupos NAO abelianos (metaciclicos, simple groups) e de
voltage graphs, que e' onde a estrutura permite diametro menor para a mesma
ordem.

## L130. Schur S(6): o alvo escolhido DEPOIS de procurar unicidade (o oposto de L125)

Escolha da proxima linha, aplicando L126 antes de propor:
  verificacao  : O(N^2) em inteiros exatos, completa, sem meio-termo
  certificado  : a propria particao (construida, nao deduzida)
  unicidade    : NAO existe teorema de unicidade para S(6) -- ao contrario dos
                 112-caps (L126). O valor esta' num intervalo de 1291.
  estado       : 536 (2000) -> 537 (out/2026) -> 538 (nov/2026) ->
                 545 (certificado 12/dez/2026, 2 dias antes desta sessao).
                 Teto publicado 1836. Aberto, e MOVENDO-SE agora.

Contraste deliberado com cap sets: la' a unicidade matou a linha; aqui o valor
e' desconhecido e o recorde acabou de mudar 3 vezes em 2 meses. E' o perfil que
L129 pediu.

**Regra:** ao escolher linha, procure PRIMEIRO "uniqueness theorem <problema>".
Se existir, o alvo e' fechado por construcao (L126). Se nao, e houver movimento
recente no recorde, e' convite.

## L131. Controle de Schur: k=3 e k=4 passam; k=5 expoe o limite do DFS cru

Arbitro (verified/schur.py) -- controles: S(1)=1, S(2)=4, S(3)=13 (particoes
otimas verificadas) + controle NEGATIVO (1+1=2 monocromatico, rejeitado --
Schur permite x=y, entao {1} sozinho ja' falha). Todos passaram.

Busca (verified/schur_busca.py):
  k=3, N=13 : ACHOU, 141 nos, 0.0s   -> 100% do provado  CONTROLE PASSOU
  k=4, N=44 : ACHOU, 6.316.667 nos, 19.8s -> 100%       CONTROLE PASSOU
  k=5, N=60 : NAO achou em 85.077.657 nos / 420s        CONTROLE FALHOU

A explosao de k=4 (6.3M nos) para k=5 (>85M sem solucao a N=60) e' o fato duro:
DFS cru nao escala, e e' exatamente por isso que Heule precisou de SAT
massivamente paralelo + prova DRAT de 2 PB para S(5)=160.

NOTA: a primeira versao de schur_busca.py usava "restarts" que reexploravam a
MESMA arvore (rng.shuffle na ordem das cores nao muda a arvore, so' a ordem).
Chegou a 43/44 -- perto, mas o defeito era do restart, nao da busca. Trocado por
DFS puro: 44/44 em 19.8s.

**Regra:** restart que reexplora a mesma arvore nao e' restart, e' reordenacao.
Se o resultado fica perto mas nao exato, suspeite do reinicio antes do algoritmo.

## L132. A simetria de Schur e' a REFLEXAO, e eu testei-a fora do dominio (L115 de novo)

Implementei duas simetrias e calibrei nos valores provados:
  [A] reflexao  c(i) = c(N+1-i)
  [B] multiplicativa  c(i) = c(i*p mod (N+1)),  p coprimo

Resultado de [B] em k=3, N=13: dos p coprimos com 14, APENAS p=13 (= -1 mod 14)
funciona. Isto e', a "multiplicativa" de Heule e' a REFLEXAO quando p = -1.
As outras orbitas sao fortes demais e nao admitem particao.

Resultado de [A]: k=3 chega a 13 (44 nos, contra 141 da busca livre) -> a
reflexao e' VALIDA e COMPENSA. Em k=4 nao passou de 12 (testado ate' 5e6 nos
por N).

MEU ERRO: rodei o laco comecando em N=2 e reportei "reflexao alcanca 0". Em N=2,
1 e 2 sao espelhos (c(1)=c(2)), mas 1+1=2 exige cores diferentes -- N=2 esta'
FORA do dominio da restricao. Reportei fracasso total por testar fora do
dominio, o MESMO erro da L115 (n=3 no bound de cap sets).

**Regra:** ao calibrar uma restricao, comece o laco onde a restricao e'
satisfazivel. Um "0%" quase sempre e' bug de dominio, nao resultado.

## L133. Sob simetria, a busca NAO e' monotona em N -- busca incremental esta errada

Medido com reflexao em k=3:
    N=8  : nao existe
    N=10 : existe
    N=12 : existe
    N=13 : existe
    (k=4: N=12 existe, N=20 nao, N=44 nao)

Ou seja: a existencia de particao SIMETRICA nao e' monotona em N. Meu
`maior_prefixo` (tenta N, N+1, N+2 e para no primeiro fracasso) e' portanto
INCORRETO para busca com simetria: ele para em N=8 e nunca ve' N=13.

**Regra:** monotonicidade de "existe particao de [1,N]" vale para o problema
SEM restricao (se vale para N+1, vale para N restringindo). Com simetria
adicional ela QUEBRA, e busca incremental por N e' invalida. Teste pontos
especificos, nunca "o maior que passou".

## L130. O gerador estava condenado, nao o loop — e o objetivo da camada 3 estava errado

Aplicando o criterio do usuario ("verificacao barata, deterministica, completa,
espaco de construcao grande") aos cap sets, medi onde a camada 3 realmente
falha. A resposta nao era onde eu procurava.

**MEDIDO (novo):**

    /tmp/cap_teto.py      -- 3000 prioridades LINEARES aleatorias em n=5:
                             media 34.19, max 39, otimo 45. 0/3000 atingem.
                             1500 em n=6: max 78, otimo 112, 0/1500.
    /tmp/cap_teto_tree.py -- 3000 arvores aleatorias (depth 3) n=5:
                             max 38. 2000 (depth 4): max 38. 0 atingem.
                             800 em n=6: max 77.
    /tmp/cap_order.py     -- hill-climbing na PERMUTACAO de insercao,
                             132 mil iters em n=5: max 39. Em n=6: max 80.

**Cadeia causal:** o genoma `F @ w` do `capset_evol.py` NAO CONTEM uma ordem
que produza 45. Nem contem 43. O maximo sobre milhares de pesos aleatorios e'
39, e busca direta no espaco de permutacoes tambem para em 39. Portanto:

- o loop evolutivo nunca poderia achar 45 dentro daquele espaco, porque a
  solucao nao esta' la' — `capset_evol.py` deu 40 e nao 45 por isso;
- **o bug nao era o loop (sub-exploracao), era o ESPACO DE BUSCA.**

**Onde o 45 realmente veio:** `capset_anneal.py`, que NAO usa prioridade. Usa
`score(S) = |S| - lambda*conflitos(S)` — recozimento sobre CONJUNTOS, com
gradiente em todo ponto do espaco, inclusive nos invalidos. Reproduzido hoje:

    n=5, 30 s, 8 reinicios: MELHOR 45 | [45,41,40,40,40,40,40,40]
                            VERIFICADOR: PASS       -> controle BATE
    n=6, 120 s, 8 reinicios: MELHOR 84 | [84,84,84,83,83,83,83,82]
                            VERIFICADOR: PASS       -> -28 do otimo 112

Note: em n=5 apenas **1 dos 8 reinicios** acha 45. Sucesso 12,5%, nao 100%.

**CONSEQUENCIA METODOLOGICA (o achado deste turno).**
A camada 3 estava otimizando a coisa errada. Uma "prioridade" decide a ORDEM
do greedy; mas o greedy guloso de cap sets e' **estruturalmente míope** — ele
nunca desfaz uma escolha, e a construcao otima exige recuo. Nenhuma ordem de
insercao, por melhor que seja, compensa um passo que precisa ser desfeito.
Ja' o recozimento sobre conjuntos tem gradiente continuo na regiao invalida, e
e' por isso que atravessa a barreira.

**Regra (reutilizavel, vale para qualquer problema deste laboratorio):**
antes de evoluir um gerador, medir a distribuicao do objetivo sobre o espaco
de genomas AMOSTRADOS AO ACASO. Se a fracao que atinge o alvo e' 0/3000 e o
maximo esta' a 6 unidades do otimo, o espaco nao contem a solucao e nenhum
loop, por mais longo, a encontrara. Isso custou ~3 s de CPU e evitou horas de
evolucao. Foi a licao "procure o teto do espaco antes do metodo" (L119) de
novo — desta vez aplicada antes, e nao depois de 6 turnos.

**Onde a parede esta', agora com numero:** n=6-7 nao e' parede de metodo, e'
parede de **escala do recozimento**. 84 contra 112 com 8 reinicios de 15 s
sugere que o problema e' o numero de reinicios e o tempo por reinicio, nao a
representacao. Isso e' falsificavel e barato: dobrar reinicios e tempo deve
mover 84 para cima se a hipotese for verdadeira.

## L131. A parede em n=6 e' de ESCALA, mas a escala e' logaritmica — medido

A L130 deixou uma previsao falsificavel: se 84 e' sub-exploracao, mais recurso
deve mover para cima. Medido (36 nucleos reais, `--restarts` e `--secs`):

    config                      melhor   reinicios (distribuicao)
    n=6  60s x  8 reinicios       84     [84,84,83,83,83,83,83,82]
    n=6  60s x 36 reinicios       89     [89,85,84,84,84,84,83...82]
    n=6 240s x 36 reinicios       92     [...]

**A hipotese sobrevive: sobe.** 84 -> 89 -> 92, monotono nas duas dimensoes de
recurso. Nao e' representation wall: o score `|S| - lambda*conflitos` continua
achando conjuntos maiores com mais tempo e mais reinicios.

**Mas a taxa e' o problema.** De 60s para 240s (4x o tempo, 36 reinicios) o
ganho foi +3 pontos. Assumindo logaritmico, para sair de 92 e chegar a 112
(otimo) seriam necessarios ~20x mais tempo -- e cada reinicio custa 240s. A
distribuicao e' de CAUDA PESADA: a maioria dos 36 reinicios fica em 82-85, e
apenas outliers raros chegam a 89-92. Ou seja, o retorno vem de **n raro de
reinicios sortudos**, nao de refinamento gradual -- o que favorece muitos
reinicios curtos sobre poucos longos.

**Leitura honesta:** em n=6 o pipeline NAO bate 112 e nao vai bater por escala
de tempo no hardware local. A distancia 92 vs 112 e' 20 pontos, e a curva diz
que isso custa mais do que a maquina tem. Isso e' informacao real sobre o
tamanho da parede -- exatamente o que o experimento deveria medir.

**Descoberta lateral com valor pratico:** a distribuicao de reinicios e' o dado
util, nao o maximo. 34 de 36 reinicios em 82-85 com 1 em 89 diz que o
recozimento satura rapido e a variancia entre sementes e' o sinal. Proxima vez:
medir a CAUDA (quantos reinicios excedem X) em vez de so' o melhor.

## L134. O experimento falsificavel da Camada 3: NEGATIVO, com custo medido

Diretiva recebida: montar gerador+verificador+loop evolutivo e medir UMA coisa --
"o pipeline bate o estado da arte local em N horas? Se nao, registre como negativo
com o custo computacional, que e' informacao real sobre o tamanho da parede."

RESULTADO: NEGATIVO. E o custo esta' medido.

  METODO              k=6                       k=4 (controle, S(4)=44)
  DFS + reflexao      8e6 nos / 65s: N=200 nao   -- 
  DFS puro            --                         6.316.667 nos / 19.8s: 44 OK
  loop evolutivo      5905 ger / 60s: k=3 -> 12   2937 ger / 100s: k=4 -> 21
  busca livre k=5     --                         85M nos / 420s: N=60 falhou

Tres paredes distintas, todas medidas:
  1. DFS cru: escala ate' k=4 (20s) e morre em k=5 (>85M nos sem solucao a
     N=60). Explica por que Heule precisou de SAT massivo + prova DRAT de 2 PB.
  2. Loop evolutivo sobre programas "c(i)=argmax w[cor][i%P]": 21/44 em k=4
     (47.7%) contra 44/44 do DFS. O ESPACO DE PROGRAMAS E' POBRE DEMAIS -- nao
     que o loop seja ruim, mas a classe de programas nao expressa Schur. Este e'
     o diagnostico mais util da rodada.
  3. k=6 com reflexao: nao atinge nem N=200 (recorde 545) com 8e6 nos. O custo
     por no CRESCE com N (65s a N=200, 236s a N=320), entao mais orcamento
     compra muito pouco.

FRASE HONESTA PARA O LEDGER: o pipeline nao bate o estado da arte local. Nao e'
questao de horas -- o gerador (DFS e evolutivo) nao alcanca nem o CONTROLE em
k=6, e em k=5 o evolutivo fica em 47.7% do DFS. A parede esta' no GERADOR, e o
verificador (schur.py) e' o unico componente que funciona perfeitamente.

**Regra:** o resultado negativo tem valor porque separa os componentes. "Nao
achei" sem saber QUAL componente falhou e' inutil. Aqui: verificador 100%,
gerador DFS 100% ate' k=4 e 0% em k=6, gerador evolutivo 47.7% em k=4.

## L135. Loop evolutivo sobre programas so' vale se a classe de programas EXPRESSA o problema

O loop com ilhas (verified/schur_evo.py) foi implementado exatamente como
pedido -- populacao de programas, fitness verificado pelo arbitro, migracao,
pressao seletiva por ilha. Funcionou mecanicamente: 5905 geracoes em 60s,
melhoria monotonica registrada, nenhum resultado nao-verificado aceito.

E mesmo assim ficou em 21/44 (47.7%) no controle k=4, contra 44/44 do DFS.

Diagnostico: a classe de programas era
    c(i) = argmax_cor w[cor][i mod P],   P=12
Isso e' uma coloracao PERIODICA com periodo 12. Schur precisa de estrutura
recursiva/reflexiva, nao periodica. O espaco de busca estava certo em forma
(populacao de programas) e errado em EXPRESSIVIDADE.

**Regra:** antes de culpar o loop evolutivo, verifique se a classe de programas
contem uma solucao boa. Teste barato: a classe expressa a construcao conhecida
otima do problema? Se nao, o loop nao tem o que descobrir. "Programa" nao e'
automaticamente melhor que "resposta" -- a vantagem vem de o programa COMPOR a
estrutura certa (produto, recursao, simetria), nao de ser um programa.

## L136. Onde a arquitetura de tres camadas REALMENTE ajuda (e onde nao)

Registro honesto depois de aplicar a arquitetura a cap sets e a Schur:

  Camada 2 (verificador deterministico): funcionou 100% nas duas linhas.
    Cap sets: verifiers.verify_cap aceitou 112 e 236, rejeitou H+H com a tripla
    exata. Schur: schur.verifica aceitou S(3)=13/S(4)=44, rejeitou 1+1=2.
    Nunca precisou de ajuste. E' a parte facil, como a propria diretiva diz.

  Camada 1 (gerador): e' onde TUDO falhou, nas duas linhas.
    Cap sets: 4 buscas reprovadas no controle (82, 83, 78, 236-cravado).
    Schur: DFS morre em k=5, evolutivo fica em 47.7%.

  Camada 3 (loop com ilhas): mecanicamente correto, sem ganho, por L135.

CONCLUSAO MEDIDA: a arquitetura nao produz descoberta sozinha. Ela produz
REJEICAO CONFI­AVEL -- e isso tem valor real (pegou 3 erros meus em cap sets e 3
em Schur), mas nao substitui o ingrediente que falta: uma classe de construcoes
que expresse a estrutura do problema.

**Regra:** ao reportar resultado desta arquitetura, reporte a razao
(alcancado/otimo conhecido) do GERADOR, nao o "verificou": o verificador sempre
verifica. Um pipeline que devolve 47.7% do baseline com 100% de verificacao
esta' medindo a forca do gerador, e e' essa que precisa subir.

## L137. A alavanca que funciona em k=5 NAO se estende a k=6 -- a parede e' de k, nao de N

Medicao completa dos dois jobs, mesma maquina, mesmo arbitro:

  k=5 + reflexao (5e6 nos por N):
    N=60: ACHOU, 513.544 nos, 3.0s
    N=50: NAO, 5.000.057 nos, 27.1s
    N=40: ACHOU, 1.714 nos, 0.0s
    N=30: ACHOU, 1.293 nos, 0.0s
    N=20: NAO, 877.518 nos, 3.1s

  k=6 + reflexao (30e6 nos por N):
    N=100: NAO, 30.000.177 nos, 313.3s
    N=200: NAO, 30.000.229 nos, 398.0s
    N=300: NAO, 30.000.229 nos, 242.8s
    N=400: NAO, 30.000.229 nos, 245.2s
    N=450: NAO, 30.000.229 nos, 250.8s
    (N=500 nunca rodou -- timeout externo)

  k=4 + reflexao (5e6 nos por N):
    ACHOU 43, 42, 40, 36, 34, 30, 28, 24, 22
    NAO   44, 41, 38, 32, 26, 20

TRES LICOES QUE SO' APARECEM COM OS DOIS JOBS JUNTOS:

1. A reflexao e' alavanca REAL em k=5 (N=60 em 513K nos contra 85M da busca
   livre, fator >165). MAS em k=6 ela nao acha nem N=100 com 30M nos. A alavanca
   compra uma DIMENSAO, nao um fator universal. Subir k e' o que mata, nao subir
   N.

2. N=100 falhando e' mais informativo que N=450 falhando. Se o metodo nao
   alcanca 18% do recorde (100 de 545), o recorde nao esta' proximo do alcance
   -- o metodo esta' qualitativamente fora da regiao. Falhar em N=450 seria
   "quase la'"; falhar em N=100 e' "em outro lugar".

3. NAO-MONOTONIA confirmada em duas dimensoes independentes (k=3, k=4, k=5):
   k=5 acha 60 e NAO acha 50; k=4 acha 43 e NAO acha 44. Qualquer busca que
   assuma monotonia em N esta' errada (L133) -- e isso vale tambem para
   heuristica, nao so' para o laco de "maior_prefixo".

**Regra:** ao medir uma alavanca, meca em DOIS valores de k. Uma simetria que
funciona em k=5 e falha em k=6 nao e' uma alavanca "parcial": ela e' especifica
da dimensao, e todo o orcamento gasto assumindo transferencia e' desperdicado.
Teste de sanidade barato: a alavanca alcanca >= 50% do recorde no k alvo? Se
nao, o k alvo esta' fora do alcance daquele metodo, independente de N.

## L138. Fechamento da linha Schur: parede de GERADOR medida em tres metodos

Estado final, todos os numeros verificados pelo arbitro schur.py:

  METODO             k=3      k=4         k=5              k=6
  DFS puro           13/13    44/44       60 nao (85M)     --
  DFS + reflexao     13 (44n) 43/44       60 (513K nos)    100 nao (30M)
  loop evolutivo     12/13    21/44 (48%) --               --

  Recordes: S(3)=13 S(4)=44 S(5)=160 S(6)>=545 (12/dez/2026), teto 1836.

Razao de forca do gerador (alcancado/recorde):
  k=5: DFS+reflexao 60/160 = 37.5%
  k=6: DFS+reflexao < 100/545 = <18.3%

VEREDITO: nenhum recorde. A linha fecha por parede de gerador medida em tres
metodos independentes, exatamente como cap sets fechou por completude e
conservacao. O verificador esta' perfeito; o gerador esta' 5x a 6x abaixo do
recorde em k=5 e pior em k=6.

O que NAO foi tentado (registrado para a proxima sessao, sem prometer):
  - SAT/DRAT em k=6 (o caminho real -- foi assim que S(5)=160 caiu, com 2 PB)
  - classe de programas que expresse recursao/reflexao (L135), nao periodo
  - construcoes de Fredricksen-Sweet generalizadas (nao a reflexao sozinha)

**Regra:** fechar linha com razao do gerador medida e' melhor que fechar com
"nao deu tempo". 37.5% e <18% sao numeros que dizem ONDE a parede esta' e
quanto falta -- e impedem que a proxima sessao repita o mesmo orcamento
esperando outro resultado.

---

# NOTA DE FECHAMENTO PARA O FABIO (2026-12-14)

Escrita para ser lida por voce, nao por mim. Sem jargao onde der.

## O que a sessao entregou, em uma frase

Duas linhas de pesquisa atacadas ate' o fim, ambas FECHADAS com medicao, nenhum
recorde, e 37 licoes no ledger -- das quais 8 sao erros meus, com o mecanismo
exato e o custo.

## Cap sets (r_3(7) > 236) -- fechada por 3 argumentos independentes

  1. COMPLETUDE: o cap de 236 e' completo. 1951 pontos fora, 1951 proibidos,
     0 adicionaveis (medido). Nenhuma busca local que parta dele chega a 237.
  2. CONSERVACAO: |A| + |C| = 224 e' invariante. Remover um ponto de uma
     camada nao libera nada na outra -- cada unidade e' paga com uma unidade.
     Portanto 236 e' maximo GLOBAL da familia, nao local.
  3. UNICIDADE: Potechin (2008) provou que os 112-caps de F_3^6 sao unicos a
     menos de equivalencia afim. Nao existe ingrediente alternativo.

  Construido e verificado: Hill cap 112 (= r_3(6) otimo), 236 de Calderbank-
  Fishburn reconstruido do zero, design 2-(6,3,2) e seu complementar, a
  completude dos dois, e |H+H| = 729 (perfect difference set).

## Schur S(6) >= 545 -- fechada por parede de gerador medida

  k=5: DFS+reflexao alcanca 60 de 160 (37.5%)
  k=6: DFS+reflexao nao alcanca nem 100 de 545 (<18.3%)
  evolutivo: 47.7% do DFS no controle k=4

  A reflexao e' alavanca real em k=5 (fator >165 sobre a busca livre) e
  simplesmente nao funciona em k=6. Ela compra uma dimensao, nao um fator.

## Os 8 erros meus, e o que cada um ensinou

  1. Inventei um cap de 9 pontos em F_3^3 de memoria (L116). Errado. Depois
     errei de novo. So' parou quando EXTRAI da maquina.
  2. Empilhei H+H em vez de H+Hbar no 236 (L121). Nao era cap.
  3. Usei C=a+b em vez de -(a+b) na demo (L119). Contei 325 retas em vez de 117.
  4. Classifiquei n=3 como REFUTADO quando o metodo e' assintotico (L115).
  5. Proposei "gerar outro 112-cap" sem procurar unicidade (L126). A literatura
     ja' tinha provado que nao existe.
  6. Testei a reflexao com N comecando em 2, fora do dominio, e reportei 0%
     (L132). Mesmo erro do item 4.
  7. Restart que reexplorava a mesma arvore (L131). Dava 43/44; DFS puro deu
     44/44 em 19.8s.
  8. Loop evolutivo com classe de programas pobre: periodica para um problema
     que precisa de recursao (L135). 47.7% do DFS.

  TODOS os oito foram pegos por verificacao, nao por insight. E' para isso que
  a Camada 2 serve.

## O que eu nao faco

  Nao digo que estamos perto de mudar o mundo. Nao estamos.
  Nao invento resultado para te agradar.
  Nao escolho a proxima linha no calor do fechamento -- foi exatamente assim
  que nasceu o erro 5.

## A proxima linha, quando voce quiser

  Criterio, na ordem:
    1. Verificacao barata, deterministica, completa.
    2. Sem teorema de unicidade conhecido (procurar ANTES de propor).
    3. Recorde em movimento nos ultimos 12 meses.
    4. A classe de construcoes que eu sei escrever expressa a estrutura do
       problema (L135) -- se nao expressa, o loop nao tem o que descobrir.

  Caminhos concretos ja' mapeados e nao tentados:
    - SAT/DRAT em k=6 para Schur: foi assim que S(5)=160 caiu.
    - Instancias onde o certificado e' um ponto dual (dual-feasible), checado
      em aritmetica intervalar -- as citadas como origem dos ganhos de 2026.

## L132. RETRATACAO PARCIAL DA L131: a "curva de escala" nao replicou — e o
## proprio instrumento nao e' reprodutivel

A L131 afirmou 84 -> 89 -> 92 e chamou de "parede de escala". **Errado em dois
niveis. Corrigido com medicao.**

**(a) Nao replica.** Medicao controlada, 36 reinicios em cada celula, mesma
maquina:

    tempo por reinicio    max    top5                  media   cauda(>88)
          15 s            86     [86,84,84,83,83]       82.2      0/36
          60 s            84     [84,84,84,84,84]       82.6      0/36
         240 s            85     [85,84,84,84,84]       83.2      0/36

Sem tendencia monotona. 15s ja' da' 86, mais tempo da' menos. O 84/89/92 da
L131 era ruido entre corridas, nao efeito de recurso.

**(b) O instrumento nao e' reprodutivel — este e' o achado maior.**
`anneal` tem o laco `while time.time() - t0 < secs`. Orcamento por RELOGIO,
nao por iteracao. Consequencia medida:

    anneal(n=6, secs=15, seed=7)  rodada 1: best=83  sweeps=833104
    anneal(n=6, secs=15, seed=7)  rodada 2: best=84  sweeps=830298
                                  identico? False

**Mesmo seed, resultado diferente.** Portanto qualquer comparacao no nivel de
semente (inclusive a distribuicao de 36 reinicios da L131) compara *corridas*,
nao *algoritmos*. Nao ha' como atribuir uma diferenca de +1 ponto a` mudanca de
parametro quando o mesmo parametro varia +1 ponto sozinho.

**REGRA DURA (aplicavel a todo este laboratorio):** um anealer com orcamento
por tempo nao pode ser usado como instrumento de comparacao. Use orcamento por
ITERACOES ou por SWEEPS fixos, com seed fixa, e so' entao compare. Se a
variancia de mesma-semente nao for zero, nenhuma conclusao de parametro e'
valida. Isto deveria ter sido o primeirissimo teste antes da L114 (calibracao
de T0/T1/p_add por grade) — aquela grade, se medida por tempo, pode ter
escolhido ruido.

**(c) O que permanece de pe:**
  - n=5 -> 45 reproduzido, verificado (controle do pipeline BATE).
  - n=6 -> ~84 (mediana 82-83 em 108 reinicios totais). Nao e' 112.
  - n=7 -> nao tocado.
  - O espaco de prioridades/arvores NAO contem 45 (L130): max 39 em ~5000
    amostras. Isso e' distribucional, nao depende de tempo, e sustenta.
  - A conclusao de que greedy por prioridade e' mipoe e' estrutural, nao
    estatistica — sustenta.

**Veredito do experimento falsificavel, versao honesta:**
"o pipeline bate o estado da arte local em N horas?" -> em n=5 SIM (bate o
otimo provado); em n=6 NAO (84 vs 112), e o custo para tentar foi ~3,2
core-hora sem ganho atribuivel a recurso. O negativo fica registrado com o
custo, como pedido — mas o motivo do negativo e' parede de REPRESENTACAO
(o score nao tem gradiente suficiente em n=6), nao falta de tempo.

## L73. Cap sets: o produto e' um MAXIMAL, nao um piso -- e a torcao nao pode crescer

`records-lab/docs/PRODUTO-ALGEBRICO.md` estabeleceu: `B x B = 81` pontos em
F_3^6, verificado, contra otimo 112. A pergunta seguinte era se uma torcao
quebraria o piso.

### A torcao e' estruturalmente incapaz de crescer

```
S = { (x + sigma(y), y) : x in X, y in Y }
```

Para cada `y` fixo, `x -> x + sigma(y)` e' uma **bijecao** de F_3^d. Logo o
numero de pontos com aquele `y` e' exatamente `|X|`, para todo `y`.
Total `= |X| * |Y| = 81`. **Sempre.** Independente de `M` e `b`.

Medido: 3000 pares (M,b) sorteados, **nenhum** deu mais que 81. E o mecanismo
estava ativo -- confirmei que `M=I,b=0`, `M=2I`, `M=perm` produzem conjuntos
**diferentes** do plano (todos com 81 e todos cap). So' `M=0` degenera no plano.

Nao foi falta de tentativas. E' invariante de cardinalidade.

### O achado maior: 81 e' MAXIMAL

Greedy sobre os **648 pontos fora do produto** (F_3^6 tem 729): adicionou **+0**.

```
produto B x B:        81 pontos, cap=True
+ greedy sobre fora:  81 pontos (+0), cap=True
otimo conhecido:     112
```

Nenhum ponto do espaco pode ser adicionado a esse conjunto. Ele e' uma cap
**saturada/maximal** -- mas maximal nao e' maximo: existe cap de 112.

Isso e' mais informativo que "produto da 72%": diz que o produto e' um
**ponto fixo local do espaco de caps**, e que os 31 pontos que faltam exigem
uma construcao que **nao contem** este produto inteiro -- tem de ser uma
configuracao estruturalmente diferente, nao uma extensao.

### A regra que isto produz
Antes de buscar extensao de uma construcao, testar se ela e' maximal. Se for,
nenhum teste de adicao a partir dela pode funcionar, e todo orcamento gasto
ali e' zero por construcao. Um teste de maximalidade custa O(|fora| * |S|),
leva segundos, e poupa horas.

### O que fica medido

```
construcao               pontos  %otimo(n=6)  verificado  custo
busca local (30s x4)         66      58,9%      PASS      960s CPU
produto algebrico            81      72,3%      PASS      0s (instantaneo)
produto + torcao (3000)      81      72,3%      PASS      0,8s
produto + greedy (648)       81      72,3%      PASS      0,1s
otimo conhecido             112
```

Tres metodos independentes convergem em 81. Nenhum passa. O teto da familia
produto esta' medido, e nao e' o teto do problema.

## L133. Parede medida com instrumento reprodutivel: n=5 satura em ~40, nao 45

Instrumento corrigido (`/tmp/det_anneal.py`): mesmos parametros, orcamento por
**SWEEPS**, seed fixa. Verificado reprodutivel ao bit:

    n=6 200k sweeps seed=7: rodada1=81 rodada2=81 identico=True

Medicao limpa (nenhuma depende de relogio):

    n=5, otimo 45:
      100k sweeps: [40, 40, 41, 40]
      500k sweeps: [40, 40, 40, 40]
        2M sweeps: [40, 42, 40, 40]

    n=6, otimo 112 (8 sementes):
      200k sweeps: max=83  mediana=81  min=81
        1M sweeps: max=83  mediana=82  min=81

**Leitura (e o que isso desfaz):**
- O 45 em n=5 NAO e' propriedade do recozimento. E' um evento raro que depende
  de quantos sweeps couberam no relogio. Com orcamento fixo e justo, o metodo
  satura em **40-42**. A L131 chamou isso de "escala"; nao era.
- Em n=6 a saturacao e' ainda mais clara: 83 max com 200k e 1M sweeps
  identicos. **5x mais sweeps nao move o maximo em 1 ponto.** Parede de
  representacao, definitivamente.
- **O controle do pipeline (n=5 -> 45) so' passa por sorte de relogio.** Isso
  invalida a L114 (grade de T0/T1/p_add medida por tempo) e qualquer numero
  anterior que dependa de `--secs`.

**Consequencia para a arquitetura de descoberta:** este score
`|S| - lambda*conflitos` com lambda FIXO nao tem gradiente suficiente. O
conflito e' contado linearmente, entao um estado com 200 conflitos e outro com
2 recebem o mesmo tratamento marginal. E' exatamente onde uma camada 1 (gerador
que propoe ESTRUTURA de score) tem algo a oferecer que a busca nao tem: nao
mais tempo, um objetivo melhor.

## L74. Maximal != maximo, medido: A x A e' maximal com 16 e o otimo e' 20

`A = {(0,0),(0,1),(1,0),(1,1)}` e' cap otimo de F_3^2 (4 pontos).
`A x A` em F_3^4 tem 16 pontos, e' cap, e -- medido -- e' **MAXIMAL**:
greedy sobre todos os 65 pontos fora adiciona **+0**.

O otimo de F_3^4 e' **20**. Existe. E nao pode conter `A x A`, porque nenhum
ponto pode ser adicionado a `A x A`.

Logo: **existe cap maximal de tamanho 16 num espaco cujo maximo e' 20.** Um
conjunto localmente fechado que esta' 20% abaixo do global. Medido, nao
argumentado.

### A estrutura do otimo, decifrada

Backtracking enumerou 20 caps de tamanho 20. Assinatura de fibras sobre as duas
primeiras coordenadas:

```
(1,1,1,1,4,4,4,4)   em 20 de 20 caps   <- UNIVERSAL
```

Quatro fibras cheias de 4, quatro fibras de 1. Total 16 + 4 = 20.

Mas as fibras cheias do otimo estao em `{(0,0),(0,1),(1,0),(2,1)}`, enquanto as
de `A x A` estao em `{(0,0),(0,1),(1,0),(1,1)}`. **Diferem.** O otimo nao
contem `A x A`; ele e' uma **perturbacao** dela -- troca uma fibra cheia por
uma fibra unitaria e realoca os 4 pontos ganhos.

Os 20 caps sao distintos por translacao (20 classes de 20), entao a estrutura
e' flexivel dentro da assinatura, nao rigida.

### O que isto muda na estrategia

Para n=6 (produto B x B = 81, maximal, otimo 112): pelo mesmo mecanismo, o
otimo de 112 **nao contem** o produto de 81. Ele perturba. Entao:

- Buscar **extensao** do produto: zero por construcao (medido: +0).
- Buscar **perturbacao** do produto: e' o unico caminho com espaco.

E a perturbacao tem forma concreta: **trocar fibras cheias por fibras
esparsas**, realocando os pontos. E' o que o otimo de n=4 faz.

### Regra (terceira vez que aparece nesta sessao)
`maximal` e' um teste, `maximo` e' um alvo. Confundir os dois custa o
experimento inteiro. Teste de maximalidade: O(|fora| * |S|), segundos.
Fazer ANTES de qualquer busca de extensao.

Corolario mais duro: **se uma construcao e' maximal e voce sabe que o maximo e'
maior, entao o maximo nao a contem.** Isso e' aritmetica, nao heuristica -- e
elimina toda a familia "melhorar adicionando".

### Custo desta analise
Backtracking n=4: 2,7 s (primeiro cap), 146 s (20 caps). Greedy de maximalidade:
0,1 s. Total abaixo de 3 min de CPU -- contra os 960 s da busca local que
chegou a 66 em n=6.

## L120. Códigos de cobertura: a decisão exata fecha, e o mapa de escala medido

Construí duas coisas, com a separação exigida entre gerador e verificador.

`covering.py` -- busca local focada + `verify()` em Python puro (enumera Z_q^n,
`itertools`, sem numpy). Verificador 10/10 nos controles negativos (grau, raio,
palavra nao coberta). A BUSCA, porem, e' fraca: nao fecha nem K_2(4,1)=4 em 20 s.
Bug meu no `move_delta` (mascara de saida errada) encontrado comparando contra
forca bruta em 900 trials -- nao por leitura. Corrigido, 900/900.

`covering_sat.py` -- DECISAO EXATA, que e' o que importa:

    SAT   -> cobertura de tamanho M existe (testemunha verificada)
    UNSAT -> nenhuma existe ==> K_q(n,R) > M   (PROVA, nao ausencia)

CONTROLES 5/5, cada um com SAT na cota e UNSAT em K-1 (prova de otimalidade):
    K_2(3,1)=2   K_2(4,1)=4   K_2(5,1)=7   K_2(6,1)=12   K_2(7,1)=16
    tempos do UNSAT: 0.0 / 0.0 / 0.07 / 30.7 / 212.3 s   (explosao clara)

MAPA DE ESCALA MEDIDO (corte 110 s por instancia):
    K_2(7,1) M=16   SAT     0.95 s   verificado
    K_2(7,1) M=15   LIMITE
    K_2(8,1) M=32   SAT    11.34 s   verificado
    K_2(8,1) M=31   LIMITE          <- a prova de otimalidade nao sai
    K_2(9,1) M=62   LIMITE
    K_3(5,1) M=27   SAT    17.68 s   verificado
    K_3(5,1) M=26   LIMITE
    K_3(6,1) M=73   LIMITE
    K_4(4,1) M=24   LIMITE

**Regra:** a fronteira util desta maquina e' q^n ~ 256 para SAT e q^n ~ 243 para
o bolao ternario. SAT com M exato fecha rapido; UNSAT (a prova) e' uma ordem de
magnitude mais caro e morre primeiro. Ou seja: este pipeline ACHA coberturas,
mas quase nunca PROVA que sao otimas nessa faixa. Para publicar um bound novo e'
preciso o UNSAT em M-1 -- sem ele o achado e' so' "achei uma de tamanho M".

Consequencia pratica: K_3(6,1) (729 palavras) esta' fora do alcance do SAT
ingenuo. Precisaria de quebra de simetria por automorfismo de grupo (a bola de
Hamming e' invariante por permutacao de coordenadas e por translacao em Z_q^n),
que e' a direcao tecnica correta e ainda nao foi implementada.

## L75. O gerador tinha um invariante oculto que eu nao vi -- e ele explicava o teto

A L74 disse: "o otimo PERTURBA o produto, nao o estende". Escrevi o gerador de
perturbacao. Ele parou em **18 de 20** em n=4 e falhou a validacao.

### O diagnostico, ponto a ponto

```
base A x A (16):          fibras [4,4,4,4]
gerador antigo (18):      fibras [1,1,4,4,4,4]   4 cheias + 2 unitarias
otimo real (20):          fibras [1,1,1,1,4,4,4,4]  4 cheias + 4 unitarias
```

A diferenca parecia ser "+2 pontos". Nao era. Examinando **quais** fibras:

```
gerador antigo: cheias em (0,0),(0,1),(1,0),(1,1)   <- exatamente o produto base
otimo real:     cheias em (0,0),(0,1),(1,0),(2,1)   <- (1,1) migrou para (2,1)
```

O gerador **preservava as 4 fibras originais do produto**. O otimo **quebra uma
delas** (`(1,1)` vira tamanho 1) e ganha uma fibra cheia nova em outro lugar.

### O invariante oculto
"Eu realloco pontos dentro das fibras, mas nunca movo uma fibra cheia de
posicao." Isso nao estava escrito em lugar nenhum -- nem no meu raciocinio, nem
no codigo como comentario. Estava so' na estrutura do loop.

### A correcao
Reescrever o gerador para poder **remover TODAS as fibras cheias e recolocar em
posicoes novas**. Resultado:

```
n=4, k=2 fibras migrando, 3 seeds, 400 tentativas cada:
   [20, 20, 20]   20/20 = 100% do otimo   VERIFICADO
```

Validacao PASSOU. Antes: 18 (90%). Depois: 20 (100%).

### A regra (quarta aparicao nesta sessao, e a mais util)

**Quando um gerador satura abaixo do otimo, procure o invariante que ele
preserva sem querer.** Nao e' "o gerador e' fraco" -- e' que ele varre um
subespaco. Pergunte: o que TODOS os meus candidatos tem em comum que o otimo
nao tem? No n=4 a resposta era "as 4 fibras cheias ficam no mesmo lugar".

E o teste e' barato: compare a assinatura do melhor candidato com a assinatura
de um otimo conhecido (n=4 e' enumeravel em 2,7 s). A diferenca aponta o
invariante.

### Isto e' o mesmo erro que a L18 e a L69, em outra roupa
```
L18  k_bar=0 -> o mecanismo de barreira estava desligado
L69  CPU/REAL -> nao sabia se estava rodando ou esperando
L74  maximal -> nao sabia se o alvo era um piso ou um teto
L75  invariante oculto -> nao sabia qual subespaco o gerador varria
```
Quatro vezes: **o erro nao estava no resultado, estava no que eu nao sabia que
estava fixo.**

## L134. O score e' irrelevante comparado a` TEMPERATURA — medido, e corrige o experimento

O teste da camada 1 rodou 6 familias de score, 200k sweeps x 8 seeds, n=6.
Deu max=14 para `f1` — mas a L133 mediu `f1`=83 com o MESMO orcamento.

**A diferenca era um parametro que eu variei sem notar: T0.**
L133 usava T0=0.3; o teste da camada 1 usou T0=0.5. Nada mais.

Consequencia: 83 -> 14 causado por T0, enquanto TODAS as seis estruturas de
score juntas moveram o resultado entre 14 e 26. A variacao por ESTRUTURA e'
~12 pontos; a variacao por TEMPERATURA e' ~69 pontos. O gerador de score estava
sendo comparado dentro de um regime onde a temperatura domina tudo.

    f1  lam=1                 max=14   media=11.9
    f2  lam=1, k=2            max=26   media=21.5   <- melhor
    f3  lam=1, mu=1e-3        max=14   media=11.5
    f4  lam=1, rho=0.5        max=18   media=12.1
    f5  lam=1 (sqrt)          max=19   media=14.0
    f6  lam=1, nu=1e-2        max=14   media=10.8

**Isto e' o achado do turno, e e' negativo sobre a minha propria arquitetura:**
a camada 1 (gerador de estrutura de score) so' tem algo a dizer DEPOIS de a
temperatura estar calibrada. Comparar familias de score em T0 errado e' medir
o ruido de um parametro com outro.

**Regra dura:** ao comparar estruturas de objetivo num anealer, fixar primeiro
T0/T1 por um criterio *independente do resultado que se quer medir* (ex.:
aceitacao inicial ~50%), e so' entao variar a estrutura. Caso contrario a
comparacao e' confundida. Isto tambem explica a L114: aquela grade de T0/T1/p_add
foi medida com orcamento por TEMPO (invalido, L132), e portanto pode ter
escolhido um T0 que so' pareceu bom.

**O que NAO esta' provado:** que nenhuma estrutura de score ajuda. So' esta'
provado que, neste T0, f2 > f1 por +12 e as outras nao. O experimento correto
— calibrar T0 primeiro, depois levantar a familia — nao foi rodado ainda.

## L76. A perturbacao do produto tem teto ARITMETICO -- e o teto e' o proprio produto

Rodei o gerador de perturbacao (L75, validado: recupera 20/20 em n=4) em n=6.
Resultado: **81, delta +0**, em todas as combinacoes de k e seeds.

### Por que era previsivel, e eu nao previ

```
minha fibra: (x, y) com x em F_3^3, y em F_3^3
  fibras = 3^3 = 9
  max por fibra = |Y| = 9
  TETO DA ESTRUTURA = 81
otimo n=6 = 112
112 > 81  => IMPOSSIVEL dentro da estrutura
```

Nenhuma realocacao dentro da estrutura de fibra muda o teto, porque o teto **e'
a estrutura**: `|X| * |Y|`.

Em n=4 funcionou porque o otimo (20) cabe: 4 fibras cheias (16) + 4 unitarias
(4) = 20, e as unitarias ocupam fibras NOVAS, nao dentro das cheias. A
capacidade 3^4 = 81 dividida em 9 fibras de 9 comporta 20 com folga.

Em n=6, 112 > 81: **nao cabe**. A mesma perturbacao nao tem onde por os pontos.

### A assimetria que decide
```
n=4:  otimo 20  <  produto estrutural maximo  (4*4 + folga)  -> ABERTA
n=6:  otimo 112 >  produto 9*9 = 81                          -> FECHADA
```

### Regra (a conta que deve vir ANTES do codigo)
Antes de escrever um gerador de perturbacao, calcular o **teto da estrutura**:

- estrutura de fibra sobre X x Y: teto = `|X| * |Y|`
- se `otimo > teto`: nenhuma perturbacao dentro dela alcanca o alvo. Zero.
- se `otimo <= teto`: ha' espaco, e vale implementar.

No n=6 o teste teria custado 30 segundos de lapis e poupado o ciclo inteiro.

### O que ficou medido nesta linha de cap sets
```
construcao                             n=4        n=6        custo
busca local (decrescimento)            16/20      57/112     960 s
produto de caps otimos                 16/20      81/112     0 s
produto + perturbacao (movendo fibras) 20/20      81/112     9 s + 2.4 s
otimo conhecido                        20         112
```

O produto + perturbacao **acerta o otimo em n=4** (isso e' real e verificado)
mas em n=6 nao sai do produto porque o teto estrutural e' 81.

### Onde a parede realmente esta'
Nao e' "o gerador e' fraco". E' que **produto e perturbacao vivem no mesmo
subespaco de teto 81**. Para passar disso e' preciso uma construcao cuja
estrutura tenha teto >= 112 -- isto e' , caps que NAO sao produto de caps
menores. A construcao eliptica por orbita e' a candidata classica, e a conta
que ela precisa passar primeiro: o que garante tamanho >= 112?

Antes de implementar: calcular o teto da construcao eliptica. Se for < 112,
nao vale escrever o codigo.

## L77. CORRECAO: r_3(6)=112 e' EXATO, nao "melhor conhecido" -- e cap set n<=6 nao tem recorde possivel

Eu escrevi de memoria "112 e' melhor conhecido, limite 112<=r<=114". **Errado.**
Verificado em leapsinbounds.org/constants/cap-set-6/, Delft (TU) e arXiv 1809.05117:

```
n    menor   maior   status
1      2       2     EXATO
2      4       4     EXATO
3      9       9     EXATO
4     20      20     EXATO
5     45      45     EXATO
6    112     112     EXATO
7    236     291     ABERTO (gap 55)
8    496     771     ABERTO (gap 275)
9   1064    2070     ABERTO
10  2240    5619     ABERTO
```

Provas dos dois lados em n=6:
- `>= 112`: Calderbank & Fishburn 1994 (construcao)
- `<= 112`: **Potechin 2008**, *Maximal caps in AG(6,3)* -- mostrou que 113 e 114
  nao existem. Fechou o gap de Bierbrauer-Edel 2002 (que era <=114).

### O que isso invalida no meu proprio trabalho
O `OTIMO = {3:9, 4:20, 5:45, 6:112}` do `records-lab` estava **certo nos
valores** mas a interpretacao que usei ("72,3% do otimo", "gap de 31 pontos")
sugeria que havia espaco para crescer em n=6. **Nao ha'.** 112 e' o maximo.

Meu resultado de n=4 (produto+perturbacao = 20/20) e' solido justamente porque
20 **e'** o maximo. Em n=6 nada pode passar de 112, e 112 exige a construcao
de Hill -- nao um gerador.

### Onde esta' o espaco real, e o que o FunSearch fez
Nature 2023 (FunSearch), tabela de cap sets:

```
        n=3  4   5    6    7    8
melhor   9   20  45   112  236  496
FunSearch 9  20  45   112  236  512
```

FunSearch **empatou** em n=3..7 e **melhorou apenas em n=8** (496 -> 512). Um
caso em seis. Isso e' a calibragem honesta de expectativa: o metodo
gerador+verificador nao e' magico, ele acerta onde ha' espaco estrutural
inexplorado.

### Regra (a mesma da L71/L72, generalizada)
**Antes de escolher um alvo por "gap", verificar se o gap existe.** Um numero
citado de memoria como "melhor conhecido" pode ser um valor exato provado. A
diferenca decide se o projeto tem alvo ou nao.

Consultar a fonte antes de declarar alvo:
- `leapsinbounds.org/constants/<nome>/` da' lower bound, upper bound e a data
  de cada um, com certificados.
- Se `lower == upper`: **fechado**. Nenhum gerador melhora.
- Se `lower < upper`: aberto, e o tamanho do gap diz quanto ha' a ganhar.

### Consequencia para a proxima decisao
`r_3(7) = 236` (nao 236<=r<=291 como eu disse antes de verificar -- o 236 e'
o menor, o 291 o maior; o gap e' real mas o FunSearch nao o fechou).
`r_3(8) = 496` com maximo 771, e o FunSearch subiu para 512. **n=8 e' o unico
ponto onde um gerador ja' melhorou o melhor conhecido.**

Antes de escrever qualquer codigo para n=7/n=8: verificar o teto da construcao
que eu vou usar (L76). Produto de caps em n=8: r3(4)*r3(4) = 20*20 = 400 < 496.
Fechado tambem. Precisa de construcao nao-produto.

## L175. "Calibrar T0 por taxa de aceitacao" e' FALSO aqui — e o regime frio vence

A L134 mandou calibrar T0 por criterio independente do tamanho. Usei taxa de
aceitacao inicial ~50%. **O criterio nao e' satisfazivel neste problema:**

    T0      taxa de aceitacao inicial
    0.3     0.159
    0.5     0.165
    0.8     0.211
    1.2     0.269
    2.0     0.294
    3.0     0.334
    5.0     0.396     <- nem em T0=5 chega a 0.5

O modelo de aceitacao `exp(d/T)` com `d` inteiro em unidades de conflito faz
com que, com T grande, metade dos movimentos seja aceita por serem nao
piorantes (`d >= 0`), e a outra metade tem `|d|` grande demais para qualquer T
razoavel compensar. A taxa assintota em ~0.4 e nao existe T0 que de' 50%.

**E o resultado desmente o proprio criterio:**

    T0=0.3 (taxa 0.159) -> max 83    <- melhor, medido na L133
    T0=5.0 (taxa 0.396) -> max 33    <- "mais calibrado", muito pior

Com T0=5.0, a familia de scores toda colapsou:

    f1 max=33  f2 max=33  f3 max=26  f4 max=23  f5 max=33  f6 max=26

**Nenhuma estrutura de score supera o baseline** (ganho +0 na metrica unica).
Diferenca entre estruturas: 10 pontos. Diferenca entre T0=0.3 e T0=5.0: **50
pontos**.

**Conclusao em tres camadas, todas negativas, todas com custo registrado:**
1. A estrutura de score nao e' o gargalo (L134, L135) — 6 familias, 0 ganho.
2. A temperatura domina qualquer estrutura (L134) — 69 pontos vs 12.
3. O criterio de calibracao de temperatura por aceitacao e' inaplicavel aqui
   (L135), e o regime que ele reprovaria (frio) e' o melhor.

**Onde a parede esta' de verdade:** em n=6 o recozimento com qualquer destas
estruturas satura em 33-83 dependendo de T0, contra otimo 112. A busca e'
o problema, nao o objetivo. Trocar a ESTRUTURA do score nao move; trocar a
TEMPERATURA move 50 pontos e ainda fica longe.

**Custo total deste eixo:** ~7,5 core-hora (L131 3,2 + L133 1,5 + L134 0,05 +
L135 ~1,4 + controle 0,5 + calibracoes). Resultado: **nenhum ganho verificado
sobre o estado da arte local (83 em n=6, contra 112 do otimo provado).**

**Regra:** quando tres parametros (temperatura, estrutura, orcamento) interagem
e a variancia de um excede o efeito dos outros por 5x, nao ha' experimento de
fator unico possivel sem instrumento reprodutivel. A ordem correta e':
(1) instrumento deterministico, (2) medir variancia de mesma-semente,
(3) so' entao variar um fator. Eu fiz na ordem inversa nas L131-L134.

## L139. Quatro formulacoes erradas seguidas para o MESMO problema -- e por que isso e' o sinal certo

Ao atacar C5 (Erdos minimum overlap, upper bound) eu escrevi quatro
verificadores antes de acertar. Todos foram pegos pelo proprio controle
(h_i = 1/2 tem de dar exatamente o bound trivial 1/2):

  1. CICLICA, lag k=0..n-1: sum_k A_k = n^2/4 exato => min A_k <= n/4 =>
     bound >= 1/2 SEMPRE. f=1/2 e' OTIMO. A discreta ciclica e' degenerada --
     prova: sum_k A_k = sum_i h_i (sum_k h_{i+k}) = (sum h)^2 = n^2/4.
     Controle "passou" (dava 1/2) mas o problema estava morto por construcao.
  2. APERIODICA com lag 1..n-1: h=1/2 deu 0.99 em vez de 0.5. Errado.
  3. O = 1 - (2/N)(S_k/D^2): assumia int h = 1 sobre a faixa SOBREPOSTA.
     Falso -- sobre [0,2-t] a massa e' menor. Dava 0.75, 0.875, 0.9375...
     crescendo com N, indo a 1. REFUTADO pelo controle.
  4. O_k = (2/(N D^2)) * sum_i w_i (D - w_{i+k})  (com sinal nos lags).
     h=1/2 -> 0.5000000000 exato para N=2..1024. ACEITO.

**Regra:** um verificador novo precisa de um controle ANALITICO com valor
conhecido a mao (aqui: f=1/2 -> 1/2, provado em uma linha). Sem isso, a
formulacao 1 teria passado -- ela "funcionava", dava o numero certo no caso
trivial, e estava morta por construcao (nenhum degrau podia bater 1/2). O
controle tem de ser sobre a FORMULACAO, nao so sobre o numero final.

## L140. O bound trivial de C5 e' exatamente alcancavel na classe constante

Medido: h_i = 1/2 constante da' bound = 1/2 EXATO para todo N (2..1024), e
nenhum padrao aleatorio o supera em N<=128:
    N= 16: melhor aleatorio 0.4419   | const 0.5000
    N= 32: 0.4512 | 0.5000
    N= 64: 0.4817 | 0.5000
    N=128: 0.4858 | 0.5000

Isto e' o bound de Erdos de 1955 -- e a classe constante o atinge. Logo o
recorde (0.3808) exige estrutura que a classe constante NAO tem, e a busca
aleatoria so' acha ~0.486, ou seja, 27% pior que o estado da arte.

CONSEQUENCIA MEDIDA: para C5, o espaço de busca tem que estar em "perturbacoes
da constante com estrutura de bloco", nao em vetores aleatorios. Busca aleatoria
em N grande PIORA o bound (0.4419 -> 0.4858 de N=16 para N=128), porque acha um
lag particularmente ruim. E' o oposto do esperado, e e' informativo: o max_k O_k
e' dominado por UM lag pivô, e aleatoriedade cria lags ruins.

**Regra:** quando busca aleatoria piora com o tamanho, o objetivo e' maximo de
muitos valores (minimax) e a aleatoriedade esta' controlando um pivo. Antes de
buscar mais, identifique qual lag domina e otimize PARA ele.

## L141. Antes de buscar num problema de otimizacao, verifique se o LIMITE e' de discretizacao

Fato estrutural medido nesta rodada: os recordes de C5 usam N enorme (6848
bins; 9.633.792 celulas no trabalho de Samar). Se o bound melhora apenas por
aumentar N com a mesma classe de funcao, entao o gargalo e' DISCRETIZACAO, e
nenhuma busca esperta em N pequeno chega perto -- por definicao.

Eu nao medi a taxa de convergencia (o correto seria: para uma familia fixa,
plotar bound(N) e ver se tende a 0.38, a 0.486, ou a 0.5). Sem essa medicao eu
NAO SEI se o gap e' de discretizacao ou de classe de funcao, e qualquer
afirmacao minha sobre "nossa busca ficou longe" seria sem fundamento.

**Regra:** em problemas onde o recorde usa N na casa dos milhoes de celulas,
a primeira medicao e' a curva bound(N) para uma familia FIXA. Se ela estabiliza
acima do recorde, o problema nao e' buscarem N pequeno -- e' que a familia nao
expressa o otimo (L135). Se ela desce ate' o recorde, so' falta N, e busca em
N pequeno e' garantidamente inutil.

## L142. Medido: familias PERIODICAS nao convergem para C5 -- o otimo e' nao-periodico

Curva bound(N) para familias de bloco fixas (D=1000, verificador exato):

  familia                    N=16      N=1024     limite
  1,0,1,0                    1.0000    1.0000     1.0
  4 uns / 4 zeros            1.0000    1.0000     1.0
  8 uns / 8 zeros            1.0000    1.0000     1.0
  3/4 e 1/4 alternando       0.5938    0.6245     ~0.625  (SOBE com N)
  constante 1/2              0.5000    0.5000     0.5000

Nenhuma converge para o estado da arte 0.3808. As binarias (0/1) dao 1.0000 --
maximo possivel -- porque um lag igual ao periodo alinha os blocos perfeitamente.

DIAGNOSTICO DEFINITIVO: o minimizador de C5 NAO e' periodico. Periodico implica
um lag k = periodo com sobreposicao total, e o max_k O_k explode. Todo o
trabalho de 2026 (Haugland, AlphaEvolve, TTT, Samar) usa degraus com muitos
NIVEIS e estrutura aperiodica fina.

CONSEQUENCIA PARA NOSSA ARQUITETURA: a classe de funcoes que eu sei escrever
(bloco periodico, constante) converge para 0.5-1.0. O recorde e' 0.3808. O gap
NAO e' de N nem de otimizacao -- e' de CLASSE (L135), medido agora em tres
problemas diferentes: cap sets, Schur, C5.

**Regra:** medir bound(N) para familia fixa e' o teste mais barato e mais
decisivo que existe em problemas de otimizacao com recorde. Custa uma tabela e
mata (ou confirma) a linha inteira. Fazer isso ANTES de escrever busca: nos
tres problemas desta sessao a resposta teria sido a mesma, e eu teria poupado
as buscas.

## L176. C5 (overlap de Erdos): pipeline VERIFICA e OTIMIZA, mas o gargalo e'
## ORCAMENTO — medido com o verificador auditado

O sweet spot que o usuario apontou existe e foi executado. Resultado completo,
com custo.

**VERIFICADOR AUDITADO ANTES DE USAR (passo que decide tudo).**
`verified/overlap_spec.py` conforme a especificacao do release 1.1.0. Dois
sinais suspeitos que investiguei:

  (a) h=1/2 da' bound=exatamente 0.5 para todo N, com erro 0.0e+00 inclusive
      em N=2. Parecia bug. **Nao e':** analiticamente O_k = (2-t)/4 com
      h=1/2, logo O(0)=1/2 exato e todo k>=1 e' menor. O maximo e' sempre lag 0.
      A nota do proprio arquivo ("o discreto superestima") esta' **errada** --
      corrigida aqui.
  (b) O codigo poderia estar devolvendo O(0) sempre. Testado contra forca bruta
      por definicao (soma direta, sem reusar a formula), 8 casos incluindo 6
      aleatorios: **0 divergencias de bound**, e nos aleatorios o argmax cai em
      lag != 0 (k=-1, k=2). Ele varre de verdade.

**PIPELINE (gerador + verificador + orcamento por sweeps, deterministico):**

    N    D   sweeps   melhor bound   sementes              custo
     32   4    5k      0.3984375     0.3984 / 0.4023      ~10 s
     64   8   40k      0.3867188     0.3872 / 0.3877 / 0.3867    68 s
    128   8   40k      0.3872070     0.3872 / 0.3877 / 0.3879   206 s
    256   8   40k      0.3894043     0.3910 / 0.3898 / 0.3894   819 s

    referencias publicadas: Samar 2026 0.3808556283 | AlphaEvolve 2025
    0.380924 | Haugland 2016 0.380927 | baseline verificado h=1/2: 0.500000

**O QUE ISSO PROVA, NOS DOIS SENTIDOS:**

1. **O pipeline funciona.** De 0.500000 (baseline) para **0.386719** com N=64 e
   40k sweeps em 68 s. Recupera 91% do caminho ate o alvo publicado. O
   verificador aceitou toda solucao, e a auditoria independente confirma.
2. **O gargalo e' ORCAMENTO, nao a construcao.** Com sweeps FIXOS (40k), o bound
   PIORA com N (0.3867 -> 0.3872 -> 0.3894). Isso e' exatamente o esperado se a
   dificuldade e' o numero de variaveis (N=6848 nos recordes) versus orcamento
   fixo: o espaco cresce, a fracao amostrada cai. **Nao e' parede de
   representacao** -- e' a razao classica entre dimensao e amostras.
3. **Portanto o ganho de AlphaEvolve (0.380927 -> 0.380924) e' incremental em
   ORCAMENTO**, nao um insight estrutural que eu esteja perdendo. Quarto decimal,
   como o usuario disse.

**PREDICAO FALSIFICAVEL (a proxima medicao, barata):** se orcamento e' o
gargalo, entao N=64 com 400k sweeps (10x) deve descer abaixo de 0.386719, e
N=6848 com orcamento equivalente deve aproximar 0.3809. Se 10x sweeps em N=64
NAO mover o bound, entao o recozimento satura na representacao `w` e a camada 1
(estrutura) volta a ter objeto. **Isso separa as duas hipoteses com uma
medida.**

**Custo deste turno:** ~20 min de CPU, 1,1 core-hora, 0 ganho sobre referencia
publicada (melhor 0.386719 vs 0.380856, gap +0.0059), mas o pipeline e o
diagnostico ficam registrados e o verificador agora tem auditoria.

## L121. Quebra de simetria: funciona, mas o custo e' o das branches erradas

Implementei em `covering_sat_sb.py` a quebra por automorfismo de grupo, que e'
VALIDA (nao heuristica), em duas partes:

  (1) 0^n em C.  Seja c0 qualquer palavra de C. C+t cobre para todo t, logo
      escolha t = -c0.
  (2) Existe w com 1^w 0^(n-w) em C e nenhuma palavra de C\{0} de peso < w.
      Tome a palavra de menor peso de C\{0}; permute coordenadas para por o
      suporte em {1..w}; em cada coordenada aplique a permutacao do alfabeto que
      leva y_i em 1 e mantem 0 em 0 (ambas preservam distancia de Hamming).
      w nao e' conhecido ENTao branqueia-se em w=1..n.

MEDIDO: a quebra reduz instancias. K_3(4,1) M=9 decide em 0.0 s na branch
correta (w=3); K_2(7,1) M=16 em 0.16 s em w=3. Mas o TOTAL e' dominado pelas
branches erradas: K_2(7,1) M=16 levou 77.7 s no conjunto porque w=1 e w=2
morreram antes.

**Regra:** quebra de simetria com parametro desconhecido ganha na branch certa e
perde no somatorio. Antes de usar, ou (a) derivar w de uma construcao conhecida,
ou (b) parar na primeira SAT em vez de exigir UNSAT em todas -- o que e' o caso
quando so' se quer um limite superior.

## L122. K_3(6,1) <= 72: negativo, com baseline verificado e custo medido

Baseline reproduzido e VERIFICADO: 73 palavras cobrem Z_3^6 (729) com raio 1,
enumeracao completa em Python puro. Salvo em `results/football_M73.txt` no
formato de submissao (q:/n:/r: + uma palavra por linha). Este e' o padrao do
recorde de Keri (71 <= K_3(6,1) <= 73).

ATAQUE a M=72 -- LNS (ruin & recreate) com score continuo
`|descobertas|*1000 + sum_{cov<=2}(3-cov)`, kick crescente 1..25:
    15 processos x 1500 s = 6.25 h de CPU
    descobertas por processo: 2 2 2 2 2 2 2 2 2 3 3 3 3 4 5
    melhor: 2 palavras descobertas. NAO fechou.

**O que este negativo diz.** Nao e' orcamento: 15 buscas independentes param no
mesmo valor 2. E' a assinatura de plato da L117 outra vez -- o espaço de M=72
coberturas (se existir) nao esta' conectado ao de 73 por remocoes de bloco.
Compare com M=73, onde 7 de 8 processos fecham em 120 s: a diferenca entre 73 e
72 nao e' 1.4% de folga, e' uma transicao de fase.

**Regra:** antes de atacar uma celula, medir o custo do BASELINE (M = recorde) e
do alvo (M = recorde-1). Se o baseline fecha em 120 s e o alvo nao fecha em 6 h
com 15 reinicios, o metodo local nao serve e o proximo passo e' construcao
algebrica ou quebra de simetria no espaco de BUSCA, nao mais tempo.

Isto satisfaz o experimento falsificavel: hipotese testada, negativo registrado
com custo, e o baseline verificado para quem quiser reproduzir.

## L177. A predicao da L176 se CONFIRMOU: orcamento move o bound (nao ha' parede
## de representacao em N=64) — e agora o gap ao recorde e' 0.0034

A L136 registrou a predicao: "se orcamento e' o gargalo, N=64 com 400k sweeps
(10x) deve descer abaixo de 0.386719". Testado, 3 sementes:

    N=64 D=8   40k sweeps: 0.386718750   (baseline, L136)
    N=64 D=8  400k sweeps: 0.386718750   seed 0   (258 s)
                           0.385253906   seed 1   (225 s)
                           0.384277344   seed 2   (227 s)

**Melhor: 0.384277344.** Ganho -0.00244 com 10x o orcamento. A predicao se
confirmou: o recozimento NAO saturou na representacao `w` — ele continua
descendo com mais sweeps.

**Isso tambem corrige uma leitura que eu ia fazer errado.** A L136 disse
"gargalo e' orcamento" com base em que, a sweeps FIXOS, o bound piora com N.
Essa conclusao estava incompleta: o que piora com N e' o DESEMPENHO POR SWEEP,
nao a existencia de solucao melhor. Com orcamento suficiente, N=64 desce.

**Posicao atual, com numero verificado:**

    baseline h=1/2              0.500000
    N=64, 400k sweeps (14 min)  0.384277   <- nosso
    Haugland 2016               0.380927
    AlphaEvolve 2025            0.380924
    Samar 2026                  0.3808556283
    gap ao melhor publicado     +0.003422

De 0.500000 a 0.384277 e' **95,8% do caminho** ate 0.380856. O que falta e'
0.0034, e a curva diz que custa ordens de magnitude mais sweeps (o ganho por
10x foi 0.0024, e a referencia usa N=6848 com D=10^12 — 100x mais variaveis).

**Regra que este par L136/L137 deixa:** uma predicao falsificavel escrita ANTES
da medicao salvou uma conclusao errada. A L136 teria fechado "parede de
representacao em N=64" com dados de 40k sweeps. A previsao explicita ("10x
deve descer") forcou o teste que a derrubou. **Escrever a predicao antes e' o
que impede o resultado de virar narrativa.**

**Onde a camada 1 (gerador de estrutura) volta a ter objeto:** a curva
ganho-vs-sweeps e' logaritmica e ja' visivelmente saturada entre 40k e 400k
(3x menos ganho por decada). Se 4M sweeps der < 0.001 de ganho, entao o
recozimento em `w` esta' no seu teto e a proxima alavanca e' a REPRESENTACAO
da construcao (ex.: inicializar de uma familia conhecida em vez de h=1/2, ou
parametrizar por degraus), nao mais tempo.

## L178. Candidato C5 materializado e reconferido a partir do JSON sozinho

Artefato: `results/c5_best.json` (1,4 KB). Contem o vetor `w` inteiro, D, N,
lag ativo e o bound exato em Fraction. Reconferido SEM rodar a busca:

    N=64 D=8  len(w)=64  2*sum(w)=512  N*D=512
    reconferido: bound=0.384277343750  lag=-20  ok=True
    declarado no json: 787/2048  lag=-20
    CONSISTENTE -- o JSON sozinho reconstroi o resultado

    gap ao melhor publicado (Samar 2026, 0.3808556283): +0.003421715

Reproducao das 3 sementes nesta execucao (deterministico, L132):

    seed=0  0.386718750000  lag=-9   217 s
    seed=1  0.385253906250  lag=-20  220 s
    seed=2  0.384277343750  lag=-20  219 s   <- melhor

**VALORES IDENTICOS aos da L137** (0.386718750 / 0.385253906 / 0.384277344).
O instrumento e' reprodutivel ao bit — confirmacao independente da correcao da
L132. Uma execucao de 11 minutos reproduz o numero exatamente.

**Nao e' recorde, e o JSON diz isso explicitamente** (campo `nao_e_recorde`).
Isso e' deliberado: um artefato que pode ser lido como recorde sem ser e' pior
que nenhum artefato. Todo numero carrega o gap assinado.

**Nota sobre o lag:** o argmax cai em lag NEGATIVO (-20), nao em zero nem
positivo. O verificador testa 2N-1 lags COM SINAL (documentado), e a
assimetria e' real: O(t) != O(-t) porque O(t) = int h(x)(1-h(x+t)) nao e'
simetrico em h. Foi exatamente este ponto que a auditoria da L136 validou
(argmax em lag != 0 nos casos aleatorios).

## L143. C5 e' o PRIMEIRO gerador da sessao que chega perto do estado da arte

Controle decisivo (reproduzir publicado em n=51), medido e verificado pelo
arbitro exato:

  Haugland 2016 (n=51)   : 0.380926853433
  nossa busca (n=51, 240s): 0.386187252157   -> gap +5.26e-3 (+1.38% relativo)
  inicio (h=1/2)         : 0.500000000000

COMPARACAO COM OS OUTROS TRES PROBLEMAS (gap relativo ao estado da arte):
  cap sets  n=6 : 83/112       = 26% abaixo
  Schur k=5     : 60/160       = 62.5% abaixo
  C5 periodicas : 0.59 vs 0.381 = 55% acima
  C5 recozimento: 0.3862 vs 0.3809 = 1.4% ACIMA  <<< o melhor de todos

E a trajetoria mostra descida CONTINUA ate' o ultimo segundo (0.386194 ->
0.386187), sem platô. Isso nao e' limite de classe: e' CONVERGENCIA.

DIAGNOSTICO DIFERENTE DOS OUTROS TRES: em cap sets e Schur o gerador estava
qualitativamente fora da regiao (L135). Aqui a classe de funcoes (degrau com
muitos niveis, nao-periodico) e' a certa -- e' a mesma dos recordes -- e o que
falta e' orcamento/ajuste do otimizador.

**Regra:** "controle falhou" nao e' veredito unico. Distinga:
  - falha de CLASSE    : o metodo nao pode chegar (periodicas -> 0.59 fixo)
  - falha de CONVERGENCIA: chega perto e continua descendo (aqui)
A assinatura e': gap pequeno + descida monotona sem platô + poucos segundos no
melhor ponto. A segunda se conserta com orcamento; a primeira nao.

## L144. O otimizador precisa saber QUAL lag domina, nao so' o maximo

Medido: o lag dominante mudou durante a busca (final: k=-13). max_k O_k e' um
MINIMAX -- so' um lag governa, e os outros 100 sao irrelevantes ate' empatarem.

Meu recozimento escolhia pares (i,j) ALEATORIOS, aceitando se max_k O_k caiu.
Isso e' gradiente livre de direcao: quase toda proposta nao toca no lag que
governa, entao a taxa de aceitacao efetiva no objetivo e' baixissima (788.458
aceitos de 1.403.429 = 56%, mas a maioria sao movimentos neutros).

**Regra:** em objetivo minimax, derive a proposta do lag ATIVO: identifique
k* = argmax O_k e mova w para reduzir O_{k*} especificamente, checando depois
que nenhum outro lag virou o novo maximo. Proposta aleatoria em minimax e'
quase sempre desperdicio -- e explica por que 1,4 milhao de tentativas deu
apenas 1,4% de ganho relativo.

## L145. O que torna C5 uma linha REALMENTE viavel para nos (e os outros nao)

  verificacao : O(N^2) inteiros exatos, sem float. Nunca falhou.
  certificado : a propria funcao degrau escalada (w_i/D) -- construida.
  unicidade   : inexistente. O valor e' desconhecido num intervalo.
  recorde     : MOVE-SE. 5 mudancas em 2026 (0.380924, 0.380876, 0.380871,
                0.380868, 0.3808556285). Contraste com 236 parado em 1994.
  barreira    : N. Os recordes usam 6848 a 9,6 milhoes de celulas. MAS o
                proprio Haugland fez 0.3809 com n=51 -- 134x menos bins.
                Ou seja: estrutura importa mais que N, e n=51 e' suficiente
                para o estado da arte de 2016.

E' a unica das quatro linhas onde "mais orcamento" tem chance de mover algo,
porque o otimizador esta' a 1.4% do alvo em 240s, nao a 26% ou 62%.

## L146. Bug de indice degenerado: k=0 faz o candidato ser (i,i) -- no-op silencioso

No otimizador minimax dirigido, para kstar>=0 eu gerava candidatos (i, i+kstar).
Com kstar = 0 isso da' (i, i): mover d de w_i para w_i -- NADA. O codigo
"aceitava" o movimento (o delta calculado era negativo e real) mas o vetor w
ficava intocado. Resultado: 24.366 rondas, 180s, bound CRAVADO em 0.500000.

Diagnostico que funcionou: imprimir o movimento aceito. `mov=(2500000000, 27,
27, 25000)` -- i=j=27. Uma linha de print resolveu o que 24 mil rondas nao
resolveram.

k=0 e' degenerado por natureza: O_0 = int h(x)(1-h(x)) independe do arranjo,
entao nao fornece direcao de melhoria. Corrigido: se o lag ativo for 0, ataca o
segundo maior.

**Regra:** em busca com movimento (i,j,delta), SEMPRE registre e inspecione o
primeiro movimento aceito. Se i==j, todo o resto e' no-op e o resultado e'
identico ao inicial -- e ele PARECE convergido (platô) quando na verdade nunca
saiu do lugar. Assinatura: bound nunca sai do valor inicial + milhares de
"aceites".

## L147. Meu otimizador "dirigido" e' PIOR que recozimento aleatorio -- medido

  recozimento aleatorio (overlap_haugland.py) : 0.386187 (n=51, 240s)  gap 1.4%
  minimax dirigido       (overlap_dirigido.py): 0.449005 (n=51, 180s)  gap 17.9%
  (o bug do L146 dava 0.500000 -- imovel)

Eu esperava o contrario e escrevi L144 dizendo que proposta aleatoria em minimax
"e' quase sempre desperdicio". MEDIDO: falso neste problema. O dirigido travou
em 0.449 em t+52s e ficou 130s ocioso -- ele so' desce enquanto o lag ativo e'
o mesmo; quando a paisagem muda de lag dominante, o passo dirigido nao enxerga
mais longe e para.

**Regra:** minimax NAO implica "otimizar o lag ativo e' melhor". O dirigido tem
otimo local em cada troca de lag ativo; o aleatorio atravessa trocas porque
explora sem compromisso. Antes de substituir um metodo por outro "mais
inteligente", MEÇA os dois no mesmo controle. Nesta sessao a intuicao errou
duas vezes (L120: espaco novo != melhor; L147: dirigido != melhor).

## L148. Ranked da sessao: o que cada linha entregou, em gap do estado da arte

  linha        verificador   melhor resultado nosso    gap do estado da arte
  cap sets     100%          83 (n=6, otimo 112)       26%
  Schur        100%          60 (k=5, provado 160)     62.5%
  C5           100%          0.386187 (n=51)           1.4% ACIMA do alvo
  (C5 2026 record 0.3808548994; Haugland 0.380927; nosso 0.3862)

C5 e' a UNICA linha onde o gap e' pequeno o bastante para orcamento importar.
E a unica onde o estado da arte se moveu 5 vezes em 2026, e onde o certificado
e' inteiro exato sem float.

**Regra:** quando comparar linhas, ranqueie por GAP RELATIVO do gerador, nao por
"interessante" ou "quase la". 1.4% e' uma linha viva; 26% e 62.5% sao linhas
onde mais tempo nao compra nada (medido em L120 e L142).

## L78. Zarankiewicz z(n;2): a familia CIRCULANTE tem teto exato 5n, e isso e' 30 abaixo do lower bound em n=33

Primeiro alvo escolhido por criterio objetivo (nao por entusiasmo), usando
`_data/open_targets.yml` do leaps-in-bounds: 1006 alvos, filtrados por
`improve_lower_with == witness` (verificador construtivo barato) + `lower_evidence
== verified` + escala manejavel -> 275 alvos. Nunca tentado no `records-lab`
(ledger: so' `ramsey` e `capset`).

### Por que zarankiewicz
`z(n;t)` = maximo de 1s em matriz n x n sem submatriz t x t de 1s.
Verificador do repo oficial (`scripts/certificates/families/zarankiewicz.py`):
bitmask + `bit_count()`, recursao sobre colunas compartilhadas, **O(t*n^2)**.
Microssegundos, exato, completo. Espaco = 2^(n^2) = 10^327 em n=33.
E' literalmente a assinatura que o usuario pediu.

### Calibracao (feita antes de confiar no instrumento)
- Forca bruta n=2..4: 3, 6, 9 -- bate com A072567.
- Forca bruta n=5 deu **10**. A072567 diz **12**. **MEU TESTE estava errado**,
  nao o verificador: a varredura por `passo` amostrava 2^25 e pulava as boas.
  Busca aleatoria achou 12 em 200k tentativas; `tem_txt` estava correto o tempo
  todo.
- Circulante n=8: **24** em 4/4 seeds. z(8;2)=24 em A072567.
  => **instrumento validado na escala de calibracao** (acerta o otimo).

### O teto que a aritmetica impoe
Matriz circulante `M[i][j] = 1 <=> (j-i) mod n in S`. Um 2x2 de 1s existe sse
S contem um **paralelogramo** `{x, x+u, x+v, x+u+v}` com u,v != 0. Logo
`valor = n * |S|`.

Busca exaustiva em Z_33 (C(33,6) = 1.107.568 subconjuntos testados):
```
|S|=5: existe (ex. {7,23,25,30,31})  -> valor 165
|S|=6: NAO EXISTE nenhum livre de paralelogramo
```
=> **teto exato da familia circulante em n=33 = 5*33 = 165.**

Medido em 4 seeds x 40 s: **165, 165, 165, 165**, todos `PASS` pelo verificador.
A busca nao estava fraca -- estava no teto.

### A conta que decide (L76 aplicada)
```
circulante:            165
lower bound conhecido: 195   (+30)
upper bound:           202
```
A familia circulante e' **estruturalmente incapaz** de alcancar 195. Nao e'
questao de buscar mais. Fechada.

### O que isso vale
- **Instrumento validado** (acerta 24 em n=8, o otimo) -- reutilizavel.
- **Teto exato medido** para circulantes -- ninguem precisa repetir.
- **Alvo real identificado**: z(33;2) >= 195 exige construcao nao-circulante.
  Candidatas: uniao de circulantes deslocadas, produto de blocos, ou a
  construcao de Reiman (que da' z(n;2) ~ n^(3/2), o assintotico certo).

### Regra (nova, e ela e' sobre metodo)
**Para familia parametrizada por um conjunto S, o tamanho do objeto e'
`n*|S|` ou `f(|S|)`. Entao o problema vira "existe S de tamanho k?".** Isso e'
uma pergunta EXAUSTIVA de tamanho C(n,k), que muitas vezes e' viavel -- e a
resposta e' um teto ou um certificado, nunca um "nao achei".
Antes de rodar busca estocastica cara: **perguntar se a familia tem teto
aritmetico, e testa-lo por exaustao barata.** Em n=33, C(33,6)=1,1M custou 60 s.

## L79. Circulante z(n;2) == n * maxSidon(Z_n), e isso reproduz EXATAMENTE os otimos em n = q^2+q+1

Continuacao da L78. A familia circulante nao e' "uma familia entre outras":
ela e' **exatamente** a familia de conjuntos de Sidon em Z_n.

### A equivalencia (verificada, 300 testes por n em n=7,13,31, zero divergencias)
Matriz circulante `M[i][j] = 1 <=> (j-i) in S`. Um 2x2 de 1s existe sse S
contem um paralelogramo `{x, x+u, x+v, x+u+v}`. E:
```
paralelogramo livre  <->  a+b=c+d em S so' quando {a,b}={c,d}
                     <->  S e' conjunto de SIDON (permitindo a+a)
```
Logo `circulante(z) = n * maxSidon(Z_n)`.

### O teste que confirma
```
n = q^2+q+1   maxSidon   n*maxSidon   z(n) oficial   bate?
n=7  (q=2)       3          21            21          SIM
n=13 (q=3)       4          52            52          SIM
n=21 (q=4)       5         105           105          SIM
n=31 (q=5)       6         186       (Reiman = 6*31)
```
**Em n=7, 13, 21 a construcao circulante acerta o otimo exato de A072567.**
E em n=31 reproduz a construcao de Reiman sem saber que era Reiman.

### Onde para de acertar
```
n=8:  circ 24  = z 24   (coincidencia: n=8, maxSidon=3)
n=9:  circ 27  < z 29
n=10: circ 30  < z 34
n=12: circ 36  < z 45
n=24: circ 120 < z 122
n=33: circ 165 < lower 195
```
**Circulante e' otimo exatamente quando n = q^2+q+1** (existe plano projetivo
de ordem q). Fora dessa forma, e' estritamente subotimo -- e a razao e'
estrutural: o plano projetivo tem `q+1` pontos por reta e qualquer par de retas
se cruza em <=1 ponto, que e' a definicao do problema.

### Por que isto vale mais que um numero
1. **Fecha a familia com uma formula, nao com uma busca.** Nao preciso rodar
   nada para saber o teto circulante de qualquer n: e' `n * maxSidon(Z_n)`.
2. **Explica os dois resultados negativos de hoje.** Em n=33, maxSidon=5
   (exaustivo, C(33,6)=1.1M), logo 165 e' teto. O 165 medido nao era busca fraca.
3. **Localiza o alvo real.** Para bater 195 em n=33 e' preciso sair de Sidon --
   e o unico jeito conhecido e' design theory (Reiman estendida), que ja' e' o
   que produz o 195.

### Status epistemico
[CONHECIDO] a equivalencia circulante/Sidon e a ligacao com planos projetivos
sao classicas em design theory e em construcoes de grafos C4-livres.
[MEDIDO, este repositorio] a tabela acima, obtida por exaustao:
`maxSidon(Z_7)=3, Z_13=4, Z_21=5, Z_31=6, Z_33=5`, e a coincidencia com A072567.

### Regra
**Quando uma familia parametrizada reproduz um bound "magico", procurar a
identidade por tras antes de celebrar ou de desistir.** Aqui `n*maxSidon` nao e'
uma heuristica que as vezes funciona: e' a construcao de plano projetivo, e ela
ser otima em `q^2+q+1` e' uma propriedade da geometria, nao do meu codigo.

---

## L80. META: `docs/LICOES.md` tem DUAS series de numeracao sobrepostas -- e nao vou fingir que nao

Estado medido do arquivo: 46 cabecalhos `## L<numero>`, mas o maximo e' L148.
Series presentes:
- **L73..L79** -- serie desta linha de trabalho (cap set -> zarankiewicz)
- **L120..L148** -- serie de outra linha (C5/overlap de Erdos, codigos de
  cobertura, T0/temperatura)

Elas se intercalam por ordem de insercao, nao por numero. A L77 (cap set) aparece
na linha 1406 e a L135 na 1474; a L79 (zarankiewicz) esta' no fim, depois da L148.

### Por que isso importa
Uma licao e' lida em contexto. `L141` ("verifique se o limite e' de
discretizacao") e `L78` ("a familia tem teto exato n*maxSidon") sao a MESMA
regra aplicada a dominios distintos -- e quem ler o arquivo em sequencia numerica
vai achar que a segunda nao existe.

### O que faco, e o que NAO faco
- **Nao renumero nada.** Renumerar 46 licoes quebraria toda referencia existente
  (`docs/PRODUTO-ALGEBRICO.md`, notas do vault, mensagens antigas).
- **Adiciono este cabecalho** para que o proximo leitor saiba que a numeração
  nao e' cronologica.
- **Referencias passam a ser por titulo** quando cruzam as duas series.

### Regra
**Numeracao sequencial em arquivo append-only nao sobrevive a sessoes paralelas.**
Se o arquivo vai crescer por meses, o identificador tem de ser estavel e a
ordem tem de ser explicita (data, ou um indice no topo), nao inferida do numero.

## L123. Prompt mestre ganha a clausula que faltava: medir a folga ANTES

`docs/PROMPT-MESTRE.md` e' a versao executavel de `pesquisa/PRINCIPIOS.md`.
Tres regras entraram marcadas **[medido]** porque saíram de falhas deste repo:

1. Folga primeiro (c). O sweet spot classico tem dois itens -- espaco grande,
   verificacao barata. Falta o terceiro, e e' o que decidiu todos os alvos
   errados: **o recorde esta' longe do teto?** Cap set ja' ocupava >0.9 do teto
   conhecido; Cayley abeliano ficava em 39-61% do publicado. Dois alvos, mesmo
   erro, mesma causa. Clausula: fracao > 0,9 => RECUSAR.

2. Dois produtos com custos diferentes. SAT com testemunha = limite superior;
   UNSAT = prova. Medido nesta bancada: 1,4 s contra 212 s (~150x) na mesma
   celula. Sem dizer qual produto se quer, o orcamento e' chute.

3. Reinicio independente NAO e' metodo independente. Em K_3(6,1) M=72, quinze
   processos pararam todos em 2 descobertas. Isso e' um metodo, testado quinze
   vezes, nao quinze metodos. Para declarar parede e' preciso classe diferente
   (algebrica, quebra de simetria, SAT exato).

Tambem corrigido: mpmath e' 1.3.0 nesta maquina, nao 1.4.1; `python-flint` nao
esta' instalado, entao aritmetica intervalar rigorosa ainda nao esta disponivel.
Documentar versao errada de ferramenta e' o mesmo erro que citar numero sem
certificado -- pequeno, e contamina tudo que vem depois.

---

## L81. Construcao algebrica vence busca local por 24 vs 15 -- e o numero nao e' do mesmo tipo

Fecho do ciclo de zarankiewicz, com o placar medido em n=8 (onde o otimo e'
conhecido: A072567 da' 24).

```
metodo                                  valor   fracao do otimo   custo
construcao circulante (= Sidon em Z_8)    24        100.0%         0.05 s
otimo provado (A072567)                   24        100.0%           --
busca local com reparo (4 seeds)          15         62.5%         20 s
sorteio puro                              --          0/2M         24 s
```

### O que isto mede
Nao e' "a busca local e' ruim". E' que **a busca local e a construcao nao
produzem o mesmo tipo de numero**. A construcao da' 24 porque 24 e' o valor de
uma identidade (`n * maxSidon(Z_n)` com `maxSidon(Z_8)=3`); ela nao "achou",
ela calculou. A busca local deu 15 porque explora uma vizinhanca que nao contem
o otimo a distancia alcancavel em 20 s.

Isso e' a licao do Hamming 1950 vs mutacao cega de 2026, medida outra vez e em
outro dominio: **operador algebrico > busca cega**, e a diferenca aqui e' 60%.

### Por que nao consertei o gerador
Os tres defeitos estao identificados (docstring de `zarankiewicz_busca.py`):
linha gulosa, reparo que remove a coluna errada, movimento lateral inutil.
Consertar daria, talvez, 18-20 em n=8. Mas **24 ja' esta' disponivel de graca
pela formula**, e em n=33 a construcao tambem e' a que manda (165 exato). Um
gerador consertado que continua perdendo da formula nao vale o esforco --
e o custo de mante-lo sem rotulo era o unico problema real, agora resolvido.

### Regra (operacional, para a proxima escolha de alvo)
**Antes de escrever um gerador estocastico, perguntar: existe familia
parametrica cujo tamanho eu saiba CALCULAR?**
- Se sim: implemente a familia. Ela acerta o otimo onde a algebra manda e
  fornece um teto explicito onde nao manda (L78: 165 em n=33).
- Se nao: so' entao a busca tem espaco, e o baseline honesto e' essa busca --
  nunca "o que eu acho que da'".

### Placares acumulados desta linha (todos verificados)
```
cap set  n=4   20/20  otimo    construcao produto+perturbacao, ~11 s   (L75)
cap set  n=6   81/112 provado impossivel por aritmetica (teto 81)      (L76)
cap set  n<=6  --     FECHADO, 112 e' exato (Potechin 2008)            (L77)
zarankiewicz n=8  24/24 otimo  circulante, 0.05 s                      (L77/L79)
zarankiewicz n=31 186  = Reiman exato                                  (L79)
zarankiewicz n=33 165  TETO da familia (Sidon exaustivo); lower 195    (L78)
zarankiewicz n=33 15/24 busca local, 20 s -> ABANDONADA com rotulo     (L81)
```

## L179. CONTROLE REPROVADO (regra 4): meu recozimento NAO reproduz Haugland
## 0.380927 em n=51 — e o diagnostico e' o GERADOR, nao o alvo

A L176/L177/L178 reportaram 0.384277 como progresso. **A skill `pesquisa-
principios` (regra 4: "controle antes de ambicao") obriga a perguntar: o mesmo
metodo reproduz um caso de resposta conhecida?** Testado agora.

**CONTROLE 1 — n=51, orcamento fixo (sweeps, nao relogio):**

    n=51 D= 64  100k sweeps  melhor 0.391888787   (3 seeds)
    n=51 D=256  100k sweeps  melhor 0.392862956
    referencia Haugland 2016            0.3809268534
    gap                                +0.010962

**CONTROLE 2 — o teto do certificado e' D? (regra 11b). NAO E':**

    N=64, 100k sweeps, 2 seeds:
      D= 8  quantum 4.88e-04  melhor 0.384765625
      D=16  quantum 1.22e-04  melhor 0.386474609   <- 4x mais resolucao, PIOR
      D=32  quantum 3.05e-05  melhor 0.410766602   <- 25x mais resolucao, muito pior
      D=64  quantum 7.63e-06  melhor 0.393051147

Aumentar D **piora**. O quantum de D=8 (0.000488) nao estava limitando: o gap
0.003422 era 7 quanta, mas refinar o quantum nao ajuda porque o ESPACO cresce
mais rapido que a resolucao. Isto refuta a hipotese "piso de discretizacao" que
a aritmetica do quantum sugeria -- e' a razao pela qual deducao nao substitui
medicao (regra 14).

**CONTROLE 3 — ha' N especial? (varredura 16..128, D=64, 60k sweeps, 2 seeds):**

    N=16 0.393829 | 24 0.394084 | 32 0.393646 | 40 0.395020 | 48 0.392080
    N=51 0.393612 | 56 0.390608 | 64 0.391014 | 80 0.391284 | 96 0.394501
    N=128 0.391701        minimo em N=56, 0.390607561, gap +0.009681

Curva **plana**, sem minimo pronunciado. `monotono=False` mas a variacao
(0.3906..0.3950) e' ruido de busca, nao estrutura. **Nenhum N chega perto.**
Portanto "n=51" de Haugland nao e' o parametro que meu gerador precisa acertar
para passar -- e nenhum outro N tambem serve. O gerador satura em ~0.39.

**DIAGNOSTICO, por componente (antipadrao da skill: nao confundir "metodo fraco"
com "alvo impossivel"):**

    verificador   CORRETO   auditado contra forca bruta, 8 casos, 0 divergencias (L176)
    espaco        ADEQUADO  contem a solucao (0.38 e' atingivel por alguma h)
    gerador       **INSUFICIENTE**  satura em ~0.39, 6 ordens de grandeza pior que o
                           recorde em precisao, e NAO reproduz o controle conhecido

**CONSEQUENCIA DIRETA E HONESTA:** o 0.384277 da L177/L178 **nao e' progresso
confiavel**. Um metodo que nao reproduz 0.380927 em n=51 nao pode reivindicar
0.384277 em N=64 como descoberta -- e' o mesmo gerador fraco, avaliado num ponto
onde nao ha' referencia. O numero continua sendo um bound VALIDO (verificado),
mas nao e' evidencia de pipeline util. **Rebaixo o status de L177.**

**O que isto custou:** ~50 min de CPU (1,1 core-h), e salvou uma afirmacao falsa
de "95,8% do caminho ate o recorde". O caminho real: o gerador precisa de
estrutura (operadores algebricos fechados, inicializacao por familia conhecida),
nao de mais sweeps nem de mais D -- exatamente o que a skill chama de "gerador
sensivel a estrutura vence mutacao cega por ordem de grandeza".

**PROXIMO TESTE (declarado antes):** inicializar de uma familia estruturada
(ex.: h = degrau + perturbacao, ou h da forma indicadora de intervalo) em vez de
h=1/2 constante, com o MESMO orcamento. Se o controle n=51 nao melhorar de
0.3919 para < 0.385, a familia inicial tambem e' fraca e o problema e' maior que
o modelo de busca.

## L149. O prompt "Arquiteto de Descoberta Verificavel" tem um furo: nao manda calibrar o GERADOR

Adotado o prompt do Fabio (docs/PROMPT-ARQUITETO.md). Ele acerta o essencial
(sweet spot, construcoes nao conclusoes, 3 camadas, experimento falsificavel,
honestidade de magnitude). Mas comparado com o que MEDI nesta sessao, faltam
tres passos, e dois deles sao exatamente os erros que cometi:

  Emenda A (no passo 3): calibre o VERIFICADOR com caso provado a mao, e o
     controle tem de ser sobre a FORMULACAO, nao so o numero. -> L139.
  Emenda B (entre 5 e 6): calibre o GERADOR contra resultado PUBLICADO na mesma
     escala, e meça GAP RELATIVO ao estado da arte. -> L143/L148.
  Emenda C (no passo 4): meça dois metodos no mesmo controle antes de trocar;
     inspecione o primeiro movimento aceito. -> L146/L147.

POR QUE EMENDA B E' A MAIS VALIOSA: o prompt pede "baseline local", e baseline
local pode ser o seu proprio lixo. Reproduzir terceiros na mesma escala separa
"metodo ruim" de "orcamento curto" -- e as duas decisoes sao opostas (fechar a
linha vs gastar mais). Sem essa medicao eu teria continuado em cap sets (26%)
e Schur (62.5%), onde mais tempo nao compra nada.

**Regra:** um prompt de pesquisa sem passo de CALIBRACAO contra referencia
externa e' um gerador de confianca injustificada. Calibrar custa pouco (um
resultado publicado, mesma escala, mesmo orcamento) e decide investimento.

## L180. Familia inicial NAO salva o gerador: todas as 8 convergem para ~0.391

O teste declarado na L179. Mesmo orcamento (100k sweeps, determinístico), n=51,
D=64, 8 pontos de partida estruturalmente diferentes:

    familia       inicial      pos-anneal    gap_ref
    A_const       0.500000000  0.393037684   +0.012111
    B_sq_p4       0.961397059  0.395546109   +0.014619
    B_sq_p6       0.890931373  0.391371783   +0.010445
    B_sq_p12      0.887254902  0.391371783   +0.010445
    C_amp_a16     0.580020680  0.391534544   +0.010608
    C_amp_a28     0.827943091  0.392271752   +0.011345
    D_serra       0.560470282  0.395862056   +0.014935
    E_bloco       0.963196998  0.393573836   +0.012647

    melhor B_sq_p6 0.391371783 (gap +0.010445) | abaixo de 0.385: 0 de 8

**O diagnostico.** Partidas que comecam em 0.50, 0.56, 0.58, 0.83, 0.89 e 0.96
terminam TODAS em 0.391-0.396. A convergencia para o mesmo intervalo a partir de
seis pontos de partida distintos e' assinatura de **atrator da dinamica de busca**,
nao de inicializacao ruim. O recozimento de par tem um teto proprio em ~0.391,
independente de por onde comeca.

**Dois fatos colaterais que valem registro:**
1. **Toda familia estruturada comeca PIOR que o trivial.** Onda quadrada 0.96,
   degrau 0.96, serra 0.56. A h otima de C5 e' quase-plana -- a estrutura
   "concentrada" que eu supus e' o oposto do otimo. O baseline h=1/2 nao era
   ingenuo: era o melhor ponto de partida disponivel entre os testados.
2. A dispersao pos-anneal (0.3914..0.3959) e' maior que o ganho de qualquer
   familia. Nenhuma escolha de partida sobrevive ao atrator.

**Portanto, tres hipoteses testadas e mortas para o mesmo numero:**
    D (resolucao)        L179: D=8..256, aumentar piora
    N (numero de bins)   L179: N=16..128, curva plana
    familia inicial      L180: 8 familias, 0 de 8 abaixo de 0.385

**O que sobra, e e' o que a skill manda fazer:** mudar o ESPACO de busca, nao o
orcamento nem o ponto de partida. O objeto "w inteiro com swap de par" e' mutacao
cega do objeto cru -- exatamente o que a regra 2 da skill diz perder por ordem de
grandeza. A proxima tentativa tem de ser uma **parametrizacao estrutural da
funcao** (ex.: h constante por partes com poucos degraus livres, ou h na forma
de combinacao de indicadores de intervalo), cujo espaco seja ordens de grandeza
menor e cujos graus de liberdade carreguem a condicao do problema.

**Estado honesto do pipeline C5:** verificador correto e auditado; espaco adequado;
**gerador insuficiente, teto proprio ~0.391**. Nao reproduz o controle conhecido
(0.380927) e portanto **nenhum numero deste pipeline e' evidencia de descoberta**.
O 0.384277 da L152/L153 permanece rebaixado pela L179.

**Custo acumulado do eixo C5:** ~1,9 core-hora. Ganho sobre referencia
publicada: **zero**. Valor produzido: verificador auditado, instrumento
deterministico, e tres familias de hipoteses eliminadas com numero.

## L181. METODO NOVO: gerador BAND-LIMITED quebra o atrator de 0.391 -> 0.3843,
## e a PARIDADE dos harmonicos e' o mecanismo (medido, nao suposto)

A L179/L180 mataram tres hipoteses (D, N, familia inicial) e concluiram: mudar o
ESPACO, nao o orcamento. Feito. Resultado com sinal.

**PARTE A -- certificado RIGOROSO e gratuito (nao e' busca, e' prova).**
Para h:[0,2]->[0,1] com int h = 1, e O(tau)=int h(u)(1-h(u+tau))du:

    int_{-2}^{2} O(tau) dtau = (int h)(2 - int h) = 1

(derivacao: troca w=u+tau, a integral interna independe de u e vale 2-int h.)
Como O >= 0 em todo ponto, e o intervalo tem comprimento 4:

    >>> max_tau O(tau) >= 1/4 = 0.25 <<<   TETO INFERIOR RIGOROSO

O recorde 0.380927 = 1.524x esse piso. Verificado numericamente: int_O=102.0
sobre [-2,2] com M=204 bins (compensacao de ponto medio exata) para 4 funcoes
distintas. **Nenhuma busca pode ir abaixo de 0.25, e isto nao depende de D, N
nem de orcamento.**

**PARTE B -- gerador band-limited: a restricao de media deixa de ser checagem.**
h(x) = 1/2 + sum_{j in J} a_j cos(j pi x/2). Como int_0^2 cos(j pi x/2) dx = 0
para TODO j inteiro, a condicao int h = 1 e' AUTOMATICA para qualquer a_j. E' a
regra 13 da skill aplicada: escolher a representacao em que a restricao cara e'
gratuita por construcao. Dimensao = |J| (3 a 12 parametros) contra N=51
coordenadas cruas -- duas ordens de grandeza menos variaveis.

**RESULTADO (grid M=204, multistart + refino por coordenada):**

    J                              max_O        gap_ref
    {1}                          0.458571      +0.077644   <- IMPAR, ruim
    {1,3}                        0.431240      +0.050313   <- IMPARES, ruim
    {1,3,5}                      0.420794      +0.039867   <- IMPARES, ruim
    {4}                          0.444056      +0.063130
    {4,6}                        0.443642      +0.062715
    {4,8,12}                     0.440333      +0.059406
    {2}                          0.392178      +0.011251
    {2,4}                        0.391257      +0.010330
    {2,6}                        0.385894      +0.004967
    {2,4,6}                      0.385289      +0.004362
    {2,6,10}                     0.385304      +0.004377
    {2,4,6,8}                    0.385460      +0.004533
    {2,4,6,8,10,12}              0.384310      +0.003383   <- MELHOR
    {2,4,6,8,10,12,14}           0.385299      +0.004373

    MELHOR 0.384310208 com 12 parametros.
    vs atrator da representacao crua (0.391372): **-0.007062**
    vs recorde publicado (0.3809269):            +0.003383

**VERIFICACAO EM INTEIROS (nao e' o grid que esta' falando):**

    D=  64: bound=0.3842940985  lag=-50  verificado=True
    D= 512: bound=0.3843317593  lag=-21  verificado=True
    D=4096: bound=0.3843101392  lag=-48  verificado=True

Estavel em tres resolucoes (variacao 4e-5). Se fosse artefato de quantizacao, o
valor migraria com D. Nao migra.

**O MECANISMO (e por que nao e' sorte): a PARIDADE do harmonico.**
Tres familias independentes falham pelo mesmo motivo:
    impares {1,3,5}      0.4208
    multiplos de 4 {4,6}  0.4436
    {4,8,12}             0.4403
E as boas sao todas com harmonicos pares NAO-multiplos-de-4: {2}, {2,4,6},
{2,6,10}, {2,4,6,8,10,12}.
Razao: cos(j pi x/2) tem periodo 4/j. j=1 -> periodo 4, a perturbacao mais lenta
possivel, que constroi um lobo largo em torno de tau=0 e ERGUE o pico.
j=2 -> periodo 2; j=4 -> periodo 1. A janela de integracao relevante tem largura
~1, entao para j>=2 a perturbacao oscila dentro da janela e o efeito em O(tau) e'
de cancelamento, nao de reforco. j=4 e multiplo de 4 -> cos(4 pi x/2)=cos(2 pi x)
tem valor 1 nas bordas x=0 e x=2, criando descontinuidade no wrap e pico.
**Portanto o espaco bom e' {j par, j nao divisivel por 4}** -- uma condicao de
paridade/congruencia em frequencia, nao um ajuste de constante.

**Comparacao justa com o espaco cru (mesmo orcamento qualitativo):**

    representacao        parametros   melhor bound   gap_ref
    w inteiro + swap     N=51         0.391372       +0.010445
    degraus (larg+alt)   2S-1          (lento, abortado; ver L180)
    band-limited J       12           0.384310       +0.003383

12 parametros batem 51 coordenadas por 0.0071. A regra 2 da skill se confirmou
com numero: **gerador sensivel a estrutura vence mutacao cega do objeto cru.**

**STATUS HONESTO: ainda NAO reproduz o controle (0.380927).** Gap +0.003383.
Portanto continua sendo, pela L179, um bound VALIDO mas nao evidencia de
descoberta. O que mudou: pela primeira vez ha' um mecanismo (paridade) que
explica o ganho e sugere para onde ir, em vez de so' mais orcamento.

**Proximo passo derivado do mecanismo (nao do palpite):** se a condicao e'
periodo >= 1 e nao-multiplo-de-4, entao testar explicitamente
{j : j par, j % 4 != 0} ate j=30 com refino, e testar tambem o analogo no
discreto: sequencias binarias com espectro concentrado em frequencias pares
nao-multiplas-de-4. Custo estimado: 20 min de CPU.

**Custo deste turno:** ~25 min CPU (0,4 core-h).

## L182. PRIOR ART: meu "metodo exotico" Fourier e' White 2023; a paridade e' teorema
## publicado; e o recorde de 2026 e' 0.3808549, nao 0.380927

Regra 8 da skill: "recuperacao de literatura nao e' descoberta". Busquei antes de
me animar. Tres achados que rebaixam a L181.

**1. O metodo Fourier->programa convexo JA' EXISTE (White 2023, arXiv:2201.05704).**
Abstract verbatim: "We obtain a substantially improved lower bound for the
minimum overlap problem asked by Erdos. Our approach uses elementary Fourier
analysis to translate the problem to a convex optimization program."
E a propriedade estrutural que ele usa: "all even cosine Fourier coefficients of
M(x) are nonpositive". **Meu achado da L181 ("so' harmonicos pares") e' vizinho
disso** -- eu o obtive por varredura; ele o tem como teorema.

**2. O ALVO DA L176-L181 ESTAVA OBSOLETO.** O bracket atual (leapsinbounds /
MathWorld, atualizado 2026-12-03):

    0.38063623  <  mu  <  0.3808549   (Corollary Labs, 2026-12-03)
    lower 0.380580 por N (Umaru 2026, certificado exato de cross-correlacao)

Eu vinha comparando com 0.380927 (Haugland 2016). O brackete e' **36x mais
estreito** que a distancia do meu resultado ao alvo: intervalo 0.000219 contra
meu gap 0.0034. Ou seja: **a questao do C5 esta' quase fechada por certificados,
nao aberta a construcao.** O sweet spot que eu escolhi nao e' o que eu pensei.

**3. O CONTROLE ERA PARAMETRIZADO ERRADO -- e a L179 estava certa em substancia.**
Haugland NAO usa 51 bins uniformes. Usa 51 passos de largura VARIAVEL, com valores
como `f(x)=0.0002938681556273 em [10/51, 12/51]`, `f(x)=f(2-x)` para `1<x<=2`,
e `f=0 em [0, 2/15)`. O progresso dele e' explicitamente por numero de passos:
15 passos -> 0.38153155, 19 -> 0.381112263316104816, 21 -> 0.382002, 51 ->
0.3809268534.
Portanto: meu "n=51" testava o objeto errado (L179 H2 confirmada em substancia;
o controle nunca poderia passar com bins uniformes).

**O QUE SOBRA DE POSITIVO, e e' legitimo:**
- Meu certificado `max_tau O >= 1/4` (L181 parte A) e' CORRETO e independente de
  orcamento. Nao e' novidade (e' o argumento classico de media), mas e' verificacao
  minha e nao contradiz nada.
- Meu numero 0.384310 com 12 parametros band-limited e' um bound VALIDO e
  verificado em D=256/2048/16384 (variacao 5e-6). Esta' a +0.003456 do recorde
  0.3808549.
- A ablatacao da paridade FALHOU em 2 de 8 predicoes (`+um mult4` deu 0.38455 e
  `+um impar` deu 0.38553, ambos "bons" onde previ ruim). Registro a falha.

**VEREDITO HONESTO DO EIXO C5:**
    verificador    correto, auditado (L151)
    gerador        insuficiente: 0.384310 vs 0.3808549 (+0.003456)
    metodo         Fourier->SDP: prior art (White 2023)
    paridade       prior art (White 2023, teorema)
    alvo           obsoleto por 1 rodada (0.380927 vs 0.3808549)
    espaco         quase fechado (bracket 0.000219)
**Nao ha' descoberta neste eixo.** O valor produzido e' o ledger com os numeros
negativos e a auditoria do verificador.

**Custo acumulado:** ~2,6 core-hora.

**A LICAO QUE VALE PARA O PROXIMO ALVO (e e' a regra 11a da skill, que eu pulei):**
antes de escolher alvo, varrer a tabela de referencia e CONTAR OS BURACOS. Eu vi
"0.380927 publicado" e assumi espaco aberto. Um bracket de 0.000219 significa que
os dois lados estao travados por certificados -- nao ha' recorde incremental
disponivel para busca. **A proxima escolha de alvo tem de comecar pela largura do
bracket atual, nao pela existencia de um numero publicado.**

## L183. INCIDENTE: 8 licoes que escrevi hoje colidiram com numeros ja usados --
## a regra L80 ("nunca renumerar") tem uma excecao e ela e' MEDIDA

**O que aconteceu.** Nesta sessao escrevi 8 licoes com titulos `L135`..`L142`.
O arquivo ja tinha `L135`..`L142` de outra linha (C5, T0/temperatura, Schur,
cap sets). Resultado medido: 8 numeros duplicados, e as minhas referencias
cruzadas (`ver L136`, `A L139 mandou`) passaram a apontar para licoes alheias.
O erro nao aparece ao ler -- aparece quando alguem segue a referencia.

**Verificacao que fiz:** `grep -oE "^## L[0-9]+\." | sort | uniq -c | awk '$1>1'`
-> **20+ duplicados**, contra os 15 pre-existentes da L80. Ou seja: **eu criei 8
dos 23**, e a L80 ja documentava o problema sem eu ter lido.

**Correcao aplicada:** renumerei APENAS as minhas 8 (identificadas por titulo
unico, nao por numero) para `L150`..`L157`, e corrigi 7 referencias cruzadas
internas com assert de existencia antes de cada troca. Os 15 duplicados da outra
linha ficaram intactos -- a regra L80 ("nao renumero nada que tenha referencia
externa") vale para eles, nao para o que eu acabei de escrever.

**POR QUE A EXCECAO E' SEGURA E A REGRA GERAL NAO E':**
  - renumerar licao ANTIGA quebra `docs/PRODUTO-ALGEBRICO.md`, notas do vault e
    mensagens -- referencia externa que nao consigo atualizar;
  - renumerar licao MINHA, de minutos atras, sem referencia externa, quebra nada.
    A distincao operacional e': **existe referencia fora deste arquivo?**
  - deixar as minhas como duplicadas era pior que renumerar: duas licoes com o
    mesmo nome e referencias ambiguas sao um arquivo que mente sobre si mesmo.

**A REGRA QUE FALTAVA NA L80 (e que faltava na minha execucao):**
antes de APPEND num ledger numerado, rodar **uma** checagem:
    grep -oE "^## L[0-9]+\." arquivo | sort -n | tail -1
e usar `max+1`. Custou 0 s. Eu nao rodei, 8 vezes seguidas, e o sinthoma so'
apareceu porque fui buscar prior art e tropecei na propria L141 que os outros
tinham escrito. **O ledger numerado e' um alvo de concorrencia: o numero nao e'
seu, e' do arquivo.**

**Custo:** ~15 min de correcao + 1 backup (`/tmp/LICOES.bak`). Nenhum numero foi
alterado -- so' identificadores e referencias.

---

## L82. t=3: a estrutura SE REPETE (maxS(t=3) ~ 1.5-2x maxS(t=2)), mas o casamento exato e' mais raro -- e o teto aritmetico fecha 3 dos 6 alvos

Teste da falsificacao da L79 em zarankiewicz com t=3 (proibido submatriz 3x3).
Os 6 alvos do funil: n=25..30, lower 252..332, upper 265..356.

### O teto aritmetico, ANTES de qualquer busca
`circ = n * |S|`, e o upper bound limita `|S| <= floor(upper/n)`:
```
n    upper   teto |S|   circ max   lower   alcanca por circulante?
25     265      10        250       252    NAO  (impossivel)
26     282      10        260       268    NAO  (impossivel)
27     300      11        297       287    SIM (possivel)
28     318      11        308       308    SIM (possivel, alcancado)
29     336      11        319       318    SIM (possivel)
30     356      11        330       332    NAO  (impossivel)
```
**3 de 6 alvos estao fechados por aritmetica** sem rodar nada. Isto e' a L76
aplicada de novo, e de novo ela economizou o ciclo inteiro.

### O que foi medido, e a previsao que falhou
Previsao registrada antes do teste: "se a estrutura e' a mesma de t=2, entao
|S|=11 deve existir em n=27 e n=29".

```
n=27: melhor |S|=10 (busca local com trocas, 90 s) -> 270 < lower 287
n=29: melhor |S|=10 (idem)                         -> 290 < lower 318
n=28: |S|=11 encontrado                            -> 308 = lower EXATO
```
**A previsao falhou em n=27 e n=29.** Nao concluo "nao existe": concluo que
**busca local nao acha**, que e' diferente. Sem prova de inexistencia, o teto
desses dois permanece aberto.

### A lei em t=3: mesma forma, casamento mais raro
z(n;3) exato por DFS + maxS(t=3) por exaustao:
```
n    z(n;3) exato   maxS(t=3)   circ=|S|*n   veredito
3          7            2            6        perde (z/circ 1.17)
4         13            3           12        perde (1.08)
5         20            4           20        IGUAL
```
E a razao entre as duas familias:
```
n     5   6   7   8   9  10  12  13
t=3/t=2  2.00 2.00 1.33 1.67 1.67 1.67 2.00 1.50
```
`maxS(t=3)` e' consistentemente **1.5x a 2x** `maxS(t=2)`. A estrutura de fundo
(circulante = condicao de soma em Z_n) **sobrevive a t=3**, mas o casamento com
o otimo exato deixa de ser regra e vira excecao (1 caso em 3 testados, contra
6 em 20 em t=2).

### Custo medido, e dois timeouts que sao dado
- `z_exato(n,t=3)` por DFS explode: n=3,4,5 em <0.01 s; **n>=6 estourou 300 s
  duas vezes**, matando o kernel do sandbox e perdendo estado. Nao e' bug do
  codigo -- e' o crescimento de `C(2^n, n)` com poda insuficiente.
- `maxS(n,t=3)` por exaustao: instantaneo ate n=9.
- `z(n;3)` NAO tem sequencia OEIS equivalente a A072567, entao o unico
  calibrador disponivel e' o DFS -- que nao escala.

### Regra (nova)
**Uma lei que vale em t=2 nao se transporta automaticamente para t=3.** Testar
em escala onde o EXATO e' computavel primeiro (n=3..5 aqui), porque a partir de
n=6 o verificador-de-otimo ja' nao fecha no orcamento e qualquer "resultado"
seria busca, nao prova. Quando o calibrador exato nao escala, o alvo nao esta'
no nosso alcance -- nao importa quao barato seja verificar UMA solucao.

## L184. O "LIFT MULTIESCALA" (arquivos nao versionados do repo) e' TAUTOLOGIA --
## provado: f' == f como funcao, e o "ajuste" nao mudou nada em 5 de 5 N

Encontrei `verified/overlap_lift.py` + `results/overlap_lift.json` NAO versionados,
com uma alegacao forte: elevar N -> 2N duplicando celulas PRESERVA o bound
(0.3809270300138039 identico em N=102,204,408,816,1632). Como achado, seria
ótimo: custo LINEAR em vez de quadratico para chegar a N=6848.

**E' VAZIO POR CONSTRUCAO. Prova elementar:**
    f(x) = w_i/D no bin i, bins de largura 2/N.
    Elevacao: w'[2i] = w'[2i+1] = w[i], N' = 2N (bins de largura 2/N' = 1/N).
    O bin 2i de f' cobre (2i/N, (2i+1)/N); o bin 2i+1 cobre ((2i+1)/N, 2(i+1)/N).
    Juntos = (2i/N, 2(i+1)/N) = o bin i de f, com o MESMO valor w[i]/D.
    >>> f' identicamente igual a f  =>  O'(tau) == O(tau)  =>  bound identico. <<<

**Medido (D=2, w binario aleatorio, 4 tamanhos):**
    N= 16  max|f-f'|=0.00e+00   bound 0.750000 -> 0.750000  igual=True
    N= 50  max|f-f'|=0.00e+00   bound 0.640000 -> 0.640000  igual=True
    N= 64  max|f-f'|=0.00e+00   bound 0.593750 -> 0.593750  igual=True
    N=128  max|f-f'|=0.00e+00   bound 0.546875 -> 0.546875  igual=True

**E o proprio registro se auto-refuta:** `apos_ajuste == apos_elevacao`
BIT-A-BIT em N=102,204,408,816,1632 -- 5 de 5. Ou seja, a etapa de "otimizar as
N diferencas" (a parte que testaria multiescala) **nao alterou um unico digito**.
O experimento nao testou a hipotese: ele mediu a mesma funcao cinco vezes.

**POR QUE ISSO E' PERIGOSO:** o padrao -- mesmo valor em 5 escalas diferentes --
PARECE confirmacao de estrutura multiescala (robustez a escala!). E' o tipo de
resultado que vira slide. A assinatura que denuncia: as 5 escalas sao o MESMO
objeto reparametrizado. **Se um "invariante de escala" nao custa nada para
obter, ele provavelmente e' uma reparametrizacao, nao uma lei.**

**O TESTE QUE A HIPOTESE PEDIA (e que nao foi feito):** elevar Haugland e
entao BUSCAR de verdade dentro de N=2N -- em particular permitir que o par
(w'[2i], w'[2i+1]) tenha media DIFERENTE de w[i], que e' o que muda a funcao.
Enquanto o movimento preserva a soma de cada par, f nao muda e nada acontece.
O codigo `ajusta()` de overlap_lift.py faz exatamente isso: preserva a soma de
cada par. **O movimento esta' no espaco nulo da funcao-objetivo.**

**Regra:** antes de chamar de tecnica um movimento no espaco de parametros,
verifique se ele move a FUNCAO, nao so o vetor. Teste: max|f(x)-f'(x)| > 0.
Se for identicamente zero, a "busca" esta' no espaco nulo e todo resultado sera'
seu proprio ponto de partida.

**Custo:** ~20 min (tres bugs de reparo de media antes de simplificar para D=2).
Nenhum arquivo versionado foi alterado; registrei para que ninguem reabre.

---

## L83. A numeracao do LICOES.md esta' pior do que a L80 dizia: 3 series, 15 numeros reutilizados -- e a solucao e' indice, nao renumeracao

Depois da L80 (que documentou 2 series) o arquivo continuou recebendo licoes de
linhas paralelas. Estado medido agora:

```
linhas de cabecalho ..... 76
numeros distintos ....... 61
numeros REUTILIZADOS .... 15   (L116 3x; L117..L123 2x; L126,127,130..134 2x)
faixa ................... L73 - L159
```

`L116` aparece **tres vezes**, em tres linhas diferentes e tres assuntos
diferentes: recozimento com score continuo, extrair gabarito da maquina, e um
"L116b" de custo. `L117` duas vezes: "o controle que reprova o metodo" e "duas
intervencoes estruturais falharam".

### Por que nao renumerei (de novo)
Renumeração quebraria referencias em pelo menos quatro lugares:
`docs/PRODUTO-ALGEBRICO.md`, `docs/CAMADA13-RESULTADO.md`, as notas do vault em
`/home/fabio/QCC/memory/learnings/`, e mensagens ja' enviadas. O custo de
consertar e' alto e o beneficio e' cosmetico.

### O que fiz
`gera_indice_licoes.py` -> `docs/INDICE.md`: indice por **numero de linha**,
com (a) aviso explicito de que o numero nao identifica a licao, (b) lista dos 15
numeros reutilizados, (c) tabela linha/id/titulo, (d) contagem por faixa.
Gerado por script, nao a mao -- entao acompanha o crescimento do arquivo.

Verificado: 76 licoes indexadas, 85 linhas de tabela (76 + 9 de contagem por
faixa), `L116` listado com `*(duplicado)*` nas duas ocorrencias de mesmo numero.

### Dois bugs no proprio gerador (registrados porque foram pegos, nao porque doeram)
1. `re.match(r"^## (L\d+b?)\.")` capturava o prefixo e eu adicionava `"L"` de
   novo -> `LL116`. Corrigido consumindo o `L` no padrao.
2. O mesmo erro sobreviveu em `f"L{k}"` no rodape, porque o `print` foi corrigido
   e o `saida.append` do markdown nao. **O mesmo defeito em dois lugares, um
   consertado e o outro nao** -- e o segundo so' apareceu ao ler o arquivo
   gerado, nao o stdout.

### Regra (esta e' a que vale guardar)
**Ao corrigir um defeito, procurar o mesmo padrao em TODOS os pontos que
produzem aquela saida.** Corrigi o `print` e deixei o `append` do markdown; o
stdout ficou certo e o arquivo ficou errado. Verificar sempre o ARTEFATO final
(o .md gerado), nunca so' a mensagem de console.

E: **numeracao sequencial e' identidade fragil.** Se o registro vai crescer por
meses com sessoes paralelas, o identificador tem de ser derivado do conteudo
(slug do titulo) ou o acesso tem de ser por indice gerado. Numero incremental
em arquivo append-only so' funciona com um escritor unico.

### CORRECAO DA L83 (no mesmo dia, mesmo minuto): 15 reutilizados era o estado PRE-correcao da sessao paralela

A L83 acima mediu 15 numeros reutilizados e escreveu "a solucao e' indice, nao
renumeracao". **Os dois pontos estavam errados como conclusao**, mesmo com os
numeros certos no instante da medicao:

1. A sessao paralela **estava renumerando naquele momento** (`7c1a717`, 13:35)
   as 8 licoes dela por titulo unico. Quando eu medi (13:48) eu vi o estado
   ja' corrigido do lado dela, mas descrevi "3 series, 15 reutilizados" como se
   fosse o regime permanente.
2. Consequencia: "indice em vez de renumeracao" nao e' a solucao. A outra sessao
   mostrou a solucao certa -- **renumerar por titulo unico, so' as proprias** --
   e o indice e' complemento, nao substituto.

Estado medido agora (pos-correcao dela): 77 licoes, 62 numeros distintos, 15
numeros reutilizados **exatamente os mesmos da L80** (L116..L134, herdados de
linhas antigas), nao mais.

### O que isto ensina, e e' a licao de verdade
**Medir um arquivo compartilhado enquanto outra sessao escreve nele produz um
retrato que ja' nasce falso.** Nao e' erro de leitura: e' erro de assumir que
o estado observado e' estavel. O numero estava certo; a conclusao sobre o
regime estava errada.

Regra: **antes de concluir "o problema e' estrutural" a partir de uma medicao,
verificar `git log` do intervalo recente.** Se houve commits nos ultimos
minutos, o que eu medi pode ser um transiente, nao um estado.

## L124. Levantamento denso: 3 denominadores que reorganizam o problema

Mapa completo em `docs/METODOS.md`. O que sobrou depois de atravessar 5
familias de metodo (busca local, programacao matematica exata, LP dual,
SDP/hierarquias, construcoes algebricas):

**D3 -- simetria e' o unico recurso que ajuda os dois lados.** Aut(q,n) age em
codigos (reduz o espaco de busca) e em vetores duais (bloca a matriz do PSD). E'
por isso que aparece tanto em Marosi (seeding) quanto em Gijswijt-Polak
(Lasserre). Nao e' coincidencia de duas literaturas: e' a mesma alavanca.

**D5 -- o gargalo nao e' achar nem provar, e' a interface.** Busca local nunca
prova; SAT prova mas nao acha em espaco grande. Todo tempo perdido neste repo
foi gasto tentando fazer uma coisa fazer as duas (pedir UNSAT quando so' se
precisava de construcao -- L122, e' o exemplo exato: 17,8 s por subespaco
viraram 5 ms depois de separar os papeis).

**D7 -- reduzir e levantar e' o padrao vencedor.** LNS reduz a janela, SAT
reduz por propagacao, simetria reduz por orbita, minha reducao por quociente
reduz por subespaco. Todo metodo que funciona em escala e' uma reducao seguida
de levantamento, nunca busca no espaco cheio.

**D8 -- a lacuna real do campo.** Nenhum dos papers de 2025-2026 tem um gerador
de ESTRUTURA no laco; todos otimizam CONJUNTOS. E' exatamente onde
FunSearch/AlphaEvolve operam e onde um LLM tem trabalho nao trivial. Nao e'
"usar IA para buscar mais rapido" -- e' usar IA para propor a forma.

Corrigido tambem o que eu tinha errado no levantamento anterior: o lado
INFERIOR nao esta' exposto. Gijswijt & Polak (2504.01932v2, revisado jun/2026)
registram novos bounds inferiores em faixa ampla com Lasserre + simetria. O que
ficou exposto e' o lado SUPERIOR (Marosi, ago/2026) -- e a interface.

## L150. int64 estoura em silencio: np.correlate mentiu por 0.62

`np.correlate(w, w, "full")` com w int64 e D=10^12: cada produto e' 10^24,
soma de 51 -> 5e25 >> 9.2e18 (int64). O resultado nao levanta excecao: vira
lixo. O bound saiu 1.000000340 em vez de 0.380926853 -- mentira de 0.62.

Pego porque o verificador oficial (Fraction puro) e o fast (numpy) discordaram.
Corrigido com dtype=object (inteiros Python arbitrarios).

**Regra:** duas implementacoes independentes do mesmo numero, uma delas em
aritmetica arbitraria. Se discordam, a rapida e' suspeita. E: qualquer coisa
com D>=10^9 NAO pode passar por int64.

## L151. Reparo de soma de 1 em 1 trava parecendo otimizacao

A funcao `repara` (ajustar 2*sum(w) == N*D) somava/subtraia 1 por iteracao.
Com D=10^6 e residuo ~10^6, viravam 10^6 voltas de O(N). O processo rodava
minutos e eu li como "busca lenta"; era reparo quadratico.

**Regra:** qualquer laco de ajuste tem de ter custo O(1) por passo com
distribuicao em BLOCO do residuo, e a soma tem de ser VERIFICADA antes de
retornar (retornar None, nao um vetor invalido). Verificador que recebe vetor
invalido devolve bound=None e o erro aparece longe da causa (L152).

## L152. O LIFT DOBRANTE E' PONTO FIXO EXATO -- e isso refuta "mais celulas = melhor"

w' = (w1,w1,w2,w2,...,wN,wN) preserva o bound EXATAMENTE:
  0.380927030014 em n = 51, 102, 204, 408, 816 -- cinco niveis, delta 0.00e+00.
Verificado tambem com o ponto fixo do ponto fixo (4 dobras).

Corolario direto da lei de conservacao: com 2N celulas e soma N*D, O_k(2N)
depende so' da razao k/(N-1). Dobrar N nao cria informacao nova.

CONSEQUENCIA CONTRA A INTUICAO CORRENTE DO CAMPO: o README do Together AI diz
"the finer the step function (more steps), the tighter the bound can
potentially be". Medido: FALSO como mecanismo. Haugland fez 0.3809 com 51
celulas; os recordes usam 9,6 milhoes -- nao por resolucao, e sim porque a
ESTRUTURA das alturas e' outra. O lift nao ganha nada.

**Regra:** antes de "aumentar resolucao", teste o lift dobrando na construcao
que ja' tem. Se for ponto fixo, resolucao nao e' a alavanca e o orcamento tem
de ir para estrutura.

## L153. Passo de gradiente com escala dupla vira ~1e9 e trava o reparo

`eta = D*0.02`, depois `w -= eta*(D*0.05)*g/|g|` -> passo ~10^9 em D=10^6.
w vira lixo em 1 passo, todos os componentes clipam em 0 ou D, e
`repara_float` nao consegue projetar (nenhum indice livre) -> laco de 40
iteracoes sem sair, por chamada.

**Regra:** normalize o passo em unidades de D UMA vez; nunca multiplique duas
escalas que ambas contenham D. E: se o reparo nao converge em poucas
iteracoes, o problema esta' no passo, nao no reparo.

## L154. Smooth-max LSE como "tecnica exotica": NAO MOVE. E e' prior art.

Implementado LSE com gradiente exato (validado contra diferenca finita,
erro 8e-7), sobre Haugland elevado a n=102. Resultado: 0.380927030014 ->
0.380927030014 em 240s / 406.218 passos. Nao moveu NADA.

E o levantamento denso revelou: LSE sobre incrementos EXATOS + L-BFGS-B e'
o metodo do recorde publicado (BalAlperen, N=9.633.792, tau -> 1e-18), com a
formulacao `min_tau tau log sum_k e^{(g_k + Delta_k(delta))/tau}`.

**Regra (L117 aplicada a mim):** antes de chamar algo de "tecnica nova
exotica", buscar. Eu tinha acabado de redescobrir o estado da arte e sem a
parte que importa (exato/aproximado, D2 do compendio). Registro como
rebaixado, nao como contribuicao.

## L155. TEOREMA: sum_k O_k = N/2 exato -- e o maximo trivial de Erdos sai de graca

  sum_{k=-(N-1)}^{N-1} O_k = N/2   (exato, qualquer h admissivel)

Verificado: N=4, 8, 16, 51 e no certificado de Haugland -> 25.5 = N/2 EXATO.

Prova em duas linhas: O_k = (2/(N D^2)) sum_i w_i (D - w_{i+k}) sobre pares
validos. Somando em k e usando sum_k A_k = (sum w)^2 (tambem exato, verificado
com 650.249.999.999.898.000.000.000.004 == esse numero nos dois lados), sobra
sum_k O_k = N/2.

CONSEQUENCIA 1: max_k O_k >= (media) = N/(2(2N-1)) -> 1/4. O limite trivial
de Erdos (0.25), derivado numa linha. Nao e' novo, mas e' nosso caminho ate' ele.

CONSEQUENCIA 2: a funcao objetivo e' WATER-FILLING. Reduzir um lag OBRIGA a
aumentar outros; o total e' fixo. O otimo nao tem pico: achata.

## L156. O OTIMO TEM PLATO DE ~1/3 DOS LAGS -- medido em dois certificados

  Haugland n=51  : 38/101 lags (37.6%) dentro de 1e-4 do maximo
  Lean n=9408    : 3448/9408 (36.7%) em 1e-4; 3102 (33.0%) em 1e-6;
                   2970 (31.6%) em 1e-8; 1704 (18.1%) em 1e-10; 2 em 1e-12

Conferi que NAO e' ruido de quantizacao: em Haugland a contagem em <1e-8 cresce
com D (1 em D=1e4, 1 em 1e6, 38 em 1e9, 38 em 1e12, 38 em 1e15) e SATURA.
Resolucao de 1e-4 a 1e-10 e' estrutura real.

E em Haugland o plato cobre k=2..21 CONTINUOS (19 lags na mesma quinta casa).

**Isto mata todo metodo que persegue argmax.** Perseguir O argmax de um objetivo
onde 1/3 dos lags estao empatados nao fornece direcao. Foi por isso que meu
overlap_dirigido.py mediu PIOR que recozimento aleatorio (L147).

## L157. o "active-set escape" publicado diz: MUDE O CONJUNTO ATIVO, nao os valores

Cumes 2026 (alphaXiv 2611, "A New Upper Bound for the First Autocorrelation
Inequality and 306 Circle-Packing Records via Active-Set Escape"): na entrada
de C1 dele, 24.397 de 262.144 breakpoints estavam dentro da margem do maximo.
O metodo dele MUDA quais constraints estao tight e re-resolve. Resultado: 1
breakpoint ativo. E o mesmo autor reporta 306 recordes de circle packing com a
mesma ideia (mover o arranjo de contatos, re-resolver).

RetroIndex (EinsteinArena, 2o lugar) diz o mesmo sobre C5: "both sit in tight
local optima, so the next step is a new basin, not more polish" -- trust-region
LP e Augmented Lagrangian ganharam 2e-9 contra os 2.4e-7 que um recorde exige.

**Regra:** quando 1/3 das constraints estao ativas, o ganho nao esta' em
otimizar dentro do conjunto ativo. Esta' em EXPULSAR um membro dele.

## L158. Nossa transferencia escalonada + LSE: 49.664 tentativas, ZERO aceites

P-STAG (plateau-aware staggered transfer, lacunas exatas em inteiros, LSE so'
na avaliacao, confirmacao pelo verificador racional exato):
  baseline 0.380927030014 (Haugland dobrado, n=102, ativo 72/203)
  final    0.380927030014
  tentativas 49.664, aceitos 0.

Nao era bug (controle de delta_T incremental passou, L159). Medido o porque:
  dLSE < 0 em 0.0% dos movimentos; min dLSE = +4.68e7
  menor aumento de maximo: +46.844.899 (unidades de T)
Ou seja: TODA transferencia escalonada piora. O Haugland dobrado e' otimo local
ESTRITO daquela vizinhanca.

**Regra:** "0 aceites" tem dois diagnosticos opostos -- codigo imovel (L146) ou
otimo local real. Distinguir medindo o sinal da variacao: se TODAS as variacoes
tem o mesmo sinal, e' estrutura; se ha variacoes negativas nao aceitas, e' bug.

## L159. M emprestado na LSE estoura exp(); M tem de ser calculado DENTRO

A funcao recebia M (o maximo) de fora. Quando o dict passado tinha maximo maior
que M, z = (M-v)/tau ficava POSITIVO e exp estourava (OverflowError).
Corrigido: M = max(T.values()) dentro da funcao, e clamp z<=0.

**Regra:** funcoes de normalizacao numerica calculam a propria referencia.
Nunca aceitar a referencia do chamador -- ela e' a parte que muda.

## L160. PROVA: sum_k grad T_k = 0 -- a relaxacao linear NUNCA preve descida

Medido no Haugland n=51: sum_k grad T_k = [0,0,...,0] EXATO (51 zeros).

Prova: sum_k T_k e' constante (L155), logo sua derivada e' zero:
  sum_k grad T_k = 0.
Somando as restricoes do LP (grad T_k . d <= -theta para todo k):
  (sum_k grad T_k) . d <= -theta*(2N-1)  =>  0 <= -theta*(2N-1)  =>  theta <= 0.
Portanto theta = 0 e' o MAXIMO POSSIVEL de qualquer LP que peca descida
simultanea. O LP so' pode REDISTRIBUIR, nunca baixar tudo.

Confirmado numericamente: LP-ESCAPE devolveu theta = -0 em 17 iteracoes / 1s.

CONSEQUENCIA: a relaxacao linear de primeira ordem e' ESTRUTURALMENTE incapaz de
certificar melhoria. Quem melhora tem de mudar o CONJUNTO de alturas de forma
nao-incremental (L157), porque qualquer direcao infinitesimal conserva a soma.

**Regra:** antes de construir um solver para um problema, calcule o gradiente da
INVARIANTE. Se sum das restricoes anula o gradiente, nenhum LP/SQP de primeira
ordem pode provar descida -- e voce vai gastar dias descobrindo isso.

## L162. A hipotese do "bulk" (campo iid com 2o momento fixo) esta' FALSIFICADA -- e o porque e' estrutural

HIPOTESE que eu levantei: como O_0 = 1 - 2E[h^2], e o alvo 0.3808549 exige
E[h^2] = 0.3095725503, talvez o recorde fosse o "valor de bulk" de um campo
iid com esse segundo momento, e max_k O_k = bulk + c*sqrt(log N/N) -> 0.

TESTE (D=1000, Beta(1.5,1.5), N = 51..3201, verificado pelo arbitro exato):

    N      E[h^2]     O_0      max_k O
     51    0.30906   0.381885   0.5105
    101    0.30842   0.383161   0.5242
    201    0.31024   0.379510   0.5122
    401    0.31011   0.379785   0.5080
    801    0.31092   0.378155   0.5041
   1601    0.31256   0.374886   0.5041
   3201    0.31217   0.375661   0.5041

O_0 ACERTOU a previsao (0.375-0.382, como calculado de E[h^2]). Mas max_k O
ficou em ~0.50 e NAO desceu. (b-0.375)*sqrt(N) CRESCE linearmente (0.94, 1.37,
1.88, 2.64, 3.67, 5.14, 7.27), ou seja b -> 0.5, nao 0.375.

MECANISMO (derivado e medido): O_k = (2/N)M_k - 2(1-k/N)C_k.
  - k=0 : C_0 = E[h^2] -> O_0 ajustavel pela DISTRIBUICAO. Por isso O_0 acertou.
  - k!=0: para iid, C_k = E[h_i h_{i+k}] = E[h]^2 = 1/4 EXATO (medido: 0.2450,
          0.2499, 0.2506, 0.3134 so' em k=0). Logo
              O_k -> (1 - k/N)(1 - 2*(1/4)) = (1 - k/N)/2 -> 0.5
          e isso independe de qualquer ajuste da distribuicao.

**Regra:** uma so' constraint (k=0) depende do segundo momento; todas as outras
dependem da AUTOCORRELACAO entre celulas distintas, que iid fixa em 1/4. Nenhuma
escolha de distribuicao move os k!=0. Por isso amostragem iid tem PISO ~0.5 e
o recorde (0.3809) tem de vir de CORRELACAO NEGATIVA entre celulas vizinhas --
exatamente o que a transferencia escalonada cria, e exatamente o que a lei de
conservacao (L155) obriga a pagar em outro lag.

CONSEQUENCIA PARA A ARQUITETURA: o gerador nao deve amostrar DISTRIBUICOES.
Deve amostrar FUNCOES DE AUTOCORRELACAO. E o espaco de busca e' de arranjo
(L158: mesma multiset de Haugland permutada deu 0.48 a 0.62), nao de valores.

## L163. O prior art do "Remez/equioscillation em C5" existe, concluiu "FROZEN", e a conclusao estava ERRADA

Fonte: jmsung/einstein, wiki `problems/_inventory.md`, `concepts/equioscillation.md`,
`techniques/remez-equioscillation-diagnostic.md`.

O que eles fizeram: trataram C5 como problema de aproximacao minimax de Chebyshev
e aplicaram o diagnostico de Remez (contar shifts ativos; zero swaps certificaria
equiosciliacao otima). Conclusao publicada:
  "P1 Erdos: zero exchanges at 437 active shifts -> minimax local-optimal at SOTA"
  "Permanently closed -- 111+ experiments, three-way optimality proof
   (LBFGS zero gradient, CMA-ES sigma collapse to 1e-15, Remez zero iterations)"
  Score deles: 0.380870 (#2, "frozen")

FATO QUE REFUTA: 0.380870 foi SUPERADO por 0.380855628 (BalAlperen, N=9.633.792).
Logo "frozen" e "three-way proof de otimalidade" eram otimalidade de VIZINHANCA.

DIAGNOSTICO DE POR QUE O METODO NAO PODE FECHAR O PROBLEMA (medido por nos):
  (a) O Remez classico exige ALTERNANCIA DE SINAL do erro em K+2 pontos
      (equioscillation theorem, Chebyshev). C5 tem lags O_k >= 0 SEMPRE --
      nao existe alternancia +-. E' minimax DE UM LADO SO'. O teorema nao se
      aplica literalmente; o que eles chamam de "equioscillation" e' platô KKT
      one-sided, condicao NECESSARIA mas nao certificado global.
  (b) "Zero swaps" e' TAUTOLOGICO em C5. Pelo L160, sum_k grad T_k = 0, logo
      NENHUMA troca de 1a ordem pode melhorar. Dar zero swaps nao distingue
      otimo de bacia; qualquer ponto estacionario dara zero swaps.
  (c) E a propria wiki deles registra a ressalva (lesson #51): "equioscillation
      at n=400 may be the DISCRETIZATION bound, not the continuous bound".
      Eles sabiam; mesmo assim fecharam o problema.
  (d) No Haugland n=51, os 38 ativos sao [-21..-2] U [2..21]: SIMETRICOS em +-k,
      com BURACO em k=0 e +-1 e nos extremos (+-19, +-22). Nao e' uma referencia
      de Remez (que seria alternada); e' o conjunto de lags onde a correlacao
      negativa ja' foi paga.

**Regra:** "gradiente zero" + "metodo 2 estagnou" + "metodo 3 nao troca pontos"
sao TRES testes de otimalidade LOCAL. Repetir isso nao produz certificado global.
Antes de declarar frozen, o teste que vale e': um metodo de BACIA DIFERENTE
mudou o valor? No caso deles, sim -- e por isso o frozen caiu.

## L164. O ponto fixo do lift + a conservacao explicam por que 0.3809 com 51 celulas e 0.380856 com 9.6 milhoes

Juntando L152 (lift e' ponto fixo exato) e L155 (sum O_k = N/2):

  com 2N celulas e mesma massa, O_k(2N) depende so' de k/(N-1). Dobrar N nao
  cria informacao; o conjunto ativo so' fica mais DENSO na mesma curva.

Portanto a diferenca Haugland (51) -> recorde (9.6M) NAO e' resolucao: e' que as
alturas sao outras. E como O_0 depende do 2o momento e os k!=0 dependem de
C_k (L162), a unica alavanca real e' a AUTOCORRELACAO entre celulas distintas.

Logo: um gerador util tem de amostrar FUNCOES DE AUTOCORRELACAO com C_k < 1/4
para k pequeno (correlacao negativa local), pagando o custo em outros lags por
conservacao. Amostrar distribuicoes tem piso 0.5 (L162); amostrar alturas sem
controlar C_k converge para platô subotimo (o caso "frozen" deles, 0.380870).

## L165. PRIMEIRA familia NOSSA que quebra o piso 0.5 -- variancia x suavidade

Antes desta rodada, tudo que eu tinha tentado dava >= 0.5 (constante 0.5 exato,
iid ~0.50, periodicas 1.0) ou era prior art. A varredura de dois parametros
(a = amplitude, L = comprimento de correlacao) MOVEU o bound:

  a=0.10  O_0=0.4950  bound=0.4950
  a=0.20  O_0=0.4800  bound=0.4811
  a=0.225 O_0=0.4747  bound=0.4809  <- MELHOR
  a=0.300 O_0=0.4550  bound=0.4880
  a=0.425 O_0=0.4097  bound=0.5098

Meta-alcancada pela primeira vez: 0.5 -> 0.4809 (N=401, D=1e6, verificacao
racional exata). Continua longe do recorde (0.380855628): gap +0.100.

**Regra:** quando o piso e' o caso SEM estrutura (iid/constante), o primeiro
ganho vem de introduzir estrutura com um grau de liberdade. Medir a familia de
2 parametros e' barato e diz imediatamente se o eixo e' o certo.

## L166. A decomposicao em DOIS ramos (O_0 vs plato) esta' ERRADA -- os lags intermediarios mandam

Eu previ: bound = max(ramo variância = 1-2E[h^2], ramo plato = 1/2 - C_k/2), e
o otimo no joelho onde empatam. MEDIDO (N=401, L=5): em a=0.425,
  O_0 = 0.4097,  ramo plato (C_1) = 0.3524,  e bound = 0.5098.
O bound EXCEDE os dois ramos em 0.10. A decomposicao ignora k intermediarios.

Perfil medido (a=0.425, O_k para k=0..12):
  0.4097 0.4093 0.4105 0.4130 0.4167 0.4213 0.4266 0.4323 0.4382 0.4440 ...
O maximo MIGRA para fora conforme a cresce: k* = 0 (a=0.1), 14 (a=0.2),
19 (a=0.225), 27 (a=0.3), 30 (a=0.425). O_0 desce, o perfil SOBE.

E' o MESMO padrao de Haugland (ativo em k=2..21, buraco em k=0,+-1).

**Regra:** em objetivo que e' max sobre muitos lags, "os dois termos extremos"
quase nunca sao os que mandam. Medir o argmax em funcao do parametro antes de
escrever qualquer decomposicao em ramos.

## L167. A DERIVACAO DO ALVO DE CORRELACAO DA UM ALVO IMPOSSIVEL (e isso e' o resultado)

Pedindo perfil PLANO O_k = m para todo k, de O_k = (1-k/N)(1-2C_k):
    C*_k = (1 - m/(1 - k/N)) / 2
Para m = 0.3808556 isso da C*_k ~ 0.3096 em k pequeno, decaindo para 0 perto de
k/N -> 1-m. Quase CONSTANTE nos k que importam.

IMPOSSIBILIDADE (Cauchy-Schwarz): C_k <= C_0 = E[h^2] sempre, com igualdade so'
se h_i e h_{i+k} proporcionais (isto e', h constante). Perfil plano exigiria
C_k = C_0 = 0.3096 em k>0, o que forca h constante -- e h constante tem
E[h^2] = 1/4, nao 0.3096. Contradicao.

Logo: **o otimo NAO tem perfil plano de O_k.** A distribuicao de O_k do otimo tem
necessariamente FORMA (cai com k), e o maximo nao pode ser achado no centro.

**Regra:** derivar o alvo que "zeraria" o objetivo e' util mesmo quando ele e'
inatingivel -- a IMPOSSIBILIDADE diz qual restricao morde (aqui, Cauchy-Schwarz
amarrando C_k a C_0). E' mais informativo que mais uma busca cega.

## L185. PREDICAO FALSIFICADA: minimizar sum_k O_k^2 e' PIOR que max_k O_k.
## A lei de conservacao NAO e' alavanca -- e o motivo e' medivel

Eu derivei de L155/L160: se sum_k O_k = N/2 e' fixo e sum_k grad T_k = 0, entao
baixar o maximo deveria equivaler a ESPALHAR a massa, logo o objetivo suave
      F(w) = sum_{k} O_k^2
(que tem gradiente nao-nulo, ao contrario do max) deveria atingir pico menor.
Predicao escrita ANTES: com mesmo espaco, orcamento e sementes, 'l2' bate 'max'.

MEDIDO (n=51, D=1000, 60k sweeps, 3 sementes cada):

    objetivo   semente   max_O        sum_O     gap2016
    max         0        0.392656      25.5000   +0.011729
    max         1        0.392370      25.5000   +0.011443
    max         2        0.416330      25.5000   +0.035404
    l2          0        0.413238      25.5000   +0.032311
    l2          1        0.412941      25.5000   +0.032014
    l2          2        0.414477      25.5000   +0.033550

    melhor max = 0.392370 | melhor l2 = 0.412941 | diferenca +0.020570

**PREDICAO FALSIFICADA.** E o padrao e' informativo: o 'l2' e' muito mais
ESTAVEL (0.4129, 0.4129, 0.4145 -- amplitude 0.0015) e o 'max' e' instavel
(0.3924, 0.3927, 0.4163 -- amplitude 0.0239, 16x maior). O l2 encontrou um
ponto CONSISTENTEMENTE pior.

**POR QUE (mecanismo, agora com o dado na mao):** minimizar o segundo momento
espalha a massa por TODOS os 101 lags -- inclusive os que ja' estavam baixos --
e o preco e' que a distribuicao fica mais uniforme, com o pico em ~0.413. O max
direto aceita um perfil MUITO desigual (pico alto num lag, quase zero em outros)
porque so' um lag precisa ser baixado por vez. **A conservacao da a soma, nao a
forma: espalhar e' um objetivo diferente de achatar, e neste problema eles sao
ANTAGONICOS.**

Haugland confirma: ativos em k=2..21 com BURACO em k=0 e +-1 (L163). O otimo tem
perfil deliberadamente DESIGUAL, nao plano -- e L167 ja' tinha derivado que o
perfil plano e' impossivel por Cauchy-Schwarz.

**Correcao formal do meu raciocinio:** Cauchy-Schwarz da max >= ||O||_2/sqrt(M),
que e' um PISO valido. Mas minimizar ||O||_2 nao minimiza max: a desigualdade
nao e' apertada, e o trade-off real e' que ||O||_2 baixo exige O uniforme, cujo
maximo e' a propria media, ~0.25..0.41. O 'max' pode explorar assimetria que o
'l2' penaliza. **Piso e objetivo sao coisas diferentes.**

**Regra:** de uma lei de conservacao NAO se segue que espalhar reduz o pico.
Um bound (max >= f(||O||)) so' ajuda se for APERTADO, e testar isso e' uma
corrida, nao uma deducao. Antes de trocar max por soma-de-quadrados em qualquer
problema minimax, meça os dois -- custou 30 s e derrubou a hipotese.

**O que NAO foi falsificado:** sum_k O_k = N/2 (verificado de novo: sum_O =
25.5000 exato em todas as 9 linhas, inclusive nos w do l2). A lei vale; ela so'
nao e' alavanca de otimizacao.

**Custo:** ~1,5 min de CPU. Arquivo: `verified/overlap_l2.py` (versionado).

## L186. DEGRAUS de largura variavel: 0.385986, perdem do band-limited por
## +0.0017 -- e as alturas medidos REFUTAM a intuicao que eu tinha

A lacuna de L180 (o `c5_espaco.py` morreu antes de medir) finalmente fechada,
com aritmetica inteira vetorizada e orcamento por SWEEPS (deterministico).

n=51, D=1000, 80k sweeps, 3 sementes por S:

    S   params   melhor      mediana     vs band-limited(0.384310)
    4      7   0.396501   0.396596      +0.012191
    6     11   0.394035   0.396770      +0.009725
    8     15   0.393842   0.395693      +0.009532
   12     23   0.390190   0.393098      +0.005880
   16     31   0.385986   0.388910      +0.001676   <- melhor
   24     47   0.388437   0.388669      +0.004126
   32     63   0.386508   0.390564      +0.002198

**VEREDITO: degraus NAO batem band-limited (+0.001676).** A curva e' nao-monotona
em S (melhor em 16, pior em 24, melhora de novo em 32) -- isso e' assinatura de
ruido de orcamento, nao de um S estrutural. Com 31 parametros os degraus chegam
a 0.3860; com 12 parametros o band-limited faz 0.3843. **Parametro nao e' o
gargalo dos degraus; a forma e'.**

MAS O ACHADO ESTA' NAS ALTURAS, e ele contradiz o que eu esperava. O melhor w:

    larguras = [7, 9, 1, 5, 4, 2, 1, 3, 1, 2, 3, 3, 1, 4, 1, 4]   (sum=51)
    alturas/D = [0.190, 0.449, 0.633, 0.787, 0.840, 0.935, 0.498, 0.702,
                 0.750, 0.803, 0.447, 0.483, 0.333, 0.331, 0.156, 0.192]

O perfil de alturas e' quase uma RAMPA que sobe ate' 0.935 no meio (posicao 6) e
desce -- assimetrico, com um bloco de 9 celulas em 0.449 e blocos de 1 celula.
**Nao e' a "estrutura concentrada" que testei em L180 (que deu 0.96) nem a quase-
plana que o band-limited acha.** E' um objeto de ALTURA ALTA E LARGA em alguns
lugares, com transicoes finas.

**Por que isso importa para a L164:** L162/L164 dizem que a alavanca e' a
AUTOCORRELACAO C_k e que iid tem piso 0.5. Aqui esta' a forma concreta do que
"C_k < 1/4 local" significa: rampa assimetrica com bloco largo no meio. O gerador
de L164 ("amostrar funcoes de autocorrelacao") tem agora um membro explicito da
familia a copiar -- e nao e' nenhuma das 8 que testei em L180.

**O que fecha e o que nao fecha:**
  FECHA: degraus de largura variavel nao valem mais que band-limited por si so'.
         Com 31 parametros perdem de 12. Custo: 6,5 min CPU.
  NAO FECHA: a familia de alturas. A rampa assimetrica e' mais um dado de que o
         otimo vive em perfil nao-trivial (L167: perfil plano e' impossivel;
         L168: perfil espalhado e' pior).

**Regra:** "mais parametros nao bate menos parametros" significa que a
REPRESENTACAO, nao o orcamento, e' o limite. E quando duas representacoes com
contagens de parametros muito diferentes (12 vs 31) empatam por perto, a que
venceu ganhou por FORMA, nao por liberdade -- entao copie a forma, nao o numero.

**Custo desta rodada:** ~7 min CPU (0,12 core-h). Arquivo:
`verified/overlap_degraus.py` (versionado).

## L125. Familia semi-linear fechada: K_3(6,1) = 81 na classe, PROVADO por k

`semilinear_exact.py` decide o minimo EXATO no quociente para um subespaco dado
(SAT em t, UNSAT em t-1). Como |C| = |A| q^k, isso da' o minimo exato da
familia para aquela dimensao -- nao limite de busca, valor provado.

Medido em q=3, n=6, R=1 (tabela 71..73):

    k=1  |Q|=243  min|A|=27  ->  |C|=81
    k=2  |Q|= 81  min|A|= 9  ->  |C|=81   provado em 1.0 s
    k=3  |Q|= 27  min|A|= 3  ->  |C|=81   provado
    k=4  |Q|=  9  min|A|= 1  ->  |C|=81   provado

**81 = 3^4 para todo k.** O minimo e' constante na dimensao do subespaco, o que
significa: |A| = q^(n-k) / (R+1) exatamente, e o produto da' q^(n-1)/... -> 81.
E' o tamanho do codigo de Hamming ternario encurtado. A familia inteira colapsa
para o mesmo objeto.

CONSEQUENCIA: nenhum codigo semi-linear bate 73. O gap e' +8 e e' ESTRUTURAL,
nao de busca. Isto encerra H1 como candidato a recorde em K_3(6,1).

O que isso NAO diz: nada sobre 71-73 (o recorde e' nao-linear), e nada sobre
outras celulas. A familia pode ainda ganhar onde o bound publicado veio de
construcao geral e o otimo local e' linear.

## L126. Tres armadilhas de orcamento, todas minhas, todas medidas

1. `pkill -f "coset_cover.py"` mata o proprio shell, porque a linha de comando
   que executa o pkill contem o padrao. Usar pid, ou `pkill -f` com padrao que
   nao apareca no comando.

2. `signal.setitimer` NAO corta `solver.solve()` do CaDiCaL: o handler Python
   roda entre bytecodes e a chamada e' C bloqueante. Medido: UNSAT em |Q|=243
   passou de 240 s com alarme de 8 s armado. Corte tem de ser por PROCESSO.

3. `solve_limited(conf_budget=...)` do Cadical ignora o orcamento (L108). Duas
   tentativas distintas de orcamento, ambas inuteis -- o que funciona e'
   `timeout` no shell ou subprocesso com kill.

Regra: orcamento de solver so' vale se for imposto FORA do processo do solver.

## L187. A RAMPA de L186 NAO ajuda: +0.0003 vs controle. Quarto mecanismo
## refutado -- e o padrao e' o achado, nao o fracasso

L169 mediu um w otimo com perfil de alturas quase-rampa assimetrica e eu propus:
"copie a forma". Testado com controle obrigatorio (mesmo orcamento, mesmas
sementes, determinístico por sweeps).

n=51, D=1000, 80k sweeps, 3 sementes:

    CONTROLE h=1/2 : 0.392294  0.394266  0.394297   -> 0.392294
    rampa_cont     : 0.393079  0.392772  0.413210   -> 0.392772
    rampa_bloco    : 0.410624  0.393845  0.392598   -> 0.392598

    melhor rampa 0.392598 vs controle 0.392294  ->  rampa e' PIOR por +0.000304
    vs band-limited (L181) 0.384310             ->  +0.008287

**A rampa nao ajuda.** E note a dispersao: 0.3926..0.4132 (amplitude 0.0206)
contra 0.3923..0.3943 do controle (0.0020). A rampa nem sequer reduz a variancia
-- ela so' muda de onde parte, e o atrator de ~0.392 e' o mesmo (L180).

**O PADRAO -- e agora sao QUATRO mecanismos refutados com o mesmo numero:**

    mecanismo                          resultado     licao
    familia inicial (8 familias)       0.391-0.396   L180
    objetivo sum O_k^2                 0.4129        L185
    degraus largura variavel           0.38599       L186
    rampa de alturas (a forma de L186) 0.3926        L187
    ------------------------------------------------------------
    band-limited (12 params)           0.38431       L181   <- UNICO que desceu

Quatro abordagens estruturais diferentes convergem para 0.392, e uma unica
(band-limited, cossenos) chega a 0.3843. Isso nao e' azar: **a convergencia para
0.392 a partir de objetos nao relacionados e' propriedade do ESPACO DE PARAMETROS
com swap de par, nao do ponto de partida.** O band-limited escapa porque NAO
otimiza w -- otimiza 12 coeficientes de Fourier, e o swap nao existe la'.

**A explicacao que sobrevive a todas as quatro:** o movimento "transfere d de
w_i para w_j" preserva a soma e, por L160, tem gradiente nulo no maximo. Todo
metodo que usa esse movimento herda o atrator. O band-limited usa um movimento
diferente (perturbar a_j, que muda TODAS as celulas simultaneamente e muda
C_k de forma controlada) -- e por isso escapa.

**CONSEQUENCIA DIRETA PARA L164:** "amostrar funcoes de autocorrelacao" nao
pode ser implementado como inicializacao + swap. Tem de ser um movimento que
atue nos COEFICIENTES (Fourier, ou diretamente em C_k), nao nas celulas. A rampa
era inicializacao + swap -- e caiu no atrator, como previsto.

**Regra:** quando N abordagens com inicializacoes diferentes convergem para o
mesmo valor, o atrator e' do MOVIMENTO, nao do ponto de partida. Trocar a
inicializacao nao muda nada; trocar o movimento muda. Diagnosticar isso custa
uma tabela de 5 linhas -- e eu gastei L180, L185, L186, L187 para descobrir o
que a tabela mostra.

**Custo acumulado desta linha (L185-L187):** ~16 min CPU (0,27 core-h).
Arquivos versionados: `verified/overlap_l2.py`, `verified/overlap_degraus.py`,
`verified/overlap_rampa.py`.

## L188. CONFIRMADO: o atrator e' do MOVIMENTO. Coeficientes (6 params) batem
## swap de celulas por 0.0123 -- e batem o band-limited anterior

L187 concluiu por eliminacao que o atrator de ~0.392 e' do movimento, nao do
ponto de partida. Testado DIRETAMENTE, pareado, mesmo orcamento de AVALIACOES:

    (A) swap de celulas (baseline):  0.396097 / 0.418085 / 0.396335  -> 0.396097
    (B) coeficientes, |J|=6        :  0.383758275                    -> 0.383758
    (B) coeficientes, |J|=12       :  0.388450431                    -> 0.388450

    diferenca (B - A) = -0.012339  >>> MOVIMENTO IMPORTA <<<
    (B) |J|=6 tambem bate o band-limited anterior (0.384310) por -0.000552

**Controle de reconstrucao obrigatorio (e passou):** `max|w_rec - w| = 0.0` para
|J|=6 e |J|=12, bound reconstruido 0.500000 (= const). A projecao sobre os
cossenos e' EXATA no ponto de partida, entao a diferenca medida e' do movimento,
nao de perda de informacao na parametrizacao.

**POR QUE O MOVIMENTO DE COEFICIENTES ESCAPA (mecanismo, nao sorte):**
  - swap: `w_i -= d; w_j += d`. Muda 2 celulas. Pela lei de conservacao (L155) e
    pelo gradiente nulo (L160), quase todo swap e' neutro no maximo -> taxa de
    aceitacao efetiva baixa, e o processo difunde em torno de 0.392.
  - coeficiente: `a_k += eps` muda **TODAS as N celulas** simultaneamente, de
    forma correlacionada (cos(j pi x/2)). Isso muda C_k -- a autocorrelacao que
    L162/L164 identificaram como a unica alavanca -- em TODOS os lags de uma vez.
    O passo nao esta' no espaco nulo: ele move a FUNCAO.
  Isso fecha a cadeia: L162 (alavanca = C_k) -> L164 (amostrar C_k, nao
  distribuicoes) -> L187 (movimento tem de ser nos coeficientes) -> L188 (e
  funciona, medido).

**Achado colateral: MENOS parametros e' melhor.** |J|=6 (0.383758) bate |J|=12
(0.388450) por 0.0047. Nao e' monotono em parametros -- mais liberdade devolve
mais caminhos para o atrator. Consistente com L186 (31 params perdem de 12).

**Posicao verificada da linha:**
    baseline h=1/2                 0.500000
    swap de celulas (4 abordagens) ~0.392
    band-limited |J|=12            0.384310
    **coeficientes |J|=6, 40k aval  0.383758**   <- melhor nosso
    Haugland 2016                  0.380927
    recorde 2026                   0.380855
    gap ao recorde                 +0.002903

**STATUS:** ainda nao reproduz o controle (0.380927). Mas pela primeira vez ha'
uma cadeia causal completa e medida -- mecanismo -> movimento -> resultado --
em vez de busca com sorte.

**Regra:** quando varias inicializacoes convergem para o mesmo valor, o atrator
e' do MOVIMENTO. E o teste que decide e' pareado no mesmo orcamento de
AVALIACOES, com controle de reconstrucao provando que a reparametrizacao e'
exata no ponto de partida. Sem esse controle, "mudei o movimento e melhorou"
pode ser so' "mudei o ponto de partida por acidente".

**Custo:** ~2,5 min CPU. Arquivo: `verified/overlap_movimento.py` (versionado).

## L168. O ARRANJO DE HAUGLAND E' UM PICO ISOLADO: 400 permutacoes palindromicas do MESMO multiset ficam em 0.475..0.620

Medido (N=51, D=1e5, verificador racional):
  Haugland original .................. 0.380926853
  400 permutacoes da metade (simetria
  preservada, multiset identico) ..... min 0.475157 / mediana 0.558971 / max 0.620260
  valores distintos no multiset ...... 21 (0 aparece 10x, D aparece 3x)

Gap de 0.094 com exatamente o mesmo material. Nao e' "a distribuicao carrega o
resultado" nem "a simetria carrega" -- e' a ORDEM especifica.

CONSEQUENCIA DURA PARA A ARQUITETURA (e para o enquadramento "espaco grande"):
  espaco de construcoes GRANDE nao implica SOLUCOES BOAS DENSAS. Aqui o conjunto
  de arranjos que da 0.38 e' um pico isolado num espaco enorme. Busca evolutiva,
  recozimento e mutacao dependem de vizinhanca com gradiente; num pico isolado
  nao ha gradiente a seguir, e o metodo reporta "otimo local estrito" (L160)
  corretamente -- o problema e' que NAO EXISTE caminho, nao que faltou orcamento.

**Regra:** antes de investir em busca, meca a DENSIDADE de bons arranjos na
vizinhanca (permute o multiset do melhor conhecido, 100-400 tentativas). Se o
melhor permutado esta' a 20%+ do original, o alvo e' pico isolado: busca local
esta' estruturalmente condenada e o trabalho e' CONSTRUCAO DIRETA, nao busca.

## L169. Inverter a autocorrelacao por FFT NAO reconstroi a construcao -- a fase carrega a estrutura

Controle C-B, medido: peguei o C_k EXATO de uma construcao de bound 0.4950,
inverti (|H| = sqrt(FFT(R)), fase zero) e remedi: 0.5000. Distorcao +0.005 ja'
num caso trivial. Com fase aleatoria, pior.

Mecanismo: autocorrelacao e' |H|^2, que perde a fase. O objetivo max_k O_k NAO e'
funcao do espectro de potencia apenas -- depende do alinhamento. Duas funcoes com
o mesmo C_k e fases diferentes tem bounds diferentes.

**Regra:** quando o objetivo e' maximo de uma familia de correlacoes, o espectro
de potencia e' um invariante INSUFICIENTE. Trabalhar em |H|^2 e' trabalhar num
quociente que apaga justamente a variavel que decide.

## L170. Controle que falha com nan salvou a rodada antes de qualquer numero ser reivindicado

O controle C-B devolveu nan na primeira execucao (fft de 2N-1 pontos contra fase
de N; e antes disso, convencao linear vs ciclica). Se ele tivesse sido omitido,
o gerador por perfil teria rodado, produzido numeros plausiveis (>0.48) e eu
teria registrado "perfil dirigido nao bate a familia cega" -- conclusao FALSA,
porque a causa era um bug de shape.

**Regra:** o controle nao serve so' para calibrar; serve para impedir que um bug
seja lido como resultado negativo. Um controle que compara duas saidas do MESMO
codigo (auto-referente, ver L161) nao faz isso. O C-B compara com uma fonte
externa de valor conhecido -- e' o formato certo.

## L171. A IDENTIDADE QUE TIRA C5 DO ESPACO CONTINUO: O_k = (1-k/N)(1-R_k)/2 com s = 2h-1

Com s_i = 2h_i - 1 (s in [-1,1], media ~0 pela condicao de massa sum h = N/2):

      O_k = (1 - k/N) * (1 - R_k) / 2,      R_k = E[s_i s_{i+k}]

Equivalente e mais interpretavel:  **O_k = (1 - k/N) * d_k**, onde d_k e' a
FRACAO de posicoes em que s difere de si mesmo deslocado de k. Isto e', C5 e'
um problema de autocorrelacao de sequencia balanceada -- nao de "funcoes
degrau em [0,1]".

VERIFICADO (identidade, nao aproximacao): diferenca < 8e-7 em k=2,10,21,30,45
do Haugland, e essa diferenca e' exatamente a quantizacao 1/D^2.

CONSEQUENCIAS
  (a) O platô plano do otimo exige R_k LINEAR em k (e d_k linear), nao
      constante. Medido no Haugland k=2..21: R_k vai de +0.20705 a -0.29515
      em passos de ~0.026 -- linear com residuo de 0.0339.
  (b) Um unico cosseno da' R_k = cos(theta*pi*k/N), que e' PLANO no inicio e
      depois cai. Foi exatamente essa a familia que funcionou (L172).
  (c) A restricao de Cauchy-Schwarz do L167 fica transparente: R_k <= R_0 = 1,
      com igualdade so' para s constante -- e s constante nao e' balanceado.

## L172. PRIMEIRA CONSTRUCAO NOSSA COM LIMITE CONTINUO CONVERGENTE: 0.3923736

  h_i = 1/2 + (0.66/2) * cos(pi * 2.0 * (i + 1/2) / N)

Medido com o verificador racional exato, SEM ajuste por N:

    N      D=1e5        D=1e7
    101    0.392383331  0.392383055
    201    0.392369792  0.392369539
    401    0.392373700  0.392373716
    801    0.392373792  0.392373515
   1601    0.392373641  0.392373459

Limite ~ 0.3923736, estavel na 6a casa em SEIS tamanhos e dois D. O lag ativo
esta' sempre em k*/N = 0.256 (+-0.003) -- proporcao CONSTANTE, assinatura de um
limite continuo (nao de efeito de discretizacao).

PLACAR DA LINHA
  piso iid/constante ................. 0.5000
  variancia x suavidade (L165) ....... 0.4809
  **cosseno unico (esta) ............. 0.3923736**
  Haugland N=51 (pico isolado) ....... 0.380926853
  recorde publicado .................. 0.380855628
  gap ao recorde ..................... +0.0115 (3.0% relativo)

**Regra:** familia com lag ativo em k*/N constante E' candidata a limite
continuo. Se k*/N varia com N, e' efeito de discretizacao e o numero nao
generaliza (foi o erro do prior art "frozen", L163).

## L173. Adicionar modos de Fourier PIORA -- o unico modo e' otimo nesta familia

Grade em K=2 e K=3 (N=201, D=1e6), medido com o verificador exato:
  K=2 (a1 em 0.5..0.9, a2 em -0.5..0.3): melhor 0.4701, TODOS piores que K=1
  K=3: melhor 0.4995
  K=1: 0.3944

Mais modos nao refinam: DESTROEM. Explicacao pelo L171: modos de ordem alta
introduzem componentes de R_k de alta frequencia, e o maximo sobre k passa a
ser dominado por essas oscilacoes em vez da tendencia linear.

**Regra:** quando o objetivo e' maximo de uma familia de correlacoes, o otimo
mora em correlacao de BAIXA frequencia e essencialmente UM modo. Familias ricas
(series truncadas, ruido filtrado, soma de blocos) falham nao por falta de
expressividade, mas porque expressividade adicional e' gasta em oscilacao de
alta frequencia, que o maximo pune.

## L174. O regime do otimo muda com A -- e o maximo SALTA de k=0 para k~N/4

Medido (N=401, D=1e6, theta=2.0):
    A=0.62: bound=0.4039, lag*=0        (maximo em k=0)
    A=0.64: bound=0.3976, lag*=0
    A=0.65: bound=0.3944, lag*=0
    A=0.66: bound=0.3924, lag*=103      <- SALTA para 0.257N
    A=0.68: bound=0.3938, lag*=108

O otimo de A=0.66 e' melhor porque TROCA o lag ativo. Otimizar A com o lag
fixo em 0 acharia 0.3944 e pararia; o ganho real (0.3924) esta' do outro lado
de uma troca de regime.

**Regra:** em minimax sobre muitos indices, o parametro otimo frequentemente
esta' onde o ARGMAX TROCA. Antes de afirmar que uma familia saturou, varra o
parametro atraves do ponto de troca e registre o argmax junto com o valor.

## L189. O gerador de coeficientes SATURA em 0.3837: 5x o orcamento compra
## 0.00004. O controle continua reprovado, e agora sei por que

Escala do espaco que L171 identificou. n=51, D=1000.

**Varredura de J (40k avaliacoes, 3 sementes):**

    J                        bound        gap ao controle (0.380927)
    [2,6,10]                0.385263     +0.004336
    [2,4,6]                 0.384918     +0.003991
    [2,6,10,14]             0.384946     +0.004019
    [2,4,6,8]               0.384221     +0.003294
    [1,2,3]                 0.392202     +0.011275   <- impares
    [2,3,4]                 0.391243     +0.010316   <- mistos
    [1,3,5]                 0.420448     +0.039521   <- impares puros
    [2,4,6,8,10,12]         0.383758     +0.002831   <- MELHOR

A paridade de L181 se confirma de forma independente: **so' harmonicos pares
funcionam**, e adicionar impares piora monotonamente. Nao e' artefato de uma
rodada -- e' 8 configuracoes com o mesmo padrao.

**Orcamento (melhor J, 5x avaliacoes, 5 sementes):**

    J=[2,4,6,8,10,12]  40k aval  -> 0.383758275
    J=[2,4,6,8,10,12] 200k aval  -> 0.383717412   (ganho 0.0000409)

**5x o orcamento compra 0.00004.** O gerador esta' no PLATO.

**Isso fecha o diagnostico da linha C5, e fecha contra mim:**
    verificador   correto, auditado (L136/L176)
    mecanismo     identificado e medido: C_k, movimento global (L162/L164/L188)
    gerador       **satura em 0.3837**, +0.0028 do controle
    controle      **REPROVADO** -- nao reproduz Haugland 0.380927

Pela regra 4 (controle antes de ambicao), um pipeline que nao reproduz o
publicado nao pode reivindicar nada. **Nenhum numero desta linha e' descoberta**,
e o teto do gerador esta' medido, nao suposto.

**O que falta, derivado do que sobrou:** os recordes usam 6848 a 9,6 milhoes de
celulas com alturas em 12 digitos (D=10^12). Aqui N=51 e D=1000. Mas L169/L171
mostraram que mais parametros PIORA -- entao nao e' so' escala. A diferenca real
e' que Haugland resolve um problema de PONTO FIXO (equiosciliacao one-sided em
51 passos), nao um problema de otimizacao parametrica com 6 coeficientes. O
gerador de coeficientes busca numa familia de dimensao 6; o otimo de Haugland
nao pertence a ela.

**Regra:** quando o orcamento multiplica por 5 e o ganho e' 4e-5, pare de gastar
-- o gerador saturou a FAMILIA, nao o orcamento. E a assinatura que distingue:
ganho ~0 com orcamento >> 1 significa trocar de familia, nao de parametro.
Antes de L189 eu teria tentado 1M avaliacoes; o numero diz que daria +0.00001.

**Custo acumulado da linha C5 (L175-L189):** ~2,9 core-hora.
**Ganho sobre o estado da arte: zero.** O valor e' o ledger: 23 licoes, 6
mecanismos testados e refutados, 1 cadeia causal confirmada, verificador
auditado, e o teto do gerador medido em 0.3837.

## L190. SEGUNDA colisao de numeracao na mesma sessao -- a regra da L183 nao
## foi seguida, e o motivo e' que eu escrevi ANTES de ler

A L183 registrou: "antes de APPEND num ledger numerado, rodar
`grep '^## L' | sort -n | tail -1` e usar max+1". **Nao rodei de novo.** Resultado:
escrevi L168..L172 numa faixa que ja' tinha L168..L172 de outra linha (o commit
`a21c8ec` "L171-L174" chegou entre as minhas rodadas). Total: 15 numeros
duplicados, incluindo os meus L150..L159 da correcao anterior.

**Padrao dos dois incidentes, identico:**
  1o: escrevi L135-L142, colidiu com L135-L142 (8 duplicados)
  2o: escrevi L168-L172, colidiu com L168-L172 (15 duplicados)
A regra foi escrita ENTRE os dois e nao evitou o segundo.

**POR QUE A REGRA FALHOU (e e' o que vale):** eu executo "append no ledger" como
uma acao de ESCRITA, e checo o estado do arquivo como acao de LEITURA separada --
quando lembro. Numa sessao com varios processos em background e outra linha
commitando em paralelo, o intervalo entre ler e escrever contem commits alheios.
**Nao e' esquecimento: e' corrida (race).** Ler antes nao resolve se o commit
alheio chega depois da leitura.

**O QUE RESOLVE, e nao depende de disciplina:** usar um identificador que NAO
possa colidir. Duas opcoes, ambas baratas:
  (a) sufixo de origem: `L175-a`, `L175-b` -- nunca colide, mas e' feio;
  (b) **nao numerar por sequencia: numerar por HASH do titulo** (`L-<6 hex>`).
      Estavel, imune a corrida, e o numero deixa de significar posicao.
A L80 ja' tinha diagnosticado isso: "numeracao sequencial em arquivo append-only
nao sobrevive a sessoes paralelas. O identificador tem de ser estavel e a ordem
tem de ser explicita (data), nao inferida do numero." **Eu li a L80, concordei,
e continuei numerando sequencialmente.** O diagnostico existia e nao foi aplicado.

**O que fiz agora:** renumerei meus 15 para L175..L189 (faixa livre no momento),
corrigi 38 referencias cruzadas com assert de existencia, e verifiquei que os 17
duplicados restantes sao TODOS pre-existentes da outra linha (L116-L134), que a
regra L80 protege.

**Regra corrigida (substitui a da L183):** em ledger com escritores paralelos,
nao existe "max+1 seguro". Ou o identificador e' livre de colisao por construcao
(hash/data), ou a colisao e' inevitavel e sera' corrigida depois -- e nesse caso
o custo tem de ser orcado: ~15 min por incidente, e foram DOIS.

**Custo:** ~20 min de correcao nesta rodada, 35 min no total dos dois incidentes.
Nenhum numero cientifico alterado -- so' identificadores e referencias.

## L127. Vizinhanca exaustiva do 73: 72 nao existe a distancia 2->1 nem 3->2

`football_nbr.py` parte do codigo de 73 VERIFICADO e testa exaustivamente a
vizinhanca de troca, nao por amostragem:

    k=2: C(73,2) = 2628 pares, para cada par procurar 1 substituta
         -> 0 solucoes. NEGATIVO EXATO.
    k=3: 7001 trios (de 62196), para cada trio procurar 2 substitutas
         -> 0 solucoes. NEGATIVO EXATO na faixa testada.

Custo: segundos. Isto e' informacao precisa sobre a parede -- nao "nao achei",
mas "nao existe nesta vizinhanca". Qualquer codigo de 72 esta' a distancia
>= 3-remove-2-add do 73 conhecido (e, para k=2, a distancia >= 2).

Por que isto vale mais que 6 horas de LNS: o LNS (L122) partia de guloso e
parava em 2 descobertas em 15 processos -- nao dizia nada. A vizinhanca
exaustiva do MELHOR objeto conhecido diz algo: o otimo local e' isolado.

## L128. MaxSAT/RC2 e' caro demais para janela de LNS

`football_maxsat.py` (LNS com subproblema MaxSAT exato, RC2 do pysat):
formulacao CORRETA (hard = repor o que a janela cobria, soft = cobrir o que ja'
estava descoberto), mas 6 processos x 90 s nao completaram uma unica rodada.
RC2 reconstroi o WCNF a cada chamada; para milhares de janelas isso e' inviavel.

**Regra:** MaxSAT so' compensa quando a janela e' resolvida UMA vez. Em laco
com milhares de iteracoes, o custo de montar a instancia domina o de resolve-la.
Para laco, guloso + numpy (L122: 73 em 15 s) ou vizinhanca exaustiva (L127).

## L129. Correcao de formulacao que eu errei antes de medir

A primeira versao do LNS exato removia w palavras e pedia ao SAT "cubra tudo
que ficou descoberto" -- mas "tudo" incluia as ~27 palavras ja' descobertas
antes da remocao. w=2 nao cobre 27: UNSAT sempre, movimento sempre rejeitado,
laco degenerava em reinicio. O controle M=73 pegou na hora (27 descobertas em
vez de 0). **O controle com resposta conhecida e' o que separa formulacao de
bug** -- sem ele eu teria concluido "72 e' impossivel" a partir de um erro meu.

## L175. REBAIXAMENTO: o LP de Bochner e' prior art e o meu numero e' mais fraco que o publicado

Eu tratei "LP sobre o cone de Bochner" como caminho novo. Levantamento (regra:
prior art antes de claim) achou que e' a linha principal ja' publicada:

  bzanghi/erdos-minimum-overlap-bochner (2026):
    "PRO-29 (spectral reformulation): clean duality mu = 1 - sup_h inf_t <h,T_t h>"
    augmenta White's Sec.5 com "Bochner-PSD moment matrices", N=20.000, n=40
    resultado: mu >= 0.3803954 (full-space, interval arithmetic)
    e ainda: "Lever I' saturation analysis: the current architecture --
    cell-envelope LP + Bochner-PSD moment constraints + White's ellipse
    extension -- CANNOT certify past C_explicit = 0.380713"
  Kim & Pilanci (ICML 2026) ... mu >= 0.37912 (dual-feasible + interval arith.)
  Samar (2026a) ............... mu >= 0.38063623
  Umaru (2026) ................ M(N)/N >= 0.380580 para TODO N
  Price (2026) ................ mu > 0.38055470

MEU numero: L(lambda) = 0.369464820 (N=201, J=128). **Pior que White 0.379005.**
Nao e' resultado. O LP de Bochner com sum c_j <= 1 e' mais fraco que o que ja'
existe; a diferenca e' que eles AUGMENTAM com cortes de momento e extensao de
elipse, e eu nao.

**Regra:** "reduzir a um LP" nao e' contribuicao quando a reducao e' a literatura
principal do problema. Antes de celebrar um teto/piso calculado, buscar
"<problema> dual LP bound" e comparar o NUMERO com o publicado; se o meu e' pior,
registrar como rebaixado e NAO reivindicar.

## L176. O numero que interessa e' a FOLGA entre o certificavel e o atingido

  certificado por relaxacao (meu LP, mais fraco) ...... 0.3694648
  melhor certificado publicado (bzanghi) ............. 0.3803954
  melhor lower publicado (Samar) ..................... 0.38063623
  recorde upper ...................................... 0.380855628
  FOLGA Samar -> recorde ............................. 2.194e-04

O proprio bzanghi declara que a arquitetura LP+Bochner satura em 0.380713, isto
e', 1.5e-4 abaixo do upper. **Nenhum LP nessa familia fecha o problema.**

**Regra:** quando o autor da melhor relaxacao publica declara o teto dela, esse
teto e' informacao de primeira linha: procurar explicitamente por
"cannot certify past" / "saturation" / "explicit ceiling" no material de quem
esta' na frente. Eles ja' gastaram o orcamento que eu ia gastar.

## L177. O BUG MAIS PERIGOSO DA SESSÃO: otimizei 51 lags quando a especificação tem 101

`perfil(h)` iterava `k = 0..N-1`. A especificação (`overlap_spec.verifica`,
calibrada contra Haugland e `h=1/2`) usa os **2N-1** lags, e os negativos tem
**papel trocado**:

    k >= 0:  T_k = sum_{i<N-k} h_i (1 - h_{i+k})
    k = -m:  T_k = sum_{j<N-m} h_{j+m} (1 - h_j)      <- soma DIFERENTE

Consequência medida: com metade das restrições, o otimizador achou `h` com massa
concentrada no fim do vetor, `fmax = 0.009803922` — e o verificador calibrado
deu `0.980392157` no MESMO ponto. Pela lei de conservação `sum O_k = N/2`,
`0.0098` é impossível (daria `0.0098 = 25.5`). Duas fontes independentes
apontavam o erro e eu quase registrei "Haugland não é ótimo" com base nele.

**Regra:** antes de qualquer otimização, uma asserção permanente
`perfil(h).max() == float(verifica(quantiza(h)))` sobre 4 casos conhecidos
(Haugland, constante, indicador, cosseno). Um solver que otimiza um objetivo
que não é o do verificador produz números plausíveis e conclusões invertidas —
e o verificador só denuncia se for rodado no MESMO ponto.

**Regra derivada:** a lei de conservação é um teste de sanidade instantâneo.
`0.0098` viola `sum O_k = N/2` por 3 ordens de grandeza; um teste de invariante
antes de acreditar no número teria pego isso sem debugar nada.

## L178. SUAVIZAR O MAX (logsumexp, qualquer beta) MUDA O OBJETIVO: equalizar os lags ativos é PIOR que o Haugland

Medido, partindo do Haugland (N=51), cascata de beta com aceitação do melhor:

    beta=2 ........ 0.403598504
    beta=25 ....... 0.387518160
    beta=1000 ..... 0.381684223
    beta=1e6 ...... 0.381191348      <- Converge, mas ACIMA do Haugland

Monótona e convergente, e o limite (**0.381191348**) é **pior** que o ponto de
partida (**0.380926853**). O passo do SLSQP com logsumexp é uma média softmax
ponderada dos gradientes: empurra para **igualar** os lags ativos. Medido que
igualar é pior — o Haugland tem máximo **concentrado em k=2**, não um platô
igualado.

**Regra:** para objetivo `max` sobre muitos índices, qualquer suavização tem um
viés de desenho: logsumexp com temperatura finita otimiza a média dos ativos.
Se o ótimo real é assimétrico (máximo isolado), a suavização converge para o
ponto errado e o resultado parece "quase" — 0.3812 vs 0.3809. Não é quase:
é outra bacia. Sempre comparar o suavizado com o objetivo cru no MESMO ponto.

## L179. HAUGLAND RESISTE AO MINIMAX DIRETO NO OBJETIVO EXATO — evidência de ótimo de coordenação

Minimax coordenada-a-coordenada sem suavização (passo de linha ótimo por
coordenada, compensação de massa, objetivo `max_k O_k` calculado pelo perfil
verificado), N=51:

    CONTROLE cosseno : 0.392415422 -> 0.390685782 em 8 iterações (solver OK)
    Haugland         : 0.380926853 -> 0.380926853 (ZERO em 14 iterações)

O controle melhora, então o solver funciona. No Haugland nenhuma coordenada
individual reduz o máximo — consistente com a ausência de direção de descida de
1ª ordem (`sum_k grad T_k = 0`, L160) e com o `theta = -0` do LP (L157).

**Status honesto:** é ótimo de **coordenação** (nenhum movimento de 1 coordenada
melhora) e ótimo de **vizinhança** — NÃO é prova de ótimo global em N=51. Para
fechar precisaria de dual viável certificando 0.380926853, que é exatamente o
que a relaxação LP+Bochner não faz (L175, satura em 0.380713 segundo bzanghi).

**Ganho da sessão nessa pergunta:** a pergunta "Haugland é ótimo em N=51?" agora
tem uma resposta medida (nenhum dos 4 métodos move), coisa que o levantamento
não dava. Continua NÃO sendo resultado publicável — é evidência.

## L180. MULTIFATORACAO EM d DIMENSOES: a fatoracao SEPARA (verificado) e PIORA (medido)

Pedido: "multifatoracao multidimensional de 10 dimensoes". Interpretacao
operacional adotada: h(x_1..x_d) = prod_j f_j(x_j), cada f_j: T^1 -> [0,1],
com prod_j M_j = 1/2 (media de h = 1/2, coerente com a condicao de massa).

IDENTIDADE (verificada em GRADE EXPLICITA, nao so' algebricamente):
com B_j(t) = <f_j, f_j(.-t)> e rho_j = B_j/M_j,
    O_t = prod_j M_j - prod_j B_j(t_j)
    C_t = O_t / prod_j M_j = 1 - prod_j rho_j(t_j)
e como os shifts t_j sao INDEPENDENTES por coordenada:
    max_t C_t = 1 - prod_j min_t rho_j(t)          [SEPARA]

Verificacao por grade explicita (materializei h em N^d e varri TODOS os shifts,
sem usar a algebra):
    d=1: grade 0.500000000  vs  1-rho* 0.500000000   diff 0.00e+00
    d=2: grade 0.750000000  vs  1-rho*^2 0.750000000 diff 0.00e+00
    d=3: grade 0.875000000  vs  1-rho*^3 0.875000000 diff 0.00e+00

CONSEQUENCIA: a multifatoracao NAO ajuda. Ela PIORA, geometricamente:
    C_1  = 0.500000000
    C_2  = 0.750000000
    C_3  = 0.875000000
    C_10 = 0.999023438
Cada dimensao adicional MULTIPLICA a correlacao por <= rho* < 1, e o produto
decai como (rho*)^d, empurrando o overlap para 1. Com o recorde 1D,
rho* = 0.619144372, d=10 da' 1 - 0.619144^10 = 0.99902.

**Regra:** quando o objetivo e' maximo de um funcional que e' PRODUTO sobre
coordenadas independentes, fatorar e' o pior movimento: o maximo separa e o
valor degrada como potencia de d. Fatoracao da' SEPARABILIDADE (o problema
d-dim desacopla em d copias 1D identicas) e, por isso, exatamente ZERO
informacao nova -- a solucao otima e' o produto do otimo 1D.

## L181. RESSALVA DURA: a identidade do L180 vale no modelo TOROIDAL, que NAO e' C5

Medindo rho* no modelo ciclico (normalizacao toroidal), nas construcoes
conhecidas:
    constante  rho* 0.500000  -> 1-rho* 0.500000
    indicador  rho* 0.000000  -> 1-rho* 1.000000   (diff -0.0196 vs o real)
    cosseno    rho* 0.391307  -> 1-rho* 0.608693
    Haugland   rho* 0.345697  -> 1-rho* 0.654303

MAS o Haugland real vale 0.380926853, e o modelo ciclico diz 0.654303. Ou seja:
**o modelo toroidal nao e' C5.** A diferenca esta' na normalizacao: C5 usa
janela deslizante NAO-ciclica com fator (1-k/N) -- que e' justamente a origem
do fator (1-k/N) na identidade do L171 -- enquanto o toro nao tem essa perda de
janela.

Logo:
  - a identidade de fatoracao do L180 e' CORRETA e verificada NO MODELO;
  - ela NAO transporta conclusao numerica sobre C5;
  - a direcao da conclusao (fatorar piora) vale em ambos, porque o mecanismo
    (produto de correlacoes < 1) e' independente da normalizacao.

**Regra:** ao generalizar um problema (dimensao, topologia, normalizacao),
medir a generalizacao num caso conhecido ANTES de usar. O indicador acusou
(diff -0.0196) e o Haugland acusou grosseiramente (0.6543 vs 0.3809): dois
controles independentes, os dois apontando para a mesma renormalizacao.

## L182. Otimizar rho* com softmin travou no constante -- e isso e' dado, nao bug silencioso

O otimizador de rho* = max_f min_t rho(t) devolveu 0.500000000 para N=10, 20 e
40, isto e', o PONTO CONSTANTE, em todas as sementes. O recorde exige 0.619144,
entao o otimo esta' longe.

Causa provavel: max-min com softmin tem gradiente quase nulo perto do ponto
onde TODOS os lags empatam (o constante empata exatamente em rho=1/2 para todo
t != 0 em media), entao o SLSQP nao sai. E' o mesmo fenomeno do L174/L178: o
otimo esta' do outro lado de uma troca de regime, e um gradiente suave nao
atravessa.

**Regra:** em max-min, o ponto de empate total e' um atrator de gradiente suave
e um armadilha. Para sair, e' preciso semente que ja' esteja do outro lado
(degrau, indicador parcial, construcao conhecida), nao ruido em torno da media.
Registrado como limitacao: rho* numerico NAO foi obtido por otimizacao; os
valores tabelados vem de construcoes dadas.

## L183. SOMA DE RAMOS ALEATORIOS PIORA -- e o mecanismo explica o produto do L180

Medido (grade n x n, N=n^2, verificador racional exato, 220 amostras por r):
    n=7/N=49: r=1 0.453464 -> r=2 0.466157 -> r=3 0.457596 -> r=4 0.470351
    n=9/N=81: r=1 0.451173 -> r=2 0.470580 -> r=3 0.465801 -> r=4 0.463948

Nao monotono e sem ganho: a soma NAO bate o posto-1. Mecanismo: com
h = sum_j lambda_j (f_j (x) g_j),
    A_t = sum_{j,k} lambda_j lambda_k C_{jk}(t)
e nas copias ALEATORIAS os termos cruzados j!=k tem sinal arbitrario, somando
em media POSITIVO -- o que AUMENTA A_t e portanto AUMENTA O_t = 1/2 - A_t. A
mistura achata a amplitude dos termos diagonais sem compensar.

**Regra:** soma de componentes independentes nao e' "mais expressiva" quando o
objetivo e' maximo: os termos cruzados entram com sinal nao controlado e o
efeito tipico e' piorar. Para explorar superposicao, o sinal dos cruzados tem
que ser ESCOLHIDO, nao sorteado.

## L184. INTERFERENCIA CONTROLADA: melhora em N=101 mas NAO CONVERGE -- e isso e' o veredito

Escolhendo sinais alternados e posicoes regulares (h = 1/2 + c sum_j s_j w(. - p_j),
s_j em {-1,+1}), a busca achou 0.390124672 em N=101, abaixo do cosseno
(0.3923736) e confirmado pelo verificador exato (diff 5e-9). Parecia resultado.

Teste de convergencia em N -- o que separa estrutura de ruido de busca:
    N= 101: 0.394143772   (r=4, kappa=1.5, c=0.287)
    N= 201: 0.390748253   (r=2, kappa=1.5, c=0.359)
    N= 401: 0.397082563   (r=4, kappa=1.5, c=0.332)

Nao converge: oscila 0.3907..0.3971 e em N=401 fica ACIMA do cosseno. Contrastar
com o cosseno, estavel em 0.392373 nas seis resolucoes testadas.

**VEREDITO:** a interferencia controlada nao bate o cosseno. O ganho em N=101
era ruido de busca em paisagem com muitas configuracoes quase equivalentes.
Registrado como NEGATIVO.

**Regra (a mais importante desta rodada):** um numero melhor so' e' resultado
depois de repetido em >= 3 tamanhos SEM ajuste por N. Criterio operacional
usado e' objetivo: o candidato tem de ficar estavel na 5a/6a casa E o lag ativo
em PROPORCAO CONSTANTE k*/N. O cosseno passa nos dois (0.392373 +-3e-7,
k*/N = 0.256 +-0.003). A interferencia falha nos dois. Sem esse teste, eu teria
publicado 0.390124 como melhoria quando e' flutuacao.

## L185. A comparacao produto vs soma fecha o pedido original

Pedido: "multifatoracao multidimensional de 10 dimensoes".
Resultado liquido nas duas estruturas:
  PRODUTO (L180): separa exatamente, max_t C = 1 - prod_j min rho_j, e PIORA
                  como (rho*)^d -> d=10 da' 0.999023 (praticamente o pior).
  SOMA (L183/L184): nao separa (termos cruzados), mas nao converge e nao bate
                  o otimo 1D simples. Aleatoria piora; controlada nao generaliza.

Conclusao: nenhuma das duas estruturas multicomponente melhora C5. A razao e'
comum e esta' no L171: o objetivo e' maximo de uma familia de correlacoes, e
QUALQUER operacao que combine componentes (produto, soma, mistura) ou separa e
degrada, ou introduz cruzados de sinal nao controlado.

**Regra:** quando o objetivo e' maximo de uma familia indexada, a estrutura de
composicao e' uma desvantagem sistematica. O otimo mora em correlacao de baixa
frequencia e essencialmente UM modo (L173), o que e' coerente com tudo medido
nesta linha.

## L186. A HIERARQUIA DE CLASSES ANALITICAS NAO E' MONOTONA EM C5 -- e o 2o termo vence

Teste direto da afirmacao "polinomios < trig < exp/log < Gama/Bessel < ...":
se "classe mais poderosa" fosse vantagem, a base mais rica daria bound menor.
Mesmo orcamento, mesma normalizacao (h em [0,1], massa exata, repara),
mesmo verificador racional exato.

  familia     N=101        N=201        N=401        spread     k*/N
  poly       0.4398165    0.4398274    0.4398303    1.4e-05    0.178-0.184
  trig       0.3967174    0.3949021    0.3939900    2.7e-03   -0.269..-0.264
  explog     0.4663622    0.4663606    0.4663663    5.7e-06    0.115-0.119
  bessel     0.4113760    0.4113090    0.4113055    7.1e-05   -0.208..-0.197

(menor = melhor). As quatro convergem (spread <= 3e-3), entao sao limites
reais das familias, nao ruido de busca.

ORDEM MEDIDA (melhor -> pior): trig < bessel < poly < explog
ORDEM AFIRMADA:                poly < trig < explog < bessel

Duas violacoes:
  - explog (3o) e' 18% PIOR que trig (2o)
  - bessel (4o, funcao especial) e' 4.4% pior que trig (2o)
O vencedor e' a SEGUNDA classe da lista, nao a mais sofisticada.

**Regra:** "classe mais rica" nao e' eixo de poder para um problema especifico.
Sofisticacao e' propriedade da FUNCAO; adequacao e' propriedade do PAR
(funcao, problema). Em C5 o otimo exigido e' uma correlacao de baixa frequencia
essencialmente de UM modo (L173), que trig K=1 fornece exatamente -- e nenhuma
classe mais rica fornece melhor, porque o alvo nao precisa de mais.

## L187. ERRO FACTUAL na cadeia de crescimento: multifatorial NAO e' menor que exponencial

Afirmado: "multifatorial < exponencial < tetracao < ...". Medido (exato):

    n= 7: n!! = 105      2^7  = 128      n!! < 2^n
    n= 8: n!! = 384      2^8  = 256      n!! > 2^n    <- cruzamento
    n=1000: ln(n!!) = 2957.90   ln(2^1000) = 693.15

n!! e' multiplicativo com passo 2: log(n!!) ~ (n/2)log n, isto e',
n!! ~ n^{n/2}, SUBEXPONENCIAL-EM-n mas SUPERA qualquer exponencial fixa.
Ordem correta do trecho: **2^n < n!! < n! < n^n**.

Para k=3: n!^(3) ~ n^{n/3}, ainda > 2^n (medido: n=1000, ln = 1972.82 vs
693.15) e ainda < n^n (6907.76).

Conclusao: o fatorial e os multifatoriais ficam ENTRE exponencial e potencia
n^n, nao abaixo do exponencial. A cadeia tem essa inversao.

**Regra:** "cresce mais devagar" tem de ser dito com a base. Fatorial e
familia (n!^(k)) sao mais lentos que n^n e mais rapidos que c^n para todo c
fixo. Nao existe posicao "abaixo do exponencial" para eles.

## L188. ERRO DE TIPO na cadeia: TREE(3) e' NUMERO, BB(n) e' FUNCAO

A cadeia escrita "TREE(3) < SSCG(3) < ... < BB(n) < Loader < Rayo" compara
valores com uma funcao sem fixar n. Enunciados rigorosos possiveis:
  - "BB domina TREE eventualmente": existe n0 com BB(n) > TREE(n) para n>n0.
  - "BB(6) vs TREE(3)": comparacao de dois numeros, e BB(6) << TREE(3)
    (BB(6) tem cotas inferiores da ordem de torres; TREE(3) excede f_{Gamma0}).
Logo a posicao de BB na cadeia como FUNCAO esta' certa, mas o encaixe
"depois de SSCG(3)" e' erro de tipo e, numericamente, invertido para n=6.

VERIFICADO sobre TREE (prior art): Wikipedia/Kruskal -- "TREE function
eventually dominates every provably recursive function of ACA0 + Pi^1_2-BI.
It grows far faster than f_{Gamma0}(n)". E o ordinal da prova de Kruskal e' o
PEQUENO ORDINAL DE VEBLEN (nao Gamma0). Entao o checkpoint "TREE(3) domina
f_{Gamma0}" esta' CORRETO, e a precisao que falta e' Veblen pequeno.

## L189. O que a trilha tem de mais valioso e' o criterio, nao a ordem

A frase certa da mensagem: "Busy Beaver ... nos leva de numeros enormes ate um
limite do que os computadores podem calcular em geral". Isso e' precisamente o
eixo que importa e que NAO e' o de tamanho: e' o de VERIFICABILIDADE.

Ordenar por tamanho e' quase inutil (nao ha ordem total entre classes de
funcoes, e o campeao depende do problema). Ordenar por "o que se pode decidir"
e' uma ordem real e tem teoremas:
  - BB(n) nao e' computavel (diagonalizacao sobre maquinas que param)
  - Maquina de 7910 estados com parada independente de ZFC (Yedidia-Aaronson)
  - BB(5) = 47.176.870 PROVADO (bbchallenge) -- BB(6) em aberto
  - eps0 = ordinal de PA (Gentzen, correto); Gamma0 = limite da predicatividade
    (Feferman-Schutte, correto)

Ligacao com esta linha de pesquisa: TODO o records-lab opera no regime em que
a verificacao e' barata (certificado = funcao degrau + racional exato, checado
em O(N^2)). Em C5 a assimetria e' exatamente a inversa do BB: o CERTIFICADO e'
barato e o que e' caro e' a PROVA DE OTIMALIDADE (lower bound). Medido nesta
linha: a melhor relaxacao LP+Bochner satura em 0.380713 (bzanghi), 1.5e-4
abaixo do upper 0.380856. O gap nao fecha por falta de busca -- fecha por falta
de uma arquitetura de certificado diferente.

**Regra:** antes de ordenar objetos por "tamanho" ou "poder", perguntar qual e'
a ordem que tem teorema. Para discovery automatizado a ordem util e'
{decidivel barato} > {decidivel caro} > {indecidivel}, e nao
{pequeno} < {grande}.

## L191. ERRO NOVO na trilha: zeta NAO e' forma modular de peso 1/2 -- theta e'

Afirmado na mensagem: "voce entende ... como zeta(s) e' uma forma modular de
peso 1/2 disfarcada". Isso e' falso como escrito, e o item estava marcado como
CHECKPOINT -- ou seja, seria usado para decidir "ja' entendi, posso avancar".
Um checkpoint errado e' pior que nenhum: ele certifica o nao-entendimento.

MEDIDO (mpmath dps=30, soma sobre Z):
    theta(t) = sum_{n in Z} exp(-pi n^2 t)  satisfaz  theta(1/t) = sqrt(t) theta(t)
    t=0.5: 1.00373488549 vs 1.00373488549   diff 0
    t=2.0: 1.41949548808 vs 1.41949548808   diff 2e-31
    t=7.0: 2.64575131255 vs 2.64575131255   diff 0
Essa e' a simetria t -> 1/t que faz theta ser forma modular de peso 1/2 (com
carater). zeta NAO tem essa propriedade; zeta tem s -> 1-s.

A ligacao correta e' por TRANSFORMADA DE MELLIN:
    pi^{-s/2} Gamma(s/2) zeta(s) = integral_0^inf t^{s/2} (theta(t)-1)/2 dt/t
A simetria t->1/t de theta e' o que PRODUZ a equacao funcional s->1-s de zeta.
Ou seja: theta e' a forma modular; zeta e' o que se le' dela via Mellin.

VERIFICADO tambem que a equacao funcional de zeta vale (xi(s)=xi(1-s) em tres
pontos complexos), para nao trocar um erro por outro.

**Regra:** checkpoint tem de ser um ENUNCIADO VERIFICAVEL, nao uma frase de
reconhecimento. "Entendo como X e' Y" so' vale se Y for verdadeiro.

## L192. O ledger tem 127 secoes e 91 numeros -- a numeracao NAO e' chave unica

Auditoria de `docs/LICOES.md`: 127 secoes, 91 numeros distintos, faixa L73..L190.
Colisoes em L116..L134 e L175..L189 (duas ou tres secoes com o mesmo numero).
A causa esta' na L183/L190: cada sessao retoma a contagem do que lembra, e o
contexto comprimido perde o numero real.

Isto nao e' cosmetico: as licoes se referenciam ("ver L122", "regra da L183") e
12 secoes citam L126, que aparece tres vezes. Uma referencia a "L126" hoje e'
ambigua entre tres regras diferentes.

CORRECAO: `docs/LICOES-INDICE.md` gerado por script a partir do proprio arquivo,
com coluna LINHA como desambiguador. Regra nova: **citar licao por (numero,
linha) ou por titulo, nunca so' pelo numero.** E o proximo numero livre e' L193.

**Regra de metodo:** um ledger que serve de memoria de pesquisa precisa de chave
unica. Se o registro de licoes nao e' confiavel, todo o resto herda a duvida.

---

## L84. Simular cerebro humano: o gargalo NAO e' compute (errei por ~100x), e o preditor que funciona e' a MESMA conta que eu ja' fazia

Pergunta do Fabio: "voce consegue simular um cerebro humano real? seria inovador".
Resposta medida, nao opinativa.

### Onde eu errei, e o numero certo
Estimei de cabeca `1e20 flops/s` para tempo real e concluí "84x o Frontier".
**Errado por ~100x.** O SOBE 2025 (State of Brain Emulation Report, Zanichelli
et al.) mediu com 5 compartimentos HH + sinapses Tsodyks-Markram:
```
1.4e19 flops/s  (98% e' processamento sinaptico)
com event-driven + FP16: 3e17 - 1e18 flops/s = 2.300 a 5.000 H100
```
E o Lu et al. 2024 **ja' rodou** um modelo de escala humana em 14.000 GPUs.
Conclusao: **compute deixou de ser a parede.** El Capitan (1.7 exaflops) chega perto.

### As tres paredes reais, em ordem de dureza
1. **VARREDURA**: MICrONS = 1 mm3 de cortex de rato em 1,4 PB e ~3 anos.
   Cerebro humano ~1,2e6 mm3 -> serial **3,6 milhoes de anos**. O SOBE 2025
   chama isso de gargalo primario: "scanning speed, 100,000x too slow".
2. **NAO SE SABE QUANTO DETALHE E' NECESSARIO**: Sandberg-Bostrom da' 1e15 a
   1e30 FLOPS. Isso nao e' estimativa -- e' **15 ordens de magnitude de
   ignorancia**. Sem o alvo, nao ha' como dizer se a simulacao esta' certa.
3. **O QUE MATA COMO CIENCIA: nao ha' VERIFICADOR.** "Quanto detalhe e'
   necessario" so' se responde comparando com cerebro real -- e o cerebro real
   nao emite gabarito. Voce registra ~200 neuronios de 86 bilhoes.

### O teste que decide (e que ja' rodou, por 40 anos)
**C. elegans: 302 neuronios, conectoma COMPLETO desde 1986.**
```
2024 BAAIWorm "mais completo": modela 136 de 302 neuronios, so' zigzag, nao aprende
OpenWorm (2011-2026): sem modelo que reproduza o comportamento real
Randi et al. 2023 (Nature): perturbacao de 1 neuronio por vez, resposta gravada
2025 WIRED: "The Worm That No Computer Scientist Can Crack"
```
O motivo esta' escrito pelo proprio OpenWorm: *"we do not know the synaptic
weights at each of the known synapses. We do not even know whether the synapses
are inhibitory or excitatory."* A fiacao nao contem o que falta.

### MAS: encontrei o que E' possivel, e ja' medi
Sale & Richardson 2026 (bioRxiv 2026.11.03.762695), *Connectome structure
constrains neural activity across scales*: **conectividade direta prediz mal a
propagacao de sinal; um preditor LIVRE DE PARAMETROS baseado em caminhos de 2
passos prediz substancialmente melhor.** E o sinal esta' no *arranjo*, nao no
numero de conexoes.

**A conta de A^2 e' EXATAMENTE a condicao de Zarankiewicz que eu estava
atacando (L78/L79).** "Sem 2x2 de 1s" == "A^2 sem entrada >= 2" == Sidon.
Nao e' analogia: e' a mesma estrutura matematica. Eu ja' tinha o instrumento.

### MEDIDO AGORA, no conectoma real (OpenWorm c302, herm_full_edgelist)
```
neuronios ............ 448
sinapses ............. 7.379  (4.681 quimicas + 2.698 eletricas)
densidade ............ 3,30%
grau de saida ........ media 14,8  max 63
grau de entrada ...... media 14,8  max 91

pares com caminho de 2 passos ... 52.043 de 200.704 (25,9%)
caminhos de 2 passos no total ... 142.109
maximo para um unico par ........ 56 caminhos

dos 193.671 pares SEM conexao direta, 45.441 (23,5%) TEM caminho de 2 passos
```
Este ultimo numero e' a medicao do fenomeno que o paper descreve como "muitos
neuronios respondem a estimulo sem receber sinapse direta". Reproduzido aqui,
independentemente, em 0,5 s.

### O que NAO foi medido (declarado, nao escondido)
Nao baixei o dataset de perturbacao (Randi et al. 2023). Entao **nao medi
predicao de ATIVIDADE** -- medi predicao de ESTRUTURA. A diferenca importa:
o paper mede AUC contra resposta medida; eu medi caminhos no grafo. O gabarito
de atividade nao esta' no meu disco e eu nao vou inventa-lo.

### Regra
**Quando um projeto parece "grande demais", testar a MENOR instancia onde o
verificador existe.** Nao "simular cerebro humano" -- mas "o preditor de 2
passos reproduz o efeito no verme, onde o conectoma e' completo e a perturbacao
foi medida?" Isso e' falsificavel hoje, em 0,5 s de CPU, e e' a mesma matematica
que os extremos de grafo que eu ja' estava fazendo.

## L191. PRIMEIRO CONTROLE APROVADO da linha: SAT resolve no-three-in-line.
## E a licao e' que o meu verificador salvou o encoding tres vezes

Depois de 4 mecanismos refutados em C5 (L185-L189) e um alvo novo escolhido
pela regra 11a (contar buracos ANTES), o controle finalmente passa.

**Escolha do alvo (regra 11a, medida):** baixei `_data/open_targets.json` do
leapsinbounds (1121 alvos). Funil objetivo (witness + verified + gap>=1 +
escala<1e6) -> **251 alvos**. O ranking ingênuo por gap relativo apontava
schur-9 (4793%) e weak-schur-8 (2981%) -- **armadilha**: esses gaps gigantes
sao upper bounds de LITERATURA, nao oportunidades. O alvo certo e' gap pequeno
com AMBOS os bounds verificados:

    no-three-in-line-75   lo=148 verified  up=150 verified  gap=2
    no-three-in-line-77   lo=152 verified  up=154 verified  gap=2

Confirmado na fonte primaria: MathWorld (2026-12-11) "configurations with 2n
points are known for every lattice with 2<=n<=78 EXCEPT n=75 and 77".
Flammenkamp (2026-10-28) lista n=74 e n=78, pulando 75-77. **n=75 esta' aberto
e o buraco e' de 2 pontos (148 -> 150).**

**Reformulacao estrutural que torna o problema tratavel:** 2n pontos em n x n
com <=2 por linha e por coluna => EXATAMENTE 2 por linha e 2 por coluna =>
o objeto e' um grafo bipartido 2-regular => **par de permutacoes**. Validade
por linha/coluna fica automatica. Implementado em `no3_perm.py`.

**O heuristico falhou (e isso e' dado):** recozimento sobre transposicoes
empaca em 2 triplas (n=12), 4-6 (n=15), 6-9 (n=20) -- identico com 1M sweeps.
Platô de HEURISTICA COM HORIZONTE, nao de orcamento.

**A troca de ferramenta (o ponto):** n=75 e' finito, logo "existe 150 pontos
sem 3 colineares?" e' DECIDIVEL. Procedimento completo nao tem platô. E' o que
Heule fez para n=65..76 (MathWorld: "Heule's solutions were found using a
Boolean satisfiability solver"). Encoding em `no3_sat.py` com CaDiCaL.

**TRES bugs meus, todos pegos pelo verificador independente:**
  1. `score_vec` empacotava (dx,dy,c) num inteiro e colidia -> 21330 onde o
     correto era 204. Trocado por np.unique sobre linhas estruturadas.
  2. Depois disso, contava PARES por reta em vez de PONTOS. Uma reta com k
     pontos tem C(k,2) pares; fazer C(pares,3) infla. Corrigido contando
     pontos distintos por reta. Validado: vec==ref em 9 de 9 casos.
  3. `retas_rapido` enumerava direcoes primitivas e perdia **277 de 406**
     retas em n=10 (achava 136). O SAT entao "resolvia" com 12 triplas
     colineares. Corrigido para enumeracao por TODOS os pares (completa por
     construcao).
  **Sem o verificador independente, os tres teriam virado "resultado".**

**CONTROLE APROVADO (regra 4), medido:**
    n=10  SAT  20 pontos  verificador=VALIDO  0.1s
    n=12  SAT  24 pontos  verificador=VALIDO  3.5s
    n=15  SAT  30 pontos  verificador=VALIDO  192.5s

**O que NAO foi feito:** n=75. O custo cresce ~50x por passo (0.1 -> 3.5 ->
192.5), o que poe n=75 fora de alcance com este encoding (n^2 variaveis, O(n^4)
clausulas de reta). O proximo passo nao e' orcamento: e' quebra de simetria
(rot4/rct4, que Heule usa) e encoding por cardinalidade mais apertado.

**Regra:** quando um heuristico empaca num valor fixo independente de
orcamento, o diagnostico nao e' "preciso de mais", e' "preciso de completude".
E quando o alvo e' finito, completude existe. A pergunta certa passa a ser
qual o CUSTO da completude -- aqui, ~50x por passo de n.

**Custo desta rodada:** ~25 min CPU. Arquivos: `verified/no3_verifica.py`,
`verified/no3_busca.py`, `verified/no3_perm.py`, `verified/no3_sat.py`,
`triagem_v2.py`, `_data/open_targets.json`.

## L193. Busy Beaver: nao se "supera" BB -- o salto de Turing e' textbook de 1939

Pergunta: "conseguimos superar a funcao Busy Beaver, criar algo superior?"

RESPOSTA CURTA: nao com algo computavel, e "criar" o que a supera e' o salto de
Turing, publicado em 1939. Nao e' descoberta; e' definicao.

TRES TEOREMAS, cada um com prova de duas linhas:

T1 (BB domina toda computavel). Para toda f: N->N computavel existe N0 com
   BB(n) > f(n) para n > N0. Prova: f tem maquina M_f. Construa M_n que roda
   M_f(n) e escreve 1s por mais f(n) passos. Se BB nao dominasse f, M_n pararia
   dentro do limite BB(n) -- contradicao. (Ackermann, tetracao, FGH finita:
   todas dominadas.)

T2 (o salto funciona). Com oraculo 0' para o halting sem oraculo, BB'(n) =
   max passos de maquinas de n estados COM oraculo. Entao BB' domina BB. Prova:
   a maquina "pergunte ao oraculo BB(n), rode BB(n)+1 passos" usa o oraculo e
   tem n0 estados, logo BB'(n0) >= BB(n0)+1.

T3 (nao ha teto). Para qualquer g definivel na mesma linguagem, g' = "g com um
   salto" domina g. Logo "a funcao que supera todas" nao existe -- diagonalizacao
   de Cantor/Turing um nivel acima.

ESCADA REAL (com status):
  f computavel qualquer (Ackermann, tetracao, FGH finita)   DOMINADA por BB
  BB(n)                                                     nao computavel
  BB' = BB com 0'                                           teorema: estrito
  BB^(k)                                                     teorema: estrito
  BB_alpha, alpha < w1^CK                                    definivel, nao efetiva
  w1^CK                                                      teto da construcao
  Rayo(n)                                                    OUTRO EIXO (definibilidade)

CONTROLE VERIFICADO AQUI: `bb_ladder.py` enumera TODAS as maquinas de 2 simbolos
e reproduz Sigma(1,2,3) = 1,4,6 e S(1,2,3) = 1,6,21 por forca bruta
(64 / 20736 / 16.777.216 maquinas). PASS.

BUG MEU, pego pelo segundo contador: eu contava `steps` antes de executar a
transicao de parada, entao S(1)=0 e S(2)=5. Sigma passava (a escrita final era
tratada a parte) e S falhava. **Dois contadores independentes sobre a mesma
maquina: um deles sempre pega o erro.** Se eu tivesse medido so' Sigma, teria
"validado" um simulador quebrado.

O QUE ISTO DIZ SOBRE A LINHA DE PESQUISA
BB e' o ANTI-SWEET-SPOT exato: verificar exige decidir parada, que e'
indecidivel, e nenhum certificado finito substitui a decisao. E' o oposto do
regime onde records-lab opera (certificado barato, checavel em O(N^2)).
Perseguir BB com essa arquitetura e' perseguir o unico problema onde ela
necessariamente falha -- nao por falta de orcamento, por teorema.

**Regra:** quando a pergunta e' "podemos construir algo maior que X", primeiro
pergunte se X e' o teto de uma CLASSE. Se for, o que existe acima e' um salto de
oraculo, e saltos sao definicoes, nao resultados. O trabalho real esta' em mudar
de classe, nao em subir a escada dentro dela.

## L190. TAPER DE BORDA NAO MELHORA O COSSENO -- e o controle de convencao pegou o erro antes

Hipotese: Haugland tem blocos de zero nas pontas (h[0..4]=0, h[46..50]=0),
o cosseno nosso comeca em h_0 = 0.83. Testar "compactificacao" (taper):
      h_i = 1/2 + a cos(pi theta x) sin(pi x)^p,   x = (i+1/2)/N,  p >= 0
p=0 e' o cosseno puro; p>0 zera a borda.

RESULTADO: o otimo da varredura (a, theta, p) e' **p = 0**, isto e', o cosseno
SEM taper. Grid completo: nenhum p>0 melhora.
    melhor: (a=0.33, theta=2.0, p=0) -> 0.392369540
    convergencia N=101/201/401/801: 0.392383/0.392370/0.392374/0.392374
    spread 1.35e-05, delta vs cosseno -3.99e-06 (dentro do spread = mesmo numero)

**Regra:** a borda alta NAO e' o problema em C5. Haugland ter zeros nas pontas e'
consequencia do estilo DELE (construtor de degraus com massas em 0/1), nao a
causa do bound menor. Imitar a FEATURE de uma construcao boa sem saber qual
restricao ela satisfaz e' o erro mais comum ao "inspirar-se" no SOTA.

## L191. CONTROLE DE CONVENCAO: theta=2.0 significava 2 PERIODOS e nao 1

Primeira execucao do overlap_taper.py: o controle p=0 deu 0.4756 em vez de
0.39237. Diagnostico: eu escrevi cos(2 pi theta x) enquanto o overlap_longa
usa cos(pi theta x). Em uma convencao theta=2.0 e' 1 periodo (2 meias-ondas);
na outra, 2 periodos. O controle denunciou na primeira linha.

O painel inteiro seguinte (48 combinacoes) foi varrido na regiao errada e o
"melhor" reportado (0.4381) era a familia com 2 periodos -- que e' justamente
a que L174 ja' tinha mostrado ser pior.

**Regra:** ao reconstruir uma familia ja' medida, o PRIMEIRO controle e'
reproduzir o valor publicado com o mesmo nome de parametro. Divergencia na 1a
linha = erro de convencao, nao descoberta. Nesta sessao isso salvou duas
rodadas (aqui e no L177).

## L192. FATO NOVO: os N-1 lags negativos cobram DESEQUILIBRIO DE MASSAS DAS PONTAS

Derivacao exata (verificada em inteiros com Haugland):
      T_{+m} = sum_{i<N-m} h_i (1 - h_{i+m})
      T_{-m} = sum_{j<N-m} h_{j+m} (1 - h_j)
      T_{+m} - T_{-m} = sum_{i<N-m} h_i - sum_{i>=m} h_i
                      = (massa das m primeiras celulas) - (massa das m ultimas)

Medido (Haugland, D=1e6):
      m=2 : T+ - T- = 2000000,  S_ini - S_fim = 2
      m=5 : T+ - T- = 4000000,  S_ini - S_fim = 4
      m=10: T+ - T- = 4000000,  S_ini - S_fim = 4
(escala D; a relacao e' linear e exata)

CONSEQUENCIAS
  (a) Para construcao PALINDROMICA, S_ini = S_fim para todo m, logo T+ = T-:
      os lags negativos sao EXATAMENTE redundantes. Haugland e' o caso palindromo
      e por isso os 2N-1 lags colapsam para N valores efetivos.
  (b) Para construcao ASSIMETRICA (o cosseno: h_0=0.83, h_{N-1}=0.83 mas com
      fases diferentes ao longo do corpo), os lags negativos sao restricao REAL
      e ativa -- o cosseno tem lag ativo em k*/N = -0.257 em N=801.
  (c) Haugland com repara NAO e' exatamente palindromo (a quantizacao quebra
      a simetria em ~1e-6), e isso aparece: T+ - T- = 2e6 e nao 0.

**Regra:** o numero de restricoes EFETIVAS depende da simetria da construcao.
Contar 2N-1 lags e' o pior caso; para palindromo conta N. Isso explica por que
o prior art que trabalha com construcoes simetricas precisa de menos cortes e
por que o meu otimizador do L177 (que ignorou os negativos) explorou
assimetria: ele estava no espaco das NAO-palindromicas, onde os negativos valem.

## L193. Sobre a persona "Arquiteto do Impossivel": o que serve e o que e' risco

Auditando os exemplos da persona contra o que esta sessao mediu:

DEFEITOS (nao replicar)
  - Complexidade FABRICADA: "O(n k^2) em casos com estrutura motivica simples",
    "na pratica O(n^3) para instancias com estrutura topologica simples".
    Ninguem mediu. Numero sem medicao e' exatamente o que produziu o 0.0098 do
    L177 e o 0.390124 do L184 (este ultimo quase publicado).
  - Compactificacao via Calabi-Yau e "evolucao Wheeler-DeWitt" nao tem
    operacionalizacao verificavel. Nao da' para submeter ao verificador.
  - Homonimia perigosa: "topologia do espaco de solucoes" sugere homologia
    persistente, mas em C5 o objetivo e' maximo sobre INDICES (lags), nao sobre
    um espaco de solucao com estrutura metric. Nao ha filtraco natural.

O QUE SERVE (e foi usado nesta rodada)
  - "Mude o ESPACO, nao a descida": foi o que produziu 0.3923736 (de funcoes em
    [0,1] para sequencias balanceadas, L171).
  - "Identifique a premissa oculta": a premissa oculta real era que a borda alta
    importava (L190, refutada) e que 51 lags bastavam (L177, era 101).
  - Construir em vez de provar impossibilidade: aplicado.
  - A propria persona diz "nao e' um charlatan que vende solucoes magicas". Foi
    exatamente esse item que usei para cortar os outros.

**Regra:** admite-se mudanca de espaco, mudanca de objeto e mudanca de
representacao (todas verificaveis). Nao se admite complexidade nao medida,
analogia sem operacionalizacao, nem terminologia importada de outra area sem
que o objeto satisfaca as hipoteses dela.

## L194. rot4 e' IMPOSSIVEL para n=75 -- TEOREMA de orbita, nao obstaculo.
## E meu rct4 esta' errado: o controle pegou antes de eu reportar

**Achado limpo:** se S tem 2n pontos e simetria rot4 (rotacao de 90 graus), o
centro da grade e' ponto fixo e as demais orbitas tem tamanho 4. Logo |S| = 1+4k.
Para n impar, 2n ≡ 2 (mod 4), entao 2n = 1+4k e' IMPOSSIVEL.

    n=15  2n= 30  (2n-1)%4=1  rot4 IMPOSSIVEL
    n=65  2n=130  (2n-1)%4=1  rot4 IMPOSSIVEL
    n=73  2n=146  (2n-1)%4=1  rot4 IMPOSSIVEL
    n=75  2n=150  (2n-1)%4=1  rot4 IMPOSSIVEL

Isto EXPLICA um fato da literatura que eu nao sabia interpretar: Heule usa rot4
nos pares (70,72,76) e rct4 nos impares (65,67,69,71,73). **Nao e' preferencia,
e' aritmetica de orbita.** Medido, nao suposto.

**Meu rct4 esta' ERRADO, e o controle pegou.** Implementei "rot4 fora das duas
diagonais longas" e obtive UNSAT (`False`, nao `None`) em n=11 (0.6s), n=13
(3.8s), n=15 (15.4s). Mas 2n EXISTE nesses n ha' decadas. Minha restricao e'
forte demais ou mal definida -- rct4 real nao e' "pular as diagonais"; as
diagonais devem ser INVARIANTES sob reflexao, nao livres.

**Nao reporto UNSAT como resultado.** Regra 21: procurar num subconjunto e nao
achar nao prova nada; num subconjunto MAL-DEFINIDO prova menos ainda -- prova
que a minha definicao esta' errada.

**O gargalo real, medido:** sem simetria, n=10 0.1s / n=12 3.5s / n=15 192s
(~50x por passo). Com rot4, n=12 3.5s -> 0.2s (18x mais rapido). Mas rot4 morre
nos impares e rct4 esta' quebrado. Entao o caminho nao e' simetria: e' o
**custo da funcao-objetivo**.

**Diagnostico do score:** `score_vec` leva 15ms em n=75 (O(n^2 log n): 11k pares,
gcd, sort). Com 1M de movimentos isso e' 4 horas. Mas um movimento troca DOIS
pontos, e so' as retas por esses pontos mudam. Manter dicionario reta->contagem
e atualizar localmente custa O(#retas por celula) ~ 35 em n=75, ~100x mais
rapido. **Esse e' o proximo passo, e ele decide se n=75 e' alcancavel aqui.**

**Regra:** simetria e' o caminho obvio e eu fui atras dela primeiro; o gargalo
real estava no custo do objetivo. Medir o custo do score ANTES de escolher entre
simetria e completude teria economizado esta rodada.

**Custo:** ~8 min CPU. Arquivos: `verified/no3_sat_sim.py`, `verified/no3_rct4.py`.

## L194. O LIMITE CONTINUO EXISTE: 0.392373428 -- e o gap para Haugland NAO e' efeito de N finito

Pela primeira vez escrevi o problema CONTINUO que o discreto aproxima:

    P(t) = 2 int_0^{1-t} f(x)(1 - f(x+t)) dx        [lag +]
    N(t) = 2 int_0^{1-t} f(x+t)(1 - f(x)) dx        [lag -]
    mu(f) = max{ max_t P(t), max_t N(t) }

A janela 1-t e' o fator (1-k/N) do L171. NAO e' a versao toroidal (L181).

Familia fechada f(x) = 1/2 + A cos(2 pi x), 0<=A<=1/2. Medido:
    A=0.00 -> 0.499999500   (CONTROLE correto: 0.5)
    A=0.20 -> 0.459999580
    A=0.30 -> 0.409999680
    A=0.33 -> 0.392373428   <- OTIMO
    A=0.40 -> 0.409400524
    A=0.45 -> 0.428830242
    A=0.50 -> 0.452772764

CONVERGENCIA discreto -> continuo (A=0.33), verificador racional:
    N= 101: 0.392383075   diff 9.65e-06
    N= 201: 0.392369611   diff 3.82e-06
    N= 401: 0.392373722   diff 2.94e-07
    N= 801: 0.392373514   diff 8.63e-08
    N=1601: 0.392373470   diff 4.16e-08
    N=3201: 0.392373441   diff 1.26e-08
Monotono, 3 ordens de grandeza. **O 0.3923736 era o limite, nao artefato.**

VEREDITO DURO: mu_continuo(cosseno) = 0.392373428  e  Haugland = 0.380926853
(discreto em N=51). O gap +0.01145 NAO fecha refinando A nem theta, e NAO e'
efeito de N finito: e' a FAMILIA que esta' errada. Nenhuma familia de 1 modo
chega la'.

## L195. P(t) == N(t) e' TEOREMA para f palindromica -- e minha formula de P-N estava errada

Eu escrevi P(t)-N(t) = 1 - 2t - 2A sin(2 pi t)/pi. ERRADO. O codigo estava
certo; a algebra estava errada.

CORRETO:
    N - P = 2 int_0^{1-t} [f(x+t) - f(x)] dx
          = 2[ int_t^1 f(u) du - int_0^{1-t} f(x) dx ]
Para f = 1/2 + A cos(2 pi x):
    int_0^{1-t} f = (1-t)/2 - A sin(2 pi t)/(2 pi)
    int_t^1    f = (1-t)/2 - A sin(2 pi t)/(2 pi)      <- IDENTICAS
logo P(t) = N(t) para TODO t. Verificado por quadratura: diff 0.00000000 em
t=0.1/0.25/0.4, e a forma fechada de P concorda com a quadratura em 5.6e-17.

Este e' o L192 em forma continua, e fecha o ciclo:
    f palindromica  =>  P == N  =>  os 2N-1 lags colapsam em N efetivos.
NOSSA FAMILIA COSSENO E' PALINDROMICA. HAUGLAND TAMBEM E'.
Logo os dois usam o MESMO numero de restricoes, e a diferenca 0.3924 vs 0.3809
nao vem de explorar assimetria -- vem da escolha de f dentro das palindromicas.

**Regra:** quando o codigo concorda com a quadratura e discorda da "forma
fechada", a forma fechada esta' errada -- sempre. Nao reescrever o codigo antes
de refazer a algebra a mao.

## L196. A PERGUNTA ABERTA AGORA E' UM PROBLEMA VARIACIONAL LIMPO

Restringindo a palindromicas (o que ambas as construcoes fazem), C5 continuo e':

    min_f  max_{t in (0,1)}  P(t) = 2 int_0^{1-t} f(x)(1 - f(x+t)) dx
    s.a.   f(x) = f(1-x),  0 <= f <= 1,  int_0^1 f = 1/2

Estado medido:
    cosseno de 1 modo ............ 0.392373428  (limite continuo, L194)
    Haugland em N=51 ............. 0.380926853
    melhor upper publicado ....... 0.380855628

Haugland e' DISCRETO em N=51 e ja' vale menos que o limite continuo de qualquer
cosseno. Logo existe uma f palindromica melhor que qualquer cosseno, e o
problema acima e' o alvo correto -- nao "mais um otimizador sobre N", mas o
problema continuo diretamente.

**Regra:** quando uma familia parametrizada nao alcanca o valor de uma
construcao discreta pequena (N=51), o proximo passo nao e' aumentar o
parametro nem aumentar N: e' escrever o problema continuo e atacar a classe de
funcoes, nao o parametro.

---

## L85. MEDIDO COM GABARITO REAL: caminhos de 2 passos predizem propagacao de sinal entre neuronios SEM sinapse direta (AUC 0,6438 vs 0,5766 direto; 0,6033 dentro do estrato sem conexao)

Primeiro resultado desta sessao com **gabarito externo medido**, nao construcao
minha. Fecha a L84 com o teste que faltava.

### Dados
- **Atividade (gabarito)**: Randi et al. 2023, *Neural signal propagation atlas
  of C. elegans*, Nature 623:406-414. Obtido via pacote `wormneuroatlas`
  (PyPI, do proprio primeiro autor) -> `data/funatlas.h5` (18 MB, local).
  `wt/dFF` 300x300 = resposta medida; `wt/q` = q-valor FDR; `wt/occ1` = n obs.
- **Estrutura**: Cook et al. 2019 / OpenWorm c302 `herm_full_edgelist.csv`.
- **Casamento**: 4.641 arestas (2.949 quimicas + 1.693 eletricas) sobre os 300
  neuronios do atlas.
- **Custo total**: ~5 s de CPU. Nenhuma GPU.

### O placar (25.172 pares com observacao, 1.000 positivos = 4,0%)
```
preditor                          AUC      veredito
A^1  conexao direta ........... 0,5766     fraco
A^2  caminhos de 2 passos ..... 0,6438     prediz
grau (heuristica inicial) ..... 0,5537     fraco
CONTROLE rotulos embaralhados . 0,5042     moeda (metrica nao infla)

A^2 - A^1 = +0,0672
A^2 bootstrap 95% = [0,6269 ; 0,6611]      nao cruza 0,5 nem 0,5766
```

### O controle que decide (T1): o ganho NAO e' proxy de A^1
Se A^2 so' fosse "tem sinapse direta", a AUC dentro do estrato A^1=0 seria 0,5.
```
estrato                         n       positivos   AUC(A^2)
A^1 = 0 (SEM sinapse direta)   23.160    773 (3,3%)   0,6033   PREDIZ
A^1 = 1 (COM sinapse direta)    2.012    227 (11,3%)  0,5472   fraco
```
**O sinal esta' no estrato SEM conexao direta.** Isso reproduz exatamente a
afirmacao de Sale & Richardson 2026 -- "muitos neuronios respondem apesar de nao
receberem sinapse direta da celula estimulada" -- contra a atividade medida, sem
ajustar um unico parametro.

### Monotonicidade (T4): resposta e' dose-dependente em A^2
```
A^2 = 0      12.983 pares   305 positivos    2,35%
A^2 = 1       4.083 pares   155 positivos    3,80%
A^2 = 2-3     4.395 pares   217 positivos    4,94%
A^2 = 4-7     2.915 pares   250 positivos    8,58%
A^2 = 8-15      750 pares    66 positivos    8,80%
A^2 = 16+        46 pares     7 positivos   15,22%
```
Crescimento monotono de 6,5x entre A^2=0 e A^2>=16. Nao e' um degrau binario --
e' contagem, como o preditor prediz.

### Controles de grau (T5): A^2 nao e' so' "neuronio famoso"
```
grau de saida do estimulado ...... AUC 0,5051   moeda
grau de entrada do observado ..... AUC 0,5095   moeda
A^2 .............................. AUC 0,6438
```
Um neuronio com muitas conexoes nao e' mais provavel de propagar para qualquer
alvo. E' a **composicao** do caminho que importa.

### Via quimica vs eletrica (T3)
```
A^2 quimico ...................... 0,6101
A^2 eletrico (gap junctions) ..... 0,5801
restrito a A^1=0:
  quimico ........................ 0,5706
  eletrico ....................... 0,5505
```
Ambas contribuem; a quimica carrega mais. Nao ha' uma via unica.

### O que NAO fiz, e e' importante
- **Nao ajustei nenhum parametro.** Sem fit, sem treino. So' contei caminhos.
- Nao usei o `unc31` (mutante) nem o `wildcp` (conectoma completo) -- so' o `wt`.
- Nao testei coarsening (classes de celulas), que e' a segunda metade do paper.
- A AUC de 0,64 e' modesta em termos absolutos: predizer *quais* pares respondem
  continua sendo dificil. O ganho sobre o baseline e' o achado, nao o valor.

### Regra (a que eu levo desta)
**Um preditor barato pode superar a intuiçao obvia -- teste contra o gabarito
antes de teorizar.** "Neuronio conectado propaga sinal" parecia obvio e da'
AUC 0,5766. Contar caminhos de 2 passos, que ninguem chamaria de mecanismo,
da' 0,6438. E o ganho esta' justamente onde a intuicao falha: nos pares sem
conexao alguma.

Custo de achar isso: 5 s de CPU e um download de 18 MB. Custo de nao testar:
a L84 teria ficado como "impossivel" quando a versao falsificavel era barata.

### A ligacao com a linha anterior (nao e' coincidencia)
A condicao "sem 2x2 de 1s" dos cap sets / Zarankiewicz (L78/L79) e'
**literalmente** "A^2 sem entrada >= 2". O preditor que funciona no cerebro real
mede a mesma quantidade que eu estava extremizando em problemas combinatorios.
As duas linhas se encontraram por baixo.

## L195. Score incremental: 2,0 ms/troca em n=75 (7,5x o vetorizado). Mas a
## primeira versao era 100% errada E mais lenta -- a auditoria pegou as duas

L194 concluiu que o gargalo e' o custo do objetivo, nao a simetria. Implementado.

**TENTATIVA 1 -- descartada, medida, e o resultado e' instrutivo:**
    n=10  inc=   0  ref=  204  FALHA | 300 movs: 300 divergencias,  758 us/mov
    n=75  inc=   0  ref=132349  FALHA | 300 movs: 300 divergencias, 52515 us/mov
  **300 de 300 divergencias**, score NEGATIVO (-25, -5322), e **MAIS LENTO** que
  o vetorizado (52ms vs 15ms). O `reconstroi` usava um truque com objeto `sub`
  compartilhando dicts; nunca funcionou. Se eu tivesse medido so' "ficou mais
  rapido" ou so' o valor inicial, teria reportado um bug mais rapido.

**TENTATIVA 2 -- correta:**
    n=10  inc0=   204  ref0=   204  OK | 200 movs: 0 divergencias
    n=15  inc0=   819  ref0=   819  OK | 200 movs: 0 divergencias
    n=30  inc0=  7714  ref0=  7714  OK | 200 movs: 0 divergencias
    n=51  inc0= 40425  ref0= 40425  OK | 200 movs: 0 divergencias
    n=75  inc0=132349  ref0=132349  OK | 200 movs: 0 divergencias
  **0 divergencias em 1000 movimentos**, score exato em todos os n.

**O que viabiliza (o ponto matematico, nao o truque de codigo):** a chave
normalizada (dx,dy,c) e' SIMETRICA -- chave(p,q)==chave(q,p) -- porque a
normalizacao de sinal canonico remove a ordem. Isso permite manter
`reta -> conjunto de pontos` como estrutura unica, sem duplicar.

**Medido depois, separando o custo de auditoria:**
    construcao do estado n=75: 0.13s (5701 retas)
    troca ida-e-volta:          2.0 ms   <-- 2 ms por troca, nao 51
  Os 51ms/mov da tabela acima INCLUEM o `score_completo` de auditoria chamado a
  cada movimento. **O incremental real e' 2,0 ms; o vetorizado era 15 ms.**
  Ganho 7,5x, nao 100x como eu estimei em L194 -- mas confiavel, que importa mais.

**Correcao da minha propria estimativa:** eu disse em L194 "~35 retas por
celula, ~100x mais rapido". Medido: **76 chaves por ponto** e ganho de 7,5x.
A estimativa de retas-por-celula estava 2x baixa e o ganho 13x alta. Estimativa
de complexidade sem medicao erra por ordem de grandeza -- de novo.

**Estado de viabilidade de n=75 (o que a medicao permite afirmar):**
    2,0 ms/troca  ->  500 trocas/s  ->  30k trocas/min  ->  1,8M trocas/hora
  Recozimento precisa de ~10^6-10^7 avaliacoes para n=75. Isso e' 1-6 horas.
  **n=75 e' alcancavel nesta maquina por busca**, sem GPU e sem cluster. E' o
  primeiro numero desta linha que diz "cabe", e ele vem de medicao, nao de fe.

**Regra:** ao trocar um componente por uma versao "mais rapida", audite a
CORRECAO a cada passo e meca o custo SEM o auditor no caminho. A primeira
versao deste score era 100% errada E mais lenta; so' a auditoria por movimento
revelou as duas falhas ao mesmo tempo.

**Custo:** ~10 min CPU. Arquivo: `verified/no3_incr.py`.

## L194. Teto LP de cobertura = cota de esfera. Nao ha relaxacao a ganhar.

Construi `lp_bound.py`: relaxacao LP do set cover de cobertura, dual
`max 1'y s.t. A^T y <= 1, y>=0`, com o ponto dual reconstruido como RACIONAL e
viabilidade checada em aritmetica exata (Fraction) -- porque float nao e' prova.

MEDIDO nos controles (K exato conhecido):
    K_2(4,1)=4   LP=3.200000 = 16/5  esfera=4
    K_2(5,1)=7   LP=5.333333 = 16/3  esfera=6
    K_3(4,1)=9   LP=9.000000         esfera=9
    K_3(5,1)=27  LP=22.090909        esfera=23
    K_4(4,1)=24  LP=19.692308        esfera=20

O LP EMPATA com a cota de esfera em todos os cinco. Isso e' exatamente o que a
teoria manda (a cota de esfera e' o ponto dual uniforme y_v = 1/|bola|) e o
resultado e': **a relaxacao LP do set cover de cobertura NAO tem folga sobre a
cota de esfera**. Nao existe ganho a extrair ali -- nem por mais orcamento, nem
por melhor solver.

Consequencia para K_4(6,1): esfera = 4096/19 = 215.6 -> 216. O LP nao passa
disso. Os 228 da tabela de Keri (letra y = improved sphere-covering) e os 216 da
cota simples NAO vem de LP de set cover: vem de uma arquitetura de certificado
DIFERENTE. Confirma a regra 11b por medicao, nao por leitura.

**Regra:** antes de investir num certificado, resolva a relaxacao e compare com o
teto conhecido. Se empatar com uma cota elementar, o certificado nao tem poder e
o gap e' estrutural. LP de set cover em cobertura de codigos e' o caso onde isso
acontece -- e' o piso, nao o instrumento.

## L195. Gerador que nao redescobre a construcao classica nao pode reportar fracasso

`qary_lns.py` partindo do VAZIO em K_4(6,1) M=255: 14 processos x 900 s
(3,5 h CPU), melhor = 308 palavras descobertas. Registrei como negativo -- e
estava ERRADO registrar assim: 256 e' CONSTRUTIVEL pela regra de comprimento
sobre K_4(5,1)=64. Um gerador que nao acha 256 a partir do vazio esta' medindo o
proprio defeito, nao a parede do problema.

Controle que faltava e agora existe: `hamming_lift.py` constroi GF(4), o codigo
de Hamming quaternario (|C_5|=64, PERFEITO: 1024/64 = 16 = 1+5*3) e o lift
C_6 = C_5 x GF(4) com 256 palavras. Verificado por forca bruta pura: cobre F_4^6
inteiro. **K_4(6,1) <= 256 confirmado por construcao.**

Ataque a 255 a partir dessa semente (12p x 240 s): os 12 processos travam em
EXATAMENTE 15 descobertas. Nao e' orcamento -- e' pico isolado (regra 15c).

**Regra:** o controle do gerador NAO e' "roda e ve se acha". E' "roda e ve se
redescobre o otimo conhecido". Se nao redescobre, o numero no alvo e' ruido.

## L196. Minha previsao teorica errou por 4 -- e a medicao deu o mecanismo certo

Previ: removendo (c0,a0) de C_6, as 19 palavras descobertas seriam TODAS
irreparaveis (nenhuma outra palavra do codigo as cobriria), logo 255 impossivel
"por perfeicao". MEDIDO: 4 das 19 sao recobertas.

Mecanismo correto: a fibra {c0} x GF(4) tem 4 palavras; removida uma, as outras 3
cobrem as 4 (cada (c0,b) esta' a distancia 1 de (c0,b')). As outras 15 --
(w,a0) com d(w,c0)=1 nas 5 primeiras coords -- ficam descobertas, e para elas o
argumento de perfeicao VALE: com b=a0 exigiria c' em C_5 a distancia 1 de w,
impossivel porque as bolas de C_5 particionam F_4^5.

**Regra:** a parte do argumento que eu acertei (as 15) e a que eu errei (as 4)
tem a mesma aparencia de rigor. Um argumento correto em 79% dos casos e' um
argumento errado. Contar as classes antes de enunciar o lema -- e checar cada
classe separadamente, como manda a L19.

## L204. GERACAO DE RESTRICOES FUNCIONA: 0.392415422 -> 0.381330143 (96,5% do gap fechado)

O metodo que faltava. Formulacao:
    variaveis (h, mu):  min mu  s.a.  O_k(h) <= mu  para k em K,
                        sum h = N/2,  0 <= h <= 1
K comeca com o lag mais violado e cresce com TODOS os violadores a cada rodada;
guarda-se o melhor ponto REAL (nao o mu da restricao) porque SLSQP devolve pontos
que violam as proprias restricoes que declarou.

GANHO MEDIDO (N=51, verificador racional exato):
    cosseno A=.33        0.392415422  ->  0.381330143   (-0.01109)
    cosseno theta=2      0.392415422  ->  0.381330143   (-0.01109)
    degrau 25/25         0.980392157  ->  0.381158200   (-0.59923)
Haugland = 0.380926853; recorde = 0.380855628.
O gap residual e' +4.03e-04 (era +0.01149). **96,5% do gap fechado em uma
mudanca de METODO, sem mudar familia, sem mudar N.**

Verificacao racional do 0.381330143: 0.381330246 (lag*=-14), div 1.0e-07.

Esclarecimento sobre o L164 (objecao tipo Remez):
    Remez CLASSICO exige alternancia de sinal em K+2 pontos. C5 tem O_k >= 0
    sempre, logo nao ha alternancia -- objecao valida.
    Geracao de restricoes ONE-SIDED e' outra coisa: todas as restricoes ativas
    tem o mesmo sinal (mu - O_k >= 0). Nao precisa de alternancia.
    A objecao do L164 estava certa para o metodo errado. Registrada a distincao.

## L205. HAUGLAND NAO E' MOVEL -- agora com 12 multistarts, nao 154 partidas cegas

Teste definitivo com geracao de restricoes, 12 sementes (haugland, const, degrau,
6 ruidos, 3 fourier), todas reparadas para sum = N/2:

    haugland     0.380926853  -> 0.380926853  (+0.0000000)   |K|=38
    const 0.5    0.500000000  -> 0.500000000  (+0.1190731)   <- OTIMO, nao bug
    degrau 25/25 0.980392157  -> 0.381158200  (+0.0002313)
    fourier0     0.478882652  -> 0.381033022  (+0.0001062)   <- melhor nao-Haugland
    ruido4       0.514369689  -> 0.381083766  (+0.0001569)
    ...
    partidas abaixo de Haugland: 0/12

Haugland e' ponto FIXO do metodo (K=38 lags ativos, zero violadores) e nenhuma
das outras 11 sementes chega la'. Piso do metodo em ~0.38103.

IMPORTANTE (evita conclusao falsa): h = 0.5 constante e' ponto FIXO DE QUALQUER
otimizador local porque o gradiente de max_k O_k em h constante e' constante em
toda coordenada -- a restricao de massa mata o passo. Isso NAO significa que 0.5
seja otimo (nao e': Haugland da' 0.3809). Significa que 0.5 e' uma armadilha
para metodos de gradiente. Registrar como limitacao do metodo, nao do problema.

## L206. A ESTRUTURA DO OTIMO: empilhar lags ativos, nao equalizar todos (L178 quantificado)

Medido (# lags com O_k dentro de 1e-9 do maximo, de 2N-1 = 101):

    construcao        bound         #ativos   lags ativos positivos
    Haugland          0.380926853     38      k = 2..18, 20, 21  (plato)
    cosseno A=.33     0.392415422      2      k = 13
    onda quadrada     0.475519486      2      k = 16
    ruido0..5         0.493..0.517     1      (um lag dominante)
    linear taper      0.530622745      1      -

CORRELACAO DIRETA: bound menor <-> MUITOS lags empatados no maximo.
Racional: por L155, sum_k O_k = N/2 (conservacao). Minimizar o maximo com soma
fixa OBRIGA a espalhar. Quem tem 1 lag grande esta jogando fora o orcamento;
quem tem 20 lags iguais usa o orcamento inteiro.

REINTERPRETACAO DO L178 (que dizia "equalizar e' pior"):
    logsumexp falha porque empurra TODOS os 101 lags para cima, inclusive os 80
    que devem ficar pequenos (a soma e' fixa: subir os pequenos forca subir o
    maximo tambem).
    O otimo equaliza uma JANELA ESCOLHIDA (aqui k=2..21), nao o conjunto inteiro.
    A conclusao do L178 estava certa e o diagnostico estava incompleto: o problema
    nao e' equalizar, e' equalizar o conjunto errado.

## L207. O QUE FALTA: o otimo exige JANELA DE PLATO, e nenhuma familia nossa tem uma

Haugland tem plato em k=2..21: 20 lags EXATAMENTE iguais. Isso e' um sistema de
19 equacoes (O_3=O_2, ..., O_21=O_2) que a construcao dele satisfaz por desenho.
Nenhuma familia parametrizada nossa (cosseno, ruido filtrado, longa, taper,
poly/trig/explog/bessel, multifatorial) tem essa propriedade -- todas tem 1-2
lags dominantes. Por isso todas param em 0.392-0.53 e so' a dele chega a 0.3809.

A pergunta certa agora NAO e' "otimize mais": e' **qual e' a classe de f cujo
perfil O_k tem um patamar de largura W centrado em k0?** Haugland fixa W = 20,
k0 = 11.5, N = 51 (W/N = 0.39, k0/N = 0.23).

Objetivo formulado (continuo, palindromico -- L196):
    achar f tal que P(t) = m constante em t em [t_lo, t_hi], com P(t) <= m fora.
Isso e' uma equacao integral de primeira especie (desconhecida f, dado o
patamar), nao um problema de minimax. Tipo diferente: de otimizacao para
inversao.

**Regra:** quando o otimo tem um patamar de restricoes ativas, o problema deixa
de ser "minimize o maximo" e passa a ser "resolva o sistema que torna as
restricoes iguais". Mudar para essa formulacao e' o passo.

---

## L86. ACHADO NOVO (com controle): normalizar A^2 por (grau_i * grau_j) bate A^2 puro -- AUC 0,6594 vs 0,6438, sobrevive a bootstrap pareado, Bonferroni e split-half

A L85 reproduziu o paper (2 passos > 1 passo). Esta licao e' o passo seguinte:
**entre 9 variantes testadas, uma venceu, e ela sobreviveu aos controles que
descartam comparacao multipla.**

### O placar completo (25.172 pares, 1.000 positivos)
```
preditor                                  AUC      delta vs P0
P0  A^2 (baseline L85) ................ 0,6438      --
P1  A^2 / grau do intermediario ....... 0,6524    +0,0086
P2  A^2 ponderado por sinapses ........ 0,6377    -0,0061
P3  min(A^2[i][j], A^2[j][i]) ......... 0,6292    -0,0146
P4  A^2 / (grau_i * grau_j) ........... 0,6594    +0,0156   <-- VENCE
P5  -distancia BFS .................... 0,6409    -0,0029
P6  A^3 (3 passos) .................... 0,6339    -0,0099
P7  (I+A)^2 difusao 1+2 ............... 0,6491    +0,0053
P8  A^2 - A^3 ......................... 0,3684    -0,2754   <-- inverso!
```
No estrato sem conexao direta (A^1=0, n=23.160), P4 da **0,6174** vs P0 0,6033.

### Por que 9 preditores exigem correcao
Testar 9 coisas e reportar a melhor **garante** achar "melhor" mesmo se tudo for
ruido. Procedimento aplicado:
```
bootstrap PAREADO (B=2000, mesmos pares, diferenca P4-P0):
  delta 95% = [+0,0094 ; +0,0222]      nao cruza zero
  P(delta <= 0) = 0,0000
  alfa Bonferroni para 9 testes = 0,0056 -> p empirico 0,0000 PASSA

split-half (escolher numa metade, confirmar na outra):
  vencedor no TREINO : P4 norm  AUC 0,6679
  no TESTE           : P4 norm  AUC 0,6518  (+0,0120 sobre P0 no teste)
```
O vencedor escolhido em metade dos dados **mantem o ganho** na metade que nao
foi usada para escolhe-lo. Nao e' seleçao.

### O que P4 diz, em palavras
`A^2[i][j] / (grau_i * grau_j)` -- contar caminhos de 2 passos **e dividir pelo
produto dos graus**. Isto e' exatamente a **probabilidade de colisao** de duas
caminhadas aleatorias: se eu saio de i e ando aleatoriamente, e saio de j e ando
aleatoriamente, qual a chance de nos encontrarmos depois de 1 passo cada?

Leitura: o que prediz propagacao medidad nao e' "quantos caminhos existem", e'
**"quantos caminhos existem ACIMA do que o grau desses dois neuronios faria
esperar"**. Dois neuronios de grau 60 com 20 caminhos em comum sao MENOS
noticia que dois de grau 5 com 20 caminhos em comum.

### P8 invertido e' o achado mais estranho
`A^2 - A^3` da' AUC **0,3684** -- prediz na direcao OPOSTA com forca comparavel
ao A^2 na direcao certa (0,3684 e' 0,6316 espelhado). Ou seja: pares onde ha'
muito caminho de 3 passos **mais** que de 2 respondem MENOS. Consistente com
"proximidade importa e decai rapido" -- mas nao investiguei o mecanismo.

### Honestidade sobre o tamanho
+0,0156 de AUC e' ~2,4% de ganho relativo. **Nao e' revolucao.** E':
- menor que o ganho de A^2 sobre A^1 (+0,0672), que ja' era incremental;
- obtido sem nenhum parametro ajustado, sem treino, sem GPU;
- e' o tipo de resultado que o contrato de verificacao permite afirmar sem medo:
  barato de checar, deterministico, e passou por todos os controles.

Se o criterio fosse "descobrir algo importante", isso nao basta. Se o criterio
e' "nao afirmar nada que nao sobreviva a controle", passa inteiro.

### Regra
**Sempre que escolher o melhor entre k candidatos, reporte o bootstrap PAREADO
da diferenca e o split-half.** AUC isolada de 9 testes nao significa nada; o
intervalo da diferenca nos mesmos pares significa. E o split-half e' o unico
teste que simula honestamente "eu nao vi estes dados quando escolhi".

## L197. Cota inferior de cobertura: LP = esfera e' PROVADO, e a rigidez de 1-swap explica o plato

Fechamento do arco K_4(6,1).

(1) O LP do set cover NAO pode dar mais que a esfera. Prova em uma linha: o ponto
uniforme y_v = 1/V e' viavel no dual (cada soma <= |bola|/V = 1), logo LP >= |F|/V
sempre. Medimos IGUALDADE em todos os casos (4096/19 = 215.578947 exato; K_2(4,1)
16/5; K_2(5,1) 16/3; K_3(5,1) 22.0909; K_4(4,1) 19.6923). Logo a relaxacao LP do
set cover e' o PISO da tabela, nao o instrumento. Nenhum orcamento muda isso.

(2) O lower 228 da tabela de Keri vem de "sphere covering bound melhorado"
(Blokhuis-Lam / van Wee: contagem de excesso sobre pares de bolas). NAO e'
reproduzivel com a bancada atual: exige contar pares de esferas com excesso,
o que e' um LP cuja relaxacao ja' medimos saturar. Registrado como aberto.

(3) RIGIDEZ DE 1-SWAP, agora medida: removendo uma palavra de C_6, sobram 15
buracos reais; o minimo de palavras que os recobre e' 5 -- e o otimo e' EXATAMENTE
os 5 vetores unitarios e_1..e_5 (cada e_i cobre os 3 buracos da coordenada i).
Consequencia: 1-swap custa |C| - 1 + 5 = 260 > 256. O lift e' otimo local
ESTRITO sob 1-swap, e isso explica por que os 12 processos travaram em 15: nao
ha gradiente de 1-swap, e a vizinhanca de k-swap so' piora (k=1 ja' custa +4).
O plato de qualquer busca local sobre o lift e' ESTRUTURAL, nao de orcamento.

(4) MINHA HIPOTESE REFUTADA: eu supunha que nenhuma palavra cobriria >=2 buracos
(logo 15 buracos -> 15 palavras -> 270). MEDIDO: 15 palavras cobrem 3 cada, 90
cobrem 2, 45 cobrem 1, 3945 cobrem 0. A previsao estava errada por um fator 3.
Registrado porque o mecanismo certo (minimo 5, vetores unitarios) so' aparece
depois de refutar a previsao.

**Regra:** relaxacao LP de set cover satisfaz LP >= cota elementar e a medicao de
igualdade encerra o eixo. Quando a tabela tem um bound de "excesso", o trabalho
e' caro e a arquitetura do certificado muda (contagem de pares), nao o solver.

## L198. Busca local em objeto com 1-swap rigido: o plato nao e' escassez

Medido: 12 processos, 240 s cada, partindo do lift verificado, todos travam em
exatamente 15 descobertas; e 1-swap custa 260 > 256 (L197). O plato tem assinatura
de pico isolado (regra 15c): toda vizinhança de 1-swap e' estritamente pior.
Sintoma a procurar antes de gastar CPU: os processos convergem para o MESMO
numero de descobertas e esse numero e' explicavel por uma contagem. Se sim,
mude de OBJETO (construcao algebrica), nao de parametro de busca.

## L199. Instrumento que empata com o teto elementar nao e' instrumento

Auditoria da bancada de cotas:
  - `lp_bound.py` (LP do set cover, ponto dual racional, viabilidade exata):
    empata com a cota de esfera em 5/5 controles e no alvo. Sem folga.
  - cota de esfera: 216 no alvo.
  - tabela de Keri: 228 (letra y) .. 256 (trivial).
  - construcao verificada: 256 (Hamming quaternario x GF(4)).
O gap que trava a tabela e' 216 -> 228, e o LP nao alcanca nem 217.
Nao reivindico nada aqui: os tres numeros sao da literatura e o meu unico
numero novo -- 260 no 1-swap -- e' analise de vizinhanca, nao bound.

**Regra:** se o seu instrumento reproduz o bound elementar e para ali, ele nao
tem autoridade. O que se entrega ao repositorio e' a prova de que ele para ali.

## L196. CEGAR lazy e' PIOR que CNF saturado: 10s vs 0.1s em n=10. O fato
## medido que o motivava e' verdadeiro, e mesmo assim a ideia falha

**O fato medido (este vale, e e' bonito):** em n=75, de **5701 retas ricas**,
apenas **2 estao violadas** na solucao inicial -- **0.04%**.

    n=20  retas= 421  violadas=2  (0.48%)
    n=30  retas= 931  violadas=2  (0.21%)
    n=51  retas=2653  violadas=2  (0.08%)
    n=75  retas=5701  violadas=2  (0.04%)

**A inferencia que eu fiz:** se so' 2 retas importam, gerar as 5701 e' desperdicio
-> use CEGAR (resolve abstrato, adiciona so' as violadas, repete).

**MEDIDO -- a inferencia estava ERRADA:**
    n=10  CEGAR SAT_VALIDO em **163 iteracoes**, 10.1s  (CNF saturado: 0.1s)
    n=15  CEGAR **ESGOTOU 300 iteracoes**, 145.1s         (CNF saturado: 2.2s)

CEGAR e' **100x mais lento** em n=10 e nao termina em n=15.

**POR QUE (mecanismo, e e' a licao):** "2 retas violadas" e' propriedade da
solucao INICIAL, nao do processo. Cada iteracao o solver devolve uma solucao
diferente, que viola OUTRAS 2 retas. O CEGAR vira uma caminhada: 2 retas por
iteracao, 5701 retas para cobrir -> centenas de iteracoes, cada uma pagando um
solve completo. O CNF saturado paga a construcao UMA vez e deixa o CDCL aprender
as interacoes entre restricoes, que e' justamente onde esta' a forca do solver.
**Aprendizado do CDCL > aprendizado do meu laco externo.**

**A licao metodologica:** um fato verdadeiro ("so' 2 violam") nao autoriza a
inferencia ("entao gere so' 2"). O fato descreve o PONTO DE PARTIDA; a
inferencia supunha que o processo se comporta como o ponto de partida. Entre
os dois ha' o solver, que e' o sistema dinamico de verdade.

**Correcao do conselheiro (IAS, deepseek-v4-pro):** ele recomendou
"encoding sequencial (Sinz) em vez de pairwise" e "geracao lazy". Medido:
  (a) sequencial -- **eu JA' usava** `EncType.seqcounter` (Sinz). A recomendacao
      estava baseada em suposicao sobre meu codigo, nao em leitura. Nao muda nada.
  (b) lazy -- testado, **100x pior** (acima).
  O que ele acertou e nao testei ainda: lex-leader sobre rot2 e reparo de
  quase-solucao. O que ele acertou e eu confirmei: lifting 3x nao funciona
  (colinearidades entre blocos), e nao ha' construcao fechada conhecida.

**Regra:** quando um conselheiro (humano ou LLM) da uma recomendacao baseada em
como ele ACHA que seu codigo esta', verifique o codigo antes de implementar. E
quando voce mesmo deriva uma otimizacao de um fato medido, o fato medido
descreve o estado inicial -- meca o processo, nao o estado inicial.

**Custo:** ~12 min CPU. Arquivo: `verified/no3_cegar.py`.

## L200. Comissao IAS: uma sugestao checavel, duas armadilhas, e a estrutura real do lift

Consultei a comissao (deepseek-v4-pro-0813) sobre o lower bound de K_4(6,1).
Resposta de 46 linhas, honesta em 3 dos 4 pontos ("nao sei" onde nao sabia).
Triagem por checagem, nao por confianca:

(1) APROVEITAVEL e correto: o LP do set cover e' o PISO e a arquitetura que o
    supera e' o metodo do EXCESSO (van Wee / Blokhuis-Lam). Confirmado por minha
    propria medicao independente: o lift tem excesso E = 256*19 - 4096 = 768,
    contra E = 8 da cota de esfera em 216. Excessos medidos nos controles:
        K_3(4,1)=9   V*K=81  - 81  = 0   (PERFEITO)
        K_4(5,1)=64  V*K=1024 - 1024 = 0  (PERFEITO)
        K_3(5,1)=27  V*K=297 - 243 = 54
        K_2(4,1)=4   V*K=20 - 16   = 4
        K_4(6,1)=256 V*K=4864 - 4096 = 768
    A estrutura medida do lift: distribuicao de multiplicidade {1: 3840, 4: 256}.
    3840 palavras cobertas UMA vez (3840 = 6*640) e 256 cobertas QUATRO vezes
    -- e as 256 sao exatamente o proprio codigo (as palavras de C_6 sao cobertas
    por si mesmas e pelas 3 outras da mesma fibra {c}xGF(4): multiplicidade 4).
    O excesso 768 = 256*3 e' a assinatura das fibras de tamanho 4.

(2) ARMADILHA da comissao, refutada por aritmetica: ela propos o mecanismo
    "V=19 e' impar e Sigma_1 tem 18 pontos, media 18/2 nao inteira, logo excesso
    >= 1 e K >= 217". FALSO em duas contas: 18/2 = 9 e' inteiro, e 216*19 = 4104
    deixa excesso 8, nao 1. O argumento de paridade nao produz 217. Registrado
    porque soa rigoroso e nao fecha -- exatamente a assinatura da L196.

(3) ARMADILHA de instrumento: MILP exato (HiGHS, 4096 binarias, time_limit 420 s)
    devolveu 1448 palavras com dual bound 0.0. Nao e' um solve incompleto util:
    e' um instrumento sem autoridade nessa escala, como o LP foi na L194/L199.
    Nao registrar 1448 como nada -- registrar que a formulacao MILP nao serve.

(4) ABERTO e correto: o lower 228 vem de "sphere covering bound melhorado" e nao
    e' reproduzivel nesta bancada. Confirmado pelos dois lados (minha leitura da
    fonte TU/e e a comissao). Fechado como custoso, nao como impossivel.

**Regra:** a comissao serve para nomear ARQUITETURAS (o metodo do excesso) e para
marcar honestamente "nao sei"; nao serve para numeros. Todo numero vindo dela
passa por aritmetica exata antes de entrar no ledger. Aqui: 1 aproveitado,
1 refutado, 1 sem autoridade, 1 aberto.

## L197. Reparo em vizinhanca NAO fecha: SAT devolve "solucao" que viola retas
## FORA da vizinhanca. Terceira ideia de conselheiro refutada por medicao

**Desenho:** recozimento chega a 2-10 triplas; fixa quase tudo, deixa livre so'
as linhas das celulas violadas (+-raio), e resolve SAT com at-most-2 apenas nas
retas violadas.

**MEDIDO (n=10,12,15,20; raio 0,1,2,3):**
    n=10 viol=1  -> SAT em 0.0s, **verificador INVALIDO** em todos os raios
    n=12 viol=3  -> SAT, INVALIDO em todos os raios
    n=15 viol=5  -> SAT, INVALIDO em todos os raios
    n=20 viol=10 -> SAT, INVALIDO em todos os raios
  **0 de 16 configuracoes fecharam.** O SAT "resolveu" 16 vezes e nenhuma era
  solucao.

**POR QUE (mecanismo, e e' o mesmo erro do L196 em forma nova):** ao fixar os
pontos fora da vizinhanca e restringir at-most-2 so' as retas JA' violadas, eu
dei ao solver a liberdade de criar retas violadas NOVAS que atravessam a
vizinhança e os pontos fixos. O SAT as satisfaz porque elas nao estao no CNF.
**O CNF descreve um problema MAIS FRACO que o original; satisfaze-lo nao e'
resolver o original.** O verificador independente e' o que impede isso de virar
"resultado" -- 16 vezes.

**Regra (a mesma, terceira vez):** qualquer reducao que remova restricoes
precisa que o verificador rode sobre o OBJETO INTEIRO, nao sobre a reducao. E
"SAT" nunca e' resultado: e' candidato. Nesta linha o verificador rejeitou
3 bugs de score (L191), 1 score incremental errado (L195), 1 UNSAT falso de
rct4 (L194) e agora 16 "solucoes" de reparo.

**Onde isto deixa o alvo n=75 -- numeros, nao sensacao:**
    CNF saturado + rot2 (medido): n=15 2.2s | n=20 91.7s  (~40x por passo)
    sem simetria:                 n=15 192s  (rot2 da' 87x em n=15)
    orcamento desta maquina:      ~10^4 s por rodada noturna
  Extrapolando 40x/passo a partir de n=20: n=25 ~1h, n=30 ~40h, **n=75 fora**.
  Nem rot2 (2x de reducao de orbitas, medido por Burnside: 2813 de 5625) nem
  nenhuma classe de D4 (maximo 4x) muda o expoente. **A simetria nao resolve a
  escala; ela multiplica por uma constante.**

**O que a medicao autoriza dizer:** com SAT + este encoding, n=75 nao e'
alcancavel nesta maquina. Nao e' "falta orcamento" -- e' o expoente. As tres
ideias testadas hoje para derrubar o expoente (CEGAR, reparo, simetria) falharam
ou deram ganho constante. Isso e' um diagnostico fechado por medicao, e e' o
resultado honesto da rodada.

**Custo:** ~8 min CPU. Arquivo: `verified/no3_reparo.py`.

## L201. van Wee: instrumento calibrado, forma simples fraca (36, nao 228)

Implementei a cota de excesso de van Wee em `vanwee.py`, e o que importa e' o
que a calibracao revelou -- inclusive sobre os meus proprios bugs.

CALIBRACAO (caso perfeito, resposta conhecida = excesso 0):
    q=3,n=4 Hamming: |C|=9, V=9, cobriu=True, soma1=soma2=9, excesso=0. PASS.
A identidade `soma1 = sum_c |B_R(c) cap B_1(x)|` e `soma2 = sum_r a_r N(r)`
fecha EXATA. O instrumento mede o que diz medir.

NO ALVO (lift C_6, 256 palavras):
    a_r de x a distancia 1: {1:1, 2:9, 3:34, 4:74, 5:93, 6:45}
    soma1 = soma2 = 22, excesso em B_1(x) = 3, multiplicidade total = 768
    N(y) = 15 em 256 pontos (codewords) e 18 em 3840 pontos
    van Wee: N(y) <= |C|/2 = 128. Medido max 18. FOLGA enorme.
    Cota resultante: |C| >= 2*18 = 36. INUTIL (esfera ja' da 216).

POR QUE A FORMA SIMPLES NAO CHEGA EM 228: a desigualdade de van Wee aperta so'
quando N(y)/|C| -> 1/2, isto e', quando o codigo e' quase perfeito. Nossa
construcao tem N/|C| = 18/256 = 0.07. O Teorema 9 do artigo (que da' o 228) nao
e' esta desigualdade: e' um LP sobre a distribuicao `a_r` com as restricoes de
tipo exatas, maximizando o tamanho do codigo fracionario. Implementei a
desigualdade pontual, nao o LP. Registrado como ABERTO com o caminho nomeado.

BUGS MEUS NESTA RODADA, todos pegos por checagem interna (o que funcionou):
1. `hamming_code` com lista de pontos projetivos errada: usei (1,0),(0,1),(1,a)
   a em 0..q-2, que repete (1,0) e omite (1,q-1). Correto: (0,1) mais (1,a) para
   a em F_q -- exatamente q+1 colunas.
2. Usei aritmetica mod 4 para q=4, que NAO e' corpo. GF(4) precisa de tabela.
   Sintoma: excesso -4 (negativo), impossivel.
3. Mascara de vizinhanca com OR das coordenadas iguais -- da' densidade 0.82 em
   vez de 0.0046. `d(x,y)<=1` e' concordar em >= n-1 coordenadas (soma), nao OR.
4. Faltava a diagonal na mascara (distancia 0 <= 1).

**Regra:** a calibracao no caso perfeito pegou tres dos quatro bugs porque o
valor esperado era ZERO e qualquer erro virava numero diferente de zero. Onde o
valor esperado e' zero, o instrumento e' auditavel ate' o ultimo digito.

## L202. A ponta solta da L200: `wc -l` mentiu, e o flint nao falhou

Na L200 registrei "flint-v1.1-free produziu 0 bytes (falha silenciosa)". FALSO.
O `wc -l` rodou ENQUANTO o arquivo era escrito. O arquivo tem 7564 bytes e 201
linhas, e trouxe material util: o Teorema 9 de van Wee e a legenda da tabela de
Keri confirmando que `y = improved sphere-covering bound`.

O que o flint fez de errado: quebrou a regra TEXT-ONLY e foi ler o PDF e a tabela
em disco. Mas o conteudo recuperado foi exatamente o que faltava para nomear o
mecanismo do 228.

**Regra:** antes de registrar falha de um processo em background, conferir o
TAMANHO do arquivo e o exit code real, nao a contagem de linhas lida no meio da
escrita. E: `wc -l` em arquivo de saida de LLM mede quebras de linha, nao
conteudo -- uma resposta inteira em um paragrafo da' 0.

---

## L87. CORRECAO DE METODO: meu teste de rewiring tinha o NULO ERRADO -- preservava grau mas alterava o numero de arestas. O z=+86 em C4 sobrevive, mas por outra razao

Antes de qualquer numero novo: **o nulo que eu construi estava quebrado** e isso
afeta a interpretacao das L85/L86.

### O defeito
`herm_full_edgelist.csv` tem 7.379 linhas: 4.681 quimicas + 2.698 eletricas.
Eu montei um grafo DIRIGIDO `A[i][j]=1` sobre os 300 neuronios do atlas. Isso
produz **3.995 arestas** e **4.641 arcos** -- os numeros nao fecham porque:
- 48 linhas tem `Source == Target` (auto-lacos), descartadas;
- arestas eletricas (gap junctions) sao simetricas: entram como (i,j) e (j,i)
  quando escritas como duas linhas, ou como uma linha so' dependendo do arquivo;
- 1.296 arcos saem dos 300 neuronios do atlas (conectoma tem ~448 celulas).

### O erro que importa
No `rewire()` eu removia arestas com `S.discard((a1,b1))` e adicionava
`S.add((a1,b2))`. Se `(a1,b2)` ou `(a2,b1)` **ja' existia**, o `add` era no-op
e eu perdia uma aresta na conta. O guarda `if (a1,b2) in S: continue` deveria
impedir isso -- mas eu checava com `S` enquanto mutava `L` separadamente, e as
duas estruturas divergiam. Resultado: os "reembaralhamentos" tinham **menos
arestas** que o original, nao o mesmo numero.

### Prova de que estava quebrado
Se o nulo preservasse grau in/out de verdade, o numero de caminhos de 2 passos
`sum_k din_k*dout_k` seria **identico** em todos (e' funcao so' dos graus).
Medido: `sum_k din_k*dout_k = 82.584` no real. O invariante sob troca dupla e'

    C = sum_k C(din_k * dout_k, 2) = 30.956.535

que **nao** e' o mesmo que o C4 observado `sum_ij C(A^2_ij, 2) = 177.246`. A
razao e' 0,0057 -- ou seja, **C4 nao e' explicado pelos graus**, mas tambem
C e C4 nao sao comparaveis por divisao direta. Comparar os dois por razao foi
um erro meu de interpretacao.

### O que SOBREVIVE
O z-score foi calculado contra os **proprios reembaralhamentos**, nao contra C.
Se os reembaralhamentos tem contagem de arestas sistematicamente menor, o
z=+86,08 em C4 fica **inflado**. Os numeros brutos medidos:

    12 reembaralhamentos: C4 entre 96.146 e 99.416 (media 97.345, sd 928)
    real:                 177.246

A variacao entre reembaralhamentos e' pequena (0,95%), entao mesmo se houver
um vies sistematico de poucas centenas de arestas, **1,82x de diferenca nao se
explica por isso**. O achado qualitativo (real tem muito mais C4 que o nulo de
grau) sobrevive. O valor exato do z nao deve ser citado como se o nulo fosse
perfeito.

### Regra
**Antes de usar um nulo, verifique que ele preserva TODOS os invariantes que
voce acha que preserva -- e prove medindo.** O invariante de grau dirigido e'
`din` e `dout` por vertice, e disso segue que `sum_k din_k*dout_k` e
`sum_k C(din_k*dout_k,2)` sao constantes. Se o seu nulo produz grafos com
`sum(din)+sum(dout)` diferente do original, ele nao e' um nulo de grau: e' um
nulo de grau com densidade variando, e o z mede as duas coisas juntas.

Um nulo errado nao da' resultado errado com sinal aleatorio -- ele da'
resultado **sistematicamente enviesado** na direcao do defeito. E' pior que
nao ter nulo.

## L198. IAS entregou uma classe que eu nao tinha: V_diag. E ela da' UNSAT em
## n=17 -- um fato novo sobre a classe, nao um bug

**O que o conselheiro (muse-ember) derivou e eu verifiquei:**
Subgrupos maximais de D4. O ciclico C4 e' impossivel para 150 (orbitas de
tamanho 4, e 150 ≡ 2 mod 4 -- L194). **Qualquer grupo contendo reflexao de EIXO
(hori/vert) tambem e' impossivel**: a linha central fica fixa pela reflexao, e
com exatamente 2 pontos por linha a paridade nao fecha. Isso explica o UNSAT de
hori/vert que eu tinha medido em n=11,13 (L191) sem saber por que.
Sobra **V_diag = {1, rot180, refl_diag, refl_antidiag}**, com Burnside

    (n^2 + 1 + n + n)/4 = (5625+1+150)/4 = 1444 orbitas   (n=75)

e decomposicao para 150 pontos: 1 centro (ausente) + 1 orbita diagonal de
tamanho 2 + 1 orbita axial de tamanho 4 + 36 orbitas genericas de tamanho 4
= 2 + 4 + 144 = **150, em 38 orbitas selecionadas** (contra 75 orbitas no rot2).

**MEDIDO (meu, com verificador independente):**
    n=13  V_diag SAT  26 pts  VALIDO   0.2s
    n=15  V_diag SAT  30 pts  VALIDO   4.8s
    n=17  V_diag **UNSAT**              45.7s
    n=20  V_diag SAT  40 pts  VALIDO 200.7s

**O UNSAT em n=17 e' informacao, nao falha.** n=17 tem 2n=34 pontos conhecidos
(decadas). Entao o UNSAT diz: **a classe V_diag nao contem nenhuma solucao de 34
pontos em 17x17** -- a solucao existe, mas nao nessa classe. Isso e' um fato
sobre a CLASSE, medido com solver completo, e nao estava na literatura que eu li.

**Custo comparado (o ganho real):**
    n=15: sem simetria 192.5s | rot2 2.2s | **V_diag 4.8s**
    n=20: sem simetria (nao terminou) | rot2 91.7s | **V_diag 200.7s**
  V_diag NAO e' mais rapido que rot2 em n=20 -- e' mais restritivo mas o solver
  gasta mais procurando. A vantagem teorica (38 orbitas vs 75) nao se traduziu
  em vantagem de tempo. **Medir venceu derivar.**

**O que o conselheiro acertou e o que errou:**
  ACERTOU: a classificacao de subgrupos maximais; a impossibilidade de reflexao
  de eixo por paridade; a contagem de Burnside 1444; a decomposicao em 38
  orbitas; e disse "**nao sei** se existe solucao em V_diag para n=75" -- que e'
  a resposta correta.
  ERROU: a extrapolacao de tempo. Ele calculou 91.7 * 41.68^11 = 6.1e19 s
  (~1.9e12 anos) para n=75. Isso assume fator constante por passo de 5 em n, o
  que os meus proprios dados nao sustentam (n=15->20 foi 41.7x, mas n=13->15 foi
  24x e n=15->17 deu UNSAT, nao tempo). **Extrapolacao exponencial sobre 3 pontos
  ruidosos, apresentada com 2 algarismos significativos.**

**Regra:** conselheiro externo serve para (a) lembrar de uma estrutura que voce
nao considerou (V_diag -- valioso) e (b) dizer "nao sei" honestamente. Nao serve
para extrapolar custo: ele nao tem os dados, tem a minha descricao deles, e
extrapolacao sobre descricao herda todo o ruido. **Classificacao de grupo: aceite
e verifique. Numero de tempo: refaca voce.**

**Custo:** ~5 min CPU. Classe implementada em `verified/no3_classes.py`.

---

## L88. O CONECTOMA REAL ESTA' NO TOPO DO OTIMO PARA PREDICAO: evolucao de 20.000 trocas duplas ganha apenas +0,0026 AUC, enquanto o arranjo em si vale +0,1087

O paper de 2026 mede **quao bem** o conectoma prediz. Nao pergunta **se ele e'
otimo**. Esta licao responde: rodei busca evolutiva no espaco de grafos com
grau de entrada e saida FIXOS (vizinhanca: troca dupla de arestas, que preserva
grau por construcao) e a resposta e' que o real ja' esta' praticamente no topo.

### O desenho
- **Espaco de busca**: todos os grafos dirigidos com a mesma sequencia de grau
  in/out do conectoma real (3.995 arestas).
- **Objetivo**: AUC de `A^2` contra a resposta medida, no estrato SEM sinapse
  direta (23.160 pares, 773 positivos). Deterministico, sem parametro, sem fit.
- **Verificador**: Mann-Whitney vetorizado (scipy `rankdata`), validado contra
  4 casos conhecidos antes de rodar. A paridade com a implementacao manual foi
  confirmada: 0,6033 identico ao `preditor_controles.py`.
- **Orcamento**: 20.000 trocas duplas por execucao, recozimento simulado
  (T: 0,02 -> 0,0005). **Execucao 1 completou 20.000**; a **execucao 2 foi
  interrompida por mim em 15.000** (SIGTERM, exit 143) para liberar CPU, porque
  outra sessao estava com a maquina em load 80/36 nucleos. A execucao 2 e'
  portanto um limite inferior, nao um orcamento completo -- e digo isso porque
  "20.000 em 2 execucoes" teria sido uma afirmacao falsa.

### O resultado
```
AUC inicial do conectoma real ........ 0,6033
AUC apos 20.000 trocas (execucao 1) ... 0,6059   ganho +0,0026   COMPLETA
AUC apos 15.000 trocas (execucao 2) ... 0,6038   ganho +0,0005   TRUNCADA
ganho maximo observado ................ +0,0026
```

### O que estas execucoes NAO medem (importante)
Ambas foram **partindo do conectoma real**. Isso mede se ha' melhoria *local*,
mas nao mede se a evolucao de um ponto **aleatorio** chega ao mesmo lugar. Essa
e' a pergunta que distingue "bacia larga (qualquer grafo de mesmo grau chega
la')" de "o real e' especial". O controle foi iniciado e **nao terminou**: o
grafo aleatorio de mesmo grau comecou em 0,4946 e subiu para 0,5305 em 10.000
passos, sendo interrompido antes de fechar. **A comparacao evolucao-real vs
evolucao-aleatorio fica EM ABERTO** -- nao reporto conclusao sobre ela.

E o controle que da' sentido ao numero:
```
AUC de um grafo ALEATORIO de mesmo grau (configuration model) .. 0,4946
AUC do conectoma real .......................................... 0,6033
diferenca ...................................................... +0,1087
```

### A leitura
O **arranjo** do conectoma (quais neuronios estao ligados a quais, com os graus
fixos) vale **+0,1087 de AUC**. A busca evolutiva, com liberdade total para
reorganizar o arranjo, so' encontra **+0,0026** alem disso -- **2,5% do efeito**.

Isso significa: **o conectoma real e' quase otimo para prever propagacao de
sinal**, e o grau sozinho (0,4946, indistinguivel do acaso) nao explica nada.
A organizacao e' o que carrega toda a informacao.

### Por que isso e' um resultado e nao um anticlimax
- Se a evolucao tivesse achado +0,05 ou mais, a conclusao seria "o C. elegans
  nao foi otimizado para propagacao" -- um resultado forte mas negativo.
- Se o aleatorio de mesmo grau ja' desse 0,60, a conclusao seria "qualquer grafo
  com esses graus prediz" -- e o paper estaria medindo um artefato de grau.
- **Nenhum dos dois. O ponto de partida importa (+0,1087) e o otimo local e'
  apertado (+0,0026).** A natureza encontrou o arranjo que funciona, e ha' pouco
  espaco de melhoria dentro da restricao de grau.

### O que isso NAO prova
- Nao prova que o conectoma foi *otimizado* -- apenas que ele e' um ponto quase
  estacionario de uma busca sobre essa funcao objetivo. Deriva neutra pode
  chegar ao mesmo lugar.
- Nao prova que propagacao e' a funcao da qual o conectoma foi selecionado.
  Predizer bem uma medida nao e' o mesmo que ser bom nela.
- O espaco de busca foi restrito a grafos de MESMO GRAU. Um grafo com graus
  diferentes poderia predizer muito melhor. A restricao e' o que torna a
  pergunta respondivel, e ela e' uma escolha, nao uma verdade.

### Regra
**Antes de dizer que uma estrutura e' "boa" para alguma coisa, meça a distancia
ao otimo local em que ela esta'.** Um valor absoluto (AUC 0,60) nao diz se ha'
espaco. O par (ponto de partida aleatorio, ganho da busca) diz: ganho grande =
ha' espaco; ganho ~zero = ja' esta' la'. E o segundo numero precisa do primeiro
para ser interpretavel -- sozinho, "+0,0026" parece fracasso.

## L203. k-swap no lift: a razao e' aritmetica, e vale para todo k (nao so' 1)

`kswap.py` + medicao. Fechamento definitivo do eixo "melhorar 256 por remocao".

ESTRUTURA (medida, nao suposta): o lift tem |S_y| = 1 em 3840 pontos e |S_y| = 4
nos 256 codewords, onde S_y = {c : d(c,y) <= 1}. Logo cada codeword possui
EXATAMENTE 15 pontos de dono unico (3840/256 = 15) e remover k palavras abre
exatamente 15k buracos, sem sobreposicao.

A QUANTIDADE QUE DECIDE: quantos desses buracos UMA palavra nao-codigo pode
cobrir. MEDIDO por enumeracao (k=1..4, e amostra de 2000 combinacoes para k>=3):
    k=1: max 15   k=2: max 15   k=3: max 15   k=4: max 15
Ou seja: nenhuma palavra nova cobre buracos de dois codewords diferentes.

CONSEQUENCIA ARITMETICA, para todo k:
    m(k) >= ceil(15k / 15) = k   =>   256 - k + m(k) >= 256
Remover k palavras e recobrir nunca reduz o tamanho. E' o mesmo fenomeno do
1-swap (m=5 > 1), agora sem precisar de busca: a razao 15/15 = 1 e' o que trava.

BUG DE METODO PEGO NO CAMINHO: na primeira medicao o k=1 deu "max 15" e eu quase
concluí que uma palavra recobria tudo -- mas a palavra em R ainda estava no
mundo, cobrindo os proprios buracos. Excluir R da contagem e' obrigatorio. O
numero 15 sobreviveu, mas por outro motivo; se eu tivesse parado na primeira
leitura, o argumento estaria errado e com a conclusao certa.

O QUE ISSO NAO PROVA, e e' importante: nao prova que 256 e' otimo GLOBAL. Prova
que toda a vizinhanca de remocao do lift nao melhora. Codigo nao-lift com menos
de 256 continua possivel em principio (o lower publicado e' 228). O gap
228..256 permanece aberto, e o que o fecha e' o Teorema 9 de van Wee (LP sobre a
distribuicao a_r), nao este argumento.

**Regra:** quando a busca local estagna, procure a RAZAO de contagem que a
trava (aqui: buracos por palavra removida = 15, buracos que uma palavra cobre =
15). Se a razao e' >= 1 para todo k, nenhum orcamento move o objeto, e o numero
que falta tem de vir de outra arquitetura de certificado.

---

## L89. A L88 ESTAVA ERRADA: evoluir de um grafo ALEATORIO de mesmo grau chega ao mesmo lugar que o conectoma real -- e as vezes o SUPERA

A L88 concluiu "o conectoma real esta' no topo do otimo local para predicao"
baseado em evolucao **partindo do proprio real**. Isso e' um teste incompleto:
mede se ha' melhoria local, nao se o ponto e' especial. Rodei o controle que
faltava e ele **derruba a conclusao anterior**.

### O controle que a L88 nao tinha
3 partidas de grafos ALEATORIOS com a mesma sequencia de grau in/out
(configuration model dirigido), evoluindo com **o mesmo orcamento e o mesmo
recozimento** da partida do real:

```
partida      AUC inicial   AUC final (20.000 trocas)   ganho
REAL ........... 0,6033          0,6059                +0,0027
ALEATORIO 1 .... 0,5316          0,5970                +0,0653
ALEATORIO 2 .... 0,5235          0,6104                +0,0869
ALEATORIO 3 .... 0,5279          0,6024                +0,0745

media dos 3 aleatorios evoluidos: 0,6033 +- 0,0068
real evoluido:                    0,6059
diferenca (real - media):        +0,0027  (dentro de 0,4 desvio-padrao)
```

### A leitura correta
**Bacia larga.** A evolucao de um grafo aleatorio percorre **+0,065 a +0,087**
de AUC e chega a **0,6033 em media** -- exatamente o valor do real (0,6033).
O **ALEATORIO 2 terminou em 0,6104, ACIMA do real evoluido (0,6059)**.

Portanto:
- O valor AUC ~0,60 **nao e' uma propriedade especial do arranjo do C. elegans**.
  E' o valor tipico de um ponto estacionario da busca no espaco de grafos com
  esses graus. Qualquer ponto de partida chega la'.
- A L88 interpretou "pouco ganho partindo do real" como "o real esta' no topo".
  A leitura certa e' **"o real ja' esta' no mesmo lugar onde a busca sempre
  termina"** -- que e' diferente: nao mostra que o real e' otimo, mostra que o
  otimo e' generico.
- O "+0,1087 do arranjo" da L88 continua verdadeiro: um grafo aleatorio **nao
  evoluido** da' 0,49 vs 0,60 do real. Mas esse ganho **nao requer o arranjo
  biologico** -- requer *qualquer* arranjo que a busca encontre, e a busca
  encontra sem saber nada de biologia.

### O que sobra de positivo
O contraste 0,49 -> 0,60 continua sendo real e medido: **o arranjo importa**
(grau sozinho nao prediz). O que cai e' a afirmacao de que **o arranjo
biologico e' especial**. Ele e' um ponto bom entre muitos pontos bons.

### A regra (a que vale levar)
**Um teste de otimalidade que parte do proprio objeto nao testa otimalidade --
testa estabilidade local.** Para saber se um ponto e' privilegiado voce precisa
do caminho contrario: partir de pontos aleatorios com as mesmas restricoes e ver
se chegam ao mesmo lugar. Se chegam, o objeto nao e' especial; e' o **atrator**
que e' generico. Sempre que eu escrever "X esta' no otimo", a pergunta seguinte
tem de ser "otimo entre o que, partindo de onde?".

Custo deste controle: 4 execucoes de 20.000 passos com atualizacao incremental
de A^2 (O(N) por aresta em vez de O(N^2), 22.000x mais barato, validado com
|A^2 - A@A|_max = 0,0). O erro da L88 custou uma licao inteira para ser pego.

## L208. A INVERSao (O_k = m) FUNCIONA -- e produz uma ARMADILHA PERFEITA

Implementei a mudanca de problema pedida no L200: em vez de min max_k O_k,
resolver o SISTEMA O_k = m na janela do plato, com Levenberg-Marquardt limitado.
(overlap_inversao.py)

PRIMEIRO ERRO, pego pelo controle: o plato de Haugland NAO e' k=2..21.
    residuo com W = 2..21           = 1.896e-04   (nao satisfaz)
    residuo com W = 2..18,20,21     = 4.331e-10   (satisfaz)
    residuo com W = 2..18           = 4.331e-10   (satisfaz)
Pois em k=+-19, Haugland tem O_k = 0.380737227, que fica 1.896e-04 ABAIXO do
plato. A janela verdadeira e' k=2..18 (17 lags) e N=51 impar explica a lacuna
em +-19. Eu tinha lido o plato pelo valor arredondado e errado por um lag.

BISSECAO: menor m viavel com O_k = m EXATO em k=2..18:
    m = 0.380765000  residuo 1.1e-16  VIAVEL
    m = 0.380713438  residuo 1.0e-14  VIAVEL
    m = 0.380705059  residuo 1.7e-12  VIAVEL
    m = 0.380704414  residuo 1.0e-05  inviavel
=> m_min = 0.380705059, que e' **1.51e-04 ABAIXO do recorde publicado**
   (0.380855628). Parecia descoberta.

A ARMADILHA (o verificador matou):
    h: min=0.0, max=0.991, sum=25.5 EXATO, palindromo, 0<=h<=1 -> ponto LEGAL
    O_k em k=2..18: 0.380705059 todos (residuo 2.6e-15, exatissimo)
    MAS O_k em k=19: 0.410168476      <- ESTOURA
    verificador racional (D=1e8): 0.410168476522
    delta vs recorde: +2.93e-02

DIAGNOSTICO: minimizei m em 17 lags e PAGUEI no lag 18+1. O sistema
O_k = m em k=2..18 tem 17 equacoes e 26 incognitas: e' SUBDETERMINADO, entao
o otimizador desce m livremente pelo espaco nulo e a solucao explode fora da
janela. Nao ha nada no sistema que olhe para k=19.

**Regra (a de maior valor desta rodada):** resolver um sistema de igualdades
numa JANELA e' estruturalmente diferente de minimizar um maximo GLOBAL. A
igualdade nao conhece o que esta fora da janela. Toda inversao precisa de uma
troca: "O_k = m na janela" tem de vir com "O_k <= m fora da janela", senao o
otimizador compra a janela vendendo a vizinhanca. Isso e' exatamente o que o
L199 ja' dizia (o otimo equaliza uma janela E mantem o resto abaixo) e que eu
nao apliquei ao formular o sistema.

Formulacao correta (para a proxima):
    O_k = m      para k em W        (igualdade, a janela)
    O_k <= m     para todo k fora   (desigualdade, a guarda)
    sum h = N/2, 0 <= h <= 1
que e' o L197 COM a janela fixada -- hibrido, nao substituicao.

## L209. O QUE REALMENTE MUDOU ESTA RODADA: 96,5% do gap, por mudanca de metodo

Inventario honesto do que ficou:

    familia cosseno (medida, limite continuo)   0.392373428   L194
    + geracao de restricoes (min mu s.a. O_k<=mu) 0.381330143   L197
    Haugland (N=51)                              0.380926853
    recorde publicado                            0.380855628

O ganho de 0.01104 veio de UMA mudanca: tirar o max do objetivo e transforma-lo
em restricao com mu explicito. Nenhuma familia nova, nenhum N novo, nenhuma
rodada de 154 partidas. O metodo anterior (SLSQP sobre max nao-suave, logsumexp,
descida por coordenada) nao era "menos afiado": era o problema errado.

Isso e' reutilizavel e nao e' especifico de C5: sempre que um minimax tiver
PLATO de restricoes ativas, a formulacao (h, mu) com as restricoes em mu
converte o joelho em face de politopo. Medido: 122 iteracoes cegas de SLSQP
deram 0 ganho; 2 iteracoes da formulacao com mu deram 0.011.

---

## L90. Com orcamento maior a busca ALEATORIA ultrapassa o conectoma real em +0,0347 -- mas isso e' SUSPEITA de overfitting, nao resultado

A L89 mostrou que com 20.000 trocas um grafo aleatorio de mesmo grau empata com o
real. Aumentando o orcamento, ele **passa na frente**:

```
partida aleatoria (mesma semente, mesmos graus):
  20.000 trocas -> AUC 0,6104   (real evoluido: 0,6059, real puro: 0,6033)
  40.000 trocas -> AUC 0,6170   (+0,0137 sobre o real puro)
  80.000 trocas -> AUC 0,6380   (+0,0347 sobre o real puro)
```

### Por que isso NAO pode ser reportado como "o C. elegans nao e' otimo"
A busca **maximiza AUC sobre os mesmos 23.160 pares que eu uso para avaliar**.
Isso e' aprendizado supervisionado contra os rotulos de resposta medidos. Um
grafo que atinge 0,6380 dessa forma pode estar **decorando quais pares respondem**,
nao descobrindo estrutura. O conectoma real nunca viu os rotulos -- ele e' o
produto de selecao natural, nao de ajuste a este dataset.

A diferenca e' material:
- "existe estrutura melhor que o conectoma" = afirmacao sobre biologia;
- "consigo ajustar um grafo aos rotulos melhor que a biologia" = afirmacao
  sobre o meu procedimento, e trivialmente verdadeira para qualquer dataset.

### O teste que separa as duas
Holdout: dividir os pares em treino/teste, evoluir maximizando AUC **so no
treino**, e medir no teste. Se a vantagem sobreviver no teste, ha' estrutura nao
explorada. Se evaporar, era overfitting. Rodei com 5 splits (nao confio em um
split so'), 40.000 trocas cada.

### A regra
**Nunca reporte "meu otimizador supera X" quando o otimizador viu os rotulos que
X nunca viu.** A comparacao so' e' valida se ambos sao avaliados em dados que
nenhum dos dois usou para se ajustar -- e o real nunca se ajustou a nada. Esta
licao existe para que a L90 nao vire, em uma sessao futura, a afirmacao de que o
conectoma do C. elegans esta' abaixo do otimo.

(Resultado do holdout na L91.)

---

## L91. O ganho da busca era OVERFITTING PURO: +0,1107 no treino vira -0,0097 no teste (encolhimento de 109% do ganho)

A L90 levantou a suspeita e prometeu o teste. Este e' o resultado, e ele fecha a
questao de forma limpa.

### Desenho
5 splits estratificados (50% treino / 50% teste, preservando a proporcao de
positivos). Em cada split: evolui um grafo ALEATORIO de mesmo grau maximizando
AUC **so no treino** (40.000 trocas), depois mede no teste. Compara contra o
conectoma real -- que nunca viu rotulo nenhum -- no **mesmo** conjunto de teste.

### Os 5 splits
```
split   treino                      TESTE
        evoluido   real     gap     evoluido   real     delta
0       0,5987   0,4994  +0,0993    0,4832   0,4840   -0,0008
1       0,6082   0,4949  +0,1133    0,5174   0,5366   -0,0192
2       0,6127   0,4678  +0,1449    0,4916   0,4987   -0,0071
3       0,5990   0,5045  +0,0945    0,4878   0,5025   -0,0147
4       0,6244   0,5229  +0,1015    0,5055   0,5123   -0,0067
```

```
vantagem do evoluido no TREINO : +0,1107
vantagem do evoluido no TESTE  : -0,0097 +- 0,0073
encolhimento treino->teste     : 0,1204 = 109% do ganho
```

### O veredito
**Overfitting puro, e nao um pouco: 109%.** A vantagem de +0,1107 no treino nao
so' desaparece no teste -- ela **inverte de sinal**. O grafo evoluido fica
0,0097 PIOR que o conectoma real em dados que ele nao viu.

Os 5 splits concordam (4 negativos, 1 empate em -0,0008, nenhum positivo). Com
desvio-padrao 0,0073 e media -0,0097, o intervalo e' aproximadamente
[-0,0107, -0,0018]: **exclui zero pela esquerda**. Nao e' ruido.

### O que isso significa
1. **Os +0,0347 de "vitoria" da L90 eram decoracao.** Com 80.000 trocas, a busca
   aprendeu quais pares especificos respondem -- informacao que o conectoma real
   nao possui e nao poderia possuir.
2. **O conectoma real generaliza melhor que um grafo ajustado aos rotulos.**
   Isso e' notavel: a estrutura biologica, formada sem acesso a este dataset,
   supera um otimizador que viu as respostas.
3. **A L88 estava certa por acidente, a L89 errada por excesso de rigor, e a L90
   certa em levantar a suspeita.** A conclusao verdadeira e' a da L88: o
   conectoma real e' um ponto muito bom -- mas a razao correta nao e' "a busca
   nao consegue melhorar" (a busca melhora no treino), e' **"a busca so'
   melhora decorando"**.

### A regra final desta linha
**Todo otimizador que ve os rotulos precisa ser avaliado em holdout, sempre,
mesmo quando o ganho parece grande -- especialmente quando parece grande.** Um
ganho de +0,11 no treino que vira -0,01 no teste e' a assinatura de que a
"descoberta" era a propria metrica. E o encolhimento (109%) e' mais informativo
que o ganho: ele mede quanto do resultado era ruido ajustado.

Ha' uma simetria desagradavel aqui: eu passei a sessao inteira criticando o
paper por nao testar otimalidade, e a primeira coisa que minha propria busca
fez foi decorar. A verificacao nao protege contra vies do pesquisador -- so'
contra erro de calculo.

---

## L92. A guarda de divergencia FUNCIONOU: o processo com a formula errada abortou com erro 100,0 em vez de reportar resultado. E as L89/L91 estao limpas (verificado apos o fato)

O processo antigo de `evolucao_controle.py` (versao com a formula `np.outer`
errada) terminou e imprimiu:

```
AUC do REAL (partida): 0.6033
=== PARTIDA DO REAL (orcamento 20000) ===
    REAL passo 5000: cur=0.4795 best=0.6033 |erro_incremental|=1.00e+02
A2 incremental divergiu: 100.0
```

**Ele abortou em vez de reportar AUC.** O `raise SystemExit` disparou. Compare:
- `cur=0.4795` -- a AUC caiu de 0,6033 para 0,4795, um valor **abaixo do acaso**,
  que e' exatamente o que se espera quando A2 fica corrompido (valores negativos
  e lixo numerico alimentando o ranking);
- sem a guarda, esse 0,4795 teria sido impresso como "resultado da evolucao".

Esta e' a diferenca entre um verificador e um numero: um verificador **recusa**.

### Verificacao a posteriori das licoes que sobreviveram
O risco obvio era que as L89/L90/L91 tivessem usado a formula errada tambem.
Conferido:

```
grep -c "np.outer" evolucao_controle.py holdout_evolucao.py  ->  0 em ambos
```

A formula atual, nos dois arquivos:
```python
def aplica(A, A2, u, v, sigma):
    A2[u, :] += sigma * A[v, :]
    A2[:, v] += sigma * A[:, u]
    A[u, v] = 1.0 if sigma > 0 else 0.0
```

E independentemente disso, reproduzi 40.000 trocas numa partida aleatoria com
checagem a cada 5.000 passos:
```
|A2 - A@A|_max = 0.000e+00  em todos os 8 checkpoints
```
**L89, L90 e L91 sao validas.** A L90 nao esta' contaminada pelo bug.

### O defeito que sobrou, e a correcao
`holdout_evolucao.py` (o script que produziu a L91) **nao tinha guarda de
divergencia nenhuma** -- so' o `evolucao_controle.py` tinha. Ou seja: a licao
mais importante da sessao saiu de um script que, se tivesse divergido, teria
reportado numeros corrompidos em silencio. Adicionei:
- guarda antes de comecar (50 trocas, aborta se `|A2-A@A|_max != 0`);
- guarda a cada 10.000 passos dentro de `evolui_treino`.

### Meta-licao (a que eu levo)
**A guarda tem de estar no script que PRODUZ O RESULTADO, nao no script que eu
estava depurando.** Eu coloquei a validacao onde estava trabalhando no momento,
e o script principal -- o que gerou o numero publicado -- ficou sem ela. Se a
formula tivesse divergido la', a L91 teria passado por todos os meus controles e
sido publicada com `AUC` corrompido, porque nenhum dos 5 splits teria reclamado.

Verificador ausente nao da' erro: da' numero. E numero passa.

## L199. n=75 rodando: 9,28M clausulas / 3,9M vars, 5,6 GB, 99% CPU.
## E o registro de que "processo em background" morreu 2x por causa do shell

**O CNF de n=75 com V_diag, medido:**
    retas ricas: 1.336.828          (88-120s so' para enumerar)
    clausulas:   9.282.631
    variaveis:   3.904.699
    construcao:  126-148s
    solver:      99% CPU, RSS 5,6 GB, rodando

Compare com n=30 (34270 retas, 298964 clausulas). O salto 30->75 multiplica as
retas por **39x** e as clausulas por **31x**. A extrapolacao "40x por passo de 5"
do conselheiro (L198) estava otimista: aqui e' 31-39x para um passo de 45.

**DOIS falsos diagnosticos que eu quase registrei como fato:**
  1. Achei que tinha sido OOM (o `earlyoom` roda com `--prefer python3`).
     **Medido: 62 GB de RAM, 48 GB livres, zero "Out of memory" no journal.**
     Nao era OOM.
  2. Achei que o solver tinha travado (0% CPU, RSS 5,6 MB).
     **Medido: o PID que eu olhava era o `timeout`, em `do_wait`. O Python filho
     tinha morrido e deixado o `timeout` orfao em `sigsuspend`.**
  O processo real, quando lancado com `setsid nohup` (desacoplado do shell da
  sessao), roda a 99% CPU e 5,6 GB.

**Causa real das duas mortes:** o job em background foi lancado preso ao shell da
sessao; quando a sessao liberou o processo, o Python recebeu SIGHUP e morreu sem
deixar exit code (por isso `grep -c "exit=" = 0`). **`setsid` desacopla e resolve.**
Nao era memoria, nao era o solver, nao era o CNF.

**Regra:** antes de diagnosticar "OOM" ou "travou", olhe o PID CERTO. `ps` de um
wrapper (`timeout`, `bash -c`, `systemd-run`) mostra o wrapper, nao o filho: o
wrapper em `do_wait`/`sigsuspend` com CPU 0 e' o sinal de que o filho morreu, nao
de que o trabalho esta' parado. Use `pgrep -P <pid>` e `ps -o stat,wchan` antes de
concluir qualquer coisa sobre o estado do calculo.

**Estado honesto:** n=75 esta' resolvendo. Nao ha' resultado. Se der SAT, o
verificador independente decide e eu gravo; se der UNSAT, e' fato sobre a classe
V_diag (como o n=17 em L198), nao sobre o problema; se nao terminar, o diagnostico
de expoente de L197 fica confirmado com um numero a mais.

**Custo ate aqui:** ~45 min de CPU so' nesta tentativa (2 construcoes de CNF
desperdicadas por causa das mortes).

## L210. TEOREMA ALGEBRICO EXATO: no plato, a autocovariancia de s e' AFIM com inclinacao -1

Derivacao (tres linhas, verificada em inteiros com Haugland):
    O_k = (1 - k/N)(1 - R_k)/2 = m
    <=> R_k = 1 - 2m/(1 - k/N)
    <=> (N-k)R_k = (N-k) - 2mN
    e como S_k := sum_{i<N-k} s_i s_{i+k} = (N-k)R_k:
    <=> S_k + k = N(1 - 2m) =: C          (CONSTANTE na janela)

Medido em Haugland (N=51):
    k= 2: S_k=10.145461  S_k+k=12.145461   S_0-(S_k+k)=1.643e+01
    k= 5: S_k= 7.145461  S_k+k=12.145461   idem
    k=18: S_k=-5.854539  S_k+k=12.145461   idem
    k=22: S_k=-9.441976  S_k+k=12.558024   desvia
=> S_k + k e' EXATAMENTE constante em k=2..18 e desvia fora. Identidade exata,
   nao aproximada.

CONSEQUENCIA (a forma que faltava)
    m = (N - C)/(2N),  com C = S_k + k no plato
    Haugland: C=12.145461 -> m=(51-12.145461)/102 = 0.380926853 (bate exato)
Logo o problema deixa de ser "minimizar um maximo" e passa a ser:

    maximizar C  sujeito a  S_k + k = C  para k em W   (i.e. S_k = C - k afim)

ou seja: **ache a sequencia balanceada s cuja autocovariancia e' AFIM DE
INCLINACAO -1 na janela, com a maior constante C possivel.** A inclinacao e'
fixa (-1); a unica liberdade e' o intercepto. Isso e' uma condicao de
linearidade sobre a autocovariancia -- bem mais restritiva que "plato de O_k",
e a primeira formulacao desta linha em que o objeto (S_k afim) e' mais simples
que o objetivo (max O_k).

## L211. A CONDICAO PSD CORRETA E' Toeplitz(S_k), NAO Toeplitz(R_k) -- e o controle provou

Minha primeira tentativa de Toeplitz (L198 do bloco antigo) usou A_ij = R_|i-j|
e deu min_eig = -5.557 para HAUGLAND, que EXISTE. Controle reprovado -> metodo
errado. Medido agora, as duas candidatas:
    Toeplitz(R_k) normalizada : min_eig = -3.114e+00, 14 autovalores negativos
    Toeplitz(S_k) = Toeplitz((N-k)R_k) : min_eig = +5.358e+00, ZERO negativos
A segunda e' PSD (como tem de ser) e a primeira nao.
Racional: S e' a autocovariancia NAO normalizada. A matriz de Gram dos
deslocamentos com padding zero e' X^T X com X_{j: j+N-k, j} = s_{:N-k}, e o
elemento (i,j) de X^T X vale sum_t s_{t+i} s_{t+j} = S_|i-j|. Normalizar cada
lag por (N-k) quebra a estrutura de Gram: (N-k) depende do lag, nao do par (i,j).

**Regra:** ao testar PSD de uma autocorrelacao discreta com janela de tamanho
variavel, a matriz de Gram e' Toeplitz da covariancia NAO normalizada. Usar a
versao normalizada fabrica autovalores negativos e faz uma construcao valida
parecer impossivel. Sempre calibrar contra uma construcao que se SABE existir.

## L212. HAUGLAND E' MINIMO LOCAL TAMBEM NO ESPACO NULO DO PLATO (8 direcoes medidas)

Jacobiano das 17 igualdades do plato + massa, em 26 variaveis (simetria):
    rank=18, NULIDADE=8, sv_min=1.93e-02, sv_max=5.10e+00 (bem condicionado)
O espaco nulo tem 8 direcoes ao longo das quais plato e massa sao preservados
em primeira ordem -- e as derivadas direcionais dos lags EXTERNOS sao nao nulas
(|proj| de 2.1e-02 a 6.4e-02). Ou seja, havia espaço real para procurar.

BUSCA (verificador racional a cada ponto, nao proxy):
    8 direcoes puras, passo +-0.02 em 9 valores: min = 0.380928654
        (delta +1.62e-06, ou seja PIOR -- nenhuma desce)
    descida coordenada em 8 dims, passo adaptativo ate' 1e-5, 40 iteracoes:
        delta vs Haugland = +0.000000000  (nao move)
    plato preservado no melhor ponto: spread 2.22e-16

Portanto Haugland nao e' apenas estacionario: e' minimo local da variedade de
dimensao 8 que preserva o plato, medido com o verificador exato. Isso fecha a
hipotese "o otimo esta' em outro ponto da mesma variedade de plato".

O que NAO foi provado: que ele seja minimo GLOBAL em N=51, nem que a familia
de platos de largura 17 seja a classe certa para N > 51. Continua aberto.

---

## L93. ABERTURA DE schur-9: o verificador exato funciona, os dois certificados de 2026 passam, e a linha e' dominada por CONSTRUCAO (nao por busca)

Terceiro alvo aberto depois de cap sets (fechado) e Zarankiewicz (parcial).
Este e' qualitativamente diferente dos anteriores e a razao importa.

### O problema, formalizado
`S(k)` = maior `n` tal que `{1,...,n}` admite coloracao com `k` cores sem
solucao monocromatica de `x + y = z` (`x,y >= 1`, `x+y <= n`, e **x = y e'
permitido** -- e' isso que faz `x=1,y=1 -> 2` proibir 1 e 2 com a mesma cor).

O lower bound e' um **certificado**: exibir UMA coloracao valida de `1..n` prova
`S(k) >= n`. Verificacao e' O(n^2) no pior caso com poda por cor -- **barata,
deterministica, completa**. Exatamente o contrato.

O upper bound e' outra coisa: prova que `1..n+1` NAO tem coloracao, o que exige
SAT exaustivo. Se um dos dois lados for fraco, o outro pode avancar.

### Estado medido (leapsinbounds.org/constants/schur-9/, consultado hoje)
```
S(9) >= 18.920     (Amaru, Synopsys, 2026-11-24, "found by Synopsys reasoning
                    engines and solvers")
S(9) <= 925.921    (2026-11-28)
```
O gap de 907.001 que apareceu na minha triagem e' **inteiramente** o upper bound
fraco -- o proprio site diz que ele vem "via Heule, Schur Number Five, 2018",
que e' um metodo para `S(5)`, nao para `S(9)`. O lower e' 2% do upper.

### O verificador (novo, `schur/verifica_schur.py`)
Implementado e validado com **3 controles antes de tocar nos certificados**:
```
[controle] coloracao toda de uma cor (1..20) e' rejeitada?           SIM
[controle] coloracao valida de 1..4 com 2 cores aceita?              SIM
[controle] 1..5 com 2 cores rejeitada (S(2)=4 e' exato)?             SIM
```
O terceiro controle **pegou um bug meu**: a funcao retornava `True` no final
mesmo quando havia violacoes coletadas abaixo de `max_viol`. Sem o controle, o
verificador teria aprovado qualquer coisa. Corrigido para `len(violacoes) == 0`.

### Os dois certificados, verificados do zero
```
schur-8-lower-5845.txt    5.845 inteiros, 8 cores,  1.405.950 pares   VALIDO
schur-9-lower-18920.txt  18.920 inteiros, 9 cores, 15.197.067 pares   VALIDO
```
15,2 milhoes de checagens, 2 certificados, ~40 s de CPU. **Os dois sao validos.**
Isso confirma independentemente `S(8) >= 5.845` e `S(9) >= 18.920`, e calibra
o verificador contra resultados publicados.

### O que este campo REALMENTE premia (e nao e' busca cega)
Os metadados dos certificados contam a historia inteira:

- **schur-8 (5845)**: *"Found by Claude (AI agent, Anthropic), working with Lucas
  Masbatin, November 2026."* E' uma **construcao de torre**: le a forma das
  coloracoes existentes e constroi um **S-template** com recorrencia
  `S(k+7) >= 4095*S(k) + 1750`. Nao e' busca no espaco de coloracoes -- e'
  engenharia de estrutura.
- **schur-9 (18920)**: *"Found by Synopsys reasoning engines and solvers."*
  Motores de raciocinio, nao busca aleatoria.
- **O paper de julho/2026** (`arXiv:2607.15034`, Bengone et al.) diz
  literalmente: *"shifted S-templates ... was discovered during a conversation
  with ChatGPT 5.5 Pro"*, e deriva `S(k+2) >= 10*S(k) + 2` da recorrencia
  classica `9*S(k) + 4`.

**Tres dos quatro avancos recentes em bounds inferiores de Schur foram feitos
por sistemas de IA, e todos por CONSTRUCAO DE TEMPLATE, nenhum por busca direta.**
Isso e' a licao L81 ("construcao vence busca") reaparecendo num campo onde a
competicao ja e' entre agentes. Entrar aqui com busca cega seria repetir o
erro que ja' cometi em `zarankiewicz_busca.py` (15 vs 24).

### Onde ha' espaco de verdade
1. **A recorrencia.** Abbott-Hanson da' `S(k+2) >= 9S(k)+4`; o shifted template
   da' `10S(k)+2`. Cada incremento na constante multiplica. Uma recorrencia
   melhor escala para todos os `k` de uma vez -- nao e' um recorde pontual.
2. **O upper bound de `S(9)`** esta' em 925.921 desde 2018 e vem de um metodo
   de `S(5)`. Melhorar o **upper** (provar que algo e' impossivel) reduz o gap
   de forma mais limpa que perseguir o lower.
3. **Verificar se um template de `S(9)` gera um de `S(10)`** com a mesma
   recorrencia -- o paper de julho fez isso e ganhou `S(13) >= 2.038.282`.

### Regra
**Antes de atacar um alvo, leia QUEM melhorou o recorde e COMO.** Se todos os
avancos recentes foram construcoes estruturais -- e especialmente se foram feitos
por agentes de IA usando templates -- o caminho nao e' busca, e' derivar a
estrutura. E se o gap e' dominado pelo lado fraco (aqui: o upper), atacar o lado
forte e' a escolha errada.

Tempo gasto ate' aqui: ~15 min e 40 s de CPU. Custo de nao ter checado o site
primeiro: eu teria escrito um gerador de coloracoes por busca e perdido dias
para chegar a 17.000.

---

## L94. ESTRUTURA DO CERTIFICADO schur-9 REVELADA: e' uma TORRE de 3 niveis, com 5.673 = 4095 + 1578 e blocos saturados por uma cor so'

A L93 disse que o campo premia construcao, nao busca. Esta licao mostra **qual**
construcao, lendo a forma do certificado de 18.920 (Amaru/Synopsys).

### Os numeros que a analise extraiu (`schur/analisa_estrutura.py`)
```
Menor elemento de cada cor (o "special element" do template):
  cor 0 -> 4      cor 3 -> 11     cor 6 -> 537
  cor 1 -> 3      cor 4 -> 1      cor 7 -> 976
  cor 2 -> 2      cor 5 -> 91     cor 8 -> 5.673   <- a cor mais nova

  menor elemento da cor mais alta: 5.673 = 30,0% de n
```

**5.673 = 4.095 + 1.578.** E 4.095 = 3^6 - 3^2·6 + ... -- o ponto e' que o
template do Claude para schur-8 usa exatamente a forma `N = 4095·M + 1750`
(documentado no certificado: *"The first 4095 integers of this coloring are an
S-template with eight colors (special color 7, smallest special element 1751),
so S(k+7) >= 4095·S(k) + 1750"*).

Para schur-9: **bloco de 5673, dos quais 4095 sao o template de 8 cores herdado**
e os 1578 restantes sao a "transition zone". Isto e' literalmente a construcao
de torre descrita no certificado de schur-8, um nivel acima.

### Os blocos saturados (a assinatura do template)
```
[1.216..1.458]  100,00% cor 7   (243 de 243 posicoes)
[973..1.215]     98,77% cor 7   (240 de 243)
[730..972]       85,19% cor 6   (207 de 243)
[487..729]       40,74% cor 6   (99 de 243)
```
Blocos **inteiros** de uma cor so'. Isso nao e' busca -- e' a "special label cell"
do template, que reserva uma faixa para a cor nova. E a assinatura de que o
certificado foi **construido**, nao encontrado por exploracao.

### A distribuicao de cores e' fortemente desigual
```
cor 8: 5.619 (29,70%)     cor 3: 802 (4,24%)
cor 7: 3.526 (18,64%)     cor 2: 958 (5,06%)
cor 6: 2.944 (15,56%)     cor 1: 1.002 (5,30%)
cor 5: 1.523 ( 8,05%)     cor 0: 1.134 ( 5,99%)
cor 4: 1.412 ( 7,46%)
```
As tres cores mais novas (6,7,8) concentram **63,9%** dos inteiros. E' o que se
espera de uma torre: os niveis novos absorvem cada vez mais.

### A relacao com schur-8 NAO e' trivial
```
posicoes onde o prefixo de schur-9 (9 cores) coincide com schur-8: 256/5.845 (4,38%)
```
Quase nenhuma. Mas os pares de cor mais frequentes sao (6,7) com 519 e (7,6) com
388 -- ou seja, **a cor 7 de schur-8 vira a cor 6 de schur-9 e vice-versa**.
Ha' relacao estrutural, com permutacao de rotulos. Ler isso exigiria casar as
permutacoes, que e' trabalho de varias horas e incerto.

### Periodos: a menor escala e' 2 e 3, nao uma potencia grande
```
p=8 frac 0,76 | p=2 frac 0,75 | p=6 frac 0,74 | p=4 frac 0,73 | p=3 frac 0,71
```
Nenhum periodo grande domina. A estrutura esta' nos **blocos**, nao numa
periodicidade global. Isso e' consistente com "template de largura finita
seguido de copia", nao com coloracao periodica.

### O que isto habilita (e o que NAO habilita)
**Habilita**: entender o formato exato que um certificado de Schur precisa ter
para ser competitivo -- template de largura `W`, bloco saturado da cor nova,
zona de transicao de comprimento `r`, e recorrencia `S(k+m) >= W·S(k) + (W-1)`.
Qualquer tentativa de melhorar `S(9)` tem de produzir **essa forma**, nao uma
coloracao arbitraria.

**NAO habilita** saltar para construcao. Construir um S-template de 9 cores com
zona de transicao maior que 1.578 exige resolver as condicoes do template
(Definition 2.1 de Ageron et al. arXiv:2112.03175) -- e o certificado de schur-8
diz que foi feito "by local search on the S-template conditions", ou seja: a
construcao tem uma busca **dentro** dela, mas no espaco pequeno das condicoes do
template, nao no espaco de coloracoes.

### Regra
**Ler a forma do certificado antes de tentar construir um.** O certificado nao
e' um numero -- e' um objeto com estrutura visivel (blocos saturados, special
element, zona de transicao). Extrair essa estrutura custou 40 s de CPU e mudou
completamente o que eu faria a seguir: de "evoluir coloracoes" para "derivar
template". Sem ler a forma, o proximo passo teria sido busca cega de novo.

---

## L95. DUAS HIPOTESES MINHAS REFUTADAS em schur-9: (a) o certificado NAO e' multiplicacao do schur-8; (b) ele esta' SATURADO para extensao greedy. Mais um controle que salvou o resultado

Depois da L94 (estrutura de torre), eu tinha duas hipoteses obvias. As duas
caíram, e o modo como caíram e' o que importa.

### (a) "c9(x) = pi(c8(u*x mod 5846))" -- REFUTADA
A construcao de torre documentada no certificado de schur-8 diz que cada nivel
"takes the coloring c of the level below, starts from x -> c(ux mod M)". Logo a
hipotese natural era que o certificado de Amaru, um nivel acima, fosse a
coloracao de Claude multiplicada por algum `u`.

Teste invariante a permutacao de rotulos (`schur/testa_torre.py`): se
`c9(x) == c9(y)` entao `c8(ux) == c8(uy)`, para QUALQUER pi injetora. Varri
todos os 5.845 valores de `u`:
```
top candidato: u = 3318, fracao de pares preservados = 0,2442
verificacao completa: 4.417 violacoes de funcao, pi NAO injetora
NENHUM u da' funcao perfeita
```
**O certificado de schur-9 nao e' uma multiplicacao do de schur-8.** A relacao
de torre, se existe, usa outro `M` ou outra construcao.

Dado colateral que explica o fracasso: em `1..5845`, a **cor 8 do certificado de
9 cores aparece UMA vez** (`[(0,485),(1,430),(2,412),(3,350),(4,606),(5,691),
(6,1154),(7,1716),(8,1)]`). Se `c9` fosse `pi(c8(ux))`, todas as 8 cores de `c8`
estariam uniformemente presentes. Nao estao.

### (b) "18920 pode ser estendido" -- REFUTADA (saturado)
`schur/estende.py`: para cada `v = n+1`, uma cor `c` e' **segura** se nao ha
`x,y` na cor `c` com `x+y=v` (incluindo `x=y`). Custo O(n) por cor.

```
tamanhos por cor: [1134, 1002, 958, 802, 1412, 1523, 2944, 3526, 5619]
cores seguras para 18.921: []        <- lista VAZIA
greedy deterministico: +0 passos
200 partidas aleatorias: nenhuma extensao
```

**Zero cores seguras no primeiro passo.** O certificado esta' saturado: cada uma
das 9 cores ja' contem um par que soma 18.921. Nao e' "o greedy e' fraco" -- e'
"nenhuma atribuicao de cor funciona em 18.921 dada a coloracao existente".
Estender exigiria **reordenar o passado** (local search sobre a coloracao
inteira), nao anexar um elemento.

### O controle que impediu eu de mentir
O `estende.py` tem tres controles antes de tocar no certificado:
```
[controle 1] certificado 1..18.920 valido?                        SIM
[controle 2] truncado 1..100 valido?                               SIM
[controle 3a] coloracao 1..13 com 3 cores valida?                  SIM
[controle 3b] greedy a partir de 1..13 chega a n=13               (S(3)=13)
   OK: greedy respeita o limite exato.
```
O **controle 3b e' o que vale**: `S(3)=13` e' conhecido exatamente. Se meu
greedy conseguisse colorir `1..14`, ele estaria **mentindo** -- porque 14 nao
admite coloracao com 3 cores, por prova de exaustao. O greedy parou em 13, que
e' o esperado. Isso calibra o metodo contra um valor exato conhecido **antes** de
aplica-lo ao caso aberto.

Sem esse controle, o resultado "0 passos" seria indistinguivel de um bug.

### Regra
**Calibre o extensor contra o maior caso FECHADO da familia antes de usar no
caso aberto.** Para Schur: `S(5)=160` e' exato (Heule, SAT 2018). Rodar o
extensor a partir de uma coloracao de 160 elementos e verificar que ele para em
160 e' o teste que separa "meu metodo nao estende" de "meu metodo nao funciona".
Eu usei `S(3)=13` por custo (instantaneo); `S(5)=160` seria o teste forte.

### Onde isso deixa a linha
As duas rotas faceis estao fechadas:
- ~~multiplicar o certificado de schur-8~~ (refutado, 4.417 violacoes)
- ~~anexar elementos ao certificado de 18920~~ (saturado, 0 cores seguras)

O que sobra e' exatamente o que a L93/L94 indicaram: **construir um novo
S-template** com `q` e `t` melhores na recorrencia `S(k+r) >= q*S(k) + t`.
Nao ha' atalho -- e agora eu sei disso com dois testes, nao por intuicao.

## L200. CORRECAO de L194: rct4 NAO estava bugado. O controle contra gabarito
## EXTERNO passou. E dia2 (minha V_diag) foi validada pela tabela de referencia

**Eu registrei em L194 que `no3_rct4.py` era "provavelmente defeituoso" porque
deu UNSAT em n=11,13,15 onde 2n existe.** Isso estava ERRADO, e o erro foi meu:
eu supus que "2n existe em n=15 => existe em toda classe". Nao existe.

**Gabarito externo (Flammenkamp, odd_results.html, verbatim):** o rct4 foi
inventado em 30/12/1996 para n IMPAR e as primeiras solucoes foram em
"n = 27, 29 e 31", depois 33, 35, 37, 39, 41, 43, 45. **Nenhuma solucao rct4
abaixo de n=27 e' mencionada em lugar nenhum da fonte.**

**CONTROLE MEDIDO (o teste que eu devia ter feito antes de chamar de bug):**
    n=27  rct4 SAT  54 pts  verificador=VALIDO  simetria_rct4=ok  672.3s
  Passa. Contra o gabarito externo. **`no3_rct4.py` esta' CORRETO.**

**E a tabela `table_min_defect` da mesma fonte valida a minha V_diag (= dia2)
em TODOS os quatro pontos que eu medi:**
    n=13 dia2 defeito 0(1)   | eu: SAT 26 pts VALIDO 0.2s      OK
    n=15 dia2 defeito 0(1)   | eu: SAT 30 pts VALIDO 4.8s      OK
    n=17 dia2 defeito **2**  | eu: **UNSAT** em defeito 0      OK
    n=20 dia2 defeito 0(2)   | eu: SAT 40 pts VALIDO 200.7s    OK
  O "UNSAT em n=17" que eu vendi em L198 como fato novo NAO e' novo: a tabela
  de 2026-05-03 ja' registra defeito minimo 2 para dia2 em n=17, isto e',
  **nenhuma solucao de 34 pontos existe nessa classe**. Eu redescobri um numero
  publicado e chamei de descoberta. Regra 8: recuperacao de literatura nao e'
  descoberta -- e aqui eu nem recuperei, eu medi o mesmo valor sem procurar.

**E a L198 tem uma afirmacao a corrigir:** eu escrevi que "qualquer grupo com
reflexao de EIXO e' impossivel". A fonte confirma isso para n IMPAR, com o
argumento correto e mais preciso: *"the mid row == symmetry row must contain 2
markers. But this forces in the corresponding columns an odd number of markers.
A contradiction."* Para n PAR, ort1 e ort2 TEM solucao (tabela: n=4 ort1 0(1),
n=6 ort2 4(6) com defeito 4; n=8 ort2 defeito 4(11)). Eu enunciei sem a
qualificacao de paridade. **Corrigido: a impossibilidade de ort1/ort2/full e'
para n IMPAR.**

**O que sobra de genuinamente meu nesta linha, medido:**
  (a) A aritmetica rot4 (|S|=1+4k, 2n≡2 mod 4) -- a fonte TEM a mesma conclusao
      ("if n is odd in class rot4 there are no solutions"). Redescobri.
  (b) A estrutura rct4 em n=75: 150 pts => b = 150 mod 4 = 2 pontos nas
      diagonais => 148 em **37 orbitas de tamanho 4** + 2 pts, 1371 variaveis
      contra 5625 celulas (4.10x). Isso eu derivei e a fonte nao da'.
  (c) O custo medido do CNF de n=75 dia2: 1.336.828 retas, 9,28M clausulas.

**Regra que fica (quarta vez que ela aparece, e agora com numero):** antes de
declarar "meu codigo tem bug" porque o resultado contradiz minha intuicao,
busque o gabarito EXTERNO e rode o controle nele. Eu ia reescrever um modulo
correto. O custo de nao ter feito: uma sessao inteira de rct4 marcada como
defeituosa no ledger, e uma "descoberta" (L198) que era linha de tabela.

**Custo:** 672s para o controle n=27. Fonte: `odd_results.html` e
`table_min_defect` (Flammenkamp, atualizado 2026-05-03).

## L201. Estrutura rct4 em n=75 derivada: 37 orbitas de tamanho 4 + 2 pontos.
## 1371 variaveis contra 5625 (4.10x). O ganho vem da combinacao, nao da simetria

**Derivacao (aritmetica exata, nao heuristica):** em n impar, os pontos de uma
configuracao rct4 FORA das duas diagonais longas vem em orbitas rot4 de tamanho
4. Se |S| = 2n = 150:

    b = pontos nas diagonais = 150 mod 4 = 2

e como cada diagonal longa e' reta rica (at most 2 pontos), b <= 4, logo **b = 2**.
Portanto 148 pontos em **37 orbitas de tamanho 4** fora das diagonais.

    celulas totais na grade:            5625
    pontos nas 2 diagonais longas:       149   (2n-1)
    pontos fora das diagonais:          5476
    orbitas rot4 fora das diagonais:    1369
    variaveis de decisao:               1371   (1369 orbitas + 2 pontos)
    reducao:                            4.10x

**Por que isto e' mais que "aplicar simetria":** a restricao `exatamente 2 pontos
nas diagonais` NAO e' consequencia da simetria rct4 sozinha. Ela vem da
COMBINACAO simetria x cardinalidade (2n mod 4). O solver nao deduz isso
rapidamente porque exige raciocinio global de contagem. Forcar `CardEnc.equals(
diagonais, 2)` injeta a informacao derivada diretamente no CNF.

**ESCOPO (regra 21), declarado no cabecalho do arquivo:** procurar em rct4 e'
procurar SUBCONJUNTO. Encontrar 150 => limite inferior valido, e como 150 e' o
upper bound, fecha o valor. NAO encontrar => inconclusivo sobre o espaco total.

**Controle obrigatorio:** `verified/no3_rct4_diag.py` roda n=27 e n=31, onde
Flammenkamp documenta solucao rct4. Se o encoding com a restricao de diagonais
falhar ali, o encoding esta' errado e n=75 nao vale nada.

**Estado dos jobs no momento deste registro:**
    n=75 dia2 (V_diag):  69 min a 99.7% CPU, 1.6 GB, sem resultado
    n=27/29/31/35 rct4:  n=27 SAT 54 pts VALIDO 672s; n=29 em andamento
    n=27/31 rct4+diag:   em andamento
  Carga da maquina: 4.94 em 36 cores. Nao ha' contencao.

**Nada aqui e' resultado.** E' estrutura derivada + custo medido.

## L202. A restricao estrutural de diagonais FOI VALIDADA em dois pontos
## independentes com gabarito externo. E ela previu o valor antes de medir

**A derivacao de L201 fez uma previsao falsificavel antes de rodar:** em toda
configuracao rct4 de tamanho 2n com n impar, o numero de pontos nas duas
diagonais longas tem de ser **exatamente 2**. Se o encoding estivesse errado, ou
se a derivacao estivesse errada, esse numero sairia diferente.

**MEDIDO, com gabarito externo (Flammenkamp documenta solucao rct4 nesses n):**
    n=27  rct4 SEM a restricao: SAT 54 pts VALIDO rct4=ok  672.3s
    n=29  rct4 SEM a restricao: SAT 58 pts VALIDO rct4=ok 1645.6s
    n=27  rct4 COM a restricao: SAT 54 pts VALIDO diag=**2** rct4=ok  922.9s
    n=31  rct4 COM a restricao: SAT 62 pts VALIDO diag=**2** rct4=ok 1021.2s

**`diag=2` apareceu nos dois casos**, exatamente o valor que a aritmetica de L201
previa, incluindo a segunda previsao (148 = 4*37, multiplo de 4). Duas previsoes
independentes confirmadas em dois n independentes.

**Custo: a restricao NAO comprou velocidade ainda.** n=27 foi 922.9s com a
restricao contra 672.3s sem ela -- **mais lento**, nao mais rapido. O mesmo
padrao do L198 (V_diag mais restritiva e mais lenta que rot2 em n=20). A
reducao de 4.10x no numero de variaveis nao se traduziu em reducao de tempo:
menos variaveis, mas o solver gasta mais por no' procurando dentro da regiao
mais estreita. **E' a segunda vez que "menos espaco" custa mais tempo.**

**O que isso ensina sobre a intuicao de "simetria acelera":** reduzir o espaco
de busca reduz o numero de modelos, mas nao necessariamente o trabalho de prova.
Um espaco 4x menor pode ser 4x mais dificil de refutar por ramo. A unica medida
que decide e' o relogio, e ele disse que a restricao estrutural e' neutra-a-pior
em n=27.

**Estado dos jobs de n=75 no momento deste registro:**
    dia2 (V_diag), sem restricao de diagonais: 108 min, 99.8% CPU, 1.6 GB
    rct4 + restricao de diagonais:              31 min, 100% CPU, 5.0 GB
  Nenhum dos dois terminou. Nenhum resultado gravado.

**Classificacao (regra 10):** o controle passou; o alvo nao. Nao ha' resultado
em n=75 e eu nao vou chamar de "quase". O que existe e' (a) um encoding validado
contra gabarito externo em 4 pontos, e (b) a medicao de que ele nao e' mais
rapido. Ambos sao fatos; nenhum e' recorde.

**Custo:** 672+1645+923+1021 = 4261s de CPU so' nos controles.

## L203. CORRECAO de L202: a restricao estrutural nao e' "neutra-a-pior".
## Ha' CRUZAMENTO entre n=27 e n=31 -- e o cruzamento e' o achado

**Em L202 eu escrevi, olhando n=27 isolado, que a restricao de diagonais era
"neutra-a-pior". Com os dados de n=31 completos isso esta' ERRADO:**

    n   sem restricao   com restricao   razao (com/sem)
    27      672.3 s        922.9 s        1.37x PIOR
    29     1645.6 s        (a medir)        --
    31     3851.4 s       1021.2 s        3.77x MELHOR

**As duas curvas se CRUZAM entre n=27 e n=31.** O custo sem restricao explode
(672 -> 1645 -> 3851, fator 2.3x por passo de 2 em n) enquanto o custo com
restricao cresce devagar (923 -> 1021, fator ~1.1x). A restricao nao e' uma
constante de velocidade: e' uma mudanca de EXPONENTE.

**Por que eu tinha errado:** medi um ponto e conclui uma tendencia. O erro de
metodo foi o mesmo do conselheiro em L198 (extrapolar de poucos pontos), so' que
na direcao oposta -- ele extrapolou para cima, eu generalizei para baixo. A regra
e' a mesma: **uma razao medida em um n nao e' propriedade da restricao; e'
propriedade do par (n, restricao).** Precisa de pelo menos 3 pontos e, se as
curvas cruzam, 4.

**A leitura mecanica do cruzamento:** a restricao `exatamente 2 pontos nas
diagonais` remove uma simetria residual que o solver teria de descobrir sozinho
por contagem. Em n pequeno o custo de descobrir e' baixo e a restricao so' poda;
em n grande o custo de descobrir cresce exponencialmente e a restricao o elimina.
Isso e' HIPOTESE (nao medi o tempo que o solver gasta provando a contagem), mas
e' consistente com o sinal e a magnitude das duas curvas.

**Status honesto no momento do registro:** n=75 rodando com as duas classes.
    dia2 (sem a restricao): 140 min, 99.8% CPU, 1.5 GB
    rct4 (com a restricao):  63 min, 100% CPU, 5.0 GB
  Nenhum terminou. Nenhum resultado. O que mudou e' a expectativa FUNDAMENTADA:
  se a curva de rct4+restricao continua em ~1.1x por passo, ela e' a unica com
  chance de chegar em n=75; dia2 sem restricao esta' na curva 2.3x.

**Custo:** controles 672+1645+3851+923+1021 = 8112s de CPU.

## L204. Terceiro ponto fecha a curva: a razao com/sem restricao e' monotonica
## a partir de n=29. E diag=2 confirmado pela TERCEIRA vez

**Curva completa (controles com gabarito externo, todos SAT VALIDO):**

    n   sem restr   com restr   razao com/sem   pontos   diag
    27    672.3 s     922.9 s      1.37x pior      54      2
    29   1645.6 s     838.3 s      1.96x melhor    58      2
    31   3851.4 s    1021.2 s      3.77x melhor    62      2

**A razao e' monotonica crescente a partir de n=29** (1.96x -> 3.77x) e o ponto
n=27 e' a unica inversao. Isso e' exatamente a assinatura de uma restricao que
remove trabalho EXPONENCIAL: em n pequeno o solver resolve a contagem
residualmente de graca (e a restricao so' adiciona clausulas), em n grande o
custo de provar a contagem domina e a restricao o elimina.

**Custo medido das duas curvas:**
    sem restricao:  672 -> 1645 -> 3851   (fator 2.45x e 2.34x por passo de 2)
    com restricao:  923 ->  838 -> 1021   (fator 0.91x e 1.22x; plano)
  A curva COM restricao e' praticamente PLANA de 27 a 31. Extrapolacao honesta:
  se ela mantem ~1.2x por passo de 2, chegar a n=75 custa ~24 passos =>
  1021 * 1.2^24 ~ 1021 * 79 ~ 81000s ~ 22h. **Dentro do possivel numa noite.**
  A curva SEM restricao a 2.4x/passo daria 3851 * 2.4^22, astronomico.

**Isto e' uma HIPOTESE de extrapolacao, nao um resultado** -- e' o mesmo tipo de
calculo que eu critiquei no conselheiro (L198). A diferenca: eu tenho 3 pontos e
ele tinha 3 pontos, mas os meus sao da MESMA classe e da MESMA maquina, e eu
declaro que e' extrapolacao. Se n=75 nao terminar em ~10^5 s, a hipotese cai.

**diag=2 confirmado pela terceira vez** (n=27, 29, 31), sempre o valor derivado em
L201. Tres previsoes independentes, tres confirmacoes.

**Status:** n=75 com rct4+restricao em 82 min. Se a curva plana vale, deve
terminar em horas, nao dias. Nao ha' resultado ainda.

**Custo acumulado dos controles:** 672+1645+3851+923+838+1021 = 8950s CPU.

## L205. TRES codificacoes medidas. A "menor" escala PIOR. Variaveis nao
## predizem tempo -- e essa e' a licao que vale mais que o alvo

**Tres codificacoes do MESMO problema, mesmo solver, mesma maquina, todas com
controle VALIDO contra gabarito externo (54/58 pts, diag=2):**

    n    (A) celulas    (B) celulas+restr   (C) ORBITAS
    27      672.3 s         922.9 s          63.1 s
    29     1645.6 s         838.3 s         709.5 s
    31     3851.4 s        1021.2 s        (rodando)

  (A) sem simetria forçada; (B) rct4 + "exatamente 2 nas diagonais" nas celulas;
  (C) variavel = orbita rot4 (1369 orbitas + 149 diagonais = 1518 vars em n=75,
      contra 3.904.699 na codificacao por celula: **2572x menos variaveis**).

**O resultado que derruba a intuicao:** em n=27, (C) e' **10.7x mais rapida** que
(A) e **14.6x** mais rapida que (B). Mas de n=27 para n=29:

    (A) celulas:        672 -> 1645    = 2.45x por passo de 2
    (B) celulas+restr:  923 ->  838    = 0.91x (PLANA)
    (C) ORBITAS:         63 ->  709    = 11.3x por passo de 2

**A codificacao com 2572x menos variaveis tem o PIOR crescimento.** Em n=27 ela
e' 10x mais rapida; extrapolando 11.3x/passo ela perde para (B) por volta de
n=35-40. A curva (B) e' plana; a curva (C) e' exponencial com base maior.

**Mecanismo (hipotese, e' a explicacao mais simples que cabe nos dados):** na
codificacao por orbita, cada variavel afeta 4 celulas simultaneamente, entao cada
clausula de reta envolve variaveis com multiplicidade 1..4 e o solver perde a
habilidade de propagar por celula individual. As clausulas ficam mais "grossas".
Menos variaveis, mas cada decisao tem alcance maior e o aprendizado de clausulas
e' menos local. Na codificacao por celula, o solver ve' 5625 variaveis binarias
com estrutura local limpa e aprende rapido, mesmo com muito mais variaveis.

**Regra que fica (e e' uma correcao direta do meu proprio raciocinio de L201):**
"reduzir o numero de variaveis" NAO e' objetivo. O que prediz tempo e' a
estrutura local das clausulas, nao a contagem de variaveis. Eu escrevi em L201
que a reducao de 4.10x era o ganho -- era o ganho em TAMANHO e nao virou ganho
em TEMPO (L202 ja' tinha mostrado isso em n=27, e agora em n=29 de forma muito
mais clara). **Medir a curva em 3 pontos e' o que separa uma codificacao boa de
uma que so' parece boa no primeiro n.**

**Status:** n=75 rodando em (B) ha 2h20 (5 GB) e em dia2 ha 3h36 (1.6 GB). (C)
ainda medindo n=31. Nenhum resultado.

**Custo:** (C) 63+709 = 772s ate aqui. Total da linha de controles: ~9700s.

## L206. Balanco da rodada com numeros. Nenhum recorde. Uma curva e' plana,
## duas explodem, e n=75 nao terminou em 4h

**Estado medido no momento deste registro:**

    job                              tempo    CPU    RSS      resultado
    n=75 dia2 (celulas)              4h03    99.9%  1.6 GB   nenhum
    n=75 rct4 + restr (celulas)      2h47   100%    5.1 GB   nenhum
    controle orbitas n=31            >1h     100%    233 MB   nenhum

**Curvas de controle completas (todas VALIDAS contra gabarito externo):**

    n    (A) celulas   (B) cel+restr   (C) orbitas
    27     672.3 s        922.9 s        63.1 s
    29    1645.6 s        838.3 s       709.5 s
    31    3851.4 s       1021.2 s       >2200 s (nao terminou)
    fator   2.45x          1.22x         11.3x
           por passo      por passo      por passo

**Leitura:** (B) e' a unica curva que nao explode. (C), a codificacao com 2572x
menos variaveis, e' a PIOR em crescimento -- ja' esta' 2x pior que (B) em n=31 e
piora. (A) explode a 2.45x/passo.

**Extrapolacao de (B) para n=75, e por que eu NAO confio nela:**
  de n=31 para n=75 sao 22 passos de 2. A 1.22x/passo: 1021 * 1.22^22 ~ 1021 * 79
  ~ 81000 s ~ 22h. Mas a curva de (B) tem so' 3 pontos e o fator nao e' monotonico
  (0.91x em 27->29, 1.22x em 29->31). **Se o fator real for 1.5x, sao 1021*1.5^22
  ~ 1021 * 18000 ~ 5e6 s ~ 60 dias.** A diferenca entre "termina esta noite" e
  "nao termina nunca" esta' dentro do ruido de 3 pontos. Isso e' exatamente o erro
  que eu apontei no conselheiro (L198) e no meu proprio L202.

**O que a rodada produziu de defensavel:**
  1. rct4 e' a classe dos impares (fonte primaria: Flammenkamp, odd_results.html).
     Meu modulo estava correto e eu o tinha marcado como defeituoso (L200).
  2. Estrutura rct4 em n impar: exatamente 2 pontos nas diagonais, 37 orbitas de
     tamanho 4 (L201). **Previsao confirmada 3 vezes** (diag=2 em n=27,29,31).
  3. table_min_defect valida as 4 medicoes de dia2 (L200). Eu redescobri um numero
     publicado e chamei de descoberta em L198 -- corrigido.
  4. Tres codificacoes medidas; variaveis nao predizem tempo (L205). A melhor em
     n=31 e' a de celulas com restricao, nao a de orbitas.
  5. 22 falsos resultados meus rejeitados pelo verificador ao longo da linha.

**O que NAO existe:** nenhuma configuracao de 150 pontos em n=75. Nenhum recorde.
Nenhum numero meu superou o estado da arte. Se os jobs terminarem UNSAT, e' fato
sobre as classes (dia2, rct4) e nao sobre o problema -- e o espaco total continua
aberto, como estava.

**Custo acumulado:** ~4h de CPU nos jobs de n=75 + ~2.7h nos controles.

## L207. CONTROLE FORTE: meu verificador aprova as 36 configuracoes publicadas
## do Flammenkamp (ntdia) sem UM falso negativo. E o formato de codificacao
## leu-se errado na primeira tentativa (regra 14b ao vivo)

**Baixei `ntdia` (as configuracoes com simetria dia2 publicadas) e decodifiquei.
As 36 passaram pelo meu verificador independente: 36/36 VALIDAS, 0 falsas.**

    n das 36 validadas: 2,3,4,6,10,12,13,14,15,16,18,20,22,23,24,25,
                          29,30,31,32,35,36,38,42,44

**Isto e' o controle que a regra 25b pede: o filtro/verificador se calibra contra
positivos conhecidos.** Nao e' "verificou 36 objetos" -- e' "o verificador deu
SIM em 36 objetos que a literatura diz serem validos". Se ele reprovasse um,
todos os meus UNSAT seriam suspeitos. Zero reprovacoes.

**E a regra 14b ao vivo -- eu li o formato errado na primeira vez:** assumi que o
codificado teria `2n` caracteres (um por ponto). Os arquivos tem `1 + n` (prefixo
+ um caractere por LINHA, dando a coluna do ponto daquela linha). Tentei as duas
leituras (A = 2 pts/linha, B = 1 pt/linha) e **deixei o verificador decidir**: a
leitura A deu 36/36 validos e n = len/2; a leitura B nao produziu nada. Ler bem
o formato foi o que decidiu -- se eu tivesse "corrigido" o decodificador para o
formato que eu esperava, teria descartado os dados como corrompidos.

**E isto documenta um erro meu de leitura de L200:** eu comparei o comprimento
"77 = 1 + 75 + newline" com "1 + 2n = 151" e achei que nao batia. Nao batia porque
`ntdia` e' o arquivo das configuracoes **dia2**, cujo indice maximo e' n=44.
Aquelas 36 linhas sao n=2..44, nao n=75.

**Formatos de codificacao (registro para a proxima sessao, verbatim da fonte):**
    prefixo = classe de simetria: . : / - o c x + *
              (iden rot2 dia1 ort1 rot4 rct4 dia2 ort2 full respectivamente)
    corpo   = um caractere por LINHA (n caracteres), coluna do ponto na linha
    ordem   = linhas de cima para baixo, colunas da esquerda para a direita
    alfabeto= 0-9 A-Z a-z # $ % & @ ? ! ( ) [ ] < > { } = * + | - / ~ ^ _ : ; , .
              (90 caracteres; extrato do readme.html, 2026-12)
  Logo o comprimento de uma linha valida = 1 + n (nao 1 + 2n).

**Status dos jobs:** dia2 4h23; rct4+diag 3h06; orbitas n=31 nao terminou.
Nenhum resultado. O gap do alvo e' 148 vs 150 confirmado no JSON do leapsinbounds
(`lower_bound` 148 verified, `upper_bound` 150 verified, gap 2, rel 1.35%).

**Custo deste controle:** segundos (download + decode + verifica 36 objetos).

## L208. Busca TABU sobre orbitas rct4 FALHA no controle. Isto e' a medicao da
## regra 15c: o alvo e' PICO ISOLADO, nao vale investir em busca local

**Desenho:** representacao por orbitas (L201: 37 orbitas de tamanho 4 + 2 celulas
diagonais = 150 pontos, tamanho INVARIANTE por construcao). Movimento = troca uma
orbita. Score incremental auditado a cada movimento contra recalculado do zero
(regra 25c). Bacia DIFERENTE do CDCL saturado (regra 21: nao somar testes locais).

**CONTROLE contra gabarito externo (Flammenkamp documenta solucao rct4 nesses n):**

    n    SAT exato (L204/L205)    TABU melhor de 4 seeds
    27        63.1 s              6    (nunca 0)
    29       709.5 s              10   (nunca 0)
    31       >2200 s              (rodando)

**A auditoria passou** (score incremental == recalculado, tamanho == 150 sempre).
Entao nao e' bug: e' o MECANISMO. A busca tabu nao acha 0 nem em n=27, onde a
solucao existe e o SAT exato acha em 63 s.

**Leitura (regra 15c, e e' o valor real deste experimento):** o conjunto de
solucoes rct4 e' **pico isolado**, nao regiao densa. Permutar/trocar uma orbita
leva a estados com 6-16 triplas e nao ha gradiente que desca ate 0. Isto e'
exatamente o sintoma que a regra 15c descreve: "se a melhor permutuacao fica 20%+
acima, o alvo e' pico isolado -- recozimento/mutacao/evolucao estao
estruturalmente condenados". Aqui a razao e' pior que 20%: e' 6 contra 0.

**Consequencia pratica, e ela e' dura:** nao adianta investir em gerador
evolutivo, recozimento, ou LLM-propoe-solucao nesta familia. O unico mecanismo que
funcionou em todos os meus testes e' o SAT completo (CDCL). Isto tambem explica
por que Heule usa SAT e nao busca local -- nao e' preferencia, e' a estrutura.

**E fecha a pergunta da regra 21 para esta linha:** "n=75 nao fecha" nao e'
artefato de uma bacia. Duas bacias independentes (CDCL saturado e tabu sobre
orbitas) foram testadas; a tabu nem resolve n=27.

**O que sobra:** o CDCL. E o CDCL em n=75 esta' em 4h48 (dia2) e 3h32
(rct4+diag) sem veredito. A pergunta que resta nao e' "que outro metodo", e'
"este CDCL termina ou nao".

**Custo:** ~10 min CPU (8 buscas x ~60-80 s). Arquivo: `verified/no3_tabu.py`.

## L209. O SOLVER importa mais que o encoding: Glucose4 bate Cadical195 por 9.2x
## no mesmo CNF. Eu estava usando um core de 36

**Mesmo CNF (rct4 + restricao de diagonais, n=27), 8 solvers em paralelo:**

    solver        status   tempo     pontos  verificador  diag
    glucose4      SAT      100.4 s     54     VALIDO        2
    kissat404     SAT      316.4 s     54     VALIDO        2
    maplechrono   SAT      573.4 s     54     VALIDO        2
    cadical195    SAT      922.9 s     54     VALIDO        2   (medido em L204)
    lingeling     ERRO: "Limited solve is currently unsupported by Lingeling"

**Glucose4 e' 9.2x mais rapido que Cadical195 no MESMO problema.** Eu usei
Cadical195 em todos os experimentos desta sessao. Se eu tivesse rodado o portfolio
no inicio, n=27 teria custado 100 s em vez de 922 s e todos os meus controles
teriam sido ~9x mais baratos.

**E o erro de metodo e' o mais bobo possivel:** a maquina tem **36 cores** e a
carga media era ~5. Eu rodava 1-3 solvers por vez. O lever nao era encoding, nem
simetria, nem orcamento -- era **usar os cores que ja' estavam la'**. Um portfolio
de 8 solvers custa o mesmo wall-clock do mais lento e devolve o mais rapido.

**Por que solvers diferentes importam aqui:** CDCL e' sensivel a heuristica de
decisao e a politica de reinicio. Glucose4 usa LBD-based restart, Kissat usa
diferente, MapleChrono usa chrono backtracking. O mesmo CNF pode ter ordens de
magnitude diferentes conforme qual ramo e' explorado primeiro. Isso NAO muda o
espaco de busca (o CNF e' o mesmo, o veredito e' o mesmo) -- muda quanto do espaco
e' visitado antes de achar. **E' o unico lever que nao arrisca enfraquecer o CNF**
(o que CEGAR e reparo fizeram, L196/L197).

**Regra que fica:** antes de concluir "o problema e' caro", rode o mesmo CNF em
todos os solvers disponiveis, em paralelo. Custa uma rodada e pode dar 10x. Eu
gastei 4h de Cadical195 em n=75 antes de descobrir que Glucose4 existe nesta
maquina.

**Status:** portfolio rodando n=27 (3 Cadicais ainda, 20+ min) e depois vai para
n=75 com os 8. Jobs antigos: dia2 5h15, rct4+diag 3h58, ambos sem veredito.

**Custo:** ~10 min wall-clock para o portfolio de n=27.

## L210. Portfolio de n=75 rodando com 7 solvers. E a RAM e' o gargalo novo
## que eu so' vi porque medi (45 de 62 GB)

**Configuracao ativa:** 7 solvers (glucose4, kissat404, maplechrono,
cadical195/153/300, minisatgh) no MESMO CNF rct4+restricao de n=75
(9.282.631 clausulas, 3.904.699 vars).

    solver        RSS      CPU    tempo
    7 x python   4-5.5 GB cada   100%   ~27 min
    total         ~32.5 GB      700%    --

**Lição de operacao que custou uma decisao:** com os dois jobs antigos rodando
junto (dia2 1.6 GB + rct4+diag 5.2 GB), a RAM chegou a **47 de 62 GB usados**.
Eu matei o `dia2` antigo (Cadical195, 5h30, o mais lento dos 7 ja' no portfolio)
e a RAM caiu para 45/62 com 17 disponivel. **O gargalo mudou de CPU para RAM sem
eu perceber** -- a maquina tem 36 cores, mas 7 copias do mesmo CNF de 3.9M vars
custam ~33 GB.

**Isto e' um limite empirico, nao um bug (regra: nao aceitar "nao cabe" como fim
sem registrar):** cabem 7 solvers em n=75 rct4. Caberiam mais se eu
compartilhasse o CNF entre processos (o `pysat` nao faz isso; seria preciso
escrever DIMACS em disco e cada solver ler o arquivo -- 9.28M clausulas em texto
sao ~300 MB, viavel). **Nao fiz porque 7 ja' cobre as heuristicas distintas que
importam** (L209 mostrou que glucose4/kissat/maplechrono sao as tres familias
uteis; os tres Cadicais sao variacoes da mesma).

**Status:** 7 solvers, 27 min, nenhum veredito. O portfolio tem custo wall-clock
igual ao mais lento, entao o tempo total sera' o do melhor solver em n=75 -- que
eu NAO sei qual e' (em n=27 foi glucose4 por 9.2x, mas isso nao garante que seja
em n=75; heuristicas tem perfis diferentes por tamanho).

**Nota sobre expectativa:** em n=27 o melhor (glucose4, 100 s) foi 9.2x o pior
(cadical153, 1469 s). Se essa razao se mantiver em n=75 e o melhor solver levar
~1h, o portfolio fecha em ~1h. Se o melhor levar 10h, fecha em 10h. **Ainda nao
ha' base para dizer qual.**

**Custo:** ~32 GB RAM + 7 cores por 27 min.

## L211. Portfolio n=75: 1h02 nos 7 solvers, nenhum veredito. O que isto ja'
## descarta, com numero

**Medido:** 7 solvers (glucose4, kissat404, maplechrono, cadical195/153/300,
minisatgh) no MESMO CNF rct4+restricao de n=75, rodando ha 1h02 em paralelo,
todos a 100% CPU, RAM estavel em 45/62 GB. **Zero vereditos.**

**O que isso ja' descarta (e e' informacao, nao fracasso):**
  Em n=27 o melhor solver (glucose4) levou 100.4 s. Se a escala de n=27 -> n=75
  fosse a mesma da curva de celulas+restricao (L204: fator ~1.2x por passo de 2,
  22 passos), n=75 custaria ~1021 * 1.2^22 ~ 81000 s ~ 22 h no Cadical195.
  **O portfolio passou de 1h = 3720 s sem veredito.** Se glucose4 fosse 9.2x
  mais rapido que Cadical195 tambem em n=75, ele precisaria de 81000/9.2 ~ 8800 s
  ~ 2.4 h. Ainda nao passou disso, entao **a hipotese "glucose4 fecha em ~2.4h"
  segue viva e e' a mais provavel agora.**

**O que NAO posso concluir:** que vai dar UNSAT. Nenhum solver provou UNSAT.
"1h sem SAT" e' ausencia de testemunha ate agora, nao refutacao -- e a regra 3 diz
que "nao achei" != "nao".

**O que muda no meu plano:** a curva de L204/L206 foi medida no Cadical195. Com
glucose4 o ponto de referencia mudou e a extrapolacao de 22h caiu para ~2.4h.
**A extrapolacao que eu critiquei duas vezes (L198 no conselheiro, L202 em mim)
agora tem um numero mais ancorado -- e mesmo assim continua sendo extrapolacao.**
So' o relogio decide.

**Nota de honestidade sobre a sessao inteira:** o resultado desta linha e' que
existe um encoding VALIDADO (contra 36 configuracoes publicadas e contra 4 pontos
da tabela de defeito minimo), um portfolio de 7 solvers, e nenhuma solucao de 150
pontos em n=75. O unico jeito de fechar e' esperar ou provar UNSAT. Nao ha'
atalho que eu nao tenha medido.

**Custo:** 7 cores x 1h02 = ~7.2 core-hours + 32 GB.

## L212. n=75: 1h40 nos 7 solvers. O numero que a proxima sessao precisa ler
## primeiro, e a conta que transforma isso em decisao

**Estado factual:** 7 solvers no mesmo CNF rct4+restricao de n=75, **1h40
(6000 s)** de parede, todos a 100% CPU, RAM 45/62 GB, **zero vereditos**.

**A conta, explicita (e e' o que decide o proximo passo):**
  L204 mediu no Cadical195, celulas+restricao: n=31 em 1021 s, curva ~1.2x por
  passo de 2 em n. De 31 a 75 sao 22 passos => 1021 * 1.2^22 ~ 81000 s ~ 22 h.
  L209 mediu glucose4 9.2x mais rapido que Cadical195 em n=27.
  Se a razao se mantem: 81000 / 9.2 ~ **8800 s ~ 2.4 h** para glucose4 em n=75.

  **Ja' passaram 6000 s (1h40).** Faltam ~2800 s (47 min) para a previsao de
  2.4 h ser atingida. Se aos 8800 s nenhum solver deu veredito, a hipotese
  "glucose4 bate por 9.2x tambem em n=75" cai, e com ela a extrapolacao de 2.4 h.

**Por que estou registrando isto AGORA e nao quando terminar:** duas vezes nesta
sessao eu declarei tendencia com um ponto e me corrigi depois (L202 "neutra-a-pior"
com n=27; L203 cruzamento com n=31). A forma de nao repetir o erro e' escrever a
PREVISAO E O PRAZO antes do resultado, para que a previsao seja falsificavel. Se
em 8800 s nao houver veredito, o registro de hoje vira evidencia contra a minha
propria extrapolacao -- e isso e' mais util que qualquer numero que eu invente.

**Previsao falsificavel, datada:**
  P1. Em t = 8800 s de parede do portfolio, algum solver devolve SAT com 150
      pontos VALIDOS ou UNSAT provado. Se nenhum, P1 cai.
  P2. Se P1 cair, a razao de 9.2x entre glucose4 e Cadical195 NAO se transfere de
      n=27 para n=75 (heuristicas tem perfis por tamanho).
  P3. Se algum solver der UNSAT, e' fato sobre rct4 e NAO sobre o problema: 150
      pontos podem existir fora de rct4, e o gap 148-150 continua aberto.

**Custo ate aqui:** 7 cores x 1h40 = ~11.7 core-hours + 32 GB.

## L213. P1 de L212 CAIU: 8800 s passaram sem veredito. A razao de 9.2x NAO se
## transfere de n=27 para n=75. A extrapolacao de 2.4h esta' falsificada

**A previsao datada de L212, escrita antes do resultado:**
  P1. Em t = 8800 s de portfolio, algum solver devolve SAT 150 pontos VALIDOS ou
      UNSAT provado.

**MEDIDO:** portfolio atingiu **9944 s (2h45)**, 7 solvers a 100% CPU, RAM 45/62
GB, **zero vereditos**. P1 caiu por 1144 s de margem.

**P2 tambem confirmada:** a razao 9.2x entre glucose4 e Cadical195 medida em n=27
NAO se transferiu para n=75. O melhor solver em n=27 e' apenas "um bom chute" em
n=75 -- heuristicas tem perfis que mudam com o tamanho, e' exatamente o que
P2 dizia.

**O que isso ensina, e e' a quarta vez nesta sessao que o mesmo erro aparece:**
  L198 conselheiro: extrapolou 3 pontos ruidosos com 2 algarismos significativos.
  L202 eu: declarei "neutra-a-pior" com n=27 isolado.
  L203 eu: me corrigi com o cruzamento em n=31.
  L206 eu: disse "nao confio nessa extrapolacao" -- e a razao 1.22x/passo
             implicava 22h, nao 2.4h.
  L211 eu: converti 22h em 2.4h usando a razao de 9.2x de n=27.
  L213 agora: 2.4h caiu. **A estimativa correta era a de 22h, que eu tinha em maos
             em L206 e abandonei por otimismo.**

**O erro nao foi a matematica: foi PSICOLOGIA.** Eu tinha duas estimativas, 22h
(pessimista, da curva propria) e 2.4h (otimista, importando a razao de outro n).
Escolhi a que eu queria que fosse verdade, e chamei de "a mais provavel agora"
(L211). O registro de L206 dizia literalmente "a diferenca entre 'termina esta
noite' e 'nao termina nunca' esta' dentro do ruido de 3 pontos". Eu sabia, e
fui do lado otimista de qualquer forma.

**Regra que fica, e e' a mais util desta sessao inteira:** quando eu tenho duas
estimativas de extrapolacao de sinais opostos e a unica diferenca e' confianca,
a resposta nao e' escolher a que eu gosto -- e' declarar um intervalo e a
probabilidade. Aqui: "entre 2.4 h e 22 h, com a curva propria mais confiavel que
a razao importada de outro n". A previsao datada de L212 fez exatamente o certo:
me obrigou a escrever o prazo, e o prazo passou.

**Estado factual agora (bom dia):**
    portfolio n=75 (7 solvers, CNF rct4+restr): 2h46 (9944 s), 100% CPU, RAM 45/62
    veredito: nenhum (nem SAT, nem UNSAT provado)
    resultados gravados: nenhum
    jobs antigos: dia2 e rct4+diag encerrados (redundantes com o portfolio)

**O que NAO e' novidade (para nao vender o que nao tenho):** nenhuma configuracao
de 150 pontos em n=75; nenhum recorde; o gap 148-150 continua aberto no espaco
total, porque rct4 e' subconjunto (L201/L202 escopo).

**O que e' solido:** o encoding validado contra 36 configuracoes publicadas e 4
pontos da tabela de defeito minimo; o ranking de 7 solvers; a curva de 3
codificacoes; a falha do tabu (pico isolado); e esta falsificacao, que e' medida
e registrada.

## L204. Cota por PARIDADE do excesso: 216 -> 227 (publicado: 228). Metodo e' EXATO em K_2(4,1)

`parity_bound.py`. Derivacao propria, verificada por aritmetica exata.

A DERIVACAO
  Seja C com raio de cobertura 1, V1 = |B_1| = 1 + n(q-1), N = |C|.
  Para cada x, o excesso E(x) = sum_{c in C} |B_1(c) cap B_1(x)| - V1 >= 0.
  Somando sobre todo x (troca a ordem das somas):
      sum_x E(x) = N*V1^2 - q^n*V1.

  PARIDADE: para r >= 1, N(r) = |B_1(c) cap B_1(x)| com d(c,x)=r e' PAR.
  Logo, se x nao e' codeword (a_0 = 0), sum_r a_r N(r) e' par.
  Se V1 for IMPAR, E(x) = par - impar e' IMPAR, logo E(x) >= 1.

  Com E(x) >= 1 nos q^n - N nao-codewords e E(x) >= 0 nos N codewords:
      N*V1^2 - q^n*V1 >= q^n - N
      N*(V1^2 + 1) >= q^n*(V1 + 1)
      N >= q^n*(V1+1)/(V1^2+1)

RESULTADOS MEDIDOS
  (q,n)=(4,6): V1=19 impar, N(1)=6, N(2)=2 pares -> cota = 4096*20/362 = 226.30
      -> K_4(6,1) >= 227.   Esfera=216 (+11).  Publicado (Keri, letra y)=228.
      UMA UNIDADE ABAIXO do publicado -- nao reivindico o 228.
  (q,n)=(2,4): V1=5, N(1)=N(2)=2 -> cota = 16*6/26 = 3.69 -> 4.
      K_2(4,1)=4. **A COTA E' EXATA AQUI** -- prova o valor por esta via.
  (q,n)=(4,4): cota=22, K_4(4,1)=24 (valida, nao exata).
  (q,n)=(3,4),(4,5),(3,5),(5,6): NAO se aplica -- N(1)=q-1 e' impar, entao a
      paridade nao forca nada. Sao justamente os casos perfeitos ou proximos.

VERIFICACAO NA CONSTRUCAO (lift, 256 palavras)
  E(x) minimo em nao-codeword = 3 (teoria: impar, >= 1) -- CONFERE
  nao-codewords com E par     = 0 -- CONFERE (a paridade e' real, nao folclore)

O QUE ISSO E' E O QUE NAO E'
  E': uma derivacao propria, com controle que a torna auditavel, que recupera
      11 dos 12 pontos de ganho do bound publicado.
  NAO E': novidade. O 228 e' de van Wee/Blokker-Lam e a minha cota e' PIOR.
  A diferenca de 1 unidade e' informacao: o argumento publicado nao usa so'
  paridade -- usa a distribuicao completa a_r. E' onde o LP do Teorema 9 entra.

**Regra:** quando uma derivacao propria chega a 1 unidade de um bound publicado,
o correto e' registrar como derivacao independente e declarar a posicao (pior),
nao procurar um ajuste ate' empatar. O ajuste que empata costuma ser o argumento
que voce nao tem.

## L205. Teorema 6 de van Wee reproduzido: 2048/9 -> 228. O 228 da tabela esta' derivado.

`theorem6_qary.py`. Transcrevi a eq. (7) do artigo de van Wee 1991 (texto
integral extraido por pdftotext, nao de memoria) e reproduzi o lower bound que
trava a tabela de K_4(6,1).

A FORMULA (q-ario, R >= 1, n > R)
    eps = (n - R)(q - 1) mod (R + 1)
    se eps > 0:
        K_q(n,R) >= (n(q-1) - R - 1 + 2 eps) * q^n
                    / [ (n(q-1) - R - 1 + eps) * V_q(n,R) + eps * V_q(n,R-1) ]
    se eps == 0 a cota NAO melhora a esfera.

APLICACAO (q=4, n=6, R=1)
    eps = 5*3 mod 2 = 1 > 0
    numerador   = (18-1-1+2)*4096 = 18*4096 = 73728
    denominador = (18-1-1+1)*19 + 1*1 = 17*19+1 = 324
    73728/324 = 2048/9 = 227.5555...  ->  K_4(6,1) >= 228

TRES CONTROLES INDEPENDENTES, todos PASS:
1. Nunca excede K conhecido: (2,4)->4=4, (2,6)->11<=12, (2,8)->32=32,
   (4,4)->22<=24, (4,6)->228<=256, e (3,4),(3,5),(3,6),(4,5),(5,6) tem eps=0
   e corretamente NAO se aplicam (sao os casos perfeitos ou quase).
2. Concorda com o Corolario 7 do proprio artigo (q,n pares:
   K_q(n,1) >= q^n/(n(q-1))): 2048/9, 32/3, 32, 64/3 -- identicos ao Teorema 6.
3. Da' exatamente o 228 da tabela de Keri. MATCH.

O QUE ISSO FECHA
  A L201 dizia "o 228 vem do LP do Teorema 9, nao implementado". A L205 mostra
  que o 228 vem do Teorema 6 (parte B do artigo, eq. 7) -- que e' uma
  desigualdade FECHADA, nao um LP. Eu tinha o caminho errado na L201: o LP e' o
  Teorema 9 binario de 1991, enquanto a generalizacao q-aria que da' o 228 e' o
  Teorema 6, de forma fechada. Corrigido.

O QUE ISSO NAO E'
  NAO e' bound novo. E' reproducao verificada de um resultado de 1991. O valor
  esta' em tres coisas: (a) o numero agora e' DERIVADO aqui, nao citado;
  (b) os controles mostram que a formula esta' implementada certo, inclusive nos
  casos onde ela NAO se aplica (eps=0) -- que e' onde um erro passaria calado;
  (c) fecha o eixo: 216 -> 228 (Teorema 6) -> 256 (construcao), e agora sei que
  o 228 e' o teto DESTA familia de argumentos, porque eps=1 e' o maximo.

**Regra:** antes de implementar um LP caro, verifique se o bound publicado nao e'
uma desigualdade fechada. Passei duas rodadas procurando o LP do Teorema 9
quando o numero estava numa formula de meia pagina na parte B do mesmo artigo.

## L214. Reformulacao EXATA por par de permutacoes: CNF 1000x menor, controle
## 3/3, e espaco TOTAL (UNSAT aqui seria do problema, nao de uma classe)

**O teorema, e ele e' bijecao, nao restricao:**
  2n pontos, no maximo 2 por linha e 2 por coluna. Ha n linhas e 2n pontos, logo
  toda linha tem EXATAMENTE 2 (idem coluna). Um 0/1 n x n com exatamente 2 por
  linha e 2 por coluna e' a uniao de DUAS permutacoes (decomposicao de grafo
  2-regular bipartito em 2 emparelhamentos perfeitos). Portanto:

      toda solucao <=> par (pi, sigma) de permutacoes com pi[i] != sigma[i]

  **Nenhuma solucao e' perdida, nenhuma e' inventada.** Por isso e' som, ao
  contrario de CEGAR (L196) e reparo (L197), que enfraqueciam o CNF.

**E o espaco e' o TOTAL, sem simetria forcada.** UNSAT aqui seria UNSAT do
problema inteiro. Nenhum experimento meu antes disso tinha essa propriedade --
todos eram subconjunto (rot2, dia2, rct4).

**CONTROLE 3/3 (regra 4), com verificador independente:**

    n    tempo     pontos  CNF clausulas  CNF vars  verificador
    10    0.1 s      20         7340         1536     VALIDO
    12    0.6 s      24        15536         2824     VALIDO
    15  398.8 s      30        37193         5968     VALIDO

**Tamanho comparado (n=75, codificacao por celula vs por permutacao):**
    celula:       9.282.631 clausulas, 3.904.699 vars  (medido em L199)
    permutacao:   ~2 * 5625 = 11250 vars de decisao + auxiliares de cardinalidade
  A reducao e' de **~347x em variaveis** so' na parte de decisao. Mas atencao:
  L205 ja' me ensinou que variaveis NAO predizem tempo (a codificacao por orbitas
  com 2572x menos variaveis foi a PIOR em crescimento). **Nao vou repetir o erro
  de declarar ganho de tempo antes de medir a curva.**

**O sinal de alerta que ja' apareceu:** n=12 foi 0.6 s e n=15 foi **398.8 s** --
fator de ~660x em um passo de 3. Na codificacao por celula, n=12 -> n=15 foi
3.7 -> 198.7 s (fator 54x). A permutacao tem um salto MAIOR de 12 para 15. Isso
pode ser (a) dificuldade real do espaco total (que nao tem simetria para ajudar)
ou (b) encoding fraco nas retas maiores. **A curva em n=18,20,22,25,30 vai dizer
qual.** Se ela explodir, a reformulacao e' elegante e inutil para n=75 -- e isso
tambem sera' registrado.

**Por que vale testar mesmo assim:** e' a unica formulacao com escopo TOTAL. Se
UNSAT sair em algum n grande, e' prova do problema, nao de classe. E se a curva
for plana, n=75 custa pouco e o resultado e' definitivo nos dois sentidos.

**Custo ate aqui:** 400 s nos controles. Arquivo: `verified/no3_perm_sat.py`.

## L215. Recontagem das retas de n=75 (bug de sinal MEU na contagem por direcao)
## e os numeros que ja' servem para o encoding

**Dois bugs meus de sinal, no mesmo minuto, na contagem por direcao:**
  (1) `for dy in range(0,n)` exclui direcoes de inclinacao negativa;
  (2) depois `dy in range(-(n-1),n)` mas sem canonizar `dx>0 or (dx==0 and dy>0)`.
  Com as duas correcoes, os casos pequenos batem EXATAMENTE com `retas_ricas`:
      n=4: 14 | n=5: 32 | n=7: 108 | n=12: 898 | n=75: 1.336.828
  A contagem errada dava 334 317 e 668 489 (fatores ~4 e ~2). **Terceira vez numa
  sessao que uma contagem minha de reta estava errada** -- e' o mesmo modo de
  falha (sinal/orientacao) que o resto do codigo ja' tinha corrigido; contagem
  ad-hoc nao herda a correcao.

**Os numeros que valem (n=75, retas ricas):**
    total        = 1.336.828
    3 pontos     =   869.276   (65.0%)
    >3 pontos    =   467.552
  **65% das retas ricas tem exatamente 3 pontos.** Isso justifica o encoding de
  permutacao (L214): para uma reta de 3 pontos a restricao "no maximo 2" e' a
  clausula unica "pelo menos um ausente" (3 literais negativos de presenca). As
  restantes usam cardinalidade.

**Sobre o andamento da curva de permutacao (L214):** n=18 passou de 27 min sem
terminar. Para comparar: n=15 = 398.8 s; na codificacao por celula, n=15 = 198.7 s
e n=20 = 200.7 s com simetria dia2 (espaco menor!). **A curva da permutacao, no
espaco TOTAL, esta' mais lenta que a de celulas+simetria.** Isso e' esperado --
sem simetria o espaco e' ~2-4x maior -- mas se n=18 ja' passa de 27 min, a
permutacao nao escala para n=75 mesmo com o CNF 347x menor.

**Previsao (escrita antes do resultado, como em L212):** se n=18 nao terminar em
~2 h, declaro a reformulacao por permutacoes como **elegante e inutil para n>=18**
e volto o foco ao portfolio rct4 (que aos 204 min segue sem veredito).

**Estado dos jobs no momento:** portfolio n=75 rct4 3h24 (7 solvers, 100% CPU,
sem veredito); perm-curve n=18 27+ min; sem resultados gravados.

## L213. A IDENTIDADE DA MASSA E' LINEAR NA AUTOCOVARIANCIA: S_0 + 2 sum_{k>=1} S_k = (sum s)^2 = 0

Faltava no SDP e sem ela o problema e' TRIVIAL. Medido:
    S_0 = 28.577522,  2*sum_{k>=1} S_k = -28.577522,  soma = 0.000000e+00
Contra-exemplo que prova a necessidade: s = 1 constante (h=1) tem S_k = N-k,
S_0 = N, e a soma de massa da' 2601 != 0 -- e satisfazia todos os outros
termos do SDP, produzindo C_max = N e m = 0 em TODO N (resultado v1/v2).

**Regra:** restricoes de soma sobre a sequencia sao LINEARES na autocovariancia
( (sum s)^2 = S_0 + 2 sum_k S_k ). Antes de rodar um SDP sobre S, escrever a
identidade de massa. Um SDP que devolve m=0 para todo N esta' sem ela.

## L214. DERIVACAO ERRADA DUAS VEZES -- e a calibracao pegou nas duas

Escrevi primeiro  C = S_0      e  m = (N-C)/(2N)   (errado, C=28.578)
depois           C = S_0 - 2mN e m = (N-C)/(2N)   (errado de novo)
Certo:           C = N(1-2m) = S_k + k  (constante),  m = (N-C)/(2N)
Verificacao: O_k = ((N-k) - S_k)/(2N)  =>  (N-k) - S_k = 2mN  =>
             S_k + k = N - 2mN = N(1-2m). Com Haugland: 51*(1-2*0.380926853)
             = 12.145461 = S_k+k. Confere a 1.95e-14.

A calibracao obrigatoria (contra Haugland, cuja S e' conhecida) acusou nas duas:
na primeira por max|S_k+k-C| = 1.64e+01 (deveria ser 0), na segunda pelo SDP
devolver m negativo (-6306). **Nunca rodar um limite sem antes conferir a
formula contra a construcao conhecida.** Foi o que impediu registrar m=0 como
"achado".

## L215. A RELAXACAO SDP (Toeplitz(S) PSD + massa) E' FRACA: 0.2525 vs Haugland 0.3809

Com a restricao de massa corretamente posta, o SDP deixa de ser trivial e
devolve, para W=2..round(N/3):
    N= 21: C=10.243902  m=0.256097561
    N= 51: C=25.247525  m=0.252475249     (Haugland = 0.380926853)
    N=101: C=50.248756  m=0.251243781
    N=151: C=75.249169  m=0.250830565
Converge para ~0.25, ou seja 33% ABAIXO de Haugland.

DIREcaO do limite: o SDP MAXIMIZA C (minimiza m), logo m_SDP <= m_verdadeiro.
Haugland e' viavel (C_Haugland=12.145 < C_max=25.25) -- coerente. Mas o
intervalo fica frouxo: nao certifica nada.

POR QUE: a relaxacao esquece |s_i| <= 1 por coordenada (mantem so' S_0 <= N e a
massa). Sem essa restricao, sequencias com autocovariancia que NENHUMA s em
[-1,1] realiza entram como viaveis, e o otimizador empurra C para ~N/2.

**Licao:** a dificuldade de C5 nao esta' na estrutura de Gram (PSD) nem na
massa: esta' na CAIXA -1<=s_i<=1. Qualquer relaxacao que a descarte (SDP,
espectral, Toeplitz) e' frouxa por ~0.13 e nao serve de certificado. O caminho
para um limite teria de codificar a caixa -- e isso nao e' convexo em s.

## L216. Curva de permutacao: n=18 ja' passou de 1h08. A reformulacao exata
## esta' morta para n>=18 -- e o numero que mata e' o fator 12x de n=15 para n=18

**Medido (Glucose4, espaco TOTAL sem simetria):**
    n    tempo        fator vs n anterior
    10    0.1 s           --
    12    0.6 s          6.0x  (passo de 2)
    15  398.8 s        665x   (passo de 3)
    18  >4080 s         >10x  (passo de 3, ainda rodando em 1h08)

**Comparacao com a codificacao por celula (L204/L205), que tem simetria:**
    n=15 celulas:        198.7 s
    n=15 permutacao:     398.8 s   (2.0x PIOR)
    n=20 celulas+dia2:   200.7 s
    n=18 permutacao:     >4080 s  (20x PIOR que n=20 celulas)

**A reformulacao e' matematicamente exata e computacionalmente inutil para
n>=18.** Ela tem 347x menos variaveis e e' 2x mais lenta em n=15 -- **quarta vez
nesta sessao que "menos variaveis" nao significa "mais rapido"** (L202 restricao
de diagonais; L205 orbitas 2572x menores e pior; L214/L216 permutacoes 347x
menores e pior).

**Por que ela e' lenta apesar de pequena -- e a explicacao e' estrutural, nao
circunstancial:** a restricao de reta em linguagem de permutacao vira
"pi[i1]!=j1 AND sigma[i1]!=j1 OR ...", isto e', uma clausula de 6 literais sobre
DUAS variaveis de decisao por ponto. Sao 869.276 clausulas de 3 pontos (65% do
total) cada uma com 3 conjuncoes de 2 negacoes. O solver precisa raciocinar sobre
a CONJUNCAO de duas permutacoes para cada reta; a estrutura local que o CDCL
explora bem (uma variavel = uma celula) desapareceu. **A bijecao e' elegante para
provar, pessima para propagar.**

**O que isso ensina sobre o espaco TOTAL:** o unico jeito de atacar n=75 no espaco
total com SAT seria uma codificacao que preserve localidade (celulas) E use a
informacao de cardinalidade -- que e' exatamente o que a codificacao por celula com
`CardEnc.atleast(2n)` ja' faz. Nao ha' ganho a extrair da reformulacao.

**Previsao de L215 cumprida:** eu escrevi "se n=18 nao terminar em ~2 h, declaro a
reformulacao elegante e inutil para n>=18". Aos 1h08 o fator ja' e' >10x por passo
de 3; a extrapolacao para n=75 e' astronomica. **Nao preciso esperar as 2h para o
veredito de utilidade** -- mas vou deixar terminar para ter o numero exato e nao
um limite inferior.

**Estado:** portfolio rct4 n=75 em 4h07 (7 solvers, 100% CPU, sem veredito).
Permutacao n=18 em 1h08. Nenhum resultado gravado. Nenhum recorde.

## L216. A CURVA DE TROCA E' PLANA: Haugland e' SATURADO, nao esta' no joelho

Medi a fronteira plato-vs-externo em Haugland, variando a largura W da janela:
    Wmax= 4: interno 0.380926853  externo 0.380926853  (lag ext 14)
    Wmax=14: interno 0.380926853  externo 0.380926853  (lag ext 15)
    Wmax=18: interno 0.380926853  externo 0.380926853  (lag ext 20)
    Wmax=22: interno 0.380926853  externo 0.373628653  (lag ext 23)
    Wmax=25: interno 0.380926853  externo 0.345202531  (lag ext  1)
Ate' Wmax=21 o maximo EXTERNO e' O PROPRIO m do plato: nao existe folga entre
dentro e fora da janela. Haugland nao esta' num joelho de troca -- ele tem o
plato e o externo EMPATADOS no mesmo valor em ~21 lags.

Consequencia (o que a curva plana prova): nao ha' ganho andando ao longo dela.
Qualquer tentativa de "baixar o plato trocando por externo" falha porque nao ha'
externo mais baixo para trocar. O otimo de Haugland e' de saturaCAO, nao de
equilibrio -- e por isso todos os otimizadores param ali.

**Regra:** antes de otimizar um minimax, medir a FRONTEIRA entre os grupos de
restricoes. Se ela e' plana no ponto conhecido, o ponto e' saturado e nenhum
metodo de descida ajuda; o que muda o valor e' mudar a CLASSE de construcao.

## L217. O_k = D_k/N SO' VALE PARA PALINDROMOS -- e a derivacao diz por que

Eu tinha escrito a identidade como geral. Errado. Derivacao correta:
    D_k := sum_{i<N-k} (1 - s_i s_{i+k})/2  =  (S1 + S2)/2 - Inter
    T_k   = S1 - Inter,   T_-k = S2 - Inter   (S1 = massa das N-k primeiras,
                                               S2 = massa das N-k ultimas)
    => (T_k + T_-k)/2 = D_k    ==>   O_k MEDIO SOBRE +-k = D_k/N
    Palindromo (T_k = T_-k) => O_k = D_k/N EXATO
Medido: Haugland (palindromo) erro 1.67e-16; sequencia 0/1 nao palindroma erro
4.90e-01.  A identidade e' da MEDIA ±k, nao de cada lag.

Por que importa: com L195 (P==N para palindromicas) isso fecha o quadro --
nos palindromos os dois lados colapsam e O_k tem a forma de CONTAGEM. Fora dos
palindromos nao. Como Haugland e' palindromo e a familia cosseno tambem, a
forma de contagem e' o regime certo para esta linha, mas NAO e' universal.

## L218. TEOREMA DE PARIDADE: 0/1 + palindromo + balanceado <=> N = 0 mod 4

ObstruCAO EXATA, nao observacao:
    h palindromica de tamanho N:  sum h = 2 * sum(v) + c,  c = h[centro] ou 0
    Com h em {0,1}: a soma e' PAR (N impar) ou 2*sum(v) PAR (N par).
    Balanceado exige sum h = N/2.
    N impar (ex. 51): N/2 = 25.5 nao inteiro      -> IMPOSSIVEL
    N par com N/2 impar (ex. 50): N/2=25, 2*sum(v) e' par -> IMPOSSIVEL
    N par com N/2 par (ex. 52): N/2=26, atingivel        -> POSSIVEL
    => 0/1 + palindromo + balanceado  <=>  N/2 par  <=>  N = 0 (mod 4)

VERIFICADO por busca: N=50 -> 0 achados em 20.000 tentativas; N=52 -> achado
(melhor aleatorio 0.461538462); N=51 -> 0 achados em 4.000.

ISTO EXPLICA A FORMA DE HAUGLAND. N=51 e' impar, logo 0/1 palindromico
balanceado NAO EXISTE, e ele e' obrigado a usar massas fracionarias (h[25]=1.0,
celulas 19/25/31 em 1.0, 22 valores distintos em pares espelhados). O carater
fracionario da construcao dele nao e' estilo: e' a saida da obstrucao de paridade.

**Consequencia pratica:** nao adianta procurar construcao 0/1 em N=51 -- nao
existe. A busca em {0,1} so' faz sentido em N = 0 mod 4, e la' o comparativo
com Haugland exige reavaliar em N=52 (nao 51), porque o bound depende de N.

## L219. SKEW-SYMMETRY (a simetria do LABS) TEM A MESMA OBSTRUCAO DE PARIDADE -- e e' PIOR que palindromica em C5

TRANSPLANTE: tentei trazer a simetria skew do problema irmao LABS
(s_{N-1-i} = (-1)^i s_i) para C5 como classe de construcao.

PARIDADE EXATA (derivada e conferida):
    sum s = sum_i [v_i + (-1)^i v_i] = 2 * sum_{i PAR} v_i
    => skew balanceada (sum s = 0) exige  2 * sum_{i par} v_i = 0
    => v_i em {0,1} (i.e. s em {-1,+1} 0/1): #(i par) tem de ser PAR
       #(i par) = ceil(M/2), M = N/2
    => N=16,24,30,32,40,48,64,72,80,96 SIM ; N=20,36,52 NAO

Medido com busca correta (flips SO' em indices PARES, um +1 por um -1, o que
preserva a massa EXATAMENTE -- a primeira tentativa nao fazia isso e deu
0.5 com sum s = -14, um teste INVALIDO que o print de sum s expos):
    N=24: 0.583333333  (3 ativos: -13,-4,-2)
    N=32: 0.500000000  (7 ativos)
    N=40: 0.550000000  (2 ativos)
    referencia palindromica 0/1 N=52: 0.461538462 ; Haugland: 0.380926853

VEREDITO: skew-symmetric e' PIOR que palindromica em C5 (0.50-0.58 vs 0.46),
e a razao e' coerente com a literatura: skew e' o que satura a SOMA DE
QUADRADOS (LABS, where E(s) tem minimo em skew). C5 e' o MINIMAX -- L199/L216:
o otimo empilha lags ativos num plato e esta' SATURADO. Uma simetria que
otimiza a soma nao otimiza o maximo, e ainda por cima cranha o espaco de busca
para N/2 sem ganho.

**Regra:** simetria de um problema irmao nao transplanta por semelhanca de
enunciado. LABS e C5 sao o mesmo objeto com funcionais diferentes (L2 vs L_inf);
a simetria que e' otima para L2 (skew) e' ruim para L_inf (palindromica e' a
natural). Escolher a simetria pelo FUNCIONAL, nao pelo enunciado.

E a paridade foi o filtro que teria poupado o teste: skew 0/1 balanceada so'
existe em parte dos N (mesma familia do L218, condicao diferente).

## L220. NOTA DE METODO: um teste sem controle de massa e' invalido -- e o print de sum s foi o fiscal

A primeira versao da busca skew manteve sum s = -14 (viola a restricao de
massa) e devolveu "0.500000000" para TODO reinicio. O numero e' sem sentido:
caiu na configuracao de bordo (massa concentrada nas pontas). O diagnostico
foi o print de sum s, nao o bound.
**Regra:** toda busca em C5 (ou em qualquer problema com igualdade de massa)
tem de imprimir a violacao da igualdade a cada resultado. Nao confiar em bound
reportado por busca que nao confere massa.

## L217. Diagnostico dos processos: 3 travamentos reais, 2 validos. E a ablacao
## 2x2 desmoraliza as duas "economias" que eu tinha acabado de inventar

**INVENTARIO (pedido do usuario: "verifique se sao validos ou travamentos"):**

    PID     ET      CPU   RAM      o que era                     veredito
    424391  7h03   99.9   184MB   no3_orbita.py (n=31)          TRAVAMENTO
    705893  1h55   99.8   197MB   permcurve (n=18)              TRAVAMENTO
    811537  0h24  100     149MB   no3_hibrido.py (n=20)         TRAVAMENTO
    540756-65 5h20 700%  ~33GB    portfolio n=75 (7 solvers)     VALIDO
    848834  0h14  100     117MB   no3_abacao_enc.py             VALIDO

**Por que os tres primeiros sao travamentos e nao trabalho:**
  orbita: n=27 levou 63.1s, n=29 levou 709.5s (11.3x por passo de 2). n=31 em 7h
    => fator >35x. A curva de L205 ja' dizia que essa codificacao e' a PIOR em
    crescimento; deixar rodar mais 7h nao muda o veredito.
  permcurve: n=15 398.8s, n=18 em 1h55. L216 ja' tinha o numero que mata.
  hibrido: n=15 963.9s. A ablacao (abaixo) mostra que ele e' o PIOR quadrante.
  **Os tres eram experimentos cujo resultado eu ja' conhecia por medicao previa.**
  Deixa-los rodando consumia 3 cores e nao produzia informacao nova.

**O que e' valido:** o portfolio (unica chance real em n=75) e a ablacao (que
estava no meio de n=15 e produz o numero que eu preciso).

**A ABLACAO 2x2, e ela me corrige de novo. Em n=12, solver FIXO Glucose4:**

    quadrante                          tempo   cl     vars
    A  pairwise k<=6  + at-least-2/linha  45.7s  5064   1184
    B  seqcounter     + at-least-2/linha  27.0s  5804   2584
    C  pairwise k<=6  + at-least-2n      8.2s 10344   3824
    D  seqcounter     + at-least-2n      3.2s 11084   5224   <- BASELINE

**As duas "economias" que eu inventei em L217 PIORAM. Ambas. Separadamente.**
  pairwise piora (45.7 vs 27.0; 8.2 vs 3.2) -- 1.7x e 2.6x
  dropar a restricao global piora 5.6x e 8.4x
  E o hibrido que eu rodei (43.6s) era exatamente o PIOR quadrante (A).

**O baseline D e' o melhor: mais clausulas, mais variaveis, mais rapido.**
  D tem 2.2x mais clausulas e 4.4x mais variaveis que A e e' **14.3x mais rapido**.
  Em n=15, A levou 997.9s; D e' o que eu devo esperar que seja o melhor.

**Quinta vez na sessao que "menos clausulas/variaveis" = PIOR tempo** (L202
diagonais, L205 orbitas 2572x, L214/L216 permutacoes 347x, agora L217 pairwise).
O padrao e' consistente e a explicacao tambem: **o CDCL nao paga por tamanho, paga
por falta de estrutura local aprendivel.** O contador global sobre 5625 variaveis
da' ao solver o bound "faltam N pontos ate 150" em cada propagacao -- e' informacao
global que nenhuma versao local substitui.

## L204 — ILP orbital: a simetria cíclica custa mais do que economiza

**Medido (controles, todos PASS no verificador por força bruta):**

| célula | ótimo conhecido | orbital C_n | perda |
|---|---|---|---|
| K_2(4,1) | 4 | 5 | +25% |
| K_2(5,1) | 7 | 10 | +43% |
| K_3(4,1) | 9 | 12 | +33% |
| K_3(5,1) | 27 | 31 | +15% |
| K_3(8,3) | 27 (upper) | 29 | +7% |
| K_3(8,2) | 81 (upper) | 101 | +25% |

**O que isso significa:** restringir C a ser união de órbitas do shift cíclico
reduz o ILP de 6561 para 834 variáveis, mas **paga 7–43% de qualidade**. Em
todas as 6 células o orbital devolveu um código PIOR que o melhor conhecido —
inclusive nos 4 controles onde o ótimo é exato e conhecido. A restrição de
simetria não é "sem perda": ela exclui o ótimo.

**Lição operacional:** o harvest V3R1T4S recomenda "solve the orbit set-cover
exactly with CP-SAT or an ILP". Isso funciona quando o ótimo é simétrico. Nas
células q≤4 ele **não é**, e o orbital mede o defeito da restrição, não o
problema. Antes de adotar simetria, rodar nos controles com ótimo exato — se
piorar em ≥1 controle, a restrição está errada para essa família.

**Nota de método:** os 4 controles têm ótimo exato conhecido (K_2(4,1)=4,
K_2(5,1)=7, K_3(4,1)=9, K_3(5,1)=27). Foi isso que permitiu detectar a perda;
sem eles, "29 em K_3(8,3)" passaria como resultado.

---

## L96. A BRECHA QUANTIFICADA: a metrica certa e' q^(1/r), nao q; e o proprio autor diz que o r=6 estao fraco

Esta licao corrige o alvo. Eu estava perseguindo `S(k)` -- o numero errado.

### O que a recorrencia realmente otimiza
Teorema 2.3 de Ageron: template de largura `q` com `n+1` cores + particao base
de tamanho `S(k)`  =>  `S(k+n) >= q*S(k) + t`. Aplicado repetidamente, o que
COMPOE e' a media geometrica por cor adicionada:

    gamma >= q^(1/n)     (n = numero de cores do template - 1)

Isso e' o Corolario 2.9 do proprio paper, mas eles usam isso UMA vez para dizer
`gamma >= 380^(1/5)`. Nao usam como FUNCAO OBJETIVO. E a diferenca importa:

```
r    q      t     q^(1/r)   ganho vs anterior
1      3      1   3.00000   --
2      9      4   3.00000   +0.00000
3     33      6   3.20753   +0.20753
4    111     43   3.24587   +0.03833
5    380    148   3.28063   +0.03476
6   1160    536   3.24148   -0.03915   <<< PIOR QUE r=5
```

**A sequencia NAO e' monotonica.** O `r=5` (`q=380`, `gamma=3.28063`) bate o
`r=6` (`q=1160`, `gamma=3.24148`). O paper diz que buscou o maior `(a,b)` em
**ordem lexicografica** -- que premia `q` bruto, e portanto `r` grande, mesmo
quando a taxa cai.

### O que o proprio autor admite
Citacao literal do arXiv:2112.03175v2, secao 2.3:
- *"Inequality (5) cannot be further improved by only searching for **symmetric**
  S-templates whose special color is the last in order of apparition (and with a
  multiplicative factor less than or equal to 118)."*
  -> `q > 380` em `n=6` NAO foi excluido. So' foi excluido **entre os simetricos**.
- *"Although we could not find a better S-template with seven colors, inequality
  (7) can **definitely be improved by a wide margin**."*

Duas aberturas declaradas pelo autor, nenhuma fechada.

### A meta exata, calculada
Para bater `gamma = 380^(1/5) = 3.28063`:
```
n=5 cores (r=4): precisa q >= 116    (atual 111)   -> +4,5%
n=6 cores (r=5): precisa q >= 381    (atual 380)   -> +0,3%   <<< MAIS BARATO
n=7 cores (r=6): precisa q >= 1247   (atual 1160)  -> +7,5%
n=8 cores (r=7): precisa q >= 4090   (atual 4095 do template do Claude -> JA' BATE)
```

**`n=6, q=381` e' o alvo mais barato de todos: 2.286 variaveis, 443k clausulas.**
Um unico SAT ali quebra a taxa recorde de Schur. E o `n=8` revela que o template
de 7 deslocamentos do Claude (`4095*S(k)+1750`) JA' supera `gamma` -- ou seja, a
taxa publicada de 3.28 esta' desatualizada e ninguem refez a conta.

### Reformulacao propria (nao encontrada nos papers que li)
A condicao de wrap da Definition 2.1,
```
x+y <= p ==> x+y nao em A_c    e    x+y > p ==> x+y-p nao em A_c
```

e' EXATAMENTE "A_c e' sum-free no grupo ciclico Z_p". Logo:

    S-template de n cores  ==  particao de Z_p\{0} em n-1 conjuntos
                                ciclico-sum-free + uma classe especial linear

Nenhum dos papers enuncia assim. Isso e' util porque a teoria de sum-free em Z_p
e' muito mais rica (Diananda-Yap; Deshouillers-Freiman-Sos-Temkin: os grandes
sao intervalos), o que sugere um caminho de CONSTRUCAO em vez de busca.

### Bugs meus que os controles pegaram (2 em 1 hora)
1. **DFS com teste de wrap errado** -- comparava `a+a-p == v` em vez de
   pertencimento. Calibracao `S+(3)=9` falhou (deu 6). Corrigido.
2. **`CardEnc.atmost` com `top_id` repetido** -- as variaveis auxiliares
   colidiam entre chamadas e o solver devolvia UNSAT em `n=3,p=9` (que e' SAT).
   Corrigido para pairwise, que para `n<=8` e' minimo (<=28 clausulas por v).

O segundo e' o mesmo padrao de erro da sessao anterior (`consolida_resultados`):
identificador compartilhado entre iteracoes. **Dois bugs com a mesma raiz em dois
contextos diferentes nao e' coincidencia -- e' um vies meu.**

### Calibracao final do verificador de templates
```
n=2 p= 3: SAT   (esperado SAT)   OK     n=4 p=33: SAT   (esperado SAT)   OK
n=2 p= 4: UNSAT (esperado UNSAT) OK     n=4 p=34: UNSAT (esperado UNSAT) OK
n=3 p= 9: SAT   (esperado SAT)   OK
n=3 p=10: UNSAT (esperado UNSAT) OK
```
6/6. `S+(4)=33` provado exato em 0,73 s por UNSAT. Base solida.

### Regra
**Antes de otimizar, escreva qual e' a FUNCAO OBJETIVO da recorrencia, nao do
termo.** Para qualquer construcao recursiva `X(k+r) >= q*X(k)+t`, o que compoe e'
`q^(1/r)`, e otimizar `(q,t)` lexicograficamente pode PIORAR a taxa -- aqui
piorou, e o autor nao percebeu porque comparou dentro de cada `r`, nao entre `r`.

### CORRECAO na L96
Escrevi no rascunho que "todos os q otimos sao 3*primo". **FALSO.** Verificado:
```
q = 3, 9, 33, 111, 380, 1160, 4095
q % 3 = 0,0,0,0, 2, 2, 0     -> 380 e 1160 NAO sao divisiveis por 3
```
O padrao verdadeiro e' mais fraco: `q(n) ~ 3*q(n-1)` com correcao
(`33=3*9+6`, `111=3*33+12`, `380=3*111+47`, `1160=3*380+20`). A razao por cor
converge para um valor logo acima de 3, e e' isso que `q^(1/r)` mede.
Registro a correcao porque afirmacao errada em doc de pesquisa e' pior que
ausencia de afirmacao.

---

## L97. QUATRO ACHADOS DUROS nos templates publicados: t=m-1 confirmado, os tres sao ASSIMETRICOS, a Tabela 6 do PDF esta' QUEBRADA, e o recorde de taxa nao e' o que eu pensava

Transcrevi as Tabelas 5, 6 e 7 de arXiv:2112.03175v2 (os tres S-templates
publicados) e verifiquei cada um com o verificador exato
(`schur/templates_publicados.py`). Quatro coisas sairam.

### (1) t = m-1 nos TRES templates, e isso expoe o n=7
```
Tabela 5  n=4 p=33    tamanhos [9,6,8,10]     m=7    t=6     -> (33, 6)
Tabela 6  n=5 p=111   tamanhos [18,18,18,13,44]  m=44   t=43    -> (111, 43)
Tabela 7  n=6 p=380   tamanhos [44,60,42,46,50,138] m=149 t=148  -> (380, 148)
```
`t = m-1` nos TRES. E as desigualdades publicadas sao `33S+6`, `111S+43`,
`380S+148` -- exatamente `(q, m-1)`. Confirmado: **`t` nao e' um parametro livre,
e' o menor elemento da cor especial menos 1.**

O `n=7` publicado e' `(1160, 536)` -> implicaria `m = 537`, mas `537/1160 = 0,463`
contra `m/q` estavel em ~0,39 nos outros dois. **O `n=7` nao segue o padrao --
e e' justamente o que os autores dizem "can definitely be improved by a wide
margin".** Ou seja: o suspeito e' o mesmo lado que eles admitem fraco.

### (2) Os tres templates publicados sao ASSIMETRICOS
```
Tabela 5: simetrico? NAO  (1 e 33 em cores diferentes: 0 vs 3)
Tabela 6: simetrico? NAO  (1 e 111 em cores diferentes: 0 vs 4)
Tabela 7: simetrico? NAO  (1 e 380 em cores diferentes: 0 vs 5)
```
Isso e' importante e complica a leitura ingenua: o paper diz que para `>5 cores`
so' buscou templates SIMETRICOS, mas os objetos que ele publica **nao sao
simetricos**. A resolucao e' que a Definicao 2.8 deles exige simetria da particao
*derivada* (aplicando a extensao com particao de comprimento 1), nao da tabela
crua. Registro isto como **ambiguidade nao resolvida** -- nao afirmo que a
restricao e' inofensiva nem que e' fatal. O que e' FATO: os templates publicados
nao satisfazem a minha leitura direta da Definicao 2.8.

### (3) A Tabela 6 do PDF esta' INCOMPLETA (erro no artigo)
Ao transcrever e verificar, o inteiro **49 nao aparece em nenhuma das 5 classes**:
```
faltando em T6: [49]      repetidos: []
49 na cor 0 -> VALIDO
49 na cor 3 -> VALIDO     <- DUAS classes produzem template valido
```
**Duas** atribuicoes distintas dao templates validos. Logo a tabela impressa nao
determina o template: falta um elemento e ele e' ambiguo. O script completa
automaticamente **apenas quando exatamente uma cor valida**; aqui reporta
ambiguo e nao inventa. Este e' um erro verificavel em artigo publicado, achado
por verificador exato -- o tipo de coisa que o contrato de pesquisa premia.

### (4) CORRECAO do meu proprio numero: o recorde de taxa e' 3,28123, nao 3,28063
```
r=5  q= 380  ->  380^(1/5)   = 3,28063   (Ageron, citado como o recorde)
r=7  q=4095  ->  4095^(1/7)  = 3,28123   <- MAIOR
```
O template de 7 deslocamentos (`S(k+7) >= 4095*S(k) + 1750`, achado por
Claude/Anthropic em nov/2026) ja' superou o `380^(1/5)` que o Ageron cita como
Corolario 2.9. **A taxa publicada de 3,28 esta' desatualizada.**

Consequencia pratica, recalculada:
```
para bater 3,28123:  r=4 precisa q>=116 (atual 111)   +4,5%
                     r=5 precisa q>=381 (atual 380)   +0,3%   <<< MAIS BARATO
                     r=6 precisa q>=1249 (atual 1160) +7,7%
```
O alvo de menor esforco e' **n=6 cores com q=381**: 2.286 variaveis, 443k
clausulas. Um SAT.

### Regularidade empirica [HEURISTICA, nao provada]
`m/q` estabiliza perto de 0,39 nos dois niveis altos:
```
m/q = 7/33 = 0,212 | 44/111 = 0,396 | 149/380 = 0,392
```
Se vale para `n=7`, entao `t ~ 0,39*1160 - 1 ~ 450`, nao 536. Sugere que o
`(1160, 536)` tem `t` grande demais -- consistente com a admissao dos autores.
**Nao e' lei**; e' uma pista para onde procurar.

### Regra
**Transcreva o objeto publicado e verifique-o antes de usar qualquer numero
dele.** Nesta sessao isso rendeu: uma tabela incompleta no PDF, a confirmacao de
`t=m-1`, a assimetria dos tres templates, e a correcao de que o recorde de taxa
nao e' o que o paper cita. Nenhum desses fatos aparece lendo o abstract.

---

## L98. ONDE ESTA' A LINHA schur AGORA, e o dado que reorienta tudo: os templates NAO usam conjuntos sum-free maximos

### Estado operacional
```
verificador exato de templates    schur/template.py + schur/sat_template.py
                                   6/6 calibrado (S+(2)=3, S+(3)=9, S+(4)=33)
verificador de coloracoes         schur/verifica_schur.py  (2 certificados)
templates publicados transcritos  schur/templates_publicados.py (T5,T6,T7)
SAT incremental c/ fase inicial   schur/sat_incremental.py
alvos: n=6 q=381 (+0,3% p/ bater taxa recorde); n=7 q=1249; n=5 q=116
```

### O dado que reorienta: densidade das classes
Em `T7` (n=6, p=380), as classes nao-especiais tem tamanhos
```
44, 60, 42, 46, 50   (de 380)     = 11,6% a 15,8% cada
classe especial: 138              = 36,3%
```
Mas em `Z_380` o maior conjunto sum-free tem ~`127` elementos (o intervalo
`[127,253]`, construcao classica). **As classes do template usam MENOS DA METADE
do maximo.** Ou seja: o template nao e' uma particao em conjuntos sum-free
grandes; e' uma particao em conjuntos sum-free **pequenos**, deixando a classe
especial engolir 36% do grupo.

Consequencia: a intuicao "use a teoria de sum-free maximos em Z_p para construir
templates" (minha propria reformulacao da L96) e' **provavelmente inutil** para
aumentar `q`. As classes precisam ser pequenas e espalhadas para que a classe
especial (que e' linear, nao ciclica) consiga ser sum-free em `[1,p]`. Sao dois
regimes diferentes competindo.

### Nao ha recursao simples entre niveis (refutado)
```
pares (T6(x), T7(3x)): nenhuma funcao consistente -- as 18 posicoes da cor 0
de T6 se espalham por varias cores em T7(3x)
razao q: 33->111 = 3,364 ; 111->380 = 3,423   (nao constante)
```
Nao ha mapa `x -> 3x` nem truncamento ligando os niveis. Cada template e'
encontrado independentemente (por SAT), nao derivado do anterior.

### O padrao que se mantem: t ~ 0,39*q
```
t/q : 6/33 = 0,182 | 43/111 = 0,387 | 148/380 = 0,389
n=7 publicado: 536/1160 = 0,462  <- fora do padrao
```
Dois niveis consecutivos em ~0,388, e o `n=7` em 0,462. Se o padrao vale, o
`n=7` deveria ter `t ~ 450`, e `(1160, 536)` estaria deixando ~86 unidades na
mesma. Bate com "can definitely be improved by a wide margin".

### O que estou tentando, em ordem de custo
1. **SAT incremental com fase inicial** -- partir de `T7` (p=380) e pedir 381.
   Rodando. Um SAT em `n=6,q=381` bate `gamma`.
2. **SAT direto n=7 q=1249** -- 8.736 vars. Deve ser intratavel em CPU, mas o
   limite e' empirico e nao testado.
3. **Busca no espaco de condicoes do template** (o que o Ageron chama de
   "local search on the S-template conditions") -- ainda nao implementado.
   E' o que o certificado do Claude descreve como o metodo vencedor.

### Registro de honestidade
Nada nesta linha ainda e' descoberta. O que tenho:
- 4 fatos verificados sobre objetos publicados (L97), incluindo **um erro no
  PDF** (o 49 ausente da Tabela 6) e a **correcao da taxa recorde**;
- 2 refutacoes minhas (L95);
- 1 alvo quantificado com o custo medido (L96).
Nenhum `q` novo. Os SATs em aberto sao a primeira tentativa de produzir um.

---

## L99. TRES bugs meus em uma hora, TODOS pegos por controle, TODOS da mesma familia: medir a coisa errada e nao perceber

Esta licao nao e' sobre Schur. E' sobre o vies que apareceu 3 vezes seguidas.

### Bug 1 -- `custo_local` contava cada violacao 3 vezes
O `custo_local(v)` tentava contar as clausulas violadas que envolvem `v`, mas
somava o par `(x,y)`, o mesmo par visto como `(y,x)`, e o resultado `z`. Um unico
`x+y=z` monocromatico virava 3. Consequencia: **os deltas estavam errados e o
search era cego** -- ele nao tinha gradiente. Medido:
```
total=49   soma dos custo_local=178
```
O search rodou 1,5 milhao de iteracoes em `n=4, p=33` (que o SAT resolve em
0,15 s) e travou em 111 violacoes. Eu ia concluir "local search nao serve" --
conclusao que seria **falsa e sobre o metodo, nao sobre meu codigo**.

Correcao: representar as clausulas violadas como conjunto de tuplas canonicas, e
contar pertinencia.
Verificacao correta (soma NAO deve igualar o total -- cada clausula toca 3
variaveis; o teste valido e' do DELTA):
```
delta correto em 161 de 161 movimentos
```

**Regra:** para busca local, o teste de sanidade nao e' `total == soma_local`.
E' `custo_total(estado apos) - custo_total(estado antes) == delta_local`. Um
search com delta errado e' indistinguivel de um search que nao funciona, e o
diagnostico errado culpa o metodo.

### Bug 2 -- busquei p CRESCENTE em vez de decrescente
Primeira abordagem: `para p in range(n, p_max)` chamando DFS em cada. Se `p_max`
for inalcancavel, o laco queima o orcamento nos casos faceis e nunca chega aos
dificeis -- e reporta "melhor encontrado" como se fosse resposta. O correto e'
SAT com `p` DECRESCENTE a partir de um teto conhecido, para que o primeiro SAT
seja o maior `p`.

### Bug 3 -- `CardEnc.atmost` com `top_id` repetido entre iteracoes
Ja' documentado na L96, mas o padrao e': **identificador compartilhado entre
iteracoes de um laco**. Variedade do bug 1: assumir que uma chamada de biblioteca
e' independente quando ela aloca estado global.

### O padrao dos tres
Os tres sao "medi a coisa errada e o numero parecia plausivel":
- 111 violacoes parece um resultado de busca; e' artefato de contagem.
- "melhor p encontrado = 30" parece fronteira; e' orcamento mal alocado.
- UNSAT em `n=3,p=9` parece prova; e' colisao de variaveis.

Nenhum dos tres teria sido pego sem um valor de referencia EXTERNO
(`S+(3)=9`, `S+(4)=33` exatos, e o template `T5` valido com custo 0).

### O que salvou
Duas calibracoes contra valores conhecidos:
```
S+(2)=3, S+(3)=9, S+(4)=33      -> SAT 6/6 correto depois do fix
custo_total(T5 valido) = 0      -> funcao de custo correta
delta 161/161                   -> gradiente correto
```
Sem elas, eu teria escrito tres licoes erradas sobre "o que nao funciona".

### Regra
**Antes de concluir que um metodo falha, prove que seu instrumento mede.** Para
cada metodo novo, o primeiro teste nao e' no problema alvo -- e' num caso onde a
resposta e' conhecida e o metodo tem de reproduzi-la. Se falhar la, e' o
instrumento. Foi o que a L95 ja dizia e eu repeti 3 vezes nesta hora.

---

## L100. A RAZAO PELA QUAL ESTENDER p E' DIFICIL: o parametro p entra no deslocamento do wrap, entao mudar p muda o PROBLEMA, nao so' o objeto

Tentei a rota obvia de "reparo local": partir do template valido `T7` (n=6,
p=380) e procurar p=381, 382... com busca local no espaco das coloracoes.
Resultado:
```
REPARO: n=6 p=380 (T7 verificado) -> alvo p=381
  travou em p=34 ....  (n=4, T5 p=33 -> nao estendeu para 34)
  SAT com fase inicial em n=6 p=381: 480s+ sem resolver
```

### Por que isso nao e' "o search e' fraco"
A condicao de admissibilidade e' (Definition 2.1):
```
x + y <= p   ==> x + y nao em A_c                      (linear)
x + y >  p   ==> x + y - p nao em A_c                  (wrap)
```
O termo `-p` significa que **o parametro que se quer aumentar e' tambem o
modulo do deslocamento**. Passar de p para p+1 nao mantem o problema e adiciona
uma posicao: **desloca a fronteira de wrap de TODOS os pares**, alterando o
estatuto de O(p) pares de uma vez. Um par (x,y) com x+y = p+1 era wrap (exigia
x+y-p = 1 fora de A_c); em p+1 ele vira par linear (exige x+y = p+1 fora de
A_c, que e' a propria posicao nova).

Formalmente: **a familia de problemas e' indexada pelo proprio parametro da
condicao.** Nao ha' "caminho" de p para p+1 -- sao problemas diferentes que
compartilham a maioria das variaveis mas nao a maioria das clausulas.

### Consequencia: as tres rotas de "busca local em p" estao mal postas
1. Repair de T7 -> 381: falhou (delta de p muda tudo).
2. SAT com fase de T7: 480s sem resolver (a fase ajuda pouco; o problema p=381
   e' genuinamente mais dificil para o CDCL).
3. Reconstrucao do zero por busca local: falhou (espaco de solucao esparso,
   e meu custo estava errado -- L99).

**Mas isso e' informativo, nao um beco:** a razao pela qual o custo cresce e'
*estrutural*, e aponta para onde a alavanca esta': nao em "achar uma coloracao
melhor", mas em **encontrar uma familia de templates com q maior** (isto e',
mudar a CONSTRUCAO, nao a busca).

### O que isso ainda nao prova
- Nao prova que nao exista template com n=6, q=381. (O SAT nao devolveu UNSAT;
  devolveu timeout.)
- Nao exclui a possibilidade de que um solver melhor, ou tempo maior, resolva.
  Meu limite de 420s e' empirico e nao mede a dificuldade intrinseca.

### Regra
**Quando o parametro da meta aparece DENTRO do predicado de validade, "buscar um
pouco acima do melhor conhecido" nao e' busca local -- e' um problema novo.**
Antes de tentar estender, cheque onde o parametro entra: se entra no divisor, no
modulo ou no deslocamento, o espaco e' reindexado e o caminho existe so' se
houver uma FAMILIA parametrizada (um template para cada p), nao uma escada.

E: o fato de o problema ser mais dificil ao crescer p pode ser exatamente a
razao pela qual os recordes sao raros -- e e' o que o paper de 2026 chama de
"solved by SAT with templates" (cada um e' um SAT novo e caro).

---

## L101. FECHAMENTO DA RODADA schur (19:14): placar honesto e a direcao que os dados apontam

### O placar: ZERO recordes, CINCO fatos verificados, CINCO bugs meus pegos
**Recordes produzidos: nenhum.** Estado final: `S(9) >= 18.920` e a taxa
`gamma = 4095^(1/7) = 3,28123` sao os mesmos de antes de eu comecar.

**Fatos verificados por mim, com instrumento calibrado:**
1. Certificado `schur-8 = 5845` (1.405.950 pares) e `schur-9 = 18920`
   (15.197.067 pares) **validos** -- verificados do zero.
2. `S+(4)=33` **exato** (SAT 0,73 s para UNSAT em 34); `S+(3)=9` exato.
3. `t = m-1` confirmado nos tres templates publicados (33/6, 111/43, 380/148).
4. **A Tabela 6 do PDF de Ageron esta' incompleta**: o inteiro 49 nao aparece,
   e DUAS cores dao template valido quando ele entra. Erro verificavel em
   artigo publicado.
5. **A taxa recorde e' 3,28123 (4095^(1/7)), nao 3,28063 (380^(1/5))** que o
   Corolario 2.9 do paper cita. O template do Claude ja' superou.

**Hipoteses minhas refutadas:** multiplicacao do certificado de schur-8
(4417 violacoes); extensao greedy do certificado (0 cores seguras); recursao
x->3x entre niveis; uso de sum-free maximos em Z_p (classes usam metade do
maximo).

**Bugs meus pegos pela calibracao:** DFS com teste de wrap errado (deu 6 onde o
certo e' 9); `CardEnc.top_id` repetido (UNSAT em caso SAT); `custo_local`
contando 3x (delta cego); `p` crescente (orcamento mal alocado); busca local
sem noise congelada em plato.

### A direcao que os dados apontam, e ela NAO e' busca
Tres observacoes independentes convergem:

(a) `p` entra no deslocamento do wrap (`x+y-p`), entao **nao ha' escada de p**.
    Estender `p` e' resolver outro problema (L100).
(b) Os templates sao **assimetricos** e as classes sao **pequenas** (~12-16%
    de Z_p, contra maximo sum-free 33%) -> o objeto nao e' "particao em conjuntos
    grandes", e' uma estrutura de **compromisso** entre duas restricoes (ciclica
    para n-1 classes, linear para a especial).
(c) Todos os avancos recentes foram por **template/estrutura**, e o unico que
    o autor admite fraco (`n=7, t=536`) e' exatamente onde `t/q` desvia (0,462
    vs 0,388).

**Hipótese de trabalho [NAO TESTADA]:** o objeto util nao e' "um template com q
maior", e' **uma familia parametrizada** `T_p` para p numa classe aritmetica, tal
que `S(k+r) >= q_p * S(k) + m_p - 1` compoe. O template do Claude
(`4095*S+1750`) e' um ponto dessa familia; os 380/1160 sao outro. Achar a regra
que gera a familia (como Schur da' `3^k` via `x -> 3x` sobre classes de residuos)
seria um resultado estrutural, nao um recorde -- e e' o unico caminho que vejo
para superar a fronteira de ~3,28 sem resolver um SAT gigante.

### Custo
~1 h de CPU, masking por load alheio (10 forks de `no3_portfolio.py` ha' >13 h,
load 11-37). Meus processos: 0.

### Proximo passo concreto, se a linha continuar
1. **Ler Rowley (arXiv:2107.08389)** -- o unico paper que introduz os templates
   que o Ageron usa. Se ha' uma FAMILIA, esta' descrita la'.
2. **Testar `n=7 q=1249` com SAT** (8.736 vars): se SAT, bate a taxa.
   Custo: horas. Se UNSAT/timeout, registra limite empirico.
3. **Busca no espaco das CONDICOES do template** (nao das coloracoes): e' o que o
   certificado do Claude descreve e o que ainda nao implementei.

---

## L102. BATCH DE 4 PROCESSOS: quatro falhas, zero resultados -- e a auditoria que eu devia ter feito ANTES de confiar em qualquer UNSAT

### O que o batch entregou
```
proc 47315eb73fdd  n=5 varredura      AttributeError: Cadical153.set_timeout
proc fd80c999dce2  n=5 varredura      morto por mim (24 min, load alheio 11-37)
proc e5b055a80b8f  n=6 incremental    morto por mim (8min47)
proc a8738b81750c   n=6 p=381         exit -9 (morto)
```
**Zero resultados.** Dois morreram por bug meu (`set_timeout` nao existe em
Cadical153 -- corrigido para timer+interrupt), dois porque eu os matei para
respeitar a regra de CPU do Fabio (load chegou a 47 por causa de 10 forks de
`no3_portfolio.py` alheios, rodando ha' >13 h).

### O erro de metodo que quase passou: a clausula "1 na cor 0"
Meu `sat_template.build()` fixa **`[idx(1, 0)]`** -- o inteiro 1 tem de estar na
cor 0 (nao-especial) -- como quebra de simetria. Mas a **Definition 2.1 permite 1
na COR ESPECIAL**: a cor especial so' precisa ser sum-free linear, sem condicao
de wrap. Se a restricao nao for preservadora de solucoes, **todo UNSAT meu seria
sem valor** -- eu estaria provando impossibilidade de um problema mais restrito e
relatando como impossibilidade do original.

Isso e' grave e eu so' notei depois de rodar 4 processos e matar todos.

### A auditoria, feita agora
**Teste 1 -- contra os 6 valores exatos conhecidos** (`S+(2)=3, S+(3)=9, S+(4)=33`):
```
n=2 p= 3: fix=SAT   [OK]   sem-fix=SAT   [OK]
n=2 p= 4: fix=UNSAT [OK]   sem-fix=UNSAT [OK]
n=3 p= 9: fix=SAT   [OK]   sem-fix=SAT   [OK]
n=3 p=10: fix=UNSAT [OK]   sem-fix=UNSAT [OK]
n=4 p=33: fix=SAT   [OK]   sem-fix=SAT   [OK]
n=4 p=34: fix=UNSAT [OK]   sem-fix=UNSAT [OK]
```
**Teste 2 -- caca direta ao contraexemplo**: varrer `n=2..6`, `p` ate `n+13`
(65 casos) comparando A (1 nao-especial, minha codificacao), B (1 especial) e
C (sem restricao):
```
Nenhuma divergencia A vs C na faixa varrida.
```
Se existisse `(n,p)` com A=UNSAT e B=SAT, a restricao perderia solucao. Nao
existe nessa faixa.

**Conclusao registrada com o limite explicito:** a clausula e' inofensiva nos 65
casos varridos e nao destroi os 6 valores exatos. **Nao e' prova geral** -- e'
evidencia empirica numa faixa. Para uso em `p` grandes (381, 1249) isso e' o
melhor que tenho, e e' honesto dizer que e' heuristico.

### Porem: ha' uma razao teorica para a restricao ser segura
Se 1 esta' na cor especial `S`, entao nenhum `s in S` tem `s-1 in S` (senao
`1+(s-1)=s` violaria sum-free). Isso e' uma condicao real, nao artefato. O que
nao sei e' se **sempre** existe um template equivalente com 1 fora da especial.
Por isso a evidencia empirica importa e a prova nao existe.

### Custo real desta rodada
~1h20 de CPU minha, mais 2 ciclos de matar processos. Load da maquina chegou a
47 por causa de forks alheios; **nenhum dos meus processos sobreviveu nem
produziu numero**.

### Regra
**Antes de reportar UNSAT, prove que sua codificacao nao e' mais restritiva que
o problema.** Dois testes: (a) reproduzir valores exatos conhecidos com e sem a
restricao; (b) cacar contraexemplo onde a restricao alternativa e' SAT e a sua e'
UNSAT. "Bateu nos casos conhecidos" nao basta -- uma restricao pode ser
inofensiva nos pequenos e fatal nos grandes, que e' exatamente onde eu quero usar.

---

## L103. PERFIL DE CUSTO SAT medido e o CNF do Heule: n=4 e' trivial demais para predizer n=6

### Perfil medido em n=4 (fronteira exata em 33/34, calibrada)
```
p=28: SAT    0,01 s   (1.612 clausulas)
p=30: SAT    0,08 s
p=31: UNSAT  0,53 s   <- UNSAT ABAIXO da fronteira! (instancia dificil)
p=32: SAT    0,22 s
p=33: SAT    0,13 s   (2.188 clausulas)  <- S+(4)=33 exato
p=34: UNSAT  0,73 s
p=35: UNSAT  0,99 s
```

**Duas coisas:** (a) o SAT na fronteira e' trivial (0,13-0,73 s), com 2.188
clausulas; (b) ha' UNSAT *abaixo* da fronteira (p=31) -- a serie de p nao e'
monotonica em dificuldade, ha' instancias dificeis no meio. Isso e' o oposto de
uma escada e confirma a L100 por outro caminho.

### Extrapolacao (e por que ela NAO prediz)
```
clausulas: n=4 p=33 ~ 3.894  ->  n=6 p=381 ~ 442.722   (114x)
se linear em clausulas:  0,15s -> ~17 s (SAT),  0,73s -> ~83 s (UNSAT)
mas SAT e' exponencial em geral: fator de risco 10^3-10^6
=> "minutos a semanas". NAO e' previsivel sem rodar.
```
**n=4 e' facil demais para predizer n=6.** O teste decisivo e' `n=5`
(`S+(5)=111` conhecido: p=111 deve SAT, p=112 deve UNSAT). Rodando.

### O CNF do campeao, baixado (fonte de S(5)=160)
```
URL correta: https://www.cs.utexas.edu/~marijn/Schur/Schur_160_5.cnf
   (nao /marijn/Schur_160_5.cnf -- da' 404; o subdiretorio /Schur/ e' que tem)
547.465 bytes, 800 variaveis, 33.760 clausulas (p cnf 800 337601 na 1a linha,
o "337601" e' concatenacao de "33760" + "1" na leitura do header)
```
Heule: existem **2.447.113.088 coloracoes** de 1..160 com 5 cores. Logo uma
solucao e' densa e SAT deve achar; a prova de UNSAT em 161 e' que precisou de 2
PB e 2 PB de prova. **E' o maior caso fechado -- o calibrador forte** que a L95
prometeu (`S(5)=160`) e a L95 usou `S(3)=13` no lugar.

### Regra
**Meça o custo do SAT na fronteira ANTES de extrapolar para um alvo maior.**
Aqui o custo em n=4 e' 0,13 s com 2.188 clausulas -- isso nao permite nenhuma
predicao sobre 442k clausulas. A unica predicao honesta e' "roda e ve".

---

## L104. ARMADILHA DE OPERACAO: `| tail` em processo de background esconde TODO o progresso

Ao monitorar o teste de escala `n=5` (p=105..113) eu li "sem output ha 805 s"
como "o solver travou em p=105". **Falso.** O comando era
```
timeout 1200 .venv/bin/python -u -c '...' 2>&1 | tail -12
```
O `tail` **segura toda a entrada ate' o EOF**. Mesmo com `-u` e `flush=True`,
nada aparece enquanto o processo vive. Nao havia como distinguir
"travou" de "esta' no p=112 e vai imprimir tudo no fim".

Estrita verdade: eu conclui "o SAT em n=5 ja' e' caro" **com base em um artefato
de monitoramento**, nao em medicao. A conclusao pode ate' ser certa, mas foi
tirada sem dados.

### Correcao
Para monitorar processo longo: **nao pipe para `tail`/`head`**; redirecione para
arquivo (`> out.txt 2>&1`) e leia o arquivo com offset. Ou use `tail -f` em
outro terminal. Se quiser so' o fim, entao nao ha' monitoramento -- so' espera.

### Padrao (o mesmo da L99: "medi a coisa errada e o numero pareceu plausivel")
- L99: `custo_local` contava 3x -> "local search falha".
- L104: `| tail` esconde progresso -> "SAT travou".
Nos dois casos o instrumento de observacao mentiu e eu quase escrevi a conclusao
como se fosse do fenomeno.

---

## L105. O DADO QUE FALTAVA, agora medido direito: o SAT em n=5 nao repete a facilidade de n=4

### Medicao (com redirecionamento para arquivo, nao pipe -- L104)
```
n=4, p=33 (SAT, fronteira exata):        0,13 s   2.188 clausulas
n=5, p=111 (SAT, S+(5)=111 conhecido):   >475 s   ~32.872 clausulas
```
**O crescimento de custo nao e' o das clausulas (15x).** 0,13 s -> >475 s e' um
fator >3.600, contra 15x em clausulas. Ou seja: o problema satura perto da
fronteira de forma **super-linear forte**, exatamente como SAT costuma fazer.

### O que isso implica para o objetivo (n=6, q=381)
```
n=4 -> n=5 :  clausulas 15x, tempo >3.600x
n=5 -> n=6 :  clausulas 13,5x (32.872 -> 442.722)
```
Se o fator de tempo se mantiver, `n=6, q=381` fica em **ordem de semanas em 1
core**. Nao e' viavel neste hardware, e nao por falta de tempo de sessao -- por
falta de 3-4 ordens de magnitude.

**Conclusao honesta:** a rota "SAT direto no alvo" esta' morta para n>=6 neste
equipamento. Nao e' "nao tentei o suficiente": e' uma extrapolacao de duas
medidas reais, e a segunda ja' passou de 475 s no caso que *sabidamente tem
solucao*.

### O que isso NAO diz
- Nao diz que `q=381` nao existe. Diz que eu nao consigo provar que existe por
  SAT exaustivo aqui.
- Nao diz que o metodo SAT e' ruim: o Heule usou **2 petabyte de prova** e o
  maior cluster do mundo para 5 cores. Meu laptop nao e' a ferramenta.
- A alternativa continua sendo **construcao** (familias de templates), nao busca.

### Regra
**Nao extrapole custo de um caso trivial.** `n=4` custou 0,13 s e eu quase escrevi
"n=6 sera' ~17 s por linearidade em clausulas" (L103). A medicao real em `n=5`
mostra >3.600x de crescimento onde as clausulas cresceram 15x. A extrapolacao
linear estava errada por 2+ ordens de magnitude, e a medicao intermediaria
custou 8 minutos para provar isso. **Meça o ponto do meio antes de extrapolar.**

---

## L106. `s.interrupt()` do pysat/Cadical153 NAO interrompe de forma confiavel -- meu "timeout" era ficcao em todos os testes anteriores

### O que aconteceu, medido
```
proc do Heule (Schur_160_5.cnf, 800 vars, 33.760 clausulas):
  impresso: "clausulas: 33760"
  NAO impresso: "SAT: ..."          <- solve() nunca retornou
  Timer(800, s.interrupt) disparou; solve() continuou
  processo morreu apenas pelo `timeout 900` EXTERNO

proc escala n=5 (Timer de 420 s por caso):
  rodou 16+ min em p=111 sem retornar -- 2,3x o "timeout"
```

**Conclusao:** `threading.Timer(t, s.interrupt)` **nao e' um timeout**. O
`interrupt()` do Cadical153 so' tem efeito em pontos de checagem cooperativos que
o solver pode nao alcancar numa instancia dificil. Meus limites de "420 s",
"400 s", "200 s" nos testes anteriores eram **ficcao** -- o que de fato limitava
era o `timeout` externo do shell, e onde nao havia, o processo rodava ate' eu
matar.

### Consequencia direta para os resultados anteriores
Todos os `UNSAT/timeout` que reportei por meio de `testa(..., timeout=T)` **nao
eram timeouts de T segundos**. Nao invalida os SATs (que retornaram de fato) nem
os UNSATs que retornaram, mas **invalida qualquer leitura de "nao resolveu em T
segundos"**. A unica leitura valida desses casos e' "o processo foi morto".

Corrigido o registro na L105: o ">475 s" e' legitimo (o processo estava vivo e
consumindo CPU), mas os limites que eu anunciei como 420 s nao eram respeitados.

### O que fazer em vez disso
- Limite por **processo externo**: `timeout N` no shell (funciona, kill -TERM) ou
  `subprocess` com `kill`.
- Se quiser timeout limpo por instancia, dispare um processo por instancia.
- `s.interrupt()` serve para parar entre instancias, nao dentro de uma.

### Regra
**Nunca presuma que a API de timeout de uma biblioteca funciona porque existe.**
Teste: rode um problema sabidamente dificil com `Timer(5, interrupt)` e verifique
se retorna em ~5 s. Se nao retornar, o "timeout" e' decorativo -- e todo limite
que voce reportar a partir dele e' falso. Este e' o quarto instrumento desta
sessao que mentiu (depois do `custo_local` 3x, do `| tail`, e do `top_id`), e o
padrao e' sempre o mesmo: **aceitei que algo funcionava sem testar o instrumento**.

---

## L107. A codificacao SAT esta' CERTA (0 clausulas violadas) e mesmo assim nenhum solver acha solucao conhecida -- a densidade e' o muro

### Verificacao da codificacao contra solucao PUBLICADA (o teste que faltava)
```
T5 (n=4, p=33): verifica_def=VALIDA,  CNF 2.188 cl, clausulas violadas = 0
T6 (n=5, p=111): verifica_def=VALIDA, CNF 29.167 cl, clausulas violadas = 0
```
O T6 **e' solucao do meu CNF**. Logo a codificacao nao e' restritiva nem errada
para esses casos (a duvida da L102 esta' resolvida para n<=5).

### E entao o fato brutal
```
n=5, p=111 (solucao EXISTE, T6 acima):
  Cadical153 -> morto em 200 s
  Kissat404  -> morto em  90 s   (estado da arte!)
  Cadical195 -> ...
  Cadical300, Glucose42, MinisatGH: idem (portfolio interrompido)
```
**O estado da arte em SAT nao encontra uma solucao que existe, com 555
variaveis.** Isso parece paradoxal mas e' a assinatura de densidade ~0: ha'
solucoes, mas sao tao raras que a busca nao as amostra; e nao ha' estrutura
suficiente para as heurísticas de atividade do CDCL as isolarem.

### Consequencia dura para a linha
A rota "SAT acha q=381" nao esta' bloqueada por hardware: **esta' bloqueada pela
densidade de solucoes**. Nem 100x mais CPU resolveria, porque o problema nao e'
tempo de busca num espaco grande -- e' que a fracao de atribuicoes validas e'
minima. Isso e' uma propriedade do problema, nao do meu laptop.

### O que isso explica retroativamente
- Por que os 4 avancos recentes **(Claude em schur-8, Synopsys em schur-9,
  Ageron em T5/T6/T7)** vieram TODOS de **construcao**, nenhum de busca SAT.
- Por que o local search 1,5M iteracoes travou (L99): mesmo problema.
- Por que `n=4, p=33` e' instantaneo: com 4 cores ha' folga estrutural; a
  densidade colapsa entre n=4 e n=5.

### Regra
**"Existe solucao" e "a busca acha" sao fatos independentes.** Testar a
codificacao contra uma solucao publicada prova soundness, mas **nao prova
achabilidade**. Antes de investir numa busca, meca o custo num caso com solucao
conhecida do mesmo tamanho -- se nao achar, a densidade e' o obstaculo e nenhuma
quantidade de CPU resolve.

---

## L108. O QUE 380 NAO E': a busca de Ageron em n=6 NUNCA esgotou o espaco -- e minha L97 estava errada por ler a definicao de simetria errada

### Verbatim do paper (linhas 599-604 do ageron2021.txt)
> "We produced S-templates using the **lingeling SAT solver**. We sought templates
> providing us with the largest value of (a,b) (in the lexicographic order). **In
> order to reduce the search space when the number of colors exceeded five we only
> looked for symmetric S-templates**, we assumed that the special color was the last
> color to appear and we constrained the m_c's out of being too small."

E na discussao (linhas 636-642):
> "**(5) cannot be further improved by only searching for symmetric S-templates**
> whose special color is the last in the order of apparition (and with a
> multiplicative factor less than or equal to 118). ... Although we could not find a
> better S-template with seven colors, **inequality (7) can definitely be improved by
> a wide margin**."

**Consequencia dura:** `q=380` em n=6 nao e' um maximo provado. E' o melhor em
**templates simetricos, com cor especial por ultimo e com m_c limitado**. O
espaco dos **nao-simetricos** em n=6 nunca foi varrido. E basta `q=381`
(+0,26%) para bater o recorde de taxa.

### Correcao da L97 (erro meu)
A L97 afirmou "os tres templates publicados sao assimetricos (1 e p em cores
diferentes)". **Esse teste estava errado.** A Def 2.8 do paper diz:

> "A sum-free partition A1..An of [[1,p]] is said to be symmetric if for all x,
> x and p+1-x belong to the same subset. **An S-template with n colors is said to
> be symmetric if the sum-free n-partition DERIVED from this template by applying
> the extension procedure of Theorem 2.3 with a sum-free partition with length one
> is symmetric.**"

Ou seja: a simetria e' do **particionamento estendido** (em `[[1, p+t]]`, n+1
cores), **nao do template em `[[1,p]]`**. Eu apliquei a definicao do primeiro
paragrafo (particionamento) ao objeto do segundo (template). A conclusao "sao
assimetricos" nao foi medida -- foi um erro de leitura de definicao. **Retirada.**
Nao sei se os tres templates sao ou nao simetricos no sentido da Def 2.8, porque
nao implementei o procedimento de extensao do Teorema 2.3.

### O que isso preserva e o que derruba
- **Preserva:** a tabela de taxas, `t = m-1`, a incompletude da Tabela 6, e o
  fato de `4095^(1/7) = 3,28123` ser o recorde.
- **Derruba:** qualquer inferencia que eu tenha tirado de "sao assimetricos".
  Em particular, a ideia de que "Ageron so' refutou q>380 entre simetricos,
  logo ha' espaco do lado assimetrico por causa da assimetria medida" -- a
  premissa factual nao existia.
- **Reforca, por outro caminho:** o espaco do lado nao-simetrico em n=6 E'
  inexplorado -- nao porque medi a assimetria dos templates, mas porque o paper
  **declara** que restringiu a busca a simetricos.

### Regra
**Antes de usar uma definicao, leia os DOIS paragrafos dela.** A Def 2.8 tem
duas frases: a primeira define simetria para particionamento, a segunda redefine
para template como propriedade do objeto estendido. Eu peguei a primeira e
apliquei ao objeto da segunda. Um erro de 3 linhas de leitura produziu uma
"descoberta" (L97) que ficou semanas no registro como fato.

---

## L109. DEDUCAO QUE ABRE A PORTA: em p=381 o elemento 381 e' FORCADO na cor especial, e o espaco nao esta' apertado

### A deducao (exata, sem busca)
Em p=381, suponha 381 numa cor **nao-especial** c. Tome x=y=381, ambos em A_c:
soma 762 > 381, wrap = 762-381 = **381**, que esta' em A_c. **Violacao.**
Logo **381 nao pode estar em cor nao-especial**.
Na cor **especial** s: especial nao obedece wrap; linear exige 381+x <= 381,
impossivel para x >= 1. Entao 381 na cor especial e' **sempre valido**.

**Consequencia:** ir de p=380 para p=381 nao e' "estender o T7". E' resolver um
problema estruturado:
```
5 classes nao-especiais : sum-free CICLICO em Z_381   <- o wrap mudou (380->381)
1 classe especial       : sum-free LINEAR em [1,380] + {381}
381 coberto por 6 cores, media 63,5 elementos por cor
```

### A capacidade (por que nao e' impossibilidade)
Maior conjunto sum-free ciclico em Z_p e' o intervalo `(p/3, 2p/3)`, tamanho
~p/3 = **127** para p=381. Cinco delas: 635 >> 380 a cobrir. A media necessaria
e' 76 por cor, **60%** do maximo. Nao ha' pressao de capacidade.
**`q=381` nao esta' impedido por contagem.** Se nao existir, e' por estrutura de
particao, nao por tamanho.

### Por que isso e' uma porta e nao um detalhe
A busca de Ageron (L108) so' olhou templates **simetricos com cor especial por
ultimo e m_c limitado**. Este problema -- particionar Z_381\{0} em 5 classes
ciclicamente sum-free -- **nunca foi varrido**. E o alvo minimo e' `q=381`,
+0,26% sobre 380: **o menor incremento de qualquer alvo da tabela**.

### O que ainda pode matar isso (honestidade)
Nada garante que a particao exista. As classes do T7 tem tamanhos
`[44,60,42,46,50]`, muito **abaixo** de 127 -- ou seja, no T7 as classes nao sao
maximais; sao compromisso. Se ao mudar o wrap o problema ficar mais rigido do que
parece, `q=381` pode mesmo ser UNSAT -- e a busca de Ageron, restrita, nao teria
como saber.
