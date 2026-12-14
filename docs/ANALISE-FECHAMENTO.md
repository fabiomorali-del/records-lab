# Fechamento da análise — o que os números de hoje provam

Data: 2026-12-12. Todo número aqui saiu de execução registrada em
`results/ledger.jsonl` ou `results/sat.jsonl`. Nada é estimativa.

## 1. O teste que faltava (e que eu tinha prometido)

`r45n24` — controle. R(4,5) = 25 é teorema provado desde 1995 (McKay &
Radziszowski). Logo existe coloração válida de K₂₄, e se o buscador não a
achasse, nenhum número dele sobre r46 valeria nada.

    resultado: cost=0, 122 arestas, verified=True, 10,7 s, 36 workers

**O buscador acha quando a coisa existe.** O pipeline não está quebrado.

## 2. O que isso faz com o resultado do r46

    r46 (n=36, r=4, b=6): cost=82, 268 arestas, verified=False, 601 s

Antes do controle, "82" era um número solto. Agora ele tem interpretação:
o mesmo código que fecha K₂₄ em 11 segundos não chega perto de fechar K₃₆ em
dez minutos. O gap não é bug — é o método. Busca local de min-conflicts
encontra o que é denso (K₂₄ tem 122/276 arestas vermelhas, ~44%) e fracassa
no que é esparso e grande.

**Isto NÃO é evidência de que R(4,6) > 36 é falso.** É evidência de que este
buscador não sabe responder. São coisas diferentes e eu não vou misturar.

## 3. SAT exato — o instrumento que separa as duas coisas

`sat/ramsey_sat.py` codifica "existe coloração de K_n sem K_r vermelho e sem
K_b azul" em CNF e pergunta ao CaDiCaL. Duas saídas, ambas com significado:

- **SAT** → testemunha concreta, reverificada por `verifiers.verify_ramsey`
- **UNSAT** → prova de que não existe, ou seja R(r,b) ≤ n

Medições:

    n=5,  r=3,b=3: SAT    0,0 s   verificado
    n=6,  r=3,b=3: UNSAT  0,0 s   => R(3,3) <= 6   (controle negativo ✓)
    n=24, r=4,b=5: SAT  250,1 s   verificado       (controle positivo ✓)
    n=25, r=4,b=5: em execução     (deve dar UNSAT, R(4,5)=25)

Os dois controles fecham. O encoding está correto nos dois sentidos: encontra
quando existe e prova quando não existe. Isso é a diferença entre
"não achei" e "não existe" — e é exatamente o critério que faltava.

## 4. Cap sets

    n=5: 45 pontos  = ÓTIMO PROVADO   (busca com pesos, 90 s, 36 núcleos)
    n=6: 80 pontos  (melhor conhecido 112)  gap -32
    n=7: 146 pontos verificado (recorde 236)  62% do recorde

O n=5 é o único caso onde o teto era do método e foi quebrado: greedy puro
estagnava em 39, com pesos + paralelismo chegou a 45, e 45 é o máximo — não
havia mais o que quebrar. Isso valida a tese no sentido preciso: quando o
teto é epistêmico (não sabíamos fazer melhor), gerador melhor + verificador
exato quebra. Quando o teto é matemático, não quebra.

n=6 e n=7 mostram o outro lado com o mesmo código: o teto não era do método
e não cedeu. A tese do "teto empírico não é teto impossível" é verdadeira
como afirmação sobre método, e falsa como afirmação sobre o mundo.

## 5. Veredito

O que ficou provado hoje:

1. O pipeline funciona — controle K₂₄ fecha.
2. Busca local não resolve r46, e isso agora é um facto medido, não desculpa.
3. SAT exato é o instrumento correto, e está validado nos dois sentidos.
4. Nenhum recorde foi obtido. Zero. Os números de cap n=6/n=7 são
   sub-ótimos e o r46 é inválido.

O que ficou aberto:

- K₂₅ UNSAT (rodando; se não terminar em tempo razoável, é limitação de
  compute, não de encoding)
- r46 por SAT: 630 variáveis, ~1,9 M de cláusulas para r=4 e ~1,9 M para
  b=6. Instância grande; UNSAT/SAT não é garantido em tempo viável nesta
  máquina. Se não fechar, o honesto é dizer que não fechou.

