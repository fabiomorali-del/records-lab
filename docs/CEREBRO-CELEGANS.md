# Cérebro do C. elegans: o que medi, o que sobreviveu, o que morreu

**Status: LINHA ENCERRADA.** Não reabrir sem ler a seção "O que isto NÃO prova".

**Data:** 16 de dezembro de 2026
**Repositório:** `records-lab`, lições L85–L92
**Custo total:** ~4 h de CPU, zero GPU, nenhum parâmetro ajustado

---

## Por que esta linha existiu

A pergunta do Fabio foi: *"você consegue simular um cérebro humano real e suas
interações dos neurônios?"*

A resposta curta, medida: **compute não é a parede.** O escalonamento cabe em
2.300–5.000 H100 (SOBE 2025) e a escala humana já rodou em 14.000 GPUs
(Lu et al. 2024). As paredes reais são outras:

| Parede | Número |
|---|---|
| **Varredura** | MICrONS 1 mm³ = 1,4 PB, ~3 anos ⇒ humano = 1,7 EB e 3,6 M anos serial |
| **Ignorância** | Sandberg–Bostrom: 1e15–1e30 FLOPS = 15 ordens de não-saber |
| **Ausência de gabarito** | registra-se ~200 de 86e9 neurônios |

A terceira parede é a que importa para a arquitetura FunSearch: **sem verdade de
referência, não há verificador.** Então o problema não é "simular", é "contra o
que você compara".

O `C. elegans` é o único organismo com **conectoma completo desde 1986** — e,
crucialmente, desde 2023 tem **gabarito funcional medido**: o atlas de
propagação de sinal do Randi et al.

---

## O que medi

### Dados (todos públicos, nenhum ajuste)

| Fonte | Conteúdo | Onde |
|---|---|---|
| **Gabarito** | Randi et al. 2023, *Nature* 623:406 — 300×300 `dFF` medido, `q` (FDR), `occ` | PyPI `wormneuroatlas` → `data/funatlas.h5` (18 MB) |
| **Estrutura** | Cook et al. 2019 / OpenWorm c302 | `herm_full_edgelist.csv` (7.379 linhas) |

Redução aos 300 neurônios do atlas: **3.995 arestas dirigidas**, 4.641 arcos.
Pontos de avaliação: **25.172 pares** observados, **1.000 positivos** (4,0%).
Estrato sem sinapse direta: **23.160 pares, 773 positivos**.

### O placar principal (L85)

```
preditor                          AUC      bootstrap 95%
A^1  conexão direta ........... 0,5766
A^2  caminhos de 2 passos ..... 0,6438   [0,6269 ; 0,6611]
grau (controle) ............... 0,5537
rótulos embaralhados .......... 0,5042
```

**A² − A¹ = +0,0672**, intervalo de confiança não cruza o valor de A¹.

E o controle que decide — dentro do estrato **sem** sinapse direta, A² dá
**0,6033**, não 0,5. **O sinal está onde não há conexão alguma.** Reprodução
independente de Sale & Richardson 2026 (que reporta 0,603 no mesmo estrato).

Monotonicidade medida (taxa de resposta por A², estrato sem sinapse):

```
A^2 = 0   302/12.926 = 2,34%
A^2 = 1   146/3.962  = 3,69%
A^2 = 2   101/2.379  = 4,25%
A^2 = 3    72/1.548  = 4,65%
A^2 = 4+  152/2.345  = 6,48%
```

Crescimento monotônico de 2,8×. É contagem, não interruptor.

### A melhor variante (L86)

Entre 9 preditores testados, `A²/(grau_i · grau_j)` venceu: **0,6594** (+0,0156).
Sobreviveu a:

- bootstrap **pareado** (B=2000, mesmos pares): IC **[+0,0094, +0,0222]**, `P(Δ≤0) = 0,0000`
- Bonferroni para 9 testes: α = 0,0056, p empírico 0,0000
- **split-half**: escolhido no treino (0,6679) → confirmado no teste (**0,6518**, +0,0120)

