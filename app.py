
import streamlit as st
import requests
import os
from datetime import datetime

# --------------------------------------------------
# SAYFA AYARLARI
# --------------------------------------------------
st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://footballdata.io/api/v1"

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Footballdata.io • Canlı maç takibi ve gol tehdidi değerlendirmesi")

# --------------------------------------------------
# API ANAHTARI
# --------------------------------------------------
try:
    API_KEY = st.secrets["FOOTBALLDATA_API_KEY"]
except Exception:
    API_KEY = os.getenv("FOOTBALLDATA_API_KEY", "")

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info(
        'Streamlit Cloud → Settings → Secrets bölümüne şu satırı ekle:\n\n'
        'FOOTBALLDATA_API_KEY = "API_ANAHTARIN"'
    )
    st.stop()

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}

# --------------------------------------------------
# API İSTEĞİ
# --------------------------------------------------
def api_get(endpoint):
    url = BASE_URL + endpoint

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )

        if response.status_code == 401:
            return None, "API anahtarı geçersiz veya tanınmıyor."

        if response.status_code == 403:
            return None, "API anahtarı pasif veya bu veriye erişim izni yok."

        if response.status_code == 429:
            return None, "API aylık istek kotası dolmuş."

        response.raise_for_status()
        result = response.json()

        if result.get("success") is False:
            error = result.get("error", {})
            return None, error.get("message", "API hata döndürdü.")

        return result.get("data", result), None

    except requests.exceptions.Timeout:
        return None, "API zaman aşımına uğradı. Tekrar dene."

    except requests.exceptions.RequestException as e:
        return None, f"Bağlantı hatası: {e}"

    except Exception as e:
        return None, f"Veri okunamadı: {e}"


# --------------------------------------------------
# CANLI MAÇLARI AL
# --------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def get_live_matches():
    return api_get("/fixtures/live")


# --------------------------------------------------
# MAÇ İSTATİSTİKLERİ
# --------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def get_match_stats(match_id):
    return api_get(f"/matches/{match_id}/stats")


# --------------------------------------------------
# VERİ OKUMA YARDIMCILARI
# --------------------------------------------------
def get_nested(data, *keys, default=None):
    current = data

    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)

    return current if current is not None else default


def team_stat(stats, stat_names, side):
    """
    API'nin farklı istatistik isimlendirmelerini destekler.
    Örnek:
    shots.home
    shots.home_total
    shots_on_target.away
    """

    if not isinstance(stats, dict):
        return 0

    for name in stat_names:
        value = stats.get(name)

        if not isinstance(value, dict):
            continue

        possible_keys = [
            side,
            f"{side}_total",
            f"{side}_value"
        ]

        for key in possible_keys:
            number = value.get(key)

            if number is not None:
                try:
                    return float(number)
                except (ValueError, TypeError):
                    pass

    return 0


def team_name(match, side):
    team = match.get(f"{side}_team", {})

    if isinstance(team, dict):
        return (
            team.get("team_name")
            or team.get("name")
            or side
        )

    return str(team)


