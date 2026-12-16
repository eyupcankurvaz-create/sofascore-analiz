
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ==========================================
# AYARLAR
# ==========================================

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://sportapi.ai/api"
API_KEY = st.secrets.get("SPORTAPI_API_KEY", "")

HEADERS = {
    "X-Api-Key": API_KEY,
    "Accept": "application/json"
}

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı baskı ve gol tehdidi analizi")

# ==========================================
# API İSTEKLERİ
# ==========================================

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=20
        )

        if response.status_code != 200:
            return None, f"HTTP {response.status_code}"

        return response.json(), None

    except requests.RequestException as e:
        return None, str(e)


def get_list(data):
    if isinstance(data, list):
        return data

    if not isinstance(data, dict):
        return []

    for key in ["data", "fixtures", "results", "items"]:
        value = data.get(key)

        if isinstance(value, list):
            return value

    return []


def get_live_matches():
    now = datetime.now(ZoneInfo("Europe/Istanbul"))

    dates = [
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    matches = {}
    errors = []

    for date in dates:
        result, error = api_get(f"/fixtures/date/{date}")

        if error:
            errors.append(error)
            continue

        for match in get_list(result):
            status = str(match.get("status", "")).upper()

            if status not in ["LIVE", "HT", "1H", "2H", "ET", "BREAK"]:
                continue

            match_id = match.get("id")

            if match_id is not None:
                matches[str(match_id)] = match

    return list(matches.values()), errors


# ==========================================
# İSTATİSTİKLER
# ==========================================

def get_match_stats(match_id):
    result, error = api_get(f"/fixtures/{match_id}/stats")

    if error or not isinstance(result, dict):
        return None

    if result.get("available") is not True:
        return None

    data = result.get("data")

    if not isinstance(data, dict):
        return None

    home = data.get("home")
    away = data.get("away")

    if not isinstance(home, dict) or not isinstance(away, dict):
        return None

    # En azından şut verisi bulunmalı.
    useful_fields = [
        "shots",
        "shots_on_target",
        "shots_off_target",
        "total_passes",
        "saves"
    ]

    has_data = any(
        home.get(field) is not None or away.get(field) is not None
        for field in useful_fields
    )

    if not has_data:
        return None

    return {
        "home": home,
        "away": away
    }


def number(data, key):
    try:
        return float(data.get(key) or 0)
    except (ValueError, TypeError, AttributeError):
        return 0.0


# ==========================================
# BASKI VE GOL TEHDİDİ
# ==========================================

def calculate_attack(stats):
    """
    Bu bir gerçek xG hesabı değildir.
    Şut ve isabetli şut ağırlıklı karşılaştırmalı göstergedir.
    """

    shots = number(stats, "shots")
    on_target = number(stats, "shots_on_target")

    # İsabetli şut daha yüksek ağırlık taşır.
    return shots + (on_target * 2)


def evaluate_match(home_stats, away_stats):
    home_attack = calculate_attack(home_stats)
    away_attack = calculate_attack(away_stats)

    total = home_attack + away_attack

    if total == 0:
        return None

    difference = home_attack - away_attack

    if difference >= 4:
        pressure = "Ev sahibi takım baskılı oynuyor"
        leading_team = "home"

    elif difference <= -4:
        pressure = "Deplasman takımı baskılı oynuyor"
        leading_team = "away"

    else:
        pressure = "Maç dengeli görünüyor"
        leading_team = "equal"

    return {
        "home_attack": home_attack,
        "away_attack": away_attack,
        "pressure": pressure,
        "leading_team": leading_team
    }


def goal_threat(stats):
    shots = number(stats, "shots")
    on_target = number(stats, "shots_on_target")

    if on_target >= 4 and shots >= 9:
        return "Yüksek", "Çok sayıda şut ve isabetli şut var."

    if on_target >= 2 and shots >= 5:
        return "Orta", "Gol tehdidi oluşturan şutlar mevcut."

    if on_target >= 1 or shots >= 3:
        return "Düşük-Orta", "Sınırlı sayıda gol girişimi var."

    return "Düşük", "Şut verileri şu an düşük seviyede."


def show_team_stats(name, stats):
    st.markdown(f"#### {name}")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Şut",
        int(number(stats, "shots"))
    )

    col2.metric(
        "İsabetli şut",
        int(number(stats, "shots_on_target"))
    )

    col3.metric(
        "Kurtarış",
        int(number(stats, "saves"))
    )

    passes = int(number(stats, "total_passes"))
    accuracy = number(stats, "pass_accuracy")

    st.caption(
        f"Pas: {passes} • Pas isabeti: %{accuracy:.1f}"
    )


# ==========================================
# MAÇ GÖRÜNTÜLEME
# ==========================================

