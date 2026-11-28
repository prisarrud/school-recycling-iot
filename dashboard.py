import streamlit as st

st.set_page_config(page_title="Coleta seletiva inteligente")
st.title("Coleta seletiva inteligente em escolas públicas")
st.write(
    "Este painel ajuda a equipe da escola a decidir qual coletor esvaziar primeiro, "
    "com base nas leituras dos sensores virtuais e nas previsões de lotação."
)
st.info("As leituras da demonstração são armazenadas no PostgreSQL.")
