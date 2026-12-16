
import streamlit as st
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Canlı Gol Analizi", page_icon="⚽", layout="wide")

BASE_URL = "https://sportapi.ai/api"


def get_key():
    try:
        return st.secrets["SPORTAPI_API_KEY"]
    except Exception:
        return None


def api_get(endpoint):
    try:
        r = requests.get(
            BASE_URL + endpoint,
            headers={"X-Api-Key": get_key()},
            timeout=20
        )
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}: {r.text[:200]}"
        return r.json(), None
    except Exception as e:
        return None, str(e)


def get_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        return data["data"]
    return []


def num(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0


def get_live_matches():
    today = datetime.now().date()
    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    matches = {}

    for date in dates:
        data, error = api_get(f"/fixtures/date/{date}")
        if error:
            continue

        for match in get_items(data):
            if str(match.get("status", "")).upper() == "LIVE":
                if match.get("id") is not None:
                    matches[str(match["id"])] = match

    return list(matches.values())


def match_label(m):
    return (
        f"{m.get('league_name', 'Lig')} | "
        f"{m.get('home_team', 'Ev sahibi')} "
        f"{m.get('home_score', 0)} - "
        f"{m.get('away_score', 0)} "
        f"{m.get('away_team', 'Deplasman')} | "
        f"{m.get('minute') or 'Canlı'}"
    )


def threat_level(score):
    if score >= 18:
        return "Yüksek"
    elif score >= 9:
        return "Orta"
    return "Düşük"


def analyze(stats, match):
    data = stats.get("data", {})
    home = data.get("home", {})
    away = data.get("away", {})

    if not isinstance(home, dict) or not isinstance(away, dict):
        st.warning("İstatistik verisi eksik.")
        return

    home_name = match.get("home_team", "Ev sahibi")
    away_name = match.get("away_team", "Deplasman")

    minute_value = match.get("minute", 0)
    try:
        minute = int(str(minute_value).replace("'", "").strip())
    except (ValueError, TypeError):
        minute = 45 if str(minute_value).upper() == "HT" else 0

    hs = num(home.get("shots"))
    aws = num(away.get("shots"))
    hot = num(home.get("shots_on_target"))
    aot = num(away.get("shots_on_target"))

    hoff = num(home.get("shots_off_target"))
    aoff = num(away.get("shots_off_target"))

    # İsabetli şut daha fazla ağırlık taşır.
    home_score = hs + hot * 2
    away_score = aws + aot * 2
    total_score = home_score + away_score

    st.subheader("⚽ Gol ihtimali değerlendirmesi")

    # Maç genelinde gol tehdidi
    if total_score >= 30 and hot + aot >= 6:
        match_level = "Yüksek"
        match_comment = "İki takımın hücum istatistikleri güçlü."
    elif total_score >= 15 or hot + aot >= 3:
        match_level = "Orta"
        match_comment = "Gol için bazı hücum işaretleri mevcut."
    else:
        match_level = "Düşük"
        match_comment = "Şu ana kadarki şut verileri sınırlı."

    # Takım bazında gol tehdidi
    home_level = threat_level(home_score)
    away_level = threat_level(away_score)

    c1, c2, c3 = st.columns(3)

    c1.metric("Maçta gol tehdidi", match_level)
    c2.metric(f"{home_name} gol tehdidi", home_level)
    c3.metric(f"{away_name} gol tehdidi", away_level)

    st.write(match_comment)

    st.divider()
    st.subheader("🔥 Hangi takım daha baskılı?")

    if home_score > away_score + 3:
        st.success(f"{home_name} istatistiksel olarak daha fazla hücum tehdidi oluşturuyor.")
        leading_team = home_name
    elif away_score > home_score + 3:
        st.success(f"{away_name} istatistiksel olarak daha fazla hücum tehdidi oluşturuyor.")
        leading_team = away_name
    else:
        st.info("İki takımın hücum istatistikleri birbirine yakın.")
        leading_team = None

    st.subheader("🎯 Sonraki gol değerlendirmesi")

    if leading_team and (
        (leading_team == home_name and hot >= 3) or
        (leading_team == away_name and aot >= 3)
    ):
        st.success(f"{leading_team} sonraki gol için istatistiksel olarak daha güçlü aday.")
    elif leading_team:
        st.info(f"{leading_team} hücum istatistiklerinde önde ancak isabetli şut sayısı sınırlı.")
    else:
        st.info("Sonraki golü atacak takım konusunda belirgin bir istatistik üstünlüğü yok.")

    st.divider()
    st.subheader("📊 Kullanılan maç verileri")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**{home_name}**")
        st.write(f"Toplam şut: {int(hs)}")
        st.write(f"İsabetli şut: {int(hot)}")
        st.write(f"İsabetsiz şut: {int(hoff)}")

    with col2:
        st.markdown(f"**{away_name}**")
        st.write(f"Toplam şut: {int(aws)}")
        st.write(f"İsabetli şut: {int(aot)}")
        st.write(f"İsabetsiz şut: {int(aoff)}")

    st.caption(
        "Bu seviyeler gerçek bahis olasılığı veya xG değildir. "
        "Maçın toplam istatistiklerinden üretilmiş yaklaşık gol tehdidi "
        "değerlendirmesidir. Son 10-15 dakikanın baskısını ölçmez."
    )


# ---------------- ANA EKRAN ----------------

if not get_key():
    st.error("SPORTAPI_API_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

if st.button("🔄 Canlı maçları yenile"):
    st.session_state.pop("analysis", None)
    st.rerun()

with st.spinner("Canlı maçlar getiriliyor..."):
    matches = get_live_matches()

st.subheader(f"🟢 Canlı maçlar: {len(matches)}")

if not matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

options = {str(m["id"]): m for m in matches}

selected_id = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(options.keys()),
    format_func=lambda x: match_label(options[x])
)

selected_match = options[selected_id]

st.divider()

st.markdown(
    f"## {selected_match.get('home_team')} "
    f"{selected_match.get('home_score', 0)} - "
    f"{selected_match.get('away_score', 0)} "
    f"{selected_match.get('away_team')}"
)

st.write(f"🏆 {selected_match.get('league_name', 'Lig bilinmiyor')}")
st.write(f"⏱️ {selected_match.get('minute', 'Canlı')}")

if st.session_state.get("analysis_match_id") != selected_id:
    st.session_state.pop("analysis", None)
    st.session_state["analysis_match_id"] = selected_id

if st.button("⚽ Gol ihtimalini analiz et", type="primary"):
    with st.spinner("Maç analiz ediliyor..."):
        stats, error = api_get(f"/fixtures/{selected_id}/stats")

    if error:
        st.error(error)
        st.session_state.pop("analysis", None)
    elif not isinstance(stats, dict) or stats.get("available") is not True:
        st.warning("Bu maç için istatistik verisi henüz mevcut değil.")
        st.session_state.pop("analysis", None)
    else:
        st.session_state["analysis"] = stats

if st.session_state.get("analysis"):
    analyze(st.session_state["analysis"], selected_match)
