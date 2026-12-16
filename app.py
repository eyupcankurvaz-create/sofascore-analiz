
import streamlit as st
import requests
import math

# =====================================================
# MATCH IQ
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

if not API_KEY:
    st.error("API_FOOTBALL_KEY bulunamadı. Secrets ayarını kontrol et.")
    st.stop()

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #101827;
}

.stApp p, .stApp label, .stMarkdown p {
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

[data-testid="stMetric"] {
    background: #1B2940;
    border: 1px solid #405778;
    border-radius: 12px;
    padding: 12px;
}

[data-testid="stMetricLabel"] * {
    color: #B9C9DF !important;
}

[data-testid="stMetricValue"] * {
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

[data-testid="stAlert"] {
    background: #1B2940;
    border: 1px solid #405778;
}

[data-testid="stAlert"] p {
    color: white !important;
}

.stCaption, [data-testid="stCaptionContainer"] * {
    color: #B9C9DF !important;
}

.stProgress > div > div > div {
    background: #36C6D7;
}

hr {
    border-color: #405778;
}

.team-name {
    color: white;
    font-size: 19px;
    font-weight: 800;
}

.match-info {
    color: #B9C9DF;
    font-size: 13px;
}

.high {
    color: #38D996;
    font-weight: 800;
}

.medium {
    color: #FFD166;
    font-weight: 800;
}

.low {
    color: #F08B8B;
    font-weight: 800;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API İŞLEMLERİ
# =====================================================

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

        return []

    except requests.RequestException:
        return []


@st.cache_data(ttl=60)
def get_live_matches():
    return api_get("/fixtures", {"live": "all"})


@st.cache_data(ttl=300)
def get_match_stats(fixture_id):
    return api_get(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# MAÇ BİLGİLERİ
# =====================================================

def get_info(match):

    fixture = match.get("fixture", {})
    teams = match.get("teams", {})
    goals = match.get("goals", {})
    league = match.get("league", {})
    status = fixture.get("status", {})

    return {
        "id": fixture.get("id"),
        "home": teams.get("home", {}).get("name", "Ev Sahibi"),
        "away": teams.get("away", {}).get("name", "Deplasman"),
        "home_id": teams.get("home", {}).get("id"),
        "away_id": teams.get("away", {}).get("id"),
        "home_goals": goals.get("home") or 0,
        "away_goals": goals.get("away") or 0,
        "minute": status.get("elapsed") or 0,
        "status": status.get("short", ""),
        "league": league.get("name", "")
    }


def get_remaining_time(info):

    minute = info["minute"]

    if info["status"] in ["ET", "BT"]:
        return max(0, 120 - minute), 120

    return max(0, 90 - minute), 90


# =====================================================
# İSTATİSTİKLER
# =====================================================

def number(value):

    if value is None:
        return 0

    try:
        return float(
            str(value).replace("%", "").replace(",", ".")
        )
    except (ValueError, TypeError):
        return 0


def get_stat(stats, name):

    for item in stats:
        if item.get("type") == name:
            return item.get("value")

    return None


def get_team_stats(match, stats):

    home_id = match.get("teams", {}).get("home", {}).get("id")
    away_id = match.get("teams", {}).get("away", {}).get("id")

    home_stats = []
    away_stats = []

    for item in stats:

        team_id = item.get("team", {}).get("id")

        if team_id == home_id:
            home_stats = item.get("statistics", [])

        elif team_id == away_id:
            away_stats = item.get("statistics", [])

    return home_stats, away_stats


def read_team_data(stats):

    possession = number(
        get_stat(stats, "Ball Possession")
    )

    passes = number(
        get_stat(stats, "Total passes")
    )

    accurate = number(
        get_stat(stats, "Passes accurate")
    )

    accuracy = number(
        get_stat(stats, "Passes %")
    )

    if accuracy == 0 and passes > 0 and accurate > 0:
        accuracy = accurate / passes * 100

    return {
        "possession": possession,
        "passes": passes,
        "accurate": accurate,
        "accuracy": accuracy
    }


# =====================================================
# TAKIM BASKISI
# =====================================================

def calculate_pressure(data, minute):

    possession = data["possession"]
    passes = data["passes"]
    accuracy = data["accuracy"]

    if not possession and not passes and not accuracy:
        return None

    if minute <= 0:
        return None

    pass_rate = passes / minute

    # Pas aktivitesini 0-100 aralığında değerlendir
    pass_activity = min(100, pass_rate / 15 * 100)

    # Baskı tahmini:
    # Topa sahip olma + pas temposu + pas isabeti
    score = (
        possession * 0.45
        + pass_activity * 0.35
        + accuracy * 0.20
    )

    return score


def calculate_team_pressure(home_data, away_data, minute):

    home_score = calculate_pressure(home_data, minute)
    away_score = calculate_pressure(away_data, minute)

    if home_score is None or away_score is None:
        return 50, 50, "Yetersiz veri"

    total = home_score + away_score

    if total <= 0:
        return 50, 50, "Yetersiz veri"

    home_percent = home_score / total * 100
    away_percent = away_score / total * 100

    if home_percent >= away_percent + 5:
        result = "Ev sahibi daha baskılı oynuyor"

    elif away_percent >= home_percent + 5:
        result = "Deplasman daha baskılı oynuyor"

    else:
        result = "Baskı dengeli"

    return home_percent, away_percent, result


# =====================================================
# GOL BEKLENTİSİ VE TAKIM GOL İHTİMALİ
# =====================================================

def calculate_goal_model(info, home_pressure, away_pressure):

    remaining, duration = get_remaining_time(info)

    if remaining <= 0:
        return 0, 0, 0

    # Kalan süreye göre temel gol beklentisi
    total_expected = (remaining / duration) * 1.20

    # Baskı oranını gol beklentisine dağıt
    total_pressure = home_pressure + away_pressure

    if total_pressure <= 0:
        home_share = 0.5
        away_share = 0.5
    else:
        home_share = home_pressure / total_pressure
        away_share = away_pressure / total_pressure

    # Önde olan takımın gol arama payını biraz azalt,
    # geride olan takımın gol arama payını biraz artır.
    if info["minute"] >= 55:

        if info["home_goals"] < info["away_goals"]:
            home_share *= 1.15
            away_share *= 0.90

        elif info["away_goals"] < info["home_goals"]:
            away_share *= 1.15
            home_share *= 0.90

        share_total = home_share + away_share
        home_share /= share_total
        away_share /= share_total

    home_expected = total_expected * home_share
    away_expected = total_expected * away_share

    # Takımların ayrı ayrı en az bir gol atma ihtimali
    home_goal_probability = (
        1 - math.exp(-home_expected)
    ) * 100

    away_goal_probability = (
        1 - math.exp(-away_expected)
    ) * 100

    # Maçta en az bir gol olma ihtimali
    total_goal_probability = (
        1 - math.exp(-(home_expected + away_expected))
    ) * 100

    return (
        home_goal_probability,
        away_goal_probability,
        total_goal_probability
    )


# =====================================================
# OLASILIK ETİKETİ
# =====================================================

def get_level(value):

    if value >= 60:
        return "YÜKSEK", "high"

    elif value >= 40:
        return "ORTA", "medium"

    return "DÜŞÜK", "low"


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown("# ⚽ MATCH IQ")
st.caption(
    "Canlı maç taraması • Takım baskısı • Takım gol ihtimali"
)

st.markdown("---")


@st.fragment(run_every=60)
def live_dashboard():

    matches = get_live_matches()

    if not matches:
        st.warning("Şu anda canlı maç bulunamadı.")
        return

    live_statuses = ["1H", "HT", "2H", "ET", "BT", "LIVE"]

    results = []

    for match in matches:

        info = get_info(match)

        if info["status"] not in live_statuses:
            continue

        stats = get_match_stats(info["id"])

        home_stats, away_stats = get_team_stats(match, stats)

        home_data = read_team_data(home_stats)
        away_data = read_team_data(away_stats)

        home_pressure, away_pressure, pressure_text = (
            calculate_team_pressure(
                home_data,
                away_data,
                info["minute"]
            )
        )

        home_goal, away_goal, total_goal = calculate_goal_model(
            info,
            home_pressure,
            away_pressure
        )

        info["home_pressure"] = home_pressure
        info["away_pressure"] = away_pressure
        info["pressure_text"] = pressure_text

        info["home_goal"] = home_goal
        info["away_goal"] = away_goal
        info["total_goal"] = total_goal

        info["has_stats"] = bool(
            home_data["possession"]
            or away_data["possession"]
            or home_data["passes"]
            or away_data["passes"]
        )

        results.append(info)

    if not results:
        st.warning("Analiz edilecek canlı maç bulunamadı.")
        return

    # En yüksek gol ihtimalli maçlar üste
    results.sort(
        key=lambda x: x["total_goal"],
        reverse=True
    )

    high_count = sum(
        1 for item in results
        if item["total_goal"] >= 60
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Canlı maç", len(results))

    with col2:
        st.metric("Yüksek gol ihtimalli", high_count)

    with col3:
        st.metric("Analiz edilen", len(results))

    st.markdown("---")
    st.markdown("## 🔥 GOL İHTİMALİ YÜKSEK MAÇLAR")

    for index, item in enumerate(results):

        total = item["total_goal"]
        home_goal = item["home_goal"]
        away_goal = item["away_goal"]

        level, css = get_level(total)

        with st.container(border=True):

            st.markdown(
                f"<div class='team-name'>"
                f"{index + 1}. {item['home']} "
                f"{item['home_goals']} - "
                f"{item['away_goals']} {item['away']}"
                f"</div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<div class='match-info'>"
                f"{item['league']} • {item['minute']}'"
                f"</div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<span class='{css}'>{level} GOL İHTİMALİ</span>",
                unsafe_allow_html=True
            )

            st.metric(
                "Maçta en az 1 gol olma ihtimali",
                f"%{total:.1f}"
            )

            st.progress(int(total))

            st.markdown("#### 🏟️ Takım baskısı")

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    f"{item['home']} baskısı",
                    f"%{item['home_pressure']:.1f}"
                )
                st.progress(int(item["home_pressure"]))

            with col2:
                st.metric(
                    f"{item['away']} baskısı",
                    f"%{item['away_pressure']:.1f}"
                )
                st.progress(int(item["away_pressure"]))

            st.info(item["pressure_text"])

            st.markdown("#### ⚽ Hangi takım gol atmaya daha yakın?")

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    f"{item['home']} gol ihtimali",
                    f"%{home_goal:.1f}"
                )

            with col2:
                st.metric(
                    f"{item['away']} gol ihtimali",
                    f"%{away_goal:.1f}"
                )

            if home_goal > away_goal + 3:
                st.success(
                    f"Gol atmaya daha yakın takım: {item['home']}"
                )

            elif away_goal > home_goal + 3:
                st.success(
                    f"Gol atmaya daha yakın takım: {item['away']}"
                )

            else:
                st.info("İki takımın gol ihtimali birbirine yakın.")

            if not item["has_stats"]:
                st.warning(
                    "Bu maçta yeterli takım istatistiği bulunamadı. "
                    "Baskı ve takım gol tahmini güvenilir olmayabilir."
                )

    st.markdown("---")

    st.caption(
        "Tahminler model hesaplamasıdır. Baskı; topa sahip olma, "
        "pas temposu ve pas isabetinden tahmin edilir. "
        "Resmî PPDA veya xG değildir. Şut ve korner kullanılmaz."
    )


live_dashboard()
