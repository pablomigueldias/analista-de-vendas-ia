from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from openai import APIError
from openai.types.chat import ChatCompletionMessage

from analista.agente import (
    MAXIMO_DE_VOLTAS,
    MODELOS,
    RESPOSTA_BARRADA,
    SemResposta,
    perguntar,
)


def cliente_que_responde(*resultados):
    cliente = Mock()
    cliente.chat.completions.create.side_effect = resultados
    return cliente


def resposta(texto=None, ferramenta=None, argumentos="{}"):
    pedidos = None
    if ferramenta:
        funcao = {"name": ferramenta, "arguments": argumentos}
        pedidos = [{"id": "1", "type": "function", "function": funcao}]
    mensagem = ChatCompletionMessage(
        role="assistant", content=texto, tool_calls=pedidos
    )
    return SimpleNamespace(
        choices=[SimpleNamespace(message=mensagem)], model="modelo-de-teste:free"
    )


class Lotado(APIError):
    def __init__(self):
        Exception.__init__(self, "lotado")


def test_so_usa_modelos_gratuitos():
    for grupo in MODELOS:
        assert len(grupo) <= 3
        assert all(modelo.endswith(":free") for modelo in grupo)


def test_tenta_o_segundo_grupo_quando_o_primeiro_falha(banco_com_vendas):
    cliente = cliente_que_responde(Lotado(), resposta("oi"))
    assert perguntar(cliente, banco_com_vendas, "olá")["texto"] == "oi"
    segunda_chamada = cliente.chat.completions.create.call_args.kwargs
    assert segunda_chamada["model"] == MODELOS[1][0]


def test_avisa_quando_nenhum_modelo_responde(banco_com_vendas):
    with pytest.raises(SemResposta):
        perguntar(cliente_que_responde(Lotado(), Lotado()), banco_com_vendas, "olá")


def test_devolve_ao_modelo_o_numero_calculado(banco_com_vendas):
    cliente = cliente_que_responde(
        resposta(ferramenta="resumo", argumentos='{"estado": "RJ"}'),
        resposta("Foram R$ 700,00."),
    )
    final = perguntar(cliente, banco_com_vendas, "Quanto vendeu o RJ?")
    assert final["consultas"][0]["resultado"]["receita"] == 700
    ultima = cliente.chat.completions.create.call_args.kwargs["messages"][-1]
    assert ultima["role"] == "tool"
    assert '"receita": 700' in ultima["content"]


def test_para_quando_o_modelo_nao_conclui(banco_com_vendas):
    pedidos = [resposta(ferramenta="resumo")] * MAXIMO_DE_VOLTAS
    with pytest.raises(SemResposta):
        perguntar(cliente_que_responde(*pedidos), banco_com_vendas, "olá")


def test_pede_correcao_quando_o_numero_e_inventado(banco_com_vendas):
    cliente = cliente_que_responde(
        resposta("Foram R$ 999,00."),
        resposta(ferramenta="resumo"),
        resposta("Foram R$ 1.150,00."),
    )
    final = perguntar(cliente, banco_com_vendas, "Quanto vendeu?")
    assert final["texto"] == "Foram R$ 1.150,00."
    assert final["barrados"] == []


def test_barra_quando_insiste_no_numero_inventado(banco_com_vendas):
    cliente = cliente_que_responde(*[resposta("Foram R$ 999,00.")] * 2)
    final = perguntar(cliente, banco_com_vendas, "Quanto vendeu?")
    assert final["texto"] == RESPOSTA_BARRADA
    assert final["barrados"] == ["R$ 999,00"]


def test_lembra_da_conversa_e_dos_numeros_ja_consultados(banco_com_vendas):
    consulta = {
        "ferramenta": "resumo",
        "argumentos": "{}",
        "resultado": {"receita": 700},
    }
    antes = {"pergunta": "E o RJ?", "texto": "R$ 700,00.", "consultas": [consulta]}
    cliente = cliente_que_responde(resposta("Como eu disse, R$ 700,00."))
    final = perguntar(cliente, banco_com_vendas, "Repete?", [antes])
    assert final["barrados"] == []
    mensagens = cliente.chat.completions.create.call_args.kwargs["messages"]
    assert [m["content"] for m in mensagens[1:]] == ["E o RJ?", "R$ 700,00.", "Repete?"]
