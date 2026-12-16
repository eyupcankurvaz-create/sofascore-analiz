
import streamlit as st
import requests
from datetime import datetime, timedelta, timezone
import math

# -----------------------------
# SAYFA AYARLARI
# -----------------------------
st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Veri kaynağı: PitchAPI | Manuel yenileme")

BASE_URL = "https://api.pitchapi.dev/v1"

# -----------------------------
# API ANAHTARI
# -----------------------------
try:
    API_KEY = st.secrets["PITCHAPI_API_KEY"]
except Exception:
    st.error(
        "PitchAPI anahtarı bulunamadı. "
        "Streamlit Secrets bölümünde PITCHAPI_API_KEY tanımlı olmalı."
    )
    st.stop()

HEADERS = {"X-API-KEY": API_KEY}
TIMEOUT = 20


# -----------------------------
# API İSTEĞİ
# -----------------------------
def api_get(endpoint):
    url = BASE_URL + endpoint

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=TIMEOUT
        )

        if response.status_code != 200:
            try:
                error_data = response.json().get("error", {})
                message = error_data.get("message", response.text)
            except Exception:
                message = response.text

            return None, f"HTTP {response.status_code}: {message}"

        result = response.json()

        if "error" in result:
            return None, str(result["error"])

        return result.get("data"), None

    except requests.exceptions.Timeout:
        return None, "API zaman aşımına uğradı."
    except requests.exceptions.RequestException as e:
        return None, str(e)
    except Exception as e:
        return None, str(e)


