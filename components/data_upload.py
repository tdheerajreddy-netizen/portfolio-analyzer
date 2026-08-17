import streamlit as st


def render() -> None:
    st.subheader("Upload transaction history")
    st.caption("Upload a CSV of buys and sells. Manual transaction entry is intentionally disabled.")
    uploaded = st.file_uploader("Transaction CSV", type=["csv"], label_visibility="collapsed")
    if uploaded:
        st.session_state["uploaded_file"] = uploaded.getvalue()
        st.session_state["uploaded_name"] = uploaded.name
    if st.session_state.get("display_transactions") is not None:
        st.success(f"Loaded {st.session_state.get('uploaded_name', 'transaction CSV')}")
        st.dataframe(st.session_state["display_transactions"], use_container_width=True, hide_index=True)
    else:
        st.info("Choose your CSV to begin.")
