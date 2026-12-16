
import streamlit as st
import requests
import math

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://v3.football.api-sports.io"
API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

st.title("⚽ CANLI MAÇ ANALİZİ")
st.caption("Canlı maç gol olasılığı ve takım değerlendirmesi")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = None


@st.cache_data(ttl=30)
def get_live_matches():
    response = requests.get(
        f"{BASE_URL}/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


@st.cache_data(ttl=30)
def get_match_statistics(fixture_id):
    response = requests.get(
        f"{BASE_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


def get_stat(stats, team_index, stat_name):
    try:
        for item in stats[team_index].get("statistics", []):
            if item.get("type") == stat_name:
                value = item.get("value")

                if value is None:
                    return 0

                if isinstance(value, str):
                    value = value.replace("%", "")

                return float(value)
    except (IndexError, TypeError, ValueError):
        return 0

    return 0


def calculate_goal_chance(stats, minute, team_index):
    shots = get_stat(stats, team_index, "Total Shots")
    shots_on_target = get_stat(stats, team_index, "Shots on Goal")
    corners = get_stat(stats, team_index, "Corner Kicks")

    remaining_minutes = max(0, 95 - minute)

    pressure = (
        shots * 0.025
        + shots_on_target * 0.09
        + corners * 0.025
    )

    rate = pressure * remaining_minutes / 45 * 0.10

    probability = 1 - math.exp(-rate)

    return max(0, min(1, probability))


# Maçları getir
try:
    matches = get_live_matches()
except Exception as error:
    st.error(f"Canlı maç verileri alınamadı: {error}")
    st.stop()


if not matches:
    st.warning("Şu anda canlı maç bulunmuyor.")
    if st.button("Maçları tekrar kontrol et"):
        get_live_matches.clear()
        st.rerun()
    st.stop()


# Maç listesini hazırla
match_options = {}

for match in matches:
    fixture_id = match["fixture"]["id"]

    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]

    home_score = match["goals"]["home"]
    away_score = match["goals"]["away"]

    home_score = home_score if home_score is not None else 0
    away_score = away_score if away_score is not None else 0

    minute = match["fixture"]["status"]["elapsed"]
    minute = minute if minute is not None else 0

    league = match["league"]["name"]

    match_options[fixture_id] = (
        f"{home} {home_score}-{away_score} {away} "
        f"| {minute}' | {league}"
    )


fixture_ids = list(match_options.keys())


# Seçilen maç artık listede yoksa ilk maçı seç
if st.session_state.selected_fixture_id not in fixture_ids:
    st.session_state.selected_fixture_id = fixture_ids[0]


selected_id = st.selectbox(
    "📺 Canlı maç seç",
    options=fixture_ids,
    index=fixture_ids.index(st.session_state.selected_fixture_id),
    format_func=lambda fixture_id: match_options[fixture_id],
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id


# Seçilen maç bilgileri
selected_match = next(
    match for match in matches
    if match["fixture"]["id"] == selected_id
)

home = selected_match["teams"]["home"]["name"]
away = selected_match["teams"]["away"]["name"]

home_score = selected_match["goals"]["home"]
away_score = selected_match["goals"]["away"]

home_score = home_score if home_score is not None else 0
away_score = away_score if away_score is not None else 0

minute = selected_match["fixture"]["status"]["elapsed"]
minute = minute if minute is not None else 0


st.divider()

st.subheader(f"{home}  {home_score} - {away_score}  {away}")
st.write(f"⏱️ Maç dakikası: {minute}'")


# İstatistikleri al
try:
    stats = get_match_statistics(selected_id)
except Exception as error:
    st.error(f"Maç istatistikleri alınamadı: {error}")
    st.stop()


if len(stats) < 2:
    st.warning("Bu maç için henüz yeterli istatistik verisi gelmedi.")
    st.stop()


# İstatistikler mevcut mu?
home_shots = get_stat(stats, 0, "Total Shots")
away_shots = get_stat(stats, 1, "Total Shots")

home_target = get_stat(stats, 0, "Shots on Goal")
away_target = get_stat(stats, 1, "Shots on Goal")

if home_shots == 0 and away_shots == 0:
    st.warning("Bu maçın istatistikleri henüz sağlayıcı tarafından paylaşılmamış.")
    st.stop()


# Olasılık hesaplamaları
home_chance = calculate_goal_chance(stats, minute, 0)
away_chance = calculate_goal_chance(stats, minute, 1)

match_chance = 1 - (
    (1 - home_chance) * (1 - away_chance)
)


# Ekran
st.divider()
st.subheader("⚽ GOL OLASILIKLARI")

col1, col2, col3 = st.columns(3)

col1.metric(
    f"{home} gol atar",
    f"%{round(home_chance * 100)}"
)

col2.metric(
    f"{away} gol atar",
    f"%{round(away_chance * 100)}"
)

col3.metric(
    "Maçta bir gol daha",
    f"%{round(match_chance * 100)}"
)


# Takım değerlendirmesi
st.divider()
st.subheader("🔎 MAÇ ANALİZİ")

if home_chance > away_chance:
    st.info(f"{home} mevcut istatistiklere göre gol atmaya daha yakın.")
elif away_chance > home_chance:
    st.info(f"{away} mevcut istatistiklere göre gol atmaya daha yakın.")
else:
    st.info("İki takımın tahmini gol ihtimali birbirine yakın.")


# Kısa maç yorumu
if minute >= 90:
    st.warning("Maçın son dakikaları. Kalan süre nedeniyle tahminler değişebilir.")
elif home_target + away_target >= 8:
    st.info("Maçta isabetli şut sayısı yüksek. Hücum etkinliği dikkat çekiyor.")
elif home_shots + away_shots <= 5:
    st.info("Şu ana kadar hücum üretimi düşük görünüyor.")
else:
    st.info("Maçın hücum verileri takip edilmeli.")


st.caption(
    "Önemli: Yüzdeler basit bir istatistiksel tahmindir. "
    "Gerçek xG değildir ve kesin gol veya bahis olasılığı anlamına gelmez."
)


# Manuel yenileme
st.divider()

if st.button("🔄 Maç verilerini yenile", use_container_width=True):
    get_live_matches.clear()
    get_match_statistics.clear()
    st.rerun()
