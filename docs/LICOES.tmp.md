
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
