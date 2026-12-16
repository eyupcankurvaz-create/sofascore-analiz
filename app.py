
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
            fixtures = get_fixtures(date)

            for match in fixtures:
                status = str(match.get("status", "")).upper()

                if status in ("LIVE", "HT"):
                    match_id = match.get("id")

                    if match_id:
                        found[str(match_id)] = match

        except Exception as e:
            errors.append(f"{date}: {e}")

    return list(found.values()), errors


def get_match_stats(match_id):
    result = api_get(f"/fixtures/{match_id}/stats")

    if not isinstance(result, dict):
        return None

    if result.get("available") is False:
        return None

    data = result.get("data")

    if not isinstance(data, dict):
        return None

    # Farklı API cevap yapıları için kontrol
    if isinstance(data.get("data"), dict):
        data = data["data"]

    home = data.get("home")
    away = data.get("away")

    if not isinstance(home, dict) or not isinstance(away, dict):
        return None

    return home, away


def number(data, keys):
    for key in keys:
        value = data.get(key)

        if value is not None:
            try:
                return max(0, float(value))
            except (ValueError, TypeError):
                pass

    return 0


def pressure_scores(home, away):
    # Şut ve pas verileri sadece analiz için kullanılır.
    # İstatistik sayıları ekranda gösterilmez.

    stat_groups = [
        (["shots", "total_shots"], 0.35),
        (["shots_on_target", "on_target"], 0.50),
        (["total_attacks", "attacks"], 0.15)
    ]

    home_total = 0
    away_total = 0
    used = 0

    for keys, weight in stat_groups:
        h = number(home, keys)
        a = number(away, keys)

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


def team_name(value):
    if isinstance(value, dict):
        return value.get("name", "Bilinmiyor")
    return value or "Bilinmiyor"


def show_match(match):
    match_id = match.get("id")

    home = team_name(match.get("home_team"))
    away = team_name(match.get("away_team"))

    home_score = match.get("home_score")
    away_score = match.get("away_score")
    minute = match.get("minute")
    league = match.get("league_name", "Lig bilgisi yok")

    st.divider()
    st.caption(f"🏆 {league}")

    st.subheader(
        f"{home}  {home_score if home_score is not None else '-'}"
        f" - {away_score if away_score is not None else '-'}  {away}"
    )

    if str(minute).upper() == "HT":
        st.write("⏱️ Devre arası")
    elif minute is not None:
        st.write(f"🟢 {minute}'")
    else:
        st.write("🟢 Canlı maç")

    try:
        stats = get_match_stats(match_id)

        if stats is None:
            st.warning(
                "Bu maçın istatistikleri API tarafından henüz sağlanmadı."
            )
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
            st.write(f"{home} daha baskılı görünüyor.")

        elif away_pressure >= home_pressure + 8:
            st.success(f"⚽ Baskı üstünlüğü: {away}")
            st.write(f"{away} daha baskılı görünüyor.")

        else:
            st.info("İki takımın baskı seviyesi birbirine yakın.")

        st.caption(
            "Baskı göstergesi görecelidir. Gerçek gol olasılığı veya "
            "kesin gol tahmini değildir."
        )

    except requests.HTTPError as e:
        st.warning("Maç istatistikleri alınamadı.")
        st.caption(str(e))

    except Exception as e:
        st.warning("Analiz verisi okunamadı.")
        st.caption(str(e))


st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SportAPI.ai • Yalnızca canlı maçlar • Manuel yenileme")

if "matches" not in st.session_state:
    st.session_state.matches = None
    st.session_state.errors = []

if st.button("🔄 Canlı maçları ve analizleri yenile", type="primary"):
    with st.spinner("Canlı maçlar ve analizler alınıyor..."):
        matches, errors = get_live_matches()
        st.session_state.matches = matches
        st.session_state.errors = errors

if st.session_state.matches is None:
    st.info("Canlı maçları yüklemek için yenile düğmesine bas.")

else:
    matches = st.session_state.matches

    st.metric("Canlı maç sayısı", len(matches))

    if not matches:
        st.warning("Şu anda API tarafından canlı maç bildirilmedi.")

    for match in matches:
        show_match(match)

    for error in st.session_state.errors:
        st.error(error)

st.caption(
    "Veriler SportAPI.ai üzerinden alınır. "
    "İstatistik kapsamı maçlara ve liglere göre değişebilir."
)
