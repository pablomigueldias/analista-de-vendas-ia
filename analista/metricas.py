from pathlib import Path

import duckdb

BANCO = Path("data/olist.duckdb")

FILTROS = """
    ($inicio IS NULL OR data_compra >= $inicio::DATE)
    AND ($fim IS NULL OR data_compra < $fim::DATE + INTERVAL 1 DAY)
    AND ($categoria IS NULL OR categoria = $categoria)
    AND ($estado IS NULL OR estado = $estado)
"""


SEM_FILTRO = {"inicio": None, "fim": None, "categoria": None, "estado": None}


def conectar():
    return duckdb.connect(BANCO, read_only=True)


def consultar(banco, sql, filtros):
    return banco.execute(sql, SEM_FILTRO | filtros).fetchall()


def opcoes(banco, coluna):
    if coluna not in ("categoria", "estado"):
        raise ValueError(f"A coluna '{coluna}' não existe. Use categoria ou estado.")
    linhas = banco.execute(
        f"SELECT DISTINCT {coluna} FROM vendas ORDER BY 1"
    ).fetchall()
    return [valor for (valor,) in linhas]


def resumo(banco, **filtros):
    sql = f"""
        SELECT
            COALESCE(sum(preco), 0),
            count(DISTINCT pedido_id),
            count(DISTINCT cliente_id)
        FROM vendas
        WHERE {FILTROS}
    """
    receita, pedidos, clientes = consultar(banco, sql, filtros)[0]
    return {
        "receita": round(receita, 2),
        "pedidos": pedidos,
        "clientes": clientes,
        "ticket_medio": round(receita / pedidos, 2) if pedidos else 0,
    }


def receita_por_mes(banco, **filtros):
    sql = f"""
        SELECT mes, round(sum(preco), 2)
        FROM vendas
        WHERE {FILTROS}
        GROUP BY mes
        ORDER BY mes
    """
    return [
        {"mes": mes, "receita": receita}
        for mes, receita in consultar(banco, sql, filtros)
    ]


def ranking(banco, por="categoria", limite=5, **filtros):
    if por not in ("categoria", "estado"):
        raise ValueError(f"Ranking por '{por}' não existe. Use categoria ou estado.")
    sql = f"""
        SELECT {por}, round(sum(preco), 2) AS receita
        FROM vendas
        WHERE {FILTROS}
        GROUP BY {por}
        ORDER BY receita DESC, {por}
        LIMIT {int(limite)}
    """
    return [
        {por: nome, "receita": receita}
        for nome, receita in consultar(banco, sql, filtros)
    ]


if __name__ == "__main__":
    banco = conectar()
    print(resumo(banco))
    print("\nReceita por mês:")
    for linha in receita_por_mes(banco):
        print(linha)
    print("\nCategorias que mais vendem:")
    for linha in ranking(banco):
        print(linha)