O ganho é de **2,4% relativo**. Incremental, não revolucionário.

### A pergunta que o paper não faz (L88–L91)

O paper mede *quão bem* o conectoma prediz. Não pergunta *se ele é ótimo*.
Rodei busca evolutiva no espaço de grafos com **grau in/out fixos** (vizinhança:
troca dupla), com o verificador exato.

**O resultado final, e é o que fecha a linha:**

```
                        TREINO      TESTE
grafo evoluído ....... +0,1107     -0,0097 ± 0,0073
```

5 splits estratificados, 40.000 trocas cada. **4 de 5 negativos no teste,
nenhum positivo, IC exclui zero pela esquerda.** Encolhimento de **109% do
ganho** — a vantagem não evapora, ela inverte de sinal.

**Leitura:** a busca supervisionada, que vê os rótulos, **só melhora decorando**.
O conectoma real nunca viu rótulo nenhum e **generaliza melhor**.

### O contraste que sobrevive (L88)

```
grafo ALEATÓRIO de mesmos graus ... 0,4946  (moeda)
conectoma real .................... 0,6033
diferença ......................... +0,1087
```

**O arranjo importa; o grau sozinho não explica nada.** Mas atenção: a L89
mostrou que evoluir de um grafo aleatório **não-evoluído** chega ao mesmo
patamar (0,6033 ± 0,0068). O que isso quer dizer é que 0,60 é o atrator
genérico de uma busca nesse espaço — **não** que o arranjo biológico seja
especial.

---

## O que morreu (tudo com número)

| Hipótese | Medição | Veredito |
|---|---|---|
| "O conectoma otimiza roteamento sem ambiguidade" | A²==1: real 9.916 vs nulo 14.896±142, **z=−35** | **REFUTADA e invertida** |
| "É próximo de um grafo C4-livre de Zarankiewicz" | C4: real 177.246 vs nulo 97.345±928, **z=+86** | **REFUTADA** — 1,82× *mais* C4 |
| "P4 é probabilidade de colisão de caminhadas" | colisão real = `(AAᵀ)/(dᵢdⱼ)` dá **0,6318**, pior que P4 | **interpretação errada**, número certo |
| "λ₁ (Perron) é menor no real" (previsão IAS) | real 21,58 vs nulo 20,58, **z=+21** | **FALSIFICADA** |
| "Módulos protegem contra reverberação" (ρ<0,90) | bipartição de Fiedler degenerou (18 vs 282, Q=+0,029) | **teste inválido**, não citar |
| "O real está no topo do ótimo local" (L88) | evoluir de aleatório empata | **REFUTADA** pela L89 |

---

## O que isto NÃO prova

Esta seção existe para impedir que a próxima sessão repita o trabalho.

1. **Não prova que o conectoma foi otimizado para propagação.** Prova que ele é
   um ponto bom — igual a muitos outros pontos bons alcançáveis por busca
   cega. Deriva neutra chega ao mesmo lugar.

2. **Não prova que a AUC 0,60 é um bom número.** É predição de *se* o sinal
   propaga, não de quanto. Os autores reportam correlação de apenas ρ=0,137 com
   magnitude de resposta. O conectoma diz pouco sobre força.

3. **Não prova que A² é o mecanismo.** É um preditor estatístico que funciona
   sem parâmetros. O mecanismo biológico de propagação indireta (gap junctions,
   neuromodulação, sinapses elétricas) não foi isolado.

4. **Não é inovador.** O núcleo já está em Sale & Richardson 2026
   (`bioRxiv 2026.11.03.762695`): caminhos de 2 passos, rewiring preservando
   grau, AUC 0,603 no estrato sem sinapse. O contexto de núcleo-periferia
   também é publicado (rich club N=11, Towlson 2013; hourglass, Sabrin &
   Drovrolis 2020). Meus C4 (z=+86) e Perron (z=+21) reproduzem essa
   literatura por outro caminho.

