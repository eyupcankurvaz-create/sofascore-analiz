
import streamlit as st
import requests
import math
from datetime import datetime, timezone

st.set_page_config(
    page_title="Canlı Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE_URL = "https://api.pitchapi.dev"
API_KEY = st.secrets.get("PITCHAPI_API_KEY", "")

st.title("⚽ CANLI MAÇ GOL ANALİZİ")
st.caption("Bütün canlı maçlar | Takım gol ihtimalleri")

if not API_KEY:
    st.error("PitchAPI anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"X-API-KEY": API_KEY}


def api_get(path, params=None):
    response = requests.get(
        BASE_URL + path,
        headers=HEADERS,
        params=params,
        timeout=25
    )

    try:
        result = response.json()
    except Exception:
        raise Exception(
            f"API geçerli JSON döndürmedi. HTTP {response.status_code}"
        )

    if not response.ok or "error" in result:
        error = result.get("error", {})
        if isinstance(error, dict):
            message = error.get("message", str(error))
            code = error.get("code", "")
        else:
            message = str(error)
            code = ""

        raise Exception(f"{code} {message}")

    return result.get("data", {})


@st.cache_data(ttl=60, show_spinner=False)
def get_matches(date_string):
    return api_get(
        f"/v1/date/{date_string}",
        params={"status": "all"}
    )


@st.cache_data(ttl=60, show_spinner=False)
def get_live_data(match_id):
    return api_get(f"/v1/matches/{match_id}/live")


@st.cache_data(ttl=60, show_spinner=False)
def get_shot_data(match_id):
    return api_get(f"/v1/matches/{match_id}/shots")


def number(value):
    try:
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def get_match_status(match):
    status = match.get("status", "")

    if isinstance(status, dict):
        return str(
            status.get("status")
            or status.get("code")
            or status.get("type")
            or ""
        ).lower()

    return str(status).lower()


def calculate_probability(xg, minute):
    remaining = max(0, 95 - minute)

    # Basit ve yaklaşık bir tahmin modeli.
    # İlk dakikalardaki küçük örneklemin etkisini azaltmak için
    # modele küçük bir ortalama gol öncülü eklenmiştir.
    prior_xg = 0.28
    prior_minutes = 25

    expected_remaining = (
        (xg + prior_xg) / (minute + prior_minutes)
    ) * remaining

    expected_remaining = max(
        0,
        min(2.0, expected_remaining)
    )

    probability = 1 - math.exp(-expected_remaining)

    return probability


def analyse_match(match):
    match_id = match.get("id")

    if not match_id:
        return None

    live = get_live_data(match_id)

    if not live.get("live", False):
        return None

    home = live.get("home_team") or {}
    away = live.get("away_team") or {}

    home_name = home.get("name", "Ev sahibi")
    away_name = away.get("name", "Deplasman")

    home_id = home.get("id")
    away_id = away.get("id")

    home_score = live.get("score_home")
    away_score = live.get("score_away")

    home_score = home_score if home_score is not None else 0
    away_score = away_score if away_score is not None else 0

    clock = live.get("clock") or {}

    minute = number(clock.get("minute"))
    added = number(clock.get("added"))
    display_minute = clock.get("display", f"{int(minute)}'")

    shots_data = get_shot_data(match_id)

    periods = shots_data.get("periods", [])
    all_shots = []

    for period in periods:
        all_shots.extend(period.get("shots", []))

    if not all_shots:
        return {
            "available": False,
            "home": home_name,
            "away": away_name,
            "home_score": home_score,
            "away_score": away_score,
            "minute": display_minute
        }

    home_xg = 0.0
    away_xg = 0.0

    for shot in all_shots:
        xg = number(shot.get("expected_goals"))

        if shot.get("team_id") == home_id:
            home_xg += xg
        elif shot.get("team_id") == away_id:
            away_xg += xg

    elapsed = minute + added

    home_probability = calculate_probability(
        home_xg,
        elapsed
    )

    away_probability = calculate_probability(
        away_xg,
        elapsed
    )

    total_probability = 1 - (
        (1 - home_probability) *
        (1 - away_probability)
    )

    if home_probability > away_probability:
        likely_team = home_name
    elif away_probability > home_probability:
        likely_team = away_name
    else:
        likely_team = "İki takım birbirine yakın"

    return {
        "available": True,
        "home": home_name,
        "away": away_name,
        "home_score": home_score,
        "away_score": away_score,
        "minute": display_minute,
        "home_probability": home_probability,
        "away_probability": away_probability,
        "total_probability": total_probability,
        "likely_team": likely_team,
        "stale": live.get("stale", False)
    }


# Otomatik yenileme YOK.
# Yalnızca kullanıcı butona basarsa API tekrar sorgulanır.

if st.button("🔄 Bütün maçları yenile", use_container_width=True):
    get_matches.clear()
    get_live_data.clear()
    get_shot_data.clear()
    st.rerun()


today_utc = datetime.now(timezone.utc).date().isoformat()

st.caption(f"Kontrol edilen UTC tarihi: {today_utc}")

try:
    day_data = get_matches(today_utc)
except Exception as error:
    st.error(f"Maç listesi alınamadı: {error}")
    st.stop()


matches = day_data.get("matches", [])

if not isinstance(matches, list):
    st.error("API maç listesini beklenen biçimde göndermedi.")
    st.write(day_data)
    st.stop()


# Canlı maçları bul
live_matches = []

for match in matches:
    status = get_match_status(match)

    if status in ("started", "live", "in_progress"):
        live_matches.append(match)


if not live_matches:
    statuses = sorted({
        get_match_status(match)
        for match in matches
    })

    st.warning("Şu anda API'de canlı maç bulunamadı.")

    st.write(f"Bugün API'den gelen toplam maç: {len(matches)}")

    if statuses:
        st.write("API'nin döndürdüğü maç durumları:")
        st.write(", ".join(statuses))
    else:
        st.write("API henüz maç durumu döndürmedi.")

    st.info(
        "Maç oynanırken tekrar yenile düğmesine bas. "
        "API'nin canlı maç durumunu kontrol edeceğiz."
    )

    st.stop()


st.success(f"{len(live_matches)} canlı maç bulundu.")

available_count = 0
missing_count = 0

for match in live_matches:

    try:
        result = analyse_match(match)

        if result is None:
            continue

        with st.container(border=True):

            st.subheader(
                f"{result['home']} "
                f"{result['home_score']} - "
                f"{result['away_score']} "
                f"{result['away']}"
            )

            st.caption(f"⏱️ {result['minute']}")

            if not result["available"]:
                missing_count += 1
                st.warning("Bu maç için henüz xG verisi bulunmuyor.")
                continue

            available_count += 1

            col1, col2, col3 = st.columns(3)

            col1.metric(
                f"{result['home']} gol atar",
                f"%{round(result['home_probability'] * 100)}"
            )

            col2.metric(
                f"{result['away']} gol atar",
                f"%{round(result['away_probability'] * 100)}"
            )

            col3.metric(
                "Maçta bir gol daha",
                f"%{round(result['total_probability'] * 100)}"
            )

            st.write(
                f"**Gol atmaya daha yakın takım:** "
                f"{result['likely_team']}"
            )

            if result["stale"]:
                st.caption(
                    "Veri sağlayıcısının son kayıtlı verisi kullanılıyor."
                )

    except Exception as error:
        st.warning(f"Bu maç analiz edilemedi: {error}")


st.divider()

st.write(f"Analiz edilen maç: {available_count}")
st.write(f"xG verisi beklenen maç: {missing_count}")

st.caption(
    "Yüzdeler yaklaşık model tahminleridir; gerçek veya garanti edilmiş "
    "gol olasılığı değildir. Şut ve korner sayıları ekranda gösterilmez."
)
