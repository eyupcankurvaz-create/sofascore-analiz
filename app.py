import streamlit as st
import requests
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ — En Yüksek 4 Gol İhtimali",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# TASARIM (BÜYÜK YAZILAR & KOYU TEMA)
# =====================================================

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: #ffffff;
    font-size: 16px;
}

.block-container {
    max-width: 1850px;
    padding: 2rem 2.5rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#14243c,#171a32);
    border-right: 1px solid #334b70;
}

h1 {
    font-size: 34px !important;
    color: #f4f7ff !important;
}

h2 {
    font-size: 26px !important;
    color: #f4f7ff !important;
}

h3 {
    font-size: 21px !important;
    line-height: 1.35 !important;
    color: #f4f7ff !important;
}

p, label, .stMarkdown, .stCaption {
    color: #f4f7ff !important;
}

.stCaption {
    font-size: 15px !important;
    color: #b7cde8 !important;
}

.brand {
    font-size: 40px;
    font-weight: 950;
    letter-spacing: 2px;
}

.brand span {
    color: #39d6c4;
}

.subtitle {
    color: #9cb6d8;
    font-size: 15px;
    letter-spacing: 1.5px;
    font-weight: 600;
}

.section-heading {
    font-size: 25px;
    font-weight: 900;
    margin: 28px 0 14px;
    color: #eef5ff;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(145deg,#1a2b45,#17243b);
    border: 1px solid #38547a;
    border-radius: 18px;
    padding: 8px;
    box-shadow: 0 8px 25px #0004;
}

div[data-testid="stMetric"] {
    padding: 10px 4px;
}

div[data-testid="stMetricLabel"] {
    color: #bdd2ee !important;
    font-size: 14px !important;
    font-weight: 800;
    letter-spacing: 0.5px;
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-size: 34px !important;
    font-weight: 950;
}

div[data-testid="stSelectbox"] > div > div {
    background: #233b5c;
    border-color: #47688f;
    color: white;
    font-size: 15px;
}

div[data-testid="stSelectbox"] label {
    color: #d6e6fa !important;
    font-size: 15px !important;
    font-weight: 700;
}

div[data-testid="stAlert"] {
    border-radius: 14px;
    font-size: 15px;
}

div[data-testid="stButton"] button {
    border-radius: 11px;
    background: #1d4d78;
    color: #ffffff;
    border: 1px solid #538ec4;
    font-size: 15px;
    font-weight: 800;
    padding: 0.55rem 1rem;
}

div[data-testid="stButton"] button:hover {
    background: #256196;
    border-color: #72aee3;
}

.sidebar-info {
    background: #203956;
    border: 1px solid #42658b;
    border-radius: 12px;
    padding: 15px;
    color: #e6f1ff;
    font-size: 15px;
    line-height: 1.5;
}

.card-top-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
}

.rank-badge {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 850;
    letter-spacing: 0.8px;
    background: rgba(57, 214, 196, 0.16);
    color: #4ef0dd;
    border: 1px solid rgba(57, 214, 196, 0.45);
}

