
import os
import requests
import streamlit as st
import pandas as pd
from datetime import datetime

# --------------------------------------------------
# SAYFA AYARLARI
# --------------------------------------------------
st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://footballdata.io/api/v1"
CACHE_SECONDS = 60

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Canlı maçları seç, takım baskısını ve gol tehdidini incele.")

# --------------------------------------------------
# API ANAHTARI
# --------------------------------------------------
try:
    API_KEY = st.secrets.get("FOOTBALLDATA_API_KEY", "")
except Exception:
    API_KEY = os.getenv("FOOTBALLDATA_API_KEY", "")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümüne FOOTBALLDATA_API_KEY eklemelisin.")
    st.stop()

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}

# --------------------------------------------------
# API İSTEKLERİ
# --------------------------------------------------
@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def api_get(endpoint):
    url = BASE_URL + endpoint

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )

        try:
            payload = response.json()
        except Exception:
            payload = {"raw_response": response.text[:3000]}

        return {
            "status": response.status_code,
            "payload": payload,
            "error": None
        }

    except requests.exceptions.RequestException as e:
        return {
            "status": 0,
            "payload": {},
            "error": str(e)
        }


def extract_matches(payload):
    if isinstance(payload, list):
        return payload

    if not isinstance(payload, dict):
        return []

    data = payload.get("data", payload)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("matches", "fixtures", "results"):
            value = data.get(key)
            if isinstance(value, list):
                return value

    return []


def get_team_name(team):
    if isinstance(team, dict):
        return (
            team.get("team_name")
            or team.get("name")
            or team.get("short_name")
            or "Bilinmeyen takım"
        )

    if isinstance(team, str):
        return team

    return "Bilinmeyen takım"


def get_match_id(match):
    return (
        match.get("match_id")
        or match.get("fixture_id")
        or match.get("id")
    )


def get_status(match):
    return str(
        match.get("status")
        or match.get("fixture_status")
        or ""
    ).lower()


def get_minute(match):
    minute = match.get("minute")

    if minute is None:
        minute = match.get("elapsed")

    if isinstance(minute, dict):
        minute = minute.get("elapsed")

    return minute if minute is not None else "?"


def get_score(match):
    score = match.get("score", {})

    if isinstance(score, dict):
        home = score.get("home", 0)
        away = score.get("away", 0)
    else:
        home, away = 0, 0

    return home, away


def get_league(match):
    league = match.get("league", {})

    if isinstance(league, dict):
        return (
            league.get("name")
            or league.get("league_name")
            or "Lig bilgisi yok"
        )

    if isinstance(league, str):
        return league

    return match.get("competition_name", "Lig bilgisi yok")


def is_live(match):
    status = get_status(match)

    live_words = (
        "live", "in_play", "inplay", "1h", "2h",
        "half_time", "halftime", "ht", "extra_time",
        "first_half", "second_half", "playing"
    )

    return any(word in status for word in live_words)


# --------------------------------------------------
# MAÇ İSTATİSTİKLERİ
# --------------------------------------------------
@st.cache_data(ttl=30, show_spinner=False)
def get_match_stats(match_id):
    if not match_id:
        return {}

    result = api_get(f"/matches/{match_id}/stats")

    if result["status"] != 200:
        return {}

    payload = result["payload"]
    data = payload.get("data", payload) if isinstance(payload, dict) else {}

    if isinstance(data, dict):
        return data.get("stats", data)

    return {}


def number(value):
    try:
        if value is None:
            return 0.0

        if isinstance(value, str):
            value = value.replace("%", "").replace(",", ".")

        return float(value)
    except Exception:
        return 0.0


def stat_value(stats, key, side):
    value = stats.get(key, {})

    if isinstance(value, dict):
        return number(value.get(side, 0))

    return 0.0


def calculate_pressure(stats, side):
    """
    Bu değer gerçek gol olasılığı değildir.
    Mevcut istatistiklerden üretilen yaklaşık baskı endeksidir.
    """

    shots = stat_value(stats, "shots", side)
    shots_on_target = stat_value(stats, "shots_on_target", side)
    corners = stat_value(stats, "corners", side)
    possession = stat_value(stats, "possession", side)
    dangerous_attacks = stat_value(stats, "dangerous_attacks", side)
    xg = stat_value(stats, "xg", side)

    score = (
        shots * 2.0
        + shots_on_target * 5.0
        + corners * 1.5
        + possession * 0.12
        + dangerous_attacks * 0.35
        + xg * 12.0
    )

    return min(100, round(score, 1))


def get_pressure_comment(home_pressure, away_pressure):
    difference = home_pressure - away_pressure

    if abs(difference) < 5:
        return "İki takımın baskı seviyesi birbirine yakın."

    if difference > 0:
        return "Ev sahibi takım daha baskılı görünüyor."

    return "Deplasman takımı daha baskılı görünüyor."


# --------------------------------------------------
# ÜST KONTROLLER
# --------------------------------------------------
col1, col2 = st.columns([1, 1])

with col1:
    if st.button("🔄 Maçları yenile", use_container_width=True):
        api_get.clear()
        get_match_stats.clear()
        st.rerun()

with col2:
    st.write("Otomatik veri önbelleği: 60 saniye")

# --------------------------------------------------
# CANLI VE BUGÜNÜN MAÇLARI
# --------------------------------------------------
live_result = api_get("/fixtures/live")
today_result = api_get("/fixtures/today")

live_payload = live_result["payload"]
today_payload = today_result["payload"]

live_matches = extract_matches(live_payload)
today_matches = extract_matches(today_payload)

