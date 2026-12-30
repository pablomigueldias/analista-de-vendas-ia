from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from openai import APIError

from analista.agente import MODELOS, SemModelo, perguntar


def cliente_que_responde(*resultados):
    cliente = Mock()
    cliente.chat.completions.create.side_effect = resultados
    return cliente


def resposta(texto):
    escolha = SimpleNamespace(message=SimpleNamespace(content=texto))
    return SimpleNamespace(choices=[escolha], model="modelo-de-teste:free")


class Lotado(APIError):
    def __init__(self):
        Exception.__init__(self, "lotado")


def test_so_usa_modelos_gratuitos():
    for grupo in MODELOS:
        assert len(grupo) <= 3
        assert all(modelo.endswith(":free") for modelo in grupo)


def test_tenta_o_segundo_grupo_quando_o_primeiro_falha():
    cliente = cliente_que_responde(Lotado(), resposta("oi"))
    assert perguntar(cliente, "olá") == {
        "texto": "oi",
        "modelo": "modelo-de-teste:free",
    }
    segunda_chamada = cliente.chat.completions.create.call_args.kwargs
    assert segunda_chamada["model"] == MODELOS[1][0]


def test_avisa_quando_nenhum_modelo_responde():
    with pytest.raises(SemModelo):
        perguntar(cliente_que_responde(Lotado(), Lotado()), "olá")
