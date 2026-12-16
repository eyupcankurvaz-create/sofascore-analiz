
import streamlit as st
import requests
from datetime import datetime, timedelta, timezone

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://api.pitchapi.dev/v1"
HEADERS = {
    "X-API-KEY": st.secrets["PITCHAPI_API_KEY"]
}

st.title("⚽ Canlı Maç Analizi")
st.caption("PitchAPI • Yalnızca canlı maçlar • Manuel yenileme")

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=20
        )

        if response.status_code == 429:
            return None, "İstek sınırına ulaşıldı. Biraz bekleyip yenile."

        response.raise_for_status()
        result = response.json()
        return result.get("data", result), None

    except requests.RequestException as error:
        return None, str(error)
    except ValueError:
        return None, "API geçerli JSON verisi döndürmedi."

def get_matches(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("matches", "data", "fixtures"):
            value = data.get(key)
            if isinstance(value, list):
                return value
            if isinstance(value, dict):
                found = get_matches(value)
                if found:
                    return found
    return []

def get_value(obj, *keys):
    if not isinstance(obj, dict):
        return None
    for key in keys:
        value = obj.get(key)
        if value is not None:
            return value
    return None

def team_name(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("short_name") or "Bilinmiyor"
    return value or "Bilinmiyor"

def is_live_status(status):
    if not status:
        return False
    status = str(status).lower().replace("-", "_").replace(" ", "_")
    return status in (
        "started", "live", "in_play", "inprogress",
        "in_progress", "1h", "2h", "halftime",
        "half_time", "extra_time", "penalties"
    )

def find_minute(obj):
    if not isinstance(obj, dict):
        return None

    for key in ("minute", "elapsed", "elapsed_minutes", "current_minute"):
        value = obj.get(key)
        if isinstance(value, (int, float)):
            return int(value)

    for key in ("clock", "time", "period"):
        value = obj.get(key)
        if isinstance(value, dict):
            minute = find_minute(value)
            if minute is not None:
                return minute

    return None

def show_live_match(match, live_data):
    home = team_name(get_value(match, "home_team", "home"))
    away = team_name(get_value(match, "away_team", "away"))

    home_score = get_value(live_data, "score_home")
    away_score = get_value(live_data, "score_away")

    if home_score is None:
        home_score = get_value(match, "score_home")
    if away_score is None:
        away_score = get_value(match, "score_away")

    minute = find_minute(live_data)
    if minute is None:
        minute = find_minute(match)

    st.divider()
    st.subheader(f"{home}  {home_score if home_score is not None else '-'} : "
                 f"{away_score if away_score is not None else '-'}  {away}")

    if minute is not None:
        st.write(f"⏱️ {minute}. dakika")
    else:
        st.write("⏱️ Dakika bilgisi henüz gelmedi.")

    status = get_value(live_data, "status") or get_value(match, "status")
    st.write(f"🟢 Canlı maç • Durum: {status or 'Live'}")

def load_live_matches():
    now = datetime.now(timezone.utc)
    dates = [
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    candidates = []
    errors = []

    # Önce sadece tarih listesinden canlı durumdaki maçları bul.
    for date in dates:
        data, error = api_get(f"/date/{date}?status=all")

        if error:
            errors.append(error)
            continue

        for match in get_matches(data):
            status = get_value(match, "status")
            if is_live_status(status):
                match_id = get_value(match, "id")
                if match_id:
                    candidates.append(match)

    # Aynı maç iki kez geldiyse tekilleştir.
    unique = {}
    for match in candidates:
        unique[str(match.get("id"))] = match

    live_matches = []

    # Yalnızca canlı adayların canlı verisini iste.
    for match in unique.values():
        match_id = match.get("id")
        live_data, error = api_get(f"/matches/{match_id}/live")

        if error:
            errors.append(error)
            continue

        if isinstance(live_data, dict) and live_data.get("live") is True:
            live_matches.append((match, live_data))

    return live_matches, errors

if "live_matches" not in st.session_state:
    st.session_state.live_matches = None
    st.session_state.api_errors = []

if st.button("🔄 Canlı maçları yenile", type="primary"):
    with st.spinner("Canlı maçlar kontrol ediliyor..."):
        matches, errors = load_live_matches()
        st.session_state.live_matches = matches
        st.session_state.api_errors = errors

if st.session_state.live_matches is None:
    st.info("Canlı maçları kontrol etmek için yenile düğmesine bas.")
else:
    matches = st.session_state.live_matches

    st.metric("Canlı maç sayısı", len(matches))

    if matches:
        for match, live_data in matches:
            show_live_match(match, live_data)
    else:
        st.warning(
            "PitchAPI tarih listesinde canlı durumdaki maç bulunamadı. "
            "Bu, başka sitelerde canlı maç olmadığı anlamına gelmez. "
            "PitchAPI bu maçların ID'lerini listelemediği için canlı "
            "verileri de buradan çekilemiyor."
        )

    for error in st.session_state.api_errors:
        st.error(error)

st.caption(
    "Not: Bu panel yalnızca PitchAPI tarafından canlı olarak doğrulanan "
    "maçları gösterir. Veriler sağlayıcının kapsamına bağlıdır."
)
