import streamlit as st
import requests
import time
import math
from datetime import datetime

# =====================================================
# MATCH IQ - LIVE FOOTBALL ANALYSIS
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------- DESIGN ------------------------

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: #ffffff;
}
.block-container {max-width:1800px;padding:1.5rem 2rem 2rem;}
header[data-testid="stHeader"] {background:transparent;}
section[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#14243c,#171a32);
    border-right:1px solid #334b70;
}
h1,h2,h3,p,label {color:#f4f7ff !important;}
.brand {font-size:35px;font-weight:950;letter-spacing:2px;}
.brand span {color:#39d6c4;}
.subtitle {color:#8fa8ca;font-size:12px;letter-spacing:2px;}
.section-heading {
    font-size:20px;font-weight:850;margin:20px 0 10px;color:#e7efff;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;border-radius:16px;
    box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetric"] {padding:5px 3px;}
div[data-testid="stMetricLabel"] {color:#a9bfdc !important;font-weight:800;}
div[data-testid="stMetricValue"] {color:#ffffff !important;font-weight:900;}
div[data-testid="stSelectbox"] > div > div {
