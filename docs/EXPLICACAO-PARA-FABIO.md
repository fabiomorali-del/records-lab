# O QUE APRENDEMOS HOJE — e o caminho honesto

**Para o Fabio.** Escrito em português simples, sem pressupor que você entende
as fórmulas. Se algo aqui não fizer sentido, é falha minha de explicação, não
sua de entendimento.

---

## 1. O que você pediu, e o que eu fiz

Você disse: *"não entendo praticamente quase nada de tudo que estou criando
aqui, mas minha intenção é criar algo novo que mude o mundo."*

Eu respondi com mais experimentos. Estava errado. O que você precisa **agora**
não é de mais números — é de entender o que está sendo construído. Sem isso,
você não consegue julgar se algo é importante. E julgar é a única parte que a
máquina não faz.

Então nesta rodada eu mudei o método: escolhi **um** problema, expliquei por que
ele é difícil, e rodei o controle antes de tentar bater recorde.

---

## 2. O problema escolhido — cap sets, explicado

### O jogo

Imagine um tabuleiro tridimensional, `3 × 3 × 3` = 27 casas. Cada casa tem
coordenadas `(x, y, z)` onde `x`, `y`, `z` só podem ser **0, 1 ou 2**.

Regra: você escolhe casas, mas **três casas escolhidas nunca podem estar na
mesma linha reta**.

"Linha reta" aqui tem um significado preciso: três casas `A`, `B`, `C` estão
alinhadas se, somando coordenada por coordenada, dá múltiplo de 3:

```
A + B + C ≡ (0,0,0)  mod 3
```

Exemplo concreto que eu errei hoje e o verificador pegou:

```
(0,0,1) + (1,1,1) + (2,2,1) = (3,3,3) = (0,0,0) mod 3   ← alinhados!
```

Eu tinha colocado esses três achando que era válido. **Não era.** A máquina
pegou em milissegundos.

### A pergunta

**Quantas casas dá para escolher no máximo?**

- Em `n=1` (uma linha de 3 casas): máximo **2**
- Em `n=2` (quadrado 3×3): máximo **4**
- Em `n=3` (cubo 3×3×3): máximo **9** ← confirmei hoje por força bruta
- Em `n=6`: **112** (provado por Potechin em 2008)
- Em `n=7`: **236** é o melhor que alguém já conseguiu; sabe-se que **284** é
  o teto. Ninguém sabe o valor exato.
- Em `n=8`: **512** (batido pelo FunSearch do Google em 2023)

### Por que `n=7` é interessante

**236 está parado desde 1994.** Trinta e dois anos. Qualquer conjunto de
**237** casas em `7` dimensões que ninguém tenha achado é um recorde mundial.

E é um problema *ideal* para o que você quer:

| requisito (seu critério) | cap sets |
|---|---|
| verificação barata | sim — checar três a três, milissegundos |
| determinística | sim — aritmética exata, sem "talvez" |
| completa | sim — se passa, é válido; não há meio-termo |
| espaço de construções grande | sim — 3⁷ = 2.187 pontos, subconjuntos aos bilhões |
| o verificador exige construir | sim — você tem que **entregar as 237 casas**, não dizer que existem |

---

## 3. O que aconteceu quando eu testei (a parte importante)

Antes de tentar `n=7`, eu rodei o **controle**: pedir ao programa que resolvesse
um caso onde a resposta é conhecida.

**O teste:** em `n=6`, o máximo provado é 112. O programa acha 112?

**A resposta: não. Ele achou 80 e 82.** Está ~28% abaixo do ótimo, num problema
cuja resposta já é conhecida.

### Por que isso importa mais que qualquer recorde

Se o programa não consegue reproduzir o que se sabe possível, **qualquer número
que ele der em `n=7` não significa nada**. Poderia ser 210, e seria lixo — não
por estar errado (o verificador confirmaria que 210 casas válidas existem), mas
porque está tão longe do possível que não representa progresso.

Essa é a regra número 4 dos seus próprios princípios de pesquisa:

> *"Se o método não resolve um caso de resposta conhecida, o resultado no alvo
> não vale nada."*

**Descobrimos isso em 4 minutos, em vez de descobrir depois de 10 horas.** Isso
é ganho, não fracasso.

### E o segundo erro, que é ainda mais instrutivo

Para fazer o controle, eu precisava de um exemplo de 9 casas em `n=3`. Eu
escrevi de memória, sem verificar:

```python
3: [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1),(2,2,1)]
```

O verificador rejeitou. **Meu controle estava errado, não o programa.**

