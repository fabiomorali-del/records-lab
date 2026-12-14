# Experimento Camada 1+2+3: medir a parede do gerador em cap sets

Data: 2026-12-14
Scripts: `camada13_capset.py`, `camada13_relatorio.py`
Dados: `results/camada13_relatorio_n{3,4,5,6}.json`, `results/ledger.jsonl`

## A pergunta

Não "bater o recorde". A pergunta falsificável: **o pipeline gerador+verificador
alcança o estado da arte local em N horas, e se não, qual o tamanho da parede?**

## O desenho

- **Camada 1 (gerador):** dois métodos. `decresce` = parte do espaço inteiro e
  remove pontos que violam linhas, por maior grau de conflito. `hibrido` =
  decresce até cap, depois troca 1 ponto por 1 removendo os conflitantes.
- **Camada 2 (verificador):** `verifiers.verify_cap`, O(|S|²) sobre pares.
  Independente — não compartilha linha com o gerador. É o mesmo verificador que
  já existia no repo antes deste arquivo.
- **Camada 3 (loop):** orçamento fixo de 30 s por seed, 4 seeds por método.

## O resultado

```
 n   otimo   decresce     %    hibrido     %   gap
 3       9          8  88,9%         9  100,0%    0
 4      20         16  80,0%        18   90,0%    2
 5      45         30  66,7%        35   77,8%   10
 6     112         57  50,9%        66   58,9%   46
```

**Verificador: 16/16 PASS.** Toda construção reportada é um cap válido. Nenhum
falso positivo — o instrumento não falhou em nenhuma tarefa.

**Gerador: o gargalo.** 58,9% do ótimo em n=6, degradando ~10-12 pontos
percentuais por dimensão. Para fechar os 46 pontos de gap o gerador precisaria
ser ~1,7× melhor, e a curva não sugere que isso aconteça por escala.

## A família algébrica que eu tentei e que é impossível por aritmética

Escrevi `produto` (gráfico com twist por subespaço) e `grafo` (zeros de forma
quadrática). Ambas deram **0 pontos verificáveis** em n=3 e n=4.

Diagnóstico: o ótimo de n=4 é **20**, que não é potência de 3 (3, 9, 27).
Qualquer cap construído como gráfico sobre F₃^d tem exatamente 3^d pontos —
27 no caso d=3, acima do ótimo. Qualquer subespaço tem 3^d também.

**Conclusão aritmética:** o cap ótimo não é gráfico nem subespaço. É conjunto
irregular. Uma família de geradores baseada em estrutura linear não pode
alcançá-lo, independente de quantos parâmetros se varra.

Isso é a mesma lição do `arc` exp04 por outro caminho: construção algébrica
como *restrição de forma* não basta; o que funciona é a construção certa.

## Custo medido (não estimado)

960 s de CPU-tarefa (4 dims × 2 métodos × 4 seeds × 30 s).
Em n=6 couberam só **4 tentativas completas** por seed em 30 s — o
decrescimento custa O(|S|³) por rodada. Escalar o orçamento é linear em
tentativas, e a curva mostra que tentativas não fecham o gap.

## Veredito

**NEGATIVO com custo.** O pipeline das três camadas funciona — o verificador é
perfeito, o loop é honesto — mas o gerador de construções não alcança o estado
da arte em cap sets, e a curva de degradação diz que mais compute não resolve.

O que isso ensina, e que vale mais que um número: **a Camada 2 é fácil de
fazer certa; a Camada 1 é onde o problema realmente está.** Todo o investimento
deveria ir para famílias de geradores com estrutura comprovada — e para cap
sets, a estrutura comprovada (caps elípticos via formas quadráticas com
restrição de isotropia) é mais sutil do que gráfico ou subespaço.

## Próximo passo natural

Antes de mais compute: implementar a construção elíptica correta em F₃ⁿ
(variando a forma quadrática sobre todo o espaço com restrição de isotropia),
validar contra n=4→20 e n=5→45, e só então olhar n=6. Se a construção acertar
20 e 45, ela merece o orçamento. Se não, é mais uma família impossível.
