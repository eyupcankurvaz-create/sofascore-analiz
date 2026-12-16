
import streamlit as st
import requests
from datetime import datetime

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #101418;
    color: #f1f5f9;
}
.block-container {
    max-width: 1600px;
    padding: 1.5rem 2rem;
}
h1,h2,h3,p,label {
    color: #f1f5f9 !important;
}
section[data-testid="stSidebar"] {
    background: #151d25;
}
.panel {
    background: #1b232c;
    border: 1px solid #303b47;
    border-radius: 12px;
    padding: 20px;
    min-height: 145px;
    margin-bottom: 12px;
}
.match-panel {
    background: #1b232c;
    border: 1px solid #303b47;
    border-radius: 12px;
    padding: 25px;
    text-align: center;
    margin-bottom: 15px;
}
.score {
    font-size: clamp(24px, 3vw, 38px);
    font-weight: 750;
    margin: 15px 0;
}
.muted {
    color: #9ca3af;
    font-size: 13px;
}
.result {
    font-size: 19px;
    font-weight: 650;
    margin-top: 12px;
}
.status {
    color: #22c55e;
    font-weight: bold;
}
div[data-testid="stMetric"] {
    background: #1b232c;
    border: 1px solid #303b47;
    border-radius: 10px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Analizi")
st.caption("Maç seçimi ve anlık gol tehdidi değerlendirmesi")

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
            st.error(f"API hatası: {data['errors']}")
            return []

        return data.get("response", [])

    except requests.exceptions.RequestException as e:
        st.error(f"API bağlantı hatası: {e}")
        return []


def get_stat(stats, name):
    for item in stats:
        if item.get("type") == name:
            return item.get("value")
    return None


def num(value):
    if value is None:
        return 0
    if isinstance(value, str):
        value = value.replace("%", "")
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0


def calculate_team(stats):
    shots = num(get_stat(stats, "Total Shots"))
    target = num(get_stat(stats, "Shots on Goal"))
    corners = num(get_stat(stats, "Corner Kicks"))
    possession = num(get_stat(stats, "Ball Possession"))
    inside = num(get_stat(stats, "Shots insidebox"))

    pressure = (
        shots * 2 + target * 4 + corners * 2
        + possession * 0.15 + inside
    )

    threat = target * 5 + inside * 3 + shots * 1.5 + corners

    return pressure, threat


def goal_level(value):
    if value < 15:
        return "Düşük"
    if value < 30:
        return "Orta"
    return "Yüksek"


def compare(a, b, home, away, title):
    total = a + b
    if total == 0:
        return f"{title}: Veri yetersiz"
    if abs(a - b) / total < 0.10:
        return f"{title}: Dengeli"
    return f"{title}: {home if a > b else away} önde"


def first_half_estimate(ht, at, minute, goals):
    if minute >= 45:
        return "İlk yarı tamamlandı"
    remaining = max(0, 45 - minute)
    score = (ht + at) * remaining / 45
    if goals > 0:
        score += 5
    return goal_level(score)


def second_half_estimate(ht, at, minute):
    if minute >= 90:
        return "Normal süre tamamlandı"
    remaining = max(0, 90 - minute)
    score = (ht + at) * remaining / 90
    return goal_level(score)


def match_label(match):
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]

    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0
    elapsed = fixture["status"].get("elapsed")
    minute = f"{elapsed}'" if elapsed is not None else fixture["status"]["short"]

    return (
        f"{teams['home']['name']} {hg}-{ag} "
        f"{teams['away']['name']} | {minute}"
    )


# Maç listesi
live_matches = api_request("/fixtures", {"live": "all"})

if not live_matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

match_map = {m["fixture"]["id"]: m for m in live_matches}
available_ids = list(match_map.keys())

if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = available_ids[0]

# Seçili maç artık canlı listede değilse yeni bir seçim yap.
if st.session_state.selected_fixture_id not in match_map:
    st.session_state.selected_fixture_id = available_ids[0]

# Sol ve sağ alanlar
left, right = st.columns([1.05, 2.5], gap="large")

with left:
    st.markdown("### 🟢 Canlı maçlar")
    st.caption(f"{len(live_matches)} maç yayında")

    selected_id = st.selectbox(
        "Maç seç",
        options=available_ids,
        index=available_ids.index(st.session_state.selected_fixture_id),
        format_func=lambda x: match_label(match_map[x]),
        key="match_selector"
    )

    st.session_state.selected_fixture_id = selected_id

    st.markdown("---")
    st.markdown("**Bilgi**")
    st.caption("Analiz seçtiğin maç için yapılır.")
    st.caption("Veriler 60 saniyede bir yenilenir.")

# Yalnızca sağdaki analiz alanı yenilenir.
@st.fragment(run_every=60)
def match_analysis(fixture_id):

    match_data = api_request("/fixtures", {"id": fixture_id})

    if not match_data:
        st.warning("Seçilen maçın verisi şu anda alınamıyor.")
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

    with right:
        st.markdown("### Maç ekranı")

        st.markdown(f"""
        <div class="match-panel">
            <div class="muted">{match['league']['name']}</div>
            <div class="score">{home} &nbsp; {hg} - {ag} &nbsp; {away}</div>
            <div class="status">● {minute_text}</div>
        </div>
        """, unsafe_allow_html=True)

        if len(stats) < 2:
            st.info("Maç analiz verisi henüz mevcut değil.")
            return

        hp, ht = calculate_team(stats[0]["statistics"])
        ap, at = calculate_team(stats[1]["statistics"])

        st.markdown("### Takım analizi")

        c1, c2 = st.columns(2)

        with c1:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">BASKI DURUMU</div>
                <div class="result">{compare(hp, ap, home, away, "Baskı")}</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">GOL TEHDİDİ</div>
                <div class="result">{compare(ht, at, home, away, "Tehdit")}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("### Gol beklentisi")

        c3, c4, c5 = st.columns(3)

        with c3:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">İLK YARI</div>
                <div class="result">{first_half_estimate(ht, at, minute, hg + ag)}</div>
            </div>
            """, unsafe_allow_html=True)

        with c4:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">İKİNCİ YARI</div>
                <div class="result">{second_half_estimate(ht, at, minute)}</div>
            </div>
            """, unsafe_allow_html=True)

        with c5:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">GENEL MAÇ</div>
                <div class="result">{goal_level(ht + at)}</div>
            </div>
            """, unsafe_allow_html=True)

        c6, c7 = st.columns(2)

        with c6:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">{home} GOL TEHDİDİ</div>
                <div class="result">{goal_level(ht)}</div>
            </div>
            """, unsafe_allow_html=True)

        with c7:
            st.markdown(f"""
            <div class="panel">
                <div class="muted">{away} GOL TEHDİDİ</div>
                <div class="result">{goal_level(at)}</div>
            </div>
            """, unsafe_allow_html=True)

        st.caption(
            "Son güncelleme: "
            + datetime.now().strftime("%H:%M:%S")
            + " | 60 saniyede otomatik yenileme"
        )

match_analysis(st.session_state.selected_fixture_id)