def show_match(match, stats):
    home = match.get("home_team", "Ev sahibi")
    away = match.get("away_team", "Deplasman")

    if isinstance(home, dict):
        home = home.get("name", "Ev sahibi")

    if isinstance(away, dict):
        away = away.get("name", "Deplasman")

    home_score = match.get("home_score", 0)
    away_score = match.get("away_score", 0)

    minute = match.get("minute")

    st.divider()

    st.caption(f"🏆 {match.get('league_name', 'Lig bilgisi yok')}")

    st.subheader(
        f"{home}  {home_score} - {away_score}  {away}"
    )

    if str(minute).upper() == "HT":
        st.info("⏸ Devre arası")
    elif minute is not None:
        st.success(f"🟢 {minute}. dakika")
    else:
        st.success("🟢 Canlı maç")

    home_stats = stats["home"]
    away_stats = stats["away"]

    left, right = st.columns(2)

    with left:
        show_team_stats(home, home_stats)

    with right:
        show_team_stats(away, away_stats)

    result = evaluate_match(home_stats, away_stats)

    st.markdown("### 🔎 Maçın baskı analizi")

    if result is None:
        st.warning("Baskı analizi için yeterli şut verisi yok.")
        return

    st.subheader(result["pressure"])

    if result["leading_team"] == "home":
        st.success(
            f"📈 Şu anda hücum göstergelerinde önde olan takım: {home}"
        )

    elif result["leading_team"] == "away":
        st.success(
            f"📈 Şu anda hücum göstergelerinde önde olan takım: {away}"
        )

    else:
        st.info("İki takımın hücum göstergeleri birbirine yakın.")

    st.markdown("### ⚽ Gol atma tehdidi")

    home_threat, home_reason = goal_threat(home_stats)
    away_threat, away_reason = goal_threat(away_stats)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**{home}**")

        if home_threat == "Yüksek":
            st.success("Gol tehdidi: Yüksek")
        elif home_threat == "Orta":
            st.warning("Gol tehdidi: Orta")
        else:
            st.info(f"Gol tehdidi: {home_threat}")

        st.caption(home_reason)

    with col2:
        st.markdown(f"**{away}**")

        if away_threat == "Yüksek":
            st.success("Gol tehdidi: Yüksek")
        elif away_threat == "Orta":
            st.warning("Gol tehdidi: Orta")
        else:
            st.info(f"Gol tehdidi: {away_threat}")

        st.caption(away_reason)

    if result["leading_team"] == "home":
        st.markdown(
            f"**Değerlendirme:** Mevcut şut verilerine göre "
            f"{home} daha fazla hücum tehdidi oluşturuyor."
        )

    elif result["leading_team"] == "away":
        st.markdown(
            f"**Değerlendirme:** Mevcut şut verilerine göre "
            f"{away} daha fazla hücum tehdidi oluşturuyor."
        )

    else:
        st.markdown(
            "**Değerlendirme:** İki takım arasında belirgin "
            "bir hücum üstünlüğü görünmüyor."
        )

    st.caption(
        "Bu değerlendirme gerçek gol olasılığı veya xG değildir. "
        "Şut ve isabetli şut verilerinden oluşturulan yaklaşık "
        "bir gol tehdidi sınıflandırmasıdır."
    )


# ==========================================
# ANA EKRAN
# ==========================================

if not API_KEY:
    st.error(
        "API anahtarı bulunamadı. Streamlit Secrets bölümüne "
        "SPORTAPI_API_KEY ekle."
    )
    st.stop()


if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.rerun()


with st.spinner("Canlı maçlar ve istatistikler kontrol ediliyor..."):
    matches, errors = get_live_matches()

    matches_with_stats = []

    for match in matches:
        match_id = match.get("id")

        if match_id is None:
            continue

        stats = get_match_stats(match_id)

        # İstatistik gelmeyen maçları gösterme.
        if stats is not None:
            matches_with_stats.append((match, stats))


st.metric(
    "📊 İstatistik gelen canlı maç",
    len(matches_with_stats)
)

if not matches_with_stats:
    st.warning(
        "Şu anda SportAPI.ai üzerinden istatistikleri alınabilen "
        "canlı maç bulunamadı."
    )

    st.info(
        "Skoru canlı görünen bazı maçlarda şut istatistikleri "
        "sağlanmayabilir. Bu maçlar özellikle gizlenir."
    )

    if errors:
        with st.expander("API bağlantı bilgisi"):
            st.write(errors)

else:
    for match, stats in matches_with_stats:
        show_match(match, stats)


st.divider()

st.caption(
    "Kaynak: SportAPI.ai • Yalnızca istatistik gelen canlı maçlar. "
    "Gol tehdidi tahmini kesin sonuç değildir."
)
