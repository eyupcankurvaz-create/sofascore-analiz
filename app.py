
import os
import time
import math
import html
import requests
import streamlit as st
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# ==================================================
# AYARLAR
# ==================================================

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

REFRESH = 60
MAX_MATCHES = 10

# ==================================================
# TASARIM
# ==================================================

st.markdown("""
<style>
.stApp {
    background:#09111e;
    color:white;
}
.block-container {
    max-width:1450px;
    padding-top:1rem;
}
header,footer {
    visibility:hidden;
}
.radar-card {
    background:linear-gradient(145deg,#17243a,#101a2b);
    border:1px solid #293c55;
    border-radius:13px;
    padding:13px;
    margin-bottom:12px;
    min-height:270px;
}
.league {
    font-size:10px;
    color:#93a5bd;
    margin-bottom:12px;
}
.teams {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:5px;
    text-align:center;
}
.team {
    width:39%;
    font-size:12px;
    font-weight:bold;
}
.team img {
    width:30px;
    height:30px;
    object-fit:contain;
    display:block;
    margin:auto auto 5px;
}
.score {
    font-size:23px;
    font-weight:bold;
}
.minute {
    text-align:center;
    color:#ff6969;
    font-size:11px;
    margin:10px 0;
}
.stat-line {
    display:flex;
    justify-content:space-between;
    font-size:11px;
    color:#b8c6d8;
    margin-top:8px;
}
.bar {
    height:6px;
    background:#29364b;
    border-radius:10px;
    overflow:hidden;
    margin-top:5px;
}
.fill {
    height:100%;
    background:#35d98b;
}
.momentum {
    background:#0c1728;
    padding:9px;
    border-radius:8px;
    margin-top:11px;
    font-size:11px;
    line-height:1.9;
    color:#c5d0df;
}
.prob {
    display:flex;
    gap:8px;
    margin-top:9px;
}
.prob-item {
    background:#0c1728;
    border-radius:7px;
    padding:7px;
    flex:1;
    text-align:center;
    font-size:10px;
    color:#aebed1;
}
.prob-value {
    display:block;
    font-size:17px;
    font-weight:bold;
    color:#39df91;
    margin-top:3px;
}
.top-info {
    background:#111e30;
    border:1px solid #263c56;
    border-radius:10px;
    padding:12px;
    margin-bottom:15px;
    font-size:12px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# API
# ==================================================

@st.cache_data(ttl=45, show_spinner=False)
def api_get(endpoint, key):

    response = requests.get(
        f"{API_URL}/{endpoint}",
        headers={"x-apisports-key":key},
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))

    return data.get("response",[])


def num(value):

    if value is None:
        return None

    if isinstance(value,str):
        value = value.replace("%","").strip()

    try:
        return float(value)
    except (ValueError,TypeError):
        return None


# ==================================================
# MAÇ İSTATİSTİKLERİ
# ==================================================

def get_stats(fixture_id):

    rows = api_get(
        f"fixtures/statistics?fixture={fixture_id}",
        API_KEY
    )

    result = {}

    for team in rows:

        team_id = str(team.get("team",{}).get("id",""))

        stats = {}

        for item in team.get("statistics",[]):

            kind = item.get("type","")
            value = num(item.get("value"))

            if value is None:
                continue

            mapping = {
                "Total Shots":"shots",
                "Shots on Goal":"sot",
                "Shots insidebox":"box",
                "Corner Kicks":"corners",
                "Ball Possession":"possession",
                "Expected Goals":"xg",
                "Dangerous Attacks":"dangerous"
            }

            if kind in mapping:
                stats[mapping[kind]] = value

        if team_id:
            result[team_id] = stats

    return result


# ==================================================
# BASKI ANALİZİ
# ==================================================

def clamp(value):
    return max(0,min(100,round(value)))


def pressure(stats):

    return clamp(
        stats.get("shots",0)*2
        + stats.get("sot",0)*8
        + stats.get("box",0)*4
        + stats.get("corners",0)*3
        + stats.get("dangerous",0)*0.35
    )


# ==================================================
# İVME TAKİBİ
# ==================================================

def momentum_analysis(fixture_id,stats):

    now = time.time()

    if "history" not in st.session_state:
        st.session_state.history = {}

    history = st.session_state.history.setdefault(
        str(fixture_id),{}
    )

    result = {}

    for team_id,current in stats.items():

        records = history.setdefault(team_id,[])

        records.append({
            "time":now,
            "stats":current.copy()
        })

        records[:] = [
            x for x in records
            if now-x["time"] <= 900
        ]

        previous = [
            x for x in records
            if 480 <= now-x["time"] <= 720
        ]

        if not previous:

            result[team_id] = {
                "ready":False,
                "score":0
            }

            continue

        old = min(
            previous,
            key=lambda x:abs(600-(now-x["time"]))
        )["stats"]

        diff = {}

        for key in [
            "shots","sot","box","corners","dangerous"
        ]:

            diff[key] = max(
                0,
                current.get(key,0)-old.get(key,0)
            )

        value = clamp(
            diff["shots"]*5
            + diff["sot"]*12
            + diff["box"]*7
            + diff["corners"]*5
            + diff["dangerous"]*0.4
        )

        result[team_id] = {
            "ready":True,
            "score":value
        }

    return result


# ==================================================
# GOL OLASILIĞI
# ==================================================

def expected_goals_remaining(stats,minute):

    if not stats or minute is None:
        return None

    remaining = max(0,90-minute)

    if remaining <= 0:
        return 0.0

    elapsed = max(5,minute)

    xg_values = [
        x.get("xg")
        for x in stats.values()
        if x.get("xg") is not None
    ]

    if xg_values:

        current_xg = sum(xg_values)

        expected = (
            current_xg / elapsed
        ) * remaining * 0.85

    else:

        shots = sum(
            x.get("shots",0)
            for x in stats.values()
        )

        sot = sum(
            x.get("sot",0)
            for x in stats.values()
        )

        box = sum(
            x.get("box",0)
            for x in stats.values()
        )

        estimated_xg = (
            sot*0.22
            + box*0.035
            + shots*0.008
        )

        expected = (
            estimated_xg / elapsed
        ) * remaining * 0.85

    return max(0.01,min(3.5,expected))


def poisson(lam,required):

    if lam is None:
        return None

    if required <= 0:
        return 100

    probability = 0

    for k in range(required):

        probability += (
            math.exp(-lam)
            * lam**k
            / math.factorial(k)
        )

    return clamp((1-probability)*100)


def markets(match,stats):

    goals = (
        match["home_goals"]
        + match["away_goals"]
    )

    lam = expected_goals_remaining(
        stats,
        match["minute"]
    )

    if lam is None:
        return None,None

    if goals >= 3:
        over25 = "TAMAMLANDI"
    else:
        over25 = poisson(lam,3-goals)

    if goals >= 4:
        over35 = "TAMAMLANDI"
    else:
        over35 = poisson(lam,4-goals)

    return over25,over35


# ==================================================
# CANLI MAÇ TARAMA
# ==================================================

def get_matches():

    live = api_get(
        "fixtures?live=all",
        API_KEY
    )

    results = []
    unavailable = 0

    allowed = {
        "1H","2H","HT","ET","BT","LIVE"
    }

    candidates = []

    for match in live:

        fixture = match.get("fixture",{})
        status = fixture.get("status",{}).get("short")
        minute = fixture.get("status",{}).get("elapsed")

        if status not in allowed:
            continue

        if minute is None or minute < 5 or minute > 90:
            continue

        candidates.append(match)

    candidates = candidates[:MAX_MATCHES]

    for match in candidates:

        fixture = match.get("fixture",{})
        fixture_id = fixture.get("id")

        try:
            stats = get_stats(fixture_id)
        except Exception:
            unavailable += 1
            continue

        teams = match.get("teams",{})

        home = teams.get("home",{})
        away = teams.get("away",{})

        hid = str(home.get("id",""))
        aid = str(away.get("id",""))

        hs = stats.get(hid,{})
        aws = stats.get(aid,{})

        if not hs and not aws:
            unavailable += 1
            continue

        hp = pressure(hs)
        ap = pressure(aws)

        overall = clamp(hp+ap)

        momentum = momentum_analysis(
            fixture_id,
            stats
        )

        hm = momentum.get(
            hid,{"ready":False,"score":0}
        )

        am = momentum.get(
            aid,{"ready":False,"score":0}
        )

        ready = hm["ready"] or am["ready"]

        momentum_score = clamp(
            hm["score"]+am["score"]
        )

        final_score = (
            clamp(overall*0.45+momentum_score*0.55)
            if ready else overall
        )

        if hp > ap:
            dominant = home.get("name","")
        elif ap > hp:
            dominant = away.get("name","")
        else:
            dominant = "Dengeli"

        item = {

            "home":home.get("name",""),
            "away":away.get("name",""),

            "home_logo":home.get("logo",""),
            "away_logo":away.get("logo",""),

            "home_goals":match.get("goals",{}).get("home") or 0,
            "away_goals":match.get("goals",{}).get("away") or 0,

            "minute":fixture.get("status",{}).get("elapsed"),

            "league":match.get("league",{}).get("name",""),
            "country":match.get("league",{}).get("country",""),

            "score":final_score,

            "dominant":dominant,

            "home_pressure":hp,
            "away_pressure":ap,

            "momentum_score":momentum_score,
            "momentum_ready":ready,

            "home_stats":hs,
            "away_stats":aws,
            "stats":stats
        }

        item["over25"],item["over35"] = markets(
            item,stats
        )

        results.append(item)

    results.sort(
        key=lambda x:x["score"],
        reverse=True
    )

    return results,unavailable


# ==================================================
# KARTLAR
# ==================================================

def market_text(value):

    if value is None:
        return "Veri yok"

    if value == "TAMAMLANDI":
        return "TAMAMLANDI"

    return f"%{value}"


def render_card(m):

    hs = m["home_stats"]
    aws = m["away_stats"]

    home = html.escape(m["home"])
    away = html.escape(m["away"])

    league = html.escape(
        m["country"]+" · "+m["league"]
    )

    home_logo = html.escape(m["home_logo"] or "")
    away_logo = html.escape(m["away_logo"] or "")

    possession = (
        f'{hs["possession"]}% - {aws["possession"]}%'
        if "possession" in hs and "possession" in aws
        else "Veri yok"
    )

    momentum = (
        f'{m["momentum_score"]}/100'
        if m["momentum_ready"]
        else "Veri birikiyor"
    )

    card = f"""
    <div class="radar-card">

        <div class="league">{league}</div>

        <div class="teams">

            <div class="team">
                <img src="{home_logo}">
                {home}
            </div>

            <div class="score">
                {m["home_goals"]} - {m["away_goals"]}
            </div>

            <div class="team">
                <img src="{away_logo}">
                {away}
            </div>

        </div>

        <div class="minute">
            ● CANLI · {m["minute"]}'
        </div>

        <div class="stat-line">
            <span>Gol baskısı</span>
            <b>{m["score"]}/100</b>
        </div>

        <div class="bar">
            <div class="fill" style="width:{m["score"]}%"></div>
        </div>

        <div class="momentum">

            <b>Önde baskı:</b> {html.escape(m["dominant"])}<br>

            <b>Ev sahibi baskısı:</b>
            {m["home_pressure"]}/100<br>

            <b>Deplasman baskısı:</b>
            {m["away_pressure"]}/100<br>

            <b>Şut:</b>
            {hs.get("shots","-")} - {aws.get("shots","-")}<br>

            <b>İsabetli şut:</b>
            {hs.get("sot","-")} - {aws.get("sot","-")}<br>

            <b>Topla oynama:</b>
            {possession}<br>

            <b>Son 10 dakika ivmesi:</b>
            {momentum}

        </div>

        <div class="prob">

            <div class="prob-item">
                2.5 ÜST
                <span class="prob-value">
                    {market_text(m["over25"])}
                </span>
            </div>

            <div class="prob-item">
                3.5 ÜST
                <span class="prob-value">
                    {market_text(m["over35"])}
                </span>
            </div>

        </div>

    </div>
    """

    st.markdown(
        card,
        unsafe_allow_html=True
    )


# ==================================================
# ANA SAYFA
# ==================================================

st.markdown("""
<h1 style="font-size:32px">
⚽ <span style="color:#35df91">GOL</span> RADAR
</h1>
""",unsafe_allow_html=True)

st.caption(
    "CANLI MAÇ ANALİZİ · GERÇEK API VERİSİ · 60 SANİYE"
)

if not API_KEY:

    st.error(
        "API anahtarı bulunamadı. "
        "Streamlit Secrets bölümüne API_FOOTBALL_KEY ekle."
    )

    st.stop()


st_autorefresh(
    interval=REFRESH*1000,
    key="gol_radar_refresh"
)


try:

    with st.spinner("Canlı maçlar taranıyor..."):

        matches,unavailable = get_matches()

    st.markdown(
        f"""
        <div class="top-info">
        🟢 Yenileme: 60 saniye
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
            "Şu anda analiz edilebilen canlı maç yok."
        )

    else:

        columns = st.columns(2)

        for index,match in enumerate(matches):

            with columns[index%2]:
                render_card(match)


except Exception as error:

    st.error(f"API Hatası: {error}")


st.markdown("""
---
<small style="color:#8293a9">
Veri kaynağı API-Football.
Baskı puanı ve ivme istatistiklerden hesaplanır.
Gol yüzdeleri yaklaşık Poisson model tahminidir;
kesin sonuç veya garanti değildir.
xG bulunmayan maçlarda şut istatistikleri kullanılır.
</small>
""",unsafe_allow_html=True)
