import streamlit as st
import requests
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ — 1 Gol Sinyalleri",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =====================================================
# TASARIM (BÜYÜK YAZILAR + TEK EKRANA SIĞAN KOMPAKT DÜZEN)
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #0a0f18;
    color: #e6edf7;
    font-size: 17px;
}

.block-container {
    max-width: 1850px;
    padding: 0.9rem 1.8rem 1.2rem !important;
}

header[data-testid="stHeader"] {
    display: none;
}

h1, h2, h3, p, label, .stMarkdown, .stCaption {
    color: #e6edf7 !important;
}

.top-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 4px 0 10px;
    border-bottom: 1px solid #1a2436;
    margin-bottom: 10px;
}

.brand-wrap {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.brand-logo {
    font-size: 28px;
    font-weight: 950;
    letter-spacing: -0.5px;
    color: #ffffff;
}

.brand-logo span {
    color: #10b981;
}

.live-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 185, 129, 0.12);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.3);
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 700;
}

.page-header {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
    flex-wrap: wrap;
}

.page-title {
    font-size: 32px;
    font-weight: 950;
    color: #ffffff;
    margin: 0;
    line-height: 1.15;
}

.page-sub {
    font-size: 15px;
    color: #93a8c4 !important;
    font-weight: 500;
}

.panel-card {
    background: #0f1623;
    border: 1px solid #1d293d;
    border-radius: 16px;
    padding: 14px 16px;
}

.panel-title {
    font-size: 20px;
    font-weight: 900;
    color: #ffffff;
    margin-bottom: 8px;
}

.col-headers {
    display: grid;
    grid-template-columns: 2.3fr 0.6fr 1.5fr 1fr;
    gap: 8px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #7990b0;
    border-bottom: 1px solid #1a2436;
    margin-bottom: 8px;
}

.match-row-card {
    border-radius: 12px;
    padding: 9px 12px;
    margin-bottom: 6px;
}

.match-row-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 3px;
}

.min-tag {
    color: #34d399;
    font-weight: 900;
    font-size: 16px;
}

.league-tag {
    color: #879db8;
    font-weight: 600;
    font-size: 14px;
}

.team-line {
    font-size: 19px;
    font-weight: 850;
    color: #ffffff;
    line-height: 1.3;
}

.score-box {
    font-size: 21px;
    font-weight: 950;
    color: #ffffff;
    text-align: center;
    line-height: 1.3;
}

.prob-pct-row {
    font-size: 16px;
    font-weight: 850;
    color: #d6e2f2;
    line-height: 1.3;
}

.prob-pct-row span.ev {
    color: #34d399;
}

.prob-pct-row span.dep {
    color: #b794f4;
}

.ring-badge {
    width: 62px;
    height: 62px;
    border-radius: 50%;
    border: 5px solid #10b981;
    background: rgba(16, 185, 129, 0.08);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-left: auto;
}

.ring-badge.mid {
    border-color: #f59e0b;
    background: rgba(245, 158, 11, 0.08);
}

.ring-badge.low {
    border-color: #64748b;
    background: rgba(100, 116, 139, 0.1);
}

.ring-num {
    font-size: 17px;
    font-weight: 950;
    color: #ffffff;
    line-height: 1.05;
}

.ring-lbl {
    font-size: 11px;
    font-weight: 800;
    color: #cbd8eb;
    margin-top: 1px;
}

