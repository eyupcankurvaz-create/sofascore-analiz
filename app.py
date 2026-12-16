
import math
import streamlit as st
import requests
from streamlit_autorefresh import st_autorefresh

st.set_page_config(
    page_title="Canlı Gol Analiz Merkezi",
    page_icon="⚽",
    layout="centered"
)

API_URL = "https://v3.football.api-sports.io"

st.markdown("""
<style>
.block-container {max-width: 850px; padding-top: 2rem;}
.metric-card {
    background: rgba(128,128,128,0.10);
    padding: 18px;
    border-radius: 14px;
    text-align: center;
    border: 1px solid rgba(128,128,128,0.2);
}
.big-number {font-size: 32px; font-weight: 800;}
.small-label {font-size: 13px; opacity: .75;}
</style>
""", unsafe_allow_html=True)

st.title("⚽ CANLI GOL ANALİZİ")
st.caption("Canlı maçları seç • Gol ihtimallerini incele")

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}

# Sayfayı 60 saniyede bir yenile
st_autorefresh(interval=60000, key="refresh")


@st.cache_data(ttl=45, show_spinner=False)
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


@st.cache_data(ttl=45, show_spinner=False)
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


def stat_value(team, name):
    for item in team.get("statistics", []):
        if item.get("type") == name:
            value = item.get("value")
            if value is None:
                return 0
            if isinstance(value, str):
                value = value.replace("%", "")
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0
    return 0


def poisson_at_least(lam, needed):
    if needed <= 0:
        return 1.0

    below = sum(
        math.exp(-lam) * lam**k / math.factorial(k)
        for k in range(needed)
    )
    return max(0, min(1, 1 - below))


def pct(value):
    return f"%{round(max(0, min(1, value)) * 100)}"


def analyze(home_stats, away_stats, minute, hg, ag):
    # Veriler yalnızca arka planda kullanılır.
    hsot = stat_value(home_stats, "Shots on Goal")
    asot = stat_value(away_stats, "Shots on Goal")

    hshots = stat_value(home_stats, "Total Shots")
    ashots = stat_value(away_stats, "Total Shots")

    hcorners = stat_value(home_stats, "Corner Kicks")
    acorners = stat_value(away_stats, "Corner Kicks")

    hposs = stat_value(home_stats, "Ball Possession")
    aposs = stat_value(away_stats, "Ball Possession")

    hred = stat_value(home_stats, "Red Cards")
    ared = stat_value(away_stats, "Red Cards")

    # Basit hücum gücü göstergesi; gerçek xG değildir.
    home_power = (
        0.75 + hsot * 0.15 + hshots * 0.025
        + hcorners * 0.035
        + max(-0.15, min(0.15, (hposs - 50) / 200))
    )

    away_power = (
        0.75 + asot * 0.15 + ashots * 0.025
        + acorners * 0.035
        + max(-0.15, min(0.15, (aposs - 50) / 200))
    )

    home_power *= max(0.55, 1 - hred * 0.25)
    away_power *= max(0.55, 1 - ared * 0.25)

    home_rate = 0.0105 * home_power
    away_rate = 0.0105 * away_power

    remaining = max(0, 90 - minute)
    if minute >= 90:
        remaining = 5

    total_rate = home_rate + away_rate

    next15_home = 1 - math.exp(-home_rate * min(15, remaining))
    next15_away = 1 - math.exp(-away_rate * min(15, remaining))
    next15_total = 1 - math.exp(-total_rate * min(15, remaining))

    rest_home = 1 - math.exp(-home_rate * remaining)
    rest_away = 1 - math.exp(-away_rate * remaining)
    rest_total = 1 - math.exp(-total_rate * remaining)

    total_goals = hg + ag

    over15 = poisson_at_least(rest_total, max(0, 2 - total_goals))
    over25 = poisson_at_least(rest_total, max(0, 3 - total_goals))
    over35 = poisson_at_least(rest_total, max(0, 4 - total_goals))

    if hg > 0 and ag > 0:
        btts = 1.0
    elif hg > 0:
        btts = rest_away
    elif ag > 0:
        btts = rest_home
    else:
        btts = rest_home * rest_away

    return {
        "home_power": home_power,
        "away_power": away_power,
        "next15_home": next15_home,
        "next15_away": next15_away,
        "next15_total": next15_total,
        "rest_home": rest_home,
        "rest_away": rest_away,
        "rest_total": rest_total,
        "over15": over15,
        "over25": over25,
        "over35": over35,
        "btts": btts,
        "has_shot_data": (hsot + asot + hshots + ashots) > 0
    }


def probability_card(label, value, note=""):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="small-label">{label}</div>
            <div class="big-number">{pct(value)}</div>
            <div class="small-label">{note}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# CANLI MAÇLAR
try:
    matches = get_live_matches()
except requests.exceptions.HTTPError as e:
    st.error(f"API bağlantı hatası: {e}")
    st.stop()
