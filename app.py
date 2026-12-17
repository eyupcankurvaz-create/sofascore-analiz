
import streamlit as st
import requests
import math

st.set_page_config(page_title="MATCH IQ", page_icon="⚽", layout="wide")

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

if not API_KEY:
    st.error("API_FOOTBALL_KEY bulunamadı.")
    st.stop()

st.markdown("""
<style>
.stApp {background:#17191d;color:#e5e7eb;}
header[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1450px!important;padding:1rem 1.2rem!important;}
h1 {color:#eeeeee!important;font-size:22px!important;}
[data-testid="stCaptionContainer"] {color:#9298a3!important;font-size:11px!important;}
[data-testid="stMetric"] {background:#202329;border:1px solid #30343c;border-radius:7px;padding:8px 11px;}
[data-testid="stMetricLabel"] {color:#9ca3af!important;font-size:11px!important;}
[data-testid="stMetricValue"] {color:#eeeeee!important;font-size:20px!important;}
[data-testid="stVerticalBlockBorderWrapper"] {background:#202329;border:1px solid #30343c;border-radius:9px;padding:10px 12px!important;}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] {gap:.35rem!important;}
[data-testid="column"] {padding-left:5px!important;padding-right:5px!important;}
hr {border-color:#30343c;margin:10px 0;}
footer {display:none;}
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


@st.cache_data(ttl=180)
def get_match_stats(fixture_id):
    return api_get("/fixtures/statistics", {"fixture": fixture_id})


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
        "hg": goals.get("home") or 0,
        "ag": goals.get("away") or 0,
        "minute": status.get("elapsed") or 0,
        "status": status.get("short", ""),
        "league": league.get("name", "")
    }


def number(value):
    if value is None:
        return 0
    try:
        return float(str(value).replace("%", "").replace(",", "."))
    except (ValueError, TypeError):
        return 0


def get_stat(stats, names):
    wanted = [name.lower() for name in names]
    for item in stats:
        if str(item.get("type", "")).lower() in wanted:
            return item.get("value")
    return None


# =====================================================
# TAKIM İSTATİSTİKLERİ
# =====================================================

def get_team_stats(match, stats):
    home_id = match.get("teams", {}).get("home", {}).get("id")
    away_id = match.get("teams", {}).get("away", {}).get("id")

    home_stats, away_stats = [], []

    for item in stats:
        team_id = item.get("team", {}).get("id")
        if team_id == home_id:
            home_stats = item.get("statistics", [])
        elif team_id == away_id:
            away_stats = item.get("statistics", [])

    return home_stats, away_stats


def read_team_data(stats):
    possession = number(get_stat(stats, ["Ball Possession"]))
    passes = number(get_stat(stats, ["Total Passes"]))
    accurate = number(get_stat(stats, ["Passes Accurate"]))
    accuracy = number(get_stat(stats, ["Passes %"]))

    if accuracy == 0 and passes > 0:
        accuracy = accurate / passes * 100

    return {
        "possession": possession,
        "passes": passes,
        "accurate": accurate,
        "accuracy": accuracy
    }


# =====================================================
# TEMPO
# =====================================================

def calculate_tempo(home_data, away_data, minute):
    if minute < 10:
        return None

    total_passes = home_data["passes"] + away_data["passes"]
    total_accurate = home_data["accurate"] + away_data["accurate"]
    possession = home_data["possession"] + away_data["possession"]

    if total_passes <= 0:
        return None

    passes_per_minute = total_passes / minute
    accurate_per_minute = total_accurate / minute

    pass_score = min(100, passes_per_minute / 22 * 100)
    accurate_score = min(100, accurate_per_minute / 19 * 100)
    possession_score = min(100, possession)

    tempo = (
        pass_score * 0.55
        + accurate_score * 0.30
        + possession_score * 0.15
    )

    return {"score": tempo}


# =====================================================
# BASKI
# =====================================================

def pressure_score(data, minute):
    if minute <= 0 or not any(data.values()):
        return None

    pass_activity = min(100, data["passes"] / minute / 15 * 100)

    return (
        data["possession"] * 0.45
        + pass_activity * 0.35
        + data["accuracy"] * 0.20
    )


def calculate_pressure(home_data, away_data, info):
    hp = pressure_score(home_data, info["minute"])
    ap = pressure_score(away_data, info["minute"])

    if hp is None or ap is None or hp + ap <= 0:
        return "Veri yetersiz", 50, 50

    if hp > ap + 5:
        name = info["home"]
    elif ap > hp + 5:
        name = info["away"]
    else:
        name = "Dengeli"

    return name, hp, ap


# =====================================================
# GOL İHTİMALİ
# =====================================================

def calculate_goals(info, hp, ap):
    minute = info["minute"]
    duration = 120 if info["status"] in ["ET", "BT"] else 90
    remaining = max(0, duration - minute)

    if remaining <= 0:
        return 0, 0, 0, "Dengeli"

    expected = remaining / duration * 1.20

    if hp + ap <= 0:
        home_share = away_share = 0.5
    else:
        home_share = hp / (hp + ap)
        away_share = ap / (hp + ap)

    if minute >= 55:
        if info["hg"] < info["ag"]:
            home_share *= 1.15
        elif info["ag"] < info["hg"]:
            away_share *= 1.15

        total_share = home_share + away_share
        home_share /= total_share
        away_share /= total_share

    home_expected = expected * home_share
    away_expected = expected * away_share

    home_prob = (1 - math.exp(-home_expected)) * 100
    away_prob = (1 - math.exp(-away_expected)) * 100
    total_prob = (1 - math.exp(-expected)) * 100

    if home_prob > away_prob + 3:
        scorer = info["home"]
    elif away_prob > home_prob + 3:
        scorer = info["away"]
    else:
        scorer = "Dengeli"

    return home_prob, away_prob, total_prob, scorer


# =====================================================
# GERÇEK DEĞERE GÖRE DOLAN YAN YANA ÇUBUKLAR
# =====================================================

def draw_bars(tempo, goal_probability):

    tempo = max(0, min(100, float(tempo)))
    goal_probability = max(0, min(100, float(goal_probability)))

    st.markdown(
        f"""
        <div style="
            display:grid;
            grid-template-columns:1fr 1fr;
            gap:16px;
            width:100%;
            margin:12px 0 8px 0;
        ">
            <div style="min-width:0;">
                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                    margin-bottom:6px;
                    font-size:11px;
                    color:#c4c7ce;
                ">
                    <span>MAÇ TEMPOSU</span>
                    <b style="color:#43c879;">%{tempo:.0f}</b>
                </div>
                <div style="
                    width:100%;
                    height:11px;
                    background:#383e44;
                    border-radius:20px;
                    overflow:hidden;
                ">
                    <div style="
                        width:{tempo}%;
                        height:100%;
                        background:#43c879;
                        border-radius:20px;
                        transition:width .6s ease;
                    "></div>
                </div>
            </div>

            <div style="min-width:0;">
                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                    margin-bottom:6px;
                    font-size:11px;
                    color:#c4c7ce;
                ">
                    <span>EK GOL İHTİMALİ</span>
                    <b style="color:#43c879;">%{goal_probability:.0f}</b>
                </div>
                <div style="
                    width:100%;
                    height:11px;
                    background:#383e44;
                    border-radius:20px;
                    overflow:hidden;
                ">
                    <div style="
                        width:{goal_probability}%;
                        height:100%;
                        background:#43c879;
                        border-radius:20px;
                        transition:width .6s ease;
                    "></div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# MAÇ KARTI
# =====================================================

def draw_card(item, index, col):

    total = item["total"]

    if total >= 60:
        color = "#75bd91"
    elif total >= 40:
        color = "#d6b76b"
    else:
        color = "#c98282"

    if item["tempo"] >= 70:
        tempo_label = "Çok yüksek"
    elif item["tempo"] >= 50:
        tempo_label = "Yüksek"
    elif item["tempo"] >= 35:
        tempo_label = "Orta"
    else:
        tempo_label = "Düşük"

    with col:
        with st.container(border=True):

            st.markdown(
                f"""
                <div style="display:flex;justify-content:space-between;
                color:#9298a3;font-size:11px;">
                    <span>{item['league']}</span>
                    <span>{item['minute']}'</span>
                </div>
                <div style="text-align:center;margin:8px 0;
                color:#eeeeee;font-size:15px;font-weight:600;">
                    {item['home']}
                    <span style="color:#b8bec8;font-size:19px;margin:0 9px;">
                        {item['hg']} - {item['ag']}
                    </span>
                    {item['away']}
                </div>
                <div style="font-size:11px;color:#b7bdc7;">
                    Maç temposu: <b style="color:#eeeeee;">
                    {item['tempo']:.0f}/100 · {tempo_label}</b>
                </div>
                """,
                unsafe_allow_html=True
            )

            draw_bars(item["tempo"], total)

            st.markdown(
                f"""
                <div style="background:#292d34;border-radius:6px;
                padding:9px;margin-top:8px;font-size:12px;
                color:#c8cbd1;line-height:1.8;">
                    Baskı kuran:
                    <b style="color:#eeeeee;">{item['pressure']}</b>
                    <br>
                    Gol ihtimali yüksek takım:
                    <b style="color:#eeeeee;">{item['scorer']}</b>
                </div>
                <div style="display:flex;justify-content:space-between;
                margin-top:8px;font-size:11px;color:#a5abb5;">
                    <span>{item['home']}:
                    <b style="color:#eeeeee;">%{item['home_prob']:.0f}</b></span>
                    <span>{item['away']}:
                    <b style="color:#eeeeee;">%{item['away_prob']:.0f}</b></span>
                </div>
                """,
                unsafe_allow_html=True
            )


# =====================================================
# CANLI MAÇ ANALİZİ
# =====================================================

@st.fragment(run_every=60)
def live_dashboard():

    matches = get_live_matches()

    if not matches:
        st.info("Şu anda canlı maç bulunamadı.")
        return

    live_statuses = ["1H", "HT", "2H", "ET", "BT", "LIVE"]
    candidates = []

    for match in matches:

        info = get_info(match)

        if info["status"] not in live_statuses:
            continue

        stats = get_match_stats(info["id"])
        home_stats, away_stats = get_team_stats(match, stats)

        home_data = read_team_data(home_stats)
        away_data = read_team_data(away_stats)

        tempo_data = calculate_tempo(
            home_data,
            away_data,
            info["minute"]
        )

        if tempo_data is None:
            continue

        info["tempo"] = tempo_data["score"]
        info["home_data"] = home_data
        info["away_data"] = away_data

        candidates.append(info)

    if not candidates:
        st.info("Tempo analizi için yeterli istatistik bulunamadı.")
        return

    candidates.sort(key=lambda x: x["tempo"], reverse=True)
    selected = candidates[:4]

    for item in selected:

        pressure, hp, ap = calculate_pressure(
            item["home_data"],
            item["away_data"],
            item
        )

        home_prob, away_prob, total, scorer = calculate_goals(
            item,
            hp,
            ap
        )

        item.update({
            "pressure": pressure,
            "home_prob": home_prob,
            "away_prob": away_prob,
            "total": total,
            "scorer": scorer
        })

    st.markdown("# MATCH IQ")
    st.caption("CANLI MAÇ ANALİZİ · EN YÜKSEK TEMPOLU 4 MAÇ")

    a, b, c = st.columns(3)
    a.metric("Canlı maç", len(matches))
    b.metric("Analiz edilen", len(candidates))
    c.metric("Gösterilen", len(selected))

    st.divider()

    left, right = st.columns(2, gap="medium")

    for i, item in enumerate(selected):
        col = left if i % 2 == 0 else right
        draw_card(item, i + 1, col)

    st.caption(
        "Çubukların doluluk oranı hesaplanan yüzdelere eşittir. "
        "Tahminler yaklaşık model sonuçlarıdır; resmî gol beklentisi değildir."
    )


live_dashboard()
