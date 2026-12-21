import streamlit as st
import requests
import math
from datetime import datetime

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
    color:white;
}
.block-container {
    max-width:1800px;
    padding:1.2rem 2rem 2rem;
}
.brand {font-size:35px;font-weight:950;letter-spacing:2px;}
.brand span {color:#39d6c4;}
.subtitle {color:#8fa8ca;font-size:12px;letter-spacing:2px;}
.section-heading {font-size:21px;font-weight:900;margin:22px 0 8px;color:#e7efff;}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;
    border-radius:16px;
}
div[data-testid="stMetricLabel"] {color:#a9bfdc !important;font-weight:800;}
div[data-testid="stMetricValue"] {color:white !important;font-weight:900;}
.footer-text {color:#8da6c5;text-align:center;font-size:11px;padding:18px 4px;}
</style>
""", unsafe_allow_html=True)

# API
try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümünü kontrol et.")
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

        return data.get("response", []) or []

    except Exception:
        return []


# Canlı maçlar 180 saniye
@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


# Maç istatistikleri 60 saniye
@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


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
        "possession": get_stat(stats, "Ball Possession")
    }


def team_attack_rate(metrics, minute):
    elapsed = max(float(minute), 10.0)
    scale = 90 / elapsed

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


def pressure_score(metrics):
    return (
        metrics["target"] * 5
        + metrics["inside"] * 2.2
        + metrics["shots"] * 0.65
        + metrics["corners"] * 1.1
        + metrics["big"] * 5
        + metrics["possession"] * 0.06
    )


def poisson_probability(expected):
    expected = max(0, expected)
    return round((1 - math.exp(-expected)) * 100, 1)


def remaining_minutes(minute, status):
    if status == "HT":
        return 45, "İKİNCİ YARI"

    if minute <= 45:
        return max(0, 45 - minute), "İLK YARI"

    return max(0, 90 - minute), "İKİNCİ YARI"


# MAÇ ANALİZİ
def analyze_match(match, stats_response):

    fixture = match.get("fixture", {})
    status = fixture.get("status", {})
    minute = status.get("elapsed")
    status_short = status.get("short", "")

    if minute is None:
        return None

    minute = int(minute)

    if minute < 10:
        return None

    if status_short not in ("1H", "2H", "LIVE", "HT"):
        return None

    if status_short != "HT" and minute >= 90:
        return None

    teams = match.get("teams", {})
    home_team = teams.get("home", {})
    away_team = teams.get("away", {})

    home = home_team.get("name", "Ev Sahibi")
    away = away_team.get("name", "Deplasman")

    home_stats = get_team_stats(
        stats_response,
        home_team.get("id")
    )

    away_stats = get_team_stats(
        stats_response,
        away_team.get("id")
    )

    if not home_stats or not away_stats:
        return None

    hm = read_team_metrics(home_stats)
    am = read_team_metrics(away_stats)

    goals = match.get("goals", {})

    home_goals = int(goals.get("home") or 0)
    away_goals = int(goals.get("away") or 0)

    # Atılmış goller sinyal olarak kullanılmaz.
    # Tahmin mevcut skor ve kalan süre üzerinden yapılır.

    remaining, period = remaining_minutes(
        minute,
        status_short
    )

    if remaining <= 0:
        return None

    home_rate = team_attack_rate(hm, minute)
    away_rate = team_attack_rate(am, minute)

    # Gerideki takımın olası hücum artışı.
    # Skor tek başına gol ihtimalini yükseltmez.
    if minute >= 55:
        if home_goals < away_goals:
            home_rate *= 1.08
        elif away_goals < home_goals:
            away_rate *= 1.08

    home_expected = home_rate * remaining / 90
    away_expected = away_rate * remaining / 90

    total_expected = home_expected + away_expected

    # KALAN SÜREDE EN AZ BİR YENİ GOL
    probability = poisson_probability(total_expected)

    # TAKIMLARIN AYRI GOL İHTİMALLERİ
    home_probability = poisson_probability(home_expected)
    away_probability = poisson_probability(away_expected)

    rate_sum = home_rate + away_rate

    home_share = round(home_rate / rate_sum * 100, 1)
    away_share = round(100 - home_share, 1)

    # BASKI ANALİZİ
    home_pressure = pressure_score(hm)
    away_pressure = pressure_score(am)

    if home_pressure > away_pressure * 1.12:
        pressure_team = home
    elif away_pressure > home_pressure * 1.12:
        pressure_team = away
    else:
        pressure_team = "İki takım dengede"

    if home_rate > away_rate * 1.12:
        likely_team = home
    elif away_rate > home_rate * 1.12:
        likely_team = away
    else:
        likely_team = "Belirgin üstünlük yok"

    # DEVRE TAHMİNLERİ
    first_probability = None
    second_probability = None

    if status_short in ("1H", "LIVE") and minute <= 45:

        first_remaining = max(0, 45 - minute)

        first_probability = poisson_probability(
            (home_rate + away_rate) * first_remaining / 90
        )

        second_probability = poisson_probability(
            (home_rate + away_rate) * 45 / 90
        )

    elif status_short == "HT":

        second_probability = poisson_probability(
            (home_rate + away_rate) * 45 / 90
        )

    elif minute > 45:

        second_probability = probability

    # VERİ KALİTESİ
    signals = sum([
        hm["shots"] > 0 or am["shots"] > 0,
        hm["target"] > 0 or am["target"] > 0,
        hm["inside"] > 0 or am["inside"] > 0,
        hm["corners"] > 0 or am["corners"] > 0
    ])

    if signals >= 3:
        quality = "Orta"
    elif signals >= 1:
        quality = "Sınırlı"
    else:
        quality = "Çok sınırlı"

    return {
        "home": home,
        "away": away,
        "minute": minute,
        "score": f"{home_goals} - {away_goals}",
        "probability": probability,
        "home_probability": home_probability,
        "away_probability": away_probability,
        "home_share": home_share,
        "away_share": away_share,
        "pressure_team": pressure_team,
        "likely_team": likely_team,
        "first_probability": first_probability,
        "second_probability": second_probability,
        "period": period,
        "quality": quality,
        "home_pressure": home_pressure,
        "away_pressure": away_pressure
    }


# MAÇ KARTI
def show_match_card(item, rank):

    with st.container(border=True):

        st.markdown(
            f"**#{rank} {item['home']} – {item['away']}**"
        )

        st.caption(f"{item['minute']}' • CANLI")

        c1, c2 = st.columns(2)

        with c1:
            st.markdown(
                f"<h2 style='margin:0'>{item['score']}</h2>",
                unsafe_allow_html=True
            )
            st.caption("Güncel skor")

        with c2:
            st.metric(
                f"KALAN {item['period']} GOL İHTİMALİ",
                f"%{item['probability']}"
            )
            st.caption(f"Veri seviyesi: {item['quality']}")

        st.divider()

        st.markdown("**⚽ SONRAKİ GOLÜ ATMA DAĞILIMI**")

        a, b = st.columns(2)

        with a:
            st.metric(item["home"], f"%{item['home_share']}")
            st.caption(
                f"Kalan sürede gol ihtimali: %{item['home_probability']}"
            )

        with b:
            st.metric(item["away"], f"%{item['away_share']}")
            st.caption(
                f"Kalan sürede gol ihtimali: %{item['away_probability']}"
            )

        st.progress(item["home_share"] / 100)

        st.caption(
            "Dağılım, gol olması durumunda takımların göreli payıdır. "
            "Gol olacağının garantisi değildir."
        )

        st.divider()

        st.markdown("**🔥 MAÇ BASKI ANALİZİ**")

        st.write(f"**Baskı kuran takım:** {item['pressure_team']}")
        st.write(f"**Hücumda öne çıkan:** {item['likely_team']}")

        st.divider()

        st.markdown("**DEVRELERE GÖRE GOL BEKLENTİSİ**")

        x, y = st.columns(2)

        with x:
            if item["first_probability"] is None:
                st.metric("İLK YARI", "TAMAMLANDI")
            else:
                st.metric(
                    "KALAN İLK YARI",
                    f"%{item['first_probability']}"
                )

        with y:
            if item["second_probability"] is None:
                st.metric("İKİNCİ YARI", "TAMAMLANDI")
            else:
                st.metric(
                    "İKİNCİ YARI",
                    f"%{item['second_probability']}"
                )

        if item["quality"] == "Çok sınırlı":
            st.warning("İstatistik yetersiz. Bu tahmine güvenme.")
        elif item["quality"] == "Sınırlı":
            st.info("Bazı veriler eksik. Tahmin belirsizliği yüksek.")


# ANA EKRAN
st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • NEXT GOAL RADAR</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-heading">🔥 SONRAKİ GOL İÇİN EN GÜÇLÜ 4 CANLI MAÇ</div>',
    unsafe_allow_html=True
)

st.caption(
    "Mevcut skordan sonraki gol ihtimali değerlendirilir. "
    "Atılmış goller tek başına gol sinyali oluşturmaz."
)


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

        stats = get_fixture_stats(fixture_id)

        result = analyze_match(match, stats)

        if result:
            analyzed.append(result)

    if not analyzed:
        st.info(
            "Yeterli istatistik verisi bulunan canlı maç yok. "
            "Bir sonraki taramada tekrar denenecek."
        )
        return

    analyzed.sort(
        key=lambda x: (
            x["probability"],
            max(x["home_pressure"], x["away_pressure"])
        ),
        reverse=True
    )

    top_four = analyzed[:4]

    a, b, c = st.columns(3)

    a.metric("TARANAN CANLI MAÇ", len(current_live))
    b.metric("ANALİZ EDİLEN", len(analyzed))
    c.metric("GÖSTERİLEN", len(top_four))

    for row_start in range(0, len(top_four), 2):

        cols = st.columns(2)

        for offset, col in enumerate(cols):

            idx = row_start + offset

            if idx >= len(top_four):
                continue

            with col:
                show_match_card(top_four[idx], idx + 1)

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} "
        " • Ekran yenileme: 60 saniye"
    )


goal_radar()

st.markdown(
    "<div class='footer-text'>MATCH IQ • SONRAKİ GOL ANALİZİ</div>",
    unsafe_allow_html=True
)

st.caption(
    "Yüzdeler istatistiklerden üretilen yaklaşık tahminlerdir. "
    "Gerçek xG veya garanti değildir. Canlı veriler gecikmeli ya da eksik olabilir. "
    "Tek başına bahis kararı vermek için kullanılmamalıdır."
)
