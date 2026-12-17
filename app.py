import math
import random
import time
from datetime import datetime
import streamlit as st

st.set_page_config(
    page_title="Canlı Gol Baskısı & Sinyal Paneli",
    page_icon="⚡",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0f14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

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

    if next_goal_prob >= 85 and pressure >= 75:
        signal_label = "GÜÇLÜ SİNYAL"
    elif next_goal_prob >= 75:
        signal_label = "1 SİNYAL"
    else:
        signal_label = "-"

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
        "nextGoalProb": next_goal_prob,
        "predictedTeam": predicted_team,
        "teamShare": team_share,
        "signalLabel": signal_label,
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


st.title("⚡ CANLI GOL BASKISI & SİNYAL PANELİ")
st.caption("Anlık Sinyal & Poisson Gol Olasılığı Analiz Paneli")

col_f, col_s, col_r = st.columns([2, 2, 1])
with col_f:
    filter_mode = st.selectbox("Filtre", ["Tümü", "Yüksek Sinyal (%75+)"])
with col_s:
    sort_mode = st.selectbox("Sıralama", ["Gol Olasılığına Göre", "Baskı Skoruna Göre", "Kalan Süreye Göre"])
with col_r:
    st.write("")
    if st.button("🔄 Yenile", use_container_width=True):
        simulate_tick()
        st.rerun()

with st.expander("➕ Yeni Maç Ekle"):
    with st.form("add_match_form", clear_on_submit=True):
        f_league = st.text_input("Lig Adı", value="Trendyol Süper Lig")
        c_m1, c_m2, c_m3, c_m4 = st.columns(4)
        f_home = c_m1.text_input("Ev Sahibi", placeholder="Örn: Galatasaray")
        f_hscore = c_m2.number_input("Ev Skor", min_value=0, value=0)
        f_ascore = c_m3.number_input("Dep Skor", min_value=0, value=0)
        f_away = c_m4.text_input("Deplasman", placeholder="Örn: Beşiktaş")

        c_i1, c_i2, c_i3 = st.columns(3)
        f_min = c_i1.number_input("Dakika", min_value=1, max_value=120, value=45)
        f_hxg = c_i2.number_input("Ev xG", min_value=0.0, value=0.95, step=0.05)
        f_axg = c_i3.number_input("Dep xG", min_value=0.0, value=1.15, step=0.05)

        c_s1, c_s2, c_s3, c_s4 = st.columns(4)
        f_hshots = c_s1.number_input("Ev Şut", min_value=0, value=6)
        f_hsot = c_s2.number_input("Ev İsabetli", min_value=0, value=2)
        f_ashots = c_s3.number_input("Dep Şut", min_value=0, value=8)
        f_asot = c_s4.number_input("Dep İsabetli", min_value=0, value=3)

        c_c1, c_c2, c_c3, c_c4 = st.columns(4)
        f_hcor = c_c1.number_input("Ev Korner", min_value=0, value=3)
        f_acor = c_c2.number_input("Dep Korner", min_value=0, value=4)
        f_hda = c_c3.number_input("Ev Tehlikeli Atak", min_value=0, value=28)
        f_ada = c_c4.number_input("Dep Tehlikeli Atak", min_value=0, value=32)

        if st.form_submit_button("Kaydet ve Hesapla", use_container_width=True):
            if f_home.strip() and f_away.strip():
                st.session_state.matches.insert(
                    0,
                    {
                        "id": f"m_{int(time.time() * 1000)}",
                        "league": f_league.strip() or "Lig",
                        "homeTeam": f_home.strip(),
                        "awayTeam": f_away.strip(),
                        "homeScore": int(f_hscore),
                        "awayScore": int(f_ascore),
                        "minute": int(f_min),
                        "homeShots": int(f_hshots),
                        "awayShots": int(f_ashots),
                        "homeSOT": int(f_hsot),
                        "awaySOT": int(f_asot),
                        "homeCorners": int(f_hcor),
                        "awayCorners": int(f_acor),
                        "homeDA": int(f_hda),
                        "awayDA": int(f_ada),
                        "homeXG": float(f_hxg),
                        "awayXG": float(f_axg),
                    },
                )
                st.session_state.last_updated = datetime.now().strftime("%H:%M:%S")
                st.rerun()

analyzed = [analyze_match(m) for m in st.session_state.matches]
high_count = sum(1 for m in analyzed if m["nextGoalProb"] >= 75)
pressure_count = sum(1 for m in analyzed if m["pressure"] >= 80)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Yüksek Sinyal (%75+)", high_count)
m2.metric("Yüksek Baskı (80+)", pressure_count)
m3.metric("Takip Edilen Maç", len(analyzed))
m4.metric("Son Güncelleme", st.session_state.last_updated)

filtered = [m for m in analyzed if m["nextGoalProb"] >= 75] if filter_mode == "Yüksek Sinyal (%75+)" else analyzed

if sort_mode == "Baskı Skoruna Göre":
    filtered.sort(key=lambda x: (x["pressure"], x["nextGoalProb"]), reverse=True)
elif sort_mode == "Kalan Süreye Göre":
    filtered.sort(key=lambda x: (x["remainingMin"], x["nextGoalProb"]), reverse=True)
else:
    filtered.sort(key=lambda x: (x["nextGoalProb"], x["pressure"]), reverse=True)

top4 = filtered[:4]

st.subheader("En Yüksek Gol Olasılıklı İlk 4 Maç")
if not top4:
    st.info("Bu filtreye uygun maç bulunamadı.")
else:
    table_rows = [
        {
            "Sıra": idx,
            "Dk": f"{m['minute']}'",
            "Maç": f"{m['homeTeam']} {m['homeScore']}-{m['awayScore']} {m['awayTeam']}",
            "Lig": m["league"],
            "Baskı": f"{m['pressure']}/100",
            "Sıradaki Gol": f"{m['predictedTeam']} (%{m['teamShare']})",
            "Sinyal": m["signalLabel"],
            "Gol Olasılığı": f"%{m['nextGoalProb']}",
        }
        for idx, m in enumerate(top4, start=1)
    ]
    st.dataframe(table_rows, use_container_width=True, hide_index=True)

    for m in top4:
        with st.expander(f"{m['minute']}' | {m['homeTeam']} {m['homeScore']}-{m['awayScore']} {m['awayTeam']} — Hızlı Güncelle"):
            b1, b2, b3, b4, b5 = st.columns(5)
            if b1.button("+1 Şut", key=f"s_{m['id']}", use_container_width=True):
                quick_adjust(m["id"], "shot")
                st.rerun()
            if b2.button("+1 İsabetli", key=f"t_{m['id']}", use_container_width=True):
                quick_adjust(m["id"], "sot")
                st.rerun()
            if b3.button("+1 Korner", key=f"c_{m['id']}", use_container_width=True):
                quick_adjust(m["id"], "corner")
                st.rerun()
            if b4.button("+1 Gol", key=f"g_{m['id']}", use_container_width=True):
                quick_adjust(m["id"], "goal")
                st.rerun()
            if b5.button("+5 dk", key=f"m_{m['id']}", use_container_width=True):
                quick_adjust(m["id"], "min5")
                st.rerun()
