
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
st.caption("SportAPI.ai • Canlı maç listesi ve gol analizi")

LIVE_STATUSES = {
    "LIVE", "HT", "1H", "2H", "ET", "BREAK",
    "PEN", "INT", "BT", "LIVE_1H", "LIVE_2H"
}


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
            return None, f"HTTP {response.status_code}: {response.text[:200]}"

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


def is_live(match):
    status = str(match.get("status", "")).upper().strip()

    if status in LIVE_STATUSES:
        return True

    # Bazı veri kaynaklarında canlı durum dakika bilgisiyle gelir.
    minute = match.get("minute")

    if minute is not None and str(minute).strip():
        if status not in {
            "FINISHED", "FT", "AET", "PENALTY",
            "CANCELLED", "POSTPONED", "NOT_STARTED"
        }:
            return True

    return False


def get_live_matches():
    today = datetime.now().date()

    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d"),
        (today + timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    all_matches = {}
    api_counts = {}
    status_counts = {}
    errors = []

    for match_date in dates:
        result, error = api_get(f"/fixtures/date/{match_date}")

        if error:
            errors.append(f"{match_date}: {error}")
            continue

        items = get_items(result)
        api_counts[match_date] = len(items)

        for match in items:
            status = str(match.get("status", "Bilinmiyor")).upper()
            status_counts[status] = status_counts.get(status, 0) + 1

            if is_live(match):
                match_id = match.get("id")

                if match_id is not None:
                    all_matches[str(match_id)] = match

    return (
        list(all_matches.values()),
        api_counts,
        status_counts,
        errors
    )


def num(value):
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0


def match_label(match):
    league = match.get("league_name", "Lig bilinmiyor")
    home = match.get("home_team", "Ev sahibi")
    away = match.get("away_team", "Deplasman")
    home_score = match.get("home_score", 0)
    away_score = match.get("away_score", 0)
    minute = match.get("minute") or "Canlı"
    status = match.get("status", "")

    return (
        f"{league} | {home} {home_score}-{away_score} "
        f"{away} | {minute} | {status}"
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

    hs = num(home.get("shots"))
    aws = num(away.get("shots"))
    hot = num(home.get("shots_on_target"))
    aot = num(away.get("shots_on_target"))

    home_score = hs + hot * 2
    away_score = aws + aot * 2

    st.subheader("⚽ Gol tehdidi")

    total_threat = home_score + away_score

    if total_threat >= 30 and hot + aot >= 6:
        overall = "Yüksek"
    elif total_threat >= 15 or hot + aot >= 3:
        overall = "Orta"
    else:
        overall = "Düşük"

    c1, c2, c3 = st.columns(3)

    c1.metric("Maçta gol tehdidi", overall)
    c2.metric(f"{home_name} gol tehdidi", threat_level(home_score))
    c3.metric(f"{away_name} gol tehdidi", threat_level(away_score))

    st.subheader("🔥 Hücum üstünlüğü")

    if home_score > away_score + 3:
        st.success(f"{home_name} daha fazla hücum tehdidi oluşturuyor.")
        leader = home_name
        leader_target = hot
    elif away_score > home_score + 3:
        st.success(f"{away_name} daha fazla hücum tehdidi oluşturuyor.")
        leader = away_name
        leader_target = aot
    else:
        st.info("İki takımın hücum tehdidi birbirine yakın.")
        leader = None
        leader_target = 0

    st.subheader("🎯 Sonraki gol değerlendirmesi")

    if leader and leader_target >= 3:
        st.success(
            f"{leader}, mevcut istatistiklere göre sonraki gol için daha güçlü aday."
        )
    elif leader:
        st.info(
            f"{leader} hücumda önde ancak isabetli şut sayısı henüz güçlü değil."
        )
    else:
        st.info("Sonraki gol için belirgin bir takım üstünlüğü yok.")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**{home_name}**")
        st.write(f"Toplam şut: {int(hs)}")
        st.write(f"İsabetli şut: {int(hot)}")

    with col2:
        st.markdown(f"**{away_name}**")
        st.write(f"Toplam şut: {int(aws)}")
        st.write(f"İsabetli şut: {int(aot)}")

    st.caption(
        "Gol tehdidi seviyeleri gerçek xG veya kesin gol olasılığı değildir. "
        "Toplam şut ve isabetli şut verilerinden oluşturulmuş yaklaşık değerlendirmedir."
    )


# ANA UYGULAMA

if not get_key():
    st.error("SPORTAPI_API_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()


if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.rerun()


with st.spinner("API maç listesi kontrol ediliyor..."):
    matches, api_counts, status_counts, errors = get_live_matches()


st.subheader("📡 API kontrol bilgileri")

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "API'den gelen toplam maç",
        sum(api_counts.values())
    )

with col2:
    st.metric(
        "Sistemin bulduğu canlı maç",
        len(matches)
    )


with st.expander("Tarih bazında API maç sayısı"):
    for date, count in api_counts.items():
        st.write(f"{date}: {count} maç")


with st.expander("API'nin gönderdiği maç durumları"):
    if status_counts:
        for status, count in sorted(status_counts.items()):
            st.write(f"{status}: {count} maç")
    else:
        st.write("Durum bilgisi alınamadı.")


if errors:
    with st.expander("API bağlantı uyarıları"):
        for error in errors:
            st.error(error)


st.divider()
st.subheader(f"🟢 Canlı maçlar: {len(matches)}")


if not matches:
    st.warning("API üzerinden canlı maç bulunamadı.")
    st.info(
        "Yukarıdaki API kontrol bilgilerini gönderirsen "
        "maçların neden eksik olduğunu tespit edebiliriz."
    )
    st.stop()


options = {
    str(match["id"]): match
    for match in matches
}

selected_id = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(options.keys()),
    format_func=lambda x: match_label(options[x])
)

selected_match = options[selected_id]

home_name = selected_match.get("home_team", "Ev sahibi")
away_name = selected_match.get("away_team", "Deplasman")

st.divider()

st.markdown(
    f"## {home_name} "
    f"{selected_match.get('home_score', 0)} - "
    f"{selected_match.get('away_score', 0)} "
    f"{away_name}"
)

st.write(f"🏆 {selected_match.get('league_name', 'Lig bilinmiyor')}")
st.write(f"⏱️ {selected_match.get('minute') or 'Canlı'}")

if st.session_state.get("analysis_match_id") != selected_id:
    st.session_state.pop("analysis", None)
    st.session_state["analysis_match_id"] = selected_id


if st.button("⚽ Seçtiğim maçın gol analizini getir"):
    with st.spinner("Maç istatistikleri alınıyor..."):
        stats, error = api_get(
            f"/fixtures/{selected_id}/stats"
        )

    if error:
        st.error(error)
        st.session_state.pop("analysis", None)

    elif not isinstance(stats, dict) or stats.get("available") is not True:
        st.warning(
            "Bu maçın ayrıntılı istatistikleri SportAPI.ai tarafından sağlanmıyor."
        )
        st.session_state.pop("analysis", None)

    else:
        st.session_state["analysis"] = stats


if st.session_state.get("analysis"):
    analyze(st.session_state["analysis"], selected_match)


st.divider()
st.caption("SportAPI.ai • Canlı maç seçimi • Manuel yenileme")