except Exception as e:
    st.error(f"Canlı maçlar alınamadı: {e}")
    st.stop()

if not matches:
    st.warning("Şu anda canlı maç bulunamadı.")
    st.info("Maçlar başladığında burada görünecek.")
    st.stop()

options = {}

for m in matches:
    f = m["fixture"]
    h = m["teams"]["home"]["name"]
    a = m["teams"]["away"]["name"]
    hg = m["goals"]["home"]
    ag = m["goals"]["away"]
    minute = f["status"].get("elapsed") or 0

    label = f"{h}  {hg}-{ag}  {a}  |  {minute}'"
    options[label] = m

selected = st.selectbox("🔴 Canlı maç seç", list(options.keys()))
match = options[selected]

fixture_id = match["fixture"]["id"]
home = match["teams"]["home"]["name"]
away = match["teams"]["away"]["name"]
hg = match["goals"]["home"] or 0
ag = match["goals"]["away"] or 0
minute = match["fixture"]["status"].get("elapsed") or 0

st.divider()

# SKOR
st.markdown(
    f"<div style='text-align:center;font-size:22px;font-weight:bold'>{home}</div>",
    unsafe_allow_html=True
)
st.markdown(
    f"<div style='text-align:center;font-size:48px;font-weight:900'>{hg} - {ag}</div>",
    unsafe_allow_html=True
)
st.markdown(
    f"<div style='text-align:center;font-size:17px'>⏱️ {minute}. dakika</div>",
    unsafe_allow_html=True
)
st.markdown(
    f"<div style='text-align:center;font-size:22px;font-weight:bold'>{away}</div>",
    unsafe_allow_html=True
)

st.divider()

# İSTATİSTİKLERİ ARKA PLANDA AL
try:
    stats = get_statistics(fixture_id)
except Exception:
    stats = []

if len(stats) >= 2:
    home_stats = next(
        (x for x in stats if x["team"]["id"] == match["teams"]["home"]["id"]),
        stats[0]
    )
    away_stats = next(
        (x for x in stats if x["team"]["id"] == match["teams"]["away"]["id"]),
        stats[1]
    )

    result = analyze(home_stats, away_stats, minute, hg, ag)
else:
    result = None

if result:
    st.subheader("⚽ Gol Olasılıkları")

    a, b = st.columns(2)
    with a:
        probability_card(
            "Önümüzdeki 15 dk gol",
            result["next15_total"]
        )
    with b:
        probability_card(
            "Maçın kalanında gol",
            result["rest_total"]
        )

    st.markdown("#### Hangi takım gol atmaya daha yakın?")

    a, b = st.columns(2)
    with a:
        probability_card(home, result["next15_home"], "Sonraki 15 dakika")
    with b:
        probability_card(away, result["next15_away"], "Sonraki 15 dakika")

    if result["home_power"] > result["away_power"] * 1.10:
        st.success(f"📈 Hücum göstergesine göre önde olan: {home}")
    elif result["away_power"] > result["home_power"] * 1.10:
        st.success(f"📈 Hücum göstergesine göre önde olan: {away}")
    else:
        st.info("İki takımın hücum göstergesi birbirine yakın.")

    st.divider()
    st.subheader("🎯 Gol Bahis Tahminleri")

    c1, c2 = st.columns(2)
    with c1:
        probability_card("1.5 ÜST", result["over15"])
        st.write("")
        probability_card("2.5 ÜST", result["over25"])
    with c2:
        probability_card("3.5 ÜST", result["over35"])
        st.write("")
        probability_card("KARŞILIKLI GOL", result["btts"])

    st.divider()
    st.subheader("🧠 Analiz Yorumu")

    if not result["has_shot_data"]:
        st.warning(
            "Bu maçta şut verisi bulunmuyor. Tahminler düşük veri kalitesiyle oluşturuldu."
        )
    elif result["next15_total"] >= 0.35:
        st.success("Model, önümüzdeki 15 dakikada gol ihtimalini görece yüksek buluyor.")
    else:
        st.info("Model, önümüzdeki 15 dakikada gol ihtimalini sınırlı buluyor.")

    if result["home_power"] > result["away_power"]:
        st.write(f"• Hücum göstergesinde {home} önde.")
    elif result["away_power"] > result["home_power"]:
        st.write(f"• Hücum göstergesinde {away} önde.")
    else:
        st.write("• Hücum göstergeleri birbirine yakın.")

    st.caption(
        "Tahminler yaklaşık istatistiksel model çıktısıdır; kesin sonuç veya gerçek xG değildir. "
        "İstatistik verisi eksik olduğunda güvenilirlik düşer."
    )

else:
    st.warning(
        "Bu maç için istatistik verisi gelmedi. Skor ve dakika gösteriliyor; "
        "gol tahmini üretmek için yeterli veri yok."
    )
