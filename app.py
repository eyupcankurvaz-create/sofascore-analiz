
import streamlit as st
import requests
import math
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE = "https://v3.football.api-sports.io"
API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
HEADERS = {"x-apisports-key": API_KEY}

st.title("⚽ CANLI MAÇ GOL ANALİZİ")
st.caption("Canlı maç seç • Gol olasılıklarını yeşil çubuklarla takip et")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

# Seçilen maçın kimliğini oturum boyunca koru
if "selected_fixture" not in st.session_state:
    st.session_state.selected_fixture = None

# Otomatik yenileme
st_autorefresh(interval=30000, key="live_refresh")

@st.cache_data(ttl=20)
def get_live_matches():
    r = requests.get(
        BASE + "/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    r.raise_for_status()
    return r.json().get("response", [])

@st.cache_data(ttl=20)
def get_match_stats(fixture_id):
    r = requests.get(
        BASE + "/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    r.raise_for_status()
    return r.json().get("response", [])

def get_stat(stats, index, name):
    try:
        for item in stats[index].get("statistics", []):
            if item.get("type") == name:
                value = item.get("value")
                if value is None:
                    return 0
                if isinstance(value, str):
                    value = value.replace("%", "")
                return float(value)
    except (IndexError, TypeError, ValueError, KeyError):
        pass
    return 0

def green_bar(label, probability):
    percent = max(0, min(100, round(probability * 100)))
    st.write(f"**{label} — %{percent}**")
    st.markdown(
        f"""
        <div style="background:#333; width:100%; height:25px; border-radius:15px; overflow:hidden;">
            <div style="background:#00cc44; width:{percent}%; height:25px; border-radius:15px;"></div>
        </div>
        """,
        unsafe_allow_html=True
    )

def calculate_probability(stats, minute, index):
    shots = get_stat(stats, index, "Total Shots")
    shots_on_target = get_stat(stats, index, "Shots on Goal")
    corners = get_stat(stats, index, "Corner Kicks")

    remaining = max(0, 95 - minute)
    pressure = shots * 0.025 + shots_on_target * 0.09 + corners * 0.025
    rate = pressure * remaining / 45 * 0.10

    return max(0, min(1, 1 - math.exp(-rate)))

# Canlı maçları getir
try:
    matches = get_live_matches()
except Exception as e:
    st.error(f"Canlı maç verisi alınamadı: {e}")
    st.stop()

if not matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

# Maç seçeneklerini hazırla
match_options = {}

for match in matches:
    fixture_id = match["fixture"]["id"]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    home_score = match["goals"]["home"]
    away_score = match["goals"]["away"]
    minute = match["fixture"]["status"]["elapsed"] or 0
    league = match["league"]["name"]

    label = (
        f"{home} {home_score}-{away_score} {away} "
        f"| {minute}' | {league}"
    )
    match_options[label] = fixture_id

# Önceden seçilmiş maç hâlâ canlıysa seçimi koru
available_ids = list(match_options.values())

if st.session_state.selected_fixture not in available_ids:
    st.session_state.selected_fixture = available_ids[0]

current_label = next(
    label for label, fixture_id in match_options.items()
    if fixture_id == st.session_state.selected_fixture
)

labels = list(match_options.keys())
selected_label = st.selectbox(
    "📺 Analiz etmek istediğin canlı maçı seç:",
    labels,
    index=labels.index(current_label),
    key="match_selector"
)

selected_fixture = match_options[selected_label]
st.session_state.selected_fixture = selected_fixture

# Seçilen maçın güncel bilgilerini al
match = next(
    m for m in matches
    if m["fixture"]["id"] == selected_fixture
)

home = match["teams"]["home"]["name"]
away = match["teams"]["away"]["name"]
home_score = match["goals"]["home"] or 0
away_score = match["goals"]["away"] or 0
minute = match["fixture"]["status"]["elapsed"] or 0

st.divider()
st.subheader(f"{home}  {home_score} - {away_score}  {away}")
st.write(f"**Maç dakikası: {minute}'**")

# İstatistikleri getir
try:
    stats = get_match_stats(selected_fixture)
except Exception as e:
    st.error(f"Maç istatistikleri alınamadı: {e}")
    st.stop()

if len(stats) < 2:
    st.warning("Bu maçın istatistikleri henüz API tarafından sağlanmıyor.")
    st.stop()

# Olasılıkları hesapla
home_probability = calculate_probability(stats, minute, 0)
away_probability = calculate_probability(stats, minute, 1)

match_probability = (
    1 - (1 - home_probability) * (1 - away_probability)
)

st.divider()
st.subheader("🟢 TAKIMLARIN GOL İHTİMALİ")

left, right = st.columns(2)

with left:
    green_bar(home + " gol atar", home_probability)

with right:
    green_bar(away + " gol atar", away_probability)

st.divider()
st.subheader("⚽ MAÇTA BİR GOL DAHA OLUR MU?")
green_bar("Kalan sürede en az bir gol", match_probability)

st.divider()
st.caption(
    "Tahminler mevcut maç istatistiklerinden üretilen basit matematiksel "
    "tahminlerdir. Gerçek xG veya garanti edilmiş bahis olasılığı değildir."
)
