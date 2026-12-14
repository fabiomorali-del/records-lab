# Experimento falsificável: arquitetura de descoberta verificável

Data: 2026-12-14 · Repo: records-lab · Estado: verificador pronto, gerador a construir

---

## 1. Sweet spot escolhido

**Códigos de cobertura q-ários, K_q(n,R).** Onde a assimetria entre gerar e
verificar é máxima e foi medida nesta máquina:

| propriedade | estado medido |
|---|---|
| verificação | enumeração completa de q^n palavras, Python puro, `< 1 s` para q^n ≤ 10^5 |
| determinismo | total — não há amostragem nem tolerância no veredito |
| completude | o verificador decide sempre (aceita ou aponta as palavras descobertas) |
| espaço de construções | escolher M palavras em q^n: astronômico |
| folga no estado da arte | tabela de Kéri sem revisão desde nov/2011; Marosi (ago/2026) provou que 83 células ainda tinham folga e que nenhuma busca de limite superior estava esgotada |
| custo | CPU pura, sem GPU |

**Por que não os alvos anteriores** (todos reprovados por medição, docs/LICOES.md):
cap set local (satura em 84 vs ótimo 112, quatro mecanismos independentes),
Ramsey por SAT (2×10⁷ anos extrapolados), Cayley abeliano para grau-diâmetro
(39-61% do publicado, prova exaustiva de ausência).

O erro comum aos três: eu media "espaço é grande" e "verificação é barata", mas
nunca media **quanto do teto o recorde atual já ocupa**. Regra nova (L118-L120):
medir a folga antes de escolher o alvo.

## 2. Espaço de construções

Para um M candidato, o espaço é `C(q^n, M)`. Inviável por força bruta, mas
estruturado: a bola de Hamming é invariante por (a) permutação de coordenadas e
(b) translação em Z_q^n. Isso permite:

- **Gerador estrutural** (não aleatório): famílias algébricas conhecidas —
  códigos de Hamming sobre GF(q) encurtados/puncionados, somas diretas
  `K_q(n1+n2, R1+R2) ≤ K_q(n1,R1)·K_q(n2,R2)`, regra de comprimento
  `K_q(n+1,R) ≤ q·K_q(n,R)`, produtos de alfabeto.
- **Gerador LLM**: propor *combinações* de famílias e deformações locais, nunca
  conclusões. A saída do LLM é código Python que constrói um conjunto de
  palavras, não um número.
- **Loop com ilhas**: população de *construtores* (programas), não de coberturas.
  Ilhas separadas por família; migração só de construtores que já produziram
  algo verificado.

## 3. Verificador (pronto, 5/5 controles com prova)

`covering_sat.py` — decisão exata via CaDiCaL + `verify_centers()` independente.

    SAT   -> cobertura de M existe, testemunha re-verificada por enumeração
    UNSAT -> nenhuma existe  ==>  K_q(n,R) > M   (PROVA)

Controles medidos — cada um com SAT na cota e UNSAT em K−1:

| célula | K | SAT | UNSAT em K−1 |
|---|---|---|---|
| K_2(3,1) | 2 | 0,00 s | 0,00 s |
| K_2(4,1) | 4 | 0,00 s | 0,00 s |
| K_2(5,1) | 7 | 0,01 s | 0,07 s |
| K_2(6,1) | 12 | 0,45 s | 30,72 s |
| K_2(7,1) | 16 | 1,40 s | 212,28 s |

`covering.py` — busca local focada + `verify()` em Python puro (enumera Z_q^n,
`itertools`, zero numpy). Verificador correto; busca fraca (não fecha K_2(4,1)
em 20 s). Mantido como linha de base negativa.

## 4. Mapa de escala medido (corte 110 s por instância)

| célula | M | resultado | tempo |
|---|---|---|---|
| K_2(7,1) | 16 | SAT + verificado | 0,95 s |
| K_2(7,1) | 15 | LIMITE | — |
| K_2(8,1) | 32 | SAT + verificado | 11,34 s |
| K_2(8,1) | 31 | LIMITE | — |
| K_2(9,1) | 62 | LIMITE | — |
| K_3(5,1) | 27 | SAT + verificado | 17,68 s |
| K_3(5,1) | 26 | LIMITE | — |
| K_3(6,1) | 73 | LIMITE | — |
| K_4(4,1) | 24 | LIMITE | — |

**Leitura honesta:** a fronteira útil é q^n ≈ 256. SAT com M exato fecha rápido;
UNSAT (a prova de otimalidade) é uma ordem de magnitude mais caro e morre antes.
Consequência: este pipeline **acha** coberturas, mas quase nunca **prova** que são
ótimas nessa faixa. Publicar um bound novo exige o UNSAT em M−1 — sem ele o
achado é "achei uma de tamanho M", que é limite superior, não resultado.

## 5. Experimento falsificável

**Pergunta única:** o pipeline gerador+verificador produz, dentro do orçamento,
uma construção verificada que bate o limite superior tabulado (Kéri, nov/2011)
em alguma célula com folga?

- **Hipótese nula:** nenhuma célula atacada melhora. Registrado como negativo
  com custo computacional — dado real sobre o tamanho da parede.
