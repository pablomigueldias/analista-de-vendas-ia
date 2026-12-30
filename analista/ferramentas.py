import json
from datetime import date

from analista.metricas import FIM, INICIO, opcoes, ranking, resumo, resumo_por_mes

FUNCOES = {"resumo": resumo, "resumo_por_mes": resumo_por_mes, "ranking": ranking}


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

    aceitos = {"inicio", "fim", "categoria", "estado"}
    if nome == "ranking":
        aceitos |= {"por", "limite"}
    if sobra := set(argumentos) - aceitos:
        raise ValueError(f"Parâmetros desconhecidos: {', '.join(sorted(sobra))}.")

    inicio = date.fromisoformat(str(argumentos.get("inicio", INICIO)))
    fim = date.fromisoformat(str(argumentos.get("fim", FIM)))
    if not INICIO <= inicio <= fim <= FIM:
        raise ValueError(f"O período precisa estar entre {INICIO} e {FIM}.")

    for coluna in ("categoria", "estado"):
        valor = argumentos.get(coluna)
        if valor is not None and valor not in opcoes(banco, coluna):
            raise ValueError(f"'{valor}' não existe em {coluna}.")

    if "limite" in argumentos:
        argumentos["limite"] = max(1, min(27, int(argumentos["limite"])))
    return argumentos | {"inicio": inicio, "fim": fim}
