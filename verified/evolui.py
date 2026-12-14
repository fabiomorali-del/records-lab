"""Camada 3 -- loop evolutivo com ilhas, sobre verificador barato e exato.

ARQUITETURA (a "correta de descoberta", reconstruida em escala pequena)
-----------------------------------------------------------------------
  Camada 1  Gerador    : propoe CONSTRUCOES (programas), nunca conclusoes.
  Camada 2  Verificador: decide CERTIFICADO / REFUTADO / INCONCLUSIVO.
                         Rejeita tudo que nao for certificado.
  Camada 3  Loop       : populacao de PROGRAMAS (nao de respostas), em ILHAS
                         (subpopulacoes isoladas com migracao periodica),
                         selecao pela avaliacao honesta do verificador.

POR QUE PROGRAMAS E NAO RESPOSTAS
---------------------------------
Uma resposta e' um ponto (ex: "o cap set tem 32 pontos"). Um programa e' um
MAPA da regiao inteira: roda em N=4,5,6,7,8 e da' uma sequencia. Selecionar
programas explora a ESTRUTURA da busca; selecionar respostas explora sorte.

POR QUE ILHAS
-------------
Ilhas preservam diversidade: um programa de ilha diferente pode ser pior hoje
e melhor amanha. Sem ilhas, a populacao converge para o primeiro local bom --
o modo de falha classico de busca evolutiva, e o motivo de Map-Elites/FunSearch
usarem ilhas.

O QUE E' ACEITO COMO RESULTADO
------------------------------
APENAS o que o verificador certificar. Nao ha' "quase", nao ha' "media das
execucoes", nao ha' "melhor de 3 tentativas". Um programa que acerta em 6 de 7
casos tem score 6/7 e NAO e' resultado -- e' candidato parcial.

PROBLEMA ALVO DESTE ARQUIVO
---------------------------
Achatar sequencias de erros: um programa e' uma funcao f(N) -> inteiro, e a
avaliacao e' honesta (roda em N fixado; verificador exato; sem acesso ao
gabarito). Como aqui o objetivo e' testar a MAQUINARIA, o "gabarito" e' um
oraculo determinado -- o ponto e' que o loop nao o ve.
"""

import json
import math
import random
import time
from dataclasses import dataclass, field

CERT = "CERTIFICADO"
REFUT = "REFUTADO"
INCONC = "INCONCLUSIVO"


# --------------------------------------------------------------------------
# Populacao de programas, em ilhas
# --------------------------------------------------------------------------

@dataclass
class Programa:
    """Um candidato e' CODIGO, nao uma resposta."""
    corpo: str                 # expressao Python: usa n, log, sqrt, ...
    ilha: int = 0
    score: float = 0.0
    detalhe: str = ""
    avaliacoes: int = 0
    nascimento: int = 0
    pai: str = ""

    def chave(self):
        return self.corpo


def ambiente_seguro(n):
    """Namespace restrito: so' matematica. O gerador nao toca no processo."""
    return {"__builtins__": {}},
    # ^ nota: o dict de namespaces e' (globals, locals); ver aval() abaixo


def aval(corpo, n):
    """Avalia o programa em n. Retorna (valor, erro)."""
    ns = {
        "__builtins__": {},
        "n": n,
        "log": math.log,
        "log2": math.log2,
        "sqrt": math.sqrt,
        "exp": math.exp,
        "pi": math.pi,
        "e": math.e,
        "floor": math.floor,
        "ceil": math.ceil,
    }
    try:
        v = eval(corpo, ns, {})  # noqa: S307 -- namespace restrito
        if not isinstance(v, (int, float)):
            return None, f"tipo nao numerico: {type(v).__name__}"
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return None, "nan/inf"
        return v, None
    except Exception as ex:  # noqa: BLE001
        return None, f"{type(ex).__name__}"


# --------------------------------------------------------------------------
# O loop com ilhas
# --------------------------------------------------------------------------

