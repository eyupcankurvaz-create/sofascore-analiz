
import streamlit as st
import requests
import math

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
# KOMPAKT TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #101827;
}

header[data-testid="stHeader"] {
    height: 1.8rem;
}

.block-container {
    padding-top: 0.7rem !important;
    padding-bottom: 0.3rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    max-width: 100% !important;
}

h1 {
    color: #55D6E8 !important;
    font-size: 25px !important;
    margin: 0 !important;
    padding: 0 !important;
}

h2, h3 {
    color: #55D6E8 !important;
    font-size: 16px !important;
}

p {
    margin-bottom: 2px !important;
}

.stCaption, [data-testid="stCaptionContainer"] * {
    color: #AFC2D9 !important;
    font-size: 10px !important;
}

[data-testid="stMetric"] {
    background: #1B2940;
    border: 1px solid #344966;
    border-radius: 7px;
    padding: 3px 6px !important;
    min-height: 0 !important;
}

[data-testid="stMetricLabel"] {
    font-size: 9px !important;
}

[data-testid="stMetricValue"] {
    font-size: 15px !important;
}

[data-testid="stMetricValue"] * {
    font-size: 15px !important;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #172338;
    border: 1px solid #344966;
    border-radius: 8px;
    padding: 5px 7px !important;
}

[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] {
    gap: 0.18rem !important;
}

.stProgress {
    margin-top: 0 !important;
    margin-bottom: 0 !important;
}

.stProgress > div {
    height: 5px !important;
}

.stProgress > div > div > div {
    background: #36C6D7;
}

[data-testid="column"] {
    padding-left: 3px !important;
    padding-right: 3px !important;
}

hr {
    margin: 5px 0 !important;
    border-color: #344966;
}

footer {
    visibility: hidden;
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
# İSTATİSTİKLER
# =====================================================

def number(value):
    if value is None:
        return 0
    try:
        return float(str(value).replace("%", "").replace(",", "."))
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
    possession = number(get_stat(stats, ["Ball Possession"]))
    passes = number(get_stat(stats, ["Total Passes", "Total passes"]))
    accurate = number(get_stat(stats, ["Passes Accurate", "Passes accurate"]))
    accuracy = number(get_stat(stats, ["Passes %"]))

    if accuracy == 0 and passes > 0 and accurate > 0:
        accuracy = accurate / passes * 100

    return {
        "possession": possession,
        "passes": passes,
        "accuracy": accuracy
    }


# =====================================================
# BASKI HESABI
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

    return (
        possession * 0.45
        + pass_activity * 0.35
        + accuracy * 0.20
    )


def calculate_team_pressure(home_data, away_data, minute):
    home_score = calculate_pressure(home_data, minute)
    away_score = calculate_pressure(away_data, minute)

    if home_score is None or away_score is None:
        return 50, 50, "Veri yetersiz"

    total = home_score + away_score

    if total <= 0:
        return 50, 50, "Veri yetersiz"

    home_percent = home_score / total * 100
    away_percent = away_score / total * 100

    if home_percent >= away_percent + 5:
        result = "Ev sahibi"
    elif away_percent >= home_percent + 5:
        result = "Deplasman"
    else:
        result = "Dengeli"

    return home_percent, away_percent, result


# =====================================================
# GOL MODELİ
# =====================================================

def calculate_goal_model(info, home_pressure, away_pressure):
    remaining, duration = get_remaining_time(info)

    if remaining <= 0:
        return 0, 0, 0

    total_expected = (remaining / duration) * 1.20

    total_pressure = home_pressure + away_pressure

    if total_pressure <= 0:
        home_share = 0.5
        away_share = 0.5
    else:
        home_share = home_pressure / total_pressure
        away_share = away_pressure / total_pressure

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

    home_probability = (1 - math.exp(-home_expected)) * 100
    away_probability = (1 - math.exp(-away_expected)) * 100
    total_probability = (
        1 - math.exp(-(home_expected + away_expected))
    ) * 100

    return home_probability, away_probability, total_probability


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
st.caption("CANLI MAÇ ANALİZİ • 60 SANİYEDE BİR YENİLENİR")


# =====================================================
# CANLI MAÇLAR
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
            "total_goal": total_goal
        })

        results.append(info)

    if not results:
        st.info("Analiz edilecek canlı maç bulunamadı.")
        return

    results.sort(
        key=lambda x: x["total_goal"],
        reverse=True
    )

    # Üst bilgi
    c1, c2, c3 = st.columns(3)
    c1.metric("CANLI", len(results))
    c2.metric("YÜKSEK İHTİMAL", sum(
        1 for x in results if x["total_goal"] >= 60
    ))
    c3.metric("GÖSTERİLEN", min(10, len(results)))

    st.markdown("### 🔥 GOL İHTİMALİ SIRALAMASI")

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
                scorer = item["home"]
            elif away_goal > home_goal + 3:
                scorer = item["away"]
            else:
                scorer = "Dengeli"

            with col:
                with st.container(border=True):

                    # Takım ve skor
                    st.markdown(
                        f"<div style='font-size:13px;font-weight:800;"
                        f"color:#FFFFFF;white-space:nowrap;overflow:hidden;"
                        f"text-overflow:ellipsis;'>"
                        f"{item['home']} "
                        f"<span style='color:#55D6E8;font-size:16px;'>"
                        f"{item['home_goals']} - {item['away_goals']}"
                        f"</span> {item['away']}</div>",
                        unsafe_allow_html=True
                    )

                    st.caption(
                        f"{item['league']} • {item['minute']}'"
                    )

                    # Gol ihtimali
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;"
                        f"align-items:center;margin-top:1px;'>"
                        f"<span style='color:{color};font-size:12px;"
                        f"font-weight:800;'>{level}</span>"
                        f"<span style='color:{color};font-size:17px;"
                        f"font-weight:900;'>%{total:.0f}</span>"
                        f"</div>",
                        unsafe_allow_html=True
                    )

                    st.progress(int(total))

                    # Baskı ve gol ihtimali
                    st.markdown(
                        f"<div style='font-size:10px;color:#C7D5E8;"
                        f"margin-top:2px;'>"
                        f"🔥 Baskı: <b style='color:#FFFFFF'>{pressure}</b>"
                        f" &nbsp; | &nbsp; ⚽ Gol: "
                        f"<b style='color:#FFFFFF'>{scorer}</b>"
                        f"</div>",
                        unsafe_allow_html=True
                    )

                    # Takım ihtimalleri
                    a, b = st.columns(2)

                    a.markdown(
                        f"<div style='font-size:10px;color:#AFC2D9;'>"
                        f"EV SAHİBİ <b style='color:#FFFFFF'>"
                        f"%{home_goal:.0f}</b></div>",
                        unsafe_allow_html=True
                    )

                    b.markdown(
                        f"<div style='font-size:10px;color:#AFC2D9;'>"
                        f"DEPLASMAN <b style='color:#FFFFFF'>"
                        f"%{away_goal:.0f}</b></div>",
                        unsafe_allow_html=True
                    )

    st.caption(
        "Tahminler yaklaşık model hesaplamalarıdır; resmî xG veya PPDA değildir. "
        "Şut ve korner verileri kullanılmaz."
    )


live_dashboard()
