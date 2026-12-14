# Compêndio de técnicas — C₅ / Erdős minimum overlap

Levantamento denso feito em 2026-12-14. Objetivo: extrair os **denominadores
comuns** das técnicas existentes e verificar quais são nossos e quais são prior
art. Toda técnica abaixo tem fonte; nada aqui é inventado.

## 1. Estado dos bounds (com fonte)

| | valor | quem / quando |
|---|---|---|
| lower | `0.38063623` (`0.38063625*`) | SSC, placa `teorth/optimizationproblems` |
| lower | `0.38055925` | Raval 2026, Arb + MPFI |
| lower | `0.38055470` | Price 2026, intervalo |
| lower | `0.380552` | Station 2026, 4 desigualdades de Fourier |
| lower | `0.37912` | Kim–Pilanci 2026, Toeplitz + Bochner |
| lower | `0.379005` | White 2023, Fourier + programa convexo |
| **upper** | **`0.380855628331948071`** | `BalAlperen/erdos36-c1b-upper-bound`, N = 9.633.792 = 147·2¹⁶, D = 10¹⁸ |
| upper | `0.380855634696143889` | Malko 2026, 37.632 células |
| upper | `0.3808556355` | Kirschenman, 18.816 células |
| upper | `0.380856403653142` | RetroIndex (EinsteinArena, 2º lugar) |
| upper | `0.380871` | Together AI 2026, 600 steps, LP sequencial |
| upper | `0.380876` | TTT-Discover 2026, 600 steps |
| upper | `0.380924` | AlphaEvolve 2025, 95 steps |
| upper | `0.380927` | Haugland 2016, 51 steps (`0.380926853433`) |

**Fato que muda o alvo:** a janela aberta é `0.38063623 … 0.380855628` — largura
**2,2·10⁻⁴**. Melhorar o upper bound hoje é trabalho na 6ª casa decimal dentro
dessa janela, não na 4ª.

## 2. Técnicas para UPPER bound (construção — nosso lado)

| # | técnica | quem | resultado | mecanismo |
|---|---|---|---|---|
| U1 | step function à mão (Swinnerton-Dyer) | Haugland 2016 | 0.380927, n=51 | construção analítica |
| U2 | LLM evolutivo | AlphaEvolve 2025 | 0.380924, n=95 | loop evolutivo sobre código |
| U3 | TTT (test-time RL) | Yuksekgonul 2026 | 0.380876, n=600 | RL na inferência |
| U4 | LP sequencial | Together AI 2026 | 0.380871, n=600 | LP a partir do SOTA |
| U5 | LSQR + polimento L-BFGS | EinsteinArena / RetroIndex | 0.3808564 | LSQR levou a perda de 1e-13 a 1e-50 |
| U6 | transferência escalonada (u,v)→(u+δ,v−δ) | Sonny / Kirschenman | 18.816 células | δ nos pares adjacentes, paridade alternada |
| U7 | subdivisão + refino | Malko 2026 | 0.380855634696, 37.632 células | split de célula + δ |
| U8 | **LSE/τ sobre incrementos EXATOS + L-BFGS-B** | BalAlperen (repro) | **0.380855628**, N=9,6M | lacunas exatas + FFT float64 só no incremento, τ→10⁻¹⁸ |
| U9 | merge de células adjacentes | Lean4 18.816 | 0.3808556355 | merge + refino de alturas |
| U10 | upsampling coarse-to-fine | Cumes 2026 | (C₁ e overlap) | 65k→131k→262k, achar saturação |
| U11 | **active-set escape** | Cumes 2026 | C₁: 1 breakpoint ativo vs 24.397 | muda o conjunto ativo e re-resolve |

## 3. Técnicas para LOWER bound (dual)

| # | técnica | quem | resultado |
|---|---|---|---|
| L1 | Fourier elementar + programa convexo | White 2023 | 0.379005 |
| L2 | Toeplitz + Bochner | Kim–Pilanci 2026 | 0.37912 |
| L3 | 4 desigualdades globais fase-sensíveis | Station 2026 | 0.380552 |
| L4 | bins de média + multiplicadores não-negativos + Arb/MPFI | Price / Raval 2026 | 0.3805547 / 0.38055925 |

Note a estrutura do L3/L4: `P(ξ) ≤ s(ξ)² − Q(ξ)²/(4s(ξ)²)`. É **dual-feasible
point verificado em intervalo** — exatamente o alvo diferenciador da arquitetura.

## 4. Os seis denominadores comuns

**D1 — Gradiente-de-conjunto-ativo.** U4, U11, L4 mudam **qual** constraint está
tight, não só o valor. Cumes foi de 24.397 breakpoints ativos para 1.
Nosso P-STAG tentou isso sem mudar a classe de movimento — e ficou sem direção.

**D2 — Separação exato/aproximado.** U8 e L4 usam aritmética **exata** nas
lacunas e float só no incremento. É o que permite τ→10⁻¹⁸. Violamos isso com
`np.correlate` int64 e o resultado mentiu por 0,62 (ver L150).

**D3 — Refino multiescala.** U6, U7, U9, U10: split/merge/upsample preservando
massa, otimizando só o grau de liberdade novo.

