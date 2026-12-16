
import streamlit as st
import requests
import os
from datetime import datetime

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://footballdata.io/api/v1"

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("Footballdata.io • Canlı maç takibi ve gol tehdidi değerlendirmesi")

# API ANAHTARI
try:
    API_KEY = st.secrets["FOOTBALLDATA_API_KEY"]
except Exception:
    API_KEY = os.getenv("FOOTBALLDATA_API_KEY", "")

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info('Streamlit Secrets içine FOOTBALLDATA_API_KEY = "ANAHTAR" ekle.')
    st.stop()

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}


# API İSTEĞİ
def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=20
        )

        try:
            payload = response.json()
        except Exception:
            payload = {"raw": response.text[:1000]}

        if response.status_code != 200:
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            message = error.get("message", str(payload)[:300]) if isinstance(error, dict) else str(error)
            return payload, response.status_code, message

        if isinstance(payload, dict) and payload.get("success") is False:
            error = payload.get("error", {})
            message = error.get("message", "API hata döndürdü.")
            return payload, response.status_code, message

        return payload, response.status_code, None

    except requests.exceptions.Timeout:
        return None, 0, "API zaman aşımına uğradı."
    except requests.exceptions.RequestException as e:
        return None, 0, str(e)
    except Exception as e:
        return None, 0, str(e)


# VERİYİ ÖNBELLEKTEN AL
@st.cache_data(ttl=60, show_spinner=False)
def get_live_data():
    return api_get("/fixtures/live")


@st.cache_data(ttl=60, show_spinner=False)
def get_today_data():
    return api_get("/fixtures/today")


@st.cache_data(ttl=60, show_spinner=False)
def get_stats(match_id):
    return api_get(f"/matches/{match_id}/stats")


# YANIT İÇİNDEN MAÇ LİSTESİNİ BUL
def extract_matches(payload):
    if isinstance(payload, list):
        return payload

    if not isinstance(payload, dict):
        return []

    data = payload.get("data", payload)

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("matches", "fixtures", "results"):
            value = data.get(key)
            if isinstance(value, list):
                return value

    return []


def get_team(match, side):
    value = match.get(f"{side}_team", {})
    if isinstance(value, dict):
        return value.get("team_name") or value.get("name") or side
    return str(value or side)


def get_league(match):
    league = match.get("league", {})
    if isinstance(league, dict):
        return league.get("name", "Lig bilgisi yok")
    return str(league or "Lig bilgisi yok")


def get_score(match):
    score = match.get("score", {})
    if not isinstance(score, dict):
        score = {}
    return score.get("home", "-"), score.get("away", "-")


def get_minute(match):
    return match.get("minute") or match.get("status_localized") or match.get("status") or "Canlı"


def get_match_id(match):
    return match.get("match_id") or match.get("id")


# BUGÜNÜN MAÇLARINDAN CANLI OLANLARI AYIKLA
LIVE_STATUSES = {
    "live", "in_play", "inplay", "1h", "2h", "ht",
    "half_time", "first_half", "second_half",
    "extra_time", "et", "penalties", "pen"
}


def is_live(match):
    status = str(match.get("status", "")).strip().lower()
    return (
        status in LIVE_STATUSES
        or match.get("is_live") is True
        or match.get("live") is True
    )


# İSTATİSTİK OKUMA
def get_stat(stats, names, side):
    if not isinstance(stats, dict):
        return 0.0

    for name in names:
        value = stats.get(name)

        if isinstance(value, dict):
            number = value.get(side)
            if number is None:
                number = value.get(f"{side}_total")

            try:
                if number is not None:
                    return float(number)
            except (ValueError, TypeError):
                pass

    return 0.0


def analyze(stats):
    groups = {
        "Şut": ["shots", "total_shots"],
        "İsabetli şut": ["shots_on_target", "on_target", "shots_on_goal"],
        "Korner": ["corners"],
        "Tehlikeli atak": ["dangerous_attacks", "dangerous_attack"],
        "Topa sahip olma": ["possession"],
        "xG": ["xg", "expected_goals"]
    }

    home = {}
    away = {}

    for label, names in groups.items():
        home[label] = get_stat(stats, names, "home")
        away[label] = get_stat(stats, names, "away")

    def score(team):
        return (
            team["Şut"] * 1.5
            + team["İsabetli şut"] * 3.5
            + team["Korner"] * 1.8
            + team["Tehlikeli atak"] * 0.25
            + team["Topa sahip olma"] * 0.12
            + team["xG"] * 12
        )

    h = score(home)
    a = score(away)
    total = h + a

    if total == 0:
        hp, ap = 50, 50
    else:
        hp = round(max(20, min(80, 50 + ((h - a) / total) * 30)))
        ap = 100 - hp

    return home, away, hp, ap


# ÜST BİLGİ VE YENİLEME
c1, c2 = st.columns([3, 1])

with c1:
    st.subheader("🟢 Canlı maçlar")

