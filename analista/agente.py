import json
import os
import sys

from dotenv import load_dotenv
from openai import APIError, AuthenticationError, OpenAI

from analista.conferencia import numeros_sem_fonte, pedir_correcao
from analista.ferramentas import descrever, executar
from analista.metricas import conectar

# O OpenRouter aceita até 3 modelos por chamada e usa o primeiro que estiver livre.
MODELOS = [
    [
        "z-ai/glm-5.3:free",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "google/gemma-4-31b-it:free",
    ],
    [
        "nvidia/nemotron-3.5-lightning:free",
        "google/gemma-4-26b-a4b-it:free",
        "prime-intellect/intellect-4:free",
    ],
]

MAXIMO_DE_VOLTAS = 5
TROCAS_LEMBRADAS = 5
RESPOSTA_BARRADA = (
    "Não consegui confirmar nos dados todos os números desta resposta, então não vou "
    "mostrá-la. Tente perguntar de outro jeito."
)

INSTRUCOES = """
Você é um analista de vendas. Responda em português do Brasil, em poucas frases.
A base tem pedidos de lojas brasileiras na Olist, de janeiro de 2017 a agosto de 2018.
Consulte as ferramentas antes de citar qualquer número e use só os números que elas
devolverem, sem estimar nem completar.
Receita é a soma dos preços dos produtos, sem frete, sem pedidos cancelados.
Se as ferramentas não respondem à pergunta, diga que a base não tem essa informação.
Não faça contas: para crescimento ou diferença, use comparar_periodos.
Nota menor junto com atraso é uma relação, não prova de causa.
Escreva valores no formato brasileiro, como R$ 1.234,56.
"""


class SemResposta(Exception):
    pass


class NaoConcluiu(SemResposta):
    pass


def criar_cliente():
    load_dotenv()
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        timeout=60,
        max_retries=0,
    )


def chamar_modelo(cliente, mensagens, ferramentas):
    erro = "resposta vazia"
    for grupo in MODELOS:
        try:
            resposta = cliente.chat.completions.create(
                model=grupo[0],
                extra_body={"models": grupo},
                messages=mensagens,
                tools=ferramentas,
            )
        except AuthenticationError:
            raise
        except APIError as falha:
            erro = falha
            continue
        if resposta.choices:
            return resposta
    raise SemResposta(f"Nenhum modelo gratuito respondeu agora. Último erro: {erro}")


def perguntar(cliente, banco, pergunta, conversa=()):
    ferramentas = descrever(banco)
    lembradas = conversa[-TROCAS_LEMBRADAS:]
    mensagens = [{"role": "system", "content": INSTRUCOES}]
    for troca in lembradas:
        mensagens.append({"role": "user", "content": troca["pergunta"]})
        mensagens.append({"role": "assistant", "content": troca["texto"]})
    mensagens.append({"role": "user", "content": pergunta})
    consultas_antigas = [c for troca in lembradas for c in troca["consultas"]]
    consultas = []
    corrigiu = False
    for _ in range(MAXIMO_DE_VOLTAS):
        resposta = chamar_modelo(cliente, mensagens, ferramentas)
        mensagem = resposta.choices[0].message
        if not mensagem.tool_calls and not mensagem.content:
            continue
        if not mensagem.tool_calls:
            texto = mensagem.content
            suspeitos = numeros_sem_fonte(
                texto, consultas_antigas + consultas, pergunta
            )
            if suspeitos and not corrigiu:
                corrigiu = True
                mensagens.append({"role": "assistant", "content": texto})
                mensagens.append({"role": "user", "content": pedir_correcao(suspeitos)})
                continue
            return {
                "texto": RESPOSTA_BARRADA if suspeitos else texto,
                "modelo": resposta.model,
                "consultas": consultas,
                "barrados": suspeitos,
            }
        mensagens.append(mensagem.model_dump(exclude_none=True))
        for pedido in mensagem.tool_calls:
            nome, argumentos = pedido.function.name, pedido.function.arguments
            resultado = executar(banco, nome, argumentos)
            consultas.append(
                {"ferramenta": nome, "argumentos": argumentos, "resultado": resultado}
            )
            mensagens.append(
                {
                    "role": "tool",
                    "tool_call_id": pedido.id,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
            )
    raise NaoConcluiu(f"O modelo não concluiu em {MAXIMO_DE_VOLTAS} voltas.")


if __name__ == "__main__":
    try:
        resposta = perguntar(criar_cliente(), conectar(), " ".join(sys.argv[1:]))
    except SemResposta as aviso:
        sys.exit(str(aviso))
    print(resposta["texto"])
    print(f"\nModelo usado: {resposta['modelo']}")
    for consulta in resposta["consultas"]:
        print(f"Consulta: {consulta['ferramenta']} {consulta['argumentos']}")
