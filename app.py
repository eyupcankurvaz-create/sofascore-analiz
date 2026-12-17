
import streamlit as st
import requests
import html
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"
REFRESH = 60
MAX_TEST = 6
MAX_SHOW = 4

# ---------------- TASARIM ----------------

st.markdown("""
<style>
.stApp {background:#080d18;color:#f3f6fc}
.block-container {max-width:1600px;padding-top:1rem}
h1 {color:#45e0a1!important;font-weight:900}
.match-card {
 background:linear-gradient(145deg,#142238,#0d1625);
 border:1px solid #263b55;border-radius:15px;
 padding:15px;margin-bottom:14px;min-height:250px
}
.match-head {
 display:flex;justify-content:space-between;
 color:#9fb1c9;font-size:12px;margin-bottom:13px
}
.teams {
 display:flex;justify-content:space-between;
 align-items:center;gap:8px;font-size:14px;font-weight:800
}
.score {color:#45e0a1;font-size:23px;white-space:nowrap}
.threat {font-size:26px;color:#45e0a1;font-weight:900}
.bar-bg {
 background:#26364b;height:8px;border-radius:10px;
 overflow:hidden;margin:7px 0 12px
}
.bar-fill {
 background:linear-gradient(90deg,#1c9e79,#52e5a6);
 height:8px;border-radius:10px
}
.stat-grid {
 display:grid;grid-template-columns:repeat(3,minmax(0,1fr));
 gap:7px
}
.stat {
 background:#0a1422;padding:8px 5px;border-radius:8px;
 text-align:center;font-size:11px;color:#aebed2
}
.stat b {display:block;color:white;font-size:15px;margin-top:3px}
</style>
""", unsafe_allow_html=True)

st.title("⚽ GOL RADAR")
st.caption("CANLI MAÇ TARAMA • API TESTİ • GOL TEHDİDİ")

# ---------------- API ANAHTARI ----------------

try:
    API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
except Exception:
    API_KEY = ""

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}

# ---------------- API FONKSİYONLARI ----------------

@st.cache_data(ttl=50, show_spinner=False)
def get_live_matches():
    r = requests.get(
        f"{API_URL}/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=25
    )
    r.raise_for_status()
    data = r.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


@st.cache_data(ttl=50, show_spinner=False)
def get_statistics(fixture_id):
    r = requests.get(
        f"{API_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=25
    )
    r.raise_for_status()
    return r.json()


def get_stat(stats, name):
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


# ---------------- ANALİZ ----------------

def analyze(match):
    fixture_id = match["fixture"]["id"]
    home_id = match["teams"]["home"]["id"]
    away_id = match["teams"]["away"]["id"]

    raw = get_statistics(fixture_id)
    response = raw.get("response", [])

    home_stats = None
    away_stats = None

    for team in response:
        tid = team.get("team", {}).get("id")

        if tid == home_id:
            home_stats = team.get("statistics", [])
        elif tid == away_id:
            away_stats = team.get("statistics", [])

    if home_stats is None or away_stats is None:
        return None, raw

    def collect(stats):
        return {
            "shots": get_stat(stats, "Total Shots"),
            "target": get_stat(stats, "Shots on Goal"),
            "corners": get_stat(stats, "Corner Kicks"),
            "possession": get_stat(stats, "Ball Possession"),
            "box": get_stat(stats, "Shots insidebox")
        }

    h = collect(home_stats)
    a = collect(away_stats)

    for key in ["shots", "target", "corners"]:
        if h[key] is None or a[key] is None:
            return None, raw

    if (
        h["shots"] + a["shots"] == 0
        and h["target"] + a["target"] == 0
        and h["corners"] + a["corners"] == 0
    ):
        return None, raw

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

    threat = min(100, round((hp + ap) * 1.15))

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
    }, raw


# ---------------- MAÇ KARTI ----------------

def render_card(match, result):
    fixture = match["fixture"]
    teams = match["teams"]
    league = match["league"]

    h = result["home"]
    a = result["away"]

    hg = match["goals"].get("home") or 0
    ag = match["goals"].get("away") or 0
    total = hg + ag
    next_line = f"{total + 0.5:g} ÜST"

    minute = fixture["status"].get("elapsed")
    minute = f"{minute}'" if minute is not None else "CANLI"

    home = html.escape(teams["home"]["name"])
    away = html.escape(teams["away"]["name"])
    league_name = html.escape(league["name"])
    dominant = html.escape(result["dominant"])

    def display(value):
        return "-" if value is None else f"{value:g}"

    threat = result["threat"]

    card = f"""
    <div class="match-card">
      <div class="match-head">
        <span>{league_name}</span>
        <span style="color:#ffcc66">{minute}</span>
      </div>
      <div class="teams">
        <span>{home}</span>
        <span class="score">{hg} - {ag}</span>
        <span>{away}</span>
      </div>
      <div style="display:flex;justify-content:space-between;
      align-items:center;margin-top:15px">
        <span style="font-size:11px;color:#9fb1c9">
        GOL TEHDİT ENDEKSİ</span>
        <span class="threat">{threat}/100</span>
      </div>
      <div class="bar-bg">
        <div class="bar-fill" style="width:{threat}%"></div>
      </div>
      <div class="stat-grid">
        <div class="stat">Şut<b>{display(h['shots'])} - {display(a['shots'])}</b></div>
        <div class="stat">İsabetli<b>{display(h['target'])} - {display(a['target'])}</b></div>
        <div class="stat">Korner<b>{display(h['corners'])} - {display(a['corners'])}</b></div>
        <div class="stat">Topla oynama<b>{display(h['possession'])} - {display(a['possession'])}</b></div>
        <div class="stat">Ceza sahası şutu<b>{display(h['box'])} - {display(a['box'])}</b></div>
        <div class="stat">Sıradaki çizgi<b>{next_line}</b></div>
      </div>
      <div style="margin-top:12px;font-size:12px;color:#45e0a1">
        Baskılı taraf: <b>{dominant}</b>
      </div>
    </div>
    """

    st.markdown(card, unsafe_allow_html=True)


