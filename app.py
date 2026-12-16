
import streamlit as st
import requests
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://sportapi.ai/api"

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı maç seçimi ve gol tehdidi analizi")


# ---------------- API ----------------

def get_api_key():
    try:
        return st.secrets["SPORTAPI_API_KEY"]
    except Exception:
        return None


def api_get(endpoint):
    key = get_api_key()

    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={"X-Api-Key": key},
            timeout=20
        )

        if response.status_code != 200:
            return None, f"API hatası: HTTP {response.status_code}"

        return response.json(), None

    except Exception as e:
        return None, str(e)


def get_items(result):
    if isinstance(result, list):
        return result

    if isinstance(result, dict):
        data = result.get("data", [])
        if isinstance(data, list):
            return data

    return []


# ---------------- CANLI MAÇLAR ----------------

def get_live_matches():
    today = datetime.now().date()

    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    all_matches = {}
    errors = []

    for match_date in dates:
        result, error = api_get(
            f"/fixtures/date/{match_date}"
        )

        if error:
            errors.append(error)
            continue

        for match in get_items(result):
            status = str(match.get("status", "")).upper()

            if status == "LIVE":
                match_id = match.get("id")

                if match_id is not None:
                    all_matches[str(match_id)] = match

    return list(all_matches.values()), errors


# ---------------- YARDIMCI FONKSİYONLAR ----------------

def safe_number(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0


def match_label(match):
    league = match.get("league_name", "Lig bilinmiyor")
    home = match.get("home_team", "Ev sahibi")
    away = match.get("away_team", "Deplasman")
    home_score = match.get("home_score", 0)
    away_score = match.get("away_score", 0)
    minute = match.get("minute") or "Canlı"

    return (
        f"{league} | {home} {home_score}-{away_score} "
        f"{away} | {minute}"
    )


# ---------------- ANALİZ ----------------

def analyze_match(stats, match):
    data = stats.get("data", {})

    home = data.get("home", {})
    away = data.get("away", {})

    if not isinstance(home, dict) or not isinstance(away, dict):
        st.warning("Bu maçın istatistikleri eksik.")
        return

    home_name = match.get("home_team", "Ev sahibi")
    away_name = match.get("away_team", "Deplasman")

    home_shots = safe_number(home.get("shots"))
    away_shots = safe_number(away.get("shots"))

    home_target = safe_number(home.get("shots_on_target"))
    away_target = safe_number(away.get("shots_on_target"))

    home_off = safe_number(home.get("shots_off_target"))
    away_off = safe_number(away.get("shots_off_target"))

    st.subheader("📊 Maç istatistikleri")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"### {home_name}")
        st.metric("Toplam şut", int(home_shots))
        st.metric("İsabetli şut", int(home_target))
        st.metric("İsabetsiz şut", int(home_off))

    with col2:
        st.markdown(f"### {away_name}")
        st.metric("Toplam şut", int(away_shots))
        st.metric("İsabetli şut", int(away_target))
        st.metric("İsabetsiz şut", int(away_off))

    # Şut ve isabetli şut üzerinden yaklaşık hücum tehdidi
    home_threat = home_shots + (home_target * 2)
    away_threat = away_shots + (away_target * 2)

    st.divider()
    st.subheader("🔥 Gol tehdidi değerlendirmesi")

    if home_threat > away_threat:
        st.success(
            f"📈 İstatistiklerde daha fazla hücum tehdidi oluşturan takım: {home_name}"
        )
    elif away_threat > home_threat:
        st.success(
            f"📈 İstatistiklerde daha fazla hücum tehdidi oluşturan takım: {away_name}"
        )
    else:
        st.info("İki takımın hücum tehdidi istatistikleri birbirine yakın.")

    total_shots = home_shots + away_shots
    total_target = home_target + away_target

    if total_shots == 0:
        st.warning("Henüz şut verisi yok. Gol tehdidi değerlendirilemiyor.")
    elif total_target == 0:
        st.warning("Henüz isabetli şut yok. Gol tehdidi düşük görünüyor.")
    elif total_target >= 5:
        st.success("Maçta isabetli şut sayısı yüksek. Gol tehdidi mevcut.")
    else:
        st.info("Maçta gol tehdidi var ancak isabetli şut sayısı sınırlı.")

    st.caption(
        "Not: Bu değerlendirme maçın toplam şut verilerine dayanır. "
        "Son dakikalardaki baskıyı, gerçek xG değerini veya kesin sonraki gol "
        "olasılığını göstermez."
    )


# ---------------- UYGULAMA ----------------

api_key = get_api_key()

if not api_key:
    st.error(
        "API anahtarı bulunamadı. Streamlit Secrets bölümünde "
        "SPORTAPI_API_KEY tanımlı olmalı."
    )
    st.stop()


if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.session_state.pop("selected_stats", None)
    st.session_state.pop("selected_match_id", None)
    st.rerun()


with st.spinner("Canlı maçlar yükleniyor..."):
    matches, errors = get_live_matches()


st.subheader(f"🟢 Canlı maçlar: {len(matches)}")


if not matches:
    st.warning("Şu anda API üzerinden canlı maç bulunamadı.")

    for error in errors:
        st.error(error)

    st.info("Biraz sonra yenile düğmesine basabilirsin.")
    st.stop()


# Maçları kullanıcı seçer
match_options = {
    str(match["id"]): match
    for match in matches
}

match_ids = list(match_options.keys())

selected_id = st.selectbox(
    "⚽ Analiz etmek istediğin maçı seç:",
    options=match_ids,
    format_func=lambda match_id: match_label(
        match_options[match_id]
    ),
    key="live_match_selector"
)

selected_match = match_options[selected_id]

home_name = selected_match.get("home_team", "Ev sahibi")
away_name = selected_match.get("away_team", "Deplasman")

st.divider()

st.subheader("🎯 Seçilen maç")

st.markdown(
    f"## {home_name} "
    f"{selected_match.get('home_score', 0)} - "
    f"{selected_match.get('away_score', 0)} "
    f"{away_name}"
)

st.write(
    f"🏆 Lig: {selected_match.get('league_name', 'Bilinmiyor')}"
)

st.write(
    f"⏱️ Dakika: {selected_match.get('minute') or 'Canlı'}"
)

# Önceki maçın analizini yanlışlıkla göstermemek için
if st.session_state.get("selected_match_id") != selected_id:
    st.session_state.pop("selected_stats", None)
    st.session_state["selected_match_id"] = selected_id


if st.button("🔍 Seçtiğim maçın verilerini getir", type="primary"):
    with st.spinner("Maç istatistikleri alınıyor..."):
        stats, error = api_get(
            f"/fixtures/{selected_id}/stats"
        )

    if error:
        st.error(error)
        st.session_state.pop("selected_stats", None)

    elif not isinstance(stats, dict):
        st.error("API'den geçerli veri alınamadı.")
        st.session_state.pop("selected_stats", None)

    elif stats.get("available") is not True:
        st.warning(
            "Bu maç için SportAPI.ai istatistik verisi sağlamıyor. "
            "Başka bir canlı maç seçebilirsin."
        )
        st.session_state.pop("selected_stats", None)

    else:
        st.session_state["selected_stats"] = stats


# Seçilen maçın analizini göster
saved_stats = st.session_state.get("selected_stats")

if saved_stats and st.session_state.get("selected_match_id") == selected_id:
    analyze_match(saved_stats, selected_match)


st.divider()
st.caption(
    "Veri kaynağı: SportAPI.ai | Maç seçimi manuel | "
    "İstatistikler yalnızca seçilen maç için alınır."
)
