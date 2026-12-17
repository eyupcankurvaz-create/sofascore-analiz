import streamlit as st
import requests
import html
import textwrap
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from streamlit_autorefresh import st_autorefresh

# =====================================================
# GOL RADAR AYARLARI
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH_SECONDS = 60
MAX_WORKERS = 4

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #f1f5fb;
}
.block-container {
    max-width: 1600px;
    padding-top: 1rem;
    padding-bottom: 2rem;
}
header, footer {
    visibility: hidden;
}
h1 {
    font-size: 30px !important;
