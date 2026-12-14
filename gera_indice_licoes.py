"""Gera docs/INDICE.md: indice navegavel de docs/LICOES.md por numero de linha.

Por que existe (ver L80/L83):
`docs/LICOES.md` cresceu por sessoes paralelas e acumulou TRES series de
numeracao sobrepostas. O numero da licao deixou de ser identidade unica --
L116 aparece 3 vezes, L117..L123 duas cada. Renumerar quebraria toda
referencia externa (docs/PRODUTO-ALGEBRICO.md, notas do vault, mensagens),
entao o numero fica e o indice resolve o problema de navegacao.

Uso:
    .venv/bin/python gera_indice_licoes.py
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).parent
FONTE = RAIZ / "docs" / "LICOES.md"
SAIDA = RAIZ / "docs" / "INDICE.md"


def main():
    if not FONTE.exists():
        raise SystemExit(f"nao achei {FONTE}")
    linhas = FONTE.read_text().splitlines()

    regs = []
    for i, ln in enumerate(linhas, start=1):
        m = re.match(r"^## L(\d+b?)\.\s*(.*)$", ln)
        if m:
            regs.append((i, "L" + m.group(1), m.group(2).strip()))

    cont = Counter(num for _, num, _ in regs)
    dups = {k: v for k, v in cont.items() if v > 1}

    # serie -> faixa, para agrupar
    def chave(num):
        return int(re.sub(r"\D", "", num))

    saida = []
    saida.append("# Indice de docs/LICOES.md\n")
    saida.append("Gerado por `gera_indice_licoes.py`. **Nao editar a mao.**\n")
    saida.append(f"\n{len(regs)} licoes, {len(cont)} numeros distintos, "
                 f"{len(dups)} numeros reutilizados.\n")
    saida.append("\n## Aviso de numeracao\n")
    saida.append(
        "O arquivo acumulou mais de uma serie de numeracao ao longo de sessoes\n"
        "paralelas. Isso significa que **o numero nao identifica a licao**:\n"
        "cite por numero **e** titulo, ou pela linha. Ver L80 e L83.\n")
    if dups:
        saida.append("\nNumeros reutilizados: "
                     + ", ".join(f"{k}(x{v})" for k, v in sorted(dups.items(),
                                                                 key=lambda x: chave(x[0])))
                     + "\n")

    saida.append("\n## Indice por linha\n")
    saida.append("| linha | id | titulo |\n|---:|---|---|\n")
    for ln, num, tit in regs:
        tit = tit.replace("|", "\\|")
        marca = " *(duplicado)*" if cont[num] > 1 else ""
        saida.append(f"| {ln} | {num}{marca} | {tit} |\n")

    # agrupamento por dezena, para achar rapido
    por_faixa = defaultdict(list)
    for ln, num, tit in regs:
        por_faixa[chave(num) // 10 * 10].append((ln, num, tit))
    saida.append("\n## Contagem por faixa\n")
    saida.append("| faixa | licoes |\n|---|---|\n")
    for faixa in sorted(por_faixa):
        saida.append(f"| L{faixa}-L{faixa+9} | {len(por_faixa[faixa])} |\n")

    SAIDA.write_text("".join(saida))
    print(f"escrito {SAIDA} com {len(regs)} licoes")
    print(f"numeros reutilizados: {len(dups)}")
    for k, v in sorted(dups.items(), key=lambda x: chave(x[0])):
        print(f"  {k}: {v}x")


if __name__ == "__main__":
    main()
