
import streamlit as st

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: white;
}
h1 {
    color: #45e0a1;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ GOL RADAR")
st.caption("CANLI MAÇ ANALİZ SİSTEMİ")

st.success("GOL RADAR başarıyla çalışıyor!")

st.info("Canlı maç analiz sistemi hazırlanıyor.")
