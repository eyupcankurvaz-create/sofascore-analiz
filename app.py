
import streamlit as st
import requests
import html
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH_SECONDS = 60
MAX_MATCHES_TO_ANALYZE = 6

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #f3f6fc;
}
.block-container {
    max-width: 1600px;
    padding-top: 1.2rem;
    padding-bottom: 2rem;
}
h1 {
    color: #45e0a1 !important;
    font-weight: 900 !important;
}
[data-testid="stMetric"] {
    background: #111b2c;
    border: 1px solid #24344b;
    padding: 12px;
    border-radius: 12px;
}
.match-card {
    background: linear-gradient(145deg,#142238,#0d1625);
    border: 1px solid #263b55;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
    min-height: 235px;
}
.match-head {
    display:flex;
    justify-content:space-between;
    color:#9fb1c9;
    font-size:12px;
    margin-bottom:12px;
}
.teams {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:8px;
    font-size:15px;
    font-weight:800;
}
.score {
    color:#45e0a1;
    font-size:23px;
    white-space:nowrap;
}
.minute {
    color:#ffcc66;
    font-weight:800;
}
.threat {
    font-size:27px;
    color:#45e0a1;
    font-weight:900;
}
.bar-bg {
    background:#26364b;
    height:8px;
    border-radius:10px;
    overflow:hidden;
    margin:7px 0 12px 0;
}
.bar-fill {
    background:linear-gradient(90deg,#1c9e79,#52e5a6);
    height:8px;
    border-radius:10px;
}
.stat-grid {
    display:grid;
    grid-template-columns:repeat(3,minmax(0,1fr));
    gap:7px;
}
.stat {
    background:#0a1422;
    padding:8px 5px;
    border-radius:8px;
    text-align:center;
    font-size:12px;
    color:#aebed2;
}
.stat b {
    display:block;
    color:white;
    font-size:15px;
    margin-top:3px;
}
.small-note {
    color:#8798ad;
    font-size:11px;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API ANAHTARI
# =====================================================

try:
    API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
except Exception:
    API_KEY = ""

st.title("⚽ GOL RADAR")
st.caption("CANLI MAÇ TARAMA • BASKI ANALİZİ • GOL TEHDİDİ")

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info(
        'Streamlit Cloud → Settings → Secrets bölümünde '
        'API_FOOTBALL_KEY tanımlı olmalı.'
    )
    st.stop()

# =====================================================
# API İSTEKLERİ
# =====================================================

HEADERS = {"x-apisports-key": API_KEY}

@st.cache_data(ttl=55, show_spinner=False)
def get_live_matches():
    response = requests.get(
        f"{API_URL}/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


@st.cache_data(ttl=55, show_spinner=False)
def get_match_statistics(fixture_id):
    response = requests.get(
        f"{API_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        return []

    return data.get("response", [])


# =====================================================
# İSTATİSTİK YARDIMCILARI
# =====================================================

def stat_value(team_stats, stat_name):
    for item in team_stats:
        if item.get("type") == stat_name:
            value = item.get("value")
            if value is None:
                return 0
            if isinstance(value, str):
                value = value.replace("%", "").strip()
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0
    return 0


def analyze_match(match):
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]

    home_id = teams["home"]["id"]
    away_id = teams["away"]["id"]

    stats_response = get_match_statistics(fixture["id"])

    home_stats = []
    away_stats = []

    for team_data in stats_response:
        team_id = team_data.get("team", {}).get("id")
        if team_id == home_id:
            home_stats = team_data.get("statistics", [])
        elif team_id == away_id:
            away_stats = team_data.get("statistics", [])

    def collect(stats):
        return {
            "shots": stat_value(stats, "Total Shots"),
            "on_target": stat_value(stats, "Shots on Goal"),
            "corners": stat_value(stats, "Corner Kicks"),
            "possession": stat_value(stats, "Ball Possession"),
            "danger": stat_value(stats, "Shots insidebox"),
            "saves": stat_value(stats, "Goalkeeper Saves")
        }

    home = collect(home_stats)
    away = collect(away_stats)

    home_pressure = (
        home["shots"] * 2
        + home["on_target"] * 4
        + home["corners"] * 1.5
        + home["danger"] * 1.5
        + home["possession"] * 0.08
    )

    away_pressure = (
        away["shots"] * 2
        + away["on_target"] * 4
        + away["corners"] * 1.5
        + away["danger"] * 1.5
        + away["possession"] * 0.08
    )

    total_pressure = home_pressure + away_pressure

    # 0-100 arası göreceli tehdit endeksi
    threat = min(100, round(total_pressure * 1.15))

    if home_pressure > away_pressure * 1.15:
        dominant = teams["home"]["name"]
    elif away_pressure > home_pressure * 1.15:
        dominant = teams["away"]["name"]
    else:
        dominant = "Dengeli baskı"

    # Skora göre sıradaki gol çizgisi
    total_goals = (goals.get("home") or 0) + (goals.get("away") or 0)
    next_line = total_goals + 0.5

    return {
        "home": home,
        "away": away,
        "threat": threat,
        "dominant": dominant,
        "next_line": next_line
    }


# =====================================================
# MAÇ KARTI
# =====================================================

def render_card(match, analysis):
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]
    league = match["league"]

    home_name = html.escape(teams["home"]["name"])
    away_name = html.escape(teams["away"]["name"])
    league_name = html.escape(league["name"])
    dominant = html.escape(analysis["dominant"])

    minute = fixture.get("status", {}).get("elapsed")
    minute_text = f"{minute}'" if minute is not None else "CANLI"

    home_goals = goals.get("home") if goals.get("home") is not None else 0
    away_goals = goals.get("away") if goals.get("away") is not None else 0

    h = analysis["home"]
    a = analysis["away"]
    threat = analysis["threat"]

    line = analysis["next_line"]
    line_text = f"{line:g} ÜST"

    card = f"""
    <div class="match-card">
        <div class="match-head">
            <span>{league_name}</span>
            <span class="minute">{minute_text}</span>
        </div>

        <div class="teams">
            <span>{home_name}</span>
            <span class="score">{home_goals} - {away_goals}</span>
            <span>{away_name}</span>
        </div>

        <div style="display:flex;justify-content:space-between;
                    align-items:center;margin-top:17px;">
            <span style="font-size:11px;color:#9fb1c9;">
                GOL TEHDİT ENDEKSİ
            </span>
            <span class="threat">%{threat}</span>
        </div>

        <div class="bar-bg">
            <div class="bar-fill" style="width:{threat}%;"></div>
        </div>

        <div class="stat-grid">
            <div class="stat">Şut<b>{int(h['shots'])} - {int(a['shots'])}</b></div>
            <div class="stat">İsabetli<b>{int(h['on_target'])} - {int(a['on_target'])}</b></div>
            <div class="stat">Korner<b>{int(h['corners'])} - {int(a['corners'])}</b></div>
            <div class="stat">Topla oynama<b>%{int(h['possession'])} - %{int(a['possession'])}</b></div>
            <div class="stat">Ceza sahası şutu<b>{int(h['danger'])} - {int(a['danger'])}</b></div>
            <div class="stat">Sıradaki çizgi<b>{line_text}</b></div>
        </div>

        <div style="margin-top:12px;font-size:12px;color:#45e0a1;">
            Baskılı taraf: <b>{dominant}</b>
        </div>
    </div>
    """
    st.markdown(card, unsafe_allow_html=True)


# =====================================================
# CANLI TARAMA
# =====================================================

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

col1, col2, col3 = st.columns(3)
col1.metric("Yenileme", "60 saniye")
col2.metric("Analiz limiti", f"{MAX_MATCHES_TO_ANALYZE} maç")
col3.metric("Veri kaynağı", "API-Football")

st.divider()

try:
    with st.spinner("Canlı maçlar taranıyor..."):
        live_matches = get_live_matches()

    if not live_matches:
        st.warning("Şu anda API-Football üzerinde canlı maç bulunamadı.")
        st.caption(
            "Maçlar başladığında sistem otomatik olarak taramaya devam edecek."
        )
        st.stop()

    # Devam eden maçlar
    eligible = []

    for match in live_matches:
        status = match.get("fixture", {}).get("status", {}).get("short")
        minute = match.get("fixture", {}).get("status", {}).get("elapsed")

        if status in ["1H", "HT", "2H", "ET", "P"]:
            if minute is None or 5 <= minute <= 110:
                eligible.append(match)

    if not eligible:
        st.info("Canlı maç var ancak analiz için uygun maç bulunamadı.")
        st.stop()

    # İlk aşamada en fazla 6 maç analiz edilir.
    eligible.sort(
        key=lambda m: (
            m.get("fixture", {}).get("status", {}).get("elapsed") or 0
        ),
        reverse=True
    )

    selected = eligible[:MAX_MATCHES_TO_ANALYZE]
    analyzed = []

    progress = st.progress(0)

    for index, match in enumerate(selected):
        try:
            analysis = analyze_match(match)
            analyzed.append((match, analysis))
        except Exception:
            pass

        progress.progress((index + 1) / len(selected))

    progress.empty()

    # Tehdit puanına göre sırala
    analyzed.sort(
        key=lambda item: item[1]["threat"],
        reverse=True
    )

    st.subheader("🔥 EN YÜKSEK GOL TEHDİDİ OLAN MAÇLAR")
    st.caption(
        f"{len(analyzed)} maç analiz edildi • "
        f"Son kontrol: {datetime.now().strftime('%H:%M:%S')}"
    )

    if not analyzed:
        st.warning(
            "Maç istatistikleri henüz alınamadı. "
            "Bir sonraki yenilemede tekrar denenecek."
        )
    else:
        for start in range(0, len(analyzed), 2):
            columns = st.columns(2)
            for offset, (match, analysis) in enumerate(
                analyzed[start:start + 2]
            ):
                with columns[offset]:
                    render_card(match, analysis)

    st.divider()
    st.caption(
        "GOL RADAR • Veriler API-Football üzerinden alınır. "
        "Tehdit endeksi istatistik tabanlıdır; gol garantisi veya "
        "gerçekleşme olasılığı değildir."
    )

except requests.exceptions.HTTPError as error:
    status_code = error.response.status_code if error.response else "?"
    st.error(f"API HTTP hatası: {status_code}")
    st.info(
        "API anahtarını, abonelik durumunu ve API-Football kullanım "
        "limitlerini kontrol et."
    )

except requests.exceptions.RequestException:
    st.error("API sunucusuna bağlanılamadı. Biraz sonra tekrar denenecek.")

except Exception as error:
    st.error("Bir hata oluştu.")
    st.code(str(error))
