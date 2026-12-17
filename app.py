
import streamlit as st
import requests
import time
import math
from datetime import datetime

# =====================================================
# MATCH IQ
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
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
    padding: 1.3rem 2rem 2rem;
}
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#14243c,#171a32);
}
h1,h2,h3,p,label {
    color: #f4f7ff !important;
}
.brand {
    font-size: 35px;
    font-weight: 950;
    letter-spacing: 2px;
}
.brand span {color:#39d6c4;}
.subtitle {
    color:#8fa8ca;
    font-size:12px;
    letter-spacing:2px;
}
.section-heading {
    font-size:20px;
    font-weight:850;
    margin:20px 0 10px;
    color:#e7efff;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;
    border-radius:16px;
    box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetric"] {padding:5px 3px;}
div[data-testid="stMetricLabel"] {
    color:#a9bfdc !important;
    font-weight:800;
}
div[data-testid="stMetricValue"] {
    color:white !important;
    font-weight:900;
}
div[data-testid="stSelectbox"] > div > div {
    background:#233b5c;
    border-color:#47688f;
    color:white;
}
div[data-testid="stButton"] button {
    border-radius:10px;
    background:#1d456c;
    color:white;
    border:1px solid #4d83b6;
}
.sidebar-info {
    background:#203956;
    border:1px solid #42658b;
    border-radius:12px;
    padding:12px;
    color:#dceaff;
    font-size:13px;
}
.footer-text {
    color:#8da6c5;
    text-align:center;
    font-size:11px;
    padding:16px 4px;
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
# ÖNBELLEK - API KOTASINI KORUMA
# =====================================================

@st.cache_data(ttl=120, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture(fixture_id):
    return api_request("/fixtures", {"id": fixture_id})


@st.cache_data(ttl=180, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# YARDIMCI FONKSİYONLAR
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


def comparison(a, b, home, away, neutral_text):
    total = a + b

    if total <= 0:
        return "Yeterli veri yok"

    if abs(a - b) / total < 0.10:
        return neutral_text

    return f"{home if a > b else away} önde"


def goal_level(value):
    if value < 15:
        return "DÜŞÜK"
    if value < 30:
        return "ORTA"
    return "YÜKSEK"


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


def calculate_over_probabilities(total_goals, minute, intensity):
    remaining = max(0, 90 - minute)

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
# CANLI MAÇ GOL ANALİZİ
# =====================================================

def analyze_live_match(match, stats_response):

    fixture = match.get("fixture", {})
    status = fixture.get("status", {})

    minute = status.get("elapsed")
    status_short = status.get("short", "")

    # Sadece devam eden maçları analiz et.
    if minute is None or minute < 10 or minute >= 90:
        return None

    if status_short not in ("1H", "2H", "ET", "LIVE"):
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

    # Dakikaya göre normalize edilmiş istatistikler.
    scale = 90 / max(minute, 10)

    shots90 = shots * scale
    target90 = target * scale
    inside90 = inside * scale
    corners90 = corners * scale
    big90 = big_chances * scale

    # Hücum üretkenliği.
    base_rate = (
        0.18
        + target90 * 0.105
        + inside90 * 0.032
        + shots90 * 0.010
        + corners90 * 0.018
        + big90 * 0.12
    )

    # Skor eşitse veya geride olan takımın baskısı
    # ayrıca değerlendirilir.
    score_factor = 1.0

    if home_goals != away_goals and minute >= 55:
        score_factor = 1.06

    remaining = max(0, 90 - minute)

    expected_remaining = (
        (remaining / 90)
        * base_rate
        * score_factor
    )

    probability = poisson_at_least_one(
        expected_remaining
    )

    # Maç hareketliliği puanı.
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
        "status": status_short,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "total_goals": total_goals,
        "score": f"{home_goals} - {away_goals}",
        "shots": int(shots),
        "target": int(target),
        "inside": int(inside),
        "corners": int(corners),
        "big_chances": int(big_chances),
        "dangerous_team": dangerous_team,
        "probability": probability,
        "goal_score": goal_score,
        "intensity": intensity,
        "over25": over25,
        "over35": over35,
        "home_pressure": home_pressure,
        "away_pressure": away_pressure,
        "home_threat": home_threat,
        "away_threat": away_threat
    }


# =====================================================
# ÜST MARKETLERİ
# =====================================================

def show_over_markets(total_goals, over25, over35):

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            st.markdown("**🟢 2.5 ÜST**")

            if over25 is None:
                st.success("HEDEF ZATEN GERÇEKLEŞTİ")
            else:
                st.metric(
                    "Kalan gol ihtimali",
                    f"%{over25}"
                )
                st.caption(
                    market_text(total_goals, 2.5, over25)
                )

    with c2:
        with st.container(border=True):
            st.markdown("**🟣 3.5 ÜST**")

            if over35 is None:
                st.success("HEDEF ZATEN GERÇEKLEŞTİ")
            else:
                st.metric(
                    "Kalan gol ihtimali",
                    f"%{over35}"
                )
                st.caption(
                    market_text(total_goals, 3.5, over35)
                )


# =====================================================
# ÜST BAŞLIK
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • GOAL RADAR</div>',
    unsafe_allow_html=True
)

live_matches = get_live_matches()

if not live_matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()


match_map = {
    m.get("fixture", {}).get("id"): m
    for m in live_matches
    if m.get("fixture", {}).get("id") is not None
}

available_ids = list(match_map.keys())

if not available_ids:
    st.warning("Canlı maç listesi boş.")
    st.stop()


# =====================================================
# SIDEBAR
# =====================================================

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = available_ids[0]

if st.session_state.selected_fixture_id not in match_map:
    st.session_state.selected_fixture_id = available_ids[0]


def match_label(fixture_id):
    m = match_map[fixture_id]

    home = m.get("teams", {}).get("home", {}).get("name", "?")
    away = m.get("teams", {}).get("away", {}).get("name", "?")

    score = m.get("goals", {})
    minute = m.get("fixture", {}).get("status", {}).get("elapsed")

    return (
        f"{home} {score.get('home', 0)}-"
        f"{score.get('away', 0)} {away} • {minute or '-'}'"
    )


st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("LIVE FOOTBALL INTELLIGENCE")
st.sidebar.markdown("---")
st.sidebar.markdown("### 🟢 CANLI MAÇLAR")

st.sidebar.markdown(
    f'<div class="sidebar-info">API üzerinden alınan canlı maç: <b>{len(live_matches)}</b></div>',
    unsafe_allow_html=True
)

selected_id = st.sidebar.selectbox(
    "Detaylı analiz için maç seç",
    options=available_ids,
    index=available_ids.index(
        st.session_state.selected_fixture_id
    ),
    format_func=match_label,
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")
st.sidebar.caption(
    "Gol radarı 120 saniyede bir canlı maçları tarar."
)


# =====================================================
# EN YÜKSEK GOL İHTİMALLİ 4 MAÇ
# =====================================================

st.markdown(
    '<div class="section-heading">🔥 EN YÜKSEK GOL İHTİMALLİ 4 CANLI MAÇ</div>',
    unsafe_allow_html=True
)

st.caption(
    "Bütün uygun canlı maçlar analiz edilir. "
    "Gol ihtimali en yüksek 4 maç otomatik sıralanır."
)


@st.fragment(run_every=120)
def goal_radar():

    current_live = get_live_matches()

    if not current_live:
        st.info("Canlı maç bulunamadı.")
        return

    analyzed = []

    # İlk 10 maçla sınırlı değil.
    # API'den gelen tüm canlı maçlar kontrol edilir.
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
            "Henüz yeterli istatistik verisi olan "
            "canlı maç bulunamadı. Bir sonraki taramada tekrar denenecek."
        )
        return

    # En yüksek gol olasılığı ilk sıraya gelir.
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
                "EN İYİ MAÇ",
                len(top_four)
            )

    for row_start in range(0, len(top_four), 2):

        cols = st.columns(2)

        for offset, col in enumerate(cols):

            idx = row_start + offset

            if idx >= len(top_four):
                continue

            item = top_four[idx]

            with col:
                with st.container(border=True):

                    st.markdown(
                        f"**#{idx + 1}  {item['home']} – {item['away']}**"
                    )

                    st.markdown(
                        f"<span style='color:#9db8d8'>{item['minute']}' • CANLI</span>",
                        unsafe_allow_html=True
                    )

                    score_col, prob_col = st.columns(2)

                    with score_col:
                        st.markdown(
                            f"## {item['score']}"
                        )
                        st.caption("Güncel skor")

                    with prob_col:
                        st.metric(
                            "SONRAKİ GOL İHTİMALİ",
                            f"%{item['probability']}"
                        )

                        st.caption(
                            f"Gol puanı: {item['goal_score']}/100"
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

                    if st.button(
                        "Bu maçı detaylı analiz et",
                        key=f"select_{item['fixture_id']}",
                        use_container_width=True
                    ):
                        st.session_state.selected_fixture_id = (
                            item["fixture_id"]
                        )
                        st.rerun()

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} "
        "• Yenileme: 120 saniye"
    )


goal_radar()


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

    fixture_data = get_fixture(fixture_id)

    if not fixture_data:
        st.warning("Seçilen maçın bilgisi alınamadı.")
        return

    match = fixture_data[0]

    fixture = match.get("fixture", {})
    teams = match.get("teams", {})
    goals = match.get("goals", {})
    status = fixture.get("status", {})

    home = teams.get("home", {}).get("name", "Ev Sahibi")
    away = teams.get("away", {}).get("name", "Deplasman")

    hg = int(goals.get("home") or 0)
    ag = int(goals.get("away") or 0)

    total_goals = hg + ag

    elapsed = status.get("elapsed")
    minute = int(elapsed or 0)
    status_short = status.get("short", "")

    # Yerel sayaç. Her saniye API çağrısı yapmaz.
    timer_key = f"timer_{fixture_id}"

    if timer_key not in st.session_state:
        st.session_state[timer_key] = {
            "minute": minute,
            "started": time.time(),
            "status": status_short
        }

    timer = st.session_state[timer_key]

    if (
        timer["minute"] != minute
        or timer["status"] != status_short
    ):
        timer["minute"] = minute
        timer["started"] = time.time()
        timer["status"] = status_short

    if (
        elapsed is not None
        and status_short in ("1H", "2H", "ET", "LIVE")
    ):
        passed = max(
            0,
            int(time.time() - timer["started"])
        )

        clock = (
            f"{minute + passed // 60:02d}:"
            f"{passed % 60:02d}"
        )

    elif elapsed is not None:
        clock = f"{minute:02d}:00"

    else:
        clock = "—"

    stats_response = get_fixture_stats(fixture_id)

    a, b, c = st.columns(3)

    with a:
        with st.container(border=True):
            st.markdown("**EV SAHİBİ**")
            st.subheader(home)

    with b:
        with st.container(border=True):
            st.markdown("**SKOR**")

            st.markdown(
                f"<h1 style='text-align:center'>{hg} - {ag}</h1>",
                unsafe_allow_html=True
            )

            st.markdown(
                f"<h3 style='text-align:center;color:#39d6c4'>⏱ {clock}</h3>",
                unsafe_allow_html=True
            )

    with c:
        with st.container(border=True):
            st.markdown("**DEPLASMAN**")
            st.subheader(away)

    home_stats = get_team_stats(
        stats_response,
        teams.get("home", {}).get("id")
    )

    away_stats = get_team_stats(
        stats_response,
        teams.get("away", {}).get("id")
    )

    if not home_stats or not away_stats:
        st.info(
            "Bu maç için takım istatistikleri henüz gelmedi."
        )
        return

    hp, ht = calculate_team(home_stats)
    ap, at = calculate_team(away_stats)

    st.markdown("#### 📊 Baskı ve gol tehdidi")

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            st.markdown("**BASKI**")
            st.subheader(
                comparison(
                    hp, ap, home, away,
                    "İki takım dengede"
                )
            )

    with c2:
        with st.container(border=True):
            st.markdown("**GOL TEHDİDİ**")
            st.subheader(
                comparison(
                    ht, at, home, away,
                    "Gol tehdidi dengeli"
                )
            )

    st.markdown("#### ⚽ Gol beklentisi")

    first_half = (
        "İLK YARI TAMAMLANDI"
        if minute >= 45 or status_short in ("HT", "2H", "FT")
        else goal_level((ht + at) * max(0, 45 - minute) / 45)
    )

    second_half = (
        "MAÇ TAMAMLANDI"
        if status_short == "FT"
        else goal_level((ht + at) * max(0, 90 - minute) / 90)
    )

    overall = goal_level(ht + at)

    c1, c2, c3 = st.columns(3)

    with c1:
        with st.container(border=True):
            st.metric("İLK YARI", first_half)

    with c2:
        with st.container(border=True):
            st.metric("İKİNCİ YARI", second_half)

    with c3:
        with st.container(border=True):
            st.metric("GENEL MAÇ", overall)

    model = analyze_live_match(
        match,
        stats_response
    )

    if model:
        intensity = model["intensity"]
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

    st.markdown("#### 📈 Gol çizgileri")

    show_over_markets(
        total_goals,
        over25,
        over35
    )

    st.markdown("#### 🎯 Takım bazlı gol tehdidi")

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            st.markdown(f"**🏠 {home}**")
            st.metric(
                "Tehdit seviyesi",
                goal_level(ht)
            )

    with c2:
        with st.container(border=True):
            st.markdown(f"**✈️ {away}**")
            st.metric(
                "Tehdit seviyesi",
                goal_level(at)
            )

    st.caption(
        "Yüzdeler canlı maç istatistiklerinden türetilen yaklaşık "
        "model tahminleridir. Gerçek xG veya garanti değildir."
    )

    st.markdown(
        f"<div class='footer-text'>MATCH IQ • "
        f"Son güncelleme: {datetime.now().strftime('%H:%M:%S')}</div>",
        unsafe_allow_html=True
    )


match_dashboard(
    st.session_state.selected_fixture_id
)
