
import math
from datetime import datetime

import requests
import streamlit as st

# =====================================================
# MATCH IQ - SONRAKI GOL RADARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
)

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: white;
}
.block-container {max-width:1800px;padding:1.2rem 2rem 2rem;}
.brand {font-size:35px;font-weight:950;letter-spacing:2px;}
.brand span {color:#39d6c4;}
.subtitle {color:#8fa8ca;font-size:12px;letter-spacing:2px;}
.section-heading {font-size:21px;font-weight:900;margin:22px 0 8px;color:#e7efff;}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;border-radius:16px;box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetricLabel"] {color:#a9bfdc !important;font-weight:800;}
div[data-testid="stMetricValue"] {color:white !important;font-weight:900;}
.footer-text {color:#8da6c5;text-align:center;font-size:11px;padding:18px 4px;}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Cloud → Settings → Secrets bölümünü kontrol et.")
    st.stop()
