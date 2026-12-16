
import streamlit as st
import requests
import os
from datetime import datetime

# ==========================================
# SAYFA AYARLARI
# ==========================================

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://api.sportmonks.com/v3/football"

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Canlı maçları seç ve takım baskısını incele.")

# ==========================================
# API ANAHTARI
# ==========================================

try:
    API_TOKEN = st.secrets.get("SPORTMONKS_API_TOKEN", "")
except Exception:
    API_TOKEN = os.getenv("SPORTMONKS_API_TOKEN", "")

if not API_TOKEN:
    st.error(
        "Sportmonks API anahtarı bulunamadı. "
        "Secrets bölümünde SPORTMONKS_API_TOKEN tanımlı olmalı."
    )
    st.stop()

HEADERS = {
    "Authorization": API_TOKEN,
    "Accept": "application/json"
}

# ==========================================
# API İSTEKLERİ
# ==========================================

def api_get(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params or {},
            timeout=20
        )

        try:
            data = response.json()
        except Exception:
            data = {"message": response.text[:1000]}

        return response.status_code, data

    except requests.exceptions.RequestException as error:
        return 0, {"message": str(error)}


@st.cache_data(ttl=30, show_spinner=False)
def get_live_matches():
    status, payload = api_get(
        "/livescores",
        {
            "include": "participants;scores;state;league"
        }
    )

    if status != 200:
        return status, [], payload

    matches = payload.get("data", [])

    if not isinstance(matches, list):
        matches = []

    return status, matches, payload


@st.cache_data(ttl=30, show_spinner=False)
def get_pressure(fixture_id):
    status, payload = api_get(
        f"/fixtures/{fixture_id}",
        {
            "include": "pressure;participants;scores;state;league"
        }
    )

    if status != 200:
        return status, {}, payload

    fixture = payload.get("data", {})

    if not isinstance(fixture, dict):
        fixture = {}

    return status, fixture, payload


# ==========================================
# TAKIM BİLGİLERİ
# ==========================================

def get_participants(match):
    participants = match.get("participants", [])

    if not isinstance(participants, list):
        return []

    return participants


def get_team_names(match):
    participants = get_participants(match)

    home = "Ev sahibi"
    away = "Deplasman"

    for participant in participants:
        name = participant.get("name", "Bilinmeyen takım")
        meta = participant.get("meta", {})
        location = ""

        if isinstance(meta, dict):
            location = str(meta.get("location", "")).lower()

        if location == "home":
            home = name
        elif location == "away":
            away = name

    if home == "Ev sahibi" and len(participants) >= 1:
        home = participants[0].get("name", home)

    if away == "Deplasman" and len(participants) >= 2:
        away = participants[1].get("name", away)

    return home, away


def get_score(match):
    scores = match.get("scores", [])

    home_score = 0
    away_score = 0

    if not isinstance(scores, list):
        return home_score, away_score

    participants = get_participants(match)
    home_id = None
    away_id = None

    for participant in participants:
        meta = participant.get("meta", {})
        location = ""

        if isinstance(meta, dict):
            location = str(meta.get("location", "")).lower()

        if location == "home":
            home_id = participant.get("id")
        elif location == "away":
            away_id = participant.get("id")

    for item in scores:
        if str(item.get("description", "")).upper() != "CURRENT":
            continue

        score_data = item.get("score", {})
        goals = score_data.get("goals", 0) if isinstance(score_data, dict) else 0

        participant_id = item.get("participant_id")

        if participant_id == home_id:
            home_score = goals
        elif participant_id == away_id:
            away_score = goals

    return home_score, away_score


def get_league_name(match):
    league = match.get("league", {})

    if isinstance(league, dict):
        return league.get("name", "Lig bilgisi yok")

    return "Lig bilgisi yok"


def get_match_state(match):
    state = match.get("state", {})

    if isinstance(state, dict):
        return state.get("name", "Canlı")

    return "Canlı"


# ==========================================
# PRESSURE INDEX ANALİZİ
# ==========================================

def analyze_pressure(fixture):
    records = fixture.get("pressure", [])

    if not isinstance(records, list) or not records:
        return None

    participants = get_participants(fixture)

    teams = {}

    for participant in participants:
        teams[participant.get("id")] = participant.get(
            "name", "Bilinmeyen takım"
        )

    valid_records = []

    for record in records:
        try:
            minute = int(record.get("minute", 0))
            value = float(record.get("pressure", 0))
            participant_id = record.get("participant_id")

            if participant_id in teams:
                valid_records.append({
                    "minute": minute,
                    "pressure": value,
                    "participant_id": participant_id
                })
        except (TypeError, ValueError):
            continue

    if not valid_records:
        return None

    latest_minute = max(item["minute"] for item in valid_records)
    start_minute = max(0, latest_minute - 4)

    recent = [
        item for item in valid_records
        if start_minute <= item["minute"] <= latest_minute
    ]

    averages = {}

    for participant_id, team_name in teams.items():
        values = [
            item["pressure"]
            for item in recent
            if item["participant_id"] == participant_id
        ]

        if values:
            averages[participant_id] = sum(values) / len(values)

    if len(averages) < 2:
        return None

    ordered = list(averages.items())

    first_id, first_value = ordered[0]
    second_id, second_value = ordered[1]

    return {
        "minute": latest_minute,
        "first_name": teams[first_id],
        "first_value": round(first_value, 1),
        "second_name": teams[second_id],
        "second_value": round(second_value, 1)
    }


# ==========================================
# YENİLEME
# ==========================================

col1, col2 = st.columns([1, 2])

