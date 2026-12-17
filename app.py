
import streamlit as st
import requests
import time
import math
from datetime import datetime

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "https://v3.football.api-sports.io"

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    API_KEY = ""

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #080d1b 0%, #11172b 55%, #101426 100%);
    color: #f2f5ff;
}
header[data-testid="stHeader"] {
    background: transparent;
}
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}
.main-title {
    font-size: 34px;
    font-weight: 900;
    letter-spacing: 2px;
    color: #ffffff;
}
.subtitle {
    color: #8995b5;
    font-size: 13px;
    margin-bottom: 20px;
}
.section-title {
    font-size: 20px;
    font-weight: 800;
    color: #eaf0ff;
    margin: 12px 0;
}
.match-card {
    background: linear-gradient(135deg, #1a2540, #151d33);
    border: 1px solid #2b3a60;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 10px;
}
.signal-strong {
    color: #35e6a0;
    font-weight: 900;
}
.signal-medium {
    color: #ffc857;
    font-weight: 900;
}
.signal-low {
    color: #ff7373;
    font-weight: 900;
}
div[data-testid="stMetric"] {
    background: #17213a;
    border: 1px solid #293958;
    padding: 14px;
    border-radius: 13px;
}
div[data-testid="stMetricLabel"] {
    color: #9daaca;
}
div[data-testid="stMetricValue"] {
    color: #ffffff;
}
.stSelectbox label {
    color: #dce5ff !important;
}
div.stButton > button {
    border-radius: 10px;
    border: 1px solid #3c568b;
    background: #24385f;
    color: white;
    font-weight: 700;
}
div.stButton > button:hover {
    background: #34528a;
    border-color: #6a91e8;
    color: white;
}
hr {
    border-color: #293653;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API
# =====================================================

def api_request(endpoint, params=None):
    if not API_KEY:
        return None

    headers = {
        "x-apisports-key": API_KEY
    }

    try:
        response = requests.get(
            f"{API_URL}/{endpoint}",
            headers=headers,
            params=params,
            timeout=15
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("response", [])

        return None

    except Exception:
        return None


@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("fixtures", {"live": "all"}) or []


@st.cache_data(ttl=120, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "fixtures/statistics",
        {"fixture": fixture_id}
    ) or []


# =====================================================
# YARDIMCI FONKSİYONLAR
# =====================================================

def get_stat(stats, names):
    for item in stats:
        for name in names:
            if item.get("type", "").lower() == name.lower():
                value = item.get("value")

                if value is None:
                    return 0

                if isinstance(value, str):
                    value = value.replace("%", "").strip()

                try:
                    return float(value)
                except Exception:
                    return 0

    return 0


def get_match_stats(stats_data):
    home = {}
    away = {}

    if len(stats_data) >= 2:
        home = stats_data[0].get("statistics", [])
        away = stats_data[1].get("statistics", [])

    def total(names):
        return get_stat(home, names) + get_stat(away, names)

    return {
        "shots": total(["Total Shots"]),
        "target": total(["Shots on Goal"]),
        "inside": total(["Shots insidebox"]),
        "corners": total(["Corner Kicks"]),
        "dangerous": total(["Dangerous Attacks"]),
        "home_shots": get_stat(home, ["Total Shots"]),
        "away_shots": get_stat(away, ["Total Shots"]),
        "home_target": get_stat(home, ["Shots on Goal"]),
        "away_target": get_stat(away, ["Shots on Goal"]),
        "home_corners": get_stat(home, ["Corner Kicks"]),
        "away_corners": get_stat(away, ["Corner Kicks"])
    }


def poisson_tail(expected_goals, needed_goals):
    if needed_goals <= 0:
        return 100

    expected_goals = max(0, expected_goals)

    probability = 0

    for k in range(needed_goals):
        probability += (
            math.exp(-expected_goals)
            * expected_goals ** k
            / math.factorial(k)
        )

    return round(max(0, min(100, (1 - probability) * 100)))


def calculate_over_probability(total_goals, minute, intensity, target_goals):
    needed = target_goals - total_goals

    if needed <= 0:
        return 100

    remaining_minutes = max(0, 90 - minute)

    pressure_factor = max(
        0.65,
        min(1.60, 0.75 + intensity / 100)
    )

    expected_remaining = (
        remaining_minutes / 90
        * 1.35
        * pressure_factor
    )

    return poisson_tail(expected_remaining, needed)


def calculate_goal_signal(match, stats_data):
    fixture = match.get("fixture", {})
    goals = match.get("goals", {})

    home_goals = goals.get("home") or 0
    away_goals = goals.get("away") or 0
    total_goals = home_goals + away_goals

    minute = fixture.get("status", {}).get("elapsed") or 0

    stats = get_match_stats(stats_data)

    shots = stats["shots"]
    target = stats["target"]
    inside = stats["inside"]
    corners = stats["corners"]

    raw_score = (
        target * 4
        + inside * 1.5
        + shots * 0.8
        + corners * 1.2
    )

    intensity = raw_score / max(minute, 1) * 60

    if intensity >= 35:
        signal = "GÜÇLÜ"
        signal_level = 3
    elif intensity >= 20:
        signal = "ORTA"
        signal_level = 2
    else:
        signal = "DÜŞÜK"
        signal_level = 1

    over25 = calculate_over_probability(
        total_goals, minute, intensity, 3
    )

    over35 = calculate_over_probability(
        total_goals, minute, intensity, 4
    )

    return {
        "home": match.get("teams", {}).get("home", {}).get("name", ""),
        "away": match.get("teams", {}).get("away", {}).get("name", ""),
        "home_goals": home_goals,
        "away_goals": away_goals,
        "total_goals": total_goals,
        "score": f"{home_goals} - {away_goals}",
        "minute": minute,
        "shots": shots,
        "target": target,
        "inside": inside,
        "corners": corners,
        "intensity": intensity,
        "signal": signal,
        "signal_level": signal_level,
        "over25": over25,
        "over35": over35,
        "stats": stats
    }


def over_market_display(total_goals, target_goals, probability):
    needed = target_goals - total_goals

    if needed <= 0:
        return "HEDEF GERÇEKLEŞTİ"

    return f"%{probability}  |  {needed} gol gerekiyor"


def show_over_markets(item):
    total_goals = item["total_goals"]

    # 2.5 ÜST zaten gerçekleşmişse bu satırı hiç gösterme.
    if total_goals < 3:
        st.metric(
            "2.5 ÜST",
            over_market_display(
                total_goals, 3, item["over25"]
            )
        )

    # 3.5 ÜST satırı
    st.metric(
        "3.5 ÜST",
        over_market_display(
            total_goals, 4, item["over35"]
        )
    )


def get_status_text(match):
    status = match.get("fixture", {}).get("status", {})
    elapsed = status.get("elapsed")

    short = status.get("short", "")

    if short == "HT":
        return "DEVRE ARASI"

    if short in ["FT", "AET", "PEN"]:
        return "MAÇ BİTTİ"

    if elapsed is not None:
        return f"{elapsed}'"

    return short or "CANLI"


# =====================================================
# BAŞLIK
# =====================================================

st.markdown(
    '<div class="main-title">⚽ MATCH IQ</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">CANLI MAÇ ANALİZİ • GOL SİNYALLERİ • ÜST GOL TAHMİNLERİ</div>',
    unsafe_allow_html=True
)

if not API_KEY:
    st.error(
        "API anahtarı bulunamadı. Streamlit Secrets bölümüne "
        "API_FOOTBALL_KEY eklemelisin."
    )
    st.stop()

# =====================================================
# CANLI MAÇLAR
# =====================================================

matches = get_live_matches()

if not matches:
    st.warning("Şu anda canlı maç bulunamadı veya API verisi alınamadı.")
    st.stop()

# =====================================================
# SIDEBAR MAÇ SEÇİMİ
# =====================================================

st.sidebar.markdown("## ⚽ CANLI MAÇLAR")

if st.sidebar.button("🔄 Maç listesini yenile", use_container_width=True):
    get_live_matches.clear()
    get_fixture_stats.clear()
    st.rerun()

match_options = {}

for match in matches:
    fixture_id = match.get("fixture", {}).get("id")

    home = match.get("teams", {}).get("home", {}).get("name", "")
    away = match.get("teams", {}).get("away", "").get("name", "")
    goals = match.get("goals", {})

    score = f'{goals.get("home") or 0} - {goals.get("away") or 0}'
    minute = get_status_text(match)

    league = match.get("league", {}).get("name", "")

    label = f"{home} {score} {away} | {minute} | {league}"

    match_options[label] = fixture_id

selected_label = st.sidebar.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(match_options.keys())
)

selected_fixture_id = match_options[selected_label]

# =====================================================
# GOL SİNYALLERİ
# =====================================================

st.markdown('<div class="section-title">🔥 GOL SİNYALLERİ</div>', unsafe_allow_html=True)

@st.fragment(run_every=120)
def show_goal_signals():
    signal_results = []

    with st.spinner("Canlı maçlar analiz ediliyor..."):
        for match in matches[:10]:
            fixture_id = match.get("fixture", {}).get("id")

            if not fixture_id:
                continue

            stats_data = get_fixture_stats(fixture_id)

            if not stats_data or len(stats_data) < 2:
                continue

            item = calculate_goal_signal(match, stats_data)
            signal_results.append(item)

    signal_results.sort(
        key=lambda x: (x["signal_level"], x["intensity"]),
        reverse=True
    )

    if not signal_results:
        st.info("Henüz analiz edilebilecek istatistik bulunamadı.")
        return

    cols = st.columns(2)

    for index, item in enumerate(signal_results):
        with cols[index % 2]:
            if item["signal"] == "GÜÇLÜ":
                signal_color = "#35e6a0"
            elif item["signal"] == "ORTA":
                signal_color = "#ffc857"
            else:
                signal_color = "#ff7373"

            st.markdown(f"""
            <div class="match-card">
                <div style="display:flex;justify-content:space-between;">
                    <span style="font-size:12px;color:#9eabc9;">
                        {item['minute']}' • CANLI
                    </span>
                    <span style="color:{signal_color};font-weight:900;">
                        {item['signal']}
                    </span>
                </div>
                <div style="font-size:17px;font-weight:800;margin-top:10px;">
                    {item['home']} - {item['away']}
                </div>
                <div style="font-size:25px;font-weight:900;color:white;margin-top:5px;">
                    {item['score']}
                </div>
                <div style="font-size:12px;color:#aab6d1;margin-top:8px;">
                    Şut: {item['shots']:.0f} |
                    İsabetli: {item['target']:.0f} |
                    Korner: {item['corners']:.0f}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 2.5 gerçekleşmişse sadece 3.5 gösterilir.
            show_over_markets(item)

            st.divider()


show_goal_signals()

# =====================================================
# SEÇİLEN MAÇ ANALİZİ
# =====================================================

st.markdown("---")
st.markdown(
    '<div class="section-title">📊 SEÇİLEN MAÇIN DETAYLI ANALİZİ</div>',
    unsafe_allow_html=True
)

selected_match = next(
    (
        match for match in matches
        if match.get("fixture", {}).get("id") == selected_fixture_id
    ),
    None
)

if selected_match:

    @st.fragment(run_every=1)
    def selected_match_analysis(match):
        fixture_id = match.get("fixture", {}).get("id")

        stats_data = get_fixture_stats(fixture_id)

        if not stats_data or len(stats_data) < 2:
            st.warning("Bu maçın istatistikleri henüz alınamadı.")
            return

        item = calculate_goal_signal(match, stats_data)

        status = match.get("fixture", {}).get("status", {})
        minute = status.get("elapsed") or 0
        status_short = status.get("short", "")

        # Yerel saniye sayacı: API isteği yapmadan saati ilerletir.
        clock_key = f"clock_{fixture_id}"

        if clock_key not in st.session_state:
            st.session_state[clock_key] = {
                "minute": minute,
                "start": time.time()
            }

        clock_data = st.session_state[clock_key]

        if clock_data["minute"] != minute:
            clock_data["minute"] = minute
            clock_data["start"] = time.time()

        running = status_short in ["1H", "2H", "ET", "LIVE"]

        seconds = int(time.time() - clock_data["start"]) if running else 0

        if running and minute:
            clock_text = f"{minute}:{seconds % 60:02d}"
        else:
            clock_text = get_status_text(match)

        # Skor alanı
        st.markdown(f"""
        <div class="match-card" style="text-align:center;padding:24px;">
            <div style="font-size:13px;color:#9eabc9;">
                {match.get('league', {}).get('name', '')}
            </div>
            <div style="font-size:22px;font-weight:800;margin-top:10px;">
                {item['home']} &nbsp; - &nbsp; {item['away']}
            </div>
            <div style="font-size:42px;font-weight:900;margin-top:8px;">
                {item['score']}
            </div>
            <div style="color:#35e6a0;font-size:16px;font-weight:800;">
                {clock_text}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Temel istatistikler
        st.markdown("### 📈 Maç İstatistikleri")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Toplam Şut", f"{item['shots']:.0f}")
        c2.metric("İsabetli Şut", f"{item['target']:.0f}")
        c3.metric("Korner", f"{item['corners']:.0f}")
        c4.metric("Ceza Sahası Şutu", f"{item['inside']:.0f}")

        # Gol tahminleri
        st.markdown("### 🎯 ÜST GOL TAHMİNLERİ")

        total_goals = item["total_goals"]

        if total_goals >= 3:
            st.info(
                "Bu maçta 2.5 ÜST zaten gerçekleşti. "
                "Bu nedenle 2.5 ÜST gösterilmiyor."
            )

        show_over_markets(item)

        # Baskı ve tehdit
        st.markdown("### 🔥 TAKIM BASKISI")

        home_stats = item["stats"]

        home_pressure = (
            home_stats["home_shots"] * 1.5
            + home_stats["home_target"] * 3
            + home_stats["home_corners"] * 1.2
        )

        away_pressure = (
            home_stats["away_shots"] * 1.5
            + home_stats["away_target"] * 3
            + home_stats["away_corners"] * 1.2
        )

        p1, p2 = st.columns(2)

        with p1:
            st.metric(
                item["home"] + " Baskısı",
                f"{home_pressure:.1f}"
            )

        with p2:
            st.metric(
                item["away"] + " Baskısı",
                f"{away_pressure:.1f}"
            )

        total_pressure = home_pressure + away_pressure

        if total_pressure >= 60:
            threat = "YÜKSEK"
        elif total_pressure >= 30:
            threat = "ORTA"
        else:
            threat = "DÜŞÜK"

        st.markdown("### ⚡ GENEL GOL TEHDİDİ")

        st.metric("Maçın Gol Tehdidi", threat)

        st.progress(
            min(100, int(total_pressure / 100 * 100))
        )

        # İlk yarı / ikinci yarı
        st.markdown("### ⏱️ MAÇ BÖLÜMÜ")

        if minute < 45:
            st.info("İlk yarı devam ediyor.")
        elif minute == 45 or status_short == "HT":
            st.info("Devre arası.")
        elif minute <= 90:
            st.info("İkinci yarı devam ediyor.")
        else:
            st.info("Uzatma veya maç sonu.")

        st.caption(
            "Not: Üst gol yüzdeleri canlı istatistiklerden türetilen yaklaşık "
            "tahminlerdir. Gerçekleşme garantisi veya kalibre edilmiş bahis "
            "olasılığı değildir."
        )

    selected_match_analysis(selected_match)

else:
    st.warning("Seçilen maç bulunamadı.")

st.markdown("---")
st.caption(
    f"MATCH IQ • Son ekran güncellemesi: {datetime.now().strftime('%H:%M:%S')}"
)
