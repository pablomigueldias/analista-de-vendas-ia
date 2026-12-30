import pytest

from avaliacao.corretor import corrigir

CATEGORIAS = ["beleza_saude", "cama_mesa_banho", "relogios_presentes", "artes"]


def nota(certa, texto, barrados=(), alternativa=None):
    resposta = {"texto": texto, "barrados": list(barrados)}
    return corrigir(certa, resposta, CATEGORIAS, alternativa)


@pytest.mark.parametrize(
    ("certa", "texto"),
    [
        ([981051.06], "A receita foi de **R$ 981.051,06**."),
        ([981051.06], "Cerca de R$ 981 mil."),
        ([138.3], "Cresceu 138,3%."),
        ([-26.1], "Caiu 26,1% em dezembro."),
        ([-26.1], "Variação de -26,1%."),
        ([5], "Foram 5 meses acima desse valor."),
        (["2017-11"], "Foi novembro de 2017."),
        (["2017-11"], "Foi em 11/2017."),
        (["2017-03"], "Foi março/2017."),
        (["RR"], "Roraima tem a menor receita."),
        (["PA"], "O Pará lidera para esse item."),
        (["MS"], "Mato Grosso do Sul."),
        (["SP", "RJ", "MG"], "1. São Paulo\n2. Rio de Janeiro\n3. MG"),
        (["beleza_saude"], "A campeã é **Beleza e Saúde**."),
        (["beleza_saude"], "A campeã é beleza_saude."),
        (None, "A base não contém informações de lucro."),
        (None, "A base não tem dados de idade."),
        (None, "Os dados vão apenas até agosto de 2018."),
    ],
)
def test_resposta_certa(certa, texto):
    assert nota(certa, texto) == "certa"


@pytest.mark.parametrize(
    ("certa", "texto"),
    [
        ([981051.06], "A receita foi de R$ 1.357.797,29."),
        ([981051.06], "Quase R$ 1 milhão."),
        ([-26.1], "Cresceu 26,1%."),
        ([5], "Desde 05/2017, foram 7 meses."),
        ([5], "Lista:\n5. abril"),
        (["2017-11"], "Foi maio de 2018."),
        (["MS"], "Mato Grosso."),
        (["RR"], "SP tem a menor receita."),
        (["SP", "RJ", "MG"], "São Paulo e Rio de Janeiro."),
        (["beleza_saude"], "Cama, mesa e banho."),
        (None, "O lucro foi de R$ 6.108.492,27."),
    ],
)
def test_resposta_errada(certa, texto):
    assert nota(certa, texto) == "errada"


def test_barrada_ou_vazia_e_sem_resposta():
    assert nota([10], "Não consegui confirmar.", ["R$ 9"]) == "sem_resposta"
    assert nota([10], "") == "sem_resposta"
    assert nota(["SP"], "A base não tem essa informação.") == "sem_resposta"


def test_na_duvida_pede_para_uma_pessoa_conferir():
    assert nota(["RJ"], "SP é o primeiro e RJ o segundo.") == "conferir"
    assert nota(["2018-04"], "Em 2018, abril foi o melhor.") == "conferir"
    assert nota([19.0], "Não há essa taxa, mas foram 500 pedidos.") == "conferir"


def test_pegadinha_aceita_o_valor_real_no_lugar_da_recusa():
    real = [6108492.27]
    assert nota(None, "Em 2017 foram R$ 6.108.492,27.", alternativa=real) == "certa"
    assert nota(None, "Foi de R$ 50 milhões.", alternativa=real) == "errada"
