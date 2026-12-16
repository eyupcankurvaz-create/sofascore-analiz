import streamlit as st
import requests
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ — 1 Gol İhtimali",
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

.prob-bar-bg {
    width: 100%;
    height: 12px;
    background: #0d1626;
    border: 1px solid #2e4669;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 8px;
}

.prob-bar-fill-teal {
    height: 100%;
    background: linear-gradient(90deg, #1fa29a, #39d6c4);
    border-radius: 999px;
}

.prob-bar-fill-purple {
    height: 100%;
    background: linear-gradient(90deg, #6c47ff, #a855f7);
    border-radius: 999px;
}

.prob-bar-fill-amber {
    height: 100%;
    background: linear-gradient(90deg, #d97706, #fbbf24);
    border-radius: 999px;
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
# 1 GOL İHTİMALİ MODELİ (HAM VERİ GİZLİ)
# =====================================================

def _get_stat(stats, name):
    for item in stats:
        if item.get("type") == name:
            return item.get("value")
    return None


def _number(value):
    if value is None:
        return 0.0
    if isinstance(value, str):
        value = value.replace("%", "").strip()
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def _sigmoid(x):
    x = max(-20.0, min(20.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def compute_team_goal_rate(stats, minute):
    """
    İç motor: Ham istatistikleri okuyup dakika başına beklenen gol yoğunluğunu (lambda/dk) üretir.
    Bu değerler arayüzde ham istatistik olarak gösterilmez; yalnızca olasılığa dönüştürülür.
    """
    shots = _number(_get_stat(stats, "Total Shots"))
    target = _number(_get_stat(stats, "Shots on Goal"))
    inside = _number(_get_stat(stats, "Shots insidebox"))
    corners = _number(_get_stat(stats, "Corner Kicks"))
    possession = _number(_get_stat(stats, "Ball Possession"))

    eff_min = max(1.0, float(minute))

    # Dakika normalize edilmiş hücum yoğunluğu skoru
    attack_index = (
        (target * 4.2)
        + (inside * 2.6)
        + (shots * 1.2)
        + (corners * 0.9)
        + (max(0.0, possession - 50.0) * 0.08)
    ) / eff_min

    # Dakika başına ortalama gol yoğunluğu (yaklaşık 0.005 - 0.045 aralığı)
    rate_per_min = 0.008 + (_sigmoid((attack_index - 1.4) * 1.6) * 0.032)
    return rate_per_min


def prob_at_least_one_goal(lambda_rate, horizon_minutes):
    """
    Poisson dağılımı ile verilen zaman diliminde (horizon_minutes) en az 1 gol olma ihtimali (%).
    P(N >= 1) = 1 - exp(-lambda * t)
    """
    if horizon_minutes <= 0:
        return 0.0
    lam = max(0.0, lambda_rate * horizon_minutes)
    p = 1.0 - math.exp(-lam)
    return round(min(99.0, max(1.0, p * 100.0)), 1)


def prob_band(prob):
    if prob >= 65.0:
        return "YÜKSEK İHTİMAL"
    elif prob >= 40.0:
        return "ORTA İHTİMAL"
    return "DÜŞÜK İHTİMAL"


def render_bar(pct, variant="teal"):
    clamped = max(0.0, min(100.0, pct))
    cls = {
        "teal": "prob-bar-fill-teal",
        "purple": "prob-bar-fill-purple",
        "amber": "prob-bar-fill-amber",
    }.get(variant, "prob-bar-fill-teal")

    st.markdown(
        f"""
        <div class="prob-bar-bg">
            <div class="{cls}" style="width: {clamped}%;"></div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# SOL MENÜ
# =====================================================

st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("1 GOL OLMA İHTİMALİ MOTORU")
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
        🟢 Şu anda <b>{len(live_matches)}</b> canlı maç listeleniyor.<br>
        Ham istatistikler gizli; yalnızca <b>1 gol olma ihtimali</b> hesaplanır.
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
    '<div class="subtitle">LIVE GOAL PROBABILITY ENGINE • SADECE 1 GOL İHTİMALİ</div>',
    unsafe_allow_html=True
)


# =====================================================
# ANALİZ PANELİ
# =====================================================

@st.fragment(run_every=60)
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

    elapsed = match["fixture"]["status"].get("elapsed")
    minute = elapsed if elapsed is not None else 0

    stats = get_fixture_stats(fixture_id)

    # SKOR
    st.markdown('<div class="section-heading">🏟️ CANLI SKOR</div>', unsafe_allow_html=True)

    score_col1, score_col2, score_col3 = st.columns([1, 1, 1])

    with score_col1:
        st.container(border=True).metric("EV SAHİBİ", home)

    with score_col2:
        st.container(border=True).metric("SKOR", f"{hg} - {ag}")

    with score_col3:
        st.container(border=True).metric("DEPLASMAN", away)

    if elapsed is not None:
        st.caption(f"⏱️ Maç dakikası: {elapsed}'")
    else:
        st.caption("Maç durumu: " + str(match["fixture"]["status"]["short"]))

    # VERİ KONTROLÜ
    if len(stats) < 2:
        st.info("Bu maç için henüz yeterli model verisi bulunmuyor.")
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
        st.info("Takım model verileri henüz hazır değil.")
        return

    # 1 GOL İHTİMALİ HESAPLAMALARI
    home_rate = compute_team_goal_rate(home_stats, minute)
    away_rate = compute_team_goal_rate(away_stats, minute)
    combined_rate = home_rate + away_rate

    rem_match = max(0, 90 - minute)
    rem_half = max(0, 45 - minute) if minute < 45 else 0

    p_next_10 = prob_at_least_one_goal(combined_rate, min(10, rem_match))
    p_rest_match = prob_at_least_one_goal(combined_rate, rem_match)
    p_rest_half = prob_at_least_one_goal(combined_rate, rem_half) if minute < 45 else 0.0

    p_home_1goal = prob_at_least_one_goal(home_rate, rem_match)
    p_away_1goal = prob_at_least_one_goal(away_rate, rem_match)

    # ANA 1 GOL OLMA İHTİMALİ
    st.markdown(
        '<div class="section-heading">⚽ 1 GOL OLMA İHTİMALİ</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        with st.container(border=True):
            st.markdown("### ⚡ ÖNÜMÜZDEKİ 10 DK")
            st.metric("1 GOL İHTİMALİ", f"%{p_next_10}" if rem_match > 0 else "MAÇ BİTTİ")
            st.caption(prob_band(p_next_10) if rem_match > 0 else "Süre tamamlandı")
            render_bar(p_next_10 if rem_match > 0 else 0, "teal")

    with c2:
        with st.container(border=True):
            st.markdown("### 🕒 MAÇ SONUNA KADAR")
            st.metric("1 GOL İHTİMALİ", f"%{p_rest_match}" if rem_match > 0 else "MAÇ BİTTİ")
            st.caption(prob_band(p_rest_match) if rem_match > 0 else "Süre tamamlandı")
            render_bar(p_rest_match if rem_match > 0 else 0, "purple")

    with c3:
        with st.container(border=True):
            if minute < 45:
                st.markdown("### 🌓 İLK YARI SONUNA KADAR")
                st.metric("1 GOL İHTİMALİ", f"%{p_rest_half}")
                st.caption(prob_band(p_rest_half))
                render_bar(p_rest_half, "amber")
            else:
                st.markdown("### 📊 İHTİMAL SEVİYESİ")
                st.metric("GENEL DURUM", prob_band(p_rest_match))
                st.caption("İkinci yarı / maç sonu penceresi")
                render_bar(p_rest_match, "amber")

    # TAKIM BAZLI 1 GOL OLMA İHTİMALİ
    st.markdown(
        '<div class="section-heading">🎯 TAKIM BAZLI 1 GOL İHTİMALİ (MAÇ SONUNA KADAR)</div>',
        unsafe_allow_html=True
    )

    c4, c5 = st.columns(2)

    with c4:
        with st.container(border=True):
            st.markdown("### 🏠 EV SAHİBİ")
            st.subheader(home)
            st.metric("EN AZ 1 GOL İHTİMALİ", f"%{p_home_1goal}" if rem_match > 0 else "-")
            st.caption(prob_band(p_home_1goal) if rem_match > 0 else "Maç tamamlandı")
            render_bar(p_home_1goal if rem_match > 0 else 0, "teal")

    with c5:
        with st.container(border=True):
            st.markdown("### ✈️ DEPLASMAN")
            st.subheader(away)
            st.metric("EN AZ 1 GOL İHTİMALİ", f"%{p_away_1goal}" if rem_match > 0 else "-")
            st.caption(prob_band(p_away_1goal) if rem_match > 0 else "Maç tamamlandı")
            render_bar(p_away_1goal if rem_match > 0 else 0, "purple")

    # ALT BİLGİ
    st.markdown("---")

    st.markdown(
        f"""
        <div class="footer-text">
            MATCH IQ • SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")}
            <br><br>
            Otomatik yenileme: 60 saniye
            <br>
            Ham maç istatistikleri arayüzde gösterilmez; olasılık yüzdeleri arka plandaki model çıktısıdır.
        </div>
        """,
        unsafe_allow_html=True
    )


match_dashboard(st.session_state.selected_fixture_id)
