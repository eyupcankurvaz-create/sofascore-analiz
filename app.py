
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
    background: linear-gradient(135deg, #080d1b, #10172b, #111b32);
    color: #f3f6ff;
}

[data-testid="stSidebar"] {
    background: #0b1222;
    border-right: 1px solid #263754;
}

.main-title {
    font-size: 38px;
    font-weight: 900;
    letter-spacing: 2px;
    background: linear-gradient(90deg, #36d1dc, #8b7cff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.subtitle {
    color: #8fa3c7;
    font-size: 14px;
    margin-bottom: 20px;
}

.section-title {
    font-size: 21px;
    font-weight: 800;
    color: #eaf2ff;
    margin-top: 12px;
}

div[data-testid="stMetric"] {
    background: #17243b;
    border: 1px solid #2b4165;
    border-radius: 13px;
    padding: 13px;
}

div[data-testid="stMetricLabel"] {
    color: #9eb2d4;
}

div[data-testid="stMetricValue"] {
    color: #ffffff;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(20, 32, 54, 0.85);
    border: 1px solid #2a4166;
    border-radius: 15px;
}

.stProgress > div > div > div {
    background: linear-gradient(90deg, #27c6d8, #8175ff);
}

div.stButton > button {
    border-radius: 10px;
    border: 1px solid #3b5d91;
    background: #192b48;
    color: white;
}

div.stButton > button:hover {
    border-color: #36d1dc;
    color: #36d1dc;
}

</style>
""", unsafe_allow_html=True)

# =====================================================
# BAŞLIK
# =====================================================

st.markdown('<div class="main-title">⚽ MATCH IQ</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">CANLI MAÇ ANALİZİ • GOL SİNYALLERİ • TAKIM BASKI ANALİZİ</div>',
    unsafe_allow_html=True
)

# =====================================================
# API AYARLARI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets bölümüne API anahtarını eklemelisin.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}

# =====================================================
# API İSTEK FONKSİYONU
# =====================================================

def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=15
        )

        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except Exception:
        return []


# =====================================================
# ÖNBELLEKLİ API VERİLERİ
# =====================================================

@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture(fixture_id):
    data = api_request("/fixtures", {"id": fixture_id})
    return data[0] if data else None


@st.cache_data(ttl=120, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# VERİ DÖNÜŞÜMLERİ
# =====================================================

def number(value):
    if value is None:
        return 0

    try:
        if isinstance(value, str):
            value = value.replace("%", "").strip()

        return float(value)
    except Exception:
        return 0


def get_stat(stats, stat_name):
    for item in stats:
        if item.get("type") == stat_name:
            return number(item.get("value"))

    return 0


def get_match_teams(match):
    teams = match.get("teams", {})
    home = teams.get("home", {}).get("name", "Ev Sahibi")
    away = teams.get("away", {}).get("name", "Deplasman")

    return home, away


def get_score(match):
    goals = match.get("goals", {})

    home = goals.get("home")
    away = goals.get("away")

    return (
        0 if home is None else home,
        0 if away is None else away
    )


def get_minute(match):
    elapsed = match.get("fixture", {}).get("status", {}).get("elapsed")
    return int(elapsed or 0)


def get_status(match):
    return match.get("fixture", {}).get("status", {}).get("short", "")


# =====================================================
# TAKIM İSTATİSTİKLERİ
# =====================================================

def calculate_team(stats):

    shots = get_stat(stats, "Total Shots")
    target = get_stat(stats, "Shots on Goal")
    corners = get_stat(stats, "Corner Kicks")
    possession = get_stat(stats, "Ball Possession")
    inside = get_stat(stats, "Shots insidebox")

    pressure = (
        shots * 2
        + target * 4
        + corners * 2
        + possession * 0.15
        + inside
    )

    threat = (
        target * 5
        + inside * 3
        + shots * 1.5
        + corners
    )

    return {
        "shots": shots,
        "target": target,
        "corners": corners,
        "possession": possession,
        "inside": inside,
        "pressure": pressure,
        "threat": threat
    }


# =====================================================
# BASKI KARŞILAŞTIRMASI
# =====================================================

def calculate_pressure_metrics(home_stats, away_stats, home, away):

    h = calculate_team(home_stats)
    a = calculate_team(away_stats)

    hp = h["pressure"]
    ap = a["pressure"]

    total = hp + ap

    if total > 0:
        home_percent = round(hp / total * 100)
        away_percent = 100 - home_percent
    else:
        home_percent = 50
        away_percent = 50

    difference = round(abs(hp - ap), 1)

    if total == 0:
        winner = "Yeterli veri yok"
    elif abs(hp - ap) / total < 0.10:
        winner = "İki takım dengede"
    elif hp > ap:
        winner = home
    else:
        winner = away

    return {
        "home_pressure": round(hp, 1),
        "away_pressure": round(ap, 1),
        "home_percent": home_percent,
        "away_percent": away_percent,
        "difference": difference,
        "winner": winner,
        "home_stats": h,
        "away_stats": a
    }


# =====================================================
# BASKI SEVİYESİ
# =====================================================

def comparison(home_value, away_value, home, away):

    total = home_value + away_value

    if total == 0:
        return "Yeterli veri bulunmuyor"

    difference = abs(home_value - away_value) / total

    if difference < 0.10:
        return "⚖️ İki takım dengeli oynuyor"

    if home_value > away_value:
        return f"🏠 {home} daha baskılı oynuyor"

    return f"✈️ {away} daha baskılı oynuyor"


def goal_level(intensity):

    if intensity >= 35:
        return "GÜÇLÜ GOL SİNYALİ", "🟢"

    if intensity >= 20:
        return "ORTA GOL SİNYALİ", "🟡"

    return "DÜŞÜK GOL SİNYALİ", "🔴"


# =====================================================
# GOL OLASILIĞI HESAPLAMA
# =====================================================

def poisson_tail(lam, required_goals):

    if required_goals <= 0:
        return 100

    probability = 0

    for k in range(required_goals):
        probability += (
            math.exp(-lam)
            * (lam ** k)
            / math.factorial(k)
        )

    return round(max(0, min(100, (1 - probability) * 100)))


def calculate_over_probabilities(total_goals, minute, intensity):

    if minute >= 90:
        remaining = 0
    else:
        remaining = max(0, 90 - minute)

    intensity_factor = max(
        0.65,
        min(1.60, 0.75 + intensity / 100)
    )

    expected_goals = (
        remaining / 90
        * 1.35
        * intensity_factor
    )

    required_25 = 3 - total_goals
    required_35 = 4 - total_goals

    over25 = (
        poisson_tail(expected_goals, required_25)
        if required_25 > 0 else None
    )

    over35 = (
        poisson_tail(expected_goals, required_35)
        if required_35 > 0 else None
    )

    return over25, over35


def probability_level(probability):

    if probability >= 65:
        return "Yüksek tahmin"

    if probability >= 40:
        return "Orta tahmin"

    return "Düşük tahmin"


# =====================================================
# ÜST MARKETLERİ
# =====================================================

def show_over_markets(total_goals, over25, over35):

    markets = []

    if total_goals < 3 and over25 is not None:
        markets.append(("🟢 2.5 ÜST", over25))

    if total_goals < 4 and over35 is not None:
        markets.append(("🟣 3.5 ÜST", over35))

    if not markets:
        return

    columns = st.columns(len(markets))

    for col, (title, probability) in zip(columns, markets):

        with col:
            with st.container(border=True):
                st.markdown(f"### {title}")
                st.metric(
                    "TAHMİNİ OLASILIK",
                    f"%{probability}",
                    probability_level(probability)
                )


# =====================================================
# GOL SİNYALİ HESAPLAMA
# =====================================================

def calculate_goal_signal(match, stats):

    if len(stats) < 2:
        return None

    minute = get_minute(match)
    status = get_status(match)

    if minute < 15:
        return None

    if status not in ["1H", "2H", "ET", "LIVE"]:
        return None

    home, away = get_match_teams(match)
    home_goals, away_goals = get_score(match)

    home_stats = stats[0].get("statistics", [])
    away_stats = stats[1].get("statistics", [])

    pressure = calculate_pressure_metrics(
        home_stats,
        away_stats,
        home,
        away
    )

    h = pressure["home_stats"]
    a = pressure["away_stats"]

    total_shots = h["shots"] + a["shots"]
    total_target = h["target"] + a["target"]
    total_corners = h["corners"] + a["corners"]
    total_inside = h["inside"] + a["inside"]

    raw_score = (
        total_target * 4
        + total_inside * 1.5
        + total_shots * 0.8
        + total_corners * 1.2
    )

    intensity = raw_score / max(minute, 1) * 60

    if minute < 25 and total_target < 2:
        intensity = min(intensity, 19)

    level, emoji = goal_level(intensity)

    total_goals = home_goals + away_goals

    over25, over35 = calculate_over_probabilities(
        total_goals,
        minute,
        intensity
    )

    return {
        "home": home,
        "away": away,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "total_goals": total_goals,
        "minute": minute,
        "intensity": round(intensity, 1),
        "level": level,
        "emoji": emoji,
        "pressure": pressure,
        "shots": total_shots,
        "target": total_target,
        "corners": total_corners,
        "inside": total_inside,
        "over25": over25,
        "over35": over35
    }


# =====================================================
# GOL SİNYAL PANELİ
# =====================================================

@st.fragment(run_every=120)
def goal_signals_panel():

    st.markdown(
        '<div class="section-title">🚨 CANLI GOL SİNYALLERİ</div>',
        unsafe_allow_html=True
    )

    matches = get_live_matches()

    if not matches:
        st.info("Şu anda canlı maç bulunamadı.")
        return

    signals = []

    scan_matches = matches[:10]

    progress = st.progress(0)

    for index, match in enumerate(scan_matches):

        fixture_id = match.get("fixture", {}).get("id")

        if fixture_id:

            stats = get_fixture_stats(fixture_id)

            signal = calculate_goal_signal(match, stats)

            if signal:
                signal["match_id"] = fixture_id
                signals.append(signal)

        progress.progress((index + 1) / len(scan_matches))

    progress.empty()

    order = {
        "GÜÇLÜ GOL SİNYALİ": 3,
        "ORTA GOL SİNYALİ": 2,
        "DÜŞÜK GOL SİNYALİ": 1
    }

    signals.sort(
        key=lambda x: (
            order.get(x["level"], 0),
            x["intensity"]
        ),
        reverse=True
    )

    strong = sum(1 for x in signals if x["level"] == "GÜÇLÜ GOL SİNYALİ")
    medium = sum(1 for x in signals if x["level"] == "ORTA GOL SİNYALİ")

    c1, c2, c3 = st.columns(3)

    c1.metric("TARANAN MAÇ", len(scan_matches))
    c2.metric("GÜÇLÜ SİNYAL", strong)
    c3.metric("ORTA SİNYAL", medium)

    if not signals:
        st.info("Şu an analiz için yeterli istatistiğe sahip maç bulunamadı.")
        return

    for item in signals:

        with st.container(border=True):

            st.markdown(
                f"### {item['home']}  {item['home_goals']} - "
                f"{item['away_goals']}  {item['away']}"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric("DAKİKA", f"{item['minute']}'")
            c2.metric("GOL SİNYALİ", item["level"])
            c3.metric("GOL YOĞUNLUĞU", item["intensity"])

            st.markdown(
                f"{item['emoji']} **{item['level']}**"
            )

            # TAKIM BASKI KARŞILAŞTIRMASI

            st.markdown("#### 📊 TAKIM BASKI KARŞILAŞTIRMASI")

            pressure = item["pressure"]

            p1, p2 = st.columns(2)

            with p1:
                st.metric(
                    f"🏠 {item['home']}",
                    f"%{pressure['home_percent']}",
                    f"{pressure['home_pressure']} baskı puanı"
                )
                st.progress(pressure["home_percent"] / 100)

            with p2:
                st.metric(
                    f"✈️ {item['away']}",
                    f"%{pressure['away_percent']}",
                    f"{pressure['away_pressure']} baskı puanı"
                )
                st.progress(pressure["away_percent"] / 100)

            st.info(
                f"⚡ Baskı değerlendirmesi: **{pressure['winner']}**"
                f" | Baskı puanı farkı: **{pressure['difference']}**"
            )

            st.caption(
                f"Toplam şut: {item['shots']} | "
                f"İsabetli şut: {item['target']} | "
                f"Ceza sahası içi şut: {item['inside']} | "
                f"Korner: {item['corners']}"
            )

            if item["total_goals"] < 4:
                st.markdown("#### ⚽ ÜST ANALİZİ")
                show_over_markets(
                    item["total_goals"],
                    item["over25"],
                    item["over35"]
                )


# =====================================================
# CANLI MAÇ LİSTESİ
# =====================================================

matches = get_live_matches()

st.sidebar.markdown("## ⚽ CANLI MAÇLAR")

if not matches:

    st.sidebar.info("Canlı maç bulunamadı.")
    selected_id = None

else:

    match_options = {}

    for match in matches:

        fixture = match.get("fixture", {})
        fixture_id = fixture.get("id")

        home, away = get_match_teams(match)
        home_goals, away_goals = get_score(match)
        minute = get_minute(match)

        label = (
            f"{home} {home_goals}-{away_goals} {away} "
            f"({minute}')"
        )

        match_options[label] = fixture_id

    selected_label = st.sidebar.selectbox(
        "Analiz etmek istediğin maçı seç",
        list(match_options.keys())
    )

    selected_id = match_options[selected_label]

    if st.sidebar.button("🔄 Canlı maç listesini yenile"):
        get_live_matches.clear()
        get_fixture.clear()
        get_fixture_stats.clear()
        st.rerun()


# =====================================================
# ANA EKRAN
# =====================================================

left, right = st.columns([1.55, 1])

with left:
    goal_signals_panel()

with right:
    st.markdown(
        '<div class="section-title">📡 ANALİZ BİLGİSİ</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):
        st.markdown("### MATCH IQ")

        st.write("Canlı maç istatistiklerini analiz eder.")

        st.write("🟢 Güçlü gol sinyali")
        st.write("🟡 Orta gol sinyali")
        st.write("🔴 Düşük gol sinyali")

        st.caption(
            "Gol olasılıkları istatistiklerden üretilen yaklaşık "
            "tahminlerdir. Kesin sonuç veya gerçek xG değeri değildir."
        )


# =====================================================
# SEÇİLEN MAÇIN DETAY ANALİZİ
# =====================================================

st.divider()

st.markdown(
    '<div class="section-title">🎯 SEÇİLEN MAÇIN DETAYLI ANALİZİ</div>',
    unsafe_allow_html=True
)


@st.fragment(run_every=1)
def match_dashboard(fixture_id):

    match = get_fixture(fixture_id)

    if not match:
        st.warning("Maç bilgisi alınamadı.")
        return

    stats = get_fixture_stats(fixture_id)

    home, away = get_match_teams(match)
    home_goals, away_goals = get_score(match)

    minute = get_minute(match)
    status = get_status(match)

    fixture = match.get("fixture", {})
    status_data = fixture.get("status", {})
    elapsed = status_data.get("elapsed") or 0

    # Yerel saat ilerlemesi: API isteği oluşturmaz.
    if status in ["1H", "2H", "ET", "LIVE"] and elapsed:
        now = time.time()

        if (
            "clock_fixture_id" not in st.session_state
            or st.session_state.clock_fixture_id != fixture_id
            or st.session_state.clock_api_minute != elapsed
        ):
            st.session_state.clock_fixture_id = fixture_id
            st.session_state.clock_api_minute = elapsed
            st.session_state.clock_start_time = now

        extra_seconds = int(
            now - st.session_state.clock_start_time
        )

        displayed_minute = elapsed + extra_seconds // 60
        displayed_second = extra_seconds % 60

        clock_text = (
            f"{displayed_minute}:{displayed_second:02d}"
        )

    else:
        clock_text = (
            f"{elapsed}'" if elapsed else status
        )

    # MAÇ SKORU

    with st.container(border=True):

        st.markdown(
            f"## {home}  {home_goals} - {away_goals}  {away}"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric("MAÇ DAKİKASI", clock_text)
        c2.metric("MAÇ DURUMU", status)
        c3.metric("TOPLAM GOL", home_goals + away_goals)

    if len(stats) < 2:
        st.warning("Maç istatistikleri henüz alınamadı.")
        return

    home_stats = stats[0].get("statistics", [])
    away_stats = stats[1].get("statistics", [])

    h = calculate_team(home_stats)
    a = calculate_team(away_stats)

    pressure = calculate_pressure_metrics(
        home_stats,
        away_stats,
        home,
        away
    )

    # TAKIM BASKI ANALİZİ

    st.markdown("### 🔥 TAKIM BASKI ANALİZİ")

    with st.container(border=True):

        st.markdown(
            f"**{comparison(h['pressure'], a['pressure'], home, away)}**"
        )

        c1, c2 = st.columns(2)

        with c1:
            st.metric(
                f"🏠 {home} baskı puanı",
                pressure["home_pressure"],
                f"%{pressure['home_percent']} baskı payı"
            )
            st.progress(pressure["home_percent"] / 100)

        with c2:
            st.metric(
                f"✈️ {away} baskı puanı",
                pressure["away_pressure"],
                f"%{pressure['away_percent']} baskı payı"
            )
            st.progress(pressure["away_percent"] / 100)

        st.info(
            f"⚡ Daha baskılı takım: **{pressure['winner']}** "
            f"| Baskı puanı farkı: **{pressure['difference']}**"
        )

    # İSTATİSTİK KARŞILAŞTIRMASI

    st.markdown("### 📊 MAÇ İSTATİSTİKLERİ")

    stat_rows = [
        ("Toplam şut", "shots"),
        ("İsabetli şut", "target"),
        ("Ceza sahası içi şut", "inside"),
        ("Korner", "corners"),
        ("Topa sahip olma", "possession")
    ]

    for label, key in stat_rows:

        col1, col2, col3 = st.columns([1, 2, 1])

        col1.metric(home, h[key])
        col2.markdown(
            f"<div style='text-align:center;padding-top:22px;"
            f"font-weight:700;color:#a9c0e8'>{label}</div>",
            unsafe_allow_html=True
        )
        col3.metric(away, a[key])

    # GOL TEHDİDİ

    st.markdown("### ⚽ GOL TEHDİDİ")

    total_threat = h["threat"] + a["threat"]

    if total_threat > 0:
        home_threat_percent = round(
            h["threat"] / total_threat * 100
        )
        away_threat_percent = 100 - home_threat_percent
    else:
        home_threat_percent = 50
        away_threat_percent = 50

    c1, c2 = st.columns(2)

    c1.metric(
        f"{home} gol tehdidi",
        round(h["threat"], 1),
        f"%{home_threat_percent}"
    )

    c2.metric(
        f"{away} gol tehdidi",
        round(a["threat"], 1),
        f"%{away_threat_percent}"
    )

    # ÜST ANALİZİ

    total_goals = home_goals + away_goals

    raw_intensity = (
        h["target"] + a["target"]
    ) * 4 + (
        h["inside"] + a["inside"]
    ) * 1.5 + (
        h["shots"] + a["shots"]
    ) * 0.8 + (
        h["corners"] + a["corners"]
    ) * 1.2

    intensity = raw_intensity / max(minute, 1) * 60

    if minute < 25 and h["target"] + a["target"] < 2:
        intensity = min(intensity, 19)

    over25, over35 = calculate_over_probabilities(
        total_goals,
        minute,
        intensity
    )

    if total_goals < 4:

        st.markdown("### 🎯 ÜST ANALİZİ")

        show_over_markets(
            total_goals,
            over25,
            over35
        )

    # SON BİLGİ

    st.caption(
        "Baskı puanı; şut, isabetli şut, korner, topa sahip olma "
        "ve ceza sahası içi şut verilerinden hesaplanır. "
        "Tek başına gol garantisi değildir."
    )


if selected_id:
    match_dashboard(selected_id)
else:
    st.info("Detaylı analiz için sol menüden canlı bir maç seç.")