**D4 — Lei de conservação ⇒ water-filling.** Medida por nós:
`Σ_k O_k = N/2` exato. O ótimo não tem pico: **achata**. Medido: 33–38 % dos
lags dentro de 10⁻⁴–10⁻⁶ do máximo, em dois certificados independentes.

**D5 — Mudança de lado.** AlphaEvolve Problem 6.5: pediram upper bound e o
Station entregou **lower** de 0.37912 → 0.380552, fechando 82 % da janela.

**D6 — Verificador como fonte de sinal.** U11/U8: as lacunas por lag vêm do
verificador exato, e o otimizador recebe uma versão suave delas.

## 5. O que é nosso (sobrevive) e o que morre (prior art)

### Sobrevive — medido, sem equivalente encontrado no levantamento

**T1. O lift dobrando é ponto fixo EXATO.**
`w' = (w₁,w₁,w₂,w₂,…,w_N,w_N)` preserva o bound **exatamente**:
`0.380927030014` em `n = 51, 102, 204, 408, 816` — cinco níveis, `delta = 0.00e+00`.
Corolário: subir resolução não ganha nada por si. Explica por que Haugland fez
`0.3809` com **51** células e os recordes precisam de 9,6 milhões: **não é
resolução, é estrutura**. Isso contradiz a intuição corrente do campo (inclusive
o "the finer the step function, the tighter the bound" do README do Together AI).

**T2. Lei de conservação `Σ_{k=-(N-1)}^{N-1} O_k = N/2`** (exata, verificada em
N = 4, 8, 16, 51 e no certificado de Haugland) e a derivação de
`max_k O_k ≥ N/(4N−2) → 1/4` em uma linha — o limite trivial de Erdős, de graça.

**T3. Medição do conjunto ativo em dois certificados reais** (Haugland n=51 e
Lean n=9408), com a contagem **estável** de `D=10¹²` a `10¹⁵`, provando que não
é ruído de quantização.

### Morre — rebaixado por prior art, registrado para não repetir

**X1. Smooth-max LSE como "técnica exótica".** É o **U8 (BalAlperen)**, publicado,
com aritmética exata nos incrementos e τ→10⁻¹⁸. Nossa versão não moveu Haugland
elevado em 240 s e não implementava o D2. Não é contribuição.

**X2. Recozimento / minimax dirigido genérico.** Coberto por U2/U3/U4. E a
intuição "perseguir o lag ativo" mediu **pior** que aleatório (L147).

**X3. "Transferência escalonada + LSE" como híbrido novo.** É U6+U8 combinados.
Mediu ótimo local estrito (L160), não melhora.

## 6. Onde está o espaço real

Os recordes não vêm de otimizar melhor dentro de uma bacia — vêm de **mudar de
bacia**. Três fontes independentes dizem isso:

- Cumes (U11): o ganho vem de mudar o **conjunto ativo**, não os valores.
- RetroIndex: "both sit in tight local optima, so the next step is a new basin,
  not more polish" — trust-region LP e Augmented Lagrangian ganharam 2·10⁻⁹
  contra os 2,4·10⁻⁷ que um recorde exige.
- Nossa medição L160: **49.664 propostas de transferência, zero aceites**, e o
  menor aumento de máximo foi `+46.844.899` (unidades de T). O Haugland dobrado
  é ótimo local **certificado** da vizinhança escalonada.

Consequência para a arquitetura de três camadas: a **camada 3 (loop)** não deve
ser um otimizador — deve ser um **gerador de bacias**. População de *classe de
movimento*, não de parâmetros.

## 7. Anti-padrões aprendidos à força neste problema

1. Escolher formulação que **passa no controle** mas é degenerada por construção
   (a cíclica: `Σ A_k = n²/4` força `bound ≥ 1/2`).
2. `int64` com `D = 10¹²`: `10²⁴` estoura em silêncio. Usar `object`/Python int.
3. Reparo de soma de 1 em 1 quando o resíduo é ~D: trava parecendo otimização.
4. `M` emprestado na LSE: se o dict tem máximo maior, `exp` estoura.
5. Aceitar `i == j` num movimento de pares: no-op que parece platô.
6. Perseguir `argmax` quando 1/3 dos lags estão empatados.
7. Confiar em gradiente incremental sem controle contra recomputação completa.

## 8. Próximo experimento honesto (não executado)

O único caminho que as três fontes do §6 apontam: **gerador de bacias de
conjunto ativo**. Concretamente, para C₅:

- Estado: `w`, ativo `A = {k : T_k ≥ T_max − ε}` com `|A| ≈ 0.33·(2N−1)`.
- Movimento: escolher `k ∈ A`, perturbar `w` de forma que **`T_k` saia de `A`**
  (fica estritamente abaixo), re-resolver todo o resto por LSE exato, e aceitar
  se `max` caiu.
- Métrica única: `|A|` e `bound`. Baseline: Haugland dobrado (`0.380927030014`,
  `|A| = 72/203` em ε=10⁻⁶).
- Orçamento: 10 min por tentativa. Negativo = `|A|` não encolhe e `bound` não cai.

Isso é diferente de tudo que tentei nesta sessão: não move valores dentro do
ativo — **expulsa um lag do ativo**.
