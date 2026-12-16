import streamlit as st
import requests
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =====================================================
# TASARIM (HER SIRAYA 1 MAÇ)
# =====================================================

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: #ffffff;
}

.block-container {
    max-width: 1800px;
    padding: 2rem 2.5rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

h1,h2,h3,p,label {
    color: #f4f7ff !important;
}

.brand {
    font-size: 36px;
    font-weight: 950;
    letter-spacing: 2px;
}

.brand span {
    color: #39d6c4;
}

.subtitle {
    color: #8fa8ca;
    font-size: 13px;
    letter-spacing: 2px;
}

.section-heading {
    font-size: 21px;
    font-weight: 850;
    margin: 26px 0 12px;
    color: #e7efff;
}

.row-header-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 10px;
}

.row-match-title {
    font-size: 22px;
    font-weight: 900;
    color: #ffffff;
}

.rank-pill {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 850;
    background: rgba(57, 214, 196, 0.16);
    color: #39d6c4;
    border: 1px solid rgba(57, 214, 196, 0.4);
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(145deg,#1a2b45,#17243b);
    border: 1px solid #344d70;
    border-radius: 18px;
    box-shadow: 0 8px 25px #0003;
}

div[data-testid="stMetric"] {
    padding: 8px 4px;
}

div[data-testid="stMetricLabel"] {
    color: #a9bfdc !important;
    font-weight: 800;
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-weight: 900;
}

div[data-testid="stAlert"] {
    border-radius: 14px;
}

.footer-text {
    color: #8da6c5;
    text-align: center;
    font-size: 12px;
    padding: 20px 5px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API BAĞLANTISI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}
MAX_SCAN = 15


def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=20
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except requests.exceptions.RequestException:
        return []


# =====================================================
# ÖNBELLEK
# =====================================================

@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# ANALİZ HESAPLAMALARI
# =====================================================

def get_stat(stats, name):
    for item in stats:
        if item.get("type") == name:
            return item.get("value")
    return None


def number(value):
    if value is None:
        return 0

    if isinstance(value, str):
        value = value.replace("%", "")

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0


def calculate_team(stats):
    shots = number(get_stat(stats, "Total Shots"))
    target = number(get_stat(stats, "Shots on Goal"))
    corners = number(get_stat(stats, "Corner Kicks"))
    possession = number(get_stat(stats, "Ball Possession"))
    inside = number(get_stat(stats, "Shots insidebox"))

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

    return pressure, threat


def comparison(a, b, home, away):
    total = a + b

    if total == 0:
        return "Yeterli veri yok"

    if abs(a - b) / total < 0.10:
        return "İki takım dengede"

    return f"{home if a > b else away} daha baskılı"


def threat_comparison(a, b, home, away):
    total = a + b

    if total == 0:
        return "Henüz yeterli veri yok"

    if abs(a - b) / total < 0.10:
        return "Gol tehdidi dengeli"

    return f"{home if a > b else away} daha tehlikeli"


def goal_level(value):
    if value < 15:
        return "DÜŞÜK"
    elif value < 30:
        return "ORTA"
    return "YÜKSEK"


def first_half_level(ht, at, minute, goals):
    if minute >= 45:
        return "İLK YARI TAMAMLANDI"

    remaining = max(0, 45 - minute)
    value = (ht + at) * remaining / 45

    if goals > 0:
        value += 5

    return goal_level(value)


def second_half_level(ht, at, minute):
    if minute >= 90:
        return "MAÇ TAMAMLANDI"

    remaining = max(0, 90 - minute)
    value = (ht + at) * remaining / 90

    return goal_level(value)


def analyze_single_match(match, stats):
    teams = match.get("teams", {})
    goals = match.get("goals", {})

    home = teams.get("home", {}).get("name", "")
    away = teams.get("away", {}).get("name", "")
    home_id = teams.get("home", {}).get("id")
    away_id = teams.get("away", {}).get("id")

    hg = goals.get("home") if goals.get("home") is not None else 0
    ag = goals.get("away") if goals.get("away") is not None else 0

    elapsed = match.get("fixture", {}).get("status", {}).get("elapsed")
    minute = elapsed if elapsed is not None else 0

    if len(stats) < 2:
        return None

    stats_map = {
        item.get("team", {}).get("id"): item.get("statistics", [])
        for item in stats
    }

    home_stats = stats_map.get(home_id, [])
    away_stats = stats_map.get(away_id, [])

    if not home_stats or not away_stats:
        return None

    hp, ht = calculate_team(home_stats)
    ap, at = calculate_team(away_stats)

    remaining = max(0, 90 - minute)
    total_threat = ht + at
    total_pressure = hp + ap
    chance_score = total_threat + (total_pressure * 0.25) + (remaining * 0.2)

    return {
        "fixture_id": match["fixture"]["id"],
        "home": home,
        "away": away,
        "hg": hg,
        "ag": ag,
        "elapsed": elapsed,
        "minute": minute,
        "hp": hp,
        "ht": ht,
        "ap": ap,
        "at": at,
        "total_threat": total_threat,
        "level": goal_level(total_threat),
        "first": first_half_level(ht, at, minute, hg + ag),
        "second": second_half_level(ht, at, minute),
        "total": goal_level(total_threat),
        "chance_score": chance_score,
    }


def get_auto_top4(live_matches_list):
    analyzed = []
    for m in live_matches_list[:MAX_SCAN]:
        fid = m.get("fixture", {}).get("id")
        if not fid:
            continue
        s_list = get_fixture_stats(fid)
        res = analyze_single_match(m, s_list)
        if res:
            analyzed.append(res)

    analyzed.sort(key=lambda x: x["chance_score"], reverse=True)
    return analyzed[:4]


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">AUTO TOP 4 GOAL CHANCE • HER SIRADA 1 MAÇ</div>',
    unsafe_allow_html=True
)


