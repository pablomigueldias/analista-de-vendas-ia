import streamlit as st

st.set_page_config(page_title="Analista de vendas", page_icon="📊", layout="wide")

st.navigation(
    [
        st.Page("paginas/painel.py", title="Painel", icon=":material/bar_chart:"),
        st.Page("paginas/conversa.py", title="Conversa", icon=":material/forum:"),
    ]
).run()
