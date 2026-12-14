# Mapa de métodos para K_q(n,R), denominadores comuns e híbridos

Data: 2026-12-14. Levantamento denso a partir de: Marosi 2608.19872v2 (lido,
tabelas 1 e 2), Gijswijt & Polak 2504.01932 (lido, v2 jun/2026), Cairn Commons
P-covering-codes (estado 2026-11), tabelas de Kéri (via Cairn), Van Laarhoven
et al. (tabu search), Blokhuis–Lam / Hämäläinen et al. (bounds inferiores),
Davydov / Honkala (construções algébricas), FunSearch (Nature 2023) e
AlphaEvolve. Métodos marcados **[medido aqui]** foram implementados e medidos
neste repo; os demais são identificados na literatura, não reproduzidos.

---

## PARTE 1 — Inventário por família

### A. Busca local sobre o conjunto (o mainstream)

| método | o que faz | garantia | medido aqui |
|---|---|---|---|
| Tabu search | troca 1 palavra, lista tabu, tenures | nenhuma | incerto (não reproduzi) |
| Simulated annealing | aceita piora com prob. exp(−Δ/T) | nenhuma | pior que LNS |
| GA / evolução | população de códigos, crossover de conjuntos | nenhuma | não testado |
| Busca focada (Marosi L) | seeding estrutural + remove-and-repair | nenhuma | **[medido]** |
| LNS "coverage transform" (Marosi T) | avalia TODAS as posições de uma palavra de uma vez | nenhuma | **[medido]** |

O que Marosi reporta: *"Candidate evaluation dominates the run time (at least
92,9% on all reference cells)"*; WalkSAT-noise e tabu pioraram; SA perdeu para
busca focada apesar de 33× mais movimentos.

### B. Programação matemática exata (o que dá PROVA)

| método | o que faz | garantia | medido aqui |
|---|---|---|---|
| SAT / CNF | x_c para cada palavra + cobertura + at-most-M | **UNSAT = prova** | **[medido] 5/5 controles** |
| ILP / branch-and-bound | min Σx, Σ_{c∈B(u)} x_c ≥ 1 | prova se fechar | não testado |
| MaxSAT / PBO | relaxa cobertura, minimiza violações | prova + ótimo | não testado |

Limite medido: q^n ≈ 256. SAT fecha com M exato; o UNSAT correspondente custa
~150× mais (1,4 s vs 212 s em K_2(7,1)).

### C. Limites inferiores por desigualdades lineares

| método | o que faz | garantia | medido aqui |
|---|---|---|---|
| Sphere covering | ⌈q^n / |B_R|⌉ | prova (fraca) | usado como piso |
| Van Wee | desigualdade sobre A_i(u), melhora quando (r+1) ∤ (n+1) | prova | não implementado |
| Johnson / Zhang / Zhang–Lo | desigualdades adicionais, q=2 | prova | não implementado |
| Dual feasibility | certificado = ponto dual racional | **prova verificável** | não implementado |

Formulação (Gijswijt–Polak, Prop. 1.1): se toda (n,K,q,r)-code satisfaz
Σλ_i A_i(u) ≥ β, então K ≥ β q^n / Σ λ_i C(n,i)(q−1)^i. **O certificado é o
vetor (λ,β) em aritmética exata** — é exatamente o perfil "o verificador exige
construir o certificado" que o experimento original mirava.

### D. SDP / hierarquias (fronteira de 2025-2026)

| método | o que faz | garantia | medido aqui |
|---|---|---|---|
| Matrix cuts (Gijswijt 2005) | corte matricial PSD sobre o espaço de códigos | prova | não |
| Lasserre / soma-de-quadrados | sobe a hierarquia, mais PSD | prova | não |
| Redução por Aut(q,n) | quocienta permutações de posição e de símbolo | prova, e **encolhe a matriz** | usado (forma binária) |

Gijswijt & Polak (v2 jun/2026) *"set new records across a broad range of q, n,
r"* no lado inferior usando exatamente Lasserre + simetria + objetivo melhor.
Isto é importante: **o lado inferior de 2026 já foi atacado com as ferramentas
pesadas.** O lado superior é o que ficou exposto (Marosi, ago/2026).

### E. Construções algébricas

| método | o que faz | garantia | medido aqui |
|---|---|---|---|
| Direct sum | K_q(n1+n2, R1+R2) ≤ K_q(n1,R1)·K_q(n2,R2) | construção | **[medido]** |
| Regra de comprimento | K_q(n+1,R) ≤ q·K_q(n,R) | construção | **[medido]** |
| Monotonicidade | K_q(n+1,R+1) ≤ K_q(n,R) | construção | **[medido]** |
| Hamming encurtado/puncionado | código linear, radius 1 | construção | **[medido]** |
| Códigos semi-lineares A+L | união de cosets de subespaço | construção | **[medido] hoje** |
| Perfect codes | q=3, n=13 → 59049 exato | ótimo | citado |

---

## PARTE 2 — Denominadores comuns (o que atravessa as famílias)

**D1. Todos os métodos superiores são o mesmo problema, só que amostrado de
formas diferentes: minimizar |A| tal que A + B_R ⊇ espaço.** Tabu, SA, GA, LNS
e busca focada mudam só *como* se propõe A. Nenhum deles muda o problema.

**D2. Todos os métodos inferiores são relaxações do mesmo poliedro.** Sphere
covering é o LP trivial; Van Wee adiciona desigualdades válidas; SDP adiciona
PSD. É uma escada de relaxação, não métodos distintos.

