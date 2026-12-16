
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ---------------------------------
# SAYFA AYARLARI
# ---------------------------------

st.set_page_config(
    page_title="Canlı Maç Analizi",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı maç takibi ve gol değerlendirmesi")

API_KEY = st.secrets.get("SPORTAPI_API_KEY", "")

BASE_URL = "https://sportapi.ai/api"

HEADERS = {
    "X-Api-Key": API_KEY,
    "Accept": "application/json"
}

# ---------------------------------
# YARDIMCI FONKSİYONLAR
# ---------------------------------

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=20
        )

        if response.status_code == 200:
            return response.json()

        return {
            "_error": f"HTTP {response.status_code}: {response.text[:300]}"
        }

    except requests.RequestException as error:
        return {"_error": str(error)}


def get_items(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("data", "fixtures", "results", "items"):
            value = data.get(key)

            if isinstance(value, list):
                return value

            if isinstance(value, dict):
                for nested_key in ("fixtures", "results", "items"):
                    nested = value.get(nested_key)
                    if isinstance(nested, list):
                        return nested

    return []


def get_value(item, *keys, default=""):
    if not isinstance(item, dict):
        return default

    for key in keys:
        value = item.get(key)
        if value is not None and value != "":
            return value

    return default


def get_team_name(team):
    if isinstance(team, dict):
        return get_value(team, "name", "team_name", "short_name",
                         default="Bilinmeyen takım")

    if team:
        return str(team)

    return "Bilinmeyen takım"


def get_score(fixture, side):
    direct = get_value(
        fixture,
        f"{side}_score",
        f"{side}Score",
        default=None
    )

    if direct is not None:
        try:
            return int(direct)
        except (ValueError, TypeError):
            pass

    score = fixture.get("score", {})

    if isinstance(score, dict):
        side_data = score.get(side)

        if isinstance(side_data, dict):
            value = get_value(side_data, "goals", "score", default=0)
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0

        try:
            return int(side_data or 0)
        except (ValueError, TypeError):
            pass

    return 0


def get_status(fixture):
    status = fixture.get("status", "")

    if isinstance(status, dict):
        status = get_value(status, "short", "name", "description")

    return str(status).upper()


def get_minute(fixture):
    minute = get_value(
        fixture,
        "minute",
        "elapsed",
        "time",
        default=""
    )

    if isinstance(minute, dict):
        minute = get_value(minute, "elapsed", "minute", default="")

    if isinstance(minute, int):
        return minute

    try:
        return int(str(minute).replace("'", "").strip())
    except (ValueError, TypeError):
        return None


# ---------------------------------
# CANLI MAÇLARI GETİR
# ---------------------------------

def get_live_matches():
    now = datetime.now(ZoneInfo("Europe/Istanbul"))

    dates = [
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    matches = []
    errors = []

    for date in dates:
        result = api_get(f"/fixtures/date/{date}")

        if isinstance(result, dict) and result.get("_error"):
            errors.append(result["_error"])
            continue

        for fixture in get_items(result):
            status = get_status(fixture)

            if status not in [
                "LIVE", "HT", "1H", "2H", "ET",
                "BREAK", "INPLAY", "IN_PLAY"
            ]:
                continue

            matches.append(fixture)

    unique = {}

    for fixture in matches:
        fixture_id = get_value(
            fixture, "id", "fixture_id", "match_id", default=None
        )

        if fixture_id is not None:
            unique[str(fixture_id)] = fixture

    return list(unique.values()), errors


# ---------------------------------
# MAÇ OLAYLARI
# ---------------------------------

def get_match_events(fixture_id):
    result = api_get(f"/fixtures/{fixture_id}/events")

    if isinstance(result, dict) and result.get("_error"):
        return [], result["_error"]

    return get_items(result), None


def event_minute(event):
    minute = get_value(
        event,
        "minute",
        "elapsed",
        "time",
        default=""
    )

    if isinstance(minute, dict):
        minute = get_value(minute, "elapsed", "minute", default="")

    try:
        return int(str(minute).replace("'", "").strip())
    except (ValueError, TypeError):
        return None


def event_description(event):
    event_type = str(get_value(
        event,
        "event_type",
        "type",
        "detail",
        "name",
        default="Maç olayı"
    ))

    player = get_value(
        event,
        "player_name",
        "player",
        default=""
    )

    if isinstance(player, dict):
        player = get_value(player, "name", default="")

    return event_type.replace("_", " ").title(), player


def event_side(event, home_name, away_name):
    side = str(get_value(
        event,
        "team_side",
        "side",
        "team",
        "team_name",
        default=""
    )).lower()

    if isinstance(event.get("team"), dict):
        side = str(get_value(
            event["team"], "name", "id", default=side
        )).lower()

    if side in ["home", "1", "local"]:
        return "home"

    if side in ["away", "2", "visitor"]:
        return "away"

    if home_name.lower() in side:
        return "home"

    if away_name.lower() in side:
        return "away"

    return "unknown"


def event_icon(description):
    value = description.lower()

    if "goal" in value or "gol" in value:
        return "⚽"

    if "red" in value or "kırmızı" in value:
        return "🟥"

    if "yellow" in value or "sarı" in value:
        return "🟨"

    if "substitution" in value or "değişiklik" in value:
        return "🔄"

    if "shot" in value or "şut" in value:
        return "🎯"

    return "📌"


# ---------------------------------
# DEĞERLENDİRME
# ---------------------------------

def analyze_match(fixture, events):
    home = get_team_name(
        get_value(fixture, "home_team", "home", default={})
    )

    away = get_team_name(
        get_value(fixture, "away_team", "away", default={})
    )

    home_score = get_score(fixture, "home")
    away_score = get_score(fixture, "away")

    status = get_status(fixture)
    minute = get_minute(fixture)

    home_events = []
    away_events = []
    unknown_events = []

    for event in events:
        side = event_side(event, home, away)
        description, player = event_description(event)

        entry = {
            "minute": event_minute(event),
            "description": description,
            "player": player,
            "icon": event_icon(description)
        }

        if side == "home":
            home_events.append(entry)
        elif side == "away":
            away_events.append(entry)
        else:
            unknown_events.append(entry)

    return {
        "home": home,
        "away": away,
        "home_score": home_score,
        "away_score": away_score,
        "status": status,
        "minute": minute,
        "home_events": home_events,
        "away_events": away_events,
        "unknown_events": unknown_events
    }


def show_events(title, events):
    st.markdown(f"**{title}**")

    if not events:
        st.caption("Bu takım için olay kaydı bulunamadı.")
        return

    for event in sorted(
        events,
        key=lambda x: x["minute"] if x["minute"] is not None else -1
    ):
        minute = (
            f"{event['minute']}'"
            if event["minute"] is not None
            else "Dakika bilinmiyor"
        )

        player = (
            f" • {event['player']}"
            if event["player"]
            else ""
        )

        st.write(
            f"{event['icon']} {minute} • "
            f"{event['description']}{player}"
        )


def show_green_indicator(label, value, description):
    st.markdown(f"**{label}**")
    st.progress(max(0.0, min(1.0, float(value))))
    st.caption(description)


def show_match(fixture):
    fixture_id = get_value(
        fixture, "id", "fixture_id", "match_id", default=None
    )

    if fixture_id is None:
        return

    events, error = get_match_events(fixture_id)

    analysis = analyze_match(fixture, events)

    home = analysis["home"]
    away = analysis["away"]

    status = analysis["status"]
    minute = analysis["minute"]

    st.divider()

    league = get_value(
        fixture,
        "league_name",
        "league",
        default="Lig bilgisi yok"
    )

    if isinstance(league, dict):
        league = get_value(league, "name", default="Lig bilgisi yok")

    st.caption(f"🏆 {league}")

    st.subheader(
        f"{home}  {analysis['home_score']} - "
        f"{analysis['away_score']}  {away}"
    )

    if status == "HT":
        st.warning("⏸ Devre arası")
    elif minute is not None:
        st.success(f"🟢 {minute}. dakika")
    else:
        st.success("🟢 Canlı maç")

    left, right = st.columns(2)

    with left:
        st.markdown(f"### {home}")
        show_events("Maç olayları", analysis["home_events"])

    with right:
        st.markdown(f"### {away}")
        show_events("Maç olayları", analysis["away_events"])

    if analysis["unknown_events"]:
        with st.expander("Takımı belirlenemeyen olaylar"):
            show_events("Diğer olaylar", analysis["unknown_events"])

    st.markdown("### 🟢 Gol değerlendirmesi")

    if error:
        st.info("Maç olayları alınamadı. Bu maç için gol değerlendirmesi yapılamıyor.")
        return

    home_goals = analysis["home_score"]
    away_goals = analysis["away_score"]

    if status == "HT":
        st.info(
            "Maç devre arasında. İlk yarı skoru tek başına "
            "ikinci yarıda gol olacağını göstermez."
        )

        if events:
            st.write(
                f"İlk yarıda kayıtlı olay: {len(events)}. "
                "Bu kayıtlar baskı veya gol olasılığını tek başına ölçmez."
            )

        st.caption(
            "İkinci yarı gol yüzdesi için şut, isabetli şut ve xG gibi "
            "veriler gerekir."
        )

    else:
        st.info(
            "Gol ihtimalini güvenilir biçimde hesaplamak için "
            "canlı şut, isabetli şut ve xG verileri gerekir."
        )

        if events:
            st.write(
                f"API'den alınan maç olayı sayısı: {len(events)}"
            )

    if home_goals > away_goals:
        st.success(f"{home} şu anda skor üstünlüğüne sahip.")
    elif away_goals > home_goals:
        st.success(f"{away} şu anda skor üstünlüğüne sahip.")
    else:
        st.info("Maçta skor eşit.")

    st.caption(
        "Not: Skor üstünlüğü, hücum baskısı veya sonraki golün "
        "hangi takımdan geleceği anlamına gelmez."
    )


# ---------------------------------
# ANA EKRAN
# ---------------------------------

if not API_KEY:
    st.error(
        "API anahtarı bulunamadı. Streamlit Settings > Secrets "
        "bölümüne SPORTAPI_API_KEY eklemelisin."
    )
    st.stop()

if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.cache_data.clear()
    st.rerun()

with st.spinner("Canlı maçlar kontrol ediliyor..."):
    live_matches, errors = get_live_matches()

st.metric("🟢 Şu anda canlı maç", len(live_matches))

if not live_matches:
    st.warning("Şu anda API tarafından canlı maç listelenmiyor.")

    if errors:
        with st.expander("API hata ayrıntısı"):
            for error in errors:
                st.code(error)

    st.caption(
        "SofaScore'da maç görünse bile SportAPI.ai henüz o maçı "
        "canlı olarak listelemiyor olabilir."
    )

else:
    for fixture in live_matches:
        show_match(fixture)

st.divider()
st.caption(
    "Veri kaynağı: SportAPI.ai • Gol yüzdesi uydurulmaz. "
    "Yalnızca API'nin sağladığı veriler değerlendirilir."
)
