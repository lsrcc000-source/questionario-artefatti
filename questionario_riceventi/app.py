import streamlit as st
from supabase import create_client

st.set_page_config(page_title="Questionario", page_icon=None)
st.title("Questionario di valutazione")
st.write("Indica il tuo grado di accordo con ciascuna affermazione.")

scala = {
    1: "1 – Per niente d'accordo",
    2: "2 – Poco d'accordo",
    3: "3 – Né d'accordo né in disaccordo",
    4: "4 – Abbastanza d'accordo",
    5: "5 – Completamente d'accordo",
}

if st.session_state.get("inviato", False):
    st.success("Risposte registrate. Grazie per la partecipazione!")
    st.stop()

with st.form("questionario"):
    artefatto = st.radio(
        "Sto guardando l'artefatto:",
        options=["A", "B", "C"], index=None, horizontal=True,
    )
    q1 = st.radio(
        "1. Il messaggio centrale dell’artefatto è immediatamente comprensibile.",
        options=list(scala), format_func=scala.get, index=None,
    )
    q2 = st.radio(
        "2. La posizione assunta dal gruppo rispetto alla questione geografica emerge chiaramente.",
        options=list(scala), format_func=scala.get, index=None,
    )
    invia = st.form_submit_button("Invia risposte")

if invia:
    if artefatto is None or q1 is None or q2 is None:
        st.warning("Seleziona un artefatto e rispondi a entrambe le domande.")
    else:
        try:
            supabase = create_client(
                st.secrets["SUPABASE_URL"],
                st.secrets["SUPABASE_KEY"],
            )
            supabase.table("risposte").insert({"artefatto": artefatto, "q1": q1, "q2": q2}).execute()
        except Exception:
            st.error("Salvataggio non confermato. Contatta il responsabile del questionario.")
        else:
            st.session_state["inviato"] = True
            st.rerun()
