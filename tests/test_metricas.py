import duckdb
import pytest

from analista.metricas import resumo


@pytest.fixture
def banco():
    conexao = duckdb.connect()
    conexao.execute(
        "CREATE TABLE vendas (pedido_id TEXT, cliente_id TEXT, preco DOUBLE)"
    )
    return conexao


def test_pedido_com_varios_itens_conta_uma_vez(banco):
    banco.execute("""
        INSERT INTO vendas VALUES
            ('A', 'ana', 50),
            ('A', 'ana', 100),
            ('A', 'ana', 150),
            ('B', 'ana', 300)
    """)
    assert resumo(banco) == {
        "receita": 600,
        "pedidos": 2,
        "clientes": 1,
        "ticket_medio": 300,
    }


def test_sem_vendas_devolve_zero(banco):
    assert resumo(banco) == {
        "receita": 0,
        "pedidos": 0,
        "clientes": 0,
        "ticket_medio": 0,
    }
