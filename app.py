
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(page_title="Canlı Maç API Kontrolü", page_icon="⚽", layout="wide")

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı maç ve istatistik kontrolü")

API_KEY = st.secrets.get("SPORTAPI_API_KEY", "")
BASE = "https://sportapi.ai/api"
HEADERS = {"X-Api-Key": API_KEY, "Accept": "application/json"}

def get_api(path):
    try:
        r = requests.get(BASE + path, headers=HEADERS, timeout=20)
        try:
            data = r.json()
        except ValueError:
            data = {"raw": r.text[:1000]}
        return data, r.status_code
    except Exception as e:
        return {"error": str(e)}, 0

def get_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        value = data.get("data", [])
        if isinstance(value, list):
            return value
    return []

def team_name(value):
    if isinstance(value, dict):
        return value.get("name", "Bilinmeyen")
    return str(value or "Bilinmeyen")

if not API_KEY:
    st.error("SPORTAPI_API_KEY bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

if st.button("🔄 Verileri kontrol et", type="primary"):
    st.rerun()

now = datetime.now(ZoneInfo("Europe/Istanbul"))
dates = [
    now.strftime("%Y-%m-%d"),
    (now - timedelta(days=1)).strftime("%Y-%m-%d")
]

live = {}

for date in dates:
    result, code = get_api(f"/fixtures/date/{date}")

    if code != 200:
        st.warning(f"{date} maç listesi HTTP {code}")
        continue

    for match in get_items(result):
        status = str(match.get("status", "")).upper()

        if status == "LIVE":
            live[str(match.get("id"))] = match

st.metric("Canlı maç sayısı", len(live))

if not live:
    st.warning("API şu anda canlı maç döndürmedi.")

for match_id, match in live.items():
    home = team_name(match.get("home_team"))
    away = team_name(match.get("away_team"))
    minute = match.get("minute") or "Bilinmiyor"

    st.divider()
    st.subheader(
        f"{home} {match.get('home_score', 0)} - "
        f"{match.get('away_score', 0)} {away}"
    )
    st.caption(
        f"{match.get('league_name', 'Lig bilinmiyor')} • {minute}"
    )

    stats, code = get_api(f"/fixtures/{match_id}/stats")

    if code != 200:
        st.error(f"İstatistik isteği başarısız: HTTP {code}")
        with st.expander("API yanıtı"):
            st.json(stats)
        continue

    if not isinstance(stats, dict):
        st.warning("İstatistik yanıtı beklenen JSON biçiminde değil.")
        st.write(stats)
        continue

    available = stats.get("available")

    if available is False:
        st.warning("Bu maç için SportAPI.ai istatistik sağlamıyor.")
    elif available is True:
        st.success("İstatistik verisi mevcut.")

        data = stats.get("data", {})
        if isinstance(data, dict):
            home_stats = data.get("home", {})
            away_stats = data.get("away", {})

            c1, c2 = st.columns(2)

            with c1:
                st.markdown(f"**{home}**")
                st.json(home_stats)

            with c2:
                st.markdown(f"**{away}**")
                st.json(away_stats)
    else:
        st.warning("API yanıtında available alanı bulunamadı.")

    with st.expander("Ham istatistik yanıtını göster"):
        st.json(stats)

    with st.expander("Maçın API bilgileri"):
        st.json(match)

st.divider()
st.caption("SportAPI.ai • API tanılama ekranı")
