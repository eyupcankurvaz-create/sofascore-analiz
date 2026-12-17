
import streamlit as st
import requests
import os
import time
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

st_autorefresh(
    interval=60 * 1000,
    key="gol_radar_refresh"
)

BASE_URL = "https://footballdata.io/api/v1"

st.markdown("""
<style>
.stApp {
    background: #0b1220;
    color: #f1f5f9;
}
.block-container {
    padding-top: 1.2rem;
    max-width: 1500px;
}
div[data-testid="stMetric"] {
    background: #152236;
    border: 1px solid #26364c;
    padding: 12px;
    border-radius: 12px;
}
.matchbox {
    background: linear-gradient(135deg,#17263a,#101a2b);
    border: 1px solid #2a3c53;
    border-radius: 14px;
    padding: 16px;
    margin: 8px 0 14px 0;
}
.muted {
    color: #94a3b8;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ GOL RADAR")
st.caption("Canlı maç tarama • Baskı analizi • Otomatik en iyi 4 maç")

# =====================================================
# API ANAHTARI
# =====================================================

try:
    API_KEY = st.secrets["FOOTBALLDATA_API_KEY"]
except Exception:
    API_KEY = os.getenv("FOOTBALLDATA_API_KEY", "")

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info("""
Streamlit Cloud → Settings → Secrets bölümüne ekle:

FOOTBALLDATA_API_KEY = "KENDİ_API_ANAHTARIN"
""")
    st.stop()

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}

# =====================================================
# API İSTEĞİ
# =====================================================

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=20
        )

        if response.status_code == 401:
            return None, "API anahtarı geçersiz."

        if response.status_code == 403:
            return None, "API anahtarının erişim izni yok."

        if response.status_code == 404:
            return None, "API adresi bulunamadı."

        if response.status_code == 429:
            return None, "Aylık API kullanım kotası dolmuş."

        response.raise_for_status()
        result = response.json()

        if isinstance(result, dict):
            if result.get("success") is False:
                error = result.get("error", {})
                if isinstance(error, dict):
                    return None, error.get("message", "API hatası")
                return None, str(error)

            return result.get("data", result), None

        return result, None

    except requests.exceptions.Timeout:
        return None, "API bağlantısı zaman aşımına uğradı."
    except requests.exceptions.RequestException as e:
        return None, f"Bağlantı hatası: {e}"
    except Exception as e:
        return None, f"Veri okunamadı: {e}"


# =====================================================
# ÖNBELLEK
# =====================================================

@st.cache_data(ttl=60, show_spinner=False)
def get_live_matches(api_key):
    return api_get("/fixtures/live")


@st.cache_data(ttl=60, show_spinner=False)
def get_stats(match_id, api_key):
    return api_get(f"/matches/{match_id}/stats")


# =====================================================
# YARDIMCI FONKSİYONLAR
# =====================================================

def unwrap_list(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("matches", "fixtures", "results"):
            value = data.get(key)
            if isinstance(value, list):
                return value

    return []


def team_name(match, side):
    team = match.get(f"{side}_team", {})

    if isinstance(team, dict):
        return (
            team.get("team_name")
            or team.get("name")
            or side.capitalize()
        )

    return str(team or side.capitalize())


def get_league(match):
    league = match.get("league", {})

    if isinstance(league, dict):
        return league.get("name", "Lig bilgisi yok")

    return str(league or "Lig bilgisi yok")


def get_score(match):
    score = match.get("score", {})

    if not isinstance(score, dict):
        score = {}

    try:
        home = int(score.get("home", 0) or 0)
        away = int(score.get("away", 0) or 0)
    except (ValueError, TypeError):
        home, away = 0, 0

    return home, away


def to_number(value):
    if isinstance(value, dict):
        value = value.get("value", value.get("total", 0))

    try:
        return float(str(value).replace("%", "").replace(",", "."))
    except (ValueError, TypeError):
        return 0.0


# =====================================================
# İSTATİSTİK OKUMA
# =====================================================

ALIASES = {
    "shots": ["shots", "total_shots"],
    "on_target": [
        "shots_on_target",
        "on_target",
        "shots_on_goal"
    ],
    "off_target": [
        "shots_off_target",
        "off_target"
    ],
    "corners": ["corners", "corner_kicks"],
    "dangerous": [
        "dangerous_attacks",
        "dangerous_attack"
    ],
    "possession": [
        "possession",
        "ball_possession"
    ],
    "xg": ["xg", "expected_goals"]
}


def read_stat(stats, aliases, side):
    if not isinstance(stats, dict):
        return 0.0

    for key in aliases:
        value = stats.get(key)

        if isinstance(value, dict):
            if side in value:
                return to_number(value[side])

            if f"{side}_total" in value:
                return to_number(value[f"{side}_total"])

        elif isinstance(value, list):
            for item in value:
                if not isinstance(item, dict):
                    continue

                item_side = str(
                    item.get("side", item.get("team", ""))
                ).lower()

                if item_side == side:
                    return to_number(
                        item.get("value", item.get("total", 0))
                    )

    items = stats.get("statistics")

    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue

            name = str(
                item.get("type", item.get("name", ""))
            ).lower()

            if name not in aliases:
                continue

            if side in item:
                return to_number(item[side])

    return 0.0


def collect_stats(data):
    if not isinstance(data, dict):
        return None

    stats = data.get("stats")

    if not isinstance(stats, dict):
        stats = data.get("statistics")

    if not isinstance(stats, dict):
        return None

    result = {"home": {}, "away": {}}

    for side in ("home", "away"):
        for stat_name, aliases in ALIASES.items():
            result[side][stat_name] = read_stat(
                stats, aliases, side
            )

    return result


# =====================================================
# BASKI VE GOL TEHDİDİ
# =====================================================

def pressure(team):
    return (
        team["shots"] * 1.4
        + team["on_target"] * 3.5
        + team["off_target"] * 0.5
        + team["corners"] * 1.8
        + team["dangerous"] * 0.25
        + team["possession"] * 0.08
        + team["xg"] * 12
    )


def threat_percent(home_score, away_score):
    total = home_score + away_score

    if total <= 0:
        return 50, 50

    home = round(home_score / total * 100)
    return home, 100 - home


def analyze_match(match):
    match_id = match.get("match_id") or match.get("id")

    if not match_id:
        return None, "Maç ID bulunamadı"

    stats_data, error = get_stats(match_id, API_KEY)

    if error or not isinstance(stats_data, dict):
        return None, error or "İstatistik yok"

    stats = collect_stats(stats_data)

    if not stats:
        return None, "İstatistik verisi boş"

    home = stats["home"]
    away = stats["away"]

    home_pressure = pressure(home)
    away_pressure = pressure(away)
    total_pressure = home_pressure + away_pressure

    data_count = sum([
        home["shots"], away["shots"],
        home["on_target"], away["on_target"],
        home["corners"], away["corners"],
        home["dangerous"], away["dangerous"],
        home["xg"], away["xg"]
    ])

    if data_count <= 0 or total_pressure <= 0:
        return None, "Yeterli istatistik yok"

    home_pct, away_pct = threat_percent(
        home_pressure, away_pressure
    )

    return {
        "id": match_id,
        "home_name": team_name(match, "home"),
        "away_name": team_name(match, "away"),
        "league": get_league(match),
        "minute": match.get("minute") or match.get("status") or "Canlı",
        "home_goals": get_score(match)[0],
        "away_goals": get_score(match)[1],
        "home": home,
        "away": away,
        "home_pct": home_pct,
        "away_pct": away_pct,
        "match_score": total_pressure
    }, None


# =====================================================
# ÜST KONTROLLER
# =====================================================

col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("### 🔎 Canlı maç taraması")

with col2:
    if st.button("🔄 Şimdi tara", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.caption(
    "Otomatik yenileme: 60 saniye | "
    "En yüksek tehdit puanlı 4 maç gösterilir."
)

# =====================================================
# CANLI MAÇLARI ÇEK
# =====================================================

with st.spinner("Canlı maçlar getiriliyor..."):
    live_data, live_error = get_live_matches(API_KEY)

if live_error:
    st.error(live_error)
    st.stop()

matches = unwrap_list(live_data)

if not matches:
    st.warning("Şu anda API'de canlı maç bulunamadı.")
    st.stop()

st.write(f"**Canlı maç sayısı: {len(matches)}**")

# =====================================================
# TÜM MAÇLARI ANALİZ ET
# =====================================================

results = []
failed = 0

progress = st.progress(0)
status = st.empty()

total_matches = len(matches)

for index, match in enumerate(matches):
    if not isinstance(match, dict):
        continue

    status.caption(
        f"Maç analiz ediliyor: {index + 1}/{total_matches}"
    )

    result, error = analyze_match(match)

    if result:
        results.append(result)
    else:
        failed += 1

    progress.progress((index + 1) / total_matches)

progress.empty()
status.empty()

# =====================================================
# EN İYİ 4 MAÇ
# =====================================================

results.sort(
    key=lambda x: x["match_score"],
    reverse=True
)

top_matches = results[:4]

st.divider()
st.markdown("## 🏆 GOL RADAR - EN İYİ 4 MAÇ")

st.caption(
    f"Analiz edilen: {len(results)} | "
    f"İstatistiği eksik: {failed}"
)

if not top_matches:
    st.warning(
        "Yeterli istatistik bulunan canlı maç yok. "
        "Biraz sonra tekrar taranacak."
    )
    st.stop()

# =====================================================
# MAÇ KARTLARI
# =====================================================

for index, match in enumerate(top_matches, start=1):

    home = match["home"]
    away = match["away"]

    home_pct = match["home_pct"]
    away_pct = match["away_pct"]

    total_goals = (
        match["home_goals"] + match["away_goals"]
    )

    next_line = f"{total_goals + 0.5:.1f} Üst"

    if home_pct >= 60:
        pressure_text = match["home_name"] + " baskılı"
        pressure_color = "#22c55e"
    elif away_pct >= 60:
        pressure_text = match["away_name"] + " baskılı"
        pressure_color = "#22c55e"
    else:
        pressure_text = "Baskı dengeli"
        pressure_color = "#facc15"

    st.markdown(f"""
    <div class="matchbox">
        <div style="display:flex;justify-content:space-between;
                    align-items:center">
            <span style="color:#22c55e;font-weight:800">
                #{index} GOL RADAR
            </span>
            <span class="muted">{match["league"]}</span>
        </div>

        <div style="display:flex;justify-content:space-around;
                    align-items:center;text-align:center;
                    padding:18px 0">
            <div style="flex:1;font-size:17px;font-weight:800">
                {match["home_name"]}
            </div>
            <div style="font-size:29px;font-weight:900;
                        color:#22c55e;padding:0 12px">
                {match["home_goals"]} - {match["away_goals"]}
            </div>
            <div style="flex:1;font-size:17px;font-weight:800">
                {match["away_name"]}
            </div>
        </div>

        <div style="display:flex;justify-content:space-between;
                    color:#94a3b8;font-size:12px">
            <span>⏱ {match["minute"]}</span>
            <span style="color:{pressure_color};font-weight:700">
                {pressure_text}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric(
            match["home_name"],
            f"%{home_pct}",
            "Baskı payı"
        )

    with c2:
        st.metric(
            "Sonraki gol çizgisi",
            next_line,
            "1 gol daha gerekli"
        )

    with c3:
        st.metric(
            match["away_name"],
            f"%{away_pct}",
            "Baskı payı"
        )

    st.caption("Ev sahibi baskı payı")
    st.progress(home_pct / 100)

    st.caption("Deplasman baskı payı")
    st.progress(away_pct / 100)

    with st.expander("📊 Maç istatistikleri"):
        labels = [
            ("Şut", "shots"),
            ("İsabetli şut", "on_target"),
            ("Korner", "corners"),
            ("Tehlikeli atak", "dangerous"),
            ("Topa sahip olma", "possession"),
            ("xG", "xg")
        ]

        for label, key in labels:
            h = home[key]
            a = away[key]

            if h == 0 and a == 0:
                continue

            if key == "xg":
                h_text = f"{h:.2f}"
                a_text = f"{a:.2f}"
            else:
                h_text = f"{h:g}"
                a_text = f"{a:g}"

            a1, a2, a3 = st.columns([2, 3, 2])

            with a1:
                st.write(f"**{h_text}**")

            with a2:
                st.markdown(
                    f"<div style='text-align:center'>{label}</div>",
                    unsafe_allow_html=True
                )

            with a3:
                st.markdown(
                    f"<div style='text-align:right'><b>{a_text}</b></div>",
                    unsafe_allow_html=True
                )

    st.divider()

# =====================================================
# ALT BİLGİ
# =====================================================

st.caption(
    "Son tarama: " + datetime.now().strftime("%H:%M:%S")
)

st.caption(
    "Baskı payı gerçek gol olasılığı değildir; "
    "istatistiklerden hesaplanan karşılaştırmalı bir endekstir."
)