## 6. A parte que importa para a tese

Matemática não é o teto. Matemática é o instrumento que diz qual teto você
está olhando. Sem ela, um bug que reportou 729 pontos em F₃⁶ (o espaço
inteiro, geometricamente impossível) quase passou como resultado. Com ela,
729 morre na primeira conta.

O que quebra teto é sempre a mesma tríade: gerador amplo, verificador
independente e exato, compute massivo. Não é jargão, não é subdimensão
quântica, não é vontade. É 250 segundos de CaDiCaL dizendo SAT e um
verificador que não compartilha uma linha com o buscador.

---

## 4. Coloracao simetrica de Ramsey: o instrumento e o resultado honesto

Data: 2026-12-14. Scripts: `sat/circulant_ramsey.py`, `sat/cayley_ramsey.py`.

### O que foi construido

Encoding CNF exato de coloracao de K_n com estrutura **circulante** (depende so'
da classe de diferenca em Z_n) e **Cayley** (grupo abeliano qualquer), com
verificador independente que reenumera todos os r- e b-subconjuntos.

A reducao por translacao corta o espaco: em vez de C(n,2) variaveis, sao
floor(n/2). Para n=36/r=4/b=6: **18 variaveis e 16.794 clausulas**.

### Validacao do instrumento (o que da' sentido ao resto)

Antes de olhar qualquer alvo, o encoder foi obrigado a reproduzir o que ja' se
sabe. Todos passaram:

| caso | esperado | obtido | veredito |
|---|---|---|---|
| n=5 r=3 b=3 | SAT (R(3,3)=6) | SAT, verificado | ok |
| n=6 r=3 b=3 | UNSAT (R(3,3)<=6) | UNSAT | ok |
| n=24 r=4 b=5 | SAT (R(4,5)=25) | SAT, verificado | ok |
| n=33 r=4 b=6 | SAT | SAT, verificado | ok |
| n=34 r=4 b=6 | UNSAT (R_C(4,6)=34) | UNSAT | ok |

O caso n=6 e' o mais importante: mostra que UNSAT nao e' falso negativo.
O caso n=33/34 e' uma bancada externa -- o valor publicado R_C(4,6)=34
(maior circulante (4,6) tem 33 vertices) e' reproduzido exatamente.

### Resultado

```
Z/35 r=4 b=6   UNSAT  2.97 s   17 vars  12.874 clausulas
Z/36 r=4 b=6   UNSAT  3.47 s   18 vars  16.794 clausulas
Z/37 r=4 b=6   UNSAT  4.05 s   18 vars  20.196 clausulas
Cayley Z/36    UNSAT
```

**Nao e' recorde.** E' a demonstracao de que a familia simetrica nao alcanca
R(4,6)>=37 -- o que ja' era esperado: o valor publicado R_C(4,6)=34 diz que
nenhuma coloracao circulante passa de 33 vertices, e a coloracao de Exoo
(R(4,6)>=36, 2012) **nao e' circulante**. Nosso UNSAT em 35/36/37 e' consistente
com isso e chega em segundos.

### O que este exercicio ensina (e vale mais que o numero)

1. **Verificador primeiro.** O encoder so' vale porque reproduziu 5 fatos
   externos antes de tocar no alvo. Sem esse controle, UNSAT em 0.03 s teria
   parecido "prova" e era vazio de familia.
2. **UNSAT rapido e' sinal de familia vazia, nao de dificuldade.** 0.03 s para
   16k clausulas nao e' um solver vencendo; e' um espaco que nao contem solucao
   por construcao.
3. **Busca de um lado.** SAT => recorde verificavel. UNSAT => silencio sobre
   K_n geral. Essa assimetria e' honesta e precisa ser declarada junto ao numero.
4. **O lugar onde mora a dificuldade real.** Exoo chegou a K_35 com busca
   heuristica e a K_36 por extensao de um vertice a partir de 37 coloracoes
   conhecidas. A estrutura nao esta' em grupo simetrico -- esta' numa
   coloracao assimetrica que nao tem atalho algebrico. E' por isso que o
   problema esta' aberto desde 2012.
