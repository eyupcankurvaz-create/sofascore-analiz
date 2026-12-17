
import streamlit as st
import requests
import time
import html
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from streamlit_autorefresh import st_autorefresh

# ==================================================
# SAYFA AYARLARI
# ==================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH_SECONDS = 60
MAX_WORKERS = 3

st_autorefresh(
    interval=REFRESH_SECONDS * 1000,
    key="gol_radar_refresh"
)

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

# ==================================================
# TASARIM
# ==================================================

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #f2f5fa;
}
.block-container {
    max-width: 1500px;
    padding-top: 1.2rem;
}
h1, h2, h3 {
    color: #f4f7ff;
}
.metric-card {
    background: linear-gradient(135deg,#17243a,#101827);
    border: 1px solid #263852;
    border-radius: 13px;
    padding: 13px;
    margin-bottom: 12px;
    min-height: 205px;
}
.match-title {
    font-size: 15px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 8px;
}
.score {
    font-size: 23px;
    font-weight: 900;
    color: #42df91;
}
.small {
    color: #aebbd0;
    font-size: 11px;
}
.threat {
    font-size: 25px;
    font-weight: 900;
    color: #47df91;
}
.bar {
    background: #26364b;
    height: 7px;
    border-radius: 10px;
    overflow: hidden;
    margin: 7px 0;
}
.bar-inner {
    background: linear-gradient(90deg,#24b879,#b5ed63);
    height: 7px;
    border-radius: 10px;
}
.team {
    color: #dce6f5;
    font-size: 12px;
}
.statline {
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: #bac6d8;
    margin-top: 6px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# API
# ==================================================

def api_get(endpoint, params=None):
    headers = {"x-apisports-key": API_KEY}
    response = requests.get(
        API_URL + endpoint,
        headers=headers,
        params=params,
        timeout=20
    )
    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])

@st.cache_data(ttl=45, show_spinner=False)
def get_live_matches():
    return api_get("/fixtures", {"live": "all"})

@st.cache_data(ttl=90, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_get(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )

# ==================================================
# İSTATİSTİK OKUMA
# ==================================================

def number(value):
    if value is None:
        return None

    try:
        return float(str(value).replace("%", "").replace(",", "."))
    except:
        return None

def read_stats(stats):
    result = {}

    for item in stats:
        name = item.get("type", "")
        value = item.get("value")

        if name:
            result[name.lower()] = number(value)

    return result

def get_value(data, *names):
    for name in names:
        value = data.get(name.lower())
        if value is not None:
            return value
    return None

# ==================================================
# GOL TEHDİDİ ANALİZİ
# ==================================================

def analyze_match(match):
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match.get("goals", {})

    fixture_id = fixture["id"]
    home_name = teams["home"]["name"]
    away_name = teams["away"]["name"]

    stats = get_fixture_stats(fixture_id)

    if not stats or len(stats) < 2:
        return None, "İstatistik kaydı yok"

    home = read_stats(stats[0].get("statistics", []))
    away = read_stats(stats[1].get("statistics", []))

    home_shots = get_value(home, "total shots")
    away_shots = get_value(away, "total shots")

    home_sot = get_value(home, "shots on goal")
    away_sot = get_value(away, "shots on goal")

    home_corners = get_value(home, "corner kicks")
    away_corners = get_value(away, "corner kicks")

    home_poss = get_value(home, "ball possession")
    away_poss = get_value(away, "ball possession")

    home_box = get_value(home, "shots insidebox")
    away_box = get_value(away, "shots insidebox")

    # Temel istatistikler yoksa güvenilir analiz yapma
    if None in (home_shots, away_shots,
                home_sot, away_sot):
        return None, "Temel şut verisi eksik"

    total_shots = home_shots + away_shots
    total_sot = home_sot + away_sot
    total_corners = (home_corners or 0) + (away_corners or 0)

    # Baskı puanı
    pressure_home = (
        home_shots * 1.0 +
        home_sot * 2.5 +
        (home_corners or 0) * 0.8 +
        (home_box or 0) * 1.3
    )

    pressure_away = (
        away_shots * 1.0 +
        away_sot * 2.5 +
        (away_corners or 0) * 0.8 +
        (away_box or 0) * 1.3
    )

    total_pressure = pressure_home + pressure_away

    # Göreceli tehdit endeksi
    threat = min(
        100,
        total_shots * 2 +
        total_sot * 5 +
        total_corners * 1.2 +
        ((home_box or 0) + (away_box or 0)) * 1.5
    )

    if pressure_home > pressure_away * 1.15:
        attacking_team = home_name
    elif pressure_away > pressure_home * 1.15:
        attacking_team = away_name
    else:
        attacking_team = "Dengeli"

    if total_pressure > 0:
        home_share = pressure_home / total_pressure * 100
        away_share = pressure_away / total_pressure * 100
    else:
        home_share = 50
        away_share = 50

    score_home = goals.get("home") or 0
    score_away = goals.get("away") or 0
    total_goals = score_home + score_away

    # Mevcut skora göre sıradaki gol çizgisi
    next_line = total_goals + 0.5

    elapsed = fixture.get("status", {}).get("elapsed") or 0

    return {
        "home": home_name,
        "away": away_name,
        "score_home": score_home,
        "score_away": score_away,
        "minute": elapsed,
        "threat": round(threat),
        "attacking": attacking_team,
        "home_share": round(home_share),
        "away_share": round(away_share),
        "shots": int(total_shots),
        "sot": int(total_sot),
        "corners": int(total_corners),
        "next_line": next_line,
        "league": match.get("league", {}).get("name", ""),
        "fixture_id": fixture_id
    }, None

# ==================================================
# ANA EKRAN
# ==================================================

st.title("⚽ GOL RADAR")
st.caption("CANLI MAÇ TARAMA • GERÇEK İSTATİSTİK • GOL TEHDİDİ")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

try:
    live_matches = get_live_matches()
except Exception as e:
    st.error(f"Canlı maç API hatası: {e}")
    st.stop()

total_matches = len(live_matches)

c1, c2, c3 = st.columns(3)
c1.metric("Canlı maç", total_matches)
c2.metric("Yenileme", "60 saniye")
c3.metric("Kaynak", "API-Football")

st.divider()
st.subheader("🔥 CANLI MAÇLAR")

if total_matches == 0:
    st.info("Şu anda canlı maç bulunamadı.")
    st.stop()

st.write(f"Toplam {total_matches} canlı maç kontrol edilecek.")

results = []
errors = []

progress = st.progress(0)
status_text = st.empty()

# Tüm maçları kontrollü paralel isteklerle tara
with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = {
        executor.submit(analyze_match, match): match
        for match in live_matches
    }

    completed = 0

    for future in as_completed(futures):
        completed += 1
        progress.progress(completed / total_matches)
        status_text.caption(
            f"Maçlar kontrol ediliyor: {completed}/{total_matches}"
        )

        try:
            result, error = future.result()

            if result:
                results.append(result)
            elif error:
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
                "Maç": str(futures[future].get("fixture", {}).get("id")),
                "Durum": str(e)
            })