- **Métrica única:** número de células (q,n,R) com `M_verificado < UB_tabelado`.
  Nada mais conta. Tempo, iterações e "quase lá" vão para o anexo.
- **Baseline obrigatório:** as construções herdadas (`direct sum`, regra de
  comprimento, monotonicidade) reproduzidas e verificadas por mim antes de
  qualquer busca. Se eu não reproduzo o baseline, não começo.
- **Orçamento:** 20 h de CPU em 32 núcleos, 10 células, sem GPU. Parada
  automática se nenhuma melhoria em 6 h.
- **Critério de honestidade:** toda melhoria exige testemunha publicada e
  re-verificável em < 1 min por terceiro. Toda ausência de melhoria vai para
  `docs/LICOES.md` com o custo.

## 6. Primeiro candidato concreto

**Célula: K_3(6,1) — o clássico problema do bolão (football pool).**
3^6 = 729 palavras, |B_1| = 13, sphere-covering = 57. A tabela de Kéri não é
revisada desde 2011 nesta família, e a diferença entre o sphere-covering (57) e
o melhor limite superior tabulado é grande — é exatamente o perfil "folga real".

Candidato:
1. Reproduzir o UB tabulado por `direct sum` de K_3(3,1)=5 e K_3(3,1)=5 →
   M=25? Não: a soma direta dá K_3(6,2) ≤ 25, célula diferente. Para R=1 em
   n=6 a construção herdada é a regra de comprimento a partir de K_3(5,1).
   **Primeiro passo é reproduzir e verificar o UB exato da tabela** — sem isso
   não há contra o que comparar.
2. Gerar deformações estruturadas dessa construção (trocar palavras por
   vizinhas, remover redundância, mesclar duas construções de M=73).
3. Medir: existe M ≤ 72 verificado? Se sim, é melhoria de limite superior
   publicável. Se não em 6 h, negativo com custo.

O que **não** será feito: alegar otimalidade sem UNSAT. A decisão de quebra de
simetria por automorfismo (permutação de coordenadas × translação) é o próximo
passo técnico se a busca funcionar, porque é ela que pode tornar o UNSAT
tratável em 729 palavras.

## 7. Regra de publicação

Nada entra no README como resultado sem `verified: true` e uma testemunha que
um terceiro re-verifica em menos de um minuto. Ausência de resultado entra em
`docs/LICOES.md` com número, nunca como silêncio.

---

# Rodada 2 (2026-12-14): quebra de simetria, baseline verificado, negativo medido

## Quebra de simetria implementada e validada

`covering_sat_sb.py`. Duas quebras, ambas **válidas** (não heurísticas), porque
cada uma usa um automorfismo que preserva cobertura:

1. `0^n ∈ C` — transladar por `t = -c0` nunca muda cobertura.
2. Existe `w` com `1^w 0^(n-w) ∈ C` e nenhuma palavra de `C\{0}` de peso `< w`
   — permutar coordenadas põe o suporte em `{1..w}`; permutar o alfabeto em cada
   coordenada leva `y_i → 1` mantendo `0 → 0`.

Resultado medido: a branch correta decide rápido (`K_3(4,1)=9` em 0,0 s;
`K_2(7,1)=16` em 0,16 s), mas o **total é dominado pelas branches erradas** —
`K_2(7,1) M=16` levou 77,7 s somando todas as `w`. Regra registrada na L121:
quebre simetria para **encontrar** (parar na primeira SAT), não para **provar**
(exigir UNSAT em todas).

## Baseline verificado (o que faltava)

`results/football_M73.txt` — 73 palavras cobrem Z_3^6 (729) com raio 1,
reproduzido e verificado por enumeração completa em Python puro. Formato de
submissão direto (`q:` `n:` `r:` + uma palavra por linha). É o padrão do recorde
`71 ≤ K_3(6,1) ≤ 73`.

## Ataque a 72: negativo, com custo

LNS com score contínuo `|descobertas|·1000 + Σ_{cov≤2}(3−cov)`, kick 1→25.

    15 processos × 1500 s = 6,25 h de CPU
    descobertas: 2 2 2 2 2 2 2 2 2 3 3 3 3 4 5
    melhor: 2 palavras descobertas → NÃO fechou

Contraste: `M=73` fecha em 120 s em 7 de 8 processos. A distância 73→72 não é
1,4% de folga — é transição de fase. Registrado na L122.

## Auditoria automática

`audit.py` — verifica o contrato de publicação: toda alegação `verified: true`
precisa de testemunha que o auditor re-verifica independentemente.

O auditor **encontrou uma lacuna real**: cinco arquivos de cap set de rodadas
anteriores declaram `verified: true` sem carregar a testemunha. Não é fraude —
a verificação foi feita no processo, mas o arquivo não permite que um terceiro
repita. Ficam marcados como AVISO; a correção é salvar o conjunto junto com o
resultado em qualquer rodada futura.

## Próximo passo (único)

Um resultado publicável exige `M = recorde − 1` **verificado**, e para isso o
método local não basta. O caminho técnico é construir a partir de famílias
algébricas (códigos de Hamming ternários encurtados, produto de códigos menores)
e usar busca só como polimento local. Enquanto isso não acontece, o estado
honesto é: verificador pronto, baseline reproduzido, alvo não alcançado.
