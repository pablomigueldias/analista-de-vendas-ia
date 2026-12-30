import os
import sys

from dotenv import load_dotenv
from openai import APIError, AuthenticationError, OpenAI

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

INSTRUCOES = """
Você é um analista de vendas. Responda em português do Brasil, em poucas frases.
A base tem pedidos de lojas brasileiras na Olist, de janeiro de 2017 a agosto de 2018.
"""


class SemModelo(Exception):
    pass


def criar_cliente():
    load_dotenv()
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        timeout=60,
        max_retries=0,
    )


def chamar_modelo(cliente, mensagens):
    erro = "resposta vazia"
    for grupo in MODELOS:
        try:
            resposta = cliente.chat.completions.create(
                model=grupo[0],
                extra_body={"models": grupo},
                messages=mensagens,
            )
        except AuthenticationError:
            raise
        except APIError as falha:
            erro = falha
            continue
        if resposta.choices:
            return resposta
    raise SemModelo(f"Nenhum modelo gratuito respondeu agora. Último erro: {erro}")


def perguntar(cliente, pergunta):
    resposta = chamar_modelo(
        cliente,
        [
            {"role": "system", "content": INSTRUCOES},
            {"role": "user", "content": pergunta},
        ],
    )
    return {"texto": resposta.choices[0].message.content, "modelo": resposta.model}


if __name__ == "__main__":
    try:
        resposta = perguntar(criar_cliente(), " ".join(sys.argv[1:]))
    except SemModelo as aviso:
        sys.exit(str(aviso))
    print(resposta["texto"])
    print(f"\nModelo usado: {resposta['modelo']}")
