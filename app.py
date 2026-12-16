
import streamlit as st
import requests
import math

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

.stProgress > div > div > div {
    background: #36C6D7;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API AYARLARI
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
            return response.json().get("response", [])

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
    return match.get("fixture", {}).get("status", {}).get("elapsed") or 0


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
    possession = number(
        get_value(stats, ["Ball Possession"])
    )

    passes = number(
        get_value(stats, ["Total Passes"])
    )

    accurate = number(
        get_value(stats, ["Passes Accurate"])
    )

    pass_percent = number(
        get_value(stats, ["Passes %"])
    )

    if pass_percent == 0 and passes > 0 and accurate > 0:
        pass_percent = accurate / passes * 100

    attacks = number(
        get_value(stats, ["Attacks"])
    )

    dangerous = number(
        get_value(stats, ["Dangerous Attacks"])
    )

    return {
        "possession": possession,
        "passes": passes,
        "accurate": accurate,
        "pass_percent": pass_percent,
        "attacks": attacks,
        "dangerous": dangerous
    }


# =====================================================
# TAKIM BASKI GÜCÜ
# =====================================================

def calculate_team_power(data, minute):

    possession = data["possession"]
    pass_percent = data["pass_percent"]
    passes = data["passes"]
    attacks = data["attacks"]
    dangerous = data["dangerous"]

    power = 0

    if possession:
        power += possession * 0.35

    if pass_percent:
        power += pass_percent * 0.20

    if passes and minute > 0:
        pass_rate = passes / max(minute, 1)
        power += min(pass_rate * 2, 15)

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

    if remaining <= 0:
        return 0, 0, 0

    total_power = home_power + away_power

    if total_power <= 0:
        home_share = 0.50
        away_share = 0.50
    else:
        home_share = home_power / total_power
        away_share = away_power / total_power

    # Kalan süre için temel gol beklentisi
    base_expectation = remaining / 90 * 1.35

    home_lambda = base_expectation * home_share
    away_lambda = base_expectation * away_share

    # Geride olan takımın gol arama ihtimaline küçük etki
    if home_goals < away_goals:
        home_lambda *= 1.15
        away_lambda *= 0.95

    elif away_goals < home_goals:
        away_lambda *= 1.15
        home_lambda *= 0.95

    total_lambda = home_lambda + away_lambda

    return home_lambda, away_lambda, total_lambda


# =====================================================
# EN AZ 1 GOL OLMA İHTİMALİ
# =====================================================

def calculate_goal_probability(expected_goals):

    # Poisson: kalan sürede sıfır gol olma olasılığı
    no_goal = math.exp(-expected_goals)

    # En az bir gol olma olasılığı
    at_least_one_goal = 1 - no_goal

    return (
        at_least_one_goal * 100,
        no_goal * 100
    )


def next_goal_estimate(home_lambda, away_lambda):

    total = home_lambda + away_lambda

    if total <= 0:
        return "Gol beklentisi çok düşük"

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

        label = (
            f"{home} {home_goals}-{away_goals} {away} ({minute}')"
        )

        match_options[label] = match

    selected_label = st.selectbox(
        "Analiz etmek istediğin maçı seç",
        list(match_options.keys())
    )

    selected_match = match_options[selected_label]

    st.divider()

    st.caption("Veriler 60 saniyede bir yenilenir.")


# =====================================================
# MAÇ ANALİZİ
# =====================================================

@st.fragment(run_every=60)
def show_match_analysis(match):

    fixture_id = match.get("fixture", {}).get("id")

    home, away = get_teams(match)

    home_goals, away_goals = get_score(match)

    minute = get_minute(match)

    status = match.get("fixture", {}).get(
        "status", {}
    ).get("short", "")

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

    # Kalan sürede en az bir gol ihtimali
    goal_probability, no_goal_probability = calculate_goal_probability(
        total_lambda
    )

    next_goal = next_goal_estimate(
        home_lambda,
        away_lambda
    )

    # =================================================
    # SKOR
    # =================================================

    st.markdown("---")

    st.markdown(f"### {home} - {away}")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Ev sahibi", home)

    with col2:
        st.metric("SKOR", f"{home_goals} - {away_goals}")

    with col3:
        st.metric("Deplasman", away)

    st.markdown(
        f"""
        <div class="info-box">
            <span class="big-number">{minute}'</span>
            &nbsp; Maç durumu: {status}
        </div>
        """,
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
            f"{home} başarılı pas",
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
            f"{away} başarılı pas",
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
    # GOL OLMA İHTİMALİ
    # =================================================

    st.markdown("## 📊 KALAN SÜREDE GOL OLMA İHTİMALİ")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "En az 1 gol olma ihtimali",
            f"%{goal_probability:.1f}"
        )

        st.progress(int(goal_probability))

    with col2:

        st.metric(
            "Gol olmama ihtimali",
            f"%{no_goal_probability:.1f}"
        )

        st.progress(int(no_goal_probability))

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
            "Takım istatistikleri eksik. "
            "Tahmin sınırlı veriye dayanıyor."
        )

    else:

        st.caption(
            "Gol ve baskı olasılıkları mevcut verilerden üretilen "
            "yaklaşık model tahminleridir. Resmî xG veya PPDA değildir."
        )


show_match_analysis(selected_match)
