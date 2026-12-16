
import streamlit as st
import requests
import re
import unicodedata
from datetime import datetime

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://v3.football.api-sports.io"

API_KEY = (
    st.secrets.get("API_FOOTBALL_KEY")
    or st.secrets.get("API_FOOTBALL_API_KEY")
    or st.secrets.get("APIFOOTBALL_KEY")
)

st.markdown("""
<style>
.stApp {
    background: #0e1117;
}
.match-card {
    background: #1b2430;
    padding: 22px;
    border-radius: 15px;
    text-align: center;
    border: 1px solid #303b49;
}
.score {
    font-size: 44px;
    font-weight: 800;
}
.team {
    font-size: 19px;
    font-weight: 700;
}
.small {
    color: #aab4c3;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("API-Football Pro | Canlı maç seçimi ve gol tehdidi analizi")

if not API_KEY:
    st.error("API anahtarı bulunamadı.")
    st.info('Streamlit Secrets: API_FOOTBALL_KEY = "ANAHTARIN"')
    st.stop()


# --------------------------------
# API İSTEKLERİ
# --------------------------------

def api_request(endpoint, params=None):

    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers={
                "x-apisports-key": API_KEY
            },
            params=params or {},
            timeout=20
        )

        remaining = response.headers.get(
            "x-ratelimit-requests-remaining", "Bilinmiyor"
        )

        daily_remaining = response.headers.get(
            "x-ratelimit-requests-remaining-day", "Bilinmiyor"
        )

        if response.status_code == 429:
            return None, "İstek sınırına ulaşıldı. Biraz bekle.", None

        if response.status_code in (401, 403):
            return None, "API anahtarı veya abonelik erişimini kontrol et.", None

        if response.status_code != 200:
            return None, f"HTTP hatası: {response.status_code}", None

        data = response.json()

        if data.get("errors"):
            return None, str(data["errors"]), None

        return data.get("response", []), None, {
            "minute": remaining,
            "day": daily_remaining
        }

    except requests.RequestException as exc:
        return None, str(exc), None


# --------------------------------
# TAKIM VE MAÇ BİLGİLERİ
# --------------------------------

def get_minute(fixture):

    status = fixture.get("fixture", {}).get("status", {})
    elapsed = status.get("elapsed")
    short = status.get("short", "")

    if elapsed is not None:
        return f"{elapsed}'"

    return short or "Canlı"


def match_label(fixture):

    home = fixture["teams"]["home"]["name"]
    away = fixture["teams"]["away"]["name"]

    goals = fixture.get("goals", {})
    hs = goals.get("home")
    aws = goals.get("away")

    league = fixture.get("league", {}).get("name", "")
    country = fixture.get("league", {}).get("country", "")

    return (
        f"{home} {hs} - {aws} {away} | "
        f"{get_minute(fixture)} | {league} ({country})"
    )


# --------------------------------
# İSTATİSTİKLERİ OKU
# --------------------------------

def normalize(value):

    value = str(value or "").lower()

    value = unicodedata.normalize("NFKD", value)

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    return re.sub(r"[^a-z0-9 ]", " ", value).strip()


def number(value):

    if value is None:
        return 0.0

    found = re.search(r"\d+(?:\.\d+)?", str(value))

    return float(found.group()) if found else 0.0


def parse_stats(data):

    result = []

    for team_data in data or []:

        team_name = team_data.get("team", {}).get("name", "")

        values = {
            "shots": 0,
            "target": 0,
            "off": 0,
            "blocked": 0,
            "inside": 0,
            "outside": 0,
            "corners": 0,
            "possession": 0,
            "saves": 0,
            "fouls": 0,
            "offsides": 0,
            "passes": 0,
            "pass_accuracy": 0
        }

        for item in team_data.get("statistics", []):

            key = normalize(item.get("type"))
            val = number(item.get("value"))

            if key == "total shots":
                values["shots"] = val

            elif key in ("shots on goal", "shots on target"):
                values["target"] = val

            elif key in ("shots off goal", "shots off target"):
                values["off"] = val

            elif key == "blocked shots":
                values["blocked"] = val

            elif key in ("shots insidebox", "shots inside box"):
                values["inside"] = val

            elif key in ("shots outsidebox", "shots outside box"):
                values["outside"] = val

            elif key == "corner kicks":
                values["corners"] = val

            elif key == "ball possession":
                values["possession"] = val

            elif key == "goalkeeper saves":
                values["saves"] = val

            elif key == "fouls":
                values["fouls"] = val

            elif key == "offsides":
                values["offsides"] = val

            elif key == "total passes":
                values["passes"] = val

            elif key in ("passes percentage", "pass accuracy"):
                values["pass_accuracy"] = val

        result.append({
            "name": team_name,
            **values
        })

    return result


# --------------------------------
# BASKI VE GOL TEHDİDİ
# --------------------------------

def calculate_analysis(stats):

    if len(stats) < 2:
        return None

    home = stats[0]
    away = stats[1]

    def pressure(s):

        return (
            s["shots"] * 1.5
            + s["target"] * 5
            + s["blocked"] * 1.5
            + s["inside"] * 2
            + s["corners"] * 2
            + s["possession"] * 0.12
        )

    def threat(s, opponent):

        return (
            s["target"] * 5
            + s["inside"] * 2.5
            + s["shots"] * 1.2
            + s["corners"] * 0.8
            + opponent["saves"] * 0.8
        )

    def percentages(a, b):

        total = a + b

        if total <= 0:
            return 50, 50

        return (
            round(a / total * 100),
            round(b / total * 100)
        )

    hp = pressure(home)
    ap = pressure(away)

    ht = threat(home, away)
    at = threat(away, home)

    pressure_pct = percentages(hp, ap)
    threat_pct = percentages(ht, at)

    return {
        "pressure": pressure_pct,
        "threat": threat_pct,
        "home_score": hp,
        "away_score": ap
    }


# --------------------------------
# İSTATİSTİK TABLOSU
# --------------------------------

def show_comparison(stats):

    if len(stats) < 2:
        return

    h, a = stats[0], stats[1]

    rows = [
        ("Toplam şut", "shots"),
        ("İsabetli şut", "target"),
        ("Engellenen şut", "blocked"),
        ("Ceza sahası içi şut", "inside"),
        ("Ceza sahası dışı şut", "outside"),
        ("Korner", "corners"),
        ("Topla oynama", "possession"),
        ("Kaleci kurtarışı", "saves"),
        ("Pas", "passes"),
        ("Pas isabeti", "pass_accuracy"),
        ("Faul", "fouls"),
        ("Ofsayt", "offsides")
    ]

    st.subheader("📊 Maç istatistikleri")

    for label, key in rows:

        left = h[key]
        right = a[key]

        if key in ("possession", "pass_accuracy"):
            left_text = f"%{left:g}"
            right_text = f"%{right:g}"
        else:
            left_text = f"{left:g}"
            right_text = f"{right:g}"

        c1, c2, c3 = st.columns([2, 3, 2])

        c1.markdown(f"**{left_text}**")
        c2.markdown(
            f"<div style='text-align:center;color:#aab4c3'>"
            f"{label}</div>",
            unsafe_allow_html=True
        )
        c3.markdown(
            f"<div style='text-align:right'><b>{right_text}</b></div>",
            unsafe_allow_html=True
        )

        st.divider()


# --------------------------------
# MAÇ ANALİZ EKRANI
# --------------------------------

def show_analysis(fixture):

    fixture_id = fixture["fixture"]["id"]

    home = fixture["teams"]["home"]["name"]
    away = fixture["teams"]["away"]["name"]

    goals = fixture.get("goals", {})

    league = fixture.get("league", {}).get("name", "")

    st.markdown(
        f"""
        <div class="match-card">
            <div class="small">{league}</div>
            <div style="display:flex;justify-content:space-around;
            align-items:center;margin-top:15px;">
                <div class="team">{home}</div>
                <div class="score">
                    {goals.get("home", 0)} - {goals.get("away", 0)}
                </div>
                <div class="team">{away}</div>
            </div>
            <div style="color:#42d392;font-size:18px;
            font-weight:700;margin-top:10px;">
                {get_minute(fixture)} · CANLI
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")

    with st.spinner("Seçilen maçın istatistikleri alınıyor..."):

        data, error, limits = api_request(
            "/fixtures/statistics",
            {"fixture": fixture_id}
        )

    if error:

        st.warning("İstatistikler alınamadı.")
        st.caption(error)
        return

    if not data or len(data) < 2:

        st.warning(
            "Bu maç için henüz yeterli istatistik verisi bulunmuyor."
        )
        return

    stats = parse_stats(data)

    if len(stats) < 2:

        st.warning("İki takımın istatistikleri alınamadı.")
        return

    analysis = calculate_analysis(stats)

    if not analysis:
        return

    # Takım baskısı

    st.divider()
    st.subheader("🔥 Hangi takım daha baskılı?")

    p1, p2 = analysis["pressure"]

    c1, c2 = st.columns(2)

    with c1:
        st.markdown(f"**{home}**")
        st.progress(p1 / 100)
        st.metric("Göreceli baskı", f"%{p1}")

    with c2:
        st.markdown(f"**{away}**")
        st.progress(p2 / 100)
        st.metric("Göreceli baskı", f"%{p2}")

    if analysis["home_score"] > analysis["away_score"]:
        st.success(f"🔥 Daha baskılı takım: {home}")

    elif analysis["away_score"] > analysis["home_score"]:
        st.success(f"🔥 Daha baskılı takım: {away}")

    else:
        st.info("İki takımın baskı seviyesi birbirine yakın.")

    # Gol tehdidi

    st.divider()
    st.subheader("⚽ Göreceli gol tehdidi")

    t1, t2 = analysis["threat"]

    c1, c2 = st.columns(2)

    with c1:
        st.markdown(f"**{home}**")
        st.progress(t1 / 100)
        st.metric("Göreceli gol tehdidi", f"%{t1}")

    with c2:
        st.markdown(f"**{away}**")
        st.progress(t2 / 100)
        st.metric("Göreceli gol tehdidi", f"%{t2}")

    # İstatistik tablosu

    st.divider()
    show_comparison(stats)

    # Genel yorum

    st.divider()
    st.subheader("🧠 Maç değerlendirmesi")

    if max(t1, t2) >= 70:
        st.success("Bir takımın göreceli hücum tehdidi belirgin şekilde yüksek.")

    elif max(t1, t2) >= 55:
        st.info("Bir takımın hücum tehdidi diğerine göre daha yüksek.")

    else:
        st.warning("İki takımın göreceli gol tehdidi birbirine yakın.")

    st.caption(
        "Önemli: Bu yüzdeler gerçek gol olasılığı veya xG değildir. "
        "API'den gelen maç toplamı istatistikleriyle hesaplanan "
        "göreceli baskı ve tehdit endeksleridir."
    )

    if limits:
        st.caption(
            f"Dakikalık kalan hak: {limits['minute']} | "
            f"Günlük kalan hak: {limits['day']}"
        )

    st.caption(
        "Son güncelleme: " + datetime.now().strftime("%H:%M:%S")
    )


# --------------------------------
# CANLI MAÇ LİSTESİ VE OTOMATİK YENİLEME
# --------------------------------

@st.fragment(run_every=30)
def live_dashboard():

    st.subheader("🟢 Şu anda oynanan maçlar")

    if st.button("🔄 Şimdi yenile", use_container_width=True):
        st.rerun(scope="fragment")

    with st.spinner("Canlı maçlar yükleniyor..."):

        fixtures, error, limits = api_request(
            "/fixtures",
            {"live": "all"}
        )

    if error:

        st.error("Canlı maçlar alınamadı.")
        st.caption(error)
        return

    if not fixtures:

        st.warning("API-Football şu anda canlı maç döndürmüyor.")
        st.caption(
            "Maçlar başladığında tekrar kontrol edebilirsin."
        )
        return

    st.success(f"Toplam {len(fixtures)} canlı maç bulundu.")

    # Maç seçimi

    fixture_map = {
        f["fixture"]["id"]: f
        for f in fixtures
    }

    fixture_ids = list(fixture_map.keys())

    if (
        "selected_fixture_id" not in st.session_state
        or st.session_state.selected_fixture_id not in fixture_ids
    ):
        st.session_state.selected_fixture_id = fixture_ids[0]

    selected_id = st.selectbox(
        "Analiz etmek istediğin maçı seç:",
        options=fixture_ids,
        format_func=lambda fid: match_label(fixture_map[fid]),
        key="selected_fixture_id"
    )

    st.caption(
        "Maç listesi ve seçili maç istatistikleri her 30 saniyede yenilenir."
    )

    if limits:
        st.caption(
            f"Dakikalık kalan hak: {limits['minute']} | "
            f"Günlük kalan hak: {limits['day']}"
        )

    st.divider()

    selected_fixture = fixture_map[selected_id]

    show_analysis(selected_fixture)


if __name__ == "__main__":
    live_dashboard()
