
import os
import time
import math
import html
import requests
import streamlit as st
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# AYARLAR
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"

API_KEY = st.secrets.get(
    "API_FOOTBALL_KEY",
    os.getenv("API_FOOTBALL_KEY", "")
)

REFRESH_SECONDS = 60
MAX_MATCHES = 10
HISTORY_SECONDS = 900

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #09111e;
    color: white;
}
.block-container {
    max-width: 1450px;
    padding-top: 1rem;
}
header, footer {
    visibility: hidden;
}
.radar-card {
    background: linear-gradient(145deg,#17243a,#101a2b);
    border: 1px solid #293c55;
    border-radius: 13px;
    padding: 12px;
    margin-bottom: 12px;
    min-height: 245px;
}
.league {
    font-size: 10px;
    color: #93a5bd;
    margin-bottom: 12px;
}
.teams {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 5px;
    text-align: center;
}
.team {
    width: 39%;
    font-size: 12px;
    font-weight: bold;
}
.team img {
    width: 29px;
    height: 29px;
    object-fit: contain;
    display: block;
    margin: 0 auto 5px;
}
.score {
    font-size: 23px;
    font-weight: bold;
}
.minute {
    text-align: center;
    color: #ff6969;
    font-size: 11px;
    margin: 9px 0;
}
.stat-line {
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: #b8c6d8;
    margin-top: 8px;
}
.bar {
    height: 6px;
    background: #29364b;
    border-radius: 10px;
    overflow: hidden;
    margin-top: 5px;
}
.fill {
    height: 100%;
    background: #35d98b;
}
.momentum {
    background: #0c1728;
    padding: 9px;
    border-radius: 8px;
    margin-top: 11px;
    font-size: 11px;
    line-height: 1.8;
    color: #c5d0df;
}
.prob {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    margin-top: 9px;
}
.prob-item {
    background: #0c1728;
    border-radius: 7px;
    padding: 7px;
    flex: 1;
    text-align: center;
    font-size: 10px;
    color: #aebed1;
}
.prob-value {
    display: block;
    font-size: 17px;
    font-weight: bold;
    color: #39df91;
    margin-top: 3px;
}
.top-info {
    background: #111e30;
    border: 1px solid #263c56;
    border-radius: 10px;
    padding: 12px;
    margin-bottom: 15px;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API
# =====================================================

@st.cache_data(ttl=50, show_spinner=False)
def api_get(endpoint, api_key):

    response = requests.get(
        f"{API_URL}/{endpoint}",
        headers={"x-apisports-key": api_key},
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))

    return data.get("response", [])


def number_value(value):

    if value is None:
        return None

    if isinstance(value, str):
        value = value.replace("%", "").strip()

    try:
        return float(value)
    except (ValueError, TypeError):
        return None


# =====================================================
# İSTATİSTİKLER
# =====================================================

def get_team_stats(fixture_id):

    rows = api_get(
        f"fixtures/statistics?fixture={fixture_id}",
        API_KEY
    )

    result = {}

    for team_row in rows:

        team_id = str(
            team_row.get("team", {}).get("id", "")
        )

        stats = {}

        for item in team_row.get("statistics", []):

            kind = item.get("type", "")
            value = number_value(item.get("value"))

            if value is None:
                continue

            if kind == "Total Shots":
                stats["shots"] = value

            elif kind == "Shots on Goal":
                stats["sot"] = value

            elif kind == "Shots insidebox":
                stats["box"] = value

            elif kind == "Corner Kicks":
                stats["corners"] = value

            elif kind == "Ball Possession":
                stats["possession"] = value

            elif kind in ("Expected Goals", "expected_goals"):
                stats["xg"] = value

            elif kind == "Dangerous Attacks":
                stats["dangerous"] = value

        if team_id:
            result[team_id] = stats

    return result


# =====================================================
# BASKI HESAPLAMA
# =====================================================

def clamp(value):

    return max(0, min(100, round(value)))


def team_pressure(stats):

    shots = stats.get("shots", 0)
    sot = stats.get("sot", 0)
    box = stats.get("box", 0)
    corners = stats.get("corners", 0)
    dangerous = stats.get("dangerous", 0)

    return clamp(
        shots * 2
        + sot * 8
        + box * 4
        + corners * 3
        + dangerous * 0.35
    )


# =====================================================
# 10 DAKİKALIK İVME
# =====================================================

def save_history(fixture_id, team_stats):

    now = time.time()

    if "history" not in st.session_state:
        st.session_state.history = {}

    history = st.session_state.history.setdefault(
        str(fixture_id), {}
    )

    result = {}

    for team_id, stats in team_stats.items():

        records = history.setdefault(team_id, [])

        records.append({
            "time": now,
            "stats": stats.copy()
        })

        records[:] = [
            item for item in records
            if now - item["time"] <= HISTORY_SECONDS
        ]

        previous = [
            item for item in records
            if 480 <= now - item["time"] <= 720
        ]

        if not previous:

            result[team_id] = {
                "ready": False,
                "score": 0
            }

            continue

        old_record = min(
            previous,
            key=lambda item: abs(
                600 - (now - item["time"])
            )
        )

        old = old_record["stats"]

        diff = {}

        for key in ["shots", "sot", "box", "corners", "dangerous"]:

            diff[key] = max(
                0,
                stats.get(key, 0) - old.get(key, 0)
            )

        momentum = clamp(
            diff["shots"] * 5
            + diff["sot"] * 12
            + diff["box"] * 7
            + diff["corners"] * 5
            + diff["dangerous"] * 0.4
        )

        result[team_id] = {
            "ready": True,
            "score": momentum,
            "diff": diff
        }

    return result


# =====================================================
# GOL BEKLENTİSİ MODELİ
# =====================================================

def remaining_goal_lambda(stats, minute):

    if not stats or minute is None:
        return None

    remaining = max(0, 90 - minute)

    if remaining <= 0:
        return 0.0

    elapsed = max(5, minute)

    # Gerçek xG verisi varsa öncelik ver.
    xg_values = [
        s.get("xg")
        for s in stats.values()
        if s.get("xg") is not None
    ]

    if xg_values:

        current_xg = sum(xg_values)

        rate = current_xg / elapsed

        expected = rate * remaining * 0.85

    else:

        # xG bulunmadığında gerçek şut ve ceza
        # sahası istatistiklerinden yaklaşık model.

        total_sot = sum(
            s.get("sot", 0)
            for s in stats.values()
        )

        total_box = sum(
            s.get("box", 0)
            for s in stats.values()
        )

        total_shots = sum(
            s.get("shots", 0)
            for s in stats.values()
        )

        expected_current = (
            total_sot * 0.22
            + total_box * 0.035
            + total_shots * 0.008
        )

        rate = expected_current / elapsed

        expected = rate * remaining * 0.85

    return max(0.01, min(3.5, expected))


def poisson_probability(lam, required_goals):

    if required_goals <= 0:
        return 100

    if lam is None:
        return None

    probability = 0

    for k in range(required_goals):

        probability += (
            math.exp(-lam)
            * (lam ** k)
            / math.factorial(k)
        )

    return clamp((1 - probability) * 100)


def calculate_markets(match, stats):

    total_goals = (
        match["home_goals"]
        + match["away_goals"]
    )

    minute = match["minute"]

    lam = remaining_goal_lambda(stats, minute)

    if lam is None:
        return None, None

    # 2.5 üst
    if total_goals >= 3:
        over25 = "TAMAMLANDI"
    else:
        required25 = 3 - total_goals

        over25 = poisson_probability(
            lam,
            required25
        )

    # 3.5 üst
    if total_goals >= 4:
        over35 = "TAMAMLANDI"
    else:
        required35 = 4 - total_goals

        over35 = poisson_probability(
            lam,
            required35
        )

    return over25, over35


# =====================================================
# CANLI MAÇLAR
# =====================================================

def get_top_matches():

    live_matches = api_get(
        "fixtures?live=all",
        API_KEY
    )

    results = []
    unavailable = 0

    allowed_statuses = {
        "1H", "2H", "HT", "ET", "BT", "LIVE"
    }

    candidates = []

    for match in live_matches:

        fixture = match.get("fixture", {})
        status = fixture.get("status", {}).get("short")

        if status not in allowed_statuses:
            continue

        minute = fixture.get("status", {}).get("elapsed")

        if minute is None or minute < 5 or minute > 90:
            continue

        candidates.append(match)

    # API kullanımını kontrol altında tut.
    candidates = candidates[:MAX_MATCHES]

    for match in candidates:

        fixture = match.get("fixture", {})
        fixture_id = fixture.get("id")

        try:

            team_stats = get_team_stats(fixture_id)

        except Exception:

            unavailable += 1
            continue

        teams = match.get("teams", {})

        home = teams.get("home", {})
        away = teams.get("away", {})

        home_id = str(home.get("id", ""))
        away_id = str(away.get("id", ""))

        home_stats = team_stats.get(home_id, {})
        away_stats = team_stats.get(away_id, {})

        if not home_stats and not away_stats:

            unavailable += 1
            continue

        home_pressure = team_pressure(home_stats)
        away_pressure = team_pressure(away_stats)

        overall = clamp(
            home_pressure + away_pressure
        )

        momentum = save_history(
            fixture_id,
            team_stats
        )

        hm = momentum.get(
            home_id,
            {"ready": False, "score": 0}
        )

        am = momentum.get(
            away_id,
            {"ready": False, "score": 0}
        )

        momentum_ready = (
            hm["ready"] or am["ready"]
        )

        momentum_score = clamp(
            hm["score"] + am["score"]
        )

        if momentum_ready:

            final_score = clamp(
                overall * 0.45
                + momentum_score * 0.55
            )

        else:

            final_score = overall

        if home_pressure > away_pressure:
            dominant = home.get("name", "")
        elif away_pressure > home_pressure:
            dominant = away.get("name", "")
        else:
            dominant = "Dengeli"

        result = {

            "id": fixture_id,

            "home": home.get("name", ""),
            "away": away.get("name", ""),

            "home_logo": home.get("logo", ""),
            "away_logo": away.get("logo", ""),

            "home_goals": match.get(
                "goals", {}
            ).get("home") or 0,

            "away_goals": match.get(
                "goals", {}
            ).get("away") or 0,

            "minute": fixture.get(
                "status", {}
            ).get("elapsed"),

            "status": fixture.get(
                "status", {}
            ).get("short"),

            "league": match.get(
                "league", {}
            ).get("name", ""),

            "country": match.get(
                "league", {}
            ).get("country", ""),

            "score": final_score,
            "overall": overall,

            "dominant": dominant,

            "momentum_ready": momentum_ready,
            "momentum_score": momentum_score,

            "home_pressure": home_pressure,
            "away_pressure": away_pressure,

            "home_stats": home_stats,
            "away_stats": away_stats,

            "stats": team_stats
        }

        result["over25"], result["over35"] = (
            calculate_markets(result, team_stats)
        )

        results.append(result)

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return results, unavailable


# =====================================================
# KART GÖRÜNÜMÜ
# =====================================================

def market_html(value):

    if value is None:
        return "Veri yok"

    if value == "TAMAMLANDI":
        return "TAMAMLANDI"

    return f"%{value}"


def render_match(match):

    minute = match["minute"]

    home_stats = match["home_stats"]
    away_stats = match["away_stats"]

    home_logo = html.escape(
        match["home_logo"] or ""
    )

    away_logo = html.escape(
        match["away_logo"] or ""
    )

    home_name = html.escape(match["home"])
    away_name = html.escape(match["away"])

    league = html.escape(
        match["country"] + " · " + match["league"]
    )

    score = match["score"]

    momentum_text = (
        f'10 dk ivme: {match["momentum_score"]}/100'
        if match["momentum_ready"]
        else "10 dk ivme: Veri birikiyor"
    )

    over25 = market_html(match["over25"])
    over35 = market_html(match["over35"])

    home_shots = home_stats.get("shots", "-")
    away_shots = away_stats.get("shots", "-")

    home_sot = home_stats.get("sot", "-")
    away_sot = away_stats.get("sot", "-")

    home_pos = home_stats.get("possession")
    away_pos = away_stats.get("possession")

    possession = (
        f"{home_pos}% - {away_pos}%"
        if home_pos is not None and away_pos is not None
        else "Veri yok"
    )

    html_card = f"""
    <div class="radar-card">

        <div class="league">{league}</div>

        <div class="teams">

            <div class="team">
                <img src="{home_logo}">
                {home_name}
            </div>

            <div class="score">
                {match["home_goals"]} - {match["away_goals"]}
            </div>

            <div class="team">
                <img src="{away_logo}">
                {away_name}
            </div>

        </div>

        <div class="minute">
            ● CANLI · {minute}'
        </div>

        <div class="stat-line">
            <span>Gol baskısı</span>
            <b>{score}/100</b>
        </div>

        <div class="bar">
            <div class="fill" style="width:{score}%"></div>
        </div>

        <div class="momentum">

            <b>Önde baskı:</b> {html.escape(match["dominant"])}
            <br>

            <b>Ev sahibi baskısı:</b>
            {match["home_pressure"]}/100
            <br>

            <b>Deplasman baskısı:</b>
            {match["away_pressure"]}/100
            <br>

            <b>Şut:</b> {home_shots} - {away_shots}
            <br>

            <b>İsabetli şut:</b> {home_sot} - {away_sot}
            <br>

            <b>Topla oynama:</b> {possession}
            <br>

            <b>{momentum_text}</b>

        </div>

        <div class="prob">

            <div class="prob-item">
                2.5 ÜST
                <span class="prob-value">{over25}</span>
            </div>

            <div class="prob-item">
                3.5 ÜST
                <span class="prob-value">{over35}</span>
            </div>

        </div>

    </div>
    """

    st.markdown(
        html_card,
        unsafe_allow_html=True
    )


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    """
    <h1 style="font-size:30px">
    ⚽ <span style="color:#35df91">GOL</span> RADAR
    </h1>
    """,
    unsafe_allow_html=True
)