.minute-badge {
    display: inline-block;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 900;
    letter-spacing: 0.5px;
    background: rgba(251, 191, 36, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(251, 191, 36, 0.45);
}

.prob-bar-bg {
    width: 100%;
    height: 14px;
    background: #0d1626;
    border: 1px solid #2e4669;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 10px;
    margin-bottom: 8px;
}

.prob-bar-fill-teal {
    height: 100%;
    background: linear-gradient(90deg, #1fa29a, #39d6c4);
    border-radius: 999px;
}

.prob-bar-fill-purple {
    height: 100%;
    background: linear-gradient(90deg, #6c47ff, #b16bff);
    border-radius: 999px;
}

.prob-bar-fill-amber {
    height: 100%;
    background: linear-gradient(90deg, #d97706, #fbbf24);
    border-radius: 999px;
}

.footer-text {
    color: #9cb6d8;
    text-align: center;
    font-size: 14px;
    padding: 22px 8px;
    line-height: 1.6;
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
MAX_SCAN_MATCHES = 40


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


def format_minute_label(elapsed, status_short):
    extra = ""
    if elapsed is not None:
        return f"⏱️ {elapsed}'"
    if status_short:
        return f"⏱️ {status_short}"
    return "⏱️ Canlı"


def compute_team_goal_rate(stats, minute):
    shots = _number(_get_stat(stats, "Total Shots"))
    target = _number(_get_stat(stats, "Shots on Goal"))
    inside = _number(_get_stat(stats, "Shots insidebox"))
    corners = _number(_get_stat(stats, "Corner Kicks"))
    possession = _number(_get_stat(stats, "Ball Possession"))

    eff_min = max(1.0, float(minute))

    attack_index = (
        (target * 4.2)
        + (inside * 2.6)
        + (shots * 1.2)
        + (corners * 0.9)
        + (max(0.0, possession - 50.0) * 0.08)
    ) / eff_min

    rate_per_min = 0.008 + (_sigmoid((attack_index - 1.4) * 1.6) * 0.032)
    return rate_per_min


def prob_at_least_one_goal(lambda_rate, horizon_minutes):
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


def build_match_analysis(match, stats=None):
    teams = match["teams"]
    goals = match["goals"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]
    home_id = teams["home"]["id"]
    away_id = teams["away"]["id"]

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0

    elapsed = match["fixture"]["status"].get("elapsed")
    minute = elapsed if elapsed is not None else 0
    status_short = str(match["fixture"]["status"].get("short", ""))
    minute_label = format_minute_label(elapsed, status_short)

    rem_match = max(0, 90 - minute)
    rem_half = max(0, 45 - minute) if minute < 45 else 0

    home_stats = []
    away_stats = []

    if stats and len(stats) >= 2:
        stats_map = {
            item.get("team", {}).get("id"): item.get("statistics", [])
            for item in stats
        }
        home_stats = stats_map.get(home_id, [])
        away_stats = stats_map.get(away_id, [])

    if home_stats and away_stats:
        home_rate = compute_team_goal_rate(home_stats, minute)
        away_rate = compute_team_goal_rate(away_stats, minute)
    else:
        base_factor = 0.015 if minute >= 60 else 0.012
        home_rate = base_factor
        away_rate = base_factor * 0.92

    combined_rate = home_rate + away_rate

    p_next_10 = prob_at_least_one_goal(combined_rate, min(10, rem_match))
    p_rest_match = prob_at_least_one_goal(combined_rate, rem_match)
    p_rest_half = prob_at_least_one_goal(combined_rate, rem_half) if minute < 45 else 0.0
    p_home_1goal = prob_at_least_one_goal(home_rate, rem_match)
    p_away_1goal = prob_at_least_one_goal(away_rate, rem_match)

    rank_score = (p_rest_match * 0.65) + (p_next_10 * 0.35)

    return {
        "fixture_id": match["fixture"]["id"],
        "league": match.get("league", {}).get("name", ""),
        "home": home,
        "away": away,
        "hg": hg,
        "ag": ag,
        "elapsed": elapsed,
        "minute": minute,
        "minute_label": minute_label,
        "status_short": status_short,
        "rem_match": rem_match,
        "p_next_10": p_next_10,
        "p_rest_match": p_rest_match,
        "p_rest_half": p_rest_half,
        "p_home_1goal": p_home_1goal,
        "p_away_1goal": p_away_1goal,
        "rank_score": round(rank_score, 2),
    }


@st.cache_data(ttl=60, show_spinner=False)
def get_top_4_goal_matches(live_ids_tuple, live_matches_snapshot):
    results = []
    snapshot_map = {m["fixture"]["id"]: m for m in live_matches_snapshot}

    for fid in live_ids_tuple[:MAX_SCAN_MATCHES]:
        m_obj = snapshot_map.get(fid)
        if not m_obj:
            m_list = get_fixture(fid)
            m_obj = m_list[0] if m_list else None
        if not m_obj:
            continue

        s_list = get_fixture_stats(fid)
        analyzed = build_match_analysis(m_obj, s_list)
        if analyzed and analyzed["rem_match"] > 0:
            results.append(analyzed)

    results.sort(key=lambda x: x["rank_score"], reverse=True)
    return results[:4]


# =====================================================
# SOL MENÜ
# =====================================================

st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("EN YÜKSEK 4 GOL İHTİMALİ")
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

available_ids = tuple(match_map.keys())
top_4_matches = get_top_4_goal_matches(available_ids, tuple(live_matches))

if "selected_fixture_id" not in st.session_state:
    if top_4_matches:
        st.session_state.selected_fixture_id = top_4_matches[0]["fixture_id"]
    else:
        st.session_state.selected_fixture_id = available_ids[0]


def match_label(match_id):
    match = match_map[match_id]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    elapsed = match["fixture"]["status"].get("elapsed")
    short = match["fixture"]["status"].get("short", "")
    min_str = f"{elapsed}'" if elapsed is not None else (short or "Canlı")
    return f"[{min_str}] {home} - {away}"


st.sidebar.markdown("### 🟢 CANLI MAÇLAR")

st.sidebar.markdown(
    f"""
    <div class="sidebar-info">
        🟢 Toplam <b>{len(live_matches)}</b> canlı maç var.<br>
        Ekranda <b>1 gol olma ihtimali en yüksek 4 maç</b> gösterilir.
    </div>
    """,
    unsafe_allow_html=True
)

selected_id = st.sidebar.selectbox(
    "Detayını görmek istediğin maçı seç",
    options=list(available_ids),
    index=list(available_ids).index(st.session_state.selected_fixture_id)
    if st.session_state.selected_fixture_id in available_ids else 0,
    format_func=match_label,
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")
st.sidebar.info("Öne çıkan en yüksek ihtimalli 4 maç otomatik sıralanır.")


# =====================================================
# ANA EKRAN & 60 SN CANLI PANEL
# =====================================================

@st.fragment(run_every=60)
def top_4_dashboard(ids_tuple, snapshot_tuple, current_selected_id):
    st.markdown(
        '<div class="brand">MATCH <span>IQ</span></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">TOP 4 LIVE GOAL PROBABILITY • EN YÜKSEK 1 GOL İHTİMALİ OLAN 4 MAÇ</div>',
        unsafe_allow_html=True
    )

    top4 = get_top_4_goal_matches(ids_tuple, snapshot_tuple)

    st.markdown(
        '<div class="section-heading">🔥 EN ÇOK 1 GOL OLMA İHTİMALİ OLAN 4 CANLI MAÇ</div>',
        unsafe_allow_html=True
    )

    if not top4:
        st.info("Şu anda olasılık hesaplaması için yeterli canlı maç verisi bulunmuyor.")
        return

    cols = st.columns(4)

    for idx, item in enumerate(top4):
        with cols[idx]:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="card-top-row">
                        <span class="rank-badge">#{idx + 1}</span>
                        <span class="minute-badge">{item['minute_label']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                st.markdown(f"### {item['home']} - {item['away']}")
                st.caption(f"Dakika: **{item['minute_label']}** • Skor: **{item['hg']} - {item['ag']}** • {item['league']}")

                st.metric("MAÇ SONU 1 GOL", f"%{item['p_rest_match']}")
                st.metric("ÖNÜMÜZDEKİ 10 DK", f"%{item['p_next_10']}")
                render_bar(item["p_rest_match"], "teal" if idx % 2 == 0 else "purple")

                if st.button("Detayları Aç", key=f"open_{item['fixture_id']}", use_container_width=True):
                    st.session_state.selected_fixture_id = item["fixture_id"]
                    st.rerun(scope="fragment")

    detail = next((m for m in top4 if m["fixture_id"] == current_selected_id), top4[0])

    st.markdown(
        f'<div class="section-heading">🎯 SEÇİLİ MAÇ ({detail["minute_label"]}): {detail["home"]} vs {detail["away"]}</div>',
        unsafe_allow_html=True
    )

    st.caption(f"⏱️ Aktif Maç Dakikası: **{detail['minute_label']}** • Mevcut Skor: **{detail['hg']} - {detail['ag']}**")

    d1, d2, d3 = st.columns(3)

    with d1:
        with st.container(border=True):
            st.markdown("### ⚡ ÖNÜMÜZDEKİ 10 DK")
            st.metric("1 GOL İHTİMALİ", f"%{detail['p_next_10']}")
            st.caption(f"{detail['minute_label']} itibarıyla • {prob_band(detail['p_next_10'])}")
            render_bar(detail["p_next_10"], "teal")

    with d2:
        with st.container(border=True):
            st.markdown("### 🕒 MAÇ SONUNA KADAR")
            st.metric("1 GOL İHTİMALİ", f"%{detail['p_rest_match']}")
            st.caption(f"Kalan {detail['rem_match']} dk • {prob_band(detail['p_rest_match'])}")
            render_bar(detail["p_rest_match"], "purple")

    with d3:
        with st.container(border=True):
            if detail["minute"] < 45:
                st.markdown("### 🌓 İLK YARI SONUNA KADAR")
                st.metric("1 GOL İHTİMALİ", f"%{detail['p_rest_half']}")
                st.caption(f"{detail['minute_label']} • {prob_band(detail['p_rest_half'])}")
                render_bar(detail["p_rest_half"], "amber")
            else:
                st.markdown("### 📊 İHTİMAL SEVİYESİ")
                st.metric("GENEL DURUM", prob_band(detail["p_rest_match"]))
                st.caption(f"Dakika: {detail['minute_label']}")
                render_bar(detail["p_rest_match"], "amber")

    t1, t2 = st.columns(2)

    with t1:
        with st.container(border=True):
            st.markdown("### 🏠 EV SAHİBİ 1 GOL İHTİMALİ")
            st.subheader(detail["home"])
            st.metric("MAÇ SONUNA KADAR", f"%{detail['p_home_1goal']}")
            st.caption(f"Dakika: {detail['minute_label']}")
            render_bar(detail["p_home_1goal"], "teal")

    with t2:
        with st.container(border=True):
            st.markdown("### ✈️ DEPLASMAN 1 GOL İHTİMALİ")
            st.subheader(detail["away"])
            st.metric("MAÇ SONUNA KADAR", f"%{detail['p_away_1goal']}")
            st.caption(f"Dakika: {detail['minute_label']}")
            render_bar(detail["p_away_1goal"], "purple")

    st.markdown("---")
    st.markdown(
        f"""
        <div class="footer-text">
            MATCH IQ • SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")}
            <br><br>
            Otomatik yenileme: 60 saniye • Sadece 1 gol olma ihtimali yüksek ilk 4 canlı maç gösterilir.
        </div>
        """,
        unsafe_allow_html=True
    )


top_4_dashboard(available_ids, tuple(live_matches), st.session_state.selected_fixture_id)
