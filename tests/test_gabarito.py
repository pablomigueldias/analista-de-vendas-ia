from collections import Counter

import pytest

from avaliacao.gabarito import carregar_perguntas, resposta_certa

PERGUNTAS = carregar_perguntas()


def test_sao_40_perguntas_diferentes():
    assert [p["id"] for p in PERGUNTAS] == list(range(1, 41))
    assert len({p["pergunta"] for p in PERGUNTAS}) == 40


def test_so_as_de_recusa_ficam_sem_sql():
    assert all(("sql" in p) != (p["tipo"] == "recusa") for p in PERGUNTAS)
    assert Counter(p["tipo"] for p in PERGUNTAS)["recusa"] == 5


@pytest.mark.parametrize("pergunta", PERGUNTAS, ids=lambda p: str(p["id"]))
def test_todo_sql_roda(banco_com_vendas, pergunta):
    resposta_certa(banco_com_vendas, pergunta)


def test_gabarito_calcula_o_valor(banco_com_vendas):
    assert resposta_certa(banco_com_vendas, PERGUNTAS[0]) == [450]
