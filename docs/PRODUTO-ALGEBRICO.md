# Cap sets: o produto algébrico bate a busca local — e a estrutura do ótimo

Data: 2026-12-14. Scripts: `camada13_produto.py`. Verificador: `verifiers.verify_cap`.

## Correção de uma conclusão errada

Em `docs/CAMADA13-RESULTADO.md` eu escrevi que "família algébrica é impossível
por aritmética: o ótimo n=4 é 20, não potência de 3". **Estava errado.**

O que é verdade: um cap construído como *gráfico sobre o espaço inteiro* tem
3^d pontos. Isso não alcança o ótimo. Mas o **produto cartesiano de caps
pequenos** funciona, e o tamanho é o produto dos fatores — não uma potência
de 3.

```
cap F_3^2 ótimo: 4 pontos   (A)
cap F_3^3 ótimo: 9 pontos   (B)

n=5:  A x B     = 36 pontos  (80,0% do ótimo 45)
n=6:  B x B     = 81 pontos  (72,3% do ótimo 112)
n=8:  B x B x A = 324 pontos (63,3% do ótimo 512)
```

Todos verificados como cap. **Custo de geração: zero. Custo de verificação:
microssegundos.**

## A comparação que importa

```
n=6:  busca local (decrescimento + troca 1-por-1, 30s x 4 seeds):  66 pontos  58,9%
      produto algébrico (sem busca, sem compute):                   81 pontos  72,3%
      ganho: +23% sem gastar CPU
```

Isso inverte a conclusão anterior e confirma a lição do `arc` exp04 por outro
caminho: **construção algébrica como operador vence mutação cega.** Não é a
"família algébrica" que estava errada; era a *minha* construção algébrica.

## A estrutura do ótimo: porque nem produto basta

Backtracking achou o cap ótimo de n=4 (20 pontos) em 2,7 s. Anatomia:

```
distribuicao na coordenada 0: {0: 8, 1: 6, 2: 6}     NAO uniforme
projecao em F_3^3:            14 pontos distintos de 20   (6 pares colidem)
```

- **Não é produto** — produto dá distribuição uniforme nas fatias.
- **Não é gráfico** — gráfico dá 20 projeções distintas.
- É irregular, com colisões estruturadas na projeção.

Isso explica por que produto satura em 72,3%: ele é regular por construção. Os
31 pontos que faltam em n=6 exigem a irregularidade específica do cap ótimo.

## Quadricas elípticas: Q=0 não é cap

Testei a elíptica canônica `Q = -x0² + Σxi²`:

```
n=2:   5 zeros, cap=False     n=5:  81 zeros, cap=False
n=3:   9 zeros, cap=False     n=6: 261 zeros, cap=False
n=4:  21 zeros, cap=False
```

Quadráticas contêm retas em F_3^n, então Q=0 nunca é cap. A construção
"elíptica" da literatura não é Q=0 — é uma **órbita** de um grupo sobre a
quádrica, o que é substancialmente mais sutil.

Nota: n=3 tem 9 zeros e 9 é o ótimo, mas não é cap — coincidência de contagem,
não igualdade de conjunto.

## O que ficou estabelecido

1. **Produto de caps ótimos é um gerador válido e barato** — bate busca local
   em todas as dimensões testadas, sem gastar CPU.
2. **Produto satura em ~63-80%** porque é regular; o ótimo é irregular.
3. **Q=0 não serve**; a construção elíptica real é por órbita, não por zeros.
4. **Backtracking é viável até n=4** (2,7 s para 20 pontos). Em n=5 custa mais;
   em n=6 é inviável.

## Próximo passo com base nisto

Não é "mais compute". É: usar o **produto como piso garantido** (81 pontos em
n=6, imediato) e procurar **operações que quebrem a regularidade preservando a
propriedade de cap** — por exemplo, "torcer" um dos fatores por um automorfismo
que dependa do outro fator. Se essa torção encontrar mesmo um único cap de 82
pontos em n=6, é progresso verificável sobre o piso. Se nenhuma torção funcionar
em N tentativas, isso é um limite medido da família produto, não do problema.
