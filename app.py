
import streamlit as st
import requests
import math

# =====================================================
# MATCH IQ
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

if not API_KEY:
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()


# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #101827;
}

header[data-testid="stHeader"] {
    height: 0;
}

.block-container {
    max-width: 100% !important;
    padding: 0.5rem 1rem 0.3rem 1rem !important;
}

h1 {
    color: #55D6E8 !important;
    font-size: 23px !important;
    margin: 0 !important;
}

h2, h3 {
    color: #55D6E8 !important;
    font-size: 14px !important;
}

p {
    margin: 0 !important;
}

[data-testid="stCaptionContainer"] * {
    color: #AFC2D9 !important;
    font-size: 9px !important;
}

[data-testid="stMetric"] {
    background: #172338;
    border: 1px solid #344966;
    border-radius: 6px;
    padding: 3px 6px !important;
}

[data-testid="stMetricLabel"] * {
    font-size: 9px !important;
}

[data-testid="stMetricValue"] * {
    font-size: 15px !important;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #172338;
    border: 1px solid #344966;
    border-radius: 8px;
    padding: 6px 8px !important;
}

[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] {
    gap: 0.15rem !important;
}

[data-testid="column"] {
    padding-left: 3px !important;
    padding-right: 3px !important;
}

.stProgress > div {
    height: 4px !important;
}

.stProgress > div > div > div {
    background: #36C6D7;
}

hr {
    margin: 5px 0 !important;
    border-color: #344966;
}

