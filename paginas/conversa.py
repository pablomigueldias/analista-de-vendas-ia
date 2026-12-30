import json

import streamlit as st
from openai import OpenAIError

from analista.agente import SemResposta, criar_cliente, perguntar
from analista.metricas import conectar

SUGESTOES = [
    "Qual foi o melhor mês de vendas?",
    "Quais as 3 categorias que mais vendem em SP?",
    "Qual foi o lucro das lojas em 2017?",
]


def mostrar(troca):
    with st.chat_message("user"):
        st.text(troca["pergunta"])
    with st.chat_message("assistant"):
        # Dois "$" na mesma frase viram fórmula matemática no Streamlit.
        st.markdown(troca["texto"].replace("$", r"\$"))
        if troca["barrados"]:
            st.caption(
                "Números barrados: " + ", ".join(troca["barrados"]).replace("$", r"\$")
            )
        for consulta in troca["consultas"]:
            with st.expander(
                f"Consulta: {consulta['ferramenta']}", icon=":material/database:"
            ):
                st.code(consulta["argumentos"], language="json")
                st.code(
                    json.dumps(consulta["resultado"], ensure_ascii=False, indent=2),
                    language="json",
                )
        st.caption(f"Modelo: {troca['modelo']}")


banco = st.cache_resource(conectar)().cursor()
conversa = st.session_state.setdefault("conversa", [])

st.title(":material/forum: Converse com os dados")
st.caption("A IA escolhe a consulta, o código calcula e cada número é conferido.")

if conversa and st.sidebar.button("Nova conversa", icon=":material/add_comment:"):
    conversa.clear()

pergunta = st.chat_input("Pergunte sobre as vendas", max_chars=500)
espaco = st.empty()
if not conversa and not pergunta:
    with espaco.container():
        for sugestao in SUGESTOES:
            if st.button(sugestao):
                pergunta = sugestao
if pergunta:
    espaco.empty()

for troca in conversa:
    mostrar(troca)

if pergunta:
    with st.chat_message("user"):
        st.text(pergunta)
    try:
        with st.spinner("Consultando os dados..."):
            resposta = perguntar(criar_cliente(), banco, pergunta, conversa)
    except SemResposta:
        st.warning(
            "Os modelos gratuitos estão ocupados ou a cota do dia acabou. Tente de novo mais tarde."
        )
    except (KeyError, OpenAIError):
        st.error("Não consegui falar com a IA. Confira a chave no arquivo .env.")
    else:
        conversa.append({"pergunta": pergunta} | resposta)
        st.rerun()
