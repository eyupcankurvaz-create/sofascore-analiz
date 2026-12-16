
import streamlit as st
import requests
import time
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

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#14243c,#171a32);
    border-right: 1px solid #334b70;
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
    margin: 25px 0 12px;
    color: #e7efff;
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

div[data-testid="stSelectbox"] > div > div {
    background: #233b5c;
    border-color: #47688f;
    color: white;
}

div[data-testid="stSelectbox"] label {
    color: #c8dcf7 !important;
}

div[data-testid="stAlert"] {
    border-radius: 14px;
}

div[data-testid="stButton"] button {
    border-radius: 10px;
    background: #1d456c;
    color: white;
    border: 1px solid #4d83b6;
}

.sidebar-info {
    background: #203956;
    border: 1px solid #42658b;
    border-radius: 12px;
    padding: 14px;
    color: #dceaff;
    font-size: 13px;
}

.footer-text {
    color: #8da6c5;
    text-align: center;
    font-size: 12px;
    padding: 20px 5px;
}

.timer-display {
    font-size: 27px;
    font-weight: 900;
    color: #39d6c4;
    text-align: center;
    letter-spacing: 2px;
    padding: 5px;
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
def get_fixture(fixture_id):
    return api_request("/fixtures", {"id": fixture_id})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# SANİYELİ MAÇ SAYACI
# =====================================================

def get_match_clock(fixture_id, elapsed, status):
    """
    API'den gelen dakika temel alınır.
    Sayaç yerel olarak saniyede bir ilerler.
    API verisi değişince sayaç yeniden eşitlenir.
    """

    timer_key = f"match_timer_{fixture_id}"

    running_statuses = ["1H", "2H", "ET", "LIVE"]

    if elapsed is None:
        return "--:--"

    try:
        elapsed = int(elapsed)
    except (ValueError, TypeError):
        return "--:--"

    now = time.time()

    timer = st.session_state.get(timer_key)

    # İlk sayaç oluşturma
    if timer is None:
        timer = {
            "api_elapsed": elapsed,
            "base_seconds": elapsed * 60,
            "started_at": now,
            "status": status
        }

    # API'den yeni dakika geldiyse senkronize et
    elif (
        timer["api_elapsed"] != elapsed
        or timer["status"] != status
    ):
        timer = {
            "api_elapsed": elapsed,
            "base_seconds": elapsed * 60,
            "started_at": now,
            "status": status
        }

    # Maç devam ediyorsa saniyeleri ilerlet
    if status in running_statuses:
        passed_seconds = int(now - timer["started_at"])
        total_seconds = timer["base_seconds"] + passed_seconds
    else:
        # Devre arası veya maç durmuşsa sayaç sabit kalır
        total_seconds = timer["base_seconds"]

    st.session_state[timer_key] = timer

    minutes = total_seconds // 60
    seconds = total_seconds % 60

    return f"{minutes:02d}:{seconds:02d}"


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


# =====================================================
# SOL MENÜ
# =====================================================

st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("LIVE FOOTBALL INTELLIGENCE")
st.sidebar.markdown("---")

live_matches = get_live_matches()

if not live_matches:
    st.title("⚽ MATCH IQ")
    st.warning("Şu anda canlı maç bulunamadı veya API verisi alınamadı.")
    st.stop()

match_map = {
    match["fixture"]["id"]: match
    for match in live_matches
}

available_ids = list(match_map.keys())

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = available_ids[0]

if st.session_state.selected_fixture_id not in match_map:
    st.session_state.selected_fixture_id = available_ids[0]


def match_label(match_id):
    match = match_map[match_id]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    return f"{home} - {away}"


st.sidebar.markdown("### 🟢 CANLI MAÇLAR")

st.sidebar.markdown(
    f"""
    <div class="sidebar-info">
        🟢 Şu anda <b>{len(live_matches)}</b> canlı maç listeleniyor.
    </div>
    """,
    unsafe_allow_html=True
)

selected_id = st.sidebar.selectbox(
    "Analiz edilecek maçı seç",
    options=available_ids,
    index=available_ids.index(
        st.session_state.selected_fixture_id
    ),
    format_func=match_label,
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")
st.sidebar.info(
    "Seçtiğin maç otomatik analiz edilir. "
    "Maç seçimin korunur."
)


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • FOOTBALL ANALYTICS</div>',
    unsafe_allow_html=True
)


# =====================================================
# ANALİZ PANELİ
# =====================================================

@st.fragment(run_every=1)
def match_dashboard(fixture_id):

    match_data = get_fixture(fixture_id)

    if not match_data:
        st.warning("Maç bilgisi alınamadı.")
        return

    match = match_data[0]

    teams = match["teams"]
    goals = match["goals"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0

    fixture_info = match["fixture"]
    match_status = fixture_info["status"].get("short", "")
    elapsed = fixture_info["status"].get("elapsed")
    minute = elapsed if elapsed is not None else 0

    # SANİYELİ SAAT
    match_clock = get_match_clock(
        fixture_id,
        elapsed,
        match_status
    )

    stats = get_fixture_stats(fixture_id)

    # SKOR

    st.markdown(
        '<div class="section-heading">🏟️ CANLI SKOR</div>',
        unsafe_allow_html=True
    )

    score_col1, score_col2, score_col3 = st.columns([1, 1, 1])

    with score_col1:
        with st.container(border=True):
            st.metric("EV SAHİBİ", home)

    with score_col2:
        with st.container(border=True):
            st.metric("SKOR", f"{hg} - {ag}")
            st.markdown(
                f'<div class="timer-display">⏱️ {match_clock}</div>',
                unsafe_allow_html=True
            )

    with score_col3:
        with st.container(border=True):
            st.metric("DEPLASMAN", away)

    if match_status in ["HT", "BT"]:
        st.caption("⏸️ Devre arası")
    elif match_status in ["FT", "AET", "PEN"]:
        st.caption("🏁 Maç sona erdi")
    elif match_status in ["1H", "2H", "ET", "LIVE"]:
        st.caption("🟢 Maç devam ediyor")
    else:
        st.caption(f"Maç durumu: {match_status}")

    # İSTATİSTİKLER

    if len(stats) < 2:
        st.info("Bu maç için henüz yeterli analiz verisi bulunmuyor.")
        return

    home_id = teams["home"]["id"]
    away_id = teams["away"]["id"]

    stats_map = {
        item.get("team", {}).get("id"): item.get("statistics", [])
        for item in stats
    }

    home_stats = stats_map.get(home_id, [])
    away_stats = stats_map.get(away_id, [])

    if not home_stats or not away_stats:
        st.info("Takım istatistikleri henüz hazır değil.")
        return

    hp, ht = calculate_team(home_stats)
    ap, at = calculate_team(away_stats)

    # BASKI VE TEHDİT

    st.markdown(
        '<div class="section-heading">📊 CANLI MAÇ ANALİZİ</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("### 🟦 BASKI ANALİZİ")
            st.subheader(comparison(hp, ap, home, away))
            st.caption("Takımların oyun baskısı karşılaştırması")

    with col2:
        with st.container(border=True):
            st.markdown("### 🟪 GOL TEHDİDİ")
            st.subheader(threat_comparison(ht, at, home, away))
            st.caption("Hücum istatistiklerinden hesaplanan tehdit")

    # GOL BEKLENTİSİ

    st.markdown(
        '<div class="section-heading">⚽ GOL BEKLENTİSİ</div>',
        unsafe_allow_html=True
    )

    first = first_half_level(ht, at, minute, hg + ag)
    second = second_half_level(ht, at, minute)
    total = goal_level(ht + at)

    c1, c2, c3 = st.columns(3)

    with c1:
        with st.container(border=True):
            st.markdown("### 🟠 İLK YARI")
            st.metric("GOL TEHDİDİ", first)

    with c2:
        with st.container(border=True):
            st.markdown("### 🟢 İKİNCİ YARI")
            st.metric("GOL TEHDİDİ", second)

    with c3:
        with st.container(border=True):
            st.markdown("### 🟡 GENEL MAÇ")
            st.metric("GENEL SEVİYE", total)

    # TAKIM BAZLI TEHDİT

    st.markdown(
        '<div class="section-heading">🎯 TAKIM BAZLI GOL TEHDİDİ</div>',
        unsafe_allow_html=True
    )

    c4, c5 = st.columns(2)

    with c4:
        with st.container(border=True):
            st.markdown("### 🏠 EV SAHİBİ")
            st.subheader(home)
            st.metric("GOL TEHDİDİ", goal_level(ht))

    with c5:
        with st.container(border=True):
            st.markdown("### ✈️ DEPLASMAN")
            st.subheader(away)
            st.metric("GOL TEHDİDİ", goal_level(at))

    # ALT BİLGİ

    st.markdown("---")

    st.markdown(
        f"""
        <div class="footer-text">
            MATCH IQ • SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")}
            <br><br>
            Sayaç saniyede bir ilerler.
            <br>
            API verileri 60 saniyede bir yenilenir.
            <br>
            Analiz seviyeleri istatistik temelli yaklaşık değerlendirmelerdir.
            Gerçek xG veya kesin gol olasılığı değildir.
        </div>
        """,
        unsafe_allow_html=True
    )


match_dashboard(st.session_state.selected_fixture_id)