with c2:
    if st.button("🔄 Yenile", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# API KONTROLÜ
with st.spinner("Footballdata.io bağlantısı kontrol ediliyor..."):
    live_payload, live_http, live_error = get_live_data()
    today_payload, today_http, today_error = get_today_data()

live_matches = extract_matches(live_payload)
today_matches = extract_matches(today_payload)

st.subheader("📡 API bağlantı kontrolü")

a, b, c = st.columns(3)

with a:
    if live_http == 200:
        st.success("Canlı maç API bağlantısı başarılı")
    else:
        st.error("Canlı maç API bağlantısı başarısız")

with b:
    st.metric("Canlı endpoint HTTP", live_http if live_http else "Hata")

with c:
    st.metric("Canlı endpoint maç sayısı", len(live_matches))

d, e = st.columns(2)

with d:
    st.metric("Bugünkü fikstür HTTP", today_http if today_http else "Hata")

with e:
    st.metric("Bugünkü toplam maç", len(today_matches))


if live_error:
    st.error(f"Canlı API hatası: {live_error}")

if today_error:
    st.error(f"Bugünkü fikstür hatası: {today_error}")

if live_http != 200:
    st.stop()

# Canlı endpoint boşsa bugünkü fikstürden canlıları kontrol et
matches = live_matches if live_matches else [
    match for match in today_matches
    if is_live(match)
]

st.caption(
    f"Son kontrol: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')} "
    "| Veriler 60 saniyede bir yenilenir."
)

if not matches:
    st.warning("API bağlantısı başarılı ancak canlı maç listesi boş.")

    st.info(
        "Bu, API'nin şu anda canlı maç döndürmediği anlamına gelir. "
        "Bugünkü maçlar içinde canlı durumunda görünen bir karşılaşma da bulunamadı."
    )

    if today_matches:
        with st.expander("Bugünkü maçların durumlarını incele"):
            for match in today_matches:
                home = get_team(match, "home")
                away = get_team(match, "away")
                hs, aws = get_score(match)
                status = match.get("status", "Bilinmiyor")
                st.write(f"{home} {hs}-{aws} {away} | Durum: {status}")

    st.stop()

st.success(f"Bulunan canlı maç: {len(matches)}")


# MAÇ SEÇİMİ
options = {}

for match in matches:
    if not isinstance(match, dict):
        continue

    match_id = get_match_id(match)
    if match_id is None:
        continue

    home = get_team(match, "home")
    away = get_team(match, "away")
    league = get_league(match)
    hs, aws = get_score(match)
    minute = get_minute(match)

    label = f"{home} {hs}-{aws} {away} | {minute} | {league}"
    options[label] = (match_id, match)

if not options:
    st.warning("Maç verisi geldi ancak seçilebilir maç kimliği bulunamadı.")
    st.stop()

selected = st.selectbox(
    "Analiz etmek istediğin maçı seç:",
    list(options.keys())
)

match_id, match = options[selected]

home_team = get_team(match, "home")
away_team = get_team(match, "away")
hs, aws = get_score(match)
minute = get_minute(match)

st.divider()

st.markdown(
    f"<h2 style='text-align:center'>{home_team} "
    f"<span style='color:#16a34a'>{hs} - {aws}</span> "
    f"{away_team}</h2>",
    unsafe_allow_html=True
)

st.markdown(
    f"<h4 style='text-align:center;color:#16a34a'>🟢 {minute}</h4>",
    unsafe_allow_html=True
)


# İSTATİSTİKLER
with st.spinner("Seçilen maçın istatistikleri alınıyor..."):
    stats_payload, stats_http, stats_error = get_stats(match_id)

if stats_http != 200:
    st.error(f"İstatistik API hatası (HTTP {stats_http}): {stats_error}")
    st.info("Bu maç için istatistik verisi ücretsiz pakette bulunmuyor olabilir.")
    st.stop()

stats_data = stats_payload.get("data", stats_payload) if isinstance(stats_payload, dict) else {}

if isinstance(stats_data, dict):
    stats = stats_data.get("stats", stats_data)
else:
    stats = {}

if not isinstance(stats, dict) or not stats:
    st.warning("API bağlantısı başarılı ancak bu maç için henüz istatistik yok.")
    st.stop()

home, away, hp, ap = analyze(stats)

# GOL TEHDİDİ
st.subheader("🔥 Gol tehdidi analizi")

left, right = st.columns(2)

with left:
    st.metric(f"{home_team} gol tehdidi endeksi", f"%{hp}")

with right:
    st.metric(f"{away_team} gol tehdidi endeksi", f"%{ap}")

st.markdown("### Baskı karşılaştırması")

st.write(home_team)
st.progress(hp / 100)

st.write(away_team)
st.progress(ap / 100)

if hp >= ap + 8:
    st.success(f"🔥 {home_team} mevcut istatistiklerde daha baskılı.")
elif ap >= hp + 8:
    st.success(f"🔥 {away_team} mevcut istatistiklerde daha baskılı.")
else:
    st.info("⚖️ İki takım arasında belirgin baskı farkı yok.")


# İSTATİSTİK DETAYLARI
st.divider()
st.subheader("📊 Maç istatistikleri")

for key in ["Şut", "İsabetli şut", "Korner",
            "Tehlikeli atak", "Topa sahip olma", "xG"]:

    h = home.get(key, 0)
    a = away.get(key, 0)

    if h == 0 and a == 0:
        continue

    if key == "xG":
        ht, at = f"{h:.2f}", f"{a:.2f}"
    else:
        ht, at = f"{h:g}", f"{a:g}"

    x, y, z = st.columns([2, 3, 2])

    with x:
        st.markdown(f"**{ht}**")

    with y:
        st.markdown(f"<div style='text-align:center'>{key}</div>", unsafe_allow_html=True)

    with z:
        st.markdown(f"<div style='text-align:right'><b>{at}</b></div>", unsafe_allow_html=True)


st.divider()
st.caption(
    "Gol tehdidi endeksi, maç istatistiklerinden oluşturulan yaklaşık "
    "bir baskı karşılaştırmasıdır. Gerçek gol olasılığı veya garanti değildir. "
    "Veri kapsamı lig ve maça göre değişebilir."
)
