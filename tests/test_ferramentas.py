import json

import pytest

from analista.ferramentas import descrever, executar


def test_executa_a_funcao_com_os_filtros(banco_com_vendas):
    argumentos = '{"inicio": "2018-03-01", "fim": "2018-03-31", "estado": "SP"}'
    assert executar(banco_com_vendas, "resumo", argumentos)["receita"] == 450


def test_parametro_vazio_vale_como_sem_filtro(banco_com_vendas):
    resultado = executar(
        banco_com_vendas, "resumo", '{"estado": "", "categoria": null}'
    )
    assert resultado["receita"] == 1150


@pytest.mark.parametrize(
    ("nome", "argumentos"),
    [
        ("apagar_tudo", "{}"),
        ("resumo", "isto não é json"),
        ("resumo", "[]"),
        ("resumo", '{"cidade": "Recife"}'),
        ("resumo", '{"estado": "XX"}'),
        ("resumo", '{"inicio": "31/03/2018"}'),
        ("resumo", '{"inicio": "2016-01-01"}'),
        ("resumo", '{"inicio": "2018-03-31", "fim": "2018-03-01"}'),
        ("resumo", '{"limite": 3}'),
        ("ranking", '{"por": "cidade"}'),
        ("comparar_periodos", "{}"),
        (
            "comparar_periodos",
            '{"inicio": "2018-03-01", "inicio_anterior": "2016-01-01"}',
        ),
        ("resumo", '{"inicio_anterior": "2017-01-01"}'),
        ("ranking", '{"limite": "muitos"}'),
    ],
)
def test_pedido_errado_volta_como_erro_sem_quebrar(banco_com_vendas, nome, argumentos):
    assert "erro" in executar(banco_com_vendas, nome, argumentos)


def test_descricao_lista_as_opcoes_reais(banco_com_vendas):
    ferramentas = descrever(banco_com_vendas)
    json.dumps(ferramentas)
    parametros = ferramentas[0]["function"]["parameters"]["properties"]
    assert parametros["estado"]["enum"] == ["RJ", "SP"]


def test_comparar_usa_o_periodo_logo_antes_quando_nao_informado(banco_com_vendas):
    argumentos = '{"inicio": "2018-04-01", "fim": "2018-04-30"}'
    receita = executar(banco_com_vendas, "comparar_periodos", argumentos)["receita"]
    assert (receita["anterior"], receita["atual"]) == (300, 700)
