
import streamlit as st
import requests
import time
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #101827;
}

.stApp p,
.stApp label,
.stApp li,
.stMarkdown,
.stMarkdown p {
    color: #F1F5F9 !important;
    font-size: 16px !important;
}

h1, h2, h3, h4 {
    color: #55D6E8 !important;
    font-weight: 800 !important;
}

[data-testid="stSidebar"] {
    background: #0B1220;
}

[data-testid="stSidebar"] * {
    color: #F1F5F9 !important;
}

div[data-testid="stMetric"] {
    background: #1B2940;
    border: 1px solid #405778;
    border-radius: 12px;
    padding: 15px;
}

div[data-testid="stMetricLabel"] * {
    color: #B9C9DF !important;
    font-size: 14px !important;
}

div[data-testid="stMetricValue"] * {
    color: #FFFFFF !important;
    font-size: 27px !important;
    font-weight: 800 !important;
}

div[data-testid="stMetricDelta"] * {
    color: #55D6E8 !important;
}

.stCaption,
[data-testid="stCaptionContainer"] * {
    color: #B9C9DF !important;
}

div[data-baseweb="select"] * {
    color: #FFFFFF !important;
    background-color: #1B2940 !important;
}

.stButton button {
    background: #203653;
    color: #FFFFFF !important;
    border: 1px solid #55D6E8;
    border-radius: 9px;
    font-weight: 700;
}

.stButton button:hover {
    background: #29496B;
}

[data-testid="stAlert"] {
    background: #1B2940;
    border: 1px solid #405778;
}

[data-testid="stAlert"] p {
    color: #FFFFFF !important;
}

hr {
    border-color: #405778;
}

.match-box {
    background: #1B2940;
    border: 1px solid #405778;
    border-radius: 12px;
    padding: 18px;
    margin-bottom: 12px;
}

.info-box {
    background: #172338;
    border: 1px solid #405778;
    border-radius: 12px;
    padding: 16px;
    margin: 8px 0;
}

.big-number {
    font-size: 28px;
    font-weight: 800;
    color: #55D6E8;
}

.small-muted {
    color: #B9C9DF;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API
# =====================================================

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}

if not API_KEY:
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()