**D3. Simetria é o único recurso que ajuda os DOIS lados.** Aut(q,n) atua em
códigos e em vetores duais; quocientar reduz o espaço de busca (lado superior)
e reduz a matriz do PSD a blocos (lado inferior). Por isso aparece em Marosi
(seeding estrutural) e em Gijswijt–Polak (blocos de Lasserre).

**D4. O certificado é sempre um objeto finito e pequeno — exceto num lado.**
Superior: a lista de palavras (73 números). Inferior LP: o vetor (λ,β)
racional. Inferior SDP: uma matriz PSD (grande, e o verificador fica caro).
Isto é a assimetria decisiva: **inferior exato é barato de verificar, superior
é barato de verificar; só o SDP quebra isso.**

**D5. Todo mundo separa "achar" de "provar", e é aí que o orçamento se perde.**
Busca local nunca prova. SAT prova mas não acha em espaço grande. O gargalo não
é nenhum dos dois: é a **interface** entre eles.

**D6. Granularidade do movimento define o platô.** Um-codeword-por-vez trava
(medi: K_3(6,1) M=73 não fecha em 120 s). Bloco+reparação destrava (fecha em
~15 s). A unidade de movimento tem que ser a mesma escala da estrutura ótima.

**D7. O objeto intermediário mais útil é o quociente.** Todos os métodos que
funcionam em escala reduzem o problema a um espaço menor e resolvem lá: LNS
reduz a janela, SAT reduz por propagação, simetria reduz por órbita, minha
redução reduz por subespaço. **Reduzir e levantar é o padrão vencedor.**

**D8. Nenhum método desta literatura é gerador de construções; todos são
otimizadores de conjuntos.** Não há, nos papers de 2025-2026, um LLM propondo
*estrutura*. Marosi declara contribuição com Claude, mas ela aparece no texto,
não no laço. **Esta é a lacuna real** — e é o que FunSearch/AlphaEvolve fazem
em outros domínios.

---

## PARTE 3 — Híbridos (incluindo os nossos)

### H1. Redução por quociente + SAT no quociente  **[medido, novo aqui]**
`coset_cover.py`. Força C = A + L com L ≤ Z_q^n linear. O problema colapsa a
um set cover em q^(n−k) elementos, resolvido exato. Levanta e verifica.
Custo por subespaço: ~5 ms (guloso) em vez de 17,8 s (SAT direto).
Controles hoje: K_3(4,1)=9, K_2(4,1)=4, K_3(5,1)=27, K_2(7,1)=16 — gap +0 em
todos, verificado por enumeração pura.
**Denominador usado:** D7 (reduzir e levantar) + D3 (simetria) + D5 (achar no
quociente, provar no original).

### H2. Simetria com parâmetro derivado, não varrido  **[medido]**
`covering_sat_sb.py` com w = peso mínimo da palavra não-nula. A branch correta
decide rápido (0,16 s); o somatório mata (77,7 s). **Correção:** derivar w da
construção conhecida em vez de branquear — transforma O(n) branches em 1.
**Denominador:** D3.

### H3. Kit de construções + busca de 1 nível  **[proposto]**
Não buscar códigos; buscar *programas* que combinam construções. O espaço é
pequeno (diretas somas, encurtamentos, produtos de alfabeto, quocientes),
a avaliação é barata, e o resultado é uma árvore de construção com certificado
em cada folha. É FunSearch restrito a um DSL de códigos. **Denominador:** D8 (a
lacuna), D4 (certificado pequeno).

### H4. Certificado dual como gerador do superior  **[proposto]**
O ponto dual (λ,β) do LP não é só prova: as desigualdades ativas apontam quais
palavras estão "no limite". Usar o dual para *guiar* a busca local superior
(onde há folga apertada, é onde a estrutura importa). Nenhum paper faz isso
explicitamente. **Denominador:** D2 + D5.

### H5. Ilhas por FAMÍLIA, não por seed  **[proposto]**
Ilhas = famílias de construção (linear, cosets, shortening, product). Migração
só de programas que já produziram algo verificado. Impede o modo de falha
medido (15 seeds → 15 vezes o mesmo platô). **Denominador:** D1 + D6.

---

## PARTE 4 — Tabela de custo × garantia (o critério de escolha)

| método | custo/veredito | o que garante | verifica em |
|---|---|---|---|
| LNS / tabu / SA | ms a s | nada | — |
| Quociente (H1) | ~5 ms/subespaço | limite superior | s (enumeração) |
| Construções (E) | μs | limite superior | s |
| SAT | 1 s a 200 s | SAT=testemunha, UNSAT=prova | s |
| LP dual | s | **prova (inferior)** | ms (racional) |
| SDP | h | **prova (inferior)** | caro (PSD) |

**Regra:** o método escolhido tem que ser o mais barato que dá a garantia
necessária. Superior → construções/quociente. Prova → SAT pequeno ou LP dual.
SDP só quando LP falha e a célula importa.

---

## PARTE 5 — O que ficou aberto e é nosso

1. **H1 em célula com folga** — semi-linear + quociente nas células q≥4/R≥4
   onde o bound foi herdado de construção geral. É a única combinação que é ao
   mesmo tempo barata, garantida e não publicada como método.
2. **H3 (DSL de construções)** — o único lugar onde um LLM tem trabalho real:
   propor estrutura, não conjuntos. Verificador já pronto.
3. **H4 (dual guiando o superior)** — barato de testar: computar (λ,β) para uma
   célula e ver se as palavras apertadas preveem onde a busca local falha.

O que **não** é nosso e não vale repetir: SDP+Lasserre no lado inferior
(Gijswijt–Polak, jun/2026) e busca local pura no superior (Marosi, ago/2026).