# -----------------------------
# MAÇ LİSTESİNİ BUL
# -----------------------------
def get_match_list(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ["matches", "fixtures", "results"]:
            value = data.get(key)
            if isinstance(value, list):
                return value

    return []


# -----------------------------
# TAKIM ADI
# -----------------------------
def team_name(team):
    if isinstance(team, dict):
        return (
            team.get("name")
            or team.get("short_name")
            or "Bilinmiyor"
        )

    if isinstance(team, str):
        return team

    return "Bilinmiyor"


# -----------------------------
# MOMENTUM VERİSİNİ BUL
# -----------------------------
def find_momentum_points(data):
    if isinstance(data, list):
        if data and all(
            isinstance(x, dict)
            and "minute" in x
            and "value" in x
            for x in data
        ):
            return data

        for item in data:
            found = find_momentum_points(item)
            if found:
                return found

    if isinstance(data, dict):
        for key in ["momentum", "points", "series", "data"]:
            if key in data:
                found = find_momentum_points(data[key])
                if found:
                    return found

    return []


# -----------------------------
# GOL YÖNÜ TAHMİNİ
# -----------------------------
def calculate_goal_direction(points):
    if not points:
        return None

    try:
        points = sorted(
            points,
            key=lambda x: float(x.get("minute", 0))
        )

        recent = points[-8:]

        values = [
            float(x["value"])
            for x in recent
            if x.get("value") is not None
        ]

        if not values:
            return None

        average = sum(values) / len(values)

        # Pozitif değer ev sahibini,
        # negatif değer deplasman takımını destekler.
        home_share = 100 / (1 + math.exp(-average / 18))
        away_share = 100 - home_share

        return round(home_share), round(away_share), round(average)

    except Exception:
        return None


# -----------------------------
# MAÇLARI ÇEK
# -----------------------------
def load_fixtures():
    now = datetime.now(timezone.utc)

    dates = [
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    all_matches = []
    errors = []

    for date in dates:
        data, error = api_get(
            f"/date/{date}?status=all"
        )

        if error:
            errors.append(f"{date}: {error}")
            continue

        matches = get_match_list(data)

        for match in matches:
            if isinstance(match, dict):
                match["_requested_date"] = date
                all_matches.append(match)

    # Aynı maçı iki kere gösterme
    unique = {}

    for match in all_matches:
        match_id = match.get("id")
        if match_id:
            unique[match_id] = match

    return list(unique.values()), errors


# -----------------------------
# MAÇ BİLGİLERİ
# -----------------------------
def get_status(match):
    return str(match.get("status", "")).lower()


def get_score(match):
    home = match.get("score_home")
    away = match.get("score_away")

    if home is None:
        home = "-"

    if away is None:
        away = "-"

    return f"{home} - {away}"


def get_minute(match):
    for key in ["minute", "elapsed", "clock"]:
        value = match.get(key)

        if value is not None:
            if isinstance(value, dict):
                value = value.get("minute")

            if value is not None:
                return str(value)

    return "Dakika bilgisi yok"


# -----------------------------
# ARAYÜZ
# -----------------------------
if st.button("🔄 Maçları Yenile", type="primary"):
    st.cache_data.clear()
    st.rerun()

with st.spinner("PitchAPI maçları kontrol ediliyor..."):
    matches, errors = load_fixtures()

live_statuses = [
    "started",
    "in_progress",
    "live",
    "1h",
    "2h",
    "halftime"
]

live_matches = [
    match for match in matches
    if get_status(match) in live_statuses
]

st.divider()

st.subheader("📡 API Kontrol Bilgisi")

col1, col2, col3 = st.columns(3)

col1.metric("Kontrol edilen maç", len(matches))
col2.metric("Canlı maç", len(live_matches))
col3.metric("UTC tarihi", datetime.now(timezone.utc).strftime("%d.%m.%Y"))

if errors:
    with st.expander("API bağlantı uyarıları"):
        for error in errors:
            st.warning(error)

# -----------------------------
# CANLI MAÇ YOKSA
# -----------------------------
if not live_matches:
    st.warning(
        "PitchAPI şu anda tarih listesinden canlı maç döndürmedi."
    )

    st.write(
        "SofaScore'da canlı maç görsen bile PitchAPI'nin "
        "maç listesinde bu maçlar yoksa burada gösterilemez."
    )

    if matches:
        st.subheader("API'nin döndürdüğü maç durumları")

        statuses = {}

        for match in matches:
            status = get_status(match) or "Durum belirtilmemiş"
            statuses[status] = statuses.get(status, 0) + 1

        for status, count in statuses.items():
            st.write(f"• {status}: {count} maç")

    else:
        st.info("API'den maç listesi alınamadı veya liste boş döndü.")

    st.stop()


# -----------------------------
# CANLI MAÇLAR
# -----------------------------
st.subheader(f"🔴 Canlı Maçlar ({len(live_matches)})")

for match in live_matches:
    match_id = match.get("id")

    home = team_name(match.get("home_team"))
    away = team_name(match.get("away_team"))
    score = get_score(match)
    minute = get_minute(match)

    with st.container(border=True):
        st.markdown(f"### {home}  -  {away}")

        c1, c2, c3 = st.columns(3)

        c1.metric("Skor", score)
        c2.metric("Dakika", minute)
        c3.metric("Durum", "CANLI")

        st.divider()

        st.markdown("**Gol yönü değerlendirmesi**")

        momentum_data, momentum_error = api_get(
            f"/matches/{match_id}/momentum"
        )

        if momentum_error:
            st.info("Bu maçın momentum verisi alınamadı.")
            continue

        points = find_momentum_points(momentum_data)
        result = calculate_goal_direction(points)

        if result is None:
            st.info(
                "Bu maç için henüz yeterli momentum verisi yok. "
                "Gol yönü tahmini yapılamıyor."
            )
            continue

        home_share, away_share, average = result

        left, right = st.columns(2)

        left.metric(
            f"{home} - Gol yönü",
            f"%{home_share}"
        )

        right.metric(
            f"{away} - Gol yönü",
            f"%{away_share}"
        )

        if average > 8:
            st.success(f"Momentum ev sahibi takımı destekliyor: {home}")
        elif average < -8:
            st.success(f"Momentum deplasman takımını destekliyor: {away}")
        else:
            st.info("Momentum dengeli. Belirgin bir takım üstünlüğü yok.")

        st.caption(
            "Bu yüzdeler momentumun iki takım arasındaki yönünü gösterir; "
            "gol olma ihtimali veya bahis kazanma garantisi değildir."
        )

st.divider()
st.caption(
    "Veriler PitchAPI'den alınır. Otomatik yenileme kapalıdır. "
    "Yeni veriler için Maçları Yenile düğmesini kullan."
)
