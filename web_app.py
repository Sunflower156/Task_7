"""Етап 6. Вебінтерфейс. Запуск: streamlit run web_app.py"""
import streamlit as st

from step4_retrieve import Retriever
from step5_generate import answer

ALL = "усі"


@st.cache_resource
def load_retriever():
    return Retriever()


st.title("RAG-асистент OWASP Cheat Sheet Series")
st.caption("Матеріал: OWASP Cheat Sheet Series, © OWASP Foundation, ліцензія CC BY-SA 4.0.")
retriever = load_retriever()
doc = st.sidebar.selectbox("Шпаргалка", [ALL] + sorted(retriever.docs))
history = st.session_state.setdefault("history", [])
for role, content in history:
    st.chat_message(role).markdown(content)

if question := st.chat_input("Запитайте, як захистити застосунок"):
    st.chat_message("user").markdown(question)
    with st.spinner("Шукаю та генерую відповідь..."):
        hits = retriever.search(question, doc=None if doc == ALL else doc)
        result = answer(question, retriever, hits)
    reply = result["answer"]
    if result["sources"]:
        reply += "\n\n**Джерела:**\n" + "\n".join(
            f"- \\[{s['n']}\\] [{s['title']}]({s['url']})" for s in result["sources"])
    with st.chat_message("assistant"):
        st.markdown(reply)
        for warning in result["warnings"]:
            st.warning(warning)
        with st.expander("Знайдені фрагменти"):
            for number, hit in enumerate(result["hits"], 1):
                st.text(f"[{number}] {hit['text'][:700]}")
    history += [("user", question), ("assistant", reply)]
