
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

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: #ffffff;
}

.block-container {
    max-width: 1800px;
    padding: 2rem 2.5rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#14243c,#171a32);
    border-right: 1px solid #334b70;
}

h1,h2,h3,p,label {
    color: #f4f7ff !important;
}

.brand {
    font-size: 36px;
    font-weight: 950;
    letter-spacing: 2px;
}

.brand span {
    color: #39d6c4;
}

.subtitle {
    color: #8fa8ca;
    font-size: 13px;
    letter-spacing: 2px;
}

.section-heading {
    font-size: 21px;
    font-weight: 850;
    margin: 25px 0 12px;
    color: #e7efff;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(145deg,#1a2b45,#17243b);
    border: 1px solid #344d70;
    border-radius: 18px;
    box-shadow: 0 8px 25px #0003;
}

div[data-testid="stMetric"] {
    padding: 8px 4px;
}

div[data-testid="stMetricLabel"] {
    color: #a9bfdc !important;
    font-weight: 800;
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-weight: 900;
}

div[data-testid="stSelectbox"] > div > div {
    background: #233b5c;
    border-color: #47688f;
    color: white;
}

div[data-testid="stSelectbox"] label {
    color: #c8dcf7 !important;
}

div[data-testid="stAlert"] {
    border-radius: 14px;
}

div[data-testid="stButton"] button {
    border-radius: 10px;
    background: #1d456c;
    color: white;
    border: 1px solid #4d83b6;
}

.sidebar-info {
    background: #203956;
    border: 1px solid #42658b;
    border-radius: 12px;
    padding: 14px;
    color: #dceaff;
    font-size: 13px;
}

