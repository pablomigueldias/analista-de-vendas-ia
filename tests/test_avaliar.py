from unittest.mock import patch

from analista.agente import NaoConcluiu, SemResposta
from avaliacao.avaliar import ler, rodar

RESPOSTA = {"texto": "oi", "modelo": "m:free", "consultas": [], "barrados": []}


def rodar_com(resultados, arquivo, rodada=1):
    with patch("avaliacao.avaliar.perguntar", side_effect=resultados):
        rodar(None, None, arquivo, rodada, limite=len(resultados), pausa=0)


def test_continua_de_onde_parou(tmp_path):
    arquivo = tmp_path / "resultados" / "v1.jsonl"
    rodar_com([RESPOSTA, SemResposta("sem cota")], arquivo)
    assert [r["id"] for r in ler(arquivo)] == [1]
    rodar_com([RESPOSTA, RESPOSTA], arquivo)
    assert [r["id"] for r in ler(arquivo)] == [1, 2, 3]
    rodar_com([RESPOSTA], arquivo, rodada=2)
    assert [(r["rodada"], r["id"]) for r in ler(arquivo)][-1] == (2, 1)


def test_quem_nao_conclui_fica_registrado_e_a_rodada_segue(tmp_path):
    arquivo = tmp_path / "v1.jsonl"
    rodar_com([NaoConcluiu("5 voltas"), RESPOSTA], arquivo)
    assert [r["texto"] for r in ler(arquivo)] == ["", "oi"]