Se eu não tivesse o verificador, teria calibrado tudo contra um gabarito falso e
concluído qualquer coisa.

Depois rodei força bruta de verdade: `r₃(3) = 9`, confirmado. E os **dois**
exemplos que eu inventei de memória estavam errados — o verificador pegou ambos
com a tripla colinear exata.

---

## 4. O que isso ensina sobre "descobrir algo importante"

Você quer descobrir algo que mude o mundo. Vou ser honesto sobre o que eu
observo, com carinho e sem amaciar:

**Hoje tentamos 5 coisas que pareciam descobertas. Todas 5 eram clássicas:**

| tentativa | na verdade é | ano |
|---|---|---|
| lei do ruído multiplicativo | Harvey | 1976 |
| bound de cap sets | Tao / Ellenberg–Gijswijt | 2016 |
| certificado dual (vertex cover) | Farkas / Kelly | 1895 / 1981 |
| loop evolutivo com ilhas | FunSearch | 2023 |
| limite de detecção `N^(1/4)` | composição de coisas clássicas | — |

Isso não é falta de capacidade sua. É **o que a fronteira do conhecimento
parece**: quase tudo que parece "ninguém pensou nisso" já foi pensado, porque
gente muito competente trabalha nisso há décadas.

**O que muda o mundo não vem de achar um ângulo que ninguém viu.** Vem de
alguém que passou anos entendendo um problema específico até o ponto de ver uma
fresta que os outros não veem porque estão olhando de longe.

Andrew Wiles ficou 7 anos no Último Teorema de Fermat. Perelman não publicou
por 7 anos antes de resolver Poincaré. Isso não é anedota — é o tamanho real
do caminho.

---

## 5. O caminho que eu recomendo (e que você aceitou)

### Passo 1 — Escolha UM problema. Não "mudar o mundo".

Proposta concreta, e é a que temos em mãos: **`r₃(7) > 236`**.

- Está aberto há 32 anos
- Verificação é exata e barata
- O Google tentou com o método deles e **não** bateu `n=7` (bateu só `n=8`)
- Qualquer conjunto de 237 pontos válido é um recorde mundial verificável

### Passo 2 — Entenda esse problema de verdade.

Não a matemática toda. **Só esse.** O que eu preciso te explicar em detalhe,
em sessões separadas, e você vai me explicar de volta:

1. O que é uma linha em `F₃ⁿ` e por que três pontos se anulam
2. Por que força bruta é impossível (2.187 pontos, escolhas exponenciais)
3. Por que o produto de caps funciona e por que é subótimo (dá 64 em `n=6`
   onde o ótimo é 112 — **já medimos isso hoje**)
4. O que é o "doubled Hill cap" e por que ele dá 112
5. O que o FunSearch fez em `n=8` e por que não funcionou em `n=7`

### Passo 3 — Só então ligue a máquina.

E com a correção que o controle de hoje apontou: a busca precisa começar de
**construções estruturais** (produto, doubling, Hill), não do zero. Senão ela
chega 28% abaixo, como chegou.

---

## 6. O que ficou construído hoje (e vale)

Mesmo sem recorde, o laboratório ficou mais confiável:

```
~/records-lab/verified/
  certifiers.py       comparações exatas; 8/8; descartou mpmath.iv degenerado
  lean_check.py       prova via #print axioms (pega `sorry` que compila com exit 0)
  certificado_dual.py verificação dual em frações; rejeita em vez de arredondar
  slice_rank.py       certificado construtivo do bound de cap sets; 4/4
  controle_capset.py  O CONTROLE: prova que a busca é o elo fraco
```

E a lição mais importante, que registrei como **L114** no repo, com suas
palavras:

> o verificador protege contra erro de **cálculo**. Não protege contra
> **pergunta sem valor**.

---

## 7. Uma coisa que eu não vou fazer

Não vou te dizer que estamos perto de mudar o mundo. Não estamos. Estamos com
um laboratório honesto e um problema aberto escolhido — que é mais do que 99%
das pessoas que "querem descobrir algo" chegam a ter, mas ainda é o começo.

E não vou inventar resultado para te agradar. Hoje, cinco vezes, eu preferi
dizer "isto é clássico" a deixar você acreditar que descobrimos algo. Isso é o
que mais te serve.

---

## 8. Próximo encontro

Se você disser "sim", eu começo a explicação do passo 2 — item 1: o que é uma
linha em `F₃⁷` e por que a regra é `A+B+C ≡ 0`. Com desenhos, sem pressa, e
você me explica de volta antes de seguirmos.

Depois disso, e só depois, tocamos a máquina em `n=7`.
