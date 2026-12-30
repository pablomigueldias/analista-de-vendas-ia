from datetime import date

import pytest

from analista.metricas import (
    comparar_periodos,
    entregas,
    opcoes,
    periodo_anterior,
    ranking,
    resumo,
    resumo_por_mes,
    variacao,
)


def test_pedido_com_varios_itens_conta_uma_vez(banco_com_vendas):
    assert resumo(banco_com_vendas, estado="SP") == {
        "receita": 450,
        "pedidos": 2,
        "clientes": 1,
        "ticket_medio": 225,
    }


def test_periodo_inclui_o_ultimo_dia_inteiro(banco_com_vendas):
    marco = resumo(banco_com_vendas, inicio="2018-03-01", fim="2018-03-31")
    assert marco["receita"] == 450


def test_filtros_se_somam(banco_com_vendas):
    assert resumo(banco_com_vendas, categoria="moveis", estado="SP")["receita"] == 350


def test_sem_filtro_soma_tudo(banco_com_vendas):
    assert resumo(banco_com_vendas)["receita"] == 1150


def test_sem_vendas_devolve_zero(banco):
    assert resumo(banco) == {
        "receita": 0,
        "pedidos": 0,
        "clientes": 0,
        "ticket_medio": 0,
    }


def test_resumo_por_mes_em_ordem(banco_com_vendas):
    marco, abril = resumo_por_mes(banco_com_vendas)
    assert marco == {
        "mes": "2018-03",
        "receita": 450,
        "pedidos": 2,
        "clientes": 1,
        "ticket_medio": 225,
    }
    assert abril["mes"] == "2018-04"


def test_periodo_anterior_tem_o_mesmo_tamanho_e_nao_se_sobrepoe():
    assert periodo_anterior(date(2018, 3, 1), date(2018, 3, 31)) == (
        date(2018, 1, 29),
        date(2018, 2, 28),
    )
    um_dia = date(2018, 3, 1)
    assert periodo_anterior(um_dia, um_dia) == (date(2018, 2, 28), date(2018, 2, 28))


def test_variacao():
    assert variacao(150, 100) == 0.5
    assert variacao(50, 100) == -0.5
    assert variacao(100, 0) is None


def test_ranking_do_maior_para_o_menor(banco_com_vendas):
    assert ranking(banco_com_vendas) == [
        {"categoria": "moveis", "receita": 1050},
        {"categoria": "beleza", "receita": 100},
    ]


def test_ranking_respeita_limite_e_filtro(banco_com_vendas):
    primeiro = ranking(banco_com_vendas, por="estado", limite=1, categoria="beleza")
    assert primeiro == [{"estado": "SP", "receita": 100}]


def test_ranking_recusa_coluna_desconhecida(banco_com_vendas):
    with pytest.raises(ValueError):
        ranking(banco_com_vendas, por="cidade")


def test_opcoes_sem_repetir_e_em_ordem(banco_com_vendas):
    assert opcoes(banco_com_vendas, "estado") == ["RJ", "SP"]
    assert opcoes(banco_com_vendas, "categoria") == ["beleza", "moveis"]


def test_compara_dois_periodos(banco_com_vendas):
    marco = (date(2018, 3, 1), date(2018, 3, 31))
    abril = (date(2018, 4, 1), date(2018, 4, 30))
    assert comparar_periodos(banco_com_vendas, *abril, *marco)["receita"] == {
        "anterior": 450,
        "atual": 700,
        "diferenca": 250,
        "variacao_percentual": 55.6,
    }


def test_comparar_com_periodo_vazio_nao_inventa_porcentagem(banco_com_vendas):
    fevereiro = (date(2018, 2, 1), date(2018, 2, 28))
    marco = (date(2018, 3, 1), date(2018, 3, 31))
    receita = comparar_periodos(banco_com_vendas, *marco, *fevereiro)["receita"]
    assert receita["anterior"] == 0
    assert receita["variacao_percentual"] is None


def test_entregas_conta_cada_pedido_uma_vez(banco_com_vendas):
    assert entregas(banco_com_vendas) == {
        "pedidos_entregues": 2,
        "pedidos_atrasados": 1,
        "percentual_atrasado": 50,
        "nota_media_no_prazo": 5,
        "nota_media_com_atraso": 2,
    }
    assert entregas(banco_com_vendas, estado="SP")["pedidos_atrasados"] == 0
