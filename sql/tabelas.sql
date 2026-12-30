import duckdb
import pytest

from analista.metricas import resumo


@pytest.fixture
def banco():
    conexao = duckdb.connect()
    conexao.execute("""
        CREATE TABLE vendas (
            pedido_id TEXT, cliente_id TEXT, data_compra TIMESTAMP,
            categoria TEXT, estado TEXT, preco DOUBLE
        )
    """)
    return conexao


@pytest.fixture
def banco_com_vendas(banco):
    banco.execute("""
        INSERT INTO vendas VALUES
            ('A', 'ana', '2018-03-01 00:00:00', 'moveis', 'SP', 50),
            ('A', 'ana', '2018-03-01 00:00:00', 'beleza', 'SP', 100),
            ('B', 'ana', '2018-03-31 23:30:00', 'moveis', 'SP', 300),
            ('C', 'bia', '2018-04-01 00:00:00', 'moveis', 'RJ', 700)
    """)
    return banco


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
    assert resumo(banco) == {"receita": 0, "pedidos": 0, "clientes": 0, "ticket_medio": 0}