# Canlı uç noktası boşsa bugünün maçları içinden canlıları ayıkla.
if not live_matches:
    live_matches = [m for m in today_matches if is_live(m)]

# Aynı maçları iki kere gösterme.
all_matches = []
seen_ids = set()

for match in live_matches:
    match_id = get_match_id(match)

    if match_id is None:
        all_matches.append(match)
    elif match_id not in seen_ids:
        seen_ids.add(match_id)
        all_matches.append(match)

# --------------------------------------------------
# API DURUMU
# --------------------------------------------------
st.subheader("📡 API bağlantı durumu")

a, b, c = st.columns(3)

a.metric("Canlı API", f"HTTP {live_result['status']}")
b.metric("Bugünün maçları", f"HTTP {today_result['status']}")
c.metric("Bulunan canlı maç", len(all_matches))

if live_result["error"]:
    st.error("Canlı maç isteği: " + live_result["error"])

if today_result["error"]:
    st.error("Bugünün maçları isteği: " + today_result["error"])

if live_result["status"] in (401, 403):
    st.error("API anahtarı geçersiz veya bu isteğe erişim izni yok.")
elif live_result["status"] == 429:
    st.error("API kullanım limitine ulaşılmış olabilir.")

# --------------------------------------------------
# MAÇ SEÇİMİ
# --------------------------------------------------
st.divider()
st.subheader("⚽ Canlı maç seçimi")

if not all_matches:
    st.warning("API şu anda canlı maç döndürmüyor.")
    st.info(
        "Bağlantı çalışıyor olsa bile API boş maç listesi döndürebilir. "
        "Aşağıdaki ham yanıt bölümünden API'nin gönderdiği veriyi kontrol edebilirsin."
    )
    st.stop()

match_options = {}

for index, match in enumerate(all_matches):
    home = get_team_name(match.get("home_team"))
    away = get_team_name(match.get("away_team"))
    home_score, away_score = get_score(match)
    minute = get_minute(match)
    league = get_league(match)
    match_id = get_match_id(match)

    label = (
        f"{home} {home_score}-{away_score} {away} "
        f"| {minute}' | {league}"
    )

    # Aynı isimli maçların seçeneklerini ayırt et.
    if label in match_options:
        label += f" | ID: {match_id or index}"

    match_options[label] = match

selected_label = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(match_options.keys()),
    key="selected_match"
)

selected_match = match_options[selected_label]
selected_id = get_match_id(selected_match)

home_name = get_team_name(selected_match.get("home_team"))
away_name = get_team_name(selected_match.get("away_team"))
home_score, away_score = get_score(selected_match)
minute = get_minute(selected_match)

st.divider()

# --------------------------------------------------
# SEÇİLEN MAÇ
# --------------------------------------------------
st.subheader(f"🏟️ {home_name} - {away_name}")

x, y, z = st.columns(3)

x.metric("Skor", f"{home_score} - {away_score}")
y.metric("Dakika", f"{minute}'")
z.metric("Lig", get_league(selected_match))

# --------------------------------------------------
# İSTATİSTİKLER VE BASKI ANALİZİ
# --------------------------------------------------
if not selected_id:
    st.warning("Bu maçın ID bilgisi API yanıtında bulunamadı.")
    st.stop()

with st.spinner("Maç istatistikleri alınıyor..."):
    stats = get_match_stats(selected_id)

if not stats:
    st.warning(
        "Bu maç için henüz istatistik verisi alınamadı. "
        "API bu maçın istatistiklerini sağlamıyor olabilir."
    )
    st.stop()

home_pressure = calculate_pressure(stats, "home")
away_pressure = calculate_pressure(stats, "away")

st.subheader("📊 Takım baskısı ve gol tehdidi")

p1, p2 = st.columns(2)

with p1:
    st.markdown(f"### 🏠 {home_name}")
    st.metric("Baskı endeksi", f"{home_pressure}/100")
    st.progress(int(home_pressure))

with p2:
    st.markdown(f"### ✈️ {away_name}")
    st.metric("Baskı endeksi", f"{away_pressure}/100")
    st.progress(int(away_pressure))

st.info(get_pressure_comment(home_pressure, away_pressure))

# --------------------------------------------------
# GOL TEHDİDİ YORUMU
# --------------------------------------------------
st.subheader("🎯 Gol tehdidi değerlendirmesi")

difference = abs(home_pressure - away_pressure)

if difference < 5:
    st.write("İki takımın baskı endeksi birbirine yakın. Belirgin bir üstünlük görünmüyor.")
elif home_pressure > away_pressure:
    st.write(f"**{home_name}** istatistiklere göre daha fazla baskı kuruyor.")
else:
    st.write(f"**{away_name}** istatistiklere göre daha fazla baskı kuruyor.")

st.caption(
    "Baskı endeksi; API'nin sağladığı şut, isabetli şut, korner, "
    "topa sahip olma, tehlikeli atak ve xG verilerinden oluşturulan "
    "yaklaşık bir göstergedir. Gerçek gol olasılığı veya bahis garantisi değildir."
)

# --------------------------------------------------
# HAM VERİ VE TEŞHİS
# --------------------------------------------------
with st.expander("🔍 API'den gelen ham veriyi göster"):
    st.write("CANLI MAÇ YANITI")
    st.json(live_payload)

    st.write("BUGÜNÜN MAÇLARI YANITI")
    st.json(today_payload)

    st.write("SEÇİLEN MAÇIN İSTATİSTİKLERİ")
    st.json(stats)

st.caption(
    "Son kontrol: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S")
)
