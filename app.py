
import streamlit as st
import requests
import html
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from streamlit_autorefresh import st_autorefresh

# =====================================================
# GOL RADAR - AYARLAR
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH_SECONDS = 60
MAX_WORKERS = 4

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #f1f5fb;
}
.block-container {
    max-width: 1600px;
    padding-top: 1rem;
    padding-bottom: 2rem;
}
header, footer {
    visibility: hidden;
}
h1 {
    font-size: 30px !important;
    font-weight: 900 !important;
}
.metric-card {
    background: linear-gradient(145deg,#17263c,#101827);
    border: 1px solid #2a3d59;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
    min-height: 245px;
    box-shadow: 0 5px 18px rgba(0,0,0,.18);
}
.match-title {
    font-size: 15px;
    font-weight: 800;
    color: #fff;
    margin: 7px 0;
}
.score {
    font-size: 27px;
    font-weight: 900;
    color: #48e39a;
}
.minute {
    color: #9eafc5;
    font-size: 11px;
}
.threat-number {
    font-size: 29px;
    font-weight: 900;
    color: #49df98;
}
.threat-label {
    color: #c7d4e6;
    font-size: 12px;
    font-weight: 700;
}
.bar {
    height: 7px;
    background: #2a3b51;
    border-radius: 10px;
    overflow: hidden;
    margin: 8px 0;
}
.bar-inner {
    height: 7px;
    background: linear-gradient(90deg,#16a76b,#a9ed65);
    border-radius: 10px;
}
.stats {
    display: flex;
    justify-content: space-between;
    gap: 5px;
    margin-top: 12px;
}
.stat {
    background: #1d2c42;
    border-radius: 8px;
    padding: 7px 5px;
    flex: 1;
    text-align: center;
}
.stat b {
    display: block;
    font-size: 15px;
    color: #fff;
}
.stat span {
    font-size: 10px;
    color: #aabbd0;
}
.pressure {
    font-size: 12px;
    color: #c4d1e3;
    margin-top: 9px;
}
.goal-line {
    margin-top: 11px;
    padding: 8px;
    background: #1c3040;
    border-radius: 8px;
    font-size: 12px;
    color: #8ce9b5;
    font-weight: 700;
}
.top-label {
    color: #f4c76b;
    font-size: 10px;
    font-weight: 900;
    letter-spacing: 1px;
}
div[data-testid="stMetric"] {
    background: #111d2d;
    padding: 10px;
    border-radius: 10px;
    border: 1px solid #263a53;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API FONKSİYONLARI
# =====================================================

def api_get(endpoint, params=None):
    headers = {"x-apisports-key": API_KEY}

    response = requests.get(
        API_URL + endpoint,
        headers=headers,
        params=params,
        timeout=25
    )

    try:
        data = response.json()
    except Exception:
        data = {}

    if response.status_code != 200:
        raise Exception(
            f"HTTP {response.status_code}: "
            f"{data.get('errors', response.text[:200])}"
        )

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])

@st.cache_data(ttl=55, show_spinner=False)
def get_live_matches():
    return api_get("/fixtures", {"live": "all"})

@st.cache_data(ttl=55, show_spinner=False)
def get_match_statistics(fixture_id):
    return api_get(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )

# =====================================================
# VERİ OKUMA
# =====================================================

def to_number(value):
    if value is None:
        return None

    try:
        return float(
            str(value).replace("%", "").replace(",", ".")
        )
    except Exception:
        return None

def read_team_statistics(items):
    result = {}

    for item in items:
        key = str(item.get("type", "")).strip().lower()
        result[key] = to_number(item.get("value"))

    return result

def get_stat(data, *names):
    for name in names:
        value = data.get(name.lower())
        if value is not None:
            return value
    return 0

# =====================================================
# MAÇ ANALİZİ
# =====================================================

def analyze_match(match):
    fixture = match.get("fixture", {})
    teams = match.get("teams", {})
    goals = match.get("goals", {})

    fixture_id = fixture.get("id")
    if not fixture_id:
        return None, "Fixture ID bulunamadı"

    stats_response = get_match_statistics(fixture_id)

    if not stats_response or len(stats_response) < 2:
        return None, "İstatistik kaydı yok"

    home_stats = read_team_statistics(
        stats_response[0].get("statistics", [])
    )
    away_stats = read_team_statistics(
        stats_response[1].get("statistics", [])
    )

    # İstatistikler
    hs = get_stat(home_stats, "total shots")
    ass = get_stat(away_stats, "total shots")

    hsot = get_stat(home_stats, "shots on goal")
    asot = get_stat(away_stats, "shots on goal")

    hc = get_stat(home_stats, "corner kicks")
    ac = get_stat(away_stats, "corner kicks")

    hbox = get_stat(home_stats, "shots insidebox")
    abox = get_stat(away_stats, "shots insidebox")

    hsaves = get_stat(home_stats, "goalkeeper saves")
    asaves = get_stat(away_stats, "goalkeeper saves")

    # Temel şut verileri yoksa puan üretme
    if (
        home_stats.get("total shots") is None
        or away_stats.get("total shots") is None
        or home_stats.get("shots on goal") is None
        or away_stats.get("shots on goal") is None
    ):
        return None, "Temel şut verileri eksik"

    total_shots = hs + ass
    total_sot = hsot + asot
    total_corners = hc + ac
    total_box = hbox + abox
    total_saves = hsaves + asaves

    # Takımların baskı puanı
    home_pressure = (
        hs * 1.0 +
        hsot * 3.0 +
        hc * 1.5 +
        hbox * 1.5
    )

    away_pressure = (
        ass * 1.0 +
        asot * 3.0 +
        ac * 1.5 +
        abox * 1.5
    )

    total_pressure = home_pressure + away_pressure

    # Maç hareketlilik puanı
    activity_raw = (
        total_shots * 1.5 +
        total_sot * 4.0 +
        total_corners * 2.0 +
        total_box * 1.5 +
        total_saves * 0.7
    )

    activity = min(100, round(activity_raw * 1.25))

    # Baskılı takım
    if home_pressure > away_pressure * 1.15:
        attacking = teams["home"]["name"]
    elif away_pressure > home_pressure * 1.15:
        attacking = teams["away"]["name"]
    else:
        attacking = "Dengeli"

    if total_pressure > 0:
        home_share = round(home_pressure / total_pressure * 100)
        away_share = 100 - home_share
    else:
        home_share = 50
        away_share = 50

    # Gol tehdidi seviyesi
    if activity >= 75 and total_sot >= 6:
        threat = "ÇOK YÜKSEK"
    elif activity >= 55 and total_sot >= 4:
        threat = "YÜKSEK"
    elif activity >= 35:
        threat = "ORTA"
    else:
        threat = "DÜŞÜK"

    home_goals = goals.get("home") or 0
    away_goals = goals.get("away") or 0
    total_goals = home_goals + away_goals

    elapsed = fixture.get("status", {}).get("elapsed") or 0

    return {
        "id": fixture_id,
        "home": teams["home"]["name"],
        "away": teams["away"]["name"],
        "home_goals": home_goals,
        "away_goals": away_goals,
        "minute": elapsed,
        "league": match.get("league", {}).get("name", ""),
        "activity": activity,
        "threat": threat,
        "attacking": attacking,
        "home_share": home_share,
        "away_share": away_share,
        "shots": int(total_shots),
        "sot": int(total_sot),
        "corners": int(total_corners),
        "box": int(total_box),
        "next_line": total_goals + 0.5
    }, None

# =====================================================
# MAİN EKRAN
# =====================================================

st.title("⚽ GOL RADAR")
st.caption(
    "CANLI MAÇ TARAMA  •  HAREKETLİLİK ANALİZİ  •  GOL TEHDİDİ"
)

if not API_KEY:
    st.error(
        "API anahtarı bulunamadı. "
        "Streamlit Secrets içindeki API_FOOTBALL_KEY ayarını kontrol et."
    )
    st.stop()

try:
    live_matches = get_live_matches()
except Exception as e:
    st.error(f"Canlı maç API hatası: {e}")
    st.stop()

total_live = len(live_matches)

# Üst bilgiler
col1, col2, col3, col4 = st.columns(4)
col1.metric("🔴 Canlı maç", total_live)
col2.metric("🔄 Yenileme", "60 saniye")
col3.metric("🏆 Gösterilecek", "En iyi 4")
col4.metric("📡 Veri kaynağı", "API-Football")

st.divider()
st.subheader("🔥 ŞU ANIN EN HAREKETLİ MAÇLARI")

if total_live == 0:
    st.info("Şu anda canlı maç bulunmuyor.")
    st.stop()

results = []
errors = []

progress = st.progress(0)
status = st.empty()

# Bütün canlı maçları tara
with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = {
        executor.submit(analyze_match, match): match
        for match in live_matches
    }

    completed = 0

    for future in as_completed(futures):
        completed += 1
        progress.progress(completed / total_live)

        status.caption(
            f"Canlı maçlar taranıyor: {completed}/{total_live}"
        )

        try:
            result, error = future.result()

            if result:
                results.append(result)
            else:
                errors.append({
                    "Maç": (
                        futures[future]["teams"]["home"]["name"]
                        + " - " +
                        futures[future]["teams"]["away"]["name"]
                    ),
                    "Durum": error
                })

        except Exception as e:
            errors.append({
                "Maç": str(
                    futures[future].get("fixture", {}).get("id")
                ),
                "Durum": str(e)
            })

progress.empty()
status.empty()

# Hareketliliğe göre sırala
results.sort(
    key=lambda x: x["activity"],
    reverse=True
)

top_four = results[:4]

# =====================================================
# EN İYİ 4 MAÇ
# =====================================================

x1, x2, x3 = st.columns(3)
x1.metric("Analiz edilebilen maç", len(results))
x2.metric("Verisi eksik maç", len(errors))
x3.metric("Ekrana gelen maç", len(top_four))

st.caption(
    "Son tarama: " + datetime.now().strftime("%H:%M:%S")
)

if not top_four:
    st.warning(
        "Şu anda istatistikleri alınabilen canlı maç bulunamadı. "
        "Canlı maçlar listeleniyor ancak gol tehdidi için gerekli "
        "istatistikler API tarafından sağlanmıyor."
    )

else:
    columns = st.columns(2)

    for i, match in enumerate(top_four):
        with columns[i % 2]:

            threat_color = (
                "#49e39a" if match["activity"] >= 55
                else "#f4c76b" if match["activity"] >= 35
                else "#aabbd0"
            )

            safe_home = html.escape(match["home"])
            safe_away = html.escape(match["away"])
            safe_league = html.escape(match["league"])
            safe_attack = html.escape(match["attacking"])

            card = f"""
            <div class="metric-card">
                <div class="top-label">#{i+1} • EN HAREKETLİ MAÇ</div>
                <div class="minute">
                    {safe_league} &nbsp; | &nbsp; {match['minute']}. dakika
                </div>

                <div class="match-title">
                    {safe_home} - {safe_away}
                </div>

                <div class="score">
                    {match['home_goals']} - {match['away_goals']}
                </div>

                <div class="threat-label">
                    MAÇ HAREKETLİLİK PUANI
                </div>

                <div class="threat-number"
                     style="color:{threat_color}">
                    {match['activity']}/100
                </div>

                <div class="bar">
                    <div class="bar-inner"
                         style="width:{match['activity']}%">
                    </div>
                </div>

                <div class="pressure">
                    🔥 Gol tehdidi: <b>{match['threat']}</b>
                </div>

                <div class="pressure">
                    ⚡ Baskılı takım: <b>{safe_attack}</b>
                </div>

                <div class="stats">
                    <div class="stat">
                        <b>{match['shots']}</b>
                        <span>Toplam şut</span>
                    </div>
                    <div class="stat">
                        <b>{match['sot']}</b>
                        <span>İsabetli şut</span>
                    </div>
                    <div class="stat">
                        <b>{match['corners']}</b>
                        <span>Korner</span>
                    </div>
                    <div class="stat">
                        <b>{match['box']}</b>
                        <span>Ceza sahası şutu</span>
                    </div>
                </div>

                <div class="pressure">
                    Ev sahibi baskı payı: %{match['home_share']}
                    &nbsp; | &nbsp;
                    Deplasman: %{match['away_share']}
                </div>

                <div class="goal-line">
                    🎯 Sıradaki gol çizgisi:
                    {match['next_line']} ÜST
                </div>
            </div>
            """

            st.markdown(card, unsafe_allow_html=True)

# =====================================================
# API TESTİ
# =====================================================

with st.expander("🔧 TARAMA VE API TEST DETAYLARI"):

    st.write("Toplam canlı maç:", total_live)
    st.write("İstatistik alınan maç:", len(results))
    st.write("İstatistik alınamayan maç:", len(errors))

    if errors:
        st.dataframe(
            errors,
            use_container_width=True,
            hide_index=True
        )

    if results:
        st.dataframe(
            [
                {
                    "Maç": x["home"] + " - " + x["away"],
                    "Dakika": x["minute"],
                    "Hareketlilik": x["activity"],
                    "Gol tehdidi": x["threat"],
                    "Baskılı takım": x["attacking"],
                    "Şut": x["shots"],
                    "İsabetli şut": x["sot"],
                    "Korner": x["corners"]
                }
                for x in results
            ],
            use_container_width=True,
            hide_index=True
        )

st.divider()

st.caption(
    "GOL RADAR • Hareketlilik ve gol tehdidi puanları "
    "mevcut maç istatistiklerinden hesaplanan tahmini göstergelerdir. "
    "Gerçek gol olasılığı veya bahis garantisi değildir."
)
