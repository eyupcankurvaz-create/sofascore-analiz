
import streamlit as st
import requests
from datetime import datetime

# -----------------------------
# SAYFA AYARLARI
# -----------------------------
st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #101418;
    color: #ffffff;
}
.block-container {
    padding-top: 2rem;
    max-width: 1200px;
}
h1, h2, h3, p, label {
    color: #f1f5f9 !important;
}
div[data-testid="stMetric"] {
    background: #1b232c;
    border: 1px solid #303b47;
    padding: 15px;
    border-radius: 10px;
}
div[data-testid="stMetricValue"] {
    color: white;
}
div[data-testid="stSelectbox"] {
    background: #1b232c;
}
.match-info {
    background: #1b232c;
    padding: 22px;
    border-radius: 12px;
    text-align: center;
    border: 1px solid #303b47;
}
.analysis {
    background: #1b232c;
    padding: 18px;
    border-radius: 10px;
    border: 1px solid #303b47;
    margin-bottom: 12px;
}
.small {
    color: #9ca3af;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Analizi")
st.caption("Canlı maçları seç, istatistikleri ve takım baskısını takip et.")

# -----------------------------
# API AYARLARI
# -----------------------------
try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"

HEADERS = {
    "x-apisports-key": API_KEY
}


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


# -----------------------------
# İSTATİSTİKLERİ OKU
# -----------------------------
def get_stat(statistics, name):
    for item in statistics:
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


def analyze_team(stats):
    shots = number(get_stat(stats, "Total Shots"))
    on_target = number(get_stat(stats, "Shots on Goal"))
    corners = number(get_stat(stats, "Corner Kicks"))
    possession = number(get_stat(stats, "Ball Possession"))
    inside = number(get_stat(stats, "Shots insidebox"))
    dangerous_shots = number(get_stat(stats, "Shots on Goal"))

    pressure = (
        shots * 2
        + on_target * 4
        + corners * 2
        + possession * 0.15
        + inside * 2
    )

    threat = (
        dangerous_shots * 5
        + inside * 3
        + shots * 1.5
        + corners
    )

    return {
        "shots": shots,
        "on_target": on_target,
        "corners": corners,
        "possession": possession,
        "inside": inside,
        "pressure": pressure,
        "threat": threat
    }


def percentage(a, b):
    total = a + b
    if total == 0:
        return 50, 50
    return round(a / total * 100), round(b / total * 100)


# -----------------------------
# CANLI MAÇ EKRANI
# -----------------------------
@st.fragment(run_every=60)
def live_dashboard():

    matches = api_request("/fixtures", {"live": "all"})

    if not matches:
        st.warning("Şu anda canlı maç bulunamadı veya API veri döndürmedi.")
        st.caption("Son kontrol: " + datetime.now().strftime("%H:%M:%S"))
        return

    match_options = {}

    for match in matches:
        fixture = match["fixture"]
        teams = match["teams"]
        goals = match["goals"]

        fixture_id = fixture["id"]
        home = teams["home"]["name"]
        away = teams["away"]["name"]
        home_goals = goals["home"] if goals["home"] is not None else 0
        away_goals = goals["away"] if goals["away"] is not None else 0

        elapsed = fixture["status"].get("elapsed")
        minute = f"{elapsed}'" if elapsed is not None else fixture["status"]["short"]

        label = f"{home} {home_goals} - {away_goals} {away}  |  {minute}"
        match_options[fixture_id] = label

    st.markdown(f"### 🟢 Canlı maçlar: {len(matches)}")

    fixture_ids = list(match_options.keys())

    selected_id = st.selectbox(
        "Analiz etmek istediğin maçı seç:",
        options=fixture_ids,
        format_func=lambda x: match_options[x],
        key="selected_fixture_id"
    )

    selected_match = next(
        (m for m in matches if m["fixture"]["id"] == selected_id),
        None
    )

    if not selected_match:
        return

    fixture = selected_match["fixture"]
    teams = selected_match["teams"]
    goals = selected_match["goals"]

    home_name = teams["home"]["name"]
    away_name = teams["away"]["name"]

    home_goals = goals["home"] if goals["home"] is not None else 0
    away_goals = goals["away"] if goals["away"] is not None else 0

    minute = fixture["status"].get("elapsed")
    minute_text = f"{minute}'" if minute is not None else fixture["status"]["short"]

    st.markdown("---")

    st.markdown(
        f"""
        <div class="match-info">
            <div class="small">{selected_match['league']['name']}</div>
            <h2>{home_name} &nbsp; {home_goals} - {away_goals} &nbsp; {away_name}</h2>
            <div style="color:#22c55e;font-size:18px;font-weight:bold;">
                ● {minute_text}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -----------------------------
    # MAÇ İSTATİSTİKLERİ
    # -----------------------------
    stats_response = api_request(
        "/fixtures/statistics",
        {"fixture": selected_id}
    )

    if len(stats_response) < 2:
        st.warning("Bu maç için henüz yeterli istatistik verisi bulunmuyor.")
        return

    home_stats = stats_response[0]["statistics"]
    away_stats = stats_response[1]["statistics"]

    home_data = analyze_team(home_stats)
    away_data = analyze_team(away_stats)

    home_pressure, away_pressure = percentage(
        home_data["pressure"],
        away_data["pressure"]
    )

    home_threat, away_threat = percentage(
        home_data["threat"],
        away_data["threat"]
    )

    # -----------------------------
    # BASKI ANALİZİ
    # -----------------------------
    st.markdown("### Takım analizi")

    if home_pressure > away_pressure + 5:
        pressure_text = f"{home_name} daha baskılı oynuyor."
        pressure_color = "#22c55e"
    elif away_pressure > home_pressure + 5:
        pressure_text = f"{away_name} daha baskılı oynuyor."
        pressure_color = "#22c55e"
    else:
        pressure_text = "İki takımın baskısı birbirine yakın."
        pressure_color = "#facc15"

    if home_threat > away_threat + 5:
        threat_text = f"{home_name} daha fazla gol tehdidi oluşturuyor."
    elif away_threat > home_threat + 5:
        threat_text = f"{away_name} daha fazla gol tehdidi oluşturuyor."
    else:
        threat_text = "Gol tehdidi bakımından takımlar birbirine yakın."

    st.markdown(
        f"""
        <div class="analysis">
            <p style="color:{pressure_color};font-size:18px;font-weight:bold;">
                {pressure_text}
            </p>
            <p>{threat_text}</p>
            <p class="small">
                Bu değerlendirme mevcut maç istatistiklerinden hesaplanır;
                gerçek gol olasılığı veya xG değildir.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -----------------------------
    # BASKI VE TEHDİT
    # -----------------------------
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Baskı dağılımı")
        st.metric(home_name, f"%{home_pressure}")
        st.metric(away_name, f"%{away_pressure}")

    with col2:
        st.markdown("#### Gol tehdidi dağılımı")
        st.metric(home_name, f"%{home_threat}")
        st.metric(away_name, f"%{away_threat}")

    # -----------------------------
    # İSTATİSTİK TABLOSU
    # -----------------------------
    st.markdown("---")
    st.markdown("### Maç istatistikleri")

    rows = [
        ("Topa sahip olma", "Ball Possession", "%"),
        ("Toplam şut", "Total Shots", ""),
        ("İsabetli şut", "Shots on Goal", ""),
        ("Engellenen şut", "Blocked Shots", ""),
        ("Korner", "Corner Kicks", ""),
        ("Ceza sahası içi şut", "Shots insidebox", ""),
        ("Ceza sahası dışı şut", "Shots outsidebox", ""),
        ("Kaleci kurtarışı", "Goalkeeper Saves", ""),
        ("Faul", "Fouls", ""),
        ("Ofsayt", "Offsides", "")
    ]

    for title, api_name, suffix in rows:
        h = get_stat(home_stats, api_name)
        a = get_stat(away_stats, api_name)

        if h is None and a is None:
            continue

        h_text = f"{h}{suffix}" if h is not None else "-"
        a_text = f"{a}{suffix}" if a is not None else "-"

        c1, c2, c3 = st.columns([2, 1, 2])

        with c1:
            st.markdown(f"**{h_text}**")

        with c2:
            st.markdown(
                f"<div style='text-align:center;color:#9ca3af'>{title}</div>",
                unsafe_allow_html=True
            )

        with c3:
            st.markdown(
                f"<div style='text-align:right'><b>{a_text}</b></div>",
                unsafe_allow_html=True
            )

    st.markdown("---")
    st.caption(
        "Son güncelleme: "
        + datetime.now().strftime("%H:%M:%S")
        + " | Otomatik yenileme: 60 saniye"
    )


live_dashboard()
