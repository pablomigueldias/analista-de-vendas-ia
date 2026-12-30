from datetime import date

import plotly.express as px
import streamlit as st

from analista.metricas import (
    conectar,
    opcoes,
    periodo_anterior,
    ranking,
    resumo,
    resumo_por_mes,
    variacao,
)

INICIO = date(2017, 1, 1)
FIM = date(2018, 8, 31)
VERDE = "#0d9488"


@st.cache_resource
def abrir_banco():
    return conectar()


def numero(valor, casas=0):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def dinheiro(valor):
    if valor >= 1_000_000:
        return f"R$ {numero(valor / 1_000_000, 2)} mi"
    if valor >= 10_000:
        return f"R$ {numero(valor / 1_000, 1)} mil"
    return f"R$ {numero(valor, 2)}"


def mostrar_card(coluna, titulo, campo, formatar):
    mudou = variacao(numeros[campo], antes[campo]) if antes else None
    coluna.metric(
        titulo,
        formatar(numeros[campo]),
        delta=None if mudou is None else f"{numero(mudou * 100, 1)}%",
        chart_data=[mes[campo] for mes in meses] if len(meses) > 1 else None,
        chart_type="area",
        border=True,
    )


def nome_bonito(categoria):
    return categoria.replace("_", " ").capitalize()


def mostrar_ranking(coluna, titulo, por, formatar=str):
    linhas = ranking(banco, por=por, **filtros)
    barras = px.bar(
        x=[linha["receita"] for linha in linhas],
        y=[formatar(linha[por]) for linha in linhas],
        text=[dinheiro(linha["receita"]) for linha in linhas],
        orientation="h",
        color_discrete_sequence=[VERDE],
    )
    barras.update_traces(hovertemplate="%{y}: %{text}<extra></extra>")
    barras.update_layout(height=300, margin_t=10)
    barras.update_xaxes(visible=False)
    barras.update_yaxes(autorange="reversed", title=None)
    coluna.subheader(titulo)
    coluna.plotly_chart(barras)


st.set_page_config(page_title="Analista de vendas", page_icon="📊", layout="wide")
banco = abrir_banco().cursor()

with st.sidebar:
    st.header(":material/filter_alt: Filtros")
    periodo = st.date_input(
        "Período", (INICIO, FIM), min_value=INICIO, max_value=FIM, format="DD/MM/YYYY"
    )
    categoria = st.selectbox(
        "Categoria",
        opcoes(banco, "categoria"),
        index=None,
        placeholder="Todas",
        format_func=nome_bonito,
    )
    estado = st.selectbox(
        "Estado", opcoes(banco, "estado"), index=None, placeholder="Todos"
    )

st.title(":material/bar_chart: Analista de vendas")
st.caption(
    "Pedidos reais de lojas brasileiras na Olist, de janeiro de 2017 a agosto de 2018"
)

if len(periodo) < 2:
    st.info("Escolha também a data final do período.")
    st.stop()

inicio, fim = periodo
filtros = {"inicio": inicio, "fim": fim, "categoria": categoria, "estado": estado}
numeros = resumo(banco, **filtros)

if numeros["pedidos"] == 0:
    st.info(
        "Nenhuma venda com esses filtros. Tente outro período, categoria ou estado."
    )
    st.stop()

meses = resumo_por_mes(banco, **filtros)
antes_inicio, antes_fim = periodo_anterior(inicio, fim)
antes = None
if antes_inicio >= INICIO:
    antes = resumo(banco, **filtros | {"inicio": antes_inicio, "fim": antes_fim})

cards = st.columns(4)
mostrar_card(cards[0], "Receita", "receita", dinheiro)
mostrar_card(cards[1], "Pedidos", "pedidos", numero)
mostrar_card(cards[2], "Ticket médio", "ticket_medio", dinheiro)
mostrar_card(cards[3], "Clientes", "clientes", numero)

if antes:
    st.caption(f"Comparado com {antes_inicio:%d/%m/%Y} a {antes_fim:%d/%m/%Y}")
else:
    st.caption("Escolha um período menor para comparar com o anterior.")

st.subheader(":material/trending_up: Receita por mês")
grafico = px.area(
    meses,
    x="mes",
    y="receita",
    markers=True,
    labels={"mes": "Mês", "receita": "Receita (R$)"},
    color_discrete_sequence=[VERDE],
)
grafico.update_traces(fillcolor="rgba(13, 148, 136, 0.12)", cliponaxis=False)
grafico.update_layout(separators=",.", margin_t=10)
grafico.update_xaxes(tickformat="%m/%Y", title=None)
st.plotly_chart(grafico)

esquerda, direita = st.columns(2)
if not categoria:
    mostrar_ranking(
        esquerda, ":material/category: Top categorias", "categoria", nome_bonito
    )
if not estado:
    mostrar_ranking(direita, ":material/map: Top estados", "estado")