@dataclass
class Evoluidor:
    avaliador: object                  # callable(corpo) -> (score, detalhe)
    sementes: list = field(default_factory=list)
    n_ilhas: int = 4
    tam_ilha: int = 8
    geracoes: int = 8
    migracao_cada: int = 3
    seed: int = 2026
    historico: list = field(default_factory=list)

    def __post_init__(self):
        self.rng = random.Random(self.seed)
        self.ilhas = []
        for i in range(self.n_ilhas):
            pop = [Programa(corpo=c, ilha=i) for c in self.sementes]
            while len(pop) < self.tam_ilha:
                pop.append(Programa(corpo=self.rng.choice(self.sementes),
                                    ilha=i))
            self.ilhas.append(pop)
        self.avaliadas = 0

    # -- mutacao: opera no TEXTO do programa -------------------------------
    def muta(self, corpo):
        ops = ["perturba_coef", "troca_forma", "aninha_log", "soma_ruido"]
        op = self.rng.choice(ops)
        if op == "perturba_coef":
            import re
            def rep(m):
                x = float(m.group(0))
                return f"{x * self.rng.choice([0.98, 1.02, 0.95, 1.05, 1.1, 0.9]):.6g}"
            novo = re.sub(r"\d+\.\d+", rep, corpo)
            return novo if novo != corpo else corpo + "*1.001"
        if op == "troca_forma":
            alt = self.rng.choice(self.sementes)
            return alt
        if op == "aninha_log":
            return f"({corpo}) * (1 + {self.rng.uniform(-2, 2):.4f}/log(max(n,3)))"
        return f"({corpo}) + {self.rng.uniform(-1, 1):.4f}"

    def avalia(self, p):
        s, d = self.avaliador(p.corpo)
        p.score, p.detalhe = s, d
        p.avaliacoes += 1
        self.avaliadas += 1
        return p

    def roda(self):
        for g in range(self.geracoes):
            for i, ilha in enumerate(self.ilhas):
                ilha = [self.avalia(p) for p in ilha]
                ilha.sort(key=lambda p: -p.score)
                elite = ilha[: max(2, self.tam_ilha // 4)]
                filhos = []
                while len(ilha) + len(filhos) < self.tam_ilha:
                    pai = self.rng.choice(elite)
                    f = Programa(corpo=self.muta(pai.corpo), ilha=i,
                                 nascimento=g, pai=pai.corpo)
                    filhos.append(self.avalia(f))
                self.ilhas[i] = (ilha + filhos)[: self.tam_ilha]
            # migracao: melhor de cada ilha visita a proxima
            if (g + 1) % self.migracao_cada == 0 and self.n_ilhas > 1:
                melhores = [max(il, key=lambda p: p.score) for il in self.ilhas]
                for i, ilha in enumerate(self.ilhas):
                    doador = melhores[(i + 1) % self.n_ilhas]
                    pior = min(ilha, key=lambda p: p.score)
                    ilha[ilha.index(pior)] = Programa(
                        corpo=doador.corpo, ilha=i, score=doador.score,
                        detalhe=doador.detalhe, nascimento=g,
                        pai=f"migrou de ilha {(i+1) % self.n_ilhas}")
            melhor = self.melhor_global()
            self.historico.append({
                "geracao": g,
                "melhor_score": melhor.score,
                "melhor_corpo": melhor.corpo,
                "ilhas": [[p.score for p in il] for il in self.ilhas],
            })
            print(f"  gen {g}: melhor={melhor.score:.4f}  "
                  f"corpo={melhor.corpo[:62]}")
        return self.melhor_global()

    def melhor_global(self):
        return max((p for il in self.ilhas for p in il),
                   key=lambda p: p.score)

    def diversidade(self):
        """Quantos corpos distintos sobrevivem -- saude da populacao."""
        corpos = set()
        for il in self.ilhas:
            for p in il:
                corpos.add(p.corpo)
        return len(corpos)


# --------------------------------------------------------------------------
# Problema alvo (teste da maquinaria): f(N) = numero de coprimos de N
# --------------------------------------------------------------------------
# Escolhido porque: espaco de construcoes e' grande (qualquer expressao
# aritmetica), verificacao e' EXATA e barata (calcular phi e comparar),
# e o loop nao ve a formula verdadeira -- so' ve' acerto.

def alvo_phi(corpo):
    """Score = fracao de N (2..60) em que o programa acerta phi(N) exato.

    Verificacao EXATA: inteiro comparado com inteiro. Sem tolerancia.
    Score 1.0 e' certificavel; qualquer coisa menor e' candidato parcial.
    """
    acertos = 0
    total = 0
    falhas = []
    for n in range(2, 61):
        v, err = aval(corpo, n)
        total += 1
        if err is not None:
            falhas.append((n, err))
            continue
        if isinstance(v, float):
            if abs(v - round(v)) > 1e-9:
                falhas.append((n, "nao inteiro"))
                continue
            v = int(round(v))
        if v == PHI[n]:
            acertos += 1
        elif len(falhas) < 3:
            falhas.append((n, f"{v} != {PHI[n]}"))
    return acertos / total, f"{acertos}/{total} exatos"


def _phi(n):
    r, x = n, n
    p = 2
    while p * p <= x:
        if x % p == 0:
            while x % p == 0:
                x //= p
            r -= r // p
        p += 1
    if x > 1:
        r -= r // x
    return r


PHI = {n: _phi(n) for n in range(2, 61)}


def main():
    print("=" * 78)
    print("CAMADA 3 -- loop evolutivo com ilhas (populacao de PROGRAMAS)")
    print("=" * 78)
    print("  Alvo: f(N) = phi(N) exato para N de 2 a 60.")
    print("  Verificacao: inteiro == inteiro, sem tolerancia.")
    print("  O loop NAO ve a formula verdadeira -- so' ve' acerto.\n")

    sementes = [
        "n", "n-1", "n/2", "n*0.5", "n-2", "2*n", "n/3",
        "n*(1-1/2)", "n*0.618", "sqrt(n)", "log(n)", "n-1/1",
    ]
    ev = Evoluidor(avaliador=alvo_phi, sementes=sementes,
                   n_ilhas=4, tam_ilha=8, geracoes=8, seed=7)
    melhor = ev.roda()

    print()
    print("=" * 78)
    print("RESULTADO")
    print("=" * 78)
    print(f"  melhor corpo : {melhor.corpo}")
    print(f"  score        : {melhor.score:.4f}  ({melhor.detalhe})")
    print(f"  avaliacoes   : {ev.avaliadas}")
    print(f"  diversidade  : {ev.diversidade()} corpos distintos sobrevivem")

    if melhor.score == 1.0:
        print("\n  *** CERTIFICADO: acerta phi(N) em TODOS os N testados.")
        print("      Verificacao exata; o loop nao viu a formula.")
    else:
        print(f"\n  NAO certificado: {melhor.score:.2%} de acerto.")
        print("  Registrado como candidato parcial -- NAO e' resultado.")
        print("  (Este e' o comportamento correto da maquinaria: rejeitar.)")

    # diversidade e' o que as ilhas preservam
    print()
    print("  diversidade por geracao (corpos distintos):")
    for h in ev.historico:
        print(f"    gen {h['geracao']}: melhor={h['melhor_score']:.4f}")

    import os
    os.makedirs("results", exist_ok=True)
    json.dump({
        "experimento": "camada3_ilhas",
        "alvo": "phi(N) exato, N=2..60",
        "verificacao": "inteiro == inteiro, sem tolerancia",
        "melhor_corpo": melhor.corpo,
        "melhor_score": melhor.score,
        "certificado": melhor.score == 1.0,
        "avaliacoes": ev.avaliadas,
        "diversidade_final": ev.diversidade(),
        "historico": ev.historico,
    }, open("results/camada3_ilhas.json", "w"), indent=2)
    print("\n  gravado: results/camada3_ilhas.json")


if __name__ == "__main__":
    main()