# ---------------- OTOMATİK YENİLEME ----------------

st_autorefresh(interval=REFRESH * 1000, key="radar_refresh")

c1, c2, c3 = st.columns(3)
c1.metric("Yenileme", "60 saniye")
c2.metric("Gösterilecek", "En iyi 4 maç")
c3.metric("Kaynak", "API-Football")

st.divider()

# ---------------- CANLI MAÇLAR ----------------

try:
    with st.spinner("Canlı maçlar alınıyor..."):
        live = get_live_matches()

    st.subheader("🔥 CANLI MAÇLAR")

    if not live:
        st.warning("Şu anda canlı maç bulunamadı.")
        st.stop()

    eligible = []

    for match in live:
        status = match["fixture"]["status"]["short"]
        minute = match["fixture"]["status"].get("elapsed")

        if status in ["1H", "HT", "2H", "ET", "P"]:
            if minute is None or 5 <= minute <= 110:
                eligible.append(match)

    eligible.sort(
        key=lambda x: x["fixture"]["status"].get("elapsed") or 0,
        reverse=True
    )

    selected = eligible[:MAX_TEST]

    st.caption(
        f"API canlı maç sayısı: {len(live)} • "
        f"İstatistik kontrolü yapılacak: {len(selected)}"
    )

    results = []
    debug_rows = []

    progress = st.progress(0)

    for i, match in enumerate(selected):
        try:
            result, raw = analyze(match)

            api_errors = raw.get("errors")
            api_response = raw.get("response", [])

            debug_rows.append({
                "Maç": (
                    match["teams"]["home"]["name"]
                    + " - "
                    + match["teams"]["away"]["name"]
                ),
                "Fixture ID": match["fixture"]["id"],
                "İstatistik kaydı": len(api_response),
                "API hatası": str(api_errors) if api_errors else "Yok"
            })

            if result is not None:
                results.append((match, result))

        except Exception as e:
            debug_rows.append({
                "Maç": (
                    match["teams"]["home"]["name"]
                    + " - "
                    + match["teams"]["away"]["name"]
                ),
                "Fixture ID": match["fixture"]["id"],
                "İstatistik kaydı": 0,
                "API hatası": str(e)
            })

        progress.progress((i + 1) / len(selected))

    progress.empty()

    results.sort(key=lambda x: x[1]["threat"], reverse=True)

    st.subheader("🏆 EN YÜKSEK GOL TEHDİDİ")

    st.caption(
        f"{len(results)} maçta veri bulundu • "
        f"{len(selected) - len(results)} maçta yeterli veri yok • "
        f"{datetime.now().strftime('%H:%M:%S')}"
    )

    if results:
        for i in range(0, min(MAX_SHOW, len(results)), 2):
            cols = st.columns(2)

            for j, (match, result) in enumerate(results[i:i+2]):
                with cols[j]:
                    render_card(match, result)
    else:
        st.warning("İstatistik verisi bulunan maç bulunamadı.")

    # ---------------- API TEST SONUÇLARI ----------------

    st.divider()

    with st.expander("🔧 API İSTATİSTİK TESTİ - SONUÇLARI AÇ"):
        st.write(
            "Aşağıdaki tablo her maç için API'nin verdiği kayıt "
            "sayısını ve hata mesajını gösterir."
        )
        st.dataframe(debug_rows, use_container_width=True)

        st.info(
            "API anahtarı bu tabloda gösterilmez. "
            "Hata mesajlarını inceleyerek sorunun kaynağını bulacağız."
        )

    st.caption(
        "GOL RADAR • Tehdit endeksi istatistik tabanlı göreceli puandır. "
        "Gerçek gol olasılığı veya bahis garantisi değildir."
    )

except requests.exceptions.HTTPError as e:
    code = e.response.status_code if e.response is not None else "?"
    st.error(f"API HTTP hatası: {code}")

except requests.exceptions.RequestException as e:
    st.error("API bağlantı hatası.")
    st.code(str(e))

except Exception as e:
    st.error("Bir hata oluştu.")
    st.code(str(e))
