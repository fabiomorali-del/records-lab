"""Runner das tres camadas -- a arquitetura completa, em escala pequena.

    Camada 1  Gerador    : propoe construcoes (aqui: sementes estruturais;
                           no desenho completo, o LLM proporia as FORMAS)
    Camada 2  Verificador: decide CERTIFICADO/REFUTADO/INCONCLUSIVO com
                           aritmetica exata. Rejeita tudo que nao certifica.
    Camada 3  Loop       : populacao de PROGRAMAS em ILHAS, selecao pelo
                           score honesto do verificador.

INVARIANTE DO SISTEMA (o que o torna confiavel)
-----------------------------------------------
Nenhum resultado entra no ledger sem passar pelo verificador INDEPENDENTE,
que nao importa o codigo do buscador. Um bug na busca nao sobrevive como
"descoberta". Este e' o mesmo contrato do verifiers.py existente.

O QUE ESTE RUNNER RODA
----------------------
  [1] verificadores: self-test exato (sympy, Lean, dual)
  [2] certificado dual: bounds + comparacao com otimo LP
  [3] loop com ilhas: converge ao otimo do LP dual?
  [4] ledger: grava so' o que foi certificado

Como usar:
    .venv/bin/python verified/runner.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CERT = "CERTIFICADO"


def secao(n, titulo):
    print()
    print("=" * 82)
    print(f"[{n}] {titulo}")
    print("=" * 82)


def main():
    t0 = time.time()
    ledger = []

    secao(1, "Camada 2 -- self-test dos verificadores")
    import certifiers as C
    ok = 0
    tot = 0
    for nome, st_esp in [
        (("sqrt(2)", "Rational(7,5)"), C.CERT),
        (("sqrt(2)", "Rational(3,2)"), C.REFUT),
        (("pi", "Rational(314,100)"), C.CERT),
    ]:
        st, _ = C.verifica_maior_q(*nome)
        tot += 1
        if st == st_esp:
            ok += 1
        print(f"  {nome[0]} vs {nome[1]:20s} {st:12s}"
              f" {'OK' if st == st_esp else 'FALHOU'}")
    print(f"  exato: {ok}/{tot}")
    ledger.append({"passo": "selftest_exato", "ok": ok == tot})

    secao(2, "Certificado dual -- bounds exatos")
    import certificado_dual as CD
    import random
    rng = random.Random(2026)
    best = {}
    for nome, (arestas, n, vc) in CD.GRAFOS.items():
        b = 0.0
        for rotulo, y in CD.sementes_duais(arestas, n, rng):
            st, bound, det = CD.verifica_dual(arestas, y)
            if st == C.CERT:
                b = max(b, float(bound))
        best[nome] = (b, vc)
        marca = "EXATO" if abs(b - vc) < 1e-12 else f"gap {vc-b:.3f}"
        print(f"  {nome:10s} bound={b:.4f}  VC={vc}  {marca}")
    ledger.append({"passo": "certificado_dual", "bounds": {
        k: {"bound": v[0], "vc": v[1], "exato": abs(v[0]-v[1]) < 1e-12}
        for k, v in best.items()}})

    secao(3, "Loop com ilhas sobre o dual -- atinge o otimo do LP?")
    import loop_dual as LD
    linhas = []
    for nome, (arestas, n, vc) in CD.GRAFOS.items():
        r = LD.roda_grafo(nome, arestas, n, vc)
        linhas.append(r)
        print(f"  {nome:10s} loop={r['bound']:.4f}  "
              f"status={r['status']}  {'EXATO' if r['exato'] else 'gap'}")
    ledger.append({"passo": "loop_ilhas", "resultados": linhas})

    secao(4, "Ledger")
    os.makedirs("results", exist_ok=True)
    arq = "results/ledger_arquitetura.json"
    json.dump({"quando": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "duracao_s": round(time.time() - t0, 2),
               "ledger": ledger},
              open(arq, "w"), indent=2, ensure_ascii=False)
    print(f"  gravado: {arq}")
    print(f"  duracao: {time.time()-t0:.1f}s")
    print()
    print("  REGRA DO LEDGER: so' entra o que o verificador certificou.")
    print("  INCONCLUSIVO nao entra. Media de execucoes nao entra.")
    print("  Melhor-de-3 nao entra. Um programa que acerta 6/7 e' candidato")
    print("  parcial e fica FORA -- registrado, marcado como nao-resultado.")


if __name__ == "__main__":
    main()
