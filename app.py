
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://sportapi.ai/api"
API_KEY = st.secrets["SPORTAPI_API_KEY"]

HEADERS = {"X-Api-Key": API_KEY}


def api_get(endpoint):
    response = requests.get(
        API_URL + endpoint,
        headers=HEADERS,
        timeout=20
    )
    response.raise_for_status()
    result = response.json()

    if not result.get("success", True):
        raise Exception(result.get("error", "API hatası"))

    return result


def get_fixtures(date):
    result = api_get(f"/fixtures/date/{date}")
    data = result.get("data", [])

    if isinstance(data, dict):
        data = data.get("fixtures", [])

    return data if isinstance(data, list) else []


def get_live_matches():
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()

    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    found = {}
    errors = []

    for date in dates:
        try:
            for match in get_fixtures(date):
                status = str(match.get("status", "")).upper()

                if status == "LIVE":
                    match_id = match.get("id")
                    if match_id:
                        found[str(match_id)] = match

        except Exception as e:
            errors.append(str(e))

    return list(found.values()), errors


def get_match_stats(match_id):
    result = api_get(f"/fixtures/{match_id}/stats")

    if result.get("available") is False:
        return None

    data = result.get("data")

    if not isinstance(data, dict):
        return None

    home = data.get("home")
    away = data.get("away")

    if not isinstance(home, dict) or not isinstance(away, dict):
        return None

    return home, away


def number(data, key):
    value = data.get(key, 0)

    try:
        return max(0, float(value or 0))
    except (ValueError, TypeError):
        return 0


def pressure_scores(home, away):
    # İstatistikler yalnızca analiz için kullanılır.
    # Ekranda şut veya pas sayıları gösterilmez.

    weights = {
        "shots": 0.35,
        "shots_on_target": 0.50,
        "total_passes": 0.15
    }

    home_total = 0
    away_total = 0
    used = 0

    for key, weight in weights.items():
        h = number(home, key)
        a = number(away, key)

        if h + a > 0:
            home_total += (h / (h + a)) * weight
            away_total += (a / (h + a)) * weight
            used += weight

    if used == 0:
        return None

    home_score = round(home_total / used * 100)
    away_score = 100 - home_score

    return home_score, away_score


def pressure_bar(label, value):
    st.write(f"**{label}**")
    st.progress(int(value))
    st.caption(f"Baskı göstergesi: %{value}")


def show_match(match):
    match_id = match.get("id")

    home = match.get("home_team", "Ev sahibi")
    away = match.get("away_team", "Deplasman")

    home_score = match.get("home_score")
    away_score = match.get("away_score")
    minute = match.get("minute")

    league = match.get("league_name", "Lig bilgisi yok")

    st.divider()
    st.caption("🏆 " + str(league))

    st.subheader(
        f"{home}  {home_score if home_score is not None else '-'}"
        f" - {away_score if away_score is not None else '-'}  {away}"
    )

    if minute == "HT":
        st.write("⏱️ Devre arası")
    elif minute is not None:
        st.write(f"🟢 {minute}'")
    else:
        st.write("🟢 Canlı maç")

    try:
        stats = get_match_stats(match_id)

        if stats is None:
            st.warning("Bu maç için henüz yeterli istatistik verisi gelmedi.")
            return

        home_stats, away_stats = stats
        scores = pressure_scores(home_stats, away_stats)

        if scores is None:
            st.warning("Baskı analizi için yeterli veri bulunamadı.")
            return

        home_pressure, away_pressure = scores

        st.markdown("### ⚡ Takım baskı analizi")

        col1, col2 = st.columns(2)

        with col1:
            pressure_bar(home, home_pressure)

        with col2:
            pressure_bar(away, away_pressure)

        if home_pressure >= away_pressure + 8:
            st.success(f"⚽ Baskı üstünlüğü: {home}")
            st.write(f"{home}, mevcut istatistiklere göre daha baskılı oynuyor.")

        elif away_pressure >= home_pressure + 8:
            st.success(f"⚽ Baskı üstünlüğü: {away}")
            st.write(f"{away}, mevcut istatistiklere göre daha baskılı oynuyor.")

        else:
            st.info("İki takımın baskı seviyesi birbirine yakın.")

        st.caption(
            "Bu değerler istatistiklerden hesaplanan göreceli baskı "
            "göstergesidir; gol olasılığı veya kesin gol tahmini değildir."
        )

    except Exception as e:
        st.warning("Maç istatistikleri şu anda alınamadı.")
        st.caption(str(e))


if "matches" not in st.session_state:
    st.session_state.matches = None
    st.session_state.errors = []


st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SportAPI.ai • Canlı maçlar • Takım baskı analizi")

if st.button("🔄 Canlı maçları ve analizleri yenile", type="primary"):
    with st.spinner("Canlı maçlar ve istatistikler alınıyor..."):
        matches, errors = get_live_matches()
        st.session_state.matches = matches
        st.session_state.errors = errors

if st.session_state.matches is None:
    st.info("Canlı maçları yüklemek için yenile düğmesine bas.")
else:
    matches = st.session_state.matches

    st.metric("Canlı maç sayısı", len(matches))

    if not matches:
        st.warning("Şu anda API tarafından canlı olarak bildirilen maç yok.")

    for match in matches:
        show_match(match)

    for error in st.session_state.errors:
        st.error(error)

st.caption(
    "Analizler yalnızca mevcut maç istatistiklerine dayanır. "
    "İstatistik kapsamı liglere göre değişebilir."
)
