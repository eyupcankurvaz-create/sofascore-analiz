
import streamlit as st
import requests
import math

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ CANLI MAÇ ANALİZİ")
st.caption("Canlı maçları seç ve gol ihtimallerini takip et")

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
BASE = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

if "selected_fixture" not in st.session_state:
    st.session_state.selected_fixture = None

@st.cache_data(ttl=20)
def get_matches():
    response = requests.get(
        BASE + "/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    response.raise_for_status()
    return response.json().get("response", [])

@st.cache_data(ttl=20)
def get_stats(fixture_id):
    response = requests.get(
        BASE + "/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    response.raise_for_status()
    return response.json().get("response", [])

def stat_value(stats, index, name):
    try:
        for item in stats[index]["statistics"]:
            if item["type"] == name:
                value = item["value"]
                if value is None:
                    return 0
                if isinstance(value, str):
                    value = value.replace("%", "")
                return float(value)
    except (IndexError, KeyError, TypeError, ValueError):
        pass
    return 0

def goal_probability(stats, minute, index):
    shots = stat_value(stats, index, "Total Shots")
    on_target = stat_value(stats, index, "Shots on Goal")
    corners = stat_value(stats, index, "Corner Kicks")

    remaining = max(0, 95 - minute)
    pressure = shots * 0.025 + on_target * 0.09 + corners * 0.025
    rate = pressure * remaining / 45 * 0.10

    return max(0, min(1, 1 - math.exp(-rate)))

try:
    matches = get_matches()
except Exception as e:
    st.error(f"Canlı maçlar alınamadı: {e}")
    st.stop()

if not matches:
    st.warning("Şu anda canlı maç bulunmuyor.")
    st.stop()

match_data = {}

for match in matches:
    fixture_id = match["fixture"]["id"]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    home_score = match["goals"]["home"] or 0
    away_score = match["goals"]["away"] or 0
    minute = match["fixture"]["status"]["elapsed"] or 0
    league = match["league"]["name"]

    match_data[fixture_id] = (
        f"{home} {home_score}-{away_score} {away} | "
        f"{minute}' | {league}"
    )

ids = list(match_data.keys())

if st.session_state.selected_fixture not in ids:
    st.session_state.selected_fixture = ids[0]

selected_id = st.selectbox(
    "📺 Canlı maç seç",
    options=ids,
    format_func=lambda x: match_data[x],
    key="selected_fixture"
)

selected_match = next(
    match for match in matches
    if match["fixture"]["id"] == selected_id
)

home = selected_match["teams"]["home"]["name"]
away = selected_match["teams"]["away"]["name"]
home_score = selected_match["goals"]["home"] or 0
away_score = selected_match["goals"]["away"] or 0
minute = selected_match["fixture"]["status"]["elapsed"] or 0

st.divider()
st.subheader(f"{home}  {home_score} - {away_score}  {away}")
st.write(f"**Maç dakikası: {minute}'**")

try:
    stats = get_stats(selected_id)
except Exception as e:
    st.error(f"Maç istatistikleri alınamadı: {e}")
    st.stop()

if len(stats) < 2:
    st.warning("Bu maç için henüz yeterli istatistik verisi gelmedi.")
    st.stop()

home_p = goal_probability(stats, minute, 0)
away_p = goal_probability(stats, minute, 1)
match_p = 1 - (1 - home_p) * (1 - away_p)

st.divider()
st.subheader("⚽ GOL OLASILIKLARI")

col1, col2, col3 = st.columns(3)

col1.metric(home + " gol atar", f"%{round(home_p * 100)}")
col2.metric(away + " gol atar", f"%{round(away_p * 100)}")
col3.metric("Maçta bir gol daha", f"%{round(match_p * 100)}")

st.divider()
st.subheader("📊 TAKIM ANALİZİ")

if home_p > away_p:
    st.info(f"{home}, mevcut verilere göre gol atmaya daha yakın görünüyor.")
elif away_p > home_p:
    st.info(f"{away}, mevcut verilere göre gol atmaya daha yakın görünüyor.")
else:
    st.info("İki takımın tahmini gol ihtimali birbirine yakın.")

st.caption(
    "Bu yüzdeler basit istatistiksel tahminlerdir. Gerçek xG veya "
    "garanti edilmiş bahis olasılığı değildir."
)

if st.button("🔄 Maç verilerini yenile"):
    get_matches.clear()
    get_stats.clear()
    st.rerun()
