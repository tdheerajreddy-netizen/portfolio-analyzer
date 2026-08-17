import streamlit as st

from utils.llm_agent import ask_groq, groq_available


def render(context: str) -> None:
    st.subheader("Ask your AI analyst")
    st.caption("Your uploaded history, current holdings, and calculated performance are sent as context to Groq.")
    if not groq_available():
        st.info("Add `GROQ_API_KEY` to `.env` and restart the app to enable chat.")
        return
    for message in st.session_state.setdefault("chat_messages", []):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    prompt = st.chat_input("e.g., Summarize my historical trading performance")
    if prompt:
        st.session_state["chat_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Reviewing your portfolio..."):
                try:
                    answer = ask_groq(st.session_state["chat_messages"], context)
                except Exception as exc:
                    answer = f"I couldn't complete that analysis: {exc}"
                st.markdown(answer)
        st.session_state["chat_messages"].append({"role": "assistant", "content": answer})
