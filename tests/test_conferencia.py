import pytest

from analista.conferencia import ler_numero, numeros_sem_fonte

CONSULTAS = [
    {
        "ferramenta": "resumo",
        "argumentos": "{}",
        "resultado": {"receita": 981051.06, "pedidos": 7168, "ticket_medio": 136.87},
    },
    {
        "ferramenta": "ranking",
        "argumentos": "{}",
        "resultado": [{"estado": "SP", "receita": 5150778.7}],
    },
]


@pytest.mark.parametrize(
    ("escrito", "esperado"),
    [
        ("7168", (7168, 0)),
        ("7.168", (7168, 0)),
        ("981.051,06", (981051.06, 2)),
        ("981,051.06", (981051.06, 2)),
        ("5.150.778,7", (5150778.7, 1)),
        ("136,87", (136.87, 2)),
        ("136.87", (136.87, 2)),
    ],
)
def test_le_numero_escrito_de_varias_formas(escrito, esperado):
    assert ler_numero(escrito) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "Em março de 2018 a receita foi de **R$ 981.051,06**, com 7.168 pedidos.",
        "A receita foi de cerca de R$ 981 mil.",
        "SP vendeu R$ 5,15 milhões.",
        "SP vendeu R$ 5,2 mi.",
        "O ticket médio foi de R$ **136,87**.",
        "1. SP, de 01/03/2018 a 31/03/2018",
        "A base não tem essa informação.",
    ],
)
def test_aceita_numero_que_veio_das_ferramentas(texto):
    assert numeros_sem_fonte(texto, CONSULTAS) == []


@pytest.mark.parametrize(
    ("texto", "suspeito"),
    [
        ("A receita foi de R$ 1.357.797,29.", "R$ 1.357.797,29"),
        ("Foram 7.169 pedidos.", "7.169"),
        ("Cresceu 20%.", "20%"),
        ("O frete custou R$ 12.", "R$ 12"),
        ("SP vendeu R$ 6 milhões.", "R$ 6 milhões"),
        ("Em 2015 vendeu bem.", "2015"),
    ],
)
def test_barra_numero_inventado(texto, suspeito):
    assert numeros_sem_fonte(texto, CONSULTAS) == [suspeito]


def test_sem_consulta_nenhum_valor_e_aceito():
    assert numeros_sem_fonte("Foram R$ 981.051,06.", []) == ["R$ 981.051,06"]


def test_pode_repetir_o_ano_da_pergunta_mas_nao_um_valor():
    assert numeros_sem_fonte("Não há dados de 2019.", [], "E em 2019?") == []
    assert numeros_sem_fonte("Sim, R$ 5000.", [], "Foi R$ 5000?") == ["R$ 5000"]


def test_queda_escrita_sem_o_sinal_de_menos():
    consulta = [{"resultado": {"variacao_percentual": -12.3}}]
    assert numeros_sem_fonte("Caiu 12,3%.", consulta) == []