def api_get(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=15
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("response", [])

        st.warning(f"API hatası: {response.status_code}")
        return []

    except requests.RequestException:
        st.warning("API bağlantısı kurulamadı.")
        return []


# =====================================================
# CANLI MAÇLAR
# =====================================================

@st.cache_data(ttl=60)
def get_live_matches():
    return api_get("/fixtures", {"live": "all"})


@st.cache_data(ttl=60)
def get_match_stats(fixture_id):
    return api_get("/fixtures/statistics", {"fixture": fixture_id})


# =====================================================
# YARDIMCI FONKSİYONLAR
# =====================================================

def number(value):
    if value is None:
        return 0

    try:
        return float(str(value).replace("%", "").replace(",", "."))
    except (ValueError, TypeError):
        return 0


def get_value(stats, names):
    for item in stats:
        if item.get("type") in names:
            return item.get("value")

    return None


def get_teams(match):
    teams = match.get("teams", {})

    return (
        teams.get("home", {}).get("name", "Ev Sahibi"),
        teams.get("away", {}).get("name", "Deplasman")
    )


def get_score(match):
    goals = match.get("goals", {})

    return (
        goals.get("home") or 0,
        goals.get("away") or 0
    )


def get_minute(match):
    elapsed = match.get("fixture", {}).get("status", {}).get("elapsed")
    return elapsed or 0


def split_stats(match, stats):
    teams = match.get("teams", {})
    home_id = teams.get("home", {}).get("id")
    away_id = teams.get("away", {}).get("id")

    home_stats = []
    away_stats = []

    for team_stats in stats:
        team_id = team_stats.get("team", {}).get("id")

        if team_id == home_id:
            home_stats = team_stats.get("statistics", [])

        elif team_id == away_id:
            away_stats = team_stats.get("statistics", [])

    return home_stats, away_stats


def get_team_data(stats):
    possession = number(get_value(stats, ["Ball Possession"]))
    passes = number(get_value(stats, ["Total Passes"]))
    accurate = number(get_value(stats, ["Passes Accurate"]))
    pass_percent = number(get_value(stats, ["Passes %"]))

    if pass_percent == 0 and passes > 0 and accurate > 0:
        pass_percent = accurate / passes * 100

    attacks = number(get_value(stats, ["Attacks"]))
    dangerous = number(get_value(stats, ["Dangerous Attacks"]))

    return {
        "possession": possession,
        "passes": passes,
        "accurate": accurate,
        "pass_percent": pass_percent,
        "attacks": attacks,
        "dangerous": dangerous
    }


# =====================================================
# TAKIM GÜCÜ VE BASKI HESABI
# =====================================================

def calculate_team_power(data, minute):
    possession = data["possession"]
    pass_percent = data["pass_percent"]
    passes = data["passes"]
    attacks = data["attacks"]
    dangerous = data["dangerous"]

    power = 0

    # Topa sahip olma
    if possession:
        power += possession * 0.35

    # Pas isabeti
    if pass_percent:
        power += pass_percent * 0.20

    # Pas aktivitesi
    if passes and minute > 0:
        pass_rate = passes / max(minute, 1)
        power += min(pass_rate * 2, 15)

    # Hücum verileri mevcutsa katkı sağlar
    if attacks:
        power += min(attacks / max(minute, 1) * 3, 15)

    if dangerous:
        power += min(dangerous / max(minute, 1) * 5, 20)

    return power


def pressure_comparison(home_power, away_power):
    total = home_power + away_power

    if total <= 0:
        return 50, 50, "Veri yetersiz"

    home_percent = home_power / total * 100
    away_percent = away_power / total * 100

    if home_percent > away_percent + 5:
        result = "Ev sahibi daha baskılı"

    elif away_percent > home_percent + 5:
        result = "Deplasman daha baskılı"

    else:
        result = "Baskı dengeli"

    return home_percent, away_percent, result


# =====================================================
# GOL BEKLENTİSİ
# =====================================================

def calculate_goal_expectation(
    minute,
    home_power,
    away_power,
    home_goals,
    away_goals
):
    remaining = max(0, 90 - minute)

    if remaining == 0:
        return 0, 0, 0

    total_power = home_power + away_power

    if total_power <= 0:
        home_share = 0.50
        away_share = 0.50
    else:
        home_share = home_power / total_power
        away_share = away_power / total_power

    # Maçın kalan süresine göre temel beklenti
    base_expectation = remaining / 90 * 1.35

    # Baskı farkına göre dağılım
    home_lambda = base_expectation * home_share
    away_lambda = base_expectation * away_share

    # Skor durumuna göre küçük düzeltme
    if home_goals < away_goals:
        home_lambda *= 1.15
        away_lambda *= 0.95

    elif away_goals < home_goals:
        away_lambda *= 1.15
        home_lambda *= 0.95

    total_lambda = home_lambda + away_lambda

    return home_lambda, away_lambda, total_lambda


# =====================================================
# POISSON OLASILIK HESABI
# =====================================================

def poisson_probability(lam, goals):
    return (math.exp(-lam) * lam ** goals) / math.factorial(goals)


def probability_over(current_goals, expected_remaining, target):
    required = target + 1 - current_goals

    if required <= 0:
        return 100

    probability = 0

    for goals in range(required, 10):
        probability += poisson_probability(expected_remaining, goals)

    return min(100, max(0, probability * 100))


def next_goal_estimate(home_lambda, away_lambda):
    total = home_lambda + away_lambda

    if total <= 0:
        return "Gol beklentisi düşük"

    home_percent = home_lambda / total * 100
    away_percent = away_lambda / total * 100

    if home_percent > away_percent + 5:
        return "Ev sahibi golü daha olası"

    elif away_percent > home_percent + 5:
        return "Deplasman golü daha olası"

    return "İki takımın gol ihtimali yakın"


# =====================================================
# BAŞLIK
# =====================================================

st.markdown("# ⚽ MATCH IQ")
st.caption("Canlı maç analizi • Baskı • Oyun hâkimiyeti • Gol beklentisi")

# =====================================================
# SOL MENÜ
# =====================================================

with st.sidebar:
    st.markdown("## 🔴 CANLI MAÇLAR")

    matches = get_live_matches()

    if not matches:
        st.warning("Şu anda canlı maç bulunamadı.")
        st.stop()

    match_options = {}

    for match in matches:
        home, away = get_teams(match)
        home_goals, away_goals = get_score(match)
        minute = get_minute(match)

        league = match.get("league", {}).get("name", "")

        label = (
            f"{home} {home_goals}-{away_goals} {away} "
            f"({minute}')"
        )

        match_options[label] = match

    selected_label = st.selectbox(
        "Analiz etmek istediğin maçı seç",
        list(match_options.keys())
    )

    selected_match = match_options[selected_label]

    st.divider()

    st.caption("Veri yenileme aralığı: 60 saniye")


# =====================================================
# SEÇİLEN MAÇ ANALİZİ
# =====================================================

@st.fragment(run_every=60)
def show_match_analysis(match):

    fixture_id = match.get("fixture", {}).get("id")

    home, away = get_teams(match)
    home_goals, away_goals = get_score(match)
    minute = get_minute(match)

    status = match.get("fixture", {}).get("status", {}).get("short", "")

    stats = get_match_stats(fixture_id)

    home_stats, away_stats = split_stats(match, stats)

    home_data = get_team_data(home_stats)
    away_data = get_team_data(away_stats)

    home_power = calculate_team_power(home_data, minute)
    away_power = calculate_team_power(away_data, minute)

    home_pressure, away_pressure, pressure_result = pressure_comparison(
        home_power,
        away_power
    )

    home_lambda, away_lambda, total_lambda = calculate_goal_expectation(
        minute,
        home_power,
        away_power,
        home_goals,
        away_goals
    )

    current_goals = home_goals + away_goals

    over_25 = probability_over(current_goals, total_lambda, 2)
    over_35 = probability_over(current_goals, total_lambda, 3)

    next_goal = next_goal_estimate(home_lambda, away_lambda)

    # =================================================
    # MAÇ SKORU
    # =================================================

    st.markdown("---")

    st.markdown(f"### {home}  -  {away}")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Ev sahibi", home)

    with col2:
        st.metric("SKOR", f"{home_goals} - {away_goals}")

    with col3:
        st.metric("Deplasman", away)

    st.markdown(
        f"<div class='info-box'>"
        f"<span class='big-number'>{minute}'</span>"
        f" &nbsp; Maç durumu: {status}"
        f"</div>",
        unsafe_allow_html=True
    )

    # =================================================
    # BASKI ANALİZİ
    # =================================================

    st.markdown("## 🔥 TAKIM BASKISI")

    st.markdown(f"**{pressure_result}**")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            f"{home} baskı tahmini",
            f"%{home_pressure:.1f}"
        )

        st.progress(int(home_pressure))

    with col2:
        st.metric(
            f"{away} baskı tahmini",
            f"%{away_pressure:.1f}"
        )

        st.progress(int(away_pressure))

    # =================================================
    # OYUN HÂKİMİYETİ
    # =================================================

    st.markdown("## 🎮 OYUN HÂKİMİYETİ")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            f"{home} topa sahip olma",
            f"%{home_data['possession']:.0f}"
            if home_data["possession"] else "Veri yok"
        )

        st.metric(
            "Başarılı pas",
            f"{home_data['accurate']:.0f}"
            if home_data["accurate"] else "Veri yok"
        )

    with col2:
        st.metric(
            f"{away} topa sahip olma",
            f"%{away_data['possession']:.0f}"
            if away_data["possession"] else "Veri yok"
        )

        st.metric(
            "Başarılı pas",
            f"{away_data['accurate']:.0f}"
            if away_data["accurate"] else "Veri yok"
        )

    # =================================================
    # GOL BEKLENTİSİ
    # =================================================

    st.markdown("## ⚽ GOL BEKLENTİSİ")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            f"{home} gol beklentisi",
            f"{home_lambda:.2f}"
        )

    with col2:
        st.metric(
            f"{away} gol beklentisi",
            f"{away_lambda:.2f}"
        )

    with col3:
        st.metric(
            "Kalan gol beklentisi",
            f"{total_lambda:.2f}"
        )

    st.info(f"🎯 Sonraki gol tahmini: {next_goal}")

    # =================================================
    # ÜST OLASILIKLARI
    # =================================================

    st.markdown("## 📊 GOL BAHİSİ OLASILIKLARI")

    col1, col2 = st.columns(2)

    with col1:
        if current_goals >= 3:
            st.metric("2.5 ÜST", "Tamamlandı")
        else:
            st.metric("2.5 ÜST", f"%{over_25:.1f}")
            st.progress(int(over_25))

    with col2:
        if current_goals >= 4:
            st.metric("3.5 ÜST", "Tamamlandı")
        else:
            st.metric("3.5 ÜST", f"%{over_35:.1f}")
            st.progress(int(over_35))

    # =================================================
    # VERİ UYARISI
    # =================================================

    st.markdown("---")

    if not stats:
        st.warning(
            "Bu maç için istatistik verisi alınamadı. "
            "Tahminler güvenilir olmayabilir."
        )

    elif not home_data["possession"] and not away_data["possession"]:
        st.warning(
            "Takım istatistikleri eksik. Baskı ve gol tahmini "
            "sınırlı veriye dayanıyor."
        )

    else:
        st.caption(
            "Baskı ve gol beklentileri mevcut maç verilerinden "
            "üretilen yaklaşık model tahminleridir. "
            "Resmî xG veya PPDA verisi değildir."
        )


show_match_analysis(selected_match)
