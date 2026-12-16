
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(page_title="Canlı Maç Analizi", page_icon="⚽", layout="wide")

API_URL = "https://sportapi.ai/api"
API_KEY = st.secrets["SPORTAPI_API_KEY"]

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Yalnızca canlı maçlar")

def get_fixtures(date):
    url = f"{API_URL}/fixtures/date/{date}"
    response = requests.get(
        url,
        headers={"X-Api-Key": API_KEY},
        timeout=20
    )
    response.raise_for_status()
    result = response.json()

    if not result.get("success", True):
        raise Exception(result.get("error", "API hatası"))

    data = result.get("data", [])
    if isinstance(data, dict):
        data = data.get("fixtures", [])

    return data if isinstance(data, list) else []

def load_live_matches():
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    found = {}
    errors = []

    for date in dates:
        try:
            fixtures = get_fixtures(date)

            for match in fixtures:
                status = str(match.get("status", "")).upper()

                # Sadece devam eden maçlar ve devre arası
                if status in ("LIVE", "HT"):
                    match_id = match.get("id")
                    if match_id is not None:
                        found[str(match_id)] = match

        except Exception as e:
            errors.append(f"{date}: {e}")

    return list(found.values()), errors

if "matches" not in st.session_state:
    st.session_state.matches = None
    st.session_state.errors = []

if st.button("🔄 Canlı maçları yenile", type="primary"):
    with st.spinner("Canlı maçlar alınıyor..."):
        matches, errors = load_live_matches()
        st.session_state.matches = matches
        st.session_state.errors = errors

if st.session_state.matches is None:
    st.info("Canlı maçları yüklemek için yenile düğmesine bas.")
else:
    matches = st.session_state.matches

    st.metric("Şu anda canlı maç", len(matches))

    if not matches:
        st.warning("API şu anda canlı maç döndürmedi.")
    else:
        for match in matches:
            home = match.get("home_team", "Ev sahibi")
            away = match.get("away_team", "Deplasman")

            home_score = match.get("home_score")
            away_score = match.get("away_score")
            minute = match.get("minute")
            status = str(match.get("status", "")).upper()
            league = match.get("league_name", "Lig bilgisi yok")

            if status == "HT":
                clock = "Devre arası"
            else:
                clock = f"{minute}'" if minute is not None else "Canlı"

            st.divider()
            st.caption(f"🏆 {league}")
            st.subheader(
                f"{home}  {home_score if home_score is not None else '-'}"
                f" - {away_score if away_score is not None else '-'}  {away}"
            )
            st.write(f"🟢 {clock}")

    for error in st.session_state.errors:
        st.error(error)

st.caption("Yalnızca API tarafından LIVE veya HT olarak bildirilen maçlar gösterilir.")
