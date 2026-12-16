
import streamlit as st
import requests
from datetime import datetime

st.set_page_config(
    page_title="MATCH IQ | Live Analysis",
    page_icon="⚽",
    layout="wide"
)

# -----------------------------
# TASARIM
# -----------------------------
st.markdown("""
<style>
.stApp {
    background: radial-gradient(ellipse at 50% -20%, #17344b 0%, transparent 55%), #080e18;
    color: #f1f5f9;
}
.block-container {
    max-width: 1600px;
    padding: 1.5rem 2rem 2rem;
}
header[data-testid="stHeader"] {background: transparent;}
h1,h2,h3,p,label {color: #f1f5f9 !important;}
section[data-testid="stSidebar"] {
    background: #0e1826;
    border-right: 1px solid #24364b;
}
.hero {
    background: linear-gradient(120deg, #142b43, #102033 60%, #142c35);
    border: 1px solid #29445c;
    border-radius: 20px;
    padding: 28px;
    text-align: center;
    box-shadow: 0 12px 35px #0005;
    margin-bottom: 22px;
}
.league {
    color: #91a8bd;
    font-size: 13px;
    letter-spacing: 2px;
    text-transform: uppercase;
}
.teams {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 25px;
    flex-wrap: wrap;
    margin: 20px 0;
}
.team {
    font-size: clamp(18px, 2.3vw, 28px);
    font-weight: 750;
    max-width: 38%;
}
.score {
    font-size: clamp(38px, 5vw, 58px);
    font-weight: 850;
    letter-spacing: 3px;
    color: #ffffff;
}
.live {
    display: inline-block;
    color: #5cf2a5;
    background: #123b31;
    border: 1px solid #1d7654;
    border-radius: 30px;
    padding: 7px 17px;
    font-weight: 700;
    font-size: 14px;
}
.panel {
    background: linear-gradient(145deg, #142235, #101a29);
    border: 1px solid #263c53;
    border-radius: 16px;
    padding: 21px;
    min-height: 145px;
    box-shadow: 0 8px 25px #0003;
    margin-bottom: 14px;
}
.panel-title {
    color: #91a8bd;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}
.panel-value {
    font-size: clamp(18px, 2vw, 23px);
    font-weight: 750;
    margin-top: 18px;
    color: #f8fafc;
}
.panel-sub {
    color: #8fa3b8;
    font-size: 12px;
    margin-top: 9px;
}
.section-title {
    font-size: 19px;
    font-weight: 750;
    margin: 25px 0 14px;
}
.brand {
    font-size: 24px;
    font-weight: 900;
    letter-spacing: 1px;
    color: white;
}
.brand span {color: #42e69a;}
.sidebar-note {
    background: #142235;
    border: 1px solid #263c53;
    border-radius: 12px;
    padding: 14px;
    color: #9eb1c5;
    font-size: 12px;
}
.footer {
    color: #71869b;
    font-size: 12px;
    text-align: center;
    padding: 18px;
}
div[data-testid="stSelectbox"] label {
    color: #a9bdd1 !important;
}
div[data-testid="stSelectbox"] > div > div {
    background: #17263a;
    border-color: #344c65;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# API BAĞLANTISI
# -----------------------------
try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


@st.cache_data(ttl=120, show_spinner=False)
def api_cached(endpoint, params_tuple):
    """Aynı API isteğini 120 saniye boyunca önbellekten döndürür."""
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=dict(params_tuple),
            timeout=20
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", [])

    except requests.exceptions.RequestException:
        return []


def api_request(endpoint, params=None):
    params = params or {}
    return api_cached(endpoint, tuple(sorted(params.items())))


# -----------------------------
# CANLI MAÇ LİSTESİ
# -----------------------------
@st.cache_data(ttl=300, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


# -----------------------------
# ANALİZ HESAPLAMALARI
# -----------------------------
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


def comparison(a, b, home, away, title):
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


def match_label(match):
    teams = match["teams"]
    goals = match["goals"]
    elapsed = match["fixture"]["status"].get("elapsed")

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0
    minute = f"{elapsed}'" if elapsed is not None else match["fixture"]["status"]["short"]

    return (
        f"{teams['home']['name']}  {hg}-{ag}  "
        f"{teams['away']['name']}  |  {minute}"
    )


# -----------------------------
# SOL MENÜ - MAÇ SEÇİMİ
# -----------------------------
st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)
st.sidebar.caption("LIVE FOOTBALL ANALYSIS")
st.sidebar.markdown("---")

live_matches = get_live_matches()

if not live_matches:
    st.title("⚽ MATCH IQ")
    st.warning("Şu anda canlı maç bulunamadı veya canlı maç listesi alınamadı.")
    st.stop()

match_map = {
    match["fixture"]["id"]: match
    for match in live_matches
}

available_ids = list(match_map.keys())

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = available_ids[0]

# Seçilen maç canlı listesinden çıkmışsa seçimi sıfırlama.
# Seçili maçın ID'sini seçeneklerde tut.
selected_id = st.session_state.selected_fixture_id

if selected_id not in match_map:
    match_map[selected_id] = {
        "fixture": {
            "id": selected_id,
            "status": {"elapsed": None, "short": "Seçili maç"}
        },
        "teams": {
            "home": {"name": "Seçili maç"},
            "away": {"name": ""}
        },
        "goals": {"home": 0, "away": 0}
    }
    available_ids.append(selected_id)

st.sidebar.markdown("### 🟢 CANLI MAÇLAR")
st.sidebar.markdown(
    f'<div class="sidebar-note">Şu anda {len(live_matches)} canlı maç bulunuyor.</div>',
    unsafe_allow_html=True
)

selected_id = st.sidebar.selectbox(
    "Analiz edilecek maçı seç",
    options=available_ids,
    index=available_ids.index(st.session_state.selected_fixture_id),
    format_func=lambda x: match_label(match_map[x]),
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")
st.sidebar.markdown(
    '<div class="sidebar-note">⚡ Maç listesi 5 dakikada, seçilen maç analizi 2 dakikada yenilenir.</div>',
    unsafe_allow_html=True
)

# -----------------------------
# ANA ANALİZ EKRANI
# -----------------------------
st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)
st.caption("CANLI MAÇ TAKİBİ  /  GOL TEHDİDİ  /  MAÇ ANALİZİ")


@st.fragment(run_every=120)
def match_dashboard(fixture_id):

    match_data = api_request("/fixtures", {"id": fixture_id})

    if not match_data:
        st.warning("Seçilen maçın güncel bilgisi alınamadı.")
        return

    match = match_data[0]
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0

    elapsed = fixture["status"].get("elapsed")
    minute = elapsed if elapsed is not None else 0
    minute_text = f"{elapsed}'" if elapsed is not None else fixture["status"]["short"]

    stats = api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )

    st.markdown(f"""
    <div class="hero">
        <div class="league">{match['league']['name']}</div>
        <div class="teams">
            <div class="team">{home}</div>
            <div class="score">{hg} - {ag}</div>
            <div class="team">{away}</div>
        </div>
        <div class="live">● {minute_text} &nbsp; CANLI</div>
    </div>
    """, unsafe_allow_html=True)

    if len(stats) < 2:
        st.info("Bu maç için henüz analiz verisi alınamadı.")
        return

    hp, ht = calculate_team(stats[0]["statistics"])
    ap, at = calculate_team(stats[1]["statistics"])

    st.markdown(
        '<div class="section-title">✦ Maçın canlı analizi</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">🔥 BASKI ANALİZİ</div>
            <div class="panel-value">{comparison(hp, ap, home, away, "Baskı")}</div>
            <div class="panel-sub">Takımların mevcut oyun baskısı karşılaştırması</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">⚡ GOL TEHDİDİ</div>
            <div class="panel-value">{threat_comparison(ht, at, home, away)}</div>
            <div class="panel-sub">Mevcut hücum istatistiklerinden hesaplanır</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-title">⚽ Gol beklentisi</div>',
        unsafe_allow_html=True
    )

    first = first_half_level(ht, at, minute, hg + ag)
    second = second_half_level(ht, at, minute)
    total = goal_level(ht + at)

    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">İLK YARI</div>
            <div class="panel-value">{first}</div>
            <div class="panel-sub">İlk yarı gol tehdidi değerlendirmesi</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">İKİNCİ YARI</div>
            <div class="panel-value">{second}</div>
            <div class="panel-sub">Maçın kalan süresi için değerlendirme</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">GENEL MAÇ</div>
            <div class="panel-value">{total}</div>
            <div class="panel-sub">Toplam gol tehdidi seviyesi</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-title">🎯 Takım bazlı gol tehdidi</div>',
        unsafe_allow_html=True
    )

    c4, c5 = st.columns(2, gap="medium")

    with c4:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">{home.upper()}</div>
            <div class="panel-value">{goal_level(ht)}</div>
            <div class="panel-sub">Ev sahibi gol tehdidi</div>
        </div>
        """, unsafe_allow_html=True)

    with c5:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">{away.upper()}</div>
            <div class="panel-value">{goal_level(at)}</div>
            <div class="panel-sub">Deplasman gol tehdidi</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        f'<div class="footer">SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")} &nbsp; | &nbsp; OTOMATİK YENİLEME: 120 SANİYE<br>Gol seviyeleri istatistik temelli yaklaşık değerlendirmelerdir; gerçek xG veya kesin gol olasılığı değildir.</div>',
        unsafe_allow_html=True
    )


match_dashboard(st.session_state.selected_fixture_id)
