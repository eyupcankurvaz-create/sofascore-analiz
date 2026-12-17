
import streamlit as st
import requests
import math
from datetime import datetime

# =====================================================
# MATCH IQ
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: white;
}
.block-container {
    max-width: 1800px;
    padding: 1.2rem 2rem 2rem;
}
.brand {
    font-size:35px;
    font-weight:950;
    letter-spacing:2px;
}
.brand span {color:#39d6c4;}
.subtitle {
    color:#8fa8ca;
    font-size:12px;
    letter-spacing:2px;
}
.section-heading {
    font-size:21px;
    font-weight:900;
    margin:22px 0 8px;
    color:#e7efff;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;
    border-radius:16px;
    box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetric"] {
    padding:3px;
}
div[data-testid="stMetricLabel"] {
    color:#a9bfdc !important;
    font-weight:800;
}
div[data-testid="stMetricValue"] {
    color:white !important;
    font-weight:900;
}
.footer-text {
    color:#8da6c5;
    text-align:center;
    font-size:11px;
    padding:18px 4px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error(
        "API anahtarı bulunamadı. "
        "Streamlit Cloud → Settings → Secrets bölümünü kontrol et."
    )
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=18
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except Exception:
        return []


# =====================================================
# API ÖNBELLEK
# =====================================================

@st.cache_data(ttl=120, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=180, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# İSTATİSTİK FONKSİYONLARI
# =====================================================

def number(value):
    if value is None:
        return 0.0

    if isinstance(value, str):
        value = value.replace("%", "").strip()

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def get_stat(stats, *names):
    for name in names:
        for row in stats or []:
            if row.get("type") == name:
                return number(row.get("value"))
    return 0.0


def get_team_stats(stats_response, team_id):
    for item in stats_response or []:
        if item.get("team", {}).get("id") == team_id:
            return item.get("statistics", []) or []
    return []


def calculate_team(stats):
    shots = get_stat(stats, "Total Shots")
    target = get_stat(stats, "Shots on Goal")
    corners = get_stat(stats, "Corner Kicks")
    possession = get_stat(stats, "Ball Possession")
    inside = get_stat(
        stats,
        "Shots insidebox",
        "Shots Inside Box"
    )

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


# =====================================================
# GOL OLASILIK HESAPLAMA
# =====================================================

def poisson_at_least_one(expected_goals):
    if expected_goals <= 0:
        return 0.0

    return round(
        (1 - math.exp(-expected_goals)) * 100,
        1
    )


def poisson_tail(expected_goals, needed_goals):
    if needed_goals <= 0:
        return None

    if expected_goals <= 0:
        return 0.0

    below = 0.0

    for k in range(needed_goals):
        below += (
            math.exp(-expected_goals)
            * (expected_goals ** k)
            / math.factorial(k)
        )

    return round(
        max(0.0, min(100.0, (1 - below) * 100)),
        1
    )


def get_remaining_period(minute, status_short):

    if status_short == "HT":
        return 45, "İKİNCİ YARI"

    if status_short == "ET":
        return max(0, 120 - minute), "UZATMALAR"

    if minute <= 45:
        return max(0, 45 - minute), "İLK YARI"

    return max(0, 90 - minute), "İKİNCİ YARI"


def calculate_half_probabilities(
    minute,
    status_short,
    base_rate,
    score_factor
):
    """
    İlk yarı ve ikinci yarı ihtimallerini ayrı hesaplar.

    İlk yarı devam ediyorsa:
    - İlk yarı: kalan süre
    - İkinci yarı: tahmini 45 dakika

    Devre arasındaysa:
    - İlk yarı: tamamlandı
    - İkinci yarı: tahmini 45 dakika

    İkinci yarı devam ediyorsa:
    - İlk yarı: tamamlandı
    - İkinci yarı: kalan süre
    """

    # İlk yarı devam ediyor
    if status_short == "1H" or (
        status_short == "LIVE" and minute <= 45
    ):
        first_remaining = max(0, 45 - minute)
        second_remaining = 45

        first_probability = poisson_at_least_one(
            (first_remaining / 90)
            * base_rate
            * score_factor
        )

        second_probability = poisson_at_least_one(
            (second_remaining / 90)
            * base_rate
            * score_factor
        )

        return {
            "first_probability": first_probability,
            "first_remaining": first_remaining,
            "first_label": "KALAN İLK YARI",
            "second_probability": second_probability,
            "second_remaining": 45,
            "second_label": "TAHMİNİ 45 DK."
        }

    # Devre arası
    if status_short == "HT":
        second_probability = poisson_at_least_one(
            (45 / 90)
            * base_rate
            * score_factor
        )

        return {
            "first_probability": None,
            "first_remaining": 0,
            "first_label": "TAMAMLANDI",
            "second_probability": second_probability,
            "second_remaining": 45,
            "second_label": "TAHMİNİ 45 DK."
        }

    # İkinci yarı devam ediyor
    if status_short == "2H" or (
        status_short == "LIVE" and minute > 45
    ):
        second_remaining = max(0, 90 - minute)

        second_probability = poisson_at_least_one(
            (second_remaining / 90)
            * base_rate
            * score_factor
        )

        return {
            "first_probability": None,
            "first_remaining": 0,
            "first_label": "TAMAMLANDI",
            "second_probability": second_probability,
            "second_remaining": second_remaining,
            "second_label": "KALAN SÜRE"
        }

    # Normal süre tamamlandı veya uzatmalar
    return {
        "first_probability": None,
        "first_remaining": 0,
        "first_label": "TAMAMLANDI",
        "second_probability": None,
        "second_remaining": 0,
        "second_label": "TAMAMLANDI"
    }


def calculate_over_probabilities(total_goals, minute, intensity):
    remaining, period = get_remaining_period(
        minute,
        "1H" if minute <= 45 else "2H"
    )

    pressure_factor = max(
        0.65,
        min(1.60, 0.75 + intensity / 100)
    )

    expected_remaining = (
        (remaining / 90)
        * 1.35
        * pressure_factor
    )

    need25 = max(0, 3 - total_goals)
    need35 = max(0, 4 - total_goals)

    over25 = (
        None if need25 == 0
        else poisson_tail(expected_remaining, need25)
    )

    over35 = (
        None if need35 == 0
        else poisson_tail(expected_remaining, need35)
    )

    return over25, over35


def market_text(total_goals, line, probability):
    required = int(line + 0.5)

    if total_goals >= required:
        return "TAMAMLANDI"

    missing = required - total_goals

    if probability is None:
        return f"{missing} gol gerekiyor"

    return f"%{probability} • {missing} gol gerekiyor"


# =====================================================
# MAÇ ANALİZİ
# =====================================================

def analyze_live_match(match, stats_response):

    fixture = match.get("fixture", {})
    status = fixture.get("status", {})

    minute = status.get("elapsed")
    status_short = status.get("short", "")

    if minute is None:
        return None

    minute = int(minute)

    # Analiz edilecek maçlar
    if minute < 10:
        return None

    if status_short not in ("1H", "2H", "ET", "LIVE", "HT"):
        return None

    # Normal süre bitmiş maçları ele
    if minute >= 90 and status_short not in ("HT", "ET"):
        return None

    if status_short == "ET":
        return None

    teams = match.get("teams", {})
    home_team = teams.get("home", {})
    away_team = teams.get("away", {})

    home = home_team.get("name", "Ev Sahibi")
    away = away_team.get("name", "Deplasman")

    home_id = home_team.get("id")
    away_id = away_team.get("id")

    home_stats = get_team_stats(stats_response, home_id)
    away_stats = get_team_stats(stats_response, away_id)

    if not home_stats or not away_stats:
        return None

    goals = match.get("goals", {})

    home_goals = int(goals.get("home") or 0)
    away_goals = int(goals.get("away") or 0)
    total_goals = home_goals + away_goals

    shots = (
        get_stat(home_stats, "Total Shots")
        + get_stat(away_stats, "Total Shots")
    )

    target = (
        get_stat(home_stats, "Shots on Goal")
        + get_stat(away_stats, "Shots on Goal")
    )

    inside = (
        get_stat(
            home_stats,
            "Shots insidebox",
            "Shots Inside Box"
        )
        + get_stat(
            away_stats,
            "Shots insidebox",
            "Shots Inside Box"
        )
    )

    corners = (
        get_stat(home_stats, "Corner Kicks")
        + get_stat(away_stats, "Corner Kicks")
    )

    big_chances = (
        get_stat(home_stats, "Big Chances")
        + get_stat(away_stats, "Big Chances")
    )

    # Aktif devrenin kalan süresi
    remaining, period_label = get_remaining_period(
        minute,
        status_short
    )

    # Dakikaya göre normalize edilmiş istatistikler
    scale = 90 / max(minute, 10)

    shots90 = shots * scale
    target90 = target * scale
    inside90 = inside * scale
    corners90 = corners * scale
    big90 = big_chances * scale

    # Hücum üretkenliği
    base_rate = (
        0.18
        + target90 * 0.105
        + inside90 * 0.032
        + shots90 * 0.010
        + corners90 * 0.018
        + big90 * 0.12
    )

    score_factor = 1.0

    if home_goals != away_goals and minute >= 55:
        score_factor = 1.06

    # Aktif devrenin gol ihtimali
    expected_remaining = (
        (remaining / 90)
        * base_rate
        * score_factor
    )

    probability = poisson_at_least_one(
        expected_remaining
    )

    # İLK YARI VE İKİNCİ YARI AYRI HESAPLAMA
    half_data = calculate_half_probabilities(
        minute,
        status_short,
        base_rate,
        score_factor
    )

    # Hareketlilik puanı
    activity = (
        target * 5.0
        + inside * 2.0
        + shots * 0.75
        + corners * 1.2
        + big_chances * 5.0
    )

    pace = activity / max(minute, 1) * 60

    goal_score = round(
        min(
            100,
            probability * 0.72
            + min(pace, 40) * 0.7
        ),
        1
    )

    home_pressure, home_threat = calculate_team(home_stats)
    away_pressure, away_threat = calculate_team(away_stats)

    if home_threat > away_threat * 1.12:
        dangerous_team = home
    elif away_threat > home_threat * 1.12:
        dangerous_team = away
    else:
        dangerous_team = "İki takım dengede"

    intensity = round(pace, 1)

    over25, over35 = calculate_over_probabilities(
        total_goals,
        minute,
        intensity
    )

    return {
        "fixture_id": fixture.get("id"),
        "home": home,
        "away": away,
        "minute": minute,
        "score": f"{home_goals} - {away_goals}",
        "home_goals": home_goals,
        "away_goals": away_goals,
        "total_goals": total_goals,
        "shots": int(shots),
        "target": int(target),
        "inside": int(inside),
        "corners": int(corners),
        "big_chances": int(big_chances),
        "dangerous_team": dangerous_team,

        # Aktif devrenin olasılığı
        "probability": probability,

        # Ayrı yarı olasılıkları
        "first_probability": half_data["first_probability"],
        "first_remaining": half_data["first_remaining"],
        "first_label": half_data["first_label"],
        "second_probability": half_data["second_probability"],
        "second_remaining": half_data["second_remaining"],
        "second_label": half_data["second_label"],

        "goal_score": goal_score,
        "intensity": intensity,
        "over25": over25,
        "over35": over35,
        "remaining_minutes": remaining,
        "period_label": period_label
    }


# =====================================================
# MAÇ KARTI
# =====================================================

def show_match_card(item, rank):

    with st.container(border=True):

        st.markdown(
            f"**#{rank}  {item['home']} – {item['away']}**"
        )

        st.markdown(
            f"<span style='color:#9db8d8'>{item['minute']}' • CANLI</span>",
            unsafe_allow_html=True
        )

        score_col, active_col = st.columns(2)

        with score_col:
            st.markdown(
                f"<h2 style='margin:0'>{item['score']}</h2>",
                unsafe_allow_html=True
            )
            st.caption("Güncel skor")

        with active_col:
            st.metric(
                f"KALAN {item['period_label']} GOL İHTİMALİ",
                f"%{item['probability']}"
            )
            st.caption(
                f"Gol puanı: {item['goal_score']}/100"
            )

        st.divider()

        st.markdown("**⚽ DEVRELERE GÖRE GOL BEKLENTİSİ**")

        first_col, second_col = st.columns(2)

        with first_col:
            if item["first_probability"] is None:
                st.metric(
                    "İLK YARI",
                    "TAMAMLANDI"
                )
                st.caption("İlk yarı sona erdi.")
            else:
                st.metric(
                    "İLK YARI GOL İHTİMALİ",
                    f"%{item['first_probability']}"
                )
                st.caption(
                    f"Kalan süre: {item['first_remaining']} dakika"
                )

        with second_col:
            if item["second_probability"] is None:
                st.metric(
                    "İKİNCİ YARI",
                    "TAMAMLANDI"
                )
                st.caption("Normal ikinci yarı sona erdi.")
            else:
                st.metric(
                    "İKİNCİ YARI GOL İHTİMALİ",
                    f"%{item['second_probability']}"
                )
                st.caption(
                    f"{item['second_label']} • "
                    f"{item['second_remaining']} dakika"
                )

        st.divider()

        st.caption(
            f"Değerlendirilen aktif devre süresi: "
            f"yaklaşık {item['remaining_minutes']} dakika"
        )

        if item["probability"] >= 65:
            st.success(
                f"Yüksek gol sinyali • {item['dangerous_team']}"
            )
        elif item["probability"] >= 40:
            st.warning(
                f"Orta gol sinyali • {item['dangerous_team']}"
            )
        else:
            st.info(
                f"Düşük gol sinyali • {item['dangerous_team']}"
            )

        s1, s2, s3, s4 = st.columns(4)

        s1.metric("Şut", item["shots"])
        s2.metric("İsabetli", item["target"])
        s3.metric("Korner", item["corners"])
        s4.metric("Ceza sahası", item["inside"])

        st.caption(
            f"2.5 ÜST: {market_text(item['total_goals'], 2.5, item['over25'])} | "
            f"3.5 ÜST: {market_text(item['total_goals'], 3.5, item['over35'])}"
        )


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • GOAL RADAR</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-heading">🔥 EN YÜKSEK GOL İHTİMALLİ 4 CANLI MAÇ</div>',
    unsafe_allow_html=True
)

st.caption(
    "Canlı maçlar taranır ve aktif devrede gol olma ihtimali "
    "en yüksek 4 maç otomatik sıralanır. İlk ve ikinci yarı "
    "olasılıkları ayrıca gösterilir."
)


# =====================================================
# OTOMATİK GOL RADARI
# =====================================================

@st.fragment(run_every=120)
def goal_radar():

    current_live = get_live_matches()

    if not current_live:
        st.warning("Şu anda canlı maç bulunamadı.")
        return

    analyzed = []

    for match in current_live:

        fixture_id = match.get("fixture", {}).get("id")

        if not fixture_id:
            continue

        stats = get_fixture_stats(fixture_id)

        result = analyze_live_match(
            match,
            stats
        )

        if result:
            analyzed.append(result)

    if not analyzed:
        st.info(
            "Yeterli istatistik verisi olan canlı maç bulunamadı. "
            "Bir sonraki taramada tekrar denenecek."
        )
        st.caption(
            f"Son tarama: {datetime.now().strftime('%H:%M:%S')}"
        )
        return

    # Aktif devrenin gol ihtimaline göre sıralama
    analyzed.sort(
        key=lambda x: (
            x["probability"],
            x["goal_score"],
            x["intensity"]
        ),
        reverse=True
    )

    top_four = analyzed[:4]

    a, b, c = st.columns(3)

    with a:
        with st.container(border=True):
            st.metric(
                "TARANAN CANLI MAÇ",
                len(current_live)
            )

    with b:
        with st.container(border=True):
            st.metric(
                "ANALİZ EDİLEN",
                len(analyzed)
            )

    with c:
        with st.container(border=True):
            st.metric(
                "GÖSTERİLEN",
                len(top_four)
            )

    for row_start in range(0, len(top_four), 2):

        cols = st.columns(2)

        for offset, col in enumerate(cols):

            idx = row_start + offset

            if idx >= len(top_four):
                continue

            with col:
                show_match_card(
                    top_four[idx],
                    idx + 1
                )

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} "
        " • Ekran yenileme: 120 saniye"
    )


goal_radar()

st.markdown(
    "<div class='footer-text'>MATCH IQ • CANLI MAÇ GOL RADARI</div>",
    unsafe_allow_html=True
)

st.caption(
    "Yüzdeler maç istatistiklerinden üretilen tahminlerdir. "
    "Gerçek xG veya garanti değildir. İkinci yarı tahmini, "
    "ilk yarı devam ederken mevcut veriler üzerinden hesaplanır."
)
