
import math
import streamlit as st
import requests
import pandas as pd
from streamlit_autorefresh import st_autorefresh

# --------------------------------------------------
# SAYFA AYARLARI
# --------------------------------------------------
st.set_page_config(
    page_title="Canlı Maç Analiz Merkezi",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"

st.title("⚽ Canlı Maç Analiz Merkezi")
st.caption("Canlı maç verileri • İstatistikler • Tahmini gol olasılıkları")

# API anahtarı Streamlit Secrets içinden okunur.
try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit → Settings → Secrets bölümünü kontrol et.")
    st.stop()

HEADERS = {"x-apisports-key": API_KEY}


# --------------------------------------------------
# API İSTEKLERİ
# --------------------------------------------------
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
        raise Exception(str(data["errors"]))

    return data.get("response", [])


# --------------------------------------------------
# İSTATİSTİKLERİ DÜZENLE
# --------------------------------------------------
def read_stat(team_data, stat_name):
    for item in team_data.get("statistics", []):
        if item.get("type") == stat_name:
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


def poisson_probability_at_least(lam, goals_needed):
    """Poisson dağılımına göre en az goals_needed gol olasılığı."""
    if goals_needed <= 0:
        return 1.0

    probability_below = 0.0
    for k in range(goals_needed):
        probability_below += (
            math.exp(-lam) * (lam ** k) / math.factorial(k)
        )
    return max(0.0, min(1.0, 1.0 - probability_below))


def percent(value):
    return f"%{max(0, min(100, round(value * 100)))}"


# --------------------------------------------------
# TAHMİN MODELİ
# --------------------------------------------------
def calculate_predictions(home_stats, away_stats, minute, home_goals, away_goals):
    home_sot = read_stat(home_stats, "Shots on Goal")
    away_sot = read_stat(away_stats, "Shots on Goal")

    home_shots = read_stat(home_stats, "Total Shots")
    away_shots = read_stat(away_stats, "Total Shots")

    home_corners = read_stat(home_stats, "Corner Kicks")
    away_corners = read_stat(away_stats, "Corner Kicks")

    home_possession = read_stat(home_stats, "Ball Possession")
    away_possession = read_stat(away_stats, "Ball Possession")

    home_red = read_stat(home_stats, "Red Cards")
    away_red = read_stat(away_stats, "Red Cards")

    # Hücum yoğunluğu: gerçek xG değildir, istatistiklerden türetilen
    # basit bir tahmin göstergesidir.
    home_attack = (
        0.75
        + home_sot * 0.15
        + home_shots * 0.025
        + home_corners * 0.035
        + max(-0.15, min(0.15, (home_possession - 50) / 200))
    )

    away_attack = (
        0.75
        + away_sot * 0.15
        + away_shots * 0.025
        + away_corners * 0.035
        + max(-0.15, min(0.15, (away_possession - 50) / 200))
    )

    # Kırmızı kartın takım hücum gücüne yaklaşık etkisi.
    home_attack *= max(0.55, 1 - home_red * 0.25)
    away_attack *= max(0.55, 1 - away_red * 0.25)

    # Her takım için tahmini dakika başına gol hızı.
    home_rate = 0.0105 * home_attack
    away_rate = 0.0105 * away_attack

    remaining = max(0, 90 - minute)

    # Uzatma dakikaları için küçük ek süre.
    if minute >= 90:
        remaining = 5

    next15_home = 1 - math.exp(-home_rate * min(15, remaining))
    next15_away = 1 - math.exp(-away_rate * min(15, remaining))

    remaining_home = 1 - math.exp(-home_rate * remaining)
    remaining_away = 1 - math.exp(-away_rate * remaining)

    total_rate = home_rate + away_rate
    next15_total = 1 - math.exp(-total_rate * min(15, remaining))
    remaining_total = 1 - math.exp(-total_rate * remaining)

    current_total = home_goals + away_goals

    over15 = poisson_probability_at_least(
        remaining_total, max(0, 2 - current_total)
    )
    over25 = poisson_probability_at_least(
        remaining_total, max(0, 3 - current_total)
    )
    over35 = poisson_probability_at_least(
        remaining_total, max(0, 4 - current_total)
    )

    if home_goals > 0 and away_goals > 0:
        btts = 1.0
    elif home_goals > 0:
        btts = remaining_away
    elif away_goals > 0:
        btts = remaining_home
    else:
        btts = remaining_home * remaining_away

    if home_rate + away_rate > 0:
        home_next_share = home_rate / (home_rate + away_rate)
        away_next_share = away_rate / (home_rate + away_rate)
    else:
        home_next_share = 0.5
        away_next_share = 0.5

    return {
        "home_sot": home_sot,
        "away_sot": away_sot,
        "home_shots": home_shots,
        "away_shots": away_shots,
        "home_corners": home_corners,
        "away_corners": away_corners,
        "home_possession": home_possession,
        "away_possession": away_possession,
        "home_attack": home_attack,
        "away_attack": away_attack,
        "next15_home": next15_home,
        "next15_away": next15_away,
        "next15_total": next15_total,
        "remaining_home": remaining_home,
        "remaining_away": remaining_away,
        "remaining_total": remaining_total,
        "over15": over15,
        "over25": over25,
        "over35": over35,
        "btts": btts,
        "home_next_share": home_next_share,
        "away_next_share": away_next_share
    }


# --------------------------------------------------
# CANLI MAÇLARI GETİR
# --------------------------------------------------
st_autorefresh(interval=60000, key="live_refresh")

try:
    matches = get_live_matches()
except requests.exceptions.HTTPError as e:
    st.error(f"API HTTP hatası: {e}")
    st.info("API anahtarını, abonelik durumunu ve günlük istek limitini kontrol et.")
    st.stop()
except Exception as e:
    st.error(f"Veri alınamadı: {e}")
    st.stop()

if not matches:
    st.warning("Şu anda API'de canlı maç görünmüyor.")
    st.info("Maçlar başladığında burada listelenecek. Sayfa yaklaşık 60 saniyede bir yenilenir.")
    st.stop()

match_options = {}

for match in matches:
    fixture = match["fixture"]
    teams = match["teams"]
    goals = match["goals"]
    league = match["league"]

    home = teams["home"]["name"]
    away = teams["away"]["name"]
    minute = fixture["status"].get("elapsed") or 0
    score = f'{goals["home"]} - {goals["away"]}'
    status = fixture["status"].get("long", "Canlı")

    label = (
        f'{home} {score} {away} | {minute}. dk | '
        f'{league["name"]} | {status}'
    )
    match_options[label] = match

selected_label = st.selectbox(
    "Analiz etmek istediğin canlı maçı seç:",
    list(match_options.keys())
)

selected_match = match_options[selected_label]

fixture_id = selected_match["fixture"]["id"]
minute = selected_match["fixture"]["status"].get("elapsed") or 0

home_team = selected_match["teams"]["home"]["name"]
away_team = selected_match["teams"]["away"]["name"]

home_goals = selected_match["goals"]["home"] or 0
away_goals = selected_match["goals"]["away"] or 0

# --------------------------------------------------
# MAÇ BAŞLIĞI
# --------------------------------------------------
st.divider()

col1, col2, col3 = st.columns([2, 1, 2])

with col1:
    st.subheader(home_team)

with col2:
    st.markdown(
        f"<h2 style='text-align:center'>{home_goals} - {away_goals}</h2>",
        unsafe_allow_html=True
    )
    st.markdown(
        f"<p style='text-align:center'>⏱️ {minute}. dakika</p>",
        unsafe_allow_html=True
    )

with col3:
    st.subheader(away_team)

st.caption(
    f'{selected_match["league"]["name"]} • '
    f'{selected_match["fixture"]["status"]["long"]}'
)

# --------------------------------------------------
# MAÇ İSTATİSTİKLERİ
# --------------------------------------------------
try:
    statistics = get_match_statistics(fixture_id)
except Exception as e:
    st.error(f"Maç istatistikleri alınamadı: {e}")
    st.info("Bu lig veya maç için istatistik kapsamı bulunmuyor olabilir.")
    st.stop()

if len(statistics) < 2:
    st.warning("Bu maç için henüz yeterli istatistik verisi gelmedi.")
    st.stop()

home_stats = next(
    (x for x in statistics if x["team"]["id"] == selected_match["teams"]["home"]["id"]),
    statistics[0]
)
away_stats = next(
    (x for x in statistics if x["team"]["id"] == selected_match["teams"]["away"]["id"]),
    statistics[1]
)

prediction = calculate_predictions(
    home_stats,
    away_stats,
    minute,
    home_goals,
    away_goals
)

# --------------------------------------------------
# İSTATİSTİK TABLOSU
# --------------------------------------------------
st.subheader("📊 Maç İstatistikleri")

stat_rows = [
    ("Toplam şut", "Total Shots"),
    ("İsabetli şut", "Shots on Goal"),
    ("İsabetsiz şut", "Shots off Goal"),
    ("Korner", "Corner Kicks"),
    ("Topa sahip olma", "Ball Possession"),
    ("Kaleci kurtarışı", "Goalkeeper Saves"),
    ("Kırmızı kart", "Red Cards"),
]

table_data = []

for label, api_name in stat_rows:
    h = read_stat(home_stats, api_name)
    a = read_stat(away_stats, api_name)

    if api_name == "Ball Possession":
        h = f"%{h:g}"
        a = f"%{a:g}"
    else:
        h = int(h)
        a = int(a)

    table_data.append({
        home_team: h,
        "İstatistik": label,
        away_team: a
    })

st.dataframe(
    pd.DataFrame(table_data),
    use_container_width=True,
    hide_index=True
)

# --------------------------------------------------
# HÜCUM / BASKI GÖSTERGESİ
# --------------------------------------------------
st.subheader("🔥 Hücum ve Baskı Göstergesi")

home_power = prediction["home_attack"]
away_power = prediction["away_attack"]
power_total = home_power + away_power

if power_total > 0:
    home_power_pct = home_power / power_total * 100
    away_power_pct = away_power / power_total * 100
else:
    home_power_pct = away_power_pct = 50

p1, p2 = st.columns(2)

with p1:
    st.metric(home_team, f"%{home_power_pct:.0f} hücum payı")
    st.progress(min(1.0, home_power_pct / 100))

with p2:
    st.metric(away_team, f"%{away_power_pct:.0f} hücum payı")
    st.progress(min(1.0, away_power_pct / 100))

if home_power_pct > away_power_pct + 5:
    st.success(f"Şu an istatistiklere göre daha etkili taraf: {home_team}")
elif away_power_pct > home_power_pct + 5:
    st.success(f"Şu an istatistiklere göre daha etkili taraf: {away_team}")
else:
    st.info("İki takımın hücum göstergeleri birbirine yakın.")

# --------------------------------------------------
# GOL OLASILIKLARI
# --------------------------------------------------
st.divider()
st.subheader("⚽ Tahmini Gol Olasılıkları")

st.caption(
    "Bunlar canlı istatistiklerden türetilen yaklaşık model tahminleridir; "
    "bahis oranı, kesin sonuç veya gerçek xG değildir."
)

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("Önümüzdeki 15 dk gol", percent(prediction["next15_total"]))

with c2:
    st.metric("Maçın kalanında gol", percent(prediction["remaining_total"]))

with c3:
    st.metric("Karşılıklı gol (maç sonu)", percent(prediction["btts"]))

st.markdown("#### Önümüzdeki 15 dakikada gol atma tahmini")

g1, g2 = st.columns(2)

with g1:
    st.metric(home_team, percent(prediction["next15_home"]))

with g2:
    st.metric(away_team, percent(prediction["next15_away"]))

st.markdown("#### Maçın kalanında takımın gol atma tahmini")

r1, r2 = st.columns(2)

with r1:
    st.metric(home_team, percent(prediction["remaining_home"]))

with r2:
    st.metric(away_team, percent(prediction["remaining_away"]))

st.markdown("#### Toplam gol bahisleri için model tahmini")

o1, o2, o3 = st.columns(3)

with o1:
    st.metric("1.5 ÜST", percent(prediction["over15"]))

with o2:
    st.metric("2.5 ÜST", percent(prediction["over25"]))

with o3:
    st.metric("3.5 ÜST", percent(prediction["over35"]))

# --------------------------------------------------
# VERİ KALİTESİ VE UYARILAR
# --------------------------------------------------
st.divider()
st.subheader("ℹ️ Analiz notları")

total_shots = prediction["home_shots"] + prediction["away_shots"]
total_sot = prediction["home_sot"] + prediction["away_sot"]

if total_shots == 0 and total_sot == 0:
    st.warning("Henüz şut verisi yok. Gol tahminleri güvenilir kabul edilmemeli.")
elif total_shots < 5:
    st.warning("Şut sayısı düşük. Tahminler için henüz sınırlı veri var.")
else:
    st.info("Şut verisi mevcut. Tahminler yine de yaklaşık model çıktısıdır.")

st.write(
    "- API'nin maç için sağlamadığı istatistikler sıfır görünebilir.\n"
    "- xG bu sürümde hesaplanmıyor; gerçek xG verisi ayrıca sağlanırsa eklenebilir.\n"
    "- Baskı göstergesi gerçek saha konumu veya tehlikeli atak verisi değildir.\n"
    "- Olasılıklar garanti değildir; maçın kalan süresi ve mevcut istatistiklere dayalı yaklaşık tahminlerdir."
)

st.caption("Veriler API-Football üzerinden alınır. Sayfa yaklaşık 60 saniyede bir yenilenir.")

streamlit
requests
pandas
streamlit-autorefresh
