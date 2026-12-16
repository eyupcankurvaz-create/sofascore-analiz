
import math
import streamlit as st
import requests
from streamlit_autorefresh import st_autorefresh

# ==========================================
# SAYFA AYARLARI
# ==========================================

st.set_page_config(
    page_title="Canlı Gol Analiz Merkezi",
    page_icon="⚽",
    layout="centered"
)

API_URL = "https://v3.football.api-sports.io"

st.markdown("""
<style>
.block-container {
    max-width: 850px;
    padding-top: 2rem;
}

.metric-card {
    background: rgba(128,128,128,0.10);
    padding: 18px;
    border-radius: 14px;
    border: 1px solid rgba(128,128,128,0.2);
    margin-bottom: 12px;
}

.probability-value {
    font-size: 30px;
    font-weight: 900;
    color: #22c55e;
}

.probability-bar {
    width: 100%;
    height: 15px;
    background: rgba(128,128,128,0.20);
    border-radius: 20px;
    overflow: hidden;
    margin-top: 10px;
    margin-bottom: 8px;
}

.probability-fill {
    height: 100%;
    background: linear-gradient(90deg, #15803d, #4ade80);
    border-radius: 20px;
}

.small-label {
    font-size: 14px;
    opacity: .8;
}

.score {
    font-size: 48px;
    font-weight: 900;
    text-align: center;
}

.team-name {
    font-size: 21px;
    font-weight: bold;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ CANLI GOL ANALİZ MERKEZİ")
st.caption("Canlı maç verileriyle gol olasılığı tahmini")

# ==========================================
# API ANAHTARI
# ==========================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {
    "x-apisports-key": API_KEY
}

st_autorefresh(interval=60000, key="refresh")


# ==========================================
# API VERİLERİ
# ==========================================

@st.cache_data(ttl=45, show_spinner=False)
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


@st.cache_data(ttl=45, show_spinner=False)
def get_statistics(fixture_id):
    response = requests.get(
        f"{API_URL}/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )

    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise Exception(str(data["errors"]))

    return data.get("response", [])


# ==========================================
# İSTATİSTİK OKUMA
# ==========================================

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


# ==========================================
# OLASILIK HESAPLAMA
# ==========================================

def poisson_at_least(lam, needed):

    if needed <= 0:
        return 1.0

    below = sum(
        math.exp(-lam) * lam**k / math.factorial(k)
        for k in range(needed)
    )

    return max(0, min(1, 1 - below))


def analyze(home_stats, away_stats, minute, hg, ag):

    # Ev sahibi istatistikleri
    hsot = stat_value(home_stats, "Shots on Goal")
    hshots = stat_value(home_stats, "Total Shots")
    hcorners = stat_value(home_stats, "Corner Kicks")
    hposs = stat_value(home_stats, "Ball Possession")
    hred = stat_value(home_stats, "Red Cards")

    # Deplasman istatistikleri
    asot = stat_value(away_stats, "Shots on Goal")
    ashots = stat_value(away_stats, "Total Shots")
    acorners = stat_value(away_stats, "Corner Kicks")
    aposs = stat_value(away_stats, "Ball Possession")
    ared = stat_value(away_stats, "Red Cards")

    # Hücum gücü tahmini
    home_power = (
        0.75
        + hsot * 0.15
        + hshots * 0.025
        + hcorners * 0.035
        + max(-0.15, min(0.15, (hposs - 50) / 200))
    )

    away_power = (
        0.75
        + asot * 0.15
        + ashots * 0.025
        + acorners * 0.035
        + max(-0.15, min(0.15, (aposs - 50) / 200))
    )

    # Kırmızı kart etkisi
    home_power *= max(0.55, 1 - hred * 0.25)
    away_power *= max(0.55, 1 - ared * 0.25)

    # Tahmini gol hızları
    home_rate = 0.0105 * home_power
    away_rate = 0.0105 * away_power

    remaining = max(0, 90 - minute)

    if minute >= 90:
        remaining = 5

    total_rate = home_rate + away_rate

    # Önümüzdeki 15 dakika
    next15_home = 1 - math.exp(
        -home_rate * min(15, remaining)
    )

    next15_away = 1 - math.exp(
        -away_rate * min(15, remaining)
    )

    next15_total = 1 - math.exp(
        -total_rate * min(15, remaining)
    )

    # Maçın kalanında
    rest_home = 1 - math.exp(
        -home_rate * remaining
    )

    rest_away = 1 - math.exp(
        -away_rate * remaining
    )

    rest_total = 1 - math.exp(
        -total_rate * remaining
    )

    # Toplam gol tahminleri
    total_goals = hg + ag

    over15 = poisson_at_least(
        rest_total,
        max(0, 2 - total_goals)
    )

    over25 = poisson_at_least(
        rest_total,
        max(0, 3 - total_goals)
    )

    over35 = poisson_at_least(
        rest_total,
        max(0, 4 - total_goals)
    )

    # Karşılıklı gol
    if hg > 0 and ag > 0:
        btts = 1.0
    elif hg > 0:
        btts = rest_away
    elif ag > 0:
        btts = rest_home
    else:
        btts = rest_home * rest_away

    has_data = (
        hsot + asot + hshots + ashots
    ) > 0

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
        "has_data": has_data
    }


# ==========================================
# YEŞİL OLASILIK ÇUBUĞU
# ==========================================

def probability_card(label, value, note=""):

    value = max(0, min(1, value))
    percentage = round(value * 100)

    st.markdown(
        f"""
        <div class="metric-card">

            <div class="small-label">
                {label}
            </div>

            <div class="probability-value">
                %{percentage}
            </div>

            <div class="probability-bar">

                <div class="probability-fill"
                     style="width:{percentage}%">
                </div>

            </div>

            <div class="small-label">
                {note}
            </div>

        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# CANLI MAÇLAR
# ==========================================

try:
    matches = get_live_matches()

except requests.exceptions.HTTPError as e:
    st.error(f"API bağlantı hatası: {e}")
    st.stop()

except Exception as e:
    st.error(f"Maçlar alınamadı: {e}")
    st.stop()


if not matches:

    st.warning("Şu anda canlı maç bulunmuyor.")
    st.info("Maçlar başladığında burada listelenecek.")
    st.stop()


options = {}

for match in matches:

    fixture = match["fixture"]
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]

    hg = match["goals"]["home"]
    ag = match["goals"]["away"]

    minute = fixture["status"].get("elapsed") or 0

    label = (
        f"{home}  {hg}-{ag}  {away}  |  {minute}'"
    )

    options[label] = match


