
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
.block-container {
    max-width: 1500px;
    padding-top: 2rem;
}
h1 {
    color: #45e0a1;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ GOL RADAR")

st.caption("CANLI MAÇ ANALİZ SİSTEMİ")

st.success("Uygulama başarıyla başlatıldı.")

st.info("""
GOL RADAR hazırlanıyor.

• Canlı maç tarama
• Otomatik en iyi 4 maç
• Takım baskı analizi
• Gol tehdidi değerlendirmesi
• 60 saniyelik otomatik yenileme
""")
