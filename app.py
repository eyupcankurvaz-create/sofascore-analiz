import streamlit as st
import streamlit.components.v1 as components
import requests
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ — 10 Dk Gol Sinyalleri",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =====================================================
# TASARIM (BÜYÜK YAZILAR + SİNYAL UYARISI + TEK EKRAN)
# =====================================================

st.markdown("""
<style>
.stApp, .stApp * {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background: #0a0f18;
    color: #e6edf7;
}

.block-container {
    max-width: 1920px;
    padding: 0.65rem 1.5rem 0.9rem !important;
}

header[data-testid="stHeader"] {
    display: none;
}

.top-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 4px 0 8px;
    border-bottom: 1px solid #1e2b40;
    margin-bottom: 8px;
    gap: 12px;
    flex-wrap: wrap;
}

.brand-wrap {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.brand-logo {
    font-size: 32px !important;
    font-weight: 950 !important;
    letter-spacing: -0.5px;
    color: #ffffff !important;
}

.brand-logo span {
    color: #10b981 !important;
}

.live-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 185, 129, 0.14);
    color: #34d399 !important;
    border: 1px solid rgba(16, 185, 129, 0.35);
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 15px !important;
    font-weight: 800 !important;
}

.alert-banner {
    background: linear-gradient(90deg, rgba(16, 185, 129, 0.22), rgba(245, 158, 11, 0.18));
    border: 1.5px solid #10b981;
    border-radius: 12px;
    padding: 8px 14px;
    margin-bottom: 8px;
    color: #ffffff !important;
    font-size: 18px !important;
    font-weight: 900 !important;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
}

.alert-badge {
    background: #10b981;
    color: #061018 !important;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 14px !important;
    font-weight: 950 !important;
    text-transform: uppercase;
}

.page-header {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 8px;
    flex-wrap: wrap;
}

.page-title {
    font-size: 34px !important;
    font-weight: 950 !important;
    color: #ffffff !important;
    margin: 0 !important;
    line-height: 1.15 !important;
}

.page-sub {
    font-size: 16px !important;
    color: #a4bad6 !important;
    font-weight: 600 !important;
}

.panel-card {
    background: #0f1623;
    border: 1px solid #1f2e45;
    border-radius: 16px;
    padding: 11px 14px;
}

.panel-title {
    font-size: 22px !important;
    font-weight: 900 !important;
    color: #ffffff !important;
    margin-bottom: 5px;
}

.col-headers {
    display: grid;
    grid-template-columns: 2.2fr 0.6fr 1.6fr 1fr;
    gap: 8px;
    padding: 4px 10px;
    font-size: 14px !important;
    font-weight: 850 !important;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: #8ea6c7 !important;
    border-bottom: 1px solid #1c283d;
    margin-bottom: 6px;
}

.match-row-card {
    border-radius: 12px;
    padding: 6px 11px;
    margin-bottom: 5px;
}

.match-row-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 2px;
    flex-wrap: wrap;
}

.min-tag {
    color: #34d399 !important;
    font-weight: 950 !important;
    font-size: 18px !important;
}

.league-tag {
    color: #9cb2cf !important;
    font-weight: 700 !important;
    font-size: 15px !important;
}

.sig-tag {
    background: rgba(16, 185, 129, 0.2);
    color: #6ee7b7 !important;
    border: 1px solid rgba(16, 185, 129, 0.5);
    padding: 1px 9px;
    border-radius: 999px;
    font-size: 13px !important;
    font-weight: 900 !important;
}

.team-line div {
    font-size: 21px !important;
    font-weight: 900 !important;
    color: #ffffff !important;
    line-height: 1.22 !important;
}

.score-box div {
    font-size: 22px !important;
    font-weight: 950 !important;
    color: #ffffff !important;
    text-align: center;
    line-height: 1.22 !important;
}

.prob-pct-row div {
    font-size: 18px !important;
    font-weight: 900 !important;
    color: #e2ecf8 !important;
    line-height: 1.25 !important;
}

.prob-pct-row span.ev {
    color: #34d399 !important;
}

.prob-pct-row span.dep {
    color: #c4b5fd !important;
}

.ring-badge {
    width: 66px;
    height: 66px;
    border-radius: 50%;
    border: 5px solid #10b981;
    background: rgba(16, 185, 129, 0.1);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-left: auto;
}

.ring-badge.mid {
    border-color: #f59e0b;
    background: rgba(245, 158, 11, 0.1);
}

.ring-badge.low {
    border-color: #64748b;
    background: rgba(100, 116, 139, 0.12);
}

.ring-num {
    font-size: 19px !important;
    font-weight: 950 !important;
    color: #ffffff !important;
    line-height: 1.05 !important;
}

.ring-lbl {
    font-size: 12px !important;
    font-weight: 850 !important;
    color: #dce7f7 !important;
    margin-top: 1px;
}

.detail-header-box {
    background: linear-gradient(180deg, #132233 0%, #0e1522 100%);
    border: 1px solid #223852;
    border-radius: 14px;
    padding: 11px 14px;
    text-align: center;
    margin-bottom: 8px;
}

.detail-league {
    font-size: 15px !important;
    font-weight: 800 !important;
    color: #9cb2cf !important;
    text-transform: uppercase;
    letter-spacing: 0.7px;
}

.detail-teams {
    font-size: 25px !important;
    font-weight: 950 !important;
    color: #ffffff !important;
    margin-top: 3px;
    line-height: 1.2 !important;
}

.detail-score {
    font-size: 40px !important;
    font-weight: 950 !important;
    color: #ffffff !important;
    margin: 3px 0 !important;
    line-height: 1.1 !important;
    letter-spacing: 2px;
}

.detail-min {
    display: inline-block;
    background: rgba(16, 185, 129, 0.16);
    color: #34d399 !important;
    border: 1px solid rgba(16, 185, 129, 0.4);
    padding: 2px 15px;
    border-radius: 999px;
    font-size: 18px !important;
    font-weight: 950 !important;
}

.signal-banner {
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #6ee7b7 !important;
    border-radius: 11px;
    padding: 8px 12px;
    font-size: 18px !important;
    font-weight: 900 !important;
    text-align: center;
    margin-bottom: 8px;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #121a29;
    border: 1px solid #25354f;
    border-radius: 12px;
    padding: 3px 8px !important;
}

div[data-testid="stMetric"] {
    padding: 1px 0 !important;
}

div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] {
    color: #b4c8e2 !important;
    font-size: 16px !important;
    font-weight: 900 !important;
}

div[data-testid="stMetricValue"] div,
div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-size: 38px !important;
    font-weight: 950 !important;
    line-height: 1.1 !important;
}

div[data-testid="stCaptionContainer"] p,
div[data-testid="stCaptionContainer"] {
    font-size: 15px !important;
    font-weight: 700 !important;
    color: #a9bed8 !important;
}

div[data-testid="stButton"] button,
div[data-testid="stButton"] button p {
    background: #15253b;
    color: #ffffff !important;
    font-size: 16px !important;
    font-weight: 900 !important;
}

div[data-testid="stButton"] button {
    border: 1px solid #2e4566;
    border-radius: 9px;
    padding: 0.22rem 0.6rem !important;
    min-height: 2rem !important;
    margin-bottom: 4px !important;
}

div[data-testid="stButton"] button:hover {
    background: #1c3657;
    border-color: #10b981;
}

.footer-note {
    text-align: center;
    color: #8ea6c7 !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    margin-top: 6px;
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


def play_signal_sound(signature):
    """Yeni bir sinyal seti oluştuğunda kısa bip uyarısı çalar."""
    if not signature:
        return
    components.html(
        f"""
        <script>
        (function() {{
            const sig = "{signature}";
            if (window.__lastMatchIqSignal === sig) return;
            window.__lastMatchIqSignal = sig;
            try {{
                const ctx = new (window.AudioContext || window.webkitAudioContext)();
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "triangle";
                osc.frequency.setValueAtTime(880, ctx.currentTime);
                gain.gain.setValueAtTime(0.12, ctx.currentTime);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start();
                osc.stop(ctx.currentTime + 0.18);
            }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
    )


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
# ÜST BAR & SİNYAL AYARI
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
    """,
    unsafe_allow_html=True
)

ctrl_l, ctrl_m, ctrl_r = st.columns([4, 4, 4])
with ctrl_l:
    st.markdown('<h1 class="page-title">1 Gol Olma İhtimali</h1>', unsafe_allow_html=True)
with ctrl_m:
    signal_threshold = st.slider(
        "10 Dk Gol Sinyal Eşiği (%)",
        min_value=20,
        max_value=80,
        value=45,
        step=5,
    )
with ctrl_r:
    sound_enabled = st.toggle("🔊 Sinyal Ses Uyarısı", value=True)

# =====================================================
# İKİ KOLONLU DÜZEN + SİNYAL UYARISI
# =====================================================

@st.fragment(run_every=60)
def live_four_board(threshold, sound_on):
    fresh_matches, fresh_err = get_live_matches()
    if fresh_err:
        st.error(f"Güncelleme hatası: {fresh_err}")
        return

    current_top4 = get_top_4_matches(fresh_matches)
    if not current_top4:
        st.info("Canlı maç verisi güncelleniyor...")
        return

    high_10_matches = [m for m in current_top4 if m["p_next_10"] >= threshold]

    if high_10_matches:
        summary_items = [
            f"{m['home']} - {m['away']} ({m['minute_str']} • %{m['p_next_10']})"
            for m in high_10_matches
        ]
        sig_text = "  |  ".join(summary_items)
        st.markdown(
            f"""
            <div class="alert-banner">
                <div>🚨 ÖNÜMÜZDEKİ 10 DK GOL SİNYALİ (≥ %{threshold}): {sig_text}</div>
                <div class="alert-badge">{len(high_10_matches)} SİNYAL</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        if sound_on:
            play_signal_sound(f"{threshold}:{sig_text}")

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
                <div>10 Dk / Takım</div>
                <div style="text-align:right;">Maç Sonu</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        for idx, m in enumerate(current_top4):
            lvl_text, ring_cls = level_meta(m["p_rest_match"])
            is_sel = m["fixture_id"] == selected_match["fixture_id"]
            is_signal = m["p_next_10"] >= threshold
            border_color = "#10b981" if (is_signal or is_sel) else "#1e2a3d"
            bg_color = "#132638" if is_signal else ("#142234" if is_sel else "#0c121d")
            sig_badge = '<span class="sig-tag">⚡ 10 DK SİNYAL</span>' if is_signal else ""

            st.markdown(
                f"""
                <div class="match-row-card" style="background:{bg_color}; border:1.5px solid {border_color};">
                    <div class="match-row-meta">
                        <span class="min-tag">#{idx + 1} • {m['minute_str']}</span>
                        <span class="league-tag">{m['league']}</span>
                        {sig_badge}
                    </div>
                    <div style="display:grid; grid-template-columns:2.2fr 0.6fr 1.6fr 1fr; align-items:center; gap:8px;">
                        <div class="team-line">
                            <div>{m['home']}</div>
                            <div>{m['away']}</div>
                        </div>
                        <div class="score-box">
                            <div>{m['hg']}</div>
                            <div>{m['ag']}</div>
                        </div>
                        <div class="prob-pct-row">
                            <div>10 Dk: <span class="ev">%{m['p_next_10']}</span></div>
                            <div>Ev <span class="ev">%{m['p_home_1goal']}</span> • Dep <span class="dep">%{m['p_away_1goal']}</span></div>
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
        sel_signal = selected_match["p_next_10"] >= threshold

        st.markdown(
            f"""
            <div class="detail-header-box">
                <div class="detail-league">{selected_match['league']}</div>
                <div class="detail-teams">{selected_match['home']} &nbsp;vs&nbsp; {selected_match['away']}</div>
                <div class="detail-score">{selected_match['hg']} : {selected_match['ag']}</div>
                <div class="detail-min">⏱️ {selected_match['minute_str']} Canlı</div>
            </div>
            <div class="signal-banner">
                {"🚨 SİNYAL AKTİF: Önümüzdeki 10 dk gol ihtimali %" + str(selected_match['p_next_10']) + " (Eşik: %" + str(threshold) + ")" if sel_signal else "⚡ Önümüzdeki 10 Dk: %" + str(selected_match['p_next_10']) + "  |  Maç Sonu: %" + str(selected_match['p_rest_match'])}
            </div>
            """,
            unsafe_allow_html=True
        )

        m1, m2 = st.columns(2)
        with m1:
            with st.container(border=True):
                st.metric("ÖNÜMÜZDEKİ 10 DK", f"%{selected_match['p_next_10']}")
                st.caption("SİNYAL VERDİ" if sel_signal else f"Dakika: {selected_match['minute_str']}")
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


live_four_board(signal_threshold, sound_enabled)
