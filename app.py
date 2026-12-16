
import streamlit as st
import requests
from datetime import datetime, timezone, timedelta
import math

st.set_page_config(
    page_title="PitchAPI Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

BASE = "https://api.pitchapi.dev/v1"
TIMEOUT = 15

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("PitchAPI | 77 lig taraması | Manuel yenileme")

try:
    KEY = st.secrets["PITCHAPI_API_KEY"]
except Exception:
    st.error("PITCHAPI_API_KEY bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

HEADERS = {"X-API-KEY": KEY}


def api(path):
    try:
        r = requests.get(
            BASE + path,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}: {r.text[:200]}"
        j = r.json()
        if "error" in j:
            return None, str(j["error"])
        return j.get("data"), None
    except Exception as e:
        return None, str(e)


def get_list(data, key):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        value = data.get(key, [])
        if isinstance(value, list):
            return value
    return []


def team_name(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("short_name") or "Bilinmiyor"
    return str(value or "Bilinmiyor")


def parse_time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).astimezone(timezone.utc)
    except Exception:
        return None


def kickoff_near(match, now):
    t = parse_time(match.get("time_utc"))
    if not t:
        return False
    diff = (now - t).total_seconds() / 3600
    return -1 <= diff <= 4


def get_momentum(data):
    if isinstance(data, list):
        if data and all(
            isinstance(x, dict)
            and "minute" in x
            and "value" in x
            for x in data
        ):
            return data
        for item in data:
            found = get_momentum(item)
            if found:
                return found

    if isinstance(data, dict):
        for key in ["momentum", "points", "series"]:
            if key in data:
                found = get_momentum(data[key])
                if found:
                    return found
    return []


def pressure_result(points):
    if not points:
        return None

    try:
        points = sorted(
            points,
            key=lambda x: float(x.get("minute", 0))
        )
        recent = points[-8:]
        values = [
            float(p["value"])
            for p in recent
            if p.get("value") is not None
        ]
        if not values:
            return None

        avg = sum(values) / len(values)
        home = 100 / (1 + math.exp(-avg / 18))
        away = 100 - home
        return round(home), round(away), avg
    except Exception:
        return None


def scan_all_leagues():
    now = datetime.now(timezone.utc)

    league_data, error = api("/leagues")
    if error:
        return [], 0, 0, [f"Lig listesi alınamadı: {error}"]

    leagues = get_list(league_data, "leagues")
    all_matches = {}
    errors = []

    progress = st.progress(0)
    status_text = st.empty()

    for index, league in enumerate(leagues):
        league_id = league.get("id")
        league_name = league.get("name", "Bilinmeyen lig")

        if not league_id:
            continue

        status_text.write(
            f"Ligler taranıyor: {index + 1}/{len(leagues)} — {league_name}"
        )

        data, err = api(
            f"/leagues/{league_id}/matches?status=all"
        )

        if err:
            errors.append(f"{league_name}: {err}")
        else:
            matches = get_list(data, "matches")
            for match in matches:
                if isinstance(match, dict) and match.get("id"):
                    all_matches[match["id"]] = match

        progress.progress((index + 1) / max(len(leagues), 1))

    progress.empty()
    status_text.empty()

    # Başlama saatine yakın maçları ve canlı durum bildirenleri seç
    candidates = []

    for match in all_matches.values():
        match_status = str(match.get("status", "")).lower()

        if (
            match_status in [
                "started", "live", "in_progress",
                "1h", "2h", "halftime"
            ]
            or kickoff_near(match, now)
        ):
            candidates.append(match)

    # Canlı endpoint sınırına yaklaşmamak için en fazla 50 aday
    candidates = candidates[:50]

    live_matches = []

    check_progress = st.progress(0)
    check_text = st.empty()

    for index, match in enumerate(candidates):
        match_id = match["id"]

        check_text.write(
            f"Canlı durum kontrolü: {index + 1}/{len(candidates)}"
        )

        live_data, err = api(f"/matches/{match_id}/live")

        if not err and isinstance(live_data, dict):
            if live_data.get("live") is True:
                match["_live_data"] = live_data
                live_matches.append(match)

        check_progress.progress(
            (index + 1) / max(len(candidates), 1)
        )

    check_progress.empty()
    check_text.empty()

    return live_matches, len(leagues), len(all_matches), errors


# Tarama
if "scan_done" not in st.session_state:
    st.session_state.scan_done = False

if st.button("🔄 Bütün Ligleri Tara", type="primary"):
    st.session_state.scan_done = False
    st.rerun()

if not st.session_state.scan_done:
    with st.spinner("PitchAPI ligleri ve maçları taranıyor..."):
        live, league_count, match_count, errors = scan_all_leagues()

    st.session_state.live_matches = live
    st.session_state.league_count = league_count
    st.session_state.match_count = match_count
    st.session_state.errors = errors
    st.session_state.scan_done = True

live_matches = st.session_state.get("live_matches", [])

st.divider()
st.subheader("📡 API Kontrol Bilgisi")

a, b, c = st.columns(3)
a.metric("Taranan lig", st.session_state.get("league_count", 0))
b.metric("Kontrol edilen maç", st.session_state.get("match_count", 0))
c.metric("Canlı maç", len(live_matches))

st.caption(
    "Kontrol zamanı UTC: "
    + datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M")
)

for err in st.session_state.get("errors", [])[:10]:
    st.warning(err)

if not live_matches:
    st.warning("PitchAPI taramasında doğrulanmış canlı maç bulunamadı.")
    st.info(
        "Bu sonuç, PitchAPI'nin lig maç listelerinde veya canlı "
        "durum yanıtlarında bu maçları sunmadığı anlamına gelebilir."
    )
    st.stop()

st.subheader(f"🔴 Canlı Maçlar: {len(live_matches)}")

for match in live_matches:
    home = team_name(match.get("home_team"))
    away = team_name(match.get("away_team"))

    live_data = match.get("_live_data", {})
    score_home = live_data.get(
        "score_home", match.get("score_home", "-")
    )
    score_away = live_data.get(
        "score_away", match.get("score_away", "-")
    )

    minute = live_data.get(
        "minute", match.get("minute", "Bilgi yok")
    )

    with st.container(border=True):
        st.markdown(f"### {home}  -  {away}")

        x, y, z = st.columns(3)
        x.metric("Skor", f"{score_home} - {score_away}")
        y.metric("Dakika", str(minute))
        z.metric("Durum", "CANLI")

        momentum, error = api(
            f"/matches/{match['id']}/momentum"
        )

        if error:
            st.info("Momentum bilgisi şu anda alınamadı.")
            continue

        points = get_momentum(momentum)
        result = pressure_result(points)

        if result is None:
            st.info("Bu maçta kullanılabilir momentum verisi yok.")
            continue

        home_pressure, away_pressure, avg = result

        left, right = st.columns(2)
        left.metric(f"{home} baskı payı", f"%{home_pressure}")
        right.metric(f"{away} baskı payı", f"%{away_pressure}")

        if avg > 8:
            st.success(f"Baskı üstünlüğü: {home}")
        elif avg < -8:
            st.success(f"Baskı üstünlüğü: {away}")
        else:
            st.info("Baskı dengeli görünüyor.")

        st.caption(
            "Baskı yüzdeleri gol olasılığı değildir. "
            "Momentum verisinden hesaplanan yön göstergesidir."
        )

st.divider()
st.caption(
    "Şut ve korner bilgileri gösterilmez. "
    "Yeni tarama için yukarıdaki düğmeye bas."
)
