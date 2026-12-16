
import streamlit as st
import requests
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://sportapi.ai/api"


def get_api_key():
    try:
        return st.secrets["SPORTAPI_API_KEY"]
    except Exception:
        return None


def api_get(endpoint):
    api_key = get_api_key()

    if not api_key:
        return None, "SPORTAPI_API_KEY bulunamadı. Streamlit Secrets ayarını kontrol et."

    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={"X-Api-Key": api_key},
            timeout=20
        )

        if response.status_code != 200:
            return None, f"API hatası: HTTP {response.status_code}"

        return response.json(), None

    except requests.exceptions.RequestException as e:
        return None, f"Bağlantı hatası: {e}"


def get_items(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        value = data.get("data", [])
        if isinstance(value, list):
            return value

    return []


def get_live_matches():
    today = datetime.now().date()
    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    matches = {}
    errors = []

    for match_date in dates:
        data, error = api_get(f"/fixtures/date/{match_date}")

        if error:
            errors.append(error)
            continue

        for match in get_items(data):
            status = str(match.get("status", "")).upper()

            if status == "LIVE":
                match_id = match.get("id")

                if match_id is not None:
                    matches[str(match_id)] = match

    return list(matches.values()), errors


def number(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0


def analyze_stats(stats, home_name, away_name):
    data = stats.get("data", {})
    home = data.get("home", {})
    away = data.get("away", {})

    if not home or not away:
        st.warning("İstatistik verisi eksik. Bu maç için güvenilir analiz yapılamıyor.")
        return

    home_shots = number(home.get("shots"))
    away_shots = number(away.get("shots"))

    home_target = number(home.get("shots_on_target"))
    away_target = number(away.get("shots_on_target"))

    home_score = home_shots + (home_target * 2)
    away_score = away_shots + (away_target * 2)

    st.subheader("⚽ Gol tehdidi değerlendirmesi")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"### {home_name}")
        st.metric("Toplam şut", int(home_shots))
        st.metric("İsabetli şut", int(home_target))

    with col2:
        st.markdown(f"### {away_name}")
        st.metric("Toplam şut", int(away_shots))
        st.metric("İsabetli şut", int(away_target))

    st.divider()

    if home_score > away_score:
        st.success(f"📈 İstatistiklere göre daha fazla gol tehdidi oluşturan takım: {home_name}")
    elif away_score > home_score:
        st.success(f"📈 İstatistiklere göre daha fazla gol tehdidi oluşturan takım: {away_name}")
    else:
        st.info("İki takımın istatistiksel gol tehdidi birbirine yakın.")

    st.caption(
        "Bu değerlendirme maçın toplam şut ve isabetli şut verilerine dayanır. "
        "Anlık baskıyı veya kesin sonraki gol ihtimalini göstermez."
    )

    if home_target + away_target == 0:
        st.warning("Henüz isabetli şut yok. Gol tehdidi değerlendirmesi zayıf.")
    elif home_target + away_target < 3:
        st.info("Maçta şu ana kadar sınırlı sayıda isabetli şut var.")
    else:
        st.info("Maçta isabetli şut verisi mevcut. İstatistik üstünlüğü yukarıda gösteriliyor.")


st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı maçları seç ve istediğin maçın verilerini incele")

if not get_api_key():
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümüne SPORTAPI_API_KEY ekle.")
    st.stop()

if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.rerun()

with st.spinner("Canlı maçlar yükleniyor..."):
    matches, errors = get_live_matches()

st.subheader(f"🟢 Canlı maçlar ({len(matches)})")

if not matches:
    st.warning("Şu anda API üzerinden canlı maç bulunamadı.")

    for error in errors:
        st.error(error)

    st.info("Biraz sonra 'Canlı maçları yenile' düğmesine bas.")
    st.stop()


def match_label(match):
    home = match.get("home_team", "Ev sahibi")
    away = match.get("away_team", "Deplasman")
    home_score = match.get("home_score", 0)
    away_score = match.get("away_score", 0)
    minute = match.get("minute") or "Canlı"

    return (
        f"{match.get('league_name', 'Lig')} | "
        f"{home} {home_score}-{away_score} {away} | {minute}"
    )


labels = [match_label(match) for match in matches]

selected_index = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    range(len(matches)),
    format_func=lambda i: labels[i]
)

selected_match = matches[selected_index]

home_name = selected_match.get("home_team", "Ev sahibi")
away_name = selected_match.get("away_team", "Deplasman")
match_id = selected_match.get("id")

st.divider()

st.subheader("📊 Seçtiğin maç")

st.markdown(f"## {home_name}  {selected_match.get('home_score', 0)} - {selected_match.get('away_score', 0)}  {away_name}")

st.write(f"🏆 Lig: {selected_match.get('league_name', 'Bilinmiyor')}")
st.write(f"⏱️ Dakika: {selected_match.get('minute') or 'Canlı'}")

if st.button("🔍 Bu maçın verilerini getir", type="primary"):
    with st.spinner("Seçtiğin maçın istatistikleri alınıyor..."):
        stats, error = api_get(f"/fixtures/{match_id}/stats")

    if error:
        st.error(error)

    elif not stats:
        st.error("API'den veri alınamadı.")

    elif stats.get("available") is not True:
        st.warning("Bu maç için SportAPI.ai henüz istatistik verisi sağlamıyor.")
        st.caption("Başka bir canlı maç seçip tekrar deneyebilirsin.")

    else:
        st.success("Maç istatistikleri alındı.")
        analyze_stats(stats, home_name, away_name)

st.divider()
st.caption("Maç listesi ve istatistikler SportAPI.ai üzerinden alınır.")