5. **A L87 marcou que meu nulo de rewiring estava quebrado** (preservava grau
   mas alterava o número de arestas). O achado qualitativo sobreviveu porque a
   variância entre reembaralhamentos é 0,95% contra 1,82× de diferença, mas o
   **z=+86 não deve ser citado como se o nulo fosse perfeito**.

---

## O que eu faria diferente

1. **Ter escrito o teste de holdout antes de rodar a evolução.** Eu rodei 3
   versões (L88 → L89 → L90) antes de perceber que quem vê os rótulos não pode
   ser juiz. O holdout é a primeira coisa a escrever, não a última.

2. **Ter posto a guarda de divergência no script que produz o resultado**
   (L92), não no que eu estava depurando. Guarda ausente não dá erro — dá
   número.

3. **Ter validado o nulo medindo os invariantes** antes de usá-lo (L87). Um
   nulo errado não dá resultado aleatório; dá resultado **sistematicamente
   enviesado na direção do defeito**.

---

## Regras que ficam

1. **Antes de dizer que uma estrutura é "boa" para algo, meça a distância ao
   ótimo local — partindo de pontos aleatórios, não do próprio objeto.** Um
   teste de otimalidade que parte do objeto testa estabilidade, não otimalidade.

2. **Todo otimizador que vê os rótulos precisa de holdout, sempre.** O
   encolhimento treino→teste é mais informativo que o ganho: ele mede quanto do
   resultado era ruído ajustado.

3. **Guarda de divergência no script que produz o número.** E ela tem de
   *abortar*, não avisar. Um veredito que aceita tudo não é um verificador.

4. **`wormneuroatlas` funciona e é a via de acesso ao gabarito.** Não tentar
   baixar do OSF (`e2syt`) nem raspar `funconn.princeton.edu` — a API responde
   mas os dados vêm do pacote. Instalar com `.venv/bin/pip install wormneuroatlas`
   e ler `data/funatlas.h5` com `h5py`.

---

## Artefatos

| Arquivo | O que é |
|---|---|
| `preditor_2passos.py` | preditor A¹/A² contra gabarito (L85) |
| `preditor_controles.py` | estratos, grau, químico vs elétrico (L85) |
| `preditores_busca.py` | 9 variantes de preditor (L86) |
| `p4_significancia.py` | bootstrap pareado, Bonferroni, split-half (L86) |
| `controle_confusao.py` | viés de amostragem, AUC estratificada |
| `teste_rewiring.py` | colapso sob rewiring (L87) |
| `c4_zarankiewicz.py` | C4, entropia espectral, Perron (L87) |
| `roteamento_unico.py` | hipótese refutada de rota única (z=−35) |
| `compartimentacao2.py` | modularidade validada em 4 casos (abortou 2×) |
| `evolucao_controle.py` | real vs 3 aleatórios, A² incremental (L89) |
| `holdout_evolucao.py` | **o holdout que fecha a linha** (L91) |
| `consolida_resultados.py` | inventário verificável dos JSONs |
| `results/RESUMO-L85-L92.json` | todos os números, com procedência |

---

## Próxima linha (não é esta)

O gargalo que esta linha expôs é o mesmo das L77–L82: **verificador exato é
fácil, gerador é o gargalo** — e, mais grave, **gerador que vê a resposta pode
decorar**. O alvo onde isso ainda não foi resolvido:

- `schur-9`: gap 907.001 (relativo 4793%, o maior dos 253 alvos triados)
- `binary-code-27-10`: gap 1073, com construção algébrica (Hamming/BCH/GF) —
  e a lição já medida é que **construção vence busca** (24 vs 15 em z(8;2))
- `kissing-number-18`: gap 8048

Antes de qualquer código: consultar `leapsinbounds.org` para ver se
`lower == upper`. Foi essa checagem que fechou o cap set n≤6 e evitou CPU
desperdiçada.
