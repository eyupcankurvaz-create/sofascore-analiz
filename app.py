import math
import random
import time
from datetime import datetime
import streamlit as st

st.set_page_config(
    page_title="Canlı Gol Baskısı & Sinyal Paneli",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Koyu tema ve modern kart/satır görünümü için özel CSS
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0f14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }
    .summary-bar {
        background: #111821;
        border: 1px solid #1f2c3a;
        border-radius: 12px;
        padding: 12px 16px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 12px;
        font-size: 13px;
        margin-bottom: 18px;
    }
    .match-row {
        background: #111821;
        border: 1px solid #1f2c3a;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 8px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
    }
    .match-row-high {
        border-color: rgba(0, 230, 118, 0.45);
    }
    .rank-badge {
        background: #0b0f14;
        border: 1px solid #1f2c3a;
        border-radius: 8px;
        padding: 4px 10px;
        font-weight: 800;
        font-size: 12px;
        color: #cbd5e1;
    }
    .min-badge {
        background: #0b0f14;
        border: 1px solid #1f2c3a;
        border-radius: 8px;
        padding: 4px 9px;
        font-weight: 800;
        font-size: 12px;
        color: #00e676;
    }
    .score-pill {
        background: #0b0f14;
        border-radius: 6px;
        padding: 2px 8px;
        font-weight: 900;
        color: #ffffff;
        margin: 0 6px;
    }
    .sig-strong {
        background: rgba(0, 230, 118, 0.14);
        color: #00e676;
        border: 1px solid rgba(0, 230, 118, 0.5);
        border-radius: 6px;
        padding: 3px 8px;
        font-size: 11px;
        font-weight: 800;
    }
    .sig-one {
        background: rgba(255, 196, 0, 0.14);
        color: #ffc400;
        border: 1px solid rgba(255, 196, 0, 0.5);
        border-radius: 6px;
        padding: 3px 8px;
        font-size: 11px;
        font-weight: 800;
    }
    .pressure-track {
        width: 110px;
        height: 6px;
        background: #0b0f14;
        border-radius: 999px;
        overflow: hidden;
        margin-top: 4px;
    }
    .prob-high { color: #00e676; font-weight: 900; font-size: 20px; }
    .prob-mid  { color: #ffc400; font-weight: 900; font-size: 20px; }
    .prob-low  { color: #e2e8f0; font-weight: 900; font-size: 20px; }
    .muted { color: #94a3b8; font-size: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Başlangıç demo verileri
INITIAL_MATCHES = [
    {
        "id": "m1",
        "league": "Romanya Liga 2",
        "homeTeam": "CS Concordia Chiajna",
        "awayTeam": "CSA Steaua",
        "homeScore": 1,
        "awayScore": 0,
        "minute": 34,
        "homeShots": 7,
        "awayShots": 11,
        "homeSOT": 3,
        "awaySOT": 5,
        "homeCorners": 4,
        "awayCorners": 6,
        "homeDA": 24,
        "awayDA": 41,
        "homeXG": 1.05,
        "awayXG": 1.64,
    },
    {
        "id": "m2",
        "league": "Trendyol Süper Lig",
        "homeTeam": "Trabzonspor",
        "awayTeam": "Başakşehir",
        "homeScore": 1,
        "awayScore": 1,
        "minute": 62,
        "homeShots": 13,
        "awayShots": 8,
        "homeSOT": 6,
        "awaySOT": 3,
        "homeCorners": 7,
        "awayCorners": 3,
        "homeDA": 54,
        "awayDA": 31,
        "homeXG": 1.88,
        "awayXG": 0.94,
    },
    {
        "id": "m3",
        "league": "İngiltere Championship",
        "homeTeam": "Leeds United",
        "awayTeam": "Coventry City",
        "homeScore": 0,
        "awayScore": 1,
        "minute": 58,
        "homeShots": 14,
        "awayShots": 5,
        "homeSOT": 5,
        "awaySOT": 2,
        "homeCorners": 8,
        "awayCorners": 2,
        "homeDA": 60,
        "awayDA": 22,
        "homeXG": 1.72,
        "awayXG": 0.61,
    },
    {
        "id": "m4",
        "league": "Hollanda Eredivisie",
        "homeTeam": "AZ Alkmaar",
        "awayTeam": "Twente",
        "homeScore": 2,
        "awayScore": 1,
        "minute": 41,
        "homeShots": 9,
        "awayShots": 7,
        "homeSOT": 4,
        "awaySOT": 4,
        "homeCorners": 3,
        "awayCorners": 4,
        "homeDA": 34,
        "awayDA": 33,
        "homeXG": 1.38,
        "awayXG": 1.19,
    },
    {
        "id": "m5",
        "league": "Almanya Bundesliga 2",
        "homeTeam": "Hamburg",
        "awayTeam": "St. Pauli",
        "homeScore": 0,
        "awayScore": 0,
        "minute": 71,
        "homeShots": 8,
        "awayShots": 6,
        "homeSOT": 2,
        "awaySOT": 2,
        "homeCorners": 5,
        "awayCorners": 4,
        "homeDA": 39,
        "awayDA": 31,
        "homeXG": 0.89,
        "awayXG": 0.72,
    },
    {
        "id": "m6",
        "league": "İtalya Serie B",
        "homeTeam": "Palermo",
        "awayTeam": "Brescia",
        "homeScore": 1,
        "awayScore": 0,
        "minute": 78,
        "homeShots": 6,
        "awayShots": 5,
        "homeSOT": 2,
        "awaySOT": 1,
        "homeCorners": 3,
        "awayCorners": 2,
        "homeDA": 27,
        "awayDA": 24,
        "homeXG": 0.76,
        "awayXG": 0.48,
    },
]

if "matches" not in st.session_state:
    st.session_state.matches = [dict(m) for m in INITIAL_MATCHES]
if "last_updated" not in st.session_state:
    st.session_state.last_updated = datetime.now().strftime("%H:%M:%S")
if "auto_refresh" not in st.session_state:
    st.session_state.auto_refresh = False


def analyze_match(m: dict) -> dict:
    minute = max(1, min(120, int(m["minute"])))
    remaining_min = max(1, 93 - minute)

    total_shots = m["homeShots"] + m["awayShots"]
    total_sot = m["homeSOT"] + m["awaySOT"]
    total_corners = m["homeCorners"] + m["awayCorners"]
    total_da = m["homeDA"] + m["awayDA"]
    total_xg = m["homeXG"] + m["awayXG"]

    shot_score = min(100.0, ((total_sot / minute) * 360.0) + ((total_shots / minute) * 95.0))
    xg_score = min(100.0, (total_xg / minute) * 1450.0)
    da_score = min(100.0, (total_da / minute) * 52.0)
    corner_score = min(100.0, (total_corners / minute) * 300.0)

    raw_pressure = (xg_score * 0.36) + (shot_score * 0.30) + (da_score * 0.22) + (corner_score * 0.12)
    pressure = int(round(max(10.0, min(100.0, raw_pressure))))

    if pressure >= 85:
        pressure_color = "#00e676"
    elif pressure >= 68:
        pressure_color = "#ffc400"
    elif pressure >= 48:
        pressure_color = "#fcd34d"
    else:
        pressure_color = "#94a3b8"

    base_lambda_rate = max(0.015, ((total_xg / minute) * 0.7) + (pressure / 100.0) * 0.032)
    expected_remaining_goals = base_lambda_rate * remaining_min
    prob_raw = (1.0 - math.exp(-expected_remaining_goals)) * 100.0
    next_goal_prob = int(round(max(12.0, min(96.0, prob_raw))))

    home_power = (
        m["homeXG"] * 3.0
        + m["homeSOT"] * 1.4
        + m["homeShots"] * 0.45
        + m["homeCorners"] * 0.5
        + m["homeDA"] * 0.06
    )
    away_power = (
        m["awayXG"] * 3.0
        + m["awaySOT"] * 1.4
        + m["awayShots"] * 0.45
        + m["awayCorners"] * 0.5
        + m["awayDA"] * 0.06
    )
    predicted_team = m["homeTeam"] if home_power >= away_power else m["awayTeam"]
    total_power = max(0.1, home_power + away_power)
    team_share = int(round((max(home_power, away_power) / total_power) * 100.0))

    signal_text = ""
    signal_class = ""
    if next_goal_prob >= 85 and pressure >= 75:
        signal_text = "GÜÇLÜ SİNYAL"
        signal_class = "sig-strong"
    elif next_goal_prob >= 75:
        signal_text = "1 SİNYAL"
        signal_class = "sig-one"

    return {
        **m,
        "remainingMin": remaining_min,
        "totalShots": total_shots,
        "totalSOT": total_sot,
        "totalCorners": total_corners,
        "totalDA": total_da,
        "totalXG": total_xg,
        "expectedRemainingGoals": expected_remaining_goals,
        "pressure": pressure,
        "pressureColor": pressure_color,
        "nextGoalProb": next_goal_prob,
        "predictedTeam": predicted_team,
        "teamShare": team_share,
        "signalText": signal_text,
        "signalClass": signal_class,
        "breakdown": {
            "xgScore": int(round(xg_score)),
            "shotScore": int(round(shot_score)),
            "daScore": int(round(da_score)),
            "cornerScore": int(round(corner_score)),
        },
    }


def simulate_tick():
    for m in st.session_state.matches:
        if m["minute"] < 92:
            m["minute"] += 1
        roll = random.random()
        if roll < 0.22:
            if random.random() < 0.55:
                m["homeShots"] += 1
                m["homeDA"] += 2
                m["homeXG"] = round(m["homeXG"] + 0.07, 2)
                if random.random() < 0.42:
                    m["homeSOT"] += 1
            else:
                m["awayShots"] += 1
                m["awayDA"] += 2
                m["awayXG"] = round(m["awayXG"] + 0.07, 2)
                if random.random() < 0.42:
                    m["awaySOT"] += 1
        elif roll < 0.34:
            if random.random() < 0.5:
                m["homeCorners"] += 1
            else:
                m["awayCorners"] += 1
    st.session_state.last_updated = datetime.now().strftime("%H:%M:%S")


def quick_adjust(match_id: str, action: str):
    for m in st.session_state.matches:
        if m["id"] != match_id:
            continue
        home_fav = (m["homeXG"] + m["homeSOT"] * 0.3) >= (m["awayXG"] + m["awaySOT"] * 0.3)
        if action == "shot":
            if home_fav:
                m["homeShots"] += 1
                m["homeXG"] = round(m["homeXG"] + 0.08, 2)
            else:
                m["awayShots"] += 1
                m["awayXG"] = round(m["awayXG"] + 0.08, 2)
        elif action == "sot":
            if home_fav:
                m["homeShots"] += 1
                m["homeSOT"] += 1
                m["homeXG"] = round(m["homeXG"] + 0.18, 2)
            else:
                m["awayShots"] += 1
                m["awaySOT"] += 1
                m["awayXG"] = round(m["awayXG"] + 0.18, 2)
        elif action == "corner":
            if home_fav:
                m["homeCorners"] += 1
            else:
                m["awayCorners"] += 1
        elif action == "goal":
            if home_fav:
                m["homeScore"] += 1
            else:
                m["awayScore"] += 1
        elif action == "min5":
            m["minute"] = min(95, m["minute"] + 5)
        st.session_state.last_updated = datetime.now().strftime("%H:%M:%S")
        break


def render_match_item(m: dict, rank: int, is_top4: bool):
    row_cls = "match-row match-row-high" if (is_top4 and m["nextGoalProb"] >= 85) else "match-row"
    prob_cls = "prob-high" if m["nextGoalProb"] >= 80 else ("prob-mid" if m["nextGoalProb"] >= 65 else "prob-low")
    sig_html = f'<span class="{m["signalClass"]}">{m["signalText"]}</span>' if m["signalText"] else ""

    st.markdown(
        f"""
        <div class="{row_cls}">
            <div style="display:flex; align-items:center; gap:10px; flex:1; min-width:260px;">
                <span class="rank-badge">{rank}</span>
                <span class="min-badge">{m['minute']}'</span>
                <div>
                    <div style="font-size:14px; font-weight:800; color:#ffffff;">
                        {m['homeTeam']}
                        <span class="score-pill">{m['homeScore']} - {m['awayScore']}</span>
                        {m['awayTeam']}
                    </div>
                    <div class="muted" style="margin-top:2px;">
                        {m['league']} · xG {m['totalXG']:.2f} · Şut {m['totalSOT']}/{m['totalShots']} · Korner {m['totalCorners']}
                    </div>
                </div>
            </div>

            <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
                <div>
                    <div style="display:flex; justify-content:space-between; font-size:11px; gap:12px;">
                        <span class="muted">Baskı</span>
                        <span style="font-weight:800; color:{m['pressureColor']};">{m['pressure']}/100</span>
                    </div>
                    <div class="pressure-track">
                        <div style="width:{m['pressure']}%; height:100%; background:{m['pressureColor']};"></div>
                    </div>
                </div>

                <div style="text-align:right;">
                    <div class="muted" style="font-size:11px;">Sıradaki Gol</div>
                    <div style="font-size:12px; font-weight:700; color:#e2e8f0;">
                        {m['predictedTeam']} <span style="color:#00e676;">%{m['teamShare']}</span>
                    </div>
                </div>

                {sig_html}

                <div style="text-align:right; min-width:52px;">
                    <div class="muted" style="font-size:10px;">GOL</div>
                    <div class="{prob_cls}">%{m['nextGoalProb']}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander(f"Detay & Hızlı Kontrol — {m['homeTeam']} vs {m['awayTeam']}", expanded=False):
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("xG İvmesi", f"{m['breakdown']['xgScore']}/100", f"{m['totalXG']:.2f} xG")
        k2.metric("Şut / İsabet", f"{m['breakdown']['shotScore']}/100", f"{m['totalSOT']}/{m['totalShots']}")
        k3.metric("Tehlikeli Atak", f"{m['breakdown']['daScore']}/100", f"{m['totalDA']} atak")
        k4.metric("Korner Baskısı", f"{m['breakdown']['cornerScore']}/100", f"{m['totalCorners']} korner")
        k5.metric("Kalan Beklenen Gol", f"+{m['expectedRemainingGoals']:.2f} λ", f"{m['remainingMin']} dk kaldı")

        b1, b2, b3, b4, b5, b6 = st.columns(6)
        if b1.button("+1 Şut", key=f"shot_{m['id']}", use_container_width=True):
            quick_adjust(m["id"], "shot")
            st.rerun()
        if b2.button("+1 İsabetli", key=f"sot_{m['id']}", use_container_width=True):
            quick_adjust(m["id"], "sot")
            st.rerun()
        if b3.button("+1 Korner", key=f"cor_{m['id']}", use_container_width=True):
            quick_adjust(m["id"], "corner")
            st.rerun()
        if b4.button("+1 Gol", key=f"gol_{m['id']}", use_container_width=True):
            quick_adjust(m["id"], "goal")
            st.rerun()
        if b5.button("+5 dk", key=f"min_{m['id']}", use_container_width=True):
            quick_adjust(m["id"], "min5")
            st.rerun()
        if b6.button("Sil", key=f"del_{m['id']}", use_container_width=True):
            st.session_state.matches = [x for x in st.session_state.matches if x["id"] != m["id"]]
            st.rerun()


# =========================================================
# ÜST BAŞLIK & KONTROL ÇUBUĞU
# =========================================================
h_left, h_right = st.columns([1.4, 2.2])
with h_left:
    st.markdown("### ⚡ CANLI GOL BASKISI & SİNYAL PANELİ")
    st.caption("Anlık Sinyal & Poisson Gol Olasılığı Analiz Paneli")

with h_right:
    c1, c2, c3, c4 = st.columns([1.2, 1.3, 0.9, 0.9])
    with c1:
        filter_mode = st.selectbox(
            "Filtre",
            options=["Tümü", "Yüksek Sinyal (%75+)"],
            label_visibility="collapsed",
        )
    with c2:
        sort_mode = st.selectbox(
            "Sıralama",
            options=["Gol Olasılığına Göre", "Baskı Skoruna Göre", "Kalan Süreye Göre"],
            label_visibility="collapsed",
        )
    with c3:
        if st.button("🔄 Yenile", use_container_width=True):
            simulate_tick()
            st.rerun()
    with c4:
        st