st.caption(
    "Canlı maç taraması · Gerçek API istatistikleri · "
    "60 saniyelik otomatik analiz"
)

if not API_KEY:

    st.error(
        "API anahtarı bulunamadı. "
        "Streamlit Secrets bölümüne API_FOOTBALL_KEY ekle."
    )

    st.stop()


st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)


try:

    with st.spinner("Canlı maçlar analiz ediliyor..."):

        matches, unavailable = get_top_matches()

    st.markdown(
        f"""
        <div class="top-info">
            🟢 Otomatik yenileme: 60 saniye
            &nbsp; | &nbsp;
            ⚽ Analiz edilen: {len(matches)}
            &nbsp; | &nbsp;
            ⚠️ Veri alınamayan: {unavailable}
            &nbsp; | &nbsp;
            🕒 {datetime.now().strftime("%H:%M:%S")}
        </div>
        """,
        unsafe_allow_html=True
    )

    if not matches:

        st.info(
            "Şu anda analiz edilebilen canlı maç bulunamadı."
        )

    else:

        columns = st.columns(2)

        for index, match in enumerate(matches):

            with columns[index % 2]:

                render_match(match)


except Exception as error:

    st.error(
        f"API veri hatası: {error}"
    )


st.markdown("""
---
<small style="color:#8293a9">

Veri kaynağı: API-Football.

Baskı ve ivme puanları canlı istatistiklerden hesaplanır.
2.5 ve 3.5 üst yüzdeleri Poisson tabanlı yaklaşık model
tahminleridir; resmi bahis olasılığı veya garanti değildir.

İlk 10 dakikalık geçmiş veri birikmeden ivme analizi
hazır olmayabilir. xG bulunmayan maçlarda şut verileri
kullanılarak yaklaşık tahmin yapılır.

</small>
""", unsafe_allow_html=True)
