
import streamlit as st
import requests
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Canlı Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://sportapi.ai/api"
LIVE_STATUSES = {"LIVE", "1H", "2H", "HT", "INPLAY", "ET", "BREAK"}

def get_key():
    try:
        return st.secrets["SPORTAPI_API_KEY"]
    except Exception:
        return None

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={"X-Api-Key": get_key()},
            timeout=20
        )
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}: {response.text[:300]}"
        return response.json(), None
    except Exception as e:
        return None, str(e)

def get_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "fixtures", "results"):
            if isinstance(data.get(key), list):
                return data[key]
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
    errors = []
    statuses = {}

    for date in dates:
        data, error = api_get(f"/fixtures/date/{date}")

        if error:
            errors.append(f"{date}: {error}")
            continue

        for match in get_items(data):
            status = str(match.get("status", "")).upper().strip()
            statuses[status] = statuses.get(status, 0) + 1

            if status in LIVE_STATUSES:
                match_id = match.get("id")
                if match_id is not None:
                    matches[str(match_id)] = match

    return list(matches.values()), errors, statuses

def match_label(m):
    return (
        f"{m.get('league_name', 'Lig')} | "
        f"{m.get('home_team', 'Ev sahibi')} "
        f"{m.get('home_score', 0)} - "
        f"{m.get('away_score', 0)} "
        f"{m.get('away_team', 'Deplasman')} | "
        f"{m.get('minute') or m.get('status', 'Canlı')}"
    )

def analyze(stats, match):
    data = stats.get("data", {})

    if not isinstance(data, dict):
        st.error("İstatistik verisinin biçimi beklenenden farklı.")
        st.json(stats)
        return

    home = data.get("home", {})
    away = data.get("away", {})

    if not isinstance(home, dict) or not isinstance(away, dict):
        st.error("Takım istatistikleri bulunamadı.")
        st.json(stats)
        return

    home_name = match.get("home_team", "Ev sahibi")
    away_name = match.get("away_team", "Deplasman")

    hs = num(home.get("shots"))
    aws = num(away.get("shots"))
    hot = num(home.get("shots_on_target"))
    aot = num(away.get("shots_on_target"))
    hoff = num(home.get("shots_off_target"))
    aoff = num(away.get("shots_off_target"))

    hc = num(home.get("corners"))
    ac = num(away.get("corners"))

    # Hücum tehdidi puanları
    home_score = hs + hot * 2 + hc * 0.5
    away_score = aws + aot * 2 + ac * 0.5

    total_score = home_score + away_score
    total_on_target = hot + aot

    # Yaklaşık tehdit göstergesi; gerçek gol olasılığı değildir.
    home_threat = min(95, max(5, 15 + home_score * 2.2))
    away_threat = min(95, max(5, 15 + away_score * 2.2))
    match_threat = min(95, max(5, 10 + total_score * 1.3 + total_on_target * 3))

    st.subheader("⚽ Gol tehdidi analizi")

    c1, c2, c3 = st.columns(3)
    c1.metric("Maçın gol tehdidi", f"%{match_threat:.0f}")
    c2.metric(f"{home_name}", f"%{home_threat:.0f}")
    c3.metric(f"{away_name}", f"%{away_threat:.0f}")

    st.caption("Bunlar istatistiksel tehdit puanlarıdır; gerçek gol olasılığı veya bahis tahmini değildir.")

    st.divider()
    st.subheader("🔥 Hangi takım daha baskılı?")

    difference = home_score - away_score

    if difference > 3:
        st.success(f"{home_name} daha fazla hücum tehdidi oluşturuyor.")
        leading_team = home_name
    elif difference < -3:
        st.success(f"{away_name} daha fazla hücum tehdidi oluşturuyor.")
        leading_team = away_name
    else:
        st.info("İki takımın hücum tehdidi birbirine yakın.")
        leading_team = None

    st.subheader("🎯 Sonraki gol değerlendirmesi")

    if leading_team == home_name and hot >= 2:
        st.success(f"{home_name} sonraki gol için daha güçlü istatistiksel aday.")
    elif leading_team == away_name and aot >= 2:
        st.success(f"{away_name} sonraki gol için daha güçlü istatistiksel aday.")
    else:
        st.info("Sonraki gol için yeterli istatistiksel üstünlük yok.")

    st.divider()
    st.subheader("📊 Takım istatistikleri")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"### {home_name}")
        st.write(f"Toplam şut: {int(hs)}")
        st.write(f"İsabetli şut: {int(hot)}")
        st.write(f"İsabetsiz şut: {int(hoff)}")
        st.write(f"Korner: {int(hc)}")

    with col2:
        st.markdown(f"### {away_name}")
        st.write(f"Toplam şut: {int(aws)}")
        st.write(f"İsabetli şut: {int(aot)}")
        st.write(f"İsabetsiz şut: {int(aoff)}")
        st.write(f"Korner: {int(ac)}")

# ANA EKRAN

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SportAPI.ai | Canlı maç seçimi ve gol tehdidi değerlendirmesi")

if not get_key():
    st.error("SPORTAPI_API_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

if st.button("🔄 Canlı maçları yenile"):
    st.session_state.pop("analysis", None)
    st.rerun()

with st.spinner("Canlı maçlar getiriliyor..."):
    matches, errors, statuses = get_live_matches()

if errors:
    st.error("API bağlantı hatası:")
    for error in errors:
        st.write(error)

with st.expander("API teşhis bilgileri"):
    st.write("API'den gelen maç durumları:")
    st.json(statuses)

st.subheader(f"🟢 Canlı maçlar: {len(matches)}")

if not matches:
    st.warning("Şu anda API üzerinden canlı maç bulunamadı.")
    st.info("API teşhis bilgilerini açarak maç durumlarını ve bağlantı hatalarını kontrol et.")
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
    elif not isinstance(stats, dict):
        st.error("İstatistik verisi alınamadı.")
    elif stats.get("available") is False:
        st.warning("Bu maç için henüz istatistik verisi mevcut değil.")
    else:
        st.session_state["analysis"] = stats

if st.session_state.get("analysis"):
    analyze(st.session_state["analysis"], selected_match)
