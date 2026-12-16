
import streamlit as st
import requests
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
# RENKLİ TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(ellipse at 10% 0%, #243f72 0%, transparent 35%),
        radial-gradient(ellipse at 90% 10%, #35265f 0%, transparent 32%),
        linear-gradient(135deg, #101b32, #14243d 55%, #101c32);
    color: #f8fbff;
}

.block-container {
    max-width: 1700px;
    padding: 1.5rem 2rem 2rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3, p, label {
    color: #f8fbff !important;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#172b4b,#19243d);
    border-right: 1px solid #46618b;
}

.hero {
    background: linear-gradient(115deg,#24518a,#343c79 55%,#245b69);
    border: 1px solid #668bc4;
    border-radius: 24px;
    padding: 34px;
    text-align: center;
    box-shadow: 0 15px 45px #0005;
    margin-bottom: 24px;
}

.league {
    color: #c6ddff;
    font-size: 14px;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.teams {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 25px;
    flex-wrap: wrap;
    margin: 22px 0;
}

.team {
    font-size: clamp(18px,2.3vw,30px);
    font-weight: 800;
    max-width: 38%;
    color: white;
}

.score {
    font-size: clamp(40px,5vw,64px);
    font-weight: 900;
    letter-spacing: 4px;
    color: #ffffff;
    text-shadow: 0 4px 20px #8ac5ff66;
}

.live {
    display: inline-block;
    color: #ffffff;
    background: linear-gradient(90deg,#079b70,#18c995);
    border: 1px solid #75f3ca;
    border-radius: 30px;
    padding: 9px 20px;
    font-weight: 800;
    box-shadow: 0 0 20px #16d99a55;
}

.panel {
    background: linear-gradient(145deg,#203b60,#1b2d4c);
    border: 1px solid #496b9a;
    border-radius: 19px;
    padding: 23px;
    min-height: 155px;
    box-shadow: 0 10px 28px #0003;
    margin-bottom: 15px;
    transition: .2s ease;
}

.panel:hover {
    border-color: #85b8ff;
    box-shadow: 0 12px 30px #428bff33;
    transform: translateY(-2px);
}

.panel-title {
    color: #a9caff;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

.panel-value {
    font-size: clamp(18px,2vw,25px);
    font-weight: 850;
    margin-top: 19px;
    color: #ffffff;
}

.panel-sub {
    color: #b3c5df;
    font-size: 12px;
    margin-top: 10px;
}

.section-title {
    font-size: 21px;
    font-weight: 850;
    margin: 28px 0 16px;
    color: #d5e6ff;
}

.brand {
    font-size: 29px;
    font-weight: 950;
    letter-spacing: 1.5px;
    color: white;
}

.brand span {
    background: linear-gradient(90deg,#4ce6b0,#55b8ff,#bd91ff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.sidebar-note {
    background: linear-gradient(120deg,#243e63,#263455);
    border: 1px solid #49658d;
    border-radius: 14px;
    padding: 15px;
    color: #d0e0f7;
    font-size: 13px;
}

.footer {
    color: #a9bfdc;
    font-size: 12px;
    text-align: center;
    padding: 20px;
    border-top: 1px solid #354c6d;
    margin-top: 20px;
}

div[data-testid="stSelectbox"] label {
    color: #c8dcf7 !important;
    font-weight: 700;
}

div[data-testid="stSelectbox"] > div > div {
    background: #263d60;
    border-color: #6384b0;
    color: white;
}

div[data-testid="stSelectbox"] svg {
    color: white;
}

.stAlert {
    border-radius: 14px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# API BAĞLANTISI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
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


# Canlı maç listesi: 3 dakika önbellek
@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


# Seçilen maç: 60 saniye önbellek
@st.cache_data(ttl=60, show_spinner=False)
def get_fixture(fixture_id):
    return api_request("/fixtures", {"id": fixture_id})


# Seçilen maçın istatistikleri: 60 saniye önbellek
@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# =====================================================
# ANALİZ HESAPLAMALARI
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

    minute = (
        f"{elapsed}'"
        if elapsed is not None
        else match["fixture"]["status"]["short"]
    )

    return (
        f"{teams['home']['name']}  {hg}-{ag}  "
        f"{teams['away']['name']}  |  {minute}"
    )


# =====================================================
# SOL MENÜ
# =====================================================

st.sidebar.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.sidebar.caption("LIVE FOOTBALL ANALYSIS")
st.sidebar.markdown("---")

live_matches = get_live_matches()

if not live_matches:
    st.title("⚽ MATCH IQ")
    st.warning("Şu anda canlı maç bulunamadı veya API verisi alınamadı.")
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


st.sidebar.markdown("### 🟢 CANLI MAÇLAR")

st.sidebar.markdown(
    f"""
    <div class="sidebar-note">
        Şu anda <b>{len(live_matches)}</b> canlı maç bulunuyor.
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
    format_func=lambda x: match_label(match_map[x]),
    key="match_selector"
)

st.session_state.selected_fixture_id = selected_id

st.sidebar.markdown("---")

st.sidebar.markdown(
    """
    <div class="sidebar-note">
        ⚡ Seçtiğin maç otomatik analiz edilir.
        Başka bir maç seçmediğin sürece seçimin korunur.
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.caption("CANLI MAÇ TAKİBİ  /  GOL TEHDİDİ  /  MAÇ ANALİZİ")


# =====================================================
# MAÇ ANALİZ PANELİ
# =====================================================

@st.fragment(run_every=60)
def match_dashboard(fixture_id):

    match_data = get_fixture(fixture_id)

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

    minute_text = (
        f"{elapsed}'"
        if elapsed is not None
        else fixture["status"]["short"]
    )

    stats = get_fixture_stats(fixture_id)

    # MAÇ KARTI

    st.markdown(f"""
    <div class="hero">
        <div class="league">{match['league']['name']}</div>

        <div class="teams">
            <div class="team">{home}</div>
            <div class="score">{hg} - {ag}</div>
            <div class="team">{away}</div>
        </div>

        <div class="live">
            ● {minute_text} &nbsp; CANLI
        </div>
    </div>
    """, unsafe_allow_html=True)

    if len(stats) < 2:
        st.info("Bu maç için henüz yeterli analiz verisi alınamadı.")
        return

    # Takım sıralamasını ev sahibi/deplasman ID'leriyle eşleştir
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

    # CANLI ANALİZ

    st.markdown(
        '<div class="section-title">✦ Maçın canlı analizi</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">🔥 BASKI ANALİZİ</div>
            <div class="panel-value">
                {comparison(hp, ap, home, away, "Baskı")}
            </div>
            <div class="panel-sub">
                Takımların mevcut oyun baskısı karşılaştırması
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">⚡ GOL TEHDİDİ</div>
            <div class="panel-value">
                {threat_comparison(ht, at, home, away)}
            </div>
            <div class="panel-sub">
                Mevcut hücum istatistiklerinden hesaplanır
            </div>
        </div>
        """, unsafe_allow_html=True)

    # GOL BEKLENTİSİ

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
            <div class="panel-sub">
                İlk yarı gol tehdidi değerlendirmesi
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">İKİNCİ YARI</div>
            <div class="panel-value">{second}</div>
            <div class="panel-sub">
                Maçın kalan süresi için değerlendirme
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">GENEL MAÇ</div>
            <div class="panel-value">{total}</div>
            <div class="panel-sub">
                Toplam gol tehdidi seviyesi
            </div>
        </div>
        """, unsafe_allow_html=True)

    # TAKIM BAZLI TEHDİT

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
            <div class="panel-sub">
                Ev sahibi gol tehdidi
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c5:
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">{away.upper()}</div>
            <div class="panel-value">{goal_level(at)}</div>
            <div class="panel-sub">
                Deplasman gol tehdidi
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ALT BİLGİ

    st.markdown(
        f"""
        <div class="footer">
            SON GÜNCELLEME: {datetime.now().strftime("%H:%M:%S")}
            &nbsp; | &nbsp; OTOMATİK YENİLEME: 60 SANİYE
            <br>
            Gol seviyeleri istatistik temelli yaklaşık değerlendirmelerdir.
            Gerçek xG veya kesin gol olasılığı değildir.
        </div>
        """,
        unsafe_allow_html=True
    )


match_dashboard(st.session_state.selected_fixture_id)