footer {
    display: none;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API İSTEKLERİ
# =====================================================

def api_get(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=15
        )

        if response.status_code == 200:
            return response.json().get("response", [])

        return []

    except requests.RequestException:
        return []


@st.cache_data(ttl=60)
def get_live_matches():
    return api_get("/fixtures", {"live": "all"})


@st.cache_data(ttl=180)
def get_match_stats(fixture_id):
    return api_get(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# MAÇ BİLGİLERİ
# =====================================================

def get_info(match):
    fixture = match.get("fixture", {})
    teams = match.get("teams", {})
    goals = match.get("goals", {})
    league = match.get("league", {})
    status = fixture.get("status", {})

    return {
        "id": fixture.get("id"),
        "home": teams.get("home", {}).get("name", "Ev Sahibi"),
        "away": teams.get("away", {}).get("name", "Deplasman"),
        "hg": goals.get("home") or 0,
        "ag": goals.get("away") or 0,
        "minute": status.get("elapsed") or 0,
        "status": status.get("short", ""),
        "league": league.get("name", "")
    }


def number(value):
    if value is None:
        return 0

    try:
        return float(
            str(value).replace("%", "").replace(",", ".")
        )
    except (ValueError, TypeError):
        return 0


def get_stat(stats, names):
    wanted = [name.lower() for name in names]

    for item in stats:
        if str(item.get("type", "")).lower() in wanted:
            return item.get("value")

    return None


# =====================================================
# TAKIM İSTATİSTİKLERİ
# =====================================================

def get_team_stats(match, stats):
    home_id = match.get("teams", {}).get("home", {}).get("id")
    away_id = match.get("teams", {}).get("away", {}).get("id")

    home_stats = []
    away_stats = []

    for item in stats:
        team_id = item.get("team", {}).get("id")

        if team_id == home_id:
            home_stats = item.get("statistics", [])

        elif team_id == away_id:
            away_stats = item.get("statistics", [])

    return home_stats, away_stats


def read_team_data(stats):
    possession = number(
        get_stat(stats, ["Ball Possession"])
    )

    passes = number(
        get_stat(stats, ["Total Passes"])
    )

    accurate = number(
        get_stat(stats, ["Passes Accurate"])
    )

    accuracy = number(
        get_stat(stats, ["Passes %"])
    )

    if accuracy == 0 and passes > 0:
        accuracy = accurate / passes * 100

    return {
        "possession": possession,
        "passes": passes,
        "accurate": accurate,
        "accuracy": accuracy
    }


# =====================================================
# TEMPO PUANI
# =====================================================

def calculate_tempo(home_data, away_data, minute):
    if minute < 10:
        return None

    total_passes = (
        home_data["passes"] + away_data["passes"]
    )

    total_accurate = (
        home_data["accurate"] + away_data["accurate"]
    )

    possession = (
        home_data["possession"] + away_data["possession"]
    )

    if total_passes <= 0:
        return None

    passes_per_minute = total_passes / minute
    accurate_per_minute = total_accurate / minute

    # Ölçeklenmiş tempo bileşenleri
    pass_score = min(100, passes_per_minute / 22 * 100)
    accurate_score = min(100, accurate_per_minute / 19 * 100)

    # Topa sahip olma iki takımın toplamında yaklaşık 100'dür.
    possession_score = min(100, possession)

    tempo = (
        pass_score * 0.55
        + accurate_score * 0.30
        + possession_score * 0.15
    )

    return {
        "score": tempo,
        "passes_per_minute": passes_per_minute,
        "accurate_per_minute": accurate_per_minute
    }


# =====================================================
# BASKI HESABI
# =====================================================

def pressure_score(data, minute):
    if minute <= 0:
        return None

    if not any(data.values()):
        return None

    pass_activity = min(
        100,
        data["passes"] / minute / 15 * 100
    )

    return (
        data["possession"] * 0.45
        + pass_activity * 0.35
        + data["accuracy"] * 0.20
    )


def calculate_pressure(home_data, away_data, info):
    hp = pressure_score(home_data, info["minute"])
    ap = pressure_score(away_data, info["minute"])

    if hp is None or ap is None or hp + ap <= 0:
        return "Veri yetersiz", 50, 50

    if hp > ap + 5:
        name = info["home"]
    elif ap > hp + 5:
        name = info["away"]
    else:
        name = "Dengeli"

    return name, hp, ap


# =====================================================
# GOL İHTİMALİ
# =====================================================

def calculate_goals(info, hp, ap):
    minute = info["minute"]

    if info["status"] in ["ET", "BT"]:
        duration = 120
    else:
        duration = 90

    remaining = max(0, duration - minute)

    if remaining <= 0:
        return 0, 0, 0, "Dengeli"

    expected = remaining / duration * 1.20

    if hp + ap <= 0:
        home_share = 0.5
        away_share = 0.5
    else:
        home_share = hp / (hp + ap)
        away_share = ap / (hp + ap)

    if minute >= 55:
        if info["hg"] < info["ag"]:
            home_share *= 1.15
        elif info["ag"] < info["hg"]:
            away_share *= 1.15

        total_share = home_share + away_share
        home_share /= total_share
        away_share /= total_share

    home_expected = expected * home_share
    away_expected = expected * away_share

    home_prob = (1 - math.exp(-home_expected)) * 100
    away_prob = (1 - math.exp(-away_expected)) * 100
    total_prob = (1 - math.exp(-expected)) * 100

    if home_prob > away_prob + 3:
        scorer = info["home"]
    elif away_prob > home_prob + 3:
        scorer = info["away"]
    else:
        scorer = "Dengeli"

    return home_prob, away_prob, total_prob, scorer


# =====================================================
# KART TASARIMI
# =====================================================

def draw_card(item, index, col):
    total = item["total"]
    color = (
        "#38D996" if total >= 60
        else "#FFD166" if total >= 40
        else "#F08B8B"
    )

    if item["tempo"] >= 70:
        tempo_label = "ÇOK YÜKSEK"
    elif item["tempo"] >= 50:
        tempo_label = "YÜKSEK"
    elif item["tempo"] >= 35:
        tempo_label = "ORTA"
    else:
        tempo_label = "DÜŞÜK"

    with col:
        with st.container(border=True):

            st.markdown(
                f"<div style='display:flex;justify-content:space-between;'>"
                f"<span style='color:#55D6E8;font-size:10px;font-weight:800'>"
                f"#{index}</span>"
                f"<span style='color:#AFC2D9;font-size:9px'>"
                f"{item['league']} • {item['minute']}'</span>"
                f"</div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<div style='text-align:center;color:white;"
                f"font-size:13px;font-weight:800;'>"
                f"{item['home']} "
                f"<span style='color:#55D6E8;font-size:16px'>"
                f"{item['hg']} - {item['ag']}</span> "
                f"{item['away']}</div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<div style='display:flex;justify-content:space-between;'>"
                f"<span style='font-size:9px;color:#55D6E8;font-weight:800'>"
                f"TEMPO: {tempo_label}</span>"
                f"<span style='font-size:12px;color:#55D6E8;font-weight:900'>"
                f"{item['tempo']:.0f}/100</span></div>",
                unsafe_allow_html=True
            )

            st.progress(int(min(100, item["tempo"])))

            st.markdown(
                f"<div style='display:flex;justify-content:space-between;'>"
                f"<span style='font-size:9px;color:{color};font-weight:800'>"
                f"EK GOL İHTİMALİ</span>"
                f"<span style='font-size:15px;color:{color};font-weight:900'>"
                f"%{total:.0f}</span></div>",
                unsafe_allow_html=True
            )

            st.progress(int(total))

            st.markdown(
                f"<div style='font-size:9px;color:#C7D5E8;'>"
                f"🔥 Baskı: <b>{item['pressure']}</b> "
                f" | ⚽ Gol: <b>{item['scorer']}</b></div>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<div style='display:flex;justify-content:space-between;"
                f"font-size:9px;color:#AFC2D9;'>"
                f"<span>EV SAHİBİ <b style='color:white'>"
                f"%{item['home_prob']:.0f}</b></span>"
                f"<span>DEPLASMAN <b style='color:white'>"
                f"%{item['away_prob']:.0f}</b></span>"
                f"</div>",
                unsafe_allow_html=True
            )


# =====================================================
# CANLI MAÇLARI TARA VE EN TEMPOSU YÜKSEK 4 MAÇI SEÇ
# =====================================================

@st.fragment(run_every=60)
def live_dashboard():

    matches = get_live_matches()

    if not matches:
        st.warning("Şu anda canlı maç bulunamadı.")
        return

    live_statuses = ["1H", "HT", "2H", "ET", "BT", "LIVE"]
    candidates = []

    for match in matches:
        info = get_info(match)

        if info["status"] not in live_statuses:
            continue

        # Önce tempo ölçümü için istatistik al
        stats = get_match_stats(info["id"])

        home_stats, away_stats = get_team_stats(match, stats)

        home_data = read_team_data(home_stats)
        away_data = read_team_data(away_stats)

        tempo_data = calculate_tempo(
            home_data,
            away_data,
            info["minute"]
        )

        # Tempo verisi olmayan maçı sıralamaya katma
        if tempo_data is None:
            continue

        info["tempo"] = tempo_data["score"]
        info["home_data"] = home_data
        info["away_data"] = away_data

        candidates.append(info)

    if not candidates:
        st.warning("Tempo analizi için yeterli istatistik bulunamadı.")
        return

    # En yüksek tempolu 4 maçı seç
    candidates.sort(
        key=lambda x: x["tempo"],
        reverse=True
    )

    selected = candidates[:4]

    # Sadece seçilen 4 maçın gol ve baskı analizini göster
    for item in selected:
        pressure, hp, ap = calculate_pressure(
            item["home_data"],
            item["away_data"],
            item
        )

        home_prob, away_prob, total, scorer = calculate_goals(
            item,
            hp,
            ap
        )

        item.update({
            "pressure": pressure,
            "home_prob": home_prob,
            "away_prob": away_prob,
            "total": total,
            "scorer": scorer
        })

    st.markdown("# ⚽ MATCH IQ")
    st.caption("CANLI MAÇLAR • EN YÜKSEK TEMPOLU 4 MAÇ")

    a, b, c = st.columns(3)
    a.metric("CANLI MAÇ", len(matches))
    b.metric("TEMPOSU ANALİZ EDİLEN", len(candidates))
    c.metric("SEÇİLEN MAÇ", len(selected))

    st.markdown("### 🔥 EN YÜKSEK TEMPOLU MAÇLAR")

    left, right = st.columns(2, gap="small")

    for i, item in enumerate(selected):
        col = left if i % 2 == 0 else right
        draw_card(item, i + 1, col)

    st.caption(
        "Tempo puanı pas/dakika, isabetli pas/dakika ve topa sahip "
        "olma verilerinden tahmin edilir. Şut ve korner kullanılmaz. "
        "Gol ihtimalleri yaklaşık model tahminidir."
    )


live_dashboard()
