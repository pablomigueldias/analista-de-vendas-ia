import json
from datetime import date

from analista.metricas import (
    FIM,
    INICIO,
    comparar_periodos,
    entregas,
    opcoes,
    periodo_anterior,
    ranking,
    resumo,
    resumo_por_mes,
)

FUNCOES = {
    "resumo": resumo,
    "resumo_por_mes": resumo_por_mes,
    "ranking": ranking,
    "comparar_periodos": comparar_periodos,
    "entregas": entregas,
}
FILTROS_ACEITOS = {"inicio", "fim", "categoria", "estado"}
SO_DE = {
    "ranking": {"por", "limite"},
    "comparar_periodos": {"inicio_anterior", "fim_anterior"},
}


def descrever(banco):
    filtros = {
        "inicio": {"type": "string", "description": "Primeiro dia, AAAA-MM-DD"},
        "fim": {"type": "string", "description": "Último dia, incluído, AAAA-MM-DD"},
        "categoria": {"type": "string", "enum": opcoes(banco, "categoria")},
        "estado": {"type": "string", "enum": opcoes(banco, "estado")},
    }
    so_do_ranking = {
        "por": {"type": "string", "enum": ["categoria", "estado"]},
        "limite": {"type": "integer", "minimum": 1, "maximum": 27},
    }
    return [
        descricao(
            "resumo",
            "Receita, pedidos, clientes e ticket médio, em reais, somados no período.",
            filtros,
        ),
        descricao(
            "resumo_por_mes",
            "Os mesmos números, separados mês a mês. Use para evolução, melhor mês "
            "ou pior mês.",
            filtros,
        ),
        descricao(
            "ranking",
            "Categorias ou estados com maior receita, do maior para o menor.",
            so_do_ranking | filtros,
        ),
        descricao(
            "comparar_periodos",
            "Quanto receita, pedidos, clientes e ticket mudaram entre dois períodos, em "
            "reais e em %. Use para crescimento ou queda. Compare períodos do mesmo "
            "tamanho: 2018 só tem dados até agosto, então compare com janeiro a agosto "
            "de 2017. Sem o período anterior, usa o que vem logo antes.",
            filtros
            | {
                "inicio_anterior": filtros["inicio"],
                "fim_anterior": filtros["fim"],
            },
        ),
        descricao(
            "entregas",
            "Pedidos entregues, quantos atrasaram e a nota média dos clientes (1 a 5) "
            "no prazo e com atraso. O período é o da compra.",
            filtros,
        ),
    ]


def descricao(nome, texto, parametros):
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": texto,
            "parameters": {
                "type": "object",
                "properties": parametros,
                "additionalProperties": False,
            },
        },
    }


def executar(banco, nome, argumentos):
    try:
        if nome not in FUNCOES:
            raise ValueError(f"A ferramenta '{nome}' não existe.")
        return FUNCOES[nome](banco, **validar(banco, nome, json.loads(argumentos)))
    except (TypeError, ValueError) as erro:
        return {"erro": str(erro)}


def validar(banco, nome, argumentos):
    if not isinstance(argumentos, dict):
        raise TypeError("Os argumentos precisam ser um objeto JSON.")
    argumentos = {k: v for k, v in argumentos.items() if v not in (None, "")}

    if sobra := set(argumentos) - FILTROS_ACEITOS - SO_DE.get(nome, set()):
        raise ValueError(f"Parâmetros desconhecidos: {', '.join(sorted(sobra))}.")

    inicio, fim = validar_periodo(
        argumentos.get("inicio", INICIO), argumentos.get("fim", FIM)
    )
    argumentos |= {"inicio": inicio, "fim": fim}
    if nome == "comparar_periodos":
        antes_inicio, antes_fim = periodo_anterior(inicio, fim)
        antes_inicio, antes_fim = validar_periodo(
            argumentos.get("inicio_anterior", antes_inicio),
            argumentos.get("fim_anterior", antes_fim),
        )
        argumentos |= {"inicio_anterior": antes_inicio, "fim_anterior": antes_fim}

    for coluna in ("categoria", "estado"):
        valor = argumentos.get(coluna)
        if valor is not None and valor not in opcoes(banco, coluna):
            raise ValueError(f"'{valor}' não existe em {coluna}.")

    if "limite" in argumentos:
        argumentos["limite"] = max(1, min(27, int(argumentos["limite"])))
    return argumentos


def validar_periodo(inicio, fim):
    inicio, fim = date.fromisoformat(str(inicio)), date.fromisoformat(str(fim))
    if not INICIO <= inicio <= fim <= FIM:
        raise ValueError(f"O período precisa estar entre {INICIO} e {FIM}.")
    return inicio, fim