progress.empty()
status_text.empty()

# ==================================================
# SONUÇLAR
# ==================================================

results.sort(key=lambda x: x["threat"], reverse=True)
top_matches = results[:4]

st.subheader("🏆 EN YÜKSEK GOL TEHDİDİ")

a, b, c = st.columns(3)
a.metric("Analiz edilen", len(results))
b.metric("Veri bulunamayan", len(errors))
c.metric("Gösterilen", len(top_matches))

st.caption(
    "Son kontrol: " + datetime.now().strftime("%H:%M:%S")
)

if not top_matches:
    st.warning(
        "İstatistik verisi bulunan maç bulunamadı. "
        "API canlı maçları buluyor ancak maç istatistikleri henüz gelmiyor."
    )
else:
    columns = st.columns(2)

    for index, match in enumerate(top_matches):
        with columns[index % 2]:
            threat = match["threat"]
            safe_home = html.escape(match["home"])
            safe_away = html.escape(match["away"])
            safe_league = html.escape(match["league"])
            safe_attack = html.escape(match["attacking"])

            card = f"""
            <div class="metric-card">
                <div class="small">{safe_league} • {match['minute']}'</div>
                <div class="match-title">
                    {safe_home} - {safe_away}
                </div>
                <div class="score">
                    {match['score_home']} - {match['score_away']}
                </div>
                <div class="small">GÖRELİ GOL TEHDİDİ</div>
                <div class="threat">{threat}/100</div>
                <div class="bar">
                    <div class="bar-inner" style="width:{threat}%"></div>
                </div>
                <div class="team">
                    Baskılı takım: <b>{safe_attack}</b>
                </div>
                <div class="statline">
                    <span>Şut: {match['shots']}</span>
                    <span>İsabetli: {match['sot']}</span>
                    <span>Korner: {match['corners']}</span>
                </div>
                <div class="statline">
                    <span>Ev sahibi baskı payı: %{match['home_share']}</span>
                    <span>Deplasman: %{match['away_share']}</span>
                </div>
                <div class="small" style="margin-top:9px">
                    Sıradaki gol çizgisi: {match['next_line']} ÜST
                </div>
            </div>
            """
            st.markdown(card, unsafe_allow_html=True)

# ==================================================
# API TEST BÖLÜMÜ
# ==================================================

with st.expander("🔧 API İSTATİSTİK TESTİ - SONUÇLARI AÇ"):
    st.write("Canlı maç sayısı:", total_matches)
    st.write("İstatistik verisi bulunan maç:", len(results))
    st.write("İstatistik verisi bulunamayan maç:", len(errors))

    if errors:
        st.dataframe(errors, use_container_width=True)

    if results:
        st.dataframe(
            [
                {
                    "Maç": x["home"] + " - " + x["away"],
                    "Dakika": x["minute"],
                    "Şut": x["shots"],
                    "İsabetli şut": x["sot"],
                    "Korner": x["corners"],
                    "Tehdit": x["threat"]
                }
                for x in results
            ],
            use_container_width=True
        )

st.divider()
st.caption(
    "GOL RADAR • Tehdit endeksi istatistik tabanlı göreceli puandır. "
    "Gerçek gol olasılığı veya bahis garantisi değildir."
)