.detail-header-box {
    background: linear-gradient(180deg, #132233 0%, #0e1522 100%);
    border: 1px solid #1f334a;
    border-radius: 14px;
    padding: 14px 16px;
    text-align: center;
    margin-bottom: 10px;
}

.detail-league {
    font-size: 14px;
    font-weight: 750;
    color: #93a8c4;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}

.detail-teams {
    font-size: 23px;
    font-weight: 950;
    color: #ffffff;
    margin-top: 6px;
    line-height: 1.25;
}

.detail-score {
    font-size: 38px;
    font-weight: 950;
    color: #ffffff;
    margin: 4px 0;
    line-height: 1.15;
    letter-spacing: 2px;
}

.detail-min {
    display: inline-block;
    background: rgba(16, 185, 129, 0.15);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    padding: 3px 14px;
    border-radius: 999px;
    font-size: 16px;
    font-weight: 900;
}

.signal-banner {
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.28);
    color: #6ee7b7;
    border-radius: 11px;
    padding: 9px 14px;
    font-size: 16px;
    font-weight: 800;
    text-align: center;
    margin-bottom: 10px;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #121a29;
    border: 1px solid #223047;
    border-radius: 12px;
    padding: 4px 8px !important;
}

div[data-testid="stMetric"] {
    padding: 2px 0 !important;
}

div[data-testid="stMetricLabel"] {
    color: #a4bad6 !important;
    font-size: 14px !important;
    font-weight: 850;
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-size: 34px !important;
    font-weight: 950;
    line-height: 1.15 !important;
}

div[data-testid="stButton"] button {
    background: #142236;
    color: #ffffff;
    border: 1px solid #2b405e;
    border-radius: 9px;
    font-size: 15px;
    font-weight: 850;
    padding: 0.32rem 0.75rem !important;
    min-height: 2.2rem !important;
    margin-bottom: 6px !important;
}

div[data-testid="stButton"] button:hover {
    background: #1a314d;
    border-color: #10b981;
}

.footer-note {
    text-align: center;
    color: #7c92b0;
    font-size: 13px;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API BAĞLANTISI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. `.streamlit/secrets.toml` veya Streamlit Secrets içinde `API_FOOTBALL_KEY` tanımlı olmalı.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}
MAX_STATS_SCAN = 12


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

        errors = data.get("errors")
        if errors:
            if isinstance(errors, dict):
                msg = "; ".join(f"{k}: {v}" for k, v in errors.items())
            else:
                msg = str(errors)
            return [], msg

        return data.get("response", []), None

    except requests.exceptions.RequestException as exc:
        return [], f"Bağlantı hatası: {exc}"


@st.cache_data(ttl=120, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=120, show_spinner=False)
def get_fixture_stats(fixture_id):
    rows, _ = api_request("/fixtures/statistics", {"fixture": fixture_id})
    return rows


# =====================================================
# 1 GOL İHTİMALİ MODELİ (HAM İSTATİSTİKLER GİZLİ)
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


def format_minute(elapsed, status_short):
    if elapsed is not None:
        return f"{elapsed}'"
    if status_short:
        return status_short
    return "Canlı"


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

    return 0.008 + (_sigmoid((attack_index - 1.4) * 1.6) * 0.032)


def prob_at_least_one_goal(lambda_rate, horizon_minutes):
    if horizon_minutes <= 0:
        return 0.0
    lam = max(0.0, lambda_rate * horizon_minutes)
    p = 1.0 - math.exp(-lam)
    return round(min(99.0, max(1.0, p * 100.0)), 1)


def level_meta(pct):
    if pct >= 65.0:
        return "Yüksek", ""
    elif pct >= 40.0:
        return "Orta", "mid"
    return "Düşük", "low"


def analyze_match(match, stats=None):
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
    minute_str = format_minute(elapsed, status_short)

    rem_match = max(0, 90 - minute)
    rem_half = max(0, 45 - minute) if minute < 45 else 0

    home_stats, away_stats = [], []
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
        base = 0.015 if minute >= 60 else 0.012
        home_rate = base
        away_rate = base * 0.92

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
        "minute": minute,
        "minute_str": minute_str,
        "rem_match": rem_match,
        "p_next_10": p_next_10,
        "p_rest_match": p_rest_match,
        "p_rest_half": p_rest_half,
        "p_home_1goal": p_home_1goal,
        "p_away_1goal": p_away_1goal,
        "rank_score": rank_score,
    }


def get_top_4_matches(live_matches_list):
    active_candidates = []
    for m in live_matches_list:
        elapsed = m.get("fixture", {}).get("status", {}).get("elapsed")
        minute = elapsed if elapsed is not None else 0
        if (90 - minute) > 0:
            active_candidates.append(m)

    analyzed_list = []
    for m_obj in active_candidates[:MAX_STATS_SCAN]:
        fid = m_obj["fixture"]["id"]
        s_list = get_fixture_stats(fid)
        item = analyze_match(m_obj, s_list)
        if item:
            analyzed_list.append(item)

    analyzed_list.sort(key=lambda x: x["rank_score"], reverse=True)
    return analyzed_list[:4]


# =====================================================
# ÜST BAR & BAŞLIK
# =====================================================

live_matches, api_error = get_live_matches()

if api_error:
    st.title("⚽ MATCH IQ")
    st.error(f"API Hatası: {api_error}")
    st.stop()

if not live_matches:
    st.title("⚽ MATCH IQ")
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

top_4 = get_top_4_matches(live_matches)

if not top_4:
    st.title("⚽ MATCH IQ")
    st.warning("Şu anda 1 gol ihtimali hesaplanacak uygun canlı maç bulunamadı.")
    st.stop()

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = top_4[0]["fixture_id"]

top_ids = [m["fixture_id"] for m in top_4]
if st.session_state.selected_fixture_id not in top_ids:
    st.session_state.selected_fixture_id = top_4[0]["fixture_id"]

