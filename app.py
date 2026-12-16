
import streamlit as st
import requests
import math

# =========================================
# MATCH IQ
# =========================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #101827;
    color: white;
}
[data-testid="stSidebar"] {
    background: #0b1220;
}
h1 {color:#55d6e8;}
div[data-testid="stMetric"] {
    background:#1b2940;
    border:1px solid #30415d;
    border-radius:10px;
    padding:12px;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:#172338;
    border:1px solid #30415d;
    border-radius:12px;
}
.stProgress > div > div > div {
    background:#36c6d7;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ MATCH IQ")
st.caption("Canlı hücum • Baskı • Gol beklentisi")

# =========================================
# API
# =========================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}


def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=15
        )
        response.raise_for_status()

        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except Exception:
        return []


@st.cache_data(ttl=60, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_match_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =========================================
# YARDIMCI FONKSİYONLAR
# =========================================

def number(value):
    if value is None:
        return 0

    try:
        if isinstance(value, str):
            value = value.replace("%", "").strip()
        return float(value)
    except Exception:
        return 0


def get_value(stats, names):
    for item in stats:
        name = item.get("type", "").lower().strip()

        for wanted in names:
            if name == wanted.lower():
                return number(item.get("value"))

    return 0


def get_teams(match):
    teams = match.get("teams", {})

    home = teams.get("home", {})
    away = teams.get("away", {})

    return (
        home.get("name", "Ev sahibi"),
        away.get("name", "Deplasman"),
        home.get("id"),
        away.get("id")
    )


def get_score(match):
    goals = match.get("goals", {})

    return (
        goals.get("home") or 0,
        goals.get("away") or 0
    )


def get_minute(match):
    return int(
        match.get("fixture", {})
        .get("status", {})
        .get("elapsed") or 0
    )


def split_stats(match, stats):
    _, _, home_id, away_id = get_teams(match)

    home_stats = []
    away_stats = []

    for team in stats:
        team_id = team.get("team", {}).get("id")

        if team_id == home_id:
            home_stats = team.get("statistics", [])

        elif team_id == away_id:
            away_stats = team.get("statistics", [])

    return home_stats, away_stats


# =========================================
# TAKIM VERİLERİ
# =========================================

def get_team_data(stats):

    possession = get_value(
        stats,
        ["Ball Possession"]
    )

    total_passes = get_value(
        stats,
        ["Total passes", "Total Passes"]
    )

    accurate_passes = get_value(
        stats,
        ["Passes accurate", "Accurate Passes"]
    )

    pass_percent = get_value(
        stats,
        ["Passes %", "Passes Percentage"]
    )

    offsides = get_value(
        stats,
        ["Offsides"]
    )

    # Bazı veri sağlayıcıları atak sayılarını
    # farklı isimlerle gönderebilir.
    attacks = get_value(
        stats,
        ["Attacks", "Total Attacks"]
    )

    dangerous_attacks = get_value(
        stats,
        ["Dangerous Attacks", "Dangerous attack"]
    )

    if pass_percent == 0 and total_passes > 0:
        pass_percent = (
            accurate_passes / total_passes * 100
        )

    return {
        "possession": possession,
        "passes": total_passes,
        "accurate": accurate_passes,
        "pass_percent": pass_percent,
        "offsides": offsides,
        "attacks": attacks,
        "dangerous": dangerous_attacks
    }


# =========================================
# BASKI VE HÜCUM GÜCÜ
# =========================================

def calculate_team_power(data, minute):

    # Pas temposu: dakika başına pas
    pass_rate = (
        data["passes"] / max(minute, 1)
    )

    pass_score = min(100, pass_rate * 10)

    possession_score = min(
        100,
        data["possession"] * 1.5
    )

    accuracy_score = min(
        100,
        data["pass_percent"]
    )

    # Gerçek atak verisi varsa kullan.
    has_attack_data = (
        data["attacks"] > 0
        or data["dangerous"] > 0
    )

    if has_attack_data:

        attack_rate = (
            data["attacks"] / max(minute, 1)
        )

        dangerous_rate = (
            data["dangerous"] / max(minute, 1)
        )

        attack_score = min(
            100,
            attack_rate * 12
            + dangerous_rate * 25
        )

        power = (
            possession_score * 0.25
            + pass_score * 0.15
            + accuracy_score * 0.15
            + attack_score * 0.45
        )

    else:

        # Atak verisi yoksa tahmini oyun kontrolü.
        power = (
            possession_score * 0.45
            + pass_score * 0.25
            + accuracy_score * 0.30
        )

    power = max(0, min(100, power))

    return round(power, 1), has_attack_data


def pressure_comparison(home_power, away_power):

    difference = home_power - away_power

    if abs(difference) < 7:
        return "İki takım dengeli"

    if difference > 0:
        return "Ev sahibi daha baskılı"

    return "Deplasman daha baskılı"


# =========================================
# GOL BEKLENTİSİ
# =========================================

def calculate_goal_expectation(
    minute,
    home_power,
    away_power,
    home_goals,
    away_goals
):

    remaining = max(0, 90 - minute)

    average_power = (
        home_power + away_power
    ) / 2

    # Genel maç temposu
    tempo_factor = (
        0.65 + average_power / 100
    )

    # Geride olan takımın hücum ihtiyacı
    home_score_effect = 1.0
    away_score_effect = 1.0

    if home_goals < away_goals:
        home_score_effect = 1.15
        away_score_effect = 0.92

    elif away_goals < home_goals:
        away_score_effect = 1.15
        home_score_effect = 0.92

    home_lambda = (
        remaining / 90
        * 0.65
        * tempo_factor
        * (home_power / 50)
        * home_score_effect
    )

    away_lambda = (
        remaining / 90
        * 0.65
        * tempo_factor
        * (away_power / 50)
        * away_score_effect
    )

    home_lambda = max(0, home_lambda)
    away_lambda = max(0, away_lambda)

    total_lambda = home_lambda + away_lambda

    return (
        round(home_lambda, 2),
        round(away_lambda, 2),
        round(total_lambda, 2)
    )


# =========================================
# POISSON GOL OLASILIĞI
# =========================================

def poisson_tail(lam, required):

    if required <= 0:
        return 100

    probability = 0

    for i in range(required):
        probability += (
            math.exp(-lam)
            * lam ** i
            / math.factorial(i)
        )

    return round(
        max(0, min(100, (1 - probability) * 100))
    )


def get_over_probabilities(total_goals, expected):

    over25 = None
    over35 = None

    if total_goals < 3:
        over25 = poisson_tail(
            expected,
            3 - total_goals
        )

    if total_goals < 4:
        over35 = poisson_tail(
            expected,
            4 - total_goals
        )

    return over25, over35


# =========================================
# SONRAKİ GOL TAHMİNİ
# =========================================

def next_goal_prediction(home_power, away_power):

    total = home_power + away_power

    if total <= 0:
        return "Yeterli veri yok"

    home_share = home_power / total

    if abs(home_share - 0.5) < 0.07:
        return "İki takım yakın"

    if home_share > 0.5:
        return "Ev sahibi gol için daha yakın"

    return "Deplasman gol için daha yakın"


# =========================================
# CANLI MAÇ SEÇİMİ
# =========================================

matches = get_live_matches()

st.sidebar.title("📡 Canlı maçlar")

if st.sidebar.button("🔄 Maç listesini yenile"):
    get_live_matches.clear()
    get_match_stats.clear()
    st.rerun()

selected_match = None

if matches:

    options = {}

    for match in matches:

        fixture_id = match.get("fixture", {}).get("id")

        home, away, _, _ = get_teams(match)
        hg, ag = get_score(match)
        minute = get_minute(match)

        label = (
            f"{home} {hg}-{ag} {away} | {minute}'"
        )

        options[label] = fixture_id

    selected_label = st.sidebar.selectbox(
        "Analiz edilecek maç",
        list(options.keys())
    )

    selected_id = options[selected_label]

    for match in matches:
        if match.get("fixture", {}).get("id") == selected_id:
            selected_match = match
            break

else:
    st.sidebar.info("Canlı maç bulunamadı.")


# =========================================
# ANA ANALİZ
# =========================================

st.subheader("🎯 Maç analizi")

if selected_match:

    @st.fragment(run_every=60)
    def show_analysis(match):

        fixture_id = match.get("fixture", {}).get("id")

        stats = get_match_stats(fixture_id)

        home, away, _, _ = get_teams(match)
        hg, ag = get_score(match)
        minute = get_minute(match)

        status = (
            match.get("fixture", {})
            .get("status", {})
            .get("short", "")
        )

        st.markdown(
            f"### {home}  {hg} - {ag}  {away}"
        )

        st.caption(
            f"{minute}. dakika • {status}"
        )

        if not stats:
            st.warning(
                "Bu maç için henüz yeterli istatistik yok."
            )
            return

        home_stats, away_stats = split_stats(
            match,
            stats
        )

        if not home_stats or not away_stats:
            st.warning("Takım verileri bulunamadı.")
            return

        home_data = get_team_data(home_stats)
        away_data = get_team_data(away_stats)

        home_power, home_has_attacks = calculate_team_power(
            home_data,
            minute
        )

        away_power, away_has_attacks = calculate_team_power(
            away_data,
            minute
        )

        # BASKI

        st.markdown("#### 🔥 Baskı gücü")

        c1, c2 = st.columns(2)

        with c1:
            st.metric(home, f"{home_power}/100")
            st.progress(home_power / 100)

        with c2:
            st.metric(away, f"{away_power}/100")
            st.progress(away_power / 100)

        st.info(
            "⚡ " + pressure_comparison(
                home_power,
                away_power
            )
        )

        # VERİ DURUMU

        if home_has_attacks and away_has_attacks:
            st.caption(
                "Atak verisi mevcut: atak ve tehlikeli ataklar "
                "baskı hesabına dahil edildi."
            )
        else:
            st.caption(
                "Atak verisi API'de bulunmadığı için baskı puanı "
                "top kontrolü ve pas verilerinden tahmin edildi."
            )

        # HÜCUM VERİLERİ

        st.markdown("#### 📊 Oyun kontrolü")

        c1, c2 = st.columns(2)

        c1.metric(
            f"{home} topa sahip olma",
            f"%{home_data['possession']}"
        )

        c2.metric(
            f"{away} topa sahip olma",
            f"%{away_data['possession']}"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            f"{home} başarılı pas",
            int(home_data["accurate"])
        )

        c2.metric(
            f"{away} başarılı pas",
            int(away_data["accurate"])
        )

        if home_has_attacks or away_has_attacks:

            c1, c2 = st.columns(2)

            c1.metric(
                f"{home} tehlikeli atak",
                int(home_data["dangerous"])
            )

            c2.metric(
                f"{away} tehlikeli atak",
                int(away_data["dangerous"])
            )

        # GOL BEKLENTİSİ

        home_x, away_x, total_x = calculate_goal_expectation(
            minute,
            home_power,
            away_power,
            hg,
            ag
        )

        st.markdown("#### ⚽ Kalan süre gol beklentisi")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            f"{home} gol beklentisi",
            home_x
        )

        c2.metric(
            f"{away} gol beklentisi",
            away_x
        )

        c3.metric(
            "Toplam gol beklentisi",
            total_x
        )

        # SONRAKİ GOL

        st.markdown("#### 🎯 Sonraki gol tahmini")

        st.info(
            next_goal_prediction(
                home_power,
                away_power
            )
        )

        # ÜST TAHMİNLERİ

        over25, over35 = get_over_probabilities(
            hg + ag,
            total_x
        )

        st.markdown("#### 📈 Gol marketleri")

        columns = st.columns(2)

        if over25 is not None:
            columns[0].metric(
                "2.5 ÜST",
                f"%{over25}"
            )

        if over35 is not None:
            columns[1].metric(
                "3.5 ÜST",
                f"%{over35}"
            )

        if over25 is None and over35 is None:
            st.success(
                "3.5 üst çizgisi maç skorunda gerçekleşmiş."
            )

        st.caption(
            "Gol beklentileri tahmini model değerleridir. "
            "Resmî xG veya garanti edilmiş olasılık değildir."
        )

    show_analysis(selected_match)

else:
    st.info("Sol menüden canlı bir maç seç.")
