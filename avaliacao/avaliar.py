"""Faz as perguntas ao agente, guarda as respostas e mostra a nota.

Continua de onde parou, porque a cota gratuita não cobre uma rodada por dia.
"""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from analista.agente import NaoConcluiu, SemResposta, criar_cliente, perguntar
from analista.metricas import conectar, opcoes
from avaliacao.corretor import corrigir
from avaliacao.gabarito import carregar_perguntas, resposta_certa

PASTA = Path(__file__).with_name("resultados")
SITUACOES = ["certa", "errada", "sem_resposta", "conferir"]


def ler(arquivo):
    if not arquivo.exists():
        return []
    return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()]


def rodar(cliente, banco, arquivo, rodada, limite, pausa=3):
    feitas = {r["id"] for r in ler(arquivo) if r["rodada"] == rodada}
    faltam = [p for p in carregar_perguntas() if p["id"] not in feitas]
    arquivo.parent.mkdir(exist_ok=True)
    for pergunta in faltam[:limite]:
        inicio = time.monotonic()
        try:
            resposta = perguntar(cliente, banco, pergunta["pergunta"])
        except NaoConcluiu:
            resposta = {"texto": "", "modelo": None, "consultas": [], "barrados": []}
        except SemResposta as aviso:
            print(f"Parei na pergunta {pergunta['id']}. {aviso}")
            print("Rode o mesmo comando depois para continuar.")
            return
        linha = {"rodada": rodada, "id": pergunta["id"]} | resposta
        linha["segundos"] = round(time.monotonic() - inicio, 1)
        with arquivo.open("a", encoding="utf-8") as saida:
            saida.write(json.dumps(linha, ensure_ascii=False) + "\n")
        print(f"{pergunta['id']:>2} respondida em {linha['segundos']} s")
        time.sleep(pausa)


def situacao(banco, pergunta, resposta, categorias):
    # Quem leu um caso "conferir" escreve a decisão no campo "revisao" da linha.
    if "revisao" in resposta:
        return resposta["revisao"]
    alternativa = None
    if "ou_sql" in pergunta:
        alternativa = resposta_certa(banco, {"sql": pergunta["ou_sql"]})
    return corrigir(resposta_certa(banco, pergunta), resposta, categorias, alternativa)


def mostrar_nota(banco, respostas):
    perguntas = {p["id"]: p for p in carregar_perguntas()}
    categorias = opcoes(banco, "categoria")
    total, por_tipo = Counter(), {}
    for resposta in respostas:
        pergunta = perguntas[resposta["id"]]
        resultado = situacao(banco, pergunta, resposta, categorias)
        total[resultado] += 1
        por_tipo.setdefault(pergunta["tipo"], Counter())[resultado] += 1
        if resultado != "certa":
            print(f"\n[{resultado}] {pergunta['id']}. {pergunta['pergunta']}")
            print(f"  Gabarito: {resposta_certa(banco, pergunta) or 'recusar'}")
            print(f"  Resposta: {resposta['texto'] or '(não concluiu)'}")
    print(f"\n{'':<12}" + "".join(f"{s:>14}" for s in SITUACOES))
    for nome, contagem in [*por_tipo.items(), ("TOTAL", total)]:
        print(f"{nome:<12}" + "".join(f"{contagem[s]:>14}" for s in SITUACOES))


if __name__ == "__main__":
    opcao = argparse.ArgumentParser(description=__doc__)
    opcao.add_argument("--versao", default="v1", help="nome da versão do agente")
    opcao.add_argument("--rodada", type=int, default=1)
    opcao.add_argument("--limite", type=int, default=20, help="perguntas por vez")
    escolha = opcao.parse_args()

    banco = conectar()
    arquivo = PASTA / f"{escolha.versao}.jsonl"
    if escolha.limite > 0:
        rodar(criar_cliente(), banco, arquivo, escolha.rodada, escolha.limite)
    mostrar_nota(banco, ler(arquivo))
