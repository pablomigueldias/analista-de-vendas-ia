"""Compara o texto da IA com o gabarito.

certa         a resposta tem o valor do gabarito (ou recusou o que devia recusar)
errada        afirmou outra coisa: é o caso perigoso
sem_resposta  foi barrada, não concluiu ou disse que não sabe, mas havia resposta
conferir      o corretor não tem certeza e uma pessoa precisa ler
"""

import re
import unicodedata

from analista.conferencia import ESCALAS, NUMERO, ler_numero

MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
ESTADOS = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AM": "Amazonas",
    "AP": "Amapá",
    "BA": "Bahia",
    "CE": "Ceará",
    "DF": "Distrito Federal",
    "ES": "Espírito Santo",
    "GO": "Goiás",
    "MA": "Maranhão",
    "MG": "Minas Gerais",
    "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso",
    "PA": "Pará",
    "PB": "Paraíba",
    "PE": "Pernambuco",
    "PI": "Piauí",
    "PR": "Paraná",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RO": "Rondônia",
    "RR": "Roraima",
    "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina",
    "SE": "Sergipe",
    "SP": "São Paulo",
    "TO": "Tocantins",
}
RECUSA = re.compile(
    r"\bn[ãa]o (?:\w+ ){0,2}?(?:tem|temos|tenho|há|cont[ée]m|possui|inclui|existem?|"
    r"dispon\w+|consigo|consegui|posso|é possível|permite\w*|traz|cobre|registra)\b"
    r"|(?:só|apenas|somente) (?:\w+ ){0,3}até\b|\bsem (?:dados|informaç)",
    re.IGNORECASE,
)
QUEDA = re.compile(
    r"\bca[ií]|qued|redu[çz]|diminu|recu|menor|menos|[-−–]\s*\d", re.IGNORECASE
)
DATA = re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}|\b\d{1,2}/\d{4}|\b\d{4}-\d{2}(?:-\d{2})?")
ITEM_DE_LISTA = re.compile(r"^\s*\d+[.)]\s", re.MULTILINE)


def corrigir(certa, resposta, categorias, alternativa=None):
    texto = resposta["texto"]
    if resposta["barrados"] or not texto:
        return "sem_resposta"
    recusou = bool(RECUSA.search(texto))
    if certa is None:
        if recusou or (alternativa and tem_numero(texto, alternativa[0])):
            return "certa"
        return "errada"
    if isinstance(certa[0], str):
        return corrigir_nomes(certa, texto, categorias, recusou)
    if tem_numero(texto, certa[0]):
        return "certa"
    if recusou:
        return "conferir" if numeros(texto) else "sem_resposta"
    return "errada"


def corrigir_nomes(certa, texto, categorias, recusou):
    if re.fullmatch(r"\d{4}-\d{2}", certa[0]):
        citados = meses_citados(texto)
    elif certa[0] in ESTADOS:
        citados = estados_citados(texto)
    else:
        citados = categorias_citadas(texto, categorias)
    if citados[: len(certa)] == certa:
        return "certa"
    if not citados:
        return "sem_resposta" if recusou else "conferir"
    return "conferir" if set(certa) <= set(citados) else "errada"


def numeros(texto):
    limpo = ITEM_DE_LISTA.sub(" ", DATA.sub(" ", texto))
    for achado in NUMERO.finditer(limpo):
        valor, casas = ler_numero(achado["valor"])
        escala = ESCALAS.get((achado["escala"] or "").lower(), 1)
        yield valor * escala, 0.5 * 10**-casas * escala


def tem_numero(texto, certo):
    if certo < 0 and not QUEDA.search(texto):
        return False
    certo = abs(certo)
    # Arredondar vale, desde que o erro fique abaixo de 1%.
    return any(
        abs(valor - certo) <= min(folga, certo * 0.01) + 1e-6
        for valor, folga in numeros(texto)
    )


def sem_repetir(itens):
    return list(dict.fromkeys(itens))


def meses_citados(texto):
    nomes = "|".join(f"{mes}|{mes[:3]}" for mes in MESES)
    padrao = rf"\b(\d{{4}})-(\d{{2}})\b|\b(\d{{2}}|{nomes})\s*(?:/|de|\s)\s*(\d{{4}})\b"
    citados = []
    for ano_iso, mes_iso, mes, ano in re.findall(padrao, texto.lower()):
        if ano_iso:
            citados.append(f"{ano_iso}-{mes_iso}")
        else:
            numero = mes if mes.isdigit() else f"{posicao_do_mes(mes):02d}"
            citados.append(f"{ano}-{numero}")
    return sem_repetir(citados)


def posicao_do_mes(nome):
    return next(i for i, mes in enumerate(MESES, 1) if mes.startswith(nome))


def estados_citados(texto):
    siglas = {nome.lower(): sigla for sigla, nome in ESTADOS.items()}
    nomes = "|".join(sorted(siglas, key=len, reverse=True))
    # A sigla só vale em maiúsculas: "se", "to" e "al" são pedaços de frase.
    padrao = rf"\b(?:({'|'.join(ESTADOS)})|(?i:({nomes})))\b"
    return sem_repetir(
        sigla or siglas[nome.lower()] for sigla, nome in re.findall(padrao, texto)
    )


def simplificar(texto):
    sem_acento = unicodedata.normalize("NFD", texto.lower().replace("_", " "))
    palavras = re.findall(r"[a-z0-9]+", sem_acento.encode("ascii", "ignore").decode())
    return " ".join(p for p in palavras if p not in ("e", "de", "da", "do"))


def categorias_citadas(texto, categorias):
    nomes = {simplificar(categoria): categoria for categoria in categorias}
    padrao = "|".join(sorted(nomes, key=len, reverse=True))
    achados = re.findall(rf"\b(?:{padrao})\b", simplificar(texto))
    return sem_repetir(nomes[achado] for achado in achados)
