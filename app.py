
import streamlit as st
import requests
import html
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH_SECONDS = 60
MAX_ANALYZE = 12
SHOW_MATCHES = 4

# ---------------- TASARIM ----------------

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #f3f6fc;
}
.block-container {
    max-width: 1600px;
    padding-top: 1rem;
}
h1 {
    color: #45e0a1 !important;
    font-weight: 900 !important;
}
.match-card {
    background: linear-gradient(145deg,#142238,#0d1625);
    border: 1px solid #263b55;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 14px;
}
.match-head {
    display:flex;
    justify-content:space-between;
    color:#9fb1c9;
    font-size:12px;
    margin-bottom:13px;
}
.teams {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:8px;
    font-size:14px;
    font-weight:800;
}
.score {
    color:#45e0a1;
    font-size:23px;
    white-space:nowrap;
}
.threat {
    font-size:26px;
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
    font-size:11px;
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

st.title("⚽ GOL RADAR")
st.caption("CANLI MAÇ TARAMA • GERÇEK İSTATİSTİK • GOL TEHDİDİ")

# ---------------- API ANAHTARI ----------------

try:
    API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
except Exception:
    API_KEY = ""

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}

# ---------------- API ----------------

@st.cache_data(ttl=55, show_spinner=False)
def get_live_matches():
    r = requests.get(
        f"{API_URL}/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    r.raise_for_status()
    data = r.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


@st.cache_data(ttl=55, show_spinner=False)
def get_statistics(fixture_id):
    r = requests.get(
        f"{API_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    r.raise_for_status()
    data = r.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


# ---------------- İSTATİSTİKLER ----------------

def get_value(stats, name):
    for item in stats:
        if item.get("type") == name:
            value = item.get("value")
            if value is None:
                return None

            if isinstance(value, str):
                value = value.replace("%", "").strip()

            try:
                return float(value)
            except (ValueError, TypeError):
                return None

    return None


def analyze(match):
    fixture_id = match["fixture"]["id"]
    home_id = match["teams"]["home"]["id"]
    away_id = match["teams"]["away"]["id"]

    response = get_statistics(fixture_id)

    home_stats = None
    away_stats = None

    for team in response:
        team_id = team.get("team", {}).get("id")

        if team_id == home_id:
            home_stats = team.get("statistics", [])

        elif team_id == away_id:
            away_stats = team.get("statistics", [])

    if home_stats is None or away_stats is None:
        return None

    def collect(stats):
        return {
            "shots": get_value(stats, "Total Shots"),
            "target": get_value(stats, "Shots on Goal"),
            "corners": get_value(stats, "Corner Kicks"),
            "possession": get_value(stats, "Ball Possession"),
            "box": get_value(stats, "Shots insidebox")
        }

    h = collect(home_stats)
    a = collect(away_stats)

    # Temel istatistikler gerçekten gelmiş mi?
    required = ["shots", "target", "corners"]

    for key in required:
        if h[key] is None or a[key] is None:
            return None

    # Her iki takımda da veri sıfırsa analiz yapma.
    if (
        h["shots"] + a["shots"] == 0
        and h["target"] + a["target"] == 0
        and h["corners"] + a["corners"] == 0
    ):
        return None

    def pressure(x):
        return (
            x["shots"] * 2
            + x["target"] * 4
            + x["corners"] * 1.5
            + (x["box"] or 0) * 1.5
            + (x["possession"] or 0) * 0.08
        )

    hp = pressure(h)
    ap = pressure(a)
    total = hp + ap

    # Göreceli tehdit puanı
    threat = min(100, round(total * 1.15))

    if hp > ap * 1.15:
        dominant = match["teams"]["home"]["name"]
    elif ap > hp * 1.15:
        dominant = match["teams"]["away"]["name"]
    else:
        dominant = "Dengeli baskı"

    return {
        "home": h,
        "away": a,
        "threat": threat,
        "dominant": dominant
    }


# ---------------- KART ----------------

def render_card(match, result):
    fixture = match["fixture"]
    teams = match["teams"]
    league = match["league"]
    goals = match["goals"]

    home_name = html.escape(teams["home"]["name"])
    away_name = html.escape(teams["away"]["name"])
    league_name = html.escape(league["name"])
    dominant = html.escape(result["dominant"])

    minute = fixture["status"].get("elapsed")
    minute_text = f"{minute}'" if minute is not None else "CANLI"

    hg = goals.get("home") or 0
    ag = goals.get("away") or 0

    total_goals = hg + ag
    next_line = f"{total_goals + 0.5:g} ÜST"

    h = result["home"]
    a = result["away"]
    threat = result["threat"]

    card = f"""
    <div class="match-card">
        <div class="match-head">
            <span>{league_name}</span>
            <span style="color:#ffcc66;font-weight:bold">{minute_text}</span>
        </div>

        <div class="teams">
            <span>{home_name}</span>
            <span class="score">{hg} - {ag}</span>
            <span>{away_name}</span>
        </div>

        <div style="display:flex;justify-content:space-between;
        align-items:center;margin-top:15px;">
            <span style="font-size:11px;color:#9fb1c9">
            GOL TEHDİT ENDEKSİ</span>
            <span class="threat">{threat}/100</span>
        </div>

        <div class="bar-bg">
            <div class="bar-fill" style="width:{threat}%"></div>
        </div>

        <div class="stat-grid">
            <div class="stat">Şut<b>{h['shots']:g} - {a['shots']:g}</b></div>
            <div class="stat">İsabetli<b>{h['target']:g} - {a['target']:g}</b></div>
            <div class="stat">Korner<b>{h['corners']:g} - {a['corners']:g}</b></div>
            <div class="stat">Topla oynama<b>{('%g' % h['possession']) if h['possession'] is not None else '-'} - {('%g' % a['possession']) if a['possession'] is not None else '-'}</b></div>
            <div class="stat">Ceza sahası şutu<b>{('%g' % h['box']) if h['box'] is not None else '-'} - {('%g' % a['box']) if a['box'] is not None else '-'}</b></div>
            <div class="stat">Sıradaki çizgi<b>{next_line}</b></div>
        </div>

        <div style="margin-top:12px;font-size:12px;color:#45e0a1">
            Baskılı taraf: <b>{dominant}</b>
        </div>
    </div>
    """

    st.markdown(card, unsafe_allow_html=True)


# ---------------- CANLI TARAMA ----------------

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

c1, c2, c3 = st.columns(3)
c1.metric("Yenileme", "60 saniye")
c2.metric("Analiz", "En iyi 4 maç")
c3.metric("Kaynak", "API-Football")

st.divider()

try:
    with st.spinner("Canlı maçlar taranıyor..."):
        live = get_live_matches()

    if not live:
        st.warning("Şu anda canlı maç bulunmuyor.")
        st.stop()

    eligible = []

    for match in live:
        status = match["fixture"]["status"]["short"]
        minute = match["fixture"]["status"].get("elapsed")

        if status in ["1H", "HT", "2H", "ET", "P"]:
            if minute is None or 5 <= minute <= 110:
                eligible.append(match)

    if not eligible:
        st.info("Analiz edilecek devam eden maç bulunamadı.")
        st.stop()

    eligible.sort(
        key=lambda x: x["fixture"]["status"].get("elapsed") or 0,
        reverse=True
    )

    selected = eligible[:MAX_ANALYZE]
    results = []
    failed = 0

    progress = st.progress(0)

    for i, match in enumerate(selected):
        try:
            result = analyze(match)

            if result is None:
                failed += 1
            else:
                results.append((match, result))

        except Exception:
            failed += 1

        progress.progress((i + 1) / len(selected))

    progress.empty()

    results.sort(
        key=lambda x: x[1]["threat"],
        reverse=True
    )

    st.subheader("🔥 EN YÜKSEK GOL TEHDİDİ")

    st.caption(
        f"{len(results)} maçta istatistik bulundu • "
        f"{failed} maçta yeterli veri yok • "
        f"Son kontrol: {datetime.now().strftime('%H:%M:%S')}"
    )

    if not results:
        st.warning(
            "Seçilen maçlarda yeterli istatistik bulunamadı. "
            "Sistem veri uydurmayacak. Sonraki yenilemede tekrar denenecek."
        )
    else:
        for i in range(0, min(SHOW_MATCHES, len(results)), 2):
            cols = st.columns(2)

            for j, (match, result) in enumerate(results[i:i+2]):
                with cols[j]:
                    render_card(match, result)

    st.divider()
    st.caption(
        "GOL RADAR • Tehdit endeksi istatistik tabanlı göreceli puandır. "
        "Gerçek gol olasılığı veya bahis garantisi değildir."
    )

except requests.exceptions.HTTPError as e:
    code = e.response.status_code if e.response is not None else "?"
    st.error(f"API HTTP hatası: {code}")
    st.info("API aboneliğini ve kullanım limitini kontrol et.")

except requests.exceptions.RequestException:
    st.error("API bağlantı hatası. Sonraki yenilemede tekrar denenecek.")

except Exception as e:
    st.error("Bir hata oluştu.")
    st.code(str(e))
