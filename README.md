# records-lab

Um laboratório para caçar recordes matemáticos verificáveis — com um princípio
único que organiza tudo: **nada é resultado até um verificador independente
concordar.**

Nenhum número neste repositório é estimativa. Todos saíram de execução
registrada em `results/ledger.jsonl` ou `results/sat.jsonl`, e todo candidato
passa por `verifiers.py`, que não compartilha uma linha de código com o
buscador que o gerou.

## Por que isso existe

A diferença entre "não achei" e "não existe" é a coisa mais importante em
matemática computacional, e é a que mais se perde quando alguém usa só busca
heurística. Um annealer que roda a noite inteira e não acha nada não provou
nada. Um solver que devolve UNSAT provou algo.

Este laboratório tem os dois, e mantém os dois separados.

## O que está medido (2026-12-12)

| alvo | resultado | veredito |
|---|---|---|
| `r45n24` controle | cost=0, 122 arestas, 11 s | **verificado** — R(4,5)=25 é teorema, K₂₄ tem coloração válida |
| `r46` (K₃₆, r=4,b=6) | cost=82, 268 arestas, 601 s | **inválido** — busca local não fecha |
| `cap` n=5 | 45 pontos | **ótimo provado** (greedy puro parava em 39) |
| `cap` n=6 | 80 pontos | sub-ótimo (conhecido: 112) |
| `cap` n=7 | 146 pontos | sub-ótimo (recorde: 236) |

**Nenhum recorde foi obtido.** Zero.

## O controle que dá sentido ao resto

R(4,5) = 25 é teorema provado desde 1995 (McKay & Radziszowski). Logo uma
coloração válida de K₂₄ *existe*. Se o buscador não a achasse, nenhum número
dele sobre o r46 valeria nada.

Ele acha — em 11 segundos, com 36 workers. Então o fracasso do r46 é
propriedade do método (min-conflicts em instância esparsa e grande), não bug.
Isso não é evidência sobre R(4,6); é evidência sobre o buscador.

## SAT exato: o instrumento que separa as duas coisas

`sat/ramsey_sat.py` codifica "existe coloração de K_n sem K_r vermelho e sem
K_b azul" em CNF e consulta o CaDiCaL. Duas saídas, ambas publicáveis:

- **SAT** → testemunha concreta, reverificada por `verifiers.verify_ramsey`
- **UNSAT** → prova de inexistência, ou seja R(r,b) ≤ n

Validado nos dois sentidos:

```
n=5,  r=3,b=3: SAT    0,0 s    verificado
n=6,  r=3,b=3: UNSAT  0,0 s    => R(3,3) <= 6
n=24, r=4,b=5: SAT  250,1 s    verificado
```

## Verificador independente

`verifiers.py` reimplementa a checagem do zero: DFS de clique com bitmask,
sem importar nada do buscador. Se o buscador tem bug, o verificador ainda
diz não. Foi assim que um resultado de "729 pontos em F₃⁶" (o espaço inteiro,
geometricamente impossível) morreu antes de virar notícia.

```
python3 verifiers.py     # self-test, 5 casos
```

## Uso

```bash
python3 verifiers.py                      # self-test do verificador
python3 run.py list                       # alvos e limites conhecidos
python3 run.py run r45n24 300 36          # controle: deve fechar
python3 run.py run r46 600 36             # alvo aberto: provavelmente não fecha

python3 -m venv .venv
.venv/bin/pip install python-sat
.venv/bin/python sat/ramsey_sat.py 24 4 5 # SAT exato
```

## Estrutura

```
verifiers.py           verificador independente + self-test
run.py                 alvos, ledger, orquestração de workers
search/ramsey.py       busca local min-conflicts com contagem incremental
search/capset.py       busca local para cap sets em F_3^n
sat/ramsey_sat.py      encoding CNF exato + CaDiCaL
results/ledger.jsonl   toda execução de busca, append-only
results/sat.jsonl      toda execução SAT, append-only
docs/ANALISE-FECHAMENTO.md  análise completa da rodada
```

## A lição

Teto empírico não é teto do universo — mas só quando você consegue provar qual
dos dois está olhando. Em n=5 o teto era do método: 39 → 45, e 45 era o máximo.
Em n=6 e n=7, com o mesmo código, o teto não era do método e não cedeu.

O padrão que quebra teto é sempre o mesmo: gerador amplo, verificador
independente e exato, compute massivo. Sem o verificador, você não tem
recorde — tem um número bonito.

## Cap sets: quatro mecanismos medidos, nenhum chega ao otimo (2026-12-14)

Verificacao barata (O(|S|^3), `verifiers.verify_cap`, independente) e espaco
enorme -- o perfil que deveria favorecer busca. Resultado medido:

| mecanismo | n=5 (otimo 45) | n=6 (otimo 112) |
|---|---|---|
| greedy aleatorio (`capset.py`) | 39 | — |
| evolucao de funcao de prioridade (`capset_evol.py`) | 40 (platô, 3307 ger.) | — |
| recozimento, score continuo (`capset_anneal.py`) | **45** | 84 |
| recozimento + origem fixa (`capset_canon.py`) | 41 | — |
| LNS ruin & recreate (`probe_lns.py`) | 40-45 | 78-81 |
| lifting de cap n-1 + recozimento (`capset_lift.py`) | — | 84 |

Nenhum recorde. Nenhuma alegacao sem certificado: todo conjunto e' re-verificado
do zero pelo verificador independente.

O achado que vale: **quatro intervencoes estruturais diferentes convergem a
83-84 em n=6** (LNS, quociente de translacao, lifting embed/rampa/aleatorio,
recozimento puro). Quando N mecanismos independentes saturam no mesmo valor, o
teto e' do espaco de representacao, nao do mecanismo de busca. O otimo 112 exige
construcao algebrica (produto de caps), que e' o que FunSearch evoluiu.

Detalhe em `docs/LICOES.md` L116, L116b, L117.
