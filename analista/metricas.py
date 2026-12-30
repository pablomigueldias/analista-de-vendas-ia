from pathlib import Path

import duckdb

BANCO = Path("data/olist.duckdb")


def conectar():
    return duckdb.connect(BANCO, read_only=True)


def resumo(banco):
    receita, pedidos, clientes = banco.execute("""
        SELECT
            COALESCE(sum(preco), 0),
            count(DISTINCT pedido_id),
            count(DISTINCT cliente_id)
        FROM vendas
    """).fetchone()
    return {
        "receita": round(receita, 2),
        "pedidos": pedidos,
        "clientes": clientes,
        "ticket_medio": round(receita / pedidos, 2) if pedidos else 0,
    }


if __name__ == "__main__":
    print(resumo(conectar()))
