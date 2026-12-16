
import streamlit as st
import requests
import os
from datetime import datetime

# =====================================
# SAYFA
# =====================================

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://api.sportmonks.com/v3/football"

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Canlı maç seçimi • Takım baskısı • Gol tehdidi")

# =====================================
# API ANAHTARI
# =====================================

try:
    TOKEN = st.secrets.get("SPORTMONKS_API_TOKEN", "")
except Exception:
    TOKEN = os.getenv("SPORTMONKS_API_TOKEN", "")

if not TOKEN:
    st.error("SPORTMONKS_API_TOKEN bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()


# =====================================
# API İSTEĞİ
# =====================================

def api_get(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={"Authorization": TOKEN},
            params=params or {},
            timeout=25
        )

        try:
            data = response.json()
        except Exception:
            data = {"message": response.text[:2000]}

        return response.status_code, data

    except requests.exceptions.RequestException as error:
        return 0, {"message": str(error)}


# =====================================
# CANLI MAÇLAR
# =====================================

@st.cache_data(ttl=30, show_spinner=False)
def load_live_matches():
    return api_get(
        "/livescores/inplay",
        {
            "include": "participants;scores;state;league"
        }
    )


# =====================================
# MAÇIN PRESSURE INDEX VERİSİ
# =====================================

@st.cache_data(ttl=30, show_spinner=False)
def load_pressure(fixture_id):
    return api_get(
        f"/fixtures/{fixture_id}",
        {
            "include": "pressure;participants;scores;state;league"
        }
    )


# =====================================
# MAÇ BİLGİLERİ
# =====================================

def team_names(match):
    participants = match.get("participants", [])

    home = "Ev sahibi"
    away = "Deplasman"

    for team in participants:
        meta = team.get("meta") or {}
        location = str(meta.get("location", "")).lower()

        if location == "home":
            home = team.get("name", home)
        elif location == "away":
            away = team.get("name", away)

    if home == "Ev sahibi" and len(participants) > 0:
        home = participants[0].get("name", home)

    if away == "Deplasman" and len(participants) > 1:
        away = participants[1].get("name", away)

    return home, away


def match_score(match):
    scores = match.get("scores", [])
    participants = match.get("participants", [])

    home_id = None
    away_id = None

    for team in participants:
        meta = team.get("meta") or {}
        location = str(meta.get("location", "")).lower()

        if location == "home":
            home_id = team.get("id")
        elif location == "away":
            away_id = team.get("id")

    home_score = 0
    away_score = 0

    for item in scores:
        if item.get("description") != "CURRENT":
            continue

        score_data = item.get("score") or {}
        goals = score_data.get("goals", 0)
        participant_id = item.get("participant_id")

        if participant_id == home_id:
            home_score = goals
        elif participant_id == away_id:
            away_score = goals

    return home_score, away_score


def match_minute(match):
    state = match.get("state") or {}
    return (
        match.get("minute")
        or match.get("time", {}).get("minute")
        or state.get("name")
        or "Canlı"
    )


def league_name(match):
    league = match.get("league") or {}
    return league.get("name", "Lig bilgisi yok")


# =====================================
# BASKI ANALİZİ
# =====================================

def pressure_analysis(fixture):
    records = fixture.get("pressure", [])

    if not isinstance(records, list) or not records:
        return None

    participants = fixture.get("participants", [])

    teams = {}

    for team in participants:
        teams[team.get("id")] = team.get("name", "Bilinmeyen takım")

    if len(teams) < 2:
        return None

    valid = []

    for record in records:
        try:
            valid.append({
                "minute": int(record["minute"]),
                "team_id": record["participant_id"],
                "value": float(record["pressure"])
            })
        except (KeyError, TypeError, ValueError):
            continue

    if not valid:
        return None

    latest_minute = max(item["minute"] for item in valid)
    start_minute = max(0, latest_minute - 4)

    recent = [
        item for item in valid
        if start_minute <= item["minute"] <= latest_minute
    ]

    averages = {}

    for team_id in teams:
        values = [
            item["value"]
            for item in recent
            if item["team_id"] == team_id
        ]

        if values:
            averages[team_id] = sum(values) / len(values)

    if len(averages) < 2:
        return None

    results = []

    for team_id, value in averages.items():
        results.append({
            "name": teams[team_id],
            "value": round(value, 1)
        })

    results.sort(key=lambda x: x["value"], reverse=True)

    return {
        "minute": latest_minute,
        "leading": results[0],
        "other": results[1]
    }


# =====================================
# YENİLEME
# =====================================

col1, col2 = st.columns(2)

with col1:
    if st.button("🔄 Maçları yenile", use_container_width=True):
        load_live_matches.clear()
        load_pressure.clear()
        st.rerun()

with col2:
    st.caption("Veriler 30 saniyede bir önbellekten yenilenir.")

# =====================================
# CANLI MAÇLARI AL
# =====================================

with st.spinner("Canlı maçlar getiriliyor..."):
    live_status, live_payload = load_live_matches()

if live_status == 401:
    st.error("API anahtarı geçersiz. Sportmonks token bilgisini kontrol et.")
    st.stop()

if live_status == 403:
    st.error("Hesabının canlı maç erişim izni bulunmuyor veya abonelik kapsamı yetersiz.")
    with st.expander("API hata yanıtı"):
        st.json(live_payload)
    st.stop()

if live_status == 429:
    st.error("API kullanım limitine ulaşıldı.")
    st.stop()

if live_status != 200:
    st.error(f"API bağlantı hatası: HTTP {live_status}")
    with st.expander("API yanıtı"):
        st.json(live_payload)
    st.stop()

matches = live_payload.get("data", [])

if not isinstance(matches, list):
    matches = []

st.metric("Canlı maç sayısı", len(matches))

if not matches:
    st.warning(
        "Şu anda hesabının erişebildiği liglerde canlı maç bulunamadı."
    )

    with st.expander("Sportmonks ham yanıtı"):
        st.json(live_payload)

    st.stop()


# =====================================
# MAÇ SEÇİMİ
# =====================================

options = {}

for match in matches:
    fixture_id = match.get("id")

    if not fixture_id:
        continue

    home, away = team_names(match)
    home_score, away_score = match_score(match)

    label = (
        f"{home} {home_score}-{away_score} {away} "
        f"| {league_name(match)} | {fixture_id}"
    )

    options[label] = match

if not options:
    st.warning("API maç döndürdü ancak maç kimlikleri bulunamadı.")
    st.stop()

selected_label = st.selectbox(
    "Analiz edilecek maçı seç:",
    list(options.keys()),
    key="selected_match"
)

selected_match = options[selected_label]
fixture_id = selected_match["id"]

home, away = team_names(selected_match)
home_score, away_score = match_score(selected_match)

# =====================================
# MAÇ EKRANI
# =====================================

st.divider()
st.subheader(f"🏟️ {home} - {away}")

a, b, c = st.columns(3)

a.metric("Skor", f"{home_score} - {away_score}")
b.metric("Dakika / durum", str(match_minute(selected_match)))
c.metric("Lig", league_name(selected_match))

# =====================================
# PRESSURE INDEX
# =====================================

with st.spinner("Takım baskısı analiz ediliyor..."):
    pressure_status, pressure_payload = load_pressure(fixture_id)

if pressure_status == 403:
    st.error(
        "Pressure Index erişimi kapalı. "
        "Sportmonks hesabında Pressure Index eklentisinin aktif olması gerekiyor."
    )
    with st.expander("API yanıtı"):
        st.json(pressure_payload)
    st.stop()

if pressure_status != 200:
    st.error(f"Maç analiz verisi alınamadı. HTTP: {pressure_status}")
    with st.expander("API yanıtı"):
        st.json(pressure_payload)
    st.stop()

fixture = pressure_payload.get("data", {})
analysis = pressure_analysis(fixture)

if not analysis:
    st.warning(
        "Bu maç için Pressure Index verisi henüz bulunmuyor. "
        "Eklenti erişimini ve maç kapsamını kontrol et."
    )

    with st.expander("Pressure Index ham yanıtı"):
        st.json(pressure_payload)

    st.stop()

# =====================================
# SONUÇ
# =====================================

leading = analysis["leading"]
other = analysis["other"]

st.divider()
st.subheader("🔥 Canlı takım baskısı")

st.caption(
    f"Son 5 dakikanın baskı ortalaması | "
    f"Son veri dakikası: {analysis['minute']}'"
)

left, right = st.columns(2)

with left:
    st.markdown(f"### {leading['name']}")
    st.metric("Baskı endeksi", f"{leading['value']:.1f}/100")
    st.progress(int(max(0, min(100, leading["value"]))))

with right:
    st.markdown(f"### {other['name']}")
    st.metric("Baskı endeksi", f"{other['value']:.1f}/100")
    st.progress(int(max(0, min(100, other["value"]))))

difference = leading["value"] - other["value"]

st.divider()
st.subheader("🎯 Gol tehdidi")

if difference >= 15:
    st.success(f"🔥 {leading['name']} belirgin şekilde daha baskılı.")
elif difference >= 5:
    st.info(f"{leading['name']} baskıda önde, ancak fark sınırlı.")
else:
    st.info("İki takımın baskı seviyesi birbirine yakın.")

st.write(
    f"**Daha baskılı takım:** {leading['name']}"
)

st.write(
    f"**Diğer takım:** {other['name']}"
)

st.caption(
    "Baskı endeksi gerçek gol olasılığı değildir. "
    "Gol tehdidini değerlendirmeye yardımcı olan bir momentum göstergesidir."
)

st.caption(
    "Son kontrol: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S")
)
