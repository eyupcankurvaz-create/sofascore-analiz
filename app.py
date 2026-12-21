import math
from datetime import datetime

import requests
import streamlit as st

# =====================================================
# MATCH IQ - SONRAKI GOL RADARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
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
.block-container {max-width:1800px;padding:1.2rem 2rem 2rem;}
.brand {font-size:35px;font-weight:950;letter-spacing:2px;}
.brand span {color:#39d6c4;}
.subtitle {color:#8fa8ca;font-size:12px;letter-spacing:2px;}
.section-heading {font-size:21px;font-weight:900;margin:22px 0 8px;color:#e7efff;}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;border-radius:16px;box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetricLabel"] {color:#a9bfdc !important;font-weight:800;}
div[data-testid="stMetricValue"] {color:white !important;font-weight:900;}
.footer-text {color:#8da6c5;text-align:center;font-size:11px;padding:18px 4px;}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Cloud → Settings → Secrets bölümünü kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=18,
        )
        response.raise_for_status()
        payload = response.json()

        if payload.get("errors"):
            return []

        return payload.get("response", []) or []

    except Exception:
        return []


# Canlı maç listesi 180 saniyede bir yenilenir.
@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


# Her maçın istatistikleri 60 saniyede bir yenilenir.
@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request("/fixtures/statistics", {"fixture": fixture_id})


# =====================================================
# İSTATİSTİK YARDIMCILARI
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


def read_team_metrics(stats):
    return {
        "shots": get_stat(stats, "Total Shots"),
        "target": get_stat(stats, "Shots on Goal"),
        "inside": get_stat(stats, "Shots insidebox", "Shots Inside Box"),
        "corners": get_stat(stats, "Corner Kicks"),
        "big": get_stat(stats, "Big Chances"),
        "possession": get_stat(stats, "Ball Possession"),
    }


def team_attack_rate_per90(metrics, minute):
    """
    API-Football istatistiklerinden türetilen yaklaşık hücum gol hızı.
    Gerçek xG değildir. Gol olayının kendisi bu formüle dahil edilmez.
    """

    elapsed = max(float(minute), 10.0)
    scale = 90.0 / elapsed

    shots90 = metrics["shots"] * scale
    target90 = metrics["target"] * scale
    inside90 = metrics["inside"] * scale
    corners90 = metrics["corners"] * scale
    big90 = metrics["big"] * scale

    rate = (
        0.18
        + target90 * 0.055
        + inside90 * 0.018
        + shots90 * 0.006
        + corners90 * 0.004
        + big90 * 0.10
    )

    return max(0.08, min(2.20, rate))


def team_pressure_score(metrics):
    return (
        metrics["target"] * 5.0
        + metrics["inside"] * 2.2
        + metrics["shots"] * 0.65
        + metrics["corners"] * 1.1
        + metrics["big"] * 5.0
        + metrics["possession"] * 0.06
    )


def poisson_at_least_one(expected_goals):
    expected_goals = max(0.0, expected_goals)
    return round((1.0 - math.exp(-expected_goals)) * 100.0, 1)


def remaining_minutes(minute, status_short):
    if status_short == "HT":
        return 45, "İKİNCİ YARI"

    if status_short == "ET":
        return max(0, 120 - minute), "UZATMALAR"

    if minute <= 45:
        return max(0, 45 - minute), "İLK YARI"

    return max(0, 90 - minute), "İKİNCİ YARI"


# =====================================================
# MAÇ ANALİZİ
# =====================================================

def analyze_live_match(match, stats_response):
    fixture = match.get("fixture", {})
    status = fixture.get("status", {})
    status_short = status.get("short", "")
    minute = status.get("elapsed")

    if minute is None:
        return None

    minute = int(minute)

    if minute < 10 or status_short not in ("1H", "2H", "LIVE", "HT"):
        return None

    if status_short != "HT" and minute >= 90:
        return None

    teams = match.get("teams", {})
    home_team = teams.get("home", {})
    away_team = teams.get("away", {})

    home = home_team.get("name", "Ev sahibi")
    away = away_team.get("name", "Deplasman")
    home_id = home_team.get("id")
    away_id = away_team.get("id")

    home_stats = get_team_stats(stats_response, home_id)
    away_stats = get_team_stats(stats_response, away_id)

    if not home_stats or not away_stats:
        return None

    home_metrics = read_team_metrics(home_stats)
    away_metrics = read_team_metrics(away_stats)

    # Atılmış goller doğrudan gol sinyali oluşturmaz.
    goals = match.get("goals", {})
    home_goals = int(goals.get("home") or 0)
    away_goals = int(goals.get("away") or 0)

    remaining, period_label = remaining_minutes(minute, status_short)

    if remaining <= 0:
        return None

    home_rate = team_attack_rate_per90(home_metrics, minute)
    away_rate = team_attack_rate_per90(away_metrics, minute)

    # Geride olan takımın risk alma ihtimaline sınırlı düzeltme.
    if home_goals < away_goals and minute >= 55:
        home_rate *= 1.08
        away_rate *= 0.97

    elif away_goals < home_goals and minute >= 55:
        away_rate *= 1.08
        home_rate *= 0.97

    home_expected = home_rate * remaining / 90.0
    away_expected = away_rate * remaining / 90.0
    total_expected = home_expected + away_expected

    # Kalan sürede en az bir gol olma ihtimali.
    goal_probability = poisson_at_least_one(total_expected)

    # Takımların ayrı ayrı gol atma ihtimalleri.
    home_score_probability = poisson_at_least_one(home_expected)
    away_score_probability = poisson_at_least_one(away_expected)

    # Gol olması durumunda sonraki gol dağılımı.
    rate_sum = home_rate + away_rate

    home_next_goal_share = (
        round(home_rate / rate_sum * 100, 1)
        if rate_sum else 50.0
    )

    away_next_goal_share = round(100.0 - home_next_goal_share, 1)

    home_pressure = team_pressure_score(home_metrics)
    away_pressure = team_pressure_score(away_metrics)

    if home_pressure > away_pressure * 1.12:
        pressure_team = home
    elif away_pressure > home_pressure * 1.12:
        pressure_team = away
    else:
        pressure_team = "İki takım dengede"

    if home_rate > away_rate * 1.12:
        likely_next_team = home
    elif away_rate > home_rate * 1.12:
        likely_next_team = away
    else:
        likely_next_team = "Belirgin üstünlük yok"

    # Devrelere göre gol beklentisi.
    first_probability = None
    second_probability = None
    first_remaining = 0
    second_remaining = 0

    if status_short in ("1H", "LIVE") and minute <= 45:
        first_remaining = max(0, 45 - minute)

        first_probability = poisson_at_least_one(
            (home_rate + away_rate) * first_remaining / 90.0
        )

        second_probability = poisson_at_least_one(
            (home_rate + away_rate) * 45.0 / 90.0
        )

        first_label = "KALAN İLK YARI"
        second_label = "TAHMİNİ İKİNCİ YARI"

    elif status_short == "HT":
        first_probability = None
        second_remaining = 45

        second_probability = poisson_at_least_one(
            (home_rate + away_rate) * 45.0 / 90.0
        )

        first_label = "TAMAMLANDI"
        second_label = "İKİNCİ YARI"

    else:
        first_probability = None
        second_remaining = remaining
        second_probability = goal_probability

        first_label = "TAMAMLANDI"
        second_label = "KALAN İKİNCİ YARI"

    available_signals = sum([
        home_metrics["shots"] > 0 or away_metrics["shots"] > 0,
        home_metrics["target"] > 0 or away_metrics["target"] > 0,
        home_metrics["inside"] > 0 or away_metrics["inside"] > 0,
        home_metrics["corners"] > 0 or away_metrics["corners"] > 0,
    ])

    if available_signals >= 3:
        data_quality = "Orta"
    elif available_signals >= 1:
        data_quality = "Sınırlı"
    else:
        data_quality = "Çok sınırlı"

    return {
        "fixture_id": fixture.get("id"),
        "home": home,
        "away": away,
        "minute": minute,
        "status": status_short,
        "score": f"{home_goals} - {away_goals}",
        "home_goals": home_goals,
        "away_goals": away_goals,
        "probability": goal_probability,
        "home_score_probability": home_score_probability,
        "away_score_probability": away_score_probability,
        "home_next_goal_share": home_next_goal_share,
        "away_next_goal_share": away_next_goal_share,
        "likely_next_team": likely_next_team,
        "pressure_team": pressure_team,
        "first_probability": first_probability,
        "first_remaining": first_remaining,
        "first_label": first_label,
        "second_probability": second_probability,
        "second_remaining": second_remaining,
        "second_label": second_label,
        "remaining": remaining,
        "period_label": period_label,
        "data_quality": data_quality,
        "home_pressure": home_pressure,
        "away_pressure": away_pressure,
    }


# =====================================================
# MAÇ KARTI
# =====================================================

def show_match_card(item, rank):
    with st.container(border=True):

        st.markdown(f"**#{rank}  {item['home']} – {item['away']}**")

        st.markdown(
            f"<span style='color:#9db8d8'>{item['minute']}' • CANLI</span>",
            unsafe_allow_html=True,
        )

        score_col, probability_col = st.columns(2)

        with score_col:
            st.markdown(
                f"<h2 style='margin:0'>{item['score']}</h2>",
                unsafe_allow_html=True,
            )
            st.caption("Güncel skor")

        with probability_col:
            st.metric(
                f"KALAN {item['period_label']} GOL İHTİMALİ",
                f"%{item['probability']}",
            )
            st.caption(f"Veri seviyesi: {item['data_quality']}")

        st.divider()

        st.markdown("**⚽ SONRAKİ GOLÜ ATMA DAĞILIMI**")

        home_col, away_col = st.columns(2)

        with home_col:
            st.metric(item["home"], f"%{item['home_next_goal_share']}")
            st.caption(
                f"Kalan sürede gol atma: %{item['home_score_probability']}"
            )

        with away_col:
            st.metric(item["away"], f"%{item['away_next_goal_share']}")
            st.caption(
                f"Kalan sürede gol atma: %{item['away_score_probability']}"
            )

        st.progress(
            max(0.0, min(1.0, item["home_next_goal_share"] / 100.0))
        )

        st.caption(
            "Bu dağılım, gol olması durumunda takımların göreli payını gösterir; "
            "tek başına gol olacağı anlamına gelmez."
        )

        st.divider()

        st.markdown("**🔥 MAÇ BASKI ANALİZİ**")
        st.write(f"**Baskı durumu:** {item['pressure_team']}")
        st.write(
            f"**Hücum verilerine göre öne çıkan:** {item['likely_next_team']}"
        )

        st.divider()

        st.markdown("**DEVRELERE GÖRE GOL BEKLENTİSİ**")

        first_col, second_col = st.columns(2)

        with first_col:
            if item["first_probability"] is None:
                st.metric("İLK YARI", "TAMAMLANDI")
            else:
                st.metric(
                    "KALAN İLK YARI",
                    f"%{item['first_probability']}",
                )
                st.caption(
                    f"Kalan süre: {item['first_remaining']} dakika"
                )

        with second_col:
            if item["second_probability"] is None:
                st.metric("İKİNCİ YARI", "TAMAMLANDI")
            else:
                st.metric(
                    item["second_label"],
                    f"%{item['second_probability']}",
                )

                if item["second_remaining"]:
                    st.caption(
                        f"Kalan süre: {item['second_remaining']} dakika"
                    )

        if item["data_quality"] == "Çok sınırlı":
            st.warning(
                "İstatistik verisi yetersiz. Bu maçın tahminine güvenme."
            )

        elif item["data_quality"] == "Sınırlı":
            st.info(
                "Bazı temel istatistikler eksik. Tahmin belirsizliği yüksek olabilir."
            )

        else:
            st.caption(
                "Tahmin, maçın şu ana kadarki istatistiklerine dayalı yaklaşık model çıktısıdır."
            )


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • NEXT GOAL RADAR</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-heading">🔥 SONRAKİ GOL İÇİN EN GÜÇLÜ 4 CANLI MAÇ</div>',
    unsafe_allow_html=True,
)

st.caption(
    "Sistem mevcut skordan sonraki gol ihtimalini değerlendirir. "
    "Atılmış goller tek başına gol sinyali oluşturmaz."
)


# =====================================================
# OTOMATİK YENİLEME
# =====================================================

# Bu bölüm 60 saniyede bir yeniden çalışır.
# Sekme arka plandayken Chrome yenilemeyi geciktirebilir.

@st.fragment(run_every=60)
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

        minute = match.get("fixture", {}).get("status", {}).get("elapsed")
        status = match.get("fixture", {}).get("status", {}).get("short", "")

        if minute is None or int(minute) < 10:
            continue

        if status not in ("1H", "2H", "LIVE", "HT"):
            continue

        stats = get_fixture_stats(fixture_id)

        result = analyze_live_match(match, stats)

        if result:
            analyzed.append(result)

    if not analyzed:
        st.info(
            "Şu anda yeterli istatistik verisi bulunan canlı maç yok. "
            "Bir sonraki taramada tekrar kontrol edilecek."
        )

        st.caption(
            f"Son tarama: {datetime.now().strftime('%H:%M:%S')}"
        )

        return

    analyzed.sort(
        key=lambda x: (
            x["probability"],
            max(x["home_pressure"], x["away_pressure"]),
        ),
        reverse=True,
    )

    top_four = analyzed[:4]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("TARANAN CANLI MAÇ", len(current_live))

    with col2:
        st.metric("ANALİZ EDİLEN", len(analyzed))

    with col3:
        st.metric("GÖSTERİLEN", len(top_four))

    for row_start in range(0, len(top_four), 2):

        cols = st.columns(2)

        for offset, col in enumerate(cols):

            idx = row_start + offset

            if idx >= len(top_four):
                continue

            with col:
                show_match_card(top_four[idx], idx + 1)

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} • "
        "Ekran yenileme: 60 saniye • "
        "Canlı maç listesi önbelleği: 180 saniye"
    )


goal_radar()


st.markdown(
    "<div class='footer-text'>MATCH IQ • SONRAKİ GOL ANALİZİ</div>",
    unsafe_allow_html=True,
)

st.caption(
    "Önemli: Yüzdeler API-Football istatistiklerinden türetilen yaklaşık model "
    "tahminleridir; gerçek xG, doğrulanmış bahis olasılığı veya garanti değildir. "
    "Canlı istatistikler gecikmeli ya da eksik gelebilir. Tek başına bahis kararı "
    "vermek için kullanılmamalıdır."
)
