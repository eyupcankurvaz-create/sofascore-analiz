
import streamlit as st
import requests
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://sportapi.ai/api"
API_KEY = st.secrets["SPORTAPI_API_KEY"]
HEADERS = {"X-Api-Key": API_KEY}


def api_get(endpoint):
    response = requests.get(
        API_URL + endpoint,
        headers=HEADERS,
        timeout=20
    )
    response.raise_for_status()
    result = response.json()

    if result.get("success") is False:
        raise Exception(result.get("error", "API hatası"))

    return result


def get_fixtures(date):
    result = api_get(f"/fixtures/date/{date}")
    data = result.get("data", [])

    if isinstance(data, dict):
        data = data.get("fixtures", [])

    return data if isinstance(data, list) else []


def get_live_matches():
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()

    dates = [
        today.strftime("%Y-%m-%d"),
        (today - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    found = {}
    errors = []

    for date in dates:
        try:
            for match in get_fixtures(date):
                status = str(match.get("status", "")).upper()
                if status in ("LIVE", "HT"):
                    match_id = match.get("id")
                    if match_id:
                        found[str(match_id)] = match
        except Exception as e:
            errors.append(f"{date}: {e}")

    return list(found.values()), errors


def get_match_stats(match_id):
    result = api_get(f"/fixtures/{match_id}/stats")

    if result.get("available") is not True:
        return None

    data = result.get("data")

    if not isinstance(data, dict):
        return None

    home = data.get("home")
    away = data.get("away")

    if isinstance(home, dict) and isinstance(away, dict):
        return home, away

    return None


def get_match_events(match_id):
    result = api_get(f"/fixtures/{match_id}/events")
    events = result.get("data", [])

    return events if isinstance(events, list) else []


def team_name(value):
    if isinstance(value, dict):
        return value.get("name", "Bilinmiyor")
    return value or "Bilinmiyor"


def number(data, keys):
    for key in keys:
        value = data.get(key)
        if value is not None:
            try:
                return max(0, float(value))
            except (ValueError, TypeError):
                pass
    return 0


def pressure_scores(home, away):
    groups = [
        (["shots"], 0.35),
        (["shots_on_target"], 0.50),
        (["tackles"], 0.15)
    ]

    home_total = 0
    away_total = 0
    used = 0

    for keys, weight in groups:
        h = number(home, keys)
        a = number(away, keys)

        if h + a > 0:
            home_total += h / (h + a) * weight
            away_total += a / (h + a) * weight
            used += weight

    if used == 0:
        return None

    h_score = round(home_total / used * 100)
    return h_score, 100 - h_score


def event_minute(event):
    value = str(event.get("minute", ""))
    match = re.search(r"\d+", value)

    if match:
        return int(match.group())

    return None


def event_weight(event):
    kind = str(event.get("event_type", "")).lower()

    if "red" in kind:
        return 3
    if "yellow" in kind:
        return 1
    if "substitution" in kind:
        return 1
    if "goal" in kind:
        return 2

    return 0.5


def analyze_events(events, current_minute):
    home_score = 0
    away_score = 0
    recent_events = []

    for event in events:
        side = str(event.get("team_side", "")).lower()
        minute = event_minute(event)

        # Son 15 dakikadaki olayları önceliklendir.
        if current_minute is not None and minute is not None:
            if minute < max(0, current_minute - 15):
                continue

        weight = event_weight(event)

        if side == "home":
            home_score += weight
        elif side == "away":
            away_score += weight

        recent_events.append(event)

    return home_score, away_score, recent_events


def event_description(event):
    kind = str(event.get("event_type", "")).lower()
    player = event.get("player_name") or "Oyuncu"
    minute = event.get("minute") or "?"

    if "goal" in kind:
        description = "⚽ Gol"
    elif "red" in kind:
        description = "🟥 Kırmızı kart"
    elif "yellow" in kind:
        description = "🟨 Sarı kart"
    elif "substitution" in kind:
        description = "🔄 Oyuncu değişikliği"
    else:
        description = "📌 Maç olayı"

    return f"{minute} • {description} • {player}"


def show_stats_analysis(home, away, home_stats, away_stats):
    scores = pressure_scores(home_stats, away_stats)

    if scores is None:
        return False

    hp, ap = scores

    st.markdown("### ⚡ Takım baskı analizi")

    col1, col2 = st.columns(2)

    with col1:
        st.write(f"**{home}**")
        st.progress(hp)
        st.caption(f"Baskı göstergesi %{hp}")

    with col2:
        st.write(f"**{away}**")
        st.progress(ap)
        st.caption(f"Baskı göstergesi %{ap}")

    if hp >= ap + 8:
        st.success(f"Baskı üstünlüğü: {home}")
    elif ap >= hp + 8:
        st.success(f"Baskı üstünlüğü: {away}")
    else:
        st.info("İki takımın baskı seviyesi birbirine yakın.")

    st.caption(
        "Bu oranlar maç istatistiklerinden hesaplanan göreceli "
        "baskı göstergesidir; gol olasılığı değildir."
    )

    return True


def show_event_analysis(home, away, events, minute):
    st.markdown("### 📊 Maç olaylarından değerlendirme")

    if not events:
        st.warning("Bu maçta henüz analiz edilebilecek olay verisi yok.")
        return

    home_activity, away_activity, recent = analyze_events(
        events, minute
    )

    total = home_activity + away_activity

    if total > 0:
        hp = round(home_activity / total * 100)
        ap = 100 - hp

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**{home}**")
            st.progress(hp)
            st.caption(f"Olay hareketliliği %{hp}")

        with col2:
            st.write(f"**{away}**")
            st.progress(ap)
            st.caption(f"Olay hareketliliği %{ap}")

        st.caption(
            "Bu çubuklar maç olaylarının dağılımını gösterir. "
            "Takım baskısı veya gol olasılığı anlamına gelmez."
        )

    else:
        st.info("Son bölümde iki takım için de belirgin olay verisi yok.")

    st.markdown("#### Son maç olayları")

    if recent:
        for event in recent[-8:][::-1]:
            side = str(event.get("team_side", "")).lower()
            team = home if side == "home" else away if side == "away" else "Bilinmeyen takım"
            st.write(f"**{team}:** {event_description(event)}")
    else:
        st.info("Gösterilecek güncel olay bulunamadı.")


def show_match(match):
    match_id = match.get("id")

    home = team_name(match.get("home_team"))
    away = team_name(match.get("away_team"))

    hs = match.get("home_score")
    aws = match.get("away_score")
    minute = match.get("minute")
    league = match.get("league_name", "Lig bilgisi yok")

    st.divider()
    st.caption(f"🏆 {league}")

    st.subheader(
        f"{home}  {hs if hs is not None else '-'}"
        f" - {aws if aws is not None else '-'}  {away}"
    )

    if str(minute).upper() == "HT":
        st.write("⏱️ Devre arası")
        current_minute = 45
    else:
        st.write(f"🟢 {minute if minute is not None else 'Canlı'}")
        try:
            current_minute = int(re.search(r"\d+", str(minute)).group())
        except Exception:
            current_minute = None

    stats_available = False

    try:
        stats = get_match_stats(match_id)

        if stats:
            stats_available = show_stats_analysis(
                home, away, stats[0], stats[1]
            )

    except Exception as e:
        st.caption(f"İstatistik verisi alınamadı: {e}")

    if not stats_available:
        st.info(
            "Ayrıntılı istatistik bulunamadı. "
            "Maç olaylarından değerlendirme yapılıyor."
        )

        try:
            events = get_match_events(match_id)
            show_event_analysis(
                home, away, events, current_minute
            )
        except Exception as e:
            st.warning("Maç olayları da şu anda alınamadı.")
            st.caption(str(e))


st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SportAPI.ai • Yalnızca canlı maçlar • Manuel yenileme")

if "matches" not in st.session_state:
    st.session_state.matches = None
    st.session_state.errors = []

if st.button("🔄 Canlı maçları ve analizleri yenile", type="primary"):
    with st.spinner("Canlı maçlar ve analizler alınıyor..."):
        matches, errors = get_live_matches()
        st.session_state.matches = matches
        st.session_state.errors = errors

if st.session_state.matches is None:
    st.info("Canlı maçları yüklemek için yenile düğmesine bas.")
else:
    matches = st.session_state.matches
    st.metric("Canlı maç sayısı", len(matches))

    if not matches:
        st.warning("Şu anda API tarafından canlı maç bildirilmedi.")

    for match in matches:
        show_match(match)

    for error in st.session_state.errors:
        st.error(error)

st.caption(
    "Analizler API'nin sağladığı maç istatistikleri ve olaylarına dayanır. "
    "Olay verileri tek başına gol tahmini sağlamaz."
)
