
import os
import time
import requests
import streamlit as st
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# ---------------- AYARLAR ----------------

st.set_page_config(
    page_title="Gol Radar",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"
API_KEY = st.secrets.get(
    "API_FOOTBALL_KEY",
    os.getenv("API_FOOTBALL_KEY", "")
)

REFRESH_SECONDS = 60
HISTORY_SECONDS = 720

# ---------------- TASARIM ----------------

st.markdown("""
<style>
.stApp {
    background: #0b1220;
    color: white;
}
.block-container {
    max-width: 1100px;
    padding-top: 1.5rem;
}
.radar-card {
    background: #151f31;
    border: 1px solid #26364d;
    border-radius: 14px;
    padding: 15px;
    margin-bottom: 12px;
    min-height: 265px;
}
.league {
    color: #9ba9bd;
    font-size: 12px;
    margin-bottom: 15px;
}
.teams {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    text-align: center;
}
.team {
    width: 38%;
    font-size: 13px;
    font-weight: bold;
}
.team img {
    width: 35px;
    height: 35px;
    object-fit: contain;
    display: block;
    margin: 0 auto 7px;
}
.score {
    font-size: 24px;
    font-weight: bold;
    white-space: nowrap;
}
.minute {
    text-align: center;
    color: #ff6464;
    font-size: 12px;
    margin: 12px 0;
}
.pressure {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    margin-top: 12px;
}
.bar {
    height: 8px;
    background: #29364b;
    border-radius: 10px;
    overflow: hidden;
    margin-top: 7px;
}
.fill {
    height: 100%;
    background: #38e08a;
    border-radius: 10px;
}
.momentum {
    background: #101a2a;
    border-radius: 9px;
    padding: 10px;
    margin-top: 12px;
    color: #c4cede;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- API ----------------

def api_get(endpoint):
    response = requests.get(
        f"{API_URL}/{endpoint}",
        headers={"x-apisports-key": API_KEY},
        timeout=25
    )
    response.raise_for_status()

    data = response.json()

    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))

    return data.get("response", [])


def number_value(value):
    if isinstance(value, str):
        value = value.replace("%", "").strip()

    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def get_team_stats(fixture_id):
    rows = api_get(f"fixtures/statistics?fixture={fixture_id}")

    result = {}

    for team_row in rows:
        team_id = team_row.get("team", {}).get("id")
        stats = {}

        for item in team_row.get("statistics", []):
            stat_type = item.get("type", "")
            value = number_value(item.get("value"))

            if stat_type == "Total Shots":
                stats["shots"] = value
            elif stat_type == "Shots on Goal":
                stats["sot"] = value
            elif stat_type == "Corner Kicks":
                stats["corners"] = value
            elif stat_type == "Shots insidebox":
                stats["box"] = value

        if team_id is not None:
            result[str(team_id)] = stats

    return result


# ---------------- PUANLAMA ----------------

def clamp(value):
    return max(0, min(100, round(value)))


def team_pressure(stats):
    return clamp(
        stats.get("shots", 0) * 2
        + stats.get("sot", 0) * 8
        + stats.get("corners", 0) * 3
        + stats.get("box", 0) * 4
    )


def save_and_get_momentum(fixture_id, team_stats):
    now = time.time()

    if "history" not in st.session_state:
        st.session_state.history = {}

    history = st.session_state.history.setdefault(
        str(fixture_id), {}
    )

    output = {}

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
            if 540 <= now - item["time"] <= 660
        ]

        if not previous:
            output[team_id] = {
                "ready": False,
                "score": 0
            }
            continue

        old = min(
            previous,
            key=lambda item: abs(600 - (now - item["time"]))
        )["stats"]

        shots = max(0, stats.get("shots", 0) - old.get("shots", 0))
        sot = max(0, stats.get("sot", 0) - old.get("sot", 0))
        corners = max(0, stats.get("corners", 0) - old.get("corners", 0))
        box = max(0, stats.get("box", 0) - old.get("box", 0))

        score = clamp(
            shots * 5
            + sot * 12
            + corners * 5
            + box * 7
        )

        output[team_id] = {
            "ready": True,
            "score": score
        }

    return output


# ---------------- CANLI MAÇLAR ----------------

def get_top_matches():
    live_matches = api_get("fixtures?live=all")
    results = []

    allowed_statuses = {
        "1H", "2H", "HT", "ET", "BT", "LIVE"
    }

    for match in live_matches:
        fixture = match.get("fixture", {})
        status = fixture.get("status", {}).get("short", "")

        if status not in allowed_statuses:
            continue

        fixture_id = fixture.get("id")
        if not fixture_id:
            continue

        teams = match.get("teams", {})
        home = teams.get("home", {})
        away = teams.get("away", {})

        try:
            team_stats = get_team_stats(fixture_id)
        except Exception:
            continue

        home_id = str(home.get("id", ""))
        away_id = str(away.get("id", ""))

        home_stats = team_stats.get(home_id, {})
        away_stats = team_stats.get(away_id, {})

        if not home_stats and not away_stats:
            continue

        home_pressure = team_pressure(home_stats)
        away_pressure = team_pressure(away_stats)

        overall = clamp(home_pressure + away_pressure)

        momentum = save_and_get_momentum(
            fixture_id, team_stats
        )

        home_momentum = momentum.get(
            home_id, {"ready": False, "score": 0}
        )
        away_momentum = momentum.get(
            away_id, {"ready": False, "score": 0}
        )

        momentum_ready = (
            home_momentum["ready"] or away_momentum["ready"]
        )

        momentum_score = clamp(
            home_momentum["score"] + away_momentum["score"]
        )

        final_score = (
            clamp(overall * 0.45 + momentum_score * 0.55)
            if momentum_ready else overall
        )

        if home_pressure > away_pressure:
            dominant = home.get("name", "Ev sahibi")
        elif away_pressure > home_pressure:
            dominant = away.get("name", "Deplasman")
        else:
            dominant = "Dengeli"

        results.append({
            "id": fixture_id,
            "home": home.get("name", "Ev sahibi"),
            "away": away.get("name", "Deplasman"),
            "home_logo": home.get("logo", ""),
            "away_logo": away.get("logo", ""),
            "home_goals": match.get("goals", {}).get("home") or 0,
            "away_goals": match.get("goals", {}).get("away") or 0,
            "minute": fixture.get("status", {}).get("elapsed"),
            "status": status,
            "league": match.get("league", {}).get("name", ""),
            "country": match.get("league", {}).get("country", ""),
            "score": final_score,
            "overall": overall,
            "dominant": dominant,
            "momentum_ready": momentum_ready,
            "momentum_score": momentum_score,
            "home_pressure": home_pressure,
            "away_pressure": away_pressure
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:4]


# ---------------- KARTLAR ----------------

def render_match(match):
    minute = (
        f'{match["minute"]}\'' 
        if match["minute"] is not None
        else match["status"]
    )

    score = match["score"]

    home_logo = match["home_logo"]
    away_logo = match["away_logo"]

    home_img = (
        f'<img src="{home_logo}">'
        if home_logo else ""
    )
    away_img = (
        f'<img src="{away_logo}">'
        if away_logo else ""
    )

    momentum_text = (
        f'İvme puanı: {match["momentum_score"]}/100'
        if match["momentum_ready"]
        else "Son 10 dakika verisi birikiyor."
    )

    html = f"""
    <div class="radar-card">
        <div class="league">
            {match["country"]} · {match["league"]}
        </div>

        <div class="teams">
            <div class="team">
                {home_img}
                {match["home"]}
            </div>

            <div class="score">
                {match["home_goals"]} - {match["away_goals"]}
            </div>

            <div class="team">
                {away_img}
                {match["away"]}
            </div>
        </div>

        <div class="minute">● CANLI · {minute}</div>

        <div class="pressure">
            <span>Gol baskısı</span>
            <strong>{score}/100</strong>
        </div>

        <div class="bar">
            <div class="fill" style="width:{score}%"></div>
        </div>

        <div class="momentum">
            <b>Önde baskı yapan:</b> {match["dominant"]}
            <br>
            <b>Ev sahibi baskısı:</b> {match["home_pressure"]}/100
            <br>
            <b>Deplasman baskısı:</b> {match["away_pressure"]}/100
            <br>
            <b>{momentum_text}</b>
        </div>
    </div>
    """

    st.markdown(html, unsafe_allow_html=True)


# ---------------- ANA EKRAN ----------------

st.markdown(
    "<h1>⚽ <span style='color:#38e08a'>GOL</span> RADAR</h1>",
    unsafe_allow_html=True
)

st.caption(
    "Canlı maçlar arasından gol baskısı en yüksek 4 karşılaşma."
)

if not API_KEY:
    st.error(
        "API anahtarı bulunamadı. Streamlit Secrets bölümüne "
        "API_FOOTBALL_KEY eklemelisin."
    )
    st.stop()

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

try:
    with st.spinner("Canlı maçlar analiz ediliyor..."):
        matches = get_top_matches()

    st.caption(
        "Son güncelleme: "
        + datetime.now().strftime("%H:%M:%S")
    )

    if not matches:
        st.info("Şu anda analiz edilebilen canlı maç bulunamadı.")
    else:
        columns = st.columns(2)

        for index, match in enumerate(matches):
            with columns[index % 2]:
                render_match(match)

except Exception as error:
    st.error(f"Veri alınamadı: {error}")

st.markdown("""
---
<small>
Gol baskısı puanı gerçek gol olasılığı değildir.
Son 10 dakika ivmesi, uygulamanın açık kaldığı süre boyunca
biriken istatistik farklarından yaklaşık olarak hesaplanır.
</small>
""", unsafe_allow_html=True)
