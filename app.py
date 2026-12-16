
import streamlit as st

st.set_page_config(page_title="Yeşil Çubuk Testi", layout="wide")

st.title("⚽ Canlı Maç Gol Olasılığı")

def yesil_cubuk(baslik, oran):
    oran = max(0, min(100, int(oran)))

    st.write(f"**{baslik}: %{oran}**")

    st.markdown(
        f"""
        <div style="background:#333; width:100%; height:25px; border-radius:15px;">
            <div style="background:#00cc44; width:{oran}%; height:25px; border-radius:15px;">
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

yesil_cubuk("Ev sahibi gol atar", 75)
yesil_cubuk("Deplasman gol atar", 45)
yesil_cubuk("Maçta bir gol daha olur", 80)