st.markdown(
    f"""
    <div class="top-bar">
        <div class="brand-wrap">
            <div class="brand-logo">MATCH <span>IQ</span></div>
            <div class="live-pill">● Canlı • {len(live_matches)} canlı maç • En yüksek 4 ihtimal</div>
        </div>
        <div class="league-tag">{datetime.now().strftime("%H:%M")} TSI</div>
    </div>
    <div class="page-header">
        <h1 class="page-title">1 Gol Olma İhtimali</h1>
        <div class="page-sub">En yüksek 1 gol ihtimaline sahip 4 canlı maç • Sadece olasılık çıktıları</div>
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# İKİ KOLONLU DÜZEN (TEK EKRANA SIĞAN YAPI)
# =====================================================

@st.fragment(run_every=60)
def live_four_board():
    fresh_matches, fresh_err = get_live_matches()
    if fresh_err:
        st.error(f"Güncelleme hatası: {fresh_err}")
        return

    current_top4 = get_top_4_matches(fresh_matches)
    if not current_top4:
        st.info("Canlı maç verisi güncelleniyor...")
        return

    selected_id = st.session_state.selected_fixture_id
    selected_match = next(
        (m for m in current_top4 if m["fixture_id"] == selected_id),
        current_top4[0]
    )

    left_col, right_col = st.columns([7, 5], gap="medium")

    # SOL PANEL: 1 GOL İHTİMALİ EN YÜKSEK 4 MAÇ
    with left_col:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">En Yüksek 4 Canlı Maç</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="col-headers">
                <div>Karşılaşma & Dakika</div>
                <div style="text-align:center;">Skor</div>
                <div>Takım 1 Gol</div>
                <div style="text-align:right;">Maç Sonu</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        for idx, m in enumerate(current_top4):
            lvl_text, ring_cls = level_meta(m["p_rest_match"])
            is_sel = m["fixture_id"] == selected_match["fixture_id"]
            border_color = "#10b981" if is_sel else "#1e2a3d"
            bg_color = "#142234" if is_sel else "#0c121d"

            st.markdown(
                f"""
                <div class="match-row-card" style="background:{bg_color}; border:1px solid {border_color};">
                    <div class="match-row-meta">
                        <span class="min-tag">#{idx + 1} • {m['minute_str']}</span>
                        <span class="league-tag">{m['league']}</span>
                    </div>
                    <div style="display:grid; grid-template-columns:2.3fr 0.6fr 1.5fr 1fr; align-items:center; gap:8px;">
                        <div class="team-line">
                            <div>{m['home']}</div>
                            <div>{m['away']}</div>
                        </div>
                        <div class="score-box">
                            <div>{m['hg']}</div>
                            <div>{m['ag']}</div>
                        </div>
                        <div class="prob-pct-row">
                            <div>Ev: <span class="ev">%{m['p_home_1goal']}</span></div>
                            <div>Dep: <span class="dep">%{m['p_away_1goal']}</span></div>
                        </div>
                        <div style="text-align:right;">
                            <div class="ring-badge {ring_cls}">
                                <div class="ring-num">%{m['p_rest_match']}</div>
                                <div class="ring-lbl">{lvl_text}</div>
                            </div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            btn_label = "✓ Seçili Maç" if is_sel else f"#{idx + 1} Maçı İncele ({m['minute_str']})"
            if st.button(btn_label, key=f"sel_{m['fixture_id']}", use_container_width=True):
                st.session_state.selected_fixture_id = m["fixture_id"]
                st.rerun(scope="fragment")

        st.markdown('</div>', unsafe_allow_html=True)

    # SAĞ PANEL: SEÇİLİ MAÇIN 1 GOL İHTİMALİ DETAYI
    with right_col:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="detail-header-box">
                <div class="detail-league">{selected_match['league']}</div>
                <div class="detail-teams">{selected_match['home']} &nbsp;vs&nbsp; {selected_match['away']}</div>
                <div class="detail-score">{selected_match['hg']} : {selected_match['ag']}</div>
                <div class="detail-min">⏱️ {selected_match['minute_str']} Canlı</div>
            </div>
            <div class="signal-banner">
                ⚡ Maç Sonu 1 Gol: %{selected_match['p_rest_match']} &nbsp;|&nbsp; Önümüzdeki 10 Dk: %{selected_match['p_next_10']}
            </div>
            """,
            unsafe_allow_html=True
        )

        m1, m2 = st.columns(2)
        with m1:
            with st.container(border=True):
                st.metric("ÖNÜMÜZDEKİ 10 DK", f"%{selected_match['p_next_10']}")
                st.caption(f"Dakika: {selected_match['minute_str']}")
        with m2:
            with st.container(border=True):
                st.metric("MAÇ SONUNA KADAR", f"%{selected_match['p_rest_match']}")
                st.caption(f"Kalan: {selected_match['rem_match']} dk")

        t1, t2 = st.columns(2)
        with t1:
            with st.container(border=True):
                st.metric("EV SAHİBİ 1 GOL", f"%{selected_match['p_home_1goal']}")
                st.caption(selected_match["home"])
        with t2:
            with st.container(border=True):
                st.metric("DEPLASMAN 1 GOL", f"%{selected_match['p_away_1goal']}")
                st.caption(selected_match["away"])

        st.markdown(
            f"""
            <div class="footer-note">
                Güncelleme: {datetime.now().strftime("%H:%M:%S")} • 60 sn otomatik yenileme
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown('</div>', unsafe_allow_html=True)


live_four_board()