def match_list(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ["matches", "fixtures", "data"]:
            value = data.get(key)
            if isinstance(value, list):
                return value

    return []


# --------------------------------------------------
# BASKI VE GOL TEHDİDİ HESABI
# --------------------------------------------------
def calculate_analysis(stats):
    if not isinstance(stats, dict):
        stats = {}

    home = {}
    away = {}

    stat_groups = {
        "Şut": ["shots", "total_shots"],
        "İsabetli şut": [
            "shots_on_target",
            "on_target",
            "shots_on_goal"
        ],
        "Korner": ["corners"],
        "Tehlikeli atak": [
            "dangerous_attacks",
            "dangerous_attack"
        ],
        "Topa sahip olma": ["possession"],
        "xG": ["xg", "expected_goals"]
    }

    for label, names in stat_groups.items():
        home[label] = team_stat(stats, names, "home")
        away[label] = team_stat(stats, names, "away")

    # Baskı puanı: şut, isabetli şut, korner,
    # tehlikeli atak ve topa sahip olma katkıları.
    def pressure_score(team):
        return (
            team["Şut"] * 1.5
            + team["İsabetli şut"] * 3.5
            + team["Korner"] * 1.8
            + team["Tehlikeli atak"] * 0.25
            + team["Topa sahip olma"] * 0.12
            + team["xG"] * 12
        )

    home_score = pressure_score(home)
    away_score = pressure_score(away)

    total = home_score + away_score

    if total <= 0:
        home_percent = 50
        away_percent = 50
    else:
        difference = (home_score - away_score) / total
        home_percent = round(
            max(20, min(80, 50 + difference * 30))
        )
        away_percent = 100 - home_percent

    return home, away, home_percent, away_percent


# --------------------------------------------------
# CANLI MAÇ LİSTESİ
# --------------------------------------------------
col1, col2 = st.columns([3, 1])

with col1:
    st.subheader("🟢 Canlı maçlar")

with col2:
    if st.button("🔄 Maçları yenile", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

live_data, live_error = get_live_matches()

if live_error:
    st.error(live_error)
    st.stop()

matches = match_list(live_data)

if not matches:
    st.warning("Şu anda API tarafından canlı maç döndürülmüyor.")
    st.info(
        "SofaScore'da maç görmen, bu API'nin de aynı maçı "
        "sağladığı anlamına gelmez. Lig ve veri kapsamı değişebilir."
    )
    st.stop()

st.success(f"API'de bulunan canlı maç: {len(matches)}")

# --------------------------------------------------
# MAÇ SEÇİMİ
# --------------------------------------------------
options = {}

for match in matches:
    if not isinstance(match, dict):
        continue

    match_id = match.get("match_id") or match.get("id")

    if match_id is None:
        continue

    home = team_name(match, "home")
    away = team_name(match, "away")

    league_data = match.get("league", {})
    league = (
        league_data.get("name", "Lig bilgisi yok")
        if isinstance(league_data, dict)
        else str(league_data)
    )

    score = match.get("score", {})
    if not isinstance(score, dict):
        score = {}

    home_score = score.get("home")
    away_score = score.get("away")

    if home_score is None:
        home_score = "-"

    if away_score is None:
        away_score = "-"

    minute = match.get("minute") or match.get("status") or "Canlı"

    label = (
        f"{home} {home_score} - {away_score} {away} "
        f"| {minute} | {league}"
    )

    options[label] = (match_id, match)

if not options:
    st.warning("Canlı maç listesinde seçilebilir maç bulunamadı.")
    st.stop()

selected_label = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(options.keys())
)

match_id, selected_match = options[selected_label]

# --------------------------------------------------
# MAÇ BİLGİLERİ
# --------------------------------------------------
home_team = team_name(selected_match, "home")
away_team = team_name(selected_match, "away")

score = selected_match.get("score", {})
if not isinstance(score, dict):
    score = {}

home_score = score.get("home", "-")
away_score = score.get("away", "-")
minute = selected_match.get("minute") or "Dakika bilgisi yok"

st.divider()

st.markdown(
    f"<h2 style='text-align:center'>{home_team} "
    f"<span style='color:#16a34a'>{home_score} - "
    f"{away_score}</span> {away_team}</h2>",
    unsafe_allow_html=True
)

st.markdown(
    f"<h4 style='text-align:center;color:#16a34a'>🟢 {minute}</h4>",
    unsafe_allow_html=True
)

# --------------------------------------------------
# İSTATİSTİKLERİ AL
# --------------------------------------------------
with st.spinner("Maç istatistikleri analiz ediliyor..."):
    stats_data, stats_error = get_match_stats(match_id)

if stats_error:
    st.warning(f"İstatistikler alınamadı: {stats_error}")
    st.info(
        "Bu maçta istatistik verisi bulunmuyor olabilir "
        "veya ücretsiz plan bu veriyi sağlamıyor olabilir."
    )
    st.stop()

if not isinstance(stats_data, dict):
    st.warning("Bu maç için henüz istatistik verisi gelmedi.")
    st.stop()

stats = stats_data.get("stats", stats_data)

if not isinstance(stats, dict) or not stats:
    st.warning("API bu maç için kullanılabilir istatistik döndürmedi.")
    st.stop()

home, away, home_percent, away_percent = calculate_analysis(stats)

# --------------------------------------------------
# BASKI DEĞERLENDİRMESİ
# --------------------------------------------------
st.subheader("🔥 Maçın baskı analizi")

left, right = st.columns(2)

with left:
    st.metric(
        label=f"{home_team} gol tehdidi endeksi",
        value=f"%{home_percent}"
    )

with right:
    st.metric(
        label=f"{away_team} gol tehdidi endeksi",
        value=f"%{away_percent}"
    )

st.markdown("### Gol tehdidi karşılaştırması")

st.write(f"**{home_team}**")
st.progress(home_percent / 100)

st.write(f"**{away_team}**")
st.progress(away_percent / 100)

if home_percent >= away_percent + 8:
    st.success(
        f"🔥 {home_team} daha baskılı görünüyor. "
        "Mevcut istatistiklerde gol tehdidi bu takımda daha yüksek."
    )

elif away_percent >= home_percent + 8:
    st.success(
        f"🔥 {away_team} daha baskılı görünüyor. "
        "Mevcut istatistiklerde gol tehdidi bu takımda daha yüksek."
    )

else:
    st.info(
        "⚖️ İki takım arasında belirgin bir baskı farkı görünmüyor."
    )

# --------------------------------------------------
# İSTATİSTİK DETAYLARI
# --------------------------------------------------
st.divider()
st.subheader("📊 Maç istatistikleri")

rows = [
    ("Şut", "Şut"),
    ("İsabetli şut", "İsabetli şut"),
    ("Korner", "Korner"),
    ("Tehlikeli atak", "Tehlikeli atak"),
    ("Topa sahip olma (%)", "Topa sahip olma"),
    ("xG", "xG")
]

for label, key in rows:
    h = home.get(key, 0)
    a = away.get(key, 0)

    if h == 0 and a == 0:
        continue

    if key == "xG":
        h_text = f"{h:.2f}"
        a_text = f"{a:.2f}"
    else:
        h_text = f"{h:g}"
        a_text = f"{a:g}"

    c1, c2, c3 = st.columns([2, 3, 2])

    with c1:
        st.markdown(f"**{h_text}**")

    with c2:
        st.markdown(
            f"<div style='text-align:center'>{label}</div>",
            unsafe_allow_html=True
        )

    with c3:
        st.markdown(
            f"<div style='text-align:right'><b>{a_text}</b></div>",
            unsafe_allow_html=True
        )

# --------------------------------------------------
# BİLGİ
# --------------------------------------------------
st.divider()

st.caption(
    "Bilgi: Gol tehdidi endeksi, mevcut maç istatistiklerinden "
    "üretilen yaklaşık bir karşılaştırma puanıdır. Gerçek gol "
    "olasılığı, bahis tahmini veya garanti değildir. "
    "İstatistik kapsamı lig ve maça göre değişebilir."
)

st.caption(
    f"Son görüntüleme: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
)
