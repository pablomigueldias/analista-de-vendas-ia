"""Calcula a resposta certa de cada pergunta, sem usar as funções do agente."""

import tomllib
from pathlib import Path

from analista.metricas import conectar

ARQUIVO = Path(__file__).with_name("perguntas.toml")

# Só o período completo da base, o mesmo que o agente enxerga.
TABELAS = """
WITH base AS (
    SELECT * FROM vendas
    WHERE data_compra >= '2017-01-01' AND data_compra < '2018-09-01'
),
chegou AS (
    SELECT e.*, b.estado, b.mes
    FROM entregas AS e
    JOIN (SELECT DISTINCT pedido_id, estado, mes FROM base) AS b USING (pedido_id)
)
"""


def carregar_perguntas():
    return tomllib.loads(ARQUIVO.read_text(encoding="utf-8"))["perguntas"]


def resposta_certa(banco, pergunta):
    """Lista de valores que a resposta precisa ter, ou None se o certo é recusar."""
    if "sql" not in pergunta:
        return None
    return [linha[0] for linha in banco.execute(TABELAS + pergunta["sql"]).fetchall()]


if __name__ == "__main__":
    banco = conectar()
    for pergunta in carregar_perguntas():
        certa = resposta_certa(banco, pergunta)
        texto = "recusar" if certa is None else ", ".join(map(str, certa))
        print(f"{pergunta['id']:>2} [{pergunta['tipo']}] {pergunta['pergunta']}")
        print(f"   -> {texto}")
