"""Decisão dos próximos passos via Laya (vega/0.8B, CPU, local).

Estado real que serve de contexto:
  - pipeline de recordes validado: controle r45n24 -> cost 0, verificado, 11 s
  - SAT exato validado nos dois sentidos (SAT em K5/K24, UNSAT em K6)
  - r46 (n=36,r=4,b=6): busca local custo 82, INVALIDO, 601 s
  - cap n=6 -> 80 (conhecido 112); n=7 -> 146 (recorde 236)
  - K25 UNSAT rodando ~20 min sem resposta
  - nenhum recorde obtido
"""
import json
import laya

STATE = """
Contexto medido hoje num laboratorio de recordes matematicos:
- O pipeline de verificacao funciona: o controle com R(4,5)=25 provado deu cost 0,
  122 arestas, verificado em 11 segundos. O buscador acha coloracao quando ela existe.
- O encoding SAT exato (CaDiCaL) foi validado nos dois sentidos: SAT em K5 e K24,
  UNSAT em K6. Ele distingue "nao achei" de "nao existe".
- O alvo principal r46 (K36 sem K4 vermelho e sem K6 azul) falhou: custo 82, invalido,
  601 segundos de busca local. Sem recorde.
- Cap sets: n=6 deu 80 pontos contra 112 conhecidos; n=7 deu 146 contra recorde 236.
  Ambos sub-otimos, nenhum recorde.
- Um solver UNSAT para K25 esta rodando ha 20 minutos sem resposta.
- Nenhum recorde foi obtido. Zero.
- Existe uma regra permanente: todo aprendizado validado e ferramenta que funciona
  devem ser publicados no GitHub do usuario.
"""

QUESTIONS = {
    "proximo_passo": {
        "type": "choice",
        "instructions": "Qual deve ser o proximo passo do projeto de recordes matematicos?",
        "criteria": {
            "publicar": "publicar no GitHub o pipeline validado, os controles e a analise honesta dos resultados negativos, encerrando a rodada",
            "sat_r46": "insistir no alvo r46 com o solver SAT exato, aceitando que pode rodar horas sem resposta garantida",
            "cap_exato": "atacar cap sets com solver exato de programacao inteira para tentar bater o recorde de n=7",
            "abandonar": "abandonar a cacada a recordes e mudar de assunto",
        },
    },
    "k25_continuar": {
        "type": "noul",
        "instructions": "Vale a pena manter a instancia UNSAT de K25 rodando ate o fim?",
    },
    "risco": {
        "type": "score",
        "instructions": "Quao arriscado e o proximo passo em termos de gastar tempo sem entregar resultado?",
        "criteria": ["risco muito baixo, entrega garantida", "risco moderado",
                     "risco alto, pode nao entregar nada"],
    },
}


def main():
    agent = laya.Agent()
    out = agent.predict(STATE, QUESTIONS)
    answers = out.get("answers", {})
    for qid in QUESTIONS:
        a = answers.get(qid, {})
        print(f"\n[{qid}]  route={a.get('route')}  abstain={a.get('abstain')}")
        if a.get("value") is not None:
            print(f"  valor: {a.get('value')}")
        probs = a.get("probabilities") or {}
        for k, v in sorted(probs.items(), key=lambda kv: -kv[1]):
            print(f"    {k:<12} {v:.4f}")
        if a.get("prediction_set"):
            print(f"  conjunto de predicao: {a.get('prediction_set')}")
    print("\n--- bruto ---")
    print(json.dumps(out, ensure_ascii=False, default=str)[:2500])


if __name__ == "__main__":
    main()
