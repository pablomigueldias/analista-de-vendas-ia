"""Confere se cada número que a IA escreveu veio mesmo das ferramentas."""

import json
import re

from analista.metricas import FIM, INICIO

NUMERO = re.compile(
    r"(?P<moeda>R\$[\s*]*)?"
    r"(?P<valor>\d+(?:[.,]\d+)*)"
    r"(?P<porcento>\s*%)?"
    r"(?:\s*(?P<escala>milhões|milhão|mil|mi|bilhões|bilhão|bi)\b)?",
    re.IGNORECASE,
)
ESCALAS = {
    "mil": 1e3,
    "mi": 1e6,
    "milhão": 1e6,
    "milhões": 1e6,
    "bi": 1e9,
    "bilhão": 1e9,
    "bilhões": 1e9,
}


def ler_numero(escrito):
    """Devolve o valor e quantas casas decimais ele tem: '1.234,5' vira (1234.5, 1)."""
    ultimo = max(escrito.rfind("."), escrito.rfind(","))
    if ultimo == -1:
        return float(escrito), 0
    separador, casas = escrito[ultimo], len(escrito) - ultimo - 1
    so_milhar = escrito.count(separador) > 1 or (
        separador == "." and casas == 3 and "," not in escrito
    )
    if so_milhar:
        return float(re.sub(r"[.,]", "", escrito)), 0
    inteiro = re.sub(r"[.,]", "", escrito[:ultimo])
    return float(f"{inteiro}.{escrito[ultimo + 1 :]}"), casas


def valores_das_consultas(consultas):
    def percorrer(item):
        if isinstance(item, dict):
            for valor in item.values():
                yield from percorrer(valor)
        elif isinstance(item, list):
            for valor in item:
                yield from percorrer(valor)
        elif isinstance(item, int | float):
            # O texto diz "caiu 12%", sem o sinal de menos.
            yield abs(float(item))

    return [valor for c in consultas for valor in percorrer(c["resultado"])]


def numeros_sem_fonte(texto, consultas, pergunta=""):
    citados = set(re.findall(r"\d+", pergunta))
    conhecidos = valores_das_consultas(consultas)
    suspeitos = []
    for achado in NUMERO.finditer(texto):
        valor, casas = ler_numero(achado["valor"])
        solto = not (achado["moeda"] or achado["porcento"] or achado["escala"])
        # Dia, mês, posição na lista e ano do período não são resultado de cálculo.
        if solto and casas == 0 and (valor <= 31 or valor in (INICIO.year, FIM.year)):
            continue
        # Repetir um ano da pergunta não é inventar: "não há dados de 2019".
        if solto and len(achado["valor"]) == 4 and achado["valor"] in citados:
            continue
        escala = ESCALAS.get((achado["escala"] or "").lower(), 1)
        # Aceita arredondar: "981 mil" vale para 981.051,06.
        folga = 0.5 * 10**-casas * escala + 1e-6
        if not any(abs(valor * escala - c) <= folga for c in conhecidos):
            suspeitos.append(achado.group().strip())
    return suspeitos


def pedir_correcao(suspeitos):
    return (
        f"Estes números não vieram das ferramentas: {json.dumps(suspeitos, ensure_ascii=False)}. "
        "Consulte a ferramenta certa ou reescreva a resposta sem eles."
    )