selected = st.selectbox(
    "🔴 Canlı maç seç",
    list(options.keys())
)

match = options[selected]

fixture_id = match["fixture"]["id"]

home = match["teams"]["home"]["name"]
away = match["teams"]["away"]["name"]

hg = match["goals"]["home"] or 0
ag = match["goals"]["away"] or 0

minute = match["fixture"]["status"].get("elapsed") or 0


# ==========================================
# SKOR EKRANI
# ==========================================

st.divider()

st.markdown(
    f"<div class='team-name'>{home}</div>",
    unsafe_allow_html=True
)

st.markdown(
    f"<div class='score'>{hg} - {ag}</div>",
    unsafe_allow_html=True
)

st.markdown(
    f"<div style='text-align:center;font-size:18px'>"
    f"⏱️ {minute}. dakika</div>",
    unsafe_allow_html=True
)

st.markdown(
    f"<div class='team-name'>{away}</div>",
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# İSTATİSTİKLERİ ARKA PLANDA AL
# ==========================================

try:
    stats = get_statistics(fixture_id)
except Exception:
    stats = []


if len(stats) >= 2:

    home_stats = next(
        (
            x for x in stats
            if x["team"]["id"] == match["teams"]["home"]["id"]
        ),
        stats[0]
    )

    away_stats = next(
        (
            x for x in stats
            if x["team"]["id"] == match["teams"]["away"]["id"]
        ),
        stats[1]
    )

    result = analyze(
        home_stats,
        away_stats,
        minute,
        hg,
        ag
    )

else:
    result = None


# ==========================================
# ANALİZ EKRANI
# ==========================================

if result:

    st.subheader("⚽ GOL OLASILIĞI")

    probability_card(
        "Önümüzdeki 15 dakika gol",
        result["next15_total"],
        "En az bir gol olma tahmini"
    )

    probability_card(
        "Maçın kalanında gol",
        result["rest_total"],
        "Maç bitmeden en az bir gol"
    )

    st.divider()

    st.subheader("🥅 Hangi takım gol atmaya daha yakın?")

    probability_card(
        home,
        result["next15_home"],
        "Önümüzdeki 15 dakika gol ihtimali"
    )

    probability_card(
        away,
        result["next15_away"],
        "Önümüzdeki 15 dakika gol ihtimali"
    )

    if result["home_power"] > result["away_power"] * 1.10:

        st.success(
            f"📈 Hücum göstergesine göre daha etkili takım: {home}"
        )

    elif result["away_power"] > result["home_power"] * 1.10:

        st.success(
            f"📈 Hücum göstergesine göre daha etkili takım: {away}"
        )

    else:

        st.info(
            "İki takımın hücum göstergesi birbirine yakın."
        )

    st.divider()

    st.subheader("🎯 GOL BAHİS TAHMİNLERİ")

    probability_card(
        "1.5 ÜST",
        result["over15"],
        "Maç sonuna kadar toplam gol"
    )

    probability_card(
        "2.5 ÜST",
        result["over25"],
        "Maç sonuna kadar toplam gol"
    )

    probability_card(
        "3.5 ÜST",
        result["over35"],
        "Maç sonuna kadar toplam gol"
    )

    probability_card(
        "KARŞILIKLI GOL",
        result["btts"],
        "İki takımın da gol atma ihtimali"
    )

    st.divider()

    st.subheader("🧠 ANALİZ SONUCU")

    if not result["has_data"]:

        st.warning(
            "Bu maçta henüz şut verisi yok. "
            "Tahminler düşük veri kalitesiyle oluşturuldu."
        )

    elif result["next15_total"] >= 0.35:

        st.success(
            "Model önümüzdeki 15 dakikada gol ihtimalini "
            "görece yüksek değerlendiriyor."
        )

    else:

        st.info(
            "Model önümüzdeki 15 dakikada gol ihtimalini "
            "sınırlı değerlendiriyor."
        )

    if result["home_power"] > result["away_power"]:

        st.write(f"• Hücum göstergesinde {home} önde.")

    elif result["away_power"] > result["home_power"]:

        st.write(f"• Hücum göstergesinde {away} önde.")

    else:

        st.write("• İki takımın hücum göstergeleri yakın.")

    st.caption(
        "Olasılıklar yaklaşık model tahminidir. "
        "Gerçek xG, kesin sonuç veya bahis garantisi değildir. "
        "Eksik istatistikler tahmin güvenilirliğini düşürür."
    )

else:

    st.warning(
        "Bu maçın istatistikleri API tarafından gönderilmedi. "
        "Bu nedenle güvenilir gol tahmini üretilemiyor."
    )
