from datetime import date, timedelta
from pathlib import Path

import duckdb

BANCO = Path("data/olist.duckdb")

# Fora deste período a base está incompleta.
INICIO = date(2017, 1, 1)
FIM = date(2018, 8, 31)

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


def resumo_por_mes(banco, **filtros):
    sql = f"""
        SELECT
            mes,
            round(sum(preco), 2),
            count(DISTINCT pedido_id),
            count(DISTINCT cliente_id),
            round(sum(preco) / count(DISTINCT pedido_id), 2)
        FROM vendas
        WHERE {FILTROS}
        GROUP BY mes
        ORDER BY mes
    """
    return [
        {
            "mes": mes,
            "receita": receita,
            "pedidos": pedidos,
            "clientes": clientes,
            "ticket_medio": ticket,
        }
        for mes, receita, pedidos, clientes, ticket in consultar(banco, sql, filtros)
    ]


def periodo_anterior(inicio, fim):
    dias = (fim - inicio).days + 1
    return inicio - timedelta(days=dias), inicio - timedelta(days=1)


def variacao(atual, anterior):
    return (atual - anterior) / anterior if anterior else None


def comparar_periodos(banco, inicio, fim, inicio_anterior, fim_anterior, **filtros):
    atual = resumo(banco, inicio=inicio, fim=fim, **filtros)
    anterior = resumo(banco, inicio=inicio_anterior, fim=fim_anterior, **filtros)
    comparacao = {}
    for campo in atual:
        antes, agora = anterior[campo] or 0, atual[campo] or 0
        mudou = variacao(agora, antes)
        comparacao[campo] = {
            "anterior": antes,
            "atual": agora,
            "diferenca": round(agora - antes, 2),
            "variacao_percentual": None if mudou is None else round(mudou * 100, 1),
        }
    return comparacao


def entregas(banco, **filtros):
    sql = f"""
        SELECT
            count(*),
            count(*) FILTER (atrasado),
            round(100 * avg(atrasado::INT), 1),
            round(avg(nota) FILTER (NOT atrasado), 2),
            round(avg(nota) FILTER (atrasado), 2)
        FROM entregas
        WHERE pedido_id IN (SELECT pedido_id FROM vendas WHERE {FILTROS})
    """
    entregues, atrasados, percentual, no_prazo, com_atraso = consultar(
        banco, sql, filtros
    )[0]
    return {
        "pedidos_entregues": entregues,
        "pedidos_atrasados": atrasados,
        "percentual_atrasado": percentual,
        "nota_media_no_prazo": no_prazo,
        "nota_media_com_atraso": com_atraso,
    }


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
    print("\nResumo por mês:")
    for linha in resumo_por_mes(banco):
        print(linha)
    print("\nCategorias que mais vendem:")
    for linha in ranking(banco):
        print(linha)
