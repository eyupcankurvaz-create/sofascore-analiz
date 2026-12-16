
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
.stApp {background:#101418;color:white;}
.block-container {max-width:1000px;padding-top:2rem;}
h1,h2,h3,p,label {color:#f1f5f9 !important;}
.match-card,.analysis-card {
    background:#1b232c;
    border:1px solid #303b47;
    border-radius:12px;
    padding:22px;
    margin:12px 0;
}
.match-card {text-align:center;}
.score {font-size:34px;font-weight:bold;margin:12px 0;}
.muted {color:#9ca3af;font-size:13px;}
.result {font-size:18px;font-weight:bold;}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Analizi")
st.caption("Maçını seç ve analiz ekranında kal.")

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
        st.error(f"Bağlantı hatası: {e}")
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


def team_scores(stats):
    home = stats[0]["statistics"]
    away = stats[1]["statistics"]

    def calculate(team):
        shots = num(get_stat(team, "Total Shots"))
        target = num(get_stat(team, "Shots on Goal"))
        corners = num(get_stat(team, "Corner Kicks"))
        possession = num(get_stat(team, "Ball Possession"))
        inside = num(get_stat(team, "Shots insidebox"))

        pressure = (
            shots * 2 + target * 4 + corners * 2
            + possession * 0.15 + inside
        )

        threat = (
            target * 5 + inside * 3 + shots * 1.5 + corners
        )

        return pressure, threat

    return calculate(home), calculate(away)


def compare(a, b, home, away, title):
    total = a + b
    if total == 0:
        return f"{title}: Yeterli veri yok."

    if abs(a - b) / total < 0.10:
        return f"{title}: İki takım birbirine yakın."

    return f"{title}: {home if a > b else away} önde."


def goal_level(value):
    if value < 15:
        return "Düşük"
    elif value < 30:
        return "Orta"
    return "Yüksek"


def first_half_estimate(home_threat, away_threat, minute, home_goals, away_goals):
    if minute >= 45:
        return "İlk yarı tamamlandı."

    remaining = max(0, 45 - minute)
    score = (home_threat + away_threat) * (remaining / 45)

    if home_goals + away_goals > 0:
        score += 5

    return goal_level(score)


def second_half_estimate(home_threat, away_threat, minute):
    if minute >= 90:
        return "Maçın normal süresi tamamlandı."

    remaining = max(0, 90 - minute)
    score = (home_threat + away_threat) * (remaining / 90)

    return goal_level(score)


def fixture_label(match):
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]
    hg = goals["home"] if goals["home"] is not None else 0
    ag = goals["away"] if goals["away"] is not None else 0

    elapsed = fixture["status"].get("elapsed")
    minute = f"{elapsed}'" if elapsed is not None else fixture["status"]["short"]

    return f"{home} {hg}-{ag} {away} | {minute}"


# Maç seçimi sadece ana uygulama alanında yapılır.
# Fragment yalnızca seçilmiş maçın verisini yeniler.
if "selected_fixture_id" not in st.session_state:
    st.session_state.selected_fixture_id = None

live_matches = api_request("/fixtures", {"live": "all"})

if not live_matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.stop()

match_map = {
    m["fixture"]["id"]: m
    for m in live_matches
}

st.markdown(f"### 🟢 Canlı maçlar: {len(live_matches)}")

available_ids = list(match_map.keys())

if (
    st.session_state.selected_fixture_id is not None
    and st.session_state.selected_fixture_id not in match_map
):
    st.info("Seçtiğin maç canlı maç listesinde şu anda görünmüyor. Seçimin korunuyor.")

# Kullanıcı seçimini değiştirirse session state güncellenir.
selected_id = st.selectbox(
    "Analiz edilecek maçı seç:",
    options=available_ids,
    index=(
        available_ids.index(st.session_state.selected_fixture_id)
        if st.session_state.selected_fixture_id in available_ids
        else 0
    ),
    format_func=lambda x: fixture_label(match_map[x]),
    key="match_selector"
)

if selected_id != st.session_state.selected_fixture_id:
    st.session_state.selected_fixture_id = selected_id


@st.fragment(run_every=60)
def selected_match_dashboard(fixture_id):

    match_data = api_request(
        "/fixtures",
        {"id": fixture_id}
    )

    if not match_data:
        st.warning("Seçtiğin maçın güncel bilgisi alınamadı. Seçimin korunuyor.")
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

    st.markdown("---")

    st.markdown(f"""
    <div class="match-card">
        <div class="muted">{match['league']['name']}</div>
        <div class="score">{home} &nbsp; {hg}-{ag} &nbsp; {away}</div>
        <div style="color:#22c55e;font-size:18px;font-weight:bold;">
            ● {minute_text}
        </div>
    </div>
    """, unsafe_allow_html=True)

    stats = api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )

    if len(stats) < 2:
        st.info("Bu maç için henüz yeterli analiz verisi yok.")
        return

    home_scores, away_scores = team_scores(stats)
    hp, ht = home_scores
    ap, at = away_scores

    st.markdown("### Takım analizi")

    st.markdown(f"""
    <div class="analysis-card">
        <div class="result">🔎 {compare(hp, ap, home, away, "Baskı")}</div>
        <br>
        <div class="result">⚽ {compare(ht, at, home, away, "Gol tehdidi")}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Gol beklentisi")

    first_half = first_half_estimate(ht, at, minute, hg, ag)
    second_half = second_half_estimate(ht, at, minute)

    home_expectation = goal_level(ht)
    away_expectation = goal_level(at)
    total_expectation = goal_level(ht + at)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        <div class="analysis-card">
            <div class="muted">İLK YARI GOL BEKLENTİSİ</div>
            <div class="result">{first_half}</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="analysis-card">
            <div class="muted">İKİNCİ YARI GOL BEKLENTİSİ</div>
            <div class="result">{second_half}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="analysis-card">
        <div class="muted">{home} GOL TEHDİDİ</div>
        <div class="result">{home_expectation}</div>
    </div>
    <div class="analysis-card">
        <div class="muted">{away} GOL TEHDİDİ</div>
        <div class="result">{away_expectation}</div>
    </div>
    <div class="analysis-card">
        <div class="muted">GENEL MAÇ GOL BEKLENTİSİ</div>
        <div class="result">{total_expectation}</div>
        <p class="muted">Bu değerlendirme istatistiklerden türetilir; gerçek xG veya kesin gol olasılığı değildir.</p>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "Son güncelleme: "
        + datetime.now().strftime("%H:%M:%S")
        + " | Otomatik yenileme: 60 saniye"
    )


selected_match_dashboard(st.session_state.selected_fixture_id)