# =====================================================
# OTOMATİK 4 MAÇ PANELİ (HER SIRAYA 1 MAÇ)
# =====================================================

@st.fragment(run_every=60)
def auto_top4_rows():
    live_matches = get_live_matches()

    if not live_matches:
        st.warning("Şu anda canlı maç bulunamadı veya API verisi alınamadı.")
        return

    top4 = get_auto_top4(live_matches)

    if not top4:
        st.info("Gol ihtimali hesaplanacak canlı maç verisi henüz hazır değil.")
        return

    st.markdown(
        '<div class="section-heading">🔥 GOL İHTİMALİ EN YÜKSEK 4 CANLI MAÇ (HER SIRADA 1 MAÇ)</div>',
        unsafe_allow_html=True
    )

    for idx, item in enumerate(top4):
        home = item["home"]
        away = item["away"]
        hg = item["hg"]
        ag = item["ag"]
        elapsed = item["elapsed"]
        min_txt = f"{elapsed}'" if elapsed is not None else "Canlı"

        with st.container(border=True):
            st.markdown(
                f"""
                <div class="row-header-bar">
                    <div class="row-match-title">#{idx + 1} • {home} vs {away}</div>
                    <div class="rank-pill">⏱️ {min_txt} • GOL İHTİMALİ: {item['level']}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            r1, r2, r3, r4, r5 = st.columns([2, 1, 1.5, 1.5, 1.5])
            with r1:
                st.metric("KARŞILAŞMA", f"{home} - {away}")
            with r2:
                st.metric("SKOR", f"{hg} - {ag}")
            with r3:
                st.metric("GOL İHTİMALİ", item["level"])
            with r4:
                st.metric("İLK YARI", item["first"])
            with r5:
                st.metric("İKİNCİ YARI", item["second"])

    st.markdown("---")
    st.markdown(
        f"""
        <div class="footer-text">
            MATCH IQ • SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")}
            <br><br>
            Otomatik yenileme: 60 saniye • Her satırda 1 maç listelenir.
        </div>
        """,
        unsafe_allow_html=True
    )


auto_top4_rows()
