
import streamlit as st
import requests
import re
import time
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {background:#0e1117;}
.match-card {
    background:#1b2430;
    padding:24px;
    border-radius:15px;
    text-align:center;
    border:1px solid #303b49;
}
.score {font-size:46px;font-weight:800;}
.team {font-size:20px;font-weight:700;}
.small {color:#aab4c3;font-size:13px;}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SofaScore / Flashscore bağlantısı → API-Football canlı veri eşleştirmesi")

# API anahtarı: Streamlit Secrets içinden okunur.
API_KEY = (
    st.secrets.get("API_FOOTBALL_KEY", None)
    or st.secrets.get("API_FOOTBALL_API_KEY", None)
    or st.secrets.get("APIFOOTBALL_KEY", None)
)

BASE_URL = "https://v3.football.api-sports.io"

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info(
        "Streamlit Secrets bölümüne şu şekilde ekle:\n\n"
        'API_FOOTBALL_KEY = "API-FOOTBALL ANAHTARIN"'
    )
    st.stop()

if "match_url" not in st.session_state:
    st.session_state.match_url = ""

if "selected_fixture" not in st.session_state:
    st.session_state.selected_fixture = None

with st.form("match_form"):
    url_input = st.text_input(
        "SofaScore veya Flashscore maç bağlantısını yapıştır",
        value=st.session_state.match_url,
        placeholder="https://www.sofascore.com/..."
    )
    submitted = st.form_submit_button(
        "Maçı bul ve analiz et",
        use_container_width=True
    )

def normalize(text):
    text = str(text or "").lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    return " ".join(text.split())

def get_slug(url):
    url = url.split("#")[0].split("?")[0]
    parts = [p for p in url.rstrip("/").split("/") if p]

    candidates = []
    for part in parts:
        p = normalize(part)
        if "-" in part and not p.isdigit():
            if p not in ["football", "match"]:
                candidates.append(p)

    if not candidates:
        return ""

    return candidates[-1]

def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={"x-apisports-key": API_KEY},
            params=params or {},
            timeout=20
        )

        if response.status_code == 429:
            return None, "API istek kotası dolmuş olabilir (HTTP 429)."

        if response.status_code in [401, 403]:
            return None, "API anahtarı geçersiz veya erişim yetkisi yok."

        if response.status_code != 200:
            return None, f"API HTTP hatası: {response.status_code}"

        data = response.json()

        if data.get("errors"):
            return None, str(data["errors"])

        return data, None

    except requests.RequestException as exc:
        return None, str(exc)

@st.cache_data(ttl=1800, show_spinner=False)
def get_live_fixtures(api_key):
    try:
        response = requests.get(
            BASE_URL + "/fixtures",
            headers={"x-apisports-key": api_key},
            params={"live": "all"},
            timeout=20
        )

        if response.status_code != 200:
            return None, f"HTTP {response.status_code}"

        data = response.json()

        if data.get("errors"):
            return None, str(data["errors"])

        return data.get("response", []), None

    except Exception as exc:
        return None, str(exc)

@st.cache_data(ttl=1800, show_spinner=False)
def get_fixture_statistics(api_key, fixture_id):
    try:
        response = requests.get(
            BASE_URL + "/fixtures/statistics",
            headers={"x-apisports-key": api_key},
            params={"fixture": fixture_id},
            timeout=20
        )

        if response.status_code != 200:
            return None, f"HTTP {response.status_code}"

        data = response.json()

        if data.get("errors"):
            return None, str(data["errors"])

        return data.get("response", []), None

    except Exception as exc:
        return None, str(exc)

def find_match(fixtures, slug):
    if not fixtures:
        return None

    slug_norm = normalize(slug)
    slug_words = set(slug_norm.split())

    best_match = None
    best_score = 0

    ignored = {
        "fc", "cf", "sc", "afc", "club", "united",
        "city", "football", "team"
    }

    for fixture in fixtures:
        teams = fixture.get("teams", {})
        home = teams.get("home", {}).get("name", "")
        away = teams.get("away", {}).get("name", "")

        home_words = set(normalize(home).split()) - ignored
        away_words = set(normalize(away).split()) - ignored

        if not home_words or not away_words:
            continue

        home_match = len(home_words & slug_words) / len(home_words)
        away_match = len(away_words & slug_words) / len(away_words)

        combined = normalize(home + " " + away)
        reverse = normalize(away + " " + home)

        sequence_score = max(
            SequenceMatcher(None, slug_norm, combined).ratio(),
            SequenceMatcher(None, slug_norm, reverse).ratio()
        )

        score = (home_match + away_match) / 2

        if score > best_score:
            best_score = score
            best_match = fixture

        if home_match >= 0.7 and away_match >= 0.7:
            return fixture

    if best_score >= 0.65:
        return best_match

    return None

def parse_stats(data):
    result = {}

    if not data:
        return result

    for team_data in data:
        team_name = team_data.get("team", {}).get("name", "")
        team_stats = {}

        for item in team_data.get("statistics", []):
            name = normalize(item.get("type", ""))
            value = item.get("value")

            if value is None:
                number = 0
            else:
                found = re.search(r"\d+(?:\.\d+)?", str(value))
                number = float(found.group()) if found else 0

            if "total shots" in name:
                team_stats["shots"] = number
            elif "shots on goal" in name or "shots on target" in name:
                team_stats["target"] = number
            elif "corner kicks" in name:
                team_stats["corners"] = number
            elif "ball possession" in name:
                team_stats["possession"] = number
            elif "shots insidebox" in name or "shots inside box" in name:
                team_stats["inside"] = number
            elif "big chances" in name:
                team_stats["big"] = number
            elif "dangerous attacks" in name:
                team_stats["dangerous"] = number

        result[team_name] = team_stats

    return result

def calculate(stats, home, away):
    h = stats.get(home, {})
    a = stats.get(away, {})

    keys = [
        "shots", "target", "corners",
        "possession", "inside", "big", "dangerous"
    ]

    home_values = {k: h.get(k, 0) for k in keys}
    away_values = {k: a.get(k, 0) for k in keys}

    pressure = [0, 0]
    threat = [0, 0]

    for i, values in enumerate([home_values, away_values]):
        pressure[i] = (
            values["shots"] * 2
            + values["target"] * 4
            + values["corners"] * 1.5
            + values["possession"] * 0.08
            + values["dangerous"] * 0.25
            + values["big"] * 5
        )

        threat[i] = (
            values["target"] * 5
            + values["big"] * 8
            + values["inside"] * 1.5
            + values["shots"] * 0.8
        )

    def percentages(values):
        total = sum(values)
        if total == 0:
            return [50, 50]
        return [round(v / total * 100) for v in values]

    return percentages(pressure), percentages(threat)

def show_match():
    if not st.session_state.selected_fixture:
        st.info("Bir maç bağlantısı yapıştırıp Maçı bul ve analiz et düğmesine bas.")
        return

    fixture = st.session_state.selected_fixture

    fixture_id = fixture["fixture"]["id"]
    home = fixture["teams"]["home"]["name"]
    away = fixture["teams"]["away"]["name"]

    goals = fixture.get("goals", {})
    home_score = goals.get("home")
    away_score = goals.get("away")

    status = fixture["fixture"]["status"]
    elapsed = status.get("elapsed")
    status_short = status.get("short", "")

    minute = f"{elapsed}'" if elapsed is not None else status_short

    league = fixture.get("league", {}).get("name", "Futbol")

    st.markdown(
        f"""
        <div class="match-card">
            <div class="small">{league}</div>
            <div style="display:flex;justify-content:space-around;
            align-items:center;margin-top:18px;">
                <div class="team">{home}</div>
                <div class="score">{home_score} - {away_score}</div>
                <div class="team">{away}</div>
            </div>
            <div style="color:#42d392;font-size:18px;
            font-weight:700;margin-top:12px;">
                {minute} · CANLI
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    stats_data, error = get_fixture_statistics(API_KEY, fixture_id)

    if not stats_data:
        st.warning("Maç bulundu ancak istatistik verisi alınamadı.")
        if error:
            st.caption(error)
        return

    stats = parse_stats(stats_data)

    if not stats:
        st.warning("Bu maçta analiz için yeterli istatistik bulunamadı.")
        return

    pressure, threat = calculate(stats, home, away)

    st.divider()
    st.subheader("🔥 Takım baskısı")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**{home}**")
        st.progress(pressure[0] / 100)
        st.metric("Baskı endeksi", f"%{pressure[0]}")

    with col2:
        st.markdown(f"**{away}**")
        st.progress(pressure[1] / 100)
        st.metric("Baskı endeksi", f"%{pressure[1]}")

    if pressure[0] > pressure[1]:
        st.success(f"Daha baskılı takım: {home}")
    elif pressure[1] > pressure[0]:
        st.success(f"Daha baskılı takım: {away}")
    else:
        st.info("İki takımın baskısı birbirine yakın.")

    st.divider()
    st.subheader("⚽ Göreceli gol tehdidi")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**{home}**")
        st.progress(threat[0] / 100)
        st.metric("Tehdit göstergesi", f"%{threat[0]}")

    with col2:
        st.markdown(f"**{away}**")
        st.progress(threat[1] / 100)
        st.metric("Tehdit göstergesi", f"%{threat[1]}")

    st.caption(
        "Bu yüzdeler gerçek gol olasılığı değildir. "
        "Erişilebilen maç istatistiklerinden hesaplanan göreceli göstergelerdir."
    )

    st.caption(
        "Son kontrol: " + datetime.now().strftime("%H:%M:%S")
        + " | Veriler önbellek nedeniyle en fazla 30 dakika eski olabilir."
    )

if submitted:
    if not url_input.strip():
        st.error("Önce maç bağlantısını yapıştır.")
    else:
        slug = get_slug(url_input)

        if not slug:
            st.error("Bağlantıdan takım isimleri okunamadı.")
        else:
            st.session_state.match_url = url_input
            st.session_state.selected_fixture = None

            with st.spinner("Canlı maçlar kontrol ediliyor..."):
                fixtures, error = get_live_fixtures(API_KEY)

            if fixtures is None:
                st.error("Canlı maç listesi alınamadı.")
                st.warning(str(error))

            elif not fixtures:
                st.warning(
                    "API-Football şu anda canlı maç döndürmüyor. "
                    "Bu maçın API kapsamı dışında olması da mümkündür."
                )

            else:
                found = find_match(fixtures, slug)

                if found:
                    st.session_state.selected_fixture = found
                    st.success("Canlı maç bulundu.")
                else:
                    st.error(
                        "Bu bağlantıdaki takımlar API-Football canlı "
                        "maç listesinde eşleşmedi."
                    )
                    st.info(
                        "Maç API'de olmayabilir, lig kapsam dışında olabilir "
                        "veya bağlantıdaki takım isimleri farklı yazılmış olabilir."
                    )

if st.session_state.selected_fixture:
    show_match()

st.divider()
st.caption(
    "Not: Ücretsiz API kotasını korumak için canlı maç ve istatistik "
    "istekleri 30 dakika önbelleğe alınır. Gerçek gol garantisi veya "
    "kesin gol olasılığı sunulmaz."
)