with col1:
    if st.button("🔄 Maçları yenile", use_container_width=True):
        get_live_matches.clear()
        get_pressure.clear()
        st.rerun()

with col2:
    st.caption("Veriler yaklaşık 30 saniyelik önbellekle yenilenir.")

# ==========================================
# CANLI MAÇLARI GETİR
# ==========================================

with st.spinner("Canlı maçlar yükleniyor..."):
    status, matches, raw_live = get_live_matches()

if status == 401:
    st.error("API anahtarı geçersiz. Sportmonks token bilgini kontrol et.")
    st.stop()

if status == 403:
    st.error(
        "Sportmonks bu isteğe izin vermedi. "
        "Aboneliğinin canlı maç erişimini kontrol et."
    )
    st.stop()

if status == 429:
    st.error("API istek limitine ulaşılmış olabilir.")
    st.stop()

if status != 200:
    st.error(f"API bağlantı hatası. HTTP kodu: {status}")
    with st.expander("Hata ayrıntısı"):
        st.json(raw_live)
    st.stop()

st.metric("Canlı maç sayısı", len(matches))

if not matches:
    st.warning(
        "Sportmonks şu anda hesabının erişebildiği liglerde "
        "canlı maç döndürmüyor."
    )
    with st.expander("API yanıtını kontrol et"):
        st.json(raw_live)
    st.stop()

# ==========================================
# MAÇ SEÇİMİ
# ==========================================

match_options = {}

for match in matches:
    fixture_id = match.get("id")

    if not fixture_id:
        continue

    home, away = get_team_names(match)
    home_score, away_score = get_score(match)
    league = get_league_name(match)

    label = (
        f"{home} {home_score}-{away_score} {away} "
        f"| {league} | ID: {fixture_id}"
    )

    match_options[label] = match

if not match_options:
    st.warning("Maçların kimlik bilgileri alınamadı.")
    st.stop()

selected_label = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(match_options.keys()),
    key="selected_match"
)

selected_match = match_options[selected_label]
fixture_id = selected_match.get("id")

# ==========================================
# SEÇİLEN MAÇ
# ==========================================

home, away = get_team_names(selected_match)
home_score, away_score = get_score(selected_match)

st.divider()
st.subheader("🏟️ " + home + " - " + away)

a, b, c = st.columns(3)

a.metric("Skor", f"{home_score} - {away_score}")
b.metric("Maç durumu", get_match_state(selected_match))
c.metric("Lig", get_league_name(selected_match))

# ==========================================
# PRESSURE INDEX VERİSİ
# ==========================================

with st.spinner("Takım baskı verileri alınıyor..."):
    pressure_status, fixture, raw_pressure = get_pressure(fixture_id)

if pressure_status == 401:
    st.error("Sportmonks API anahtarı doğrulanamadı.")
    st.stop()

if pressure_status == 403:
    st.error(
        "Pressure Index verisine erişim izni yok. "
        "Sportmonks hesabında Pressure Index aboneliğinin aktif "
        "olduğunu kontrol et."
    )
    with st.expander("API yanıtı"):
        st.json(raw_pressure)
    st.stop()

if pressure_status != 200:
    st.error(f"Pressure Index isteği başarısız. HTTP: {pressure_status}")
    with st.expander("API yanıtı"):
        st.json(raw_pressure)
    st.stop()

analysis = analyze_pressure(fixture)

if not analysis:
    st.warning(
        "Bu maç için Pressure Index verisi henüz gelmedi "
        "veya hesabının erişiminde bulunmuyor."
    )

    with st.expander("Pressure Index API yanıtı"):
        st.json(raw_pressure)

    st.stop()

# ==========================================
# SONUÇ EKRANI
# ==========================================

st.divider()
st.subheader("🔥 Takım baskısı")

st.caption(
    f"Son {5} maç dakikasındaki Pressure Index ortalaması "
    f"| Veri dakikası: {analysis['minute']}'"
)

first_name = analysis["first_name"]
first_value = analysis["first_value"]

second_name = analysis["second_name"]
second_value = analysis["second_value"]

first_value = max(0, min(100, first_value))
second_value = max(0, min(100, second_value))

left, right = st.columns(2)

with left:
    st.markdown("### " + first_name)
    st.metric("Baskı endeksi", f"{first_value:.1f}/100")
    st.progress(int(first_value))

with right:
    st.markdown("### " + second_name)
    st.metric("Baskı endeksi", f"{second_value:.1f}/100")
    st.progress(int(second_value))

st.divider()
st.subheader("🎯 Gol tehdidi değerlendirmesi")

difference = abs(first_value - second_value)

if difference < 5:
    st.info("İki takımın baskısı birbirine yakın. Belirgin üstünlük yok.")
elif first_value > second_value:
    st.success(f"🔥 {first_name} daha baskılı oynuyor.")
else:
    st.success(f"🔥 {second_name} daha baskılı oynuyor.")

# Baskı değerleri yüzde olarak sunulmaz; yalnızca endeks göstergesidir.
if difference >= 15:
    st.write("Baskı farkı belirgin. Daha baskılı takımın gol tehdidi endeksi yüksek.")
elif difference >= 5:
    st.write("Bir takımın baskısı önde, ancak fark çok büyük değil.")
else:
    st.write("Gol tehdidi açısından belirgin bir baskı üstünlüğü görünmüyor.")

st.caption(
    "Pressure Index bir gol olasılığı değildir. Takımın hücum baskısını "
    "ölçen 0-100 arası bir endekstir. Gol olacağını garanti etmez."
)

st.caption(
    "Son kontrol: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S")
)