.footer-text {
    color: #8da6c5;
    text-align: center;
    font-size: 12px;
    padding: 20px 5px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API BAĞLANTISI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error(
        "API anahtarı bulunamadı. "
        "Streamlit Secrets ayarını kontrol et."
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
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except requests.exceptions.RequestException:
        return []


# =====================================================
# ÖNBELLEK
# =====================================================

@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture(fixture_id):
    return api_request("/fixtures", {"id": fixture_id})


@st.cache_data(ttl=120, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# İSTATİSTİK FONKSİYONLARI
# =====================================================

def get_stat(stats, name):
    for item in stats:
        if item.get("type") == name:
            return item.get("value")
    return None


def number(value):
    if value is None:
        return 0

    if isinstance(value, str):
        value = value.replace("%", "")

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0


def calculate_team(stats):
    shots = number(get_stat(stats, "Total Shots"))
    target = number(get_stat(stats, "Shots on Goal"))
    corners = number(get_stat(stats, "Corner Kicks"))
    possession = number(get_stat(stats, "Ball Possession"))
    inside = number(get_stat(stats, "Shots insidebox"))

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


def comparison(a, b, home, away):
    total = a + b

    if total == 0:
        return "Yeterli veri yok"

    if abs(a - b) / total < 0.10:
        return "İki takım dengede"

    return f"{home if a > b else away} daha baskılı"


def threat_comparison(a, b, home, away):
    total = a + b

    if total == 0:
        return "Henüz yeterli veri yok"

    if abs(a - b) / total < 0.10:
        return "Gol tehdidi dengeli"

    return f"{home if a > b else away} daha tehlikeli"


def goal_level(value):
    if value < 15:
        return "DÜŞÜK"
    elif value < 30:
        return "ORTA"
    return "YÜKSEK"


def first_half_level(ht, at, minute, goals):
    if minute >= 45:
        return "İLK YARI TAMAMLANDI"

    remaining = max(0, 45 - minute)
    value = (ht + at) * remaining / 45

    if goals > 0:
        value += 5

    return goal_level(value)


def second_half_level(ht, at, minute):
    if minute >= 90:
        return "MAÇ TAMAMLANDI"

    remaining = max(0, 90 - minute)
    value = (ht + at) * remaining / 90

    return goal_level(value)


# =====================================================
# 2.5 ÜST / 3.5 ÜST HESAPLAMA
# =====================================================

def poisson_tail(expected_goals, needed_goals):
    """
    Kalan sürede gereken gol sayısına ulaşma
    ihtimalini Poisson dağılımıyla yaklaşık hesaplar.
    """

    if needed_goals <= 0:
        return 100.0

    if expected_goals <= 0:
        return 0.0

    probability_below = 0.0

    for k in range(needed_goals):
        probability_below += (
            math.exp(-expected_goals)
            * (expected_goals ** k)
            / math.factorial(k)
        )

    probability = (1 - probability_below) * 100

    return round(max(0, min(100, probability)), 1)


def calculate_over_probabilities(total_goals, minute, intensity):
    """
    Sadece henüz gerçekleşmemiş bahis çizgileri için
    kalan sürenin yaklaşık gol tahminini hesaplar.
    """

    remaining_minutes = max(0, 90 - minute)

    pressure_factor = max(
        0.65,
        min(1.60, 0.75 + intensity / 100)
    )

    expected_remaining = (
        (remaining_minutes / 90)
        * 1.35
        * pressure_factor
    )

    # 2.5 üst için toplam en az 3 gol gerekir.
    # 3.5 üst için toplam en az 4 gol gerekir.

    needed_25 = max(0, 3 - total_goals)
    needed_35 = max(0, 4 - total_goals)

    over25 = (
        None
        if needed_25 == 0
        else poisson_tail(expected_remaining, needed_25)
    )

    over35 = (
        None
        if needed_35 == 0
        else poisson_tail(expected_remaining, needed_35)
    )

    return over25, over35


def market_status(total_goals, line, probability):
    """
    Gerçekleşmiş marketlerde yüzde göstermez.
    """

    required_total = int(line + 0.5)

    if total_goals >= required_total:
        return "TAMAMLANDI", "success"

    needed = required_total - total_goals

    if probability is None:
        return f"{needed} GOL GEREKİYOR", "warning"

    if probability >= 65:
        level = "GÜÇLÜ"
    elif probability >= 40:
        level = "ORTA"
    else:
        level = "ZAYIF"

    return f"%{probability} • {level}", "normal"


def probability_level(probability):
    if probability is None:
        return "TAMAMLANDI"

    if probability >= 65:
        return "GÜÇLÜ"
    elif probability >= 40:
        return "ORTA"

    return "ZAYIF"


# =====================================================
# GOL SİNYALİ HESAPLAMA
# =====================================================

def calculate_goal_signal(match, stats):

    if len(stats) < 2:
        return None

    fixture = match.get("fixture", {})
    status = fixture.get("status", {})
    minute = status.get("elapsed")

    if minute is None or minute < 15:
        return None

    if status.get("short") not in ["1H", "2H", "ET", "LIVE"]:
        return None

    teams = match.get("teams", {})
    goals = match.get("goals", {})

    home = teams.get("home", {}).get("name", "Ev Sahibi")
    away = teams.get("away", {}).get("name", "Deplasman")

    hg = goals.get("home") or 0
    ag = goals.get("away") or 0

    total_goals = hg + ag

    stats_map = {
        item.get("team", {}).get("id"): item.get("statistics", [])
        for item in stats
    }

    home_stats = stats_map.get(
        teams.get("home", {}).get("id"), []
    )

    away_stats = stats_map.get(
        teams.get("away", {}).get("id"), []
    )

    if not home_stats or not away_stats:
        return None

    total_shots = (
        number(get_stat(home_stats, "Total Shots"))
        + number(get_stat(away_stats, "Total Shots"))
    )

    target = (
        number(get_stat(home_stats, "Shots on Goal"))
        + number(get_stat(away_stats, "Shots on Goal"))
    )

    corners = (
        number(get_stat(home_stats, "Corner Kicks"))
        + number(get_stat(away_stats, "Corner Kicks"))
    )

    inside = (
        number(get_stat(home_stats, "Shots insidebox"))
        + number(get_stat(away_stats, "Shots insidebox"))
    )

    raw_score = (
        target * 4
        + inside * 1.5
        + total_shots * 0.8
        + corners * 1.2
    )

    intensity = (raw_score / max(minute, 1)) * 60

    if minute < 25 and target < 2:
        intensity = min(intensity, 19)

    if intensity >= 35:
        signal = "GÜÇLÜ SİNYAL"
        level = "strong"
        description = "Hücum yoğunluğu yüksek"

    elif intensity >= 20:
        signal = "ORTA SİNYAL"
        level = "medium"
        description = "Gol tehdidi mevcut"

    else:
        signal = "DÜŞÜK SİNYAL"
        level = "low"
        description = "Gol sinyali zayıf"

    over25, over35 = calculate_over_probabilities(
        total_goals,
        minute,
        intensity
    )

    return {
        "home": home,
        "away": away,
        "home_goals": hg,
        "away_goals": ag,
        "total_goals": total_goals,
        "score": f"{hg} - {ag}",
        "minute": minute,
        "signal": signal,
        "level": level,
        "description": description,
        "intensity": round(intensity, 1),
        "shots": int(total_shots),
        "target": int(target),
        "corners": int(corners),
        "inside": int(inside),
        "over25": over25,
        "over35": over35
    }


# =====================================================
# ÜST MARKET KARTLARI
# =====================================================

def show_over_markets(total_goals, over25, over35):

    col1, col2 = st.columns(2)

    status25, _ = market_status(
        total_goals, 2.5, over25
    )

    status35, _ = market_status(
        total_goals, 3.5, over35
    )

    with col1:
        with st.container(border=True):
            st.markdown("### 🟢 2.5 ÜST")

            if over25 is None:
                st.success("HEDEF ZATEN GERÇEKLEŞTİ")
                st.caption("Toplam gol sayısı en az 3.")
            else:
                st.metric(
                    "TAHMİNİ KALAN GOL İHTİMALİ",
                    f"%{over25}",
                    probability_level(over25)
                )

                st.caption(status25)

    with col2:
        with st.container(border=True):
            st.markdown("### 🟣 3.5 ÜST")

            if over35 is None:
                st.success("HEDEF ZATEN GERÇEKLEŞTİ")
                st.caption("Toplam gol sayısı en az 4.")
            else:
                st.metric(
                    "TAHMİNİ KALAN GOL İHTİMALİ",
                    f"%{over35}",
                    probability_level(over35)
                )

                st.caption(status35)


# =====================================================
# SOL MENÜ
# =====================================================

st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("LIVE FOOTBALL INTELLIGENCE")
st.sidebar.markdown("---")

live_matches = get_live_matches()

if not live_matches:
    st.title("⚽ MATCH IQ")
    st.warning(
        "Şu anda canlı maç bulunamadı veya API verisi alınamadı."
    )
    st.stop()

match_map = {
    match["fixture"]["id"]: match
    for match in live_matches
}

available_ids = list(match_map.keys())

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = available_ids[0]

if st.session_state.selected_fixture_id not in match_map:
    st.session_state.selected_fixture_id = available_ids[0]


def match_label(match_id):
    match = match_map[match_id]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    return f"{home} - {away}"


st.sidebar.markdown("### 🟢 CANLI MAÇLAR")

st.sidebar.markdown(
    f"""
    <div class="sidebar-info">
        🟢 Şu anda <b>{len(live_matches)}</b> canlı maç listeleniyor.
    </div>
    """,
    unsafe_allow_html=True
)

selected_id = st.sidebar.selectbox(
    "Analiz edilecek maçı seç",
    options=available_ids,
    index=available_ids.index(
        st.session_state.selected_fixture_id
    ),
    format_func=match_label,
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")

st.sidebar.info(
    "Seçtiğin maç otomatik analiz edilir. Maç seçimin korunur."
)


# =====================================================
# ANA EKRAN BAŞLIĞI
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • FOOTBALL ANALYTICS</div>',
    unsafe_allow_html=True
)


# =====================================================
# GOL SİNYALLERİ PANELİ
# =====================================================

st.markdown(
    '<div class="section-heading">🔥 GOL SİNYALLERİ</div>',
    unsafe_allow_html=True
)


@st.fragment(run_every=120)
def goal_signals_panel():

    matches = get_live_matches()

    if not matches:
        st.info("Canlı maç bulunamadı.")
        return

    matches_to_scan = matches[:10]
    signals = []

    progress = st.progress(0)
    status_text = st.empty()

    total = len(matches_to_scan)

    for index, match in enumerate(matches_to_scan):

        fixture_id = match.get("fixture", {}).get("id")

        if fixture_id:
            stats = get_fixture_stats(fixture_id)

            signal_data = calculate_goal_signal(
                match,
                stats
            )

            if signal_data:
                signals.append(signal_data)

        progress.progress((index + 1) / total)

        status_text.caption(
            f"Canlı maçlar taranıyor: {index + 1}/{total}"
        )

    progress.empty()
    status_text.empty()

    if not signals:
        st.info(
            "Şu anda yeterli istatistik verisi bulunan "
            "bir gol sinyali yok."
        )
        return

    order = {
        "strong": 3,
        "medium": 2,
        "low": 1
    }

    signals.sort(
        key=lambda x: (
            order[x["level"]],
            x["intensity"]
        ),
        reverse=True
    )

    strong_count = sum(
        1 for x in signals
        if x["level"] == "strong"
    )

    medium_count = sum(
        1 for x in signals
        if x["level"] == "medium"
    )

    a, b, c = st.columns(3)

    with a:
        with st.container(border=True):
            st.metric("TARANAN MAÇ", len(matches_to_scan))

    with b:
        with st.container(border=True):
            st.metric("GÜÇLÜ SİNYAL", strong_count)

    with c:
        with st.container(border=True):
            st.metric("ORTA SİNYAL", medium_count)

    st.caption(
        "Yüzdeler istatistiklerden üretilen yaklaşık model "
        "tahminleridir; kesin gol olasılığı değildir."
    )

    for item in signals:

        if item["level"] == "strong":
            color = "🟢"
        elif item["level"] == "medium":
            color = "🟡"
        else:
            color = "🔴"

        with st.container(border=True):

            left, right = st.columns([3, 1])

            with left:
                st.markdown(
                    f"### {item['home']} - {item['away']}"
                )

                st.markdown(
                    f"**{item['minute']}. dakika** | "
                    f"**Skor: {item['score']}**"
                )

                st.caption(item["description"])

            with right:
                st.markdown(
                    f"### {color} {item['signal']}"
                )

                st.metric(
                    "SİNYAL PUANI",
                    item["intensity"]
                )

            st.markdown("#### ⚽ 2.5 ÜST / 3.5 ÜST")

            show_over_markets(
                item["total_goals"],
                item["over25"],
                item["over35"]
            )

            st.caption(
                f"Toplam şut: {item['shots']} | "
                f"İsabetli şut: {item['target']} | "
                f"Korner: {item['corners']} | "
                f"Ceza sahası içi şut: {item['inside']}"
            )

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} "
        "| Otomatik tarama: 120 saniye"
    )


goal_signals_panel()


# =====================================================
# SEÇİLEN MAÇIN DETAYLI ANALİZİ
# =====================================================

st.markdown("---")

st.markdown(
    '<div class="section-heading">🎯 SEÇİLEN MAÇIN DETAYLI ANALİZİ</div>',
    unsafe_allow_html=True
)


@st.fragment(run_every=1)
def match_dashboard(fixture_id):

    match_data = get_fixture(fixture_id)

    if not match_data:
        st.warning("Maç bilgisi alınamadı.")
        return

    match = match_data[0]

    teams = match["teams"]
    goals = match["goals"]
    status = match["fixture"]["status"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0

    total_goals = hg + ag

    elapsed = status.get("elapsed")
    minute = elapsed if elapsed is not None else 0

    status_short = status.get("short", "")

    # -------------------------------------------------
    # SANİYELİ SAYAÇ
    # -------------------------------------------------

    timer_key = f"timer_{fixture_id}"

    if timer_key not in st.session_state:
        st.session_state[timer_key] = {
            "api_minute": minute,
            "start_time": time.time()
        }

    timer = st.session_state[timer_key]

    if timer["api_minute"] != minute:
        timer["api_minute"] = minute
        timer["start_time"] = time.time()

    running_statuses = ["1H", "2H", "ET", "LIVE"]

    if elapsed is not None and status_short in running_statuses:

        seconds_passed = max(
            0,
            int(time.time() - timer["start_time"])
        )

        display_minute = minute + seconds_passed // 60
        display_second = seconds_passed % 60

        clock_text = (
            f"{display_minute:02d}:{display_second:02d}"
        )

    elif elapsed is not None:
        clock_text = f"{minute:02d}:00"

    else:
        clock_text = "—"

    stats = get_fixture_stats(fixture_id)

    # -------------------------------------------------
    # SKOR
    # -------------------------------------------------

    score_col1, score_col2, score_col3 = st.columns([1, 1, 1])

    with score_col1:
        with st.container(border=True):
            st.metric("EV SAHİBİ", home)

    with score_col2:
        with st.container(border=True):
            st.metric("SKOR", f"{hg} - {ag}")
            st.markdown(f"### ⏱️ {clock_text}")

    with score_col3:
        with st.container(border=True):
            st.metric("DEPLASMAN", away)

    if elapsed is None:
        st.caption("Maç durumu: " + str(status_short))

    # -------------------------------------------------
    # İSTATİSTİKLER
    # -------------------------------------------------

    if len(stats) < 2:
        st.info(
            "Bu maç için henüz yeterli analiz verisi bulunmuyor."
        )
        return

    home_id = teams["home"]["id"]
    away_id = teams["away"]["id"]

    stats_map = {
        item.get("team", {}).get("id"): item.get("statistics", [])
        for item in stats
    }

    home_stats = stats_map.get(home_id, [])
    away_stats = stats_map.get(away_id, [])

    if not home_stats or not away_stats:
        st.info("Takım istatistikleri henüz hazır değil.")
        return

    hp, ht = calculate_team(home_stats)
    ap, at = calculate_team(away_stats)

    # -------------------------------------------------
    # BASKI VE TEHDİT
    # -------------------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("### 🟦 BASKI ANALİZİ")
            st.subheader(
                comparison(hp, ap, home, away)
            )
            st.caption(
                "Takımların oyun baskısı karşılaştırması"
            )

    with col2:
        with st.container(border=True):
            st.markdown("### 🟪 GOL TEHDİDİ")
            st.subheader(
                threat_comparison(ht, at, home, away)
            )
            st.caption(
                "Hücum istatistiklerinden hesaplanan tehdit"
            )

    # -------------------------------------------------
    # GOL BEKLENTİSİ
    # -------------------------------------------------

    st.markdown(
        '<div class="section-heading">⚽ GOL BEKLENTİSİ</div>',
        unsafe_allow_html=True
    )

    first = first_half_level(
        ht, at, minute, total_goals
    )

    second = second_half_level(
        ht, at, minute
    )

    total = goal_level(ht + at)

    c1, c2, c3 = st.columns(3)

    with c1:
        with st.container(border=True):
            st.markdown("### 🟠 İLK YARI")
            st.metric("GOL TEHDİDİ", first)

    with c2:
        with st.container(border=True):
            st.markdown("### 🟢 İKİNCİ YARI")
            st.metric("GOL TEHDİDİ", second)

    with c3:
        with st.container(border=True):
            st.markdown("### 🟡 GENEL MAÇ")
            st.metric("GENEL SEVİYE", total)

    # -------------------------------------------------
    # 2.5 ÜST / 3.5 ÜST
    # -------------------------------------------------

    signal_data = calculate_goal_signal(match, stats)

    if signal_data:
        intensity = signal_data["intensity"]
    else:
        intensity = min(
            50,
            ((ht + at) / max(minute, 1)) * 60
        )

    over25, over35 = calculate_over_probabilities(
        total_goals,
        minute,
        intensity
    )

    st.markdown(
        '<div class="section-heading">📈 2.5 ÜST / 3.5 ÜST ANALİZİ</div>',
        unsafe_allow_html=True
    )

    show_over_markets(
        total_goals,
        over25,
        over35
    )

    st.caption(
        "Mevcut skor bahis çizgisini geçmişse ilgili market "
        "tamamlanmış olarak gösterilir. Diğer yüzdeler yaklaşık "
        "model tahminidir; gerçek bahis olasılığı değildir."
    )

    # -------------------------------------------------
    # TAKIM BAZLI TEHDİT
    # -------------------------------------------------

    st.markdown(
        '<div class="section-heading">🎯 TAKIM BAZLI GOL TEHDİDİ</div>',
        unsafe_allow_html=True
    )

    c4, c5 = st.columns(2)

    with c4:
        with st.container(border=True):
            st.markdown("### 🏠 EV SAHİBİ")
            st.subheader(home)
            st.metric("GOL TEHDİDİ", goal_level(ht))

    with c5:
        with st.container(border=True):
            st.markdown("### ✈️ DEPLASMAN")
            st.subheader(away)
            st.metric("GOL TEHDİDİ", goal_level(at))

    # -------------------------------------------------
    # ALT BİLGİ
    # -------------------------------------------------

    st.markdown("---")

    st.markdown(
        f"""
        <div class="footer-text">
            MATCH IQ • SON GÜNCELLEME:
            {datetime.now().strftime("%H:%M:%S")}
            <br><br>
            Maç verileri önbellekten alınır.
            Sayaç yerel olarak ilerler.
            <br>
            Analiz seviyeleri istatistik temelli yaklaşık
            değerlendirmelerdir. Gerçek xG veya kesin gol
            olasılığı değildir.
        </div>
        """,
        unsafe_allow_html=True
    )


match_dashboard(st.session_state.selected_fixture_id)
