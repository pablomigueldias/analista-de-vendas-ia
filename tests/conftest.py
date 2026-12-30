import duckdb
import pytest


@pytest.fixture
def banco():
    conexao = duckdb.connect()
    conexao.execute("""
        CREATE TABLE vendas (
            pedido_id TEXT, cliente_id TEXT, data_compra TIMESTAMP,
            categoria TEXT, estado TEXT, preco DOUBLE,
            mes TEXT AS (strftime(data_compra, '%Y-%m'))
        )
    """)
    conexao.execute(
        "CREATE TABLE entregas (pedido_id TEXT, atrasado BOOLEAN, nota DOUBLE)"
    )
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
    banco.execute("INSERT INTO entregas VALUES ('A', false, 5), ('C', true, 2)")
    return banco
