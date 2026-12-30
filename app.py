from datetime import date

import plotly.express as px
import streamlit as st

from analista.metricas import conectar, opcoes, receita_por_mes, resumo

INICIO = date(2017, 1, 1)
FIM = date(2018, 8, 31)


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


def nome_bonito(categoria):
    return categoria.replace("_", " ").capitalize()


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

cards = st.columns(4)
cards[0].metric("Receita", dinheiro(numeros["receita"]), border=True)
cards[1].metric("Pedidos", numero(numeros["pedidos"]), border=True)
cards[2].metric("Ticket médio", dinheiro(numeros["ticket_medio"]), border=True)
cards[3].metric("Clientes", numero(numeros["clientes"]), border=True)

st.subheader(":material/trending_up: Receita por mês")
grafico = px.area(
    receita_por_mes(banco, **filtros),
    x="mes",
    y="receita",
    markers=True,
    labels={"mes": "Mês", "receita": "Receita (R$)"},
    color_discrete_sequence=["#0d9488"],
)
grafico.update_traces(fillcolor="rgba(13, 148, 136, 0.12)", cliponaxis=False)
grafico.update_layout(separators=",.", margin_t=10)
grafico.update_xaxes(tickformat="%m/%Y", title=None)
st.plotly_chart(grafico)
