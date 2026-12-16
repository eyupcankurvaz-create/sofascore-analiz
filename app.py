
import streamlit as st
import requests
import math
from datetime import datetime, timezone

st.set_page_config(
    page_title="Canlı Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://api.pitchapi.dev/v1"
API_KEY = st.secrets.get("PITCHAPI_API_KEY", "")

st.title("⚽ CANLI MAÇ GOL ANALİZİ")
st.caption("Bütün canlı maçlar | xG tabanlı tahmini gol olasılıkları")

if not API_KEY:
    st.error("PitchAPI anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"X-API-KEY": API_KEY}


def api_request(path, params=None):
    response = requests.get(
        API_URL + path,
        headers=HEADERS,
        params=params,
        timeout=25
    )

    try:
        payload = response.json()
    except Exception:
        raise Exception(f"API geçerli JSON döndürmedi. HTTP {response.status_code}")

    if not response.ok or "error" in payload:
        error = payload.get("error", {})
        message = error.get("message", f"HTTP {response.status_code}")
        code = error.get("code", "")
        raise Exception(f"{code}: {message}")

    return payload.get("data", {})


@st.cache_data(ttl=60, show_spinner=False)
def get_today_matches():
    today_utc = datetime.now(timezone.utc).date().isoformat()

    data = api_request(
        f"/date/{today_utc}",
        params={"status": "played"}
    )

    return data.get("matches", [])


@st.cache_data(ttl=60, show_spinner=False)
def get_live_match(match_id):
    return api_request(f"/matches/{match_id}/live")


@st.cache_data(ttl=60, show_spinner=False)
def get_match_shots(match_id):
    return api_request(f"/matches/{match_id}/shots")


def calculate_probability(xg, minute):
    remaining = max(0, 95 - minute)

    # Basit, yaklaşık bir kalan gol modeli.
    # xG verisi gerçek maç verisidir; olasılık modeli kesin değildir.
    rate = (xg + 0.35) / (minute + 35)

    expected_remaining = max(
        0,
        min(1.6, rate * remaining)
    )

    chance = 1 - math.exp(-expected_remaining)

    return chance, expected_remaining


def poisson_tail(minimum_goals, expected_goals):
    if minimum_goals <= 0:
        return 1.0

    term = math.exp(-expected_goals)
    cumulative = term

    for i in range(1, minimum_goals):
        term *= expected_goals / i
        cumulative += term

    return max(0.0, min(1.0, 1 - cumulative))


def analyse_match(match):
    match_id = match["id"]

    live = get_live_match(match_id)

    if not live.get("live", False):
        return None

    home = live.get("home_team", {})
    away = live.get("away_team", {})

    home_name = home.get("name", "Ev sahibi")
    away_name = away.get("name", "Deplasman")

    home_id = home.get("id")
    away_id = away.get("id")

    home_score = live.get("score_home")
    away_score = live.get("score_away")

    home_score = home_score if home_score is not None else 0
    away_score = away_score if away_score is not None else 0

    clock = live.get("clock") or {}
    minute = clock.get("minute", 0)
    added = clock.get("added", 0)
    display_minute = clock.get("display", f"{minute}'")

    shots_data = get_match_shots(match_id)

    periods = shots_data.get("periods", [])

    all_shots = []

    for period in periods:
        all_shots.extend(period.get("shots", []))

    if not all_shots:
        return {
            "available": False,
            "home": home_name,
            "away": away_name,
            "score_home": home_score,
            "score_away": away_score,
            "minute": display_minute
        }

    home_xg = sum(
        float(shot.get("expected_goals", 0))
        for shot in all_shots
        if shot.get("team_id") == home_id
    )

    away_xg = sum(
        float(shot.get("expected_goals", 0))
        for shot in all_shots
        if shot.get("team_id") == away_id
    )

    elapsed = minute + added

    home_chance, home_lambda = calculate_probability(home_xg, elapsed)
    away_chance, away_lambda = calculate_probability(away_xg, elapsed)

    total_lambda = home_lambda + away_lambda

    next_goal = 1 - math.exp(-total_lambda)

    total_score = home_score + away_score

    over_15 = poisson_tail(max(0, 2 - total_score), total_lambda)
    over_25 = poisson_tail(max(0, 3 - total_score), total_lambda)
    over_35 = poisson_tail(max(0, 4 - total_score), total_lambda)

    if home_score > 0 and away_score > 0:
        btts = 1.0
    elif home_score > 0:
        btts = away_chance
    elif away_score > 0:
        btts = home_chance
    else:
        btts = home_chance * away_chance

    if home_lambda > away_lambda:
        likely_team = home_name
    elif away_lambda > home_lambda:
        likely_team = away_name
    else:
        likely_team = "Belirgin üstünlük yok"

    return {
        "available": True,
        "home": home_name,
        "away": away_name,
        "score_home": home_score,
        "score_away": away_score,
        "minute": display_minute,
        "home_chance": home_chance,
        "away_chance": away_chance,
        "next_goal": next_goal,
        "over_15": over_15,
        "over_25": over_25,
        "over_35": over_35,
        "btts": btts,
        "likely_team": likely_team,
        "stale": live.get("stale", False)
    }


# Manuel yenileme: otomatik sayfa yenilemesi yok.
if st.button("🔄 Bütün maçları yenile", use_container_width=True):
    get_today_matches.clear()
    get_live_match.clear()
    get_match_shots.clear()
    st.rerun()


try:
    matches = get_today_matches()
except Exception as error:
    st.error(f"Maç listesi alınamadı: {error}")
    st.stop()


live_matches = [
    match for match in matches
    if match.get("status") == "started"
]

if not live_matches:
    st.warning("Şu anda API'de canlı olarak listelenen maç bulunmuyor.")
    st.caption("Daha sonra yenile düğmesine basarak tekrar kontrol edebilirsin.")
    st.stop()


st.success(f"{len(live_matches)} canlı maç bulundu.")

for match in live_matches:
    try:
        result = analyse_match(match)

        if result is None:
            continue

        with st.container(border=True):
            st.subheader(
                f"{result['home']}  "
                f"{result['score_home']} - {result['score_away']}  "
                f"{result['away']}"
            )

            st.caption(f"⏱️ {result['minute']}")

            if not result["available"]:
                st.warning("Bu maç için henüz xG verisi bulunmuyor.")
                continue

            c1, c2, c3 = st.columns(3)

            c1.metric(
                f"{result['home']} gol atar",
                f"%{round(result['home_chance'] * 100)}"
            )

            c2.metric(
                f"{result['away']} gol atar",
                f"%{round(result['away_chance'] * 100)}"
            )

            c3.metric(
                "Bir gol daha olur",
                f"%{round(result['next_goal'] * 100)}"
            )

            st.write("**Gol değerlendirmesi**")

            a, b, c = st.columns(3)

            a.metric("1.5 Üst", f"%{round(result['over_15'] * 100)}")
            b.metric("2.5 Üst", f"%{round(result['over_25'] * 100)}")
            c.metric("3.5 Üst", f"%{round(result['over_35'] * 100)}")

            st.metric(
                "Karşılıklı gol",
                f"%{round(result['btts'] * 100)}"
            )

            st.write(
                f"**Gol atmaya daha yakın:** {result['likely_team']}"
            )

            if result["stale"]:
                st.caption("Veri sağlayıcısındaki son kayıt kullanılıyor.")

    except Exception as error:
        st.warning(f"Bir maç analiz edilemedi: {error}")


st.divider()

st.caption(
    "Bu yüzdeler xG verisinden türetilen yaklaşık model tahminleridir. "
    "Resmî bahis olasılığı veya garanti değildir. "
    "Bazı maçlarda xG verisi bulunmayabilir."
)
