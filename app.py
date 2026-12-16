
import streamlit as st
import requests
import math
import pandas as pd
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Canlı Maç Analizi", page_icon="⚽", layout="wide")

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Canlı maçları takip et • Gol olasılıklarını yeşil çubuklarla gör")

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}
BASE_URL = "https://v3.football.api-sports.io"

st_autorefresh(interval=30000, key="refresh")

@st.cache_data(ttl=20)
def get_live_matches():
    response = requests.get(
        f"{BASE_URL}/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    response.raise_for_status()
    return response.json().get("response", [])

@st.cache_data(ttl=20)
def get_statistics(fixture_id):
    response = requests.get(
        f"{BASE_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    response.raise_for_status()
    return response.json().get("response", [])

def get_stat(stats, team_index, stat_name):
    try:
        for item in stats[team_index].get("statistics", []):
            if item.get("type") == stat_name:
                value = item.get("value")
                if value is None:
                    return 0
                if isinstance(value, str) and "%" in value:
                    return float(value.replace("%", ""))
                return float(value)
    except (IndexError, TypeError, ValueError):
        pass
    return 0

def clamp(value):
    return max(0.0, min(1.0, float(value)))

def show_bar(label, probability):
    probability = clamp(probability)
    percent = round(probability * 100)

    st.write(f"**{label} — %{percent}**")
    st.progress(probability)
    st.caption("Tahmini olasılık; kesin sonuç değildir.")

def estimate_goal_probability(stats, minute, current_score, team_index=None):
    shots = get_stat(stats, team_index or 0, "Total Shots")
    on_target = get_stat(stats, team_index or 0, "Shots on Goal")
    corners = get_stat(stats, team_index or 0, "Corner Kicks")

    remaining = max(0, 95 - minute)
    pressure = (shots * 0.025) + (on_target * 0.09) + (corners * 0.025)
    rate = max(0.015, pressure * (remaining / 45) * 0.10)

    return clamp(1 - math.exp(-rate))

try:
    matches = get_live_matches()
except Exception as e:
    st.error(f"Canlı maç verisi alınamadı: {e}")
    st.stop()

if not matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

options = {}
for match in matches:
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    score = f'{match["goals"]["home"]} - {match["goals"]["away"]}'
    minute = match["fixture"]["status"].get("elapsed") or 0
    label = f"{home} {score} {away} | {minute}'"
    options[label] = match

selected = st.selectbox("Canlı maç seç", list(options.keys()))
match = options[selected]

fixture_id = match["fixture"]["id"]
home = match["teams"]["home"]["name"]
away = match["teams"]["away"]["name"]
home_score = match["goals"]["home"] or 0
away_score = match["goals"]["away"] or 0
minute = match["fixture"]["status"].get("elapsed") or 0

st.divider()
st.subheader(f"{home}  {home_score} - {away_score}  {away}")
st.write(f"**Maç dakikası: {minute}'**")

try:
    stats = get_statistics(fixture_id)
except Exception as e:
    st.error(f"Maç verileri alınamadı: {e}")
    st.stop()

if len(stats) < 2:
    st.warning("Bu maç için henüz yeterli istatistik verisi gelmedi. Olasılıklar hesaplanamıyor.")
    st.stop()

home_goal = estimate_goal_probability(stats, minute, home_score, 0)
away_goal = estimate_goal_probability(stats, minute, away_score, 1)

total_goal = clamp(1 - (1 - home_goal) * (1 - away_goal))

st.divider()
st.subheader("🟢 Gol olasılıkları")

col1, col2 = st.columns(2)

with col1:
    show_bar(f"{home} gol atar", home_goal)

with col2:
    show_bar(f"{away} gol atar", away_goal)

st.divider()
st.subheader("⏱️ Maçın kalanında gol")

show_bar("En az 1 gol daha olur", total_goal)

st.divider()
st.subheader("📊 Genel değerlendirme")

if total_goal >= 0.65:
    st.success("Gol ihtimali yüksek görünüyor.")
elif total_goal >= 0.35:
    st.info("Gol ihtimali orta seviyede.")
else:
    st.warning("Gol ihtimali düşük görünüyor.")

st.caption(
    "Not: Bu göstergeler mevcut maç istatistiklerinden üretilen basit tahminlerdir. "
    "Gerçek xG veya doğrulanmış bahis olasılığı değildir. Veri eksikse tahmin güvenilirliği düşer."
)
