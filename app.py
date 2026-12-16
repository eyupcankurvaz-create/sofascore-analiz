
import streamlit as st
import requests
import math

# =====================================================
# MATCH IQ - AYARLAR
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
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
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
}

h1, h2, h3 {
    color: #55D6E8 !important;
    font-weight: 800 !important;
}

[data-testid="stSidebar"] {
    background: #0B1220;
}

[data-testid="stMetric"] {
    background: #1B2940;
    border: 1px solid #405778;
    border-radius: 9px;
    padding: 7px;
}

[data-testid="stMetricLabel"] * {
    color: #B9C9DF !important;
    font-size: 11px !important;
}

[data-testid="stMetricValue"] * {
    color: white !important;
    font-size: 19px !important;
    font-weight: 800 !important;
}

.stCaption, [data-testid="stCaptionContainer"] * {
    color: #B9C9DF !important;
}

.stProgress > div > div > div {
    background: #36C6D7;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #172338;
    border: 1px solid #405778;
    border-radius: 11px;
    padding: 5px;
}

[data-testid="stAlert"] {
    background: #1B2940;
    border: 1px solid #405778;
}

[data-testid="stAlert"] p {
    color: white !important;
}

hr {
    border-color: #405778;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API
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
# İSTATİSTİK OKUMA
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


def get_stat(stats, names):

    for item in stats:
        if item.get("type") in names:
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
        get_stat(stats, ["Ball Possession"])
    )

    passes = number(
        get_stat(stats, ["Total Passes", "Total passes"])
    )

    accurate = number(
        get_stat(stats, ["Passes Accurate", "Passes accurate"])
    )

    accuracy = number(
        get_stat(stats, ["Passes %"])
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
    pass_activity = min(100, pass_rate / 15 * 100)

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
        result = "Ev sahibi daha baskılı"

    elif away_percent >= home_percent + 5:
        result = "Deplasman daha baskılı"

    else:
        result = "Baskı dengeli"

    return home_percent, away_percent, result


# =====================================================
# GOL İHTİMALİ HESAPLAMA
# =====================================================

def calculate_goal_model(info, home_pressure, away_pressure):

    remaining, duration = get_remaining_time(info)

    if remaining <= 0:
        return 0, 0, 0

    # Temel kalan gol beklentisi
    total_expected = (remaining / duration) * 1.20

    total_pressure = home_pressure + away_pressure

    if total_pressure <= 0:
        home_share = 0.5
        away_share = 0.5
    else:
        home_share = home_pressure / total_pressure
        away_share = away_pressure / total_pressure

    # Geride olan takımın gol arama ihtimaline küçük etki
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

    home_probability = (
        1 - math.exp(-home_expected)
    ) * 100

    away_probability = (
        1 - math.exp(-away_expected)
    ) * 100

    total_probability = (
        1 - math.exp(-(home_expected + away_expected))
    ) * 100

    return home_probability, away_probability, total_probability


# =====================================================
# İHTİMAL SEVİYESİ
# =====================================================

def get_level(value):

    if value >= 60:
        return "YÜKSEK", "#38D996"

    elif value >= 40:
        return "ORTA", "#FFD166"

    return "DÜŞÜK", "#F08B8B"


# =====================================================
# BAŞLIK
# =====================================================

st.markdown("# ⚽ MATCH IQ")
st.caption("Canlı maçları otomatik tarar ve gol ihtimaline göre sıralar.")


# =====================================================
# CANLI MAÇ EKRANI
# =====================================================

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

        info.update({
            "home_pressure": home_pressure,
            "away_pressure": away_pressure,
            "pressure_text": pressure_text,
            "home_goal": home_goal,
            "away_goal": away_goal,
            "total_goal": total_goal,
            "has_stats": bool(
                home_data["possession"]
                or away_data["possession"]
                or home_data["passes"]
                or away_data["passes"]
            )
        })

        results.append(info)

    if not results:
        st.warning("Analiz edilecek canlı maç bulunamadı.")
        return

    # Gol ihtimali yüksek olanlar en üstte
    results.sort(
        key=lambda x: x["total_goal"],
        reverse=True
    )

    high_count = sum(
        1 for item in results
        if item["total_goal"] >= 60
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Canlı maç", len(results))
    col2.metric("Yüksek gol ihtimalli", high_count)
    col3.metric("Ekranda gösterilen", min(10, len(results)))

    st.markdown("---")
    st.markdown("## 🔥 GOL İHTİMALİ EN YÜKSEK MAÇLAR")

    st.caption("İlk 10 maç • 2 sütun • 5 satır")

    # İlk 10 maç
    visible_matches = results[:10]

    for start in range(0, len(visible_matches), 2):

        columns = st.columns(2, gap="small")

        for offset, col in enumerate(columns):

            index = start + offset

            if index >= len(visible_matches):
                continue

            item = visible_matches[index]

            total = item["total_goal"]
            home_goal = item["home_goal"]
            away_goal = item["away_goal"]

            level, color = get_level(total)

            if item["home_pressure"] > item["away_pressure"] + 5:
                pressure = item["home"]
            elif item["away_pressure"] > item["home_pressure"] + 5:
                pressure = item["away"]
            else:
                pressure = "Dengeli"

            if home_goal > away_goal + 3:
                likely_scorer = item["home"]
            elif away_goal > home_goal + 3:
                likely_scorer = item["away"]
            else:
                likely_scorer = "Dengeli"

            with col:

                with st.container(border=True):

                    st.markdown(
                        f"**{index + 1}. {item['home']} "
                        f"{item['home_goals']}-{item['away_goals']} "
                        f"{item['away']}**"
                    )

                    st.caption(
                        f"{item['league']} • {item['minute']}'"
                    )

                    st.markdown(
                        f"<span style='color:{color};font-weight:800'>"
                        f"{level} GOL İHTİMALİ • %{total:.0f}"
                        f"</span>",
                        unsafe_allow_html=True
                    )

                    st.progress(int(total))

                    st.caption(f"🔥 Baskılı takım: **{pressure}**")

                    st.caption(
                        f"⚽ Gol atmaya yakın: **{likely_scorer}**"
                    )

                    c1, c2 = st.columns(2)

                    c1.metric(
                        "Ev sahibi gol",
                        f"%{home_goal:.0f}"
                    )

                    c2.metric(
                        "Deplasman gol",
                        f"%{away_goal:.0f}"
                    )

                    if not item["has_stats"]:
                        st.caption("⚠️ Sınırlı veri")

    st.markdown("---")

    st.caption(
        "Tahminler yaklaşık model sonuçlarıdır. Baskı; topa sahip olma, "
        "pas temposu ve pas isabetinden tahmin edilir. "
        "Resmî xG veya PPDA değildir. Şut ve korner kullanılmaz."
    )


live_dashboard()
