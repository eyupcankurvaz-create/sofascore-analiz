
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(page_title="Canlı Maç Analizi", page_icon="⚽", layout="wide")

st.title("⚽ Canlı Maç Analizi")
st.caption("SportAPI.ai • Canlı baskı ve gol ihtimali değerlendirmesi")

API_KEY = st.secrets.get("SPORTAPI_API_KEY", "")
BASE_URL = "https://sportapi.ai/api"
HEADERS = {"X-Api-Key": API_KEY, "Accept": "application/json"}


def api_get(endpoint):
    try:
        r = requests.get(BASE_URL + endpoint, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return r.json()
        return {"_error": f"HTTP {r.status_code}: {r.text[:200]}"}
    except requests.RequestException as e:
        return {"_error": str(e)}


def items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "fixtures", "results", "items"):
            value = data.get(key)
            if isinstance(value, list):
                return value
            if isinstance(value, dict):
                for k in ("fixtures", "results", "items"):
                    if isinstance(value.get(k), list):
                        return value[k]
    return []


def val(obj, *keys, default=None):
    if not isinstance(obj, dict):
        return default
    for key in keys:
        value = obj.get(key)
        if value is not None and value != "":
            return value
    return default


def team_name(value):
    if isinstance(value, dict):
        return val(value, "name", "team_name", default="Bilinmeyen takım")
    return str(value or "Bilinmeyen takım")


def status_of(f):
    s = val(f, "status", default="")
    if isinstance(s, dict):
        s = val(s, "short", "name", default="")
    return str(s).upper()


def minute_of(f):
    m = val(f, "minute", "elapsed", "time")
    if isinstance(m, dict):
        m = val(m, "elapsed", "minute")
    try:
        return int(str(m).replace("'", "").strip())
    except (ValueError, TypeError):
        return None


def score_of(f, side):
    value = val(f, f"{side}_score", f"{side}Score")
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def get_live_matches():
    now = datetime.now(ZoneInfo("Europe/Istanbul"))
    dates = [
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ]

    found = {}
    errors = []

    for date in dates:
        data = api_get(f"/fixtures/date/{date}")
        if isinstance(data, dict) and data.get("_error"):
            errors.append(data["_error"])
            continue

        for f in items(data):
            if status_of(f) in [
                "LIVE", "HT", "1H", "2H", "ET",
                "BREAK", "INPLAY", "IN_PLAY"
            ]:
                fid = val(f, "id", "fixture_id", "match_id")
                if fid is not None:
                    found[str(fid)] = f

    return list(found.values()), errors


def get_stats(fid):
    result = api_get(f"/fixtures/{fid}/stats")

    if isinstance(result, dict) and result.get("_error"):
        return None, result["_error"]

    if not isinstance(result, dict):
        return None, "İstatistik yanıtı okunamadı."

    if result.get("available") is False:
        return None, "Bu maç için istatistik verisi henüz mevcut değil."

    data = result.get("data")

    if not isinstance(data, dict):
        return None, "İstatistik verisinin biçimi beklenenden farklı."

    home = data.get("home")
    away = data.get("away")

    if not isinstance(home, dict) or not isinstance(away, dict):
        return None, "Ev sahibi/deplasman istatistikleri bulunamadı."

    return {"home": home, "away": away}, None


def get_events(fid):
    result = api_get(f"/fixtures/{fid}/events")

    if isinstance(result, dict) and result.get("_error"):
        return []

    return items(result)


def number(stats, key):
    try:
        return float(stats.get(key) or 0)
    except (ValueError, TypeError):
        return 0.0


def event_side(event, home, away):
    side = str(val(event, "team_side", "side", default="")).lower()
    team = event.get("team")

    if isinstance(team, dict):
        side += " " + str(val(team, "name", default="")).lower()

    if side.strip() in ("home", "1", "local"):
        return "home"
    if side.strip() in ("away", "2", "visitor"):
        return "away"
    if home.lower() in side:
        return "home"
    if away.lower() in side:
        return "away"
    return "unknown"


def event_text(event):
    typ = str(val(event, "event_type", "type", "detail", default="Maç olayı"))
    player = val(event, "player_name", "player", default="")

    if isinstance(player, dict):
        player = val(player, "name", default="")

    minute = val(event, "minute", "elapsed", default="?")
    return typ.replace("_", " ").title(), player, minute


def pressure_score(s):
    # Şut ve isabetli şut, baskı değerlendirmesinde daha yüksek ağırlıktadır.
    return (
        number(s, "shots") * 1.0
        + number(s, "shots_on_target") * 2.5
        + number(s, "total_passes") * 0.015
    )


def threat_level(s):
    shots = number(s, "shots")
    on_target = number(s, "shots_on_target")

    if shots == 0 and on_target == 0:
        return "Çok düşük", "Kayda geçmiş şut bulunmuyor."

    if on_target >= 5 or (on_target >= 3 and shots >= 10):
        return "Yüksek", "Çok sayıda isabetli şut var."

    if on_target >= 2 or shots >= 8:
        return "Orta", "Gol tehdidi oluşturabilecek şut verileri var."

    if on_target >= 1 or shots >= 4:
        return "Düşük-orta", "Sınırlı sayıda şut tehdidi var."

    return "Düşük", "Şut üretimi şu ana kadar sınırlı."


def pressure_verdict(home_name, away_name, hs, aws):
    h = pressure_score(hs)
    a = pressure_score(aws)

    if h == 0 and a == 0:
        return "Belirlenemedi", "İki takım için de yeterli şut verisi yok."

    difference = h - a

    if abs(difference) < 1.5:
        return "Dengeli", "İki takımın hücum istatistikleri birbirine yakın."

    if difference > 0:
        return home_name, f"{home_name} şut ve isabetli şut verilerinde önde."

    return away_name, f"{away_name} şut ve isabetli şut verilerinde önde."


def show_team_stats(name, s):
    shots = int(number(s, "shots"))
    on_target = int(number(s, "shots_on_target"))
    passes = int(number(s, "total_passes"))
    accuracy = number(s, "pass_accuracy")
    corners = s.get("corners")

    st.markdown(f"**{name}**")
    st.write(f"Şut: **{shots}**")
    st.write(f"İsabetli şut: **{on_target}**")
    st.write(f"Pas: **{passes}**")

    if accuracy:
        st.write(f"Pas isabeti: **%{accuracy:.1f}**")

    if corners is not None:
        st.write(f"Korner: **{corners}**")


def show_match(f):
    fid = val(f, "id", "fixture_id", "match_id")
    home = team_name(val(f, "home_team", "home"))
    away = team_name(val(f, "away_team", "away"))
    hs = score_of(f, "home")
    aws = score_of(f, "away")
    minute = minute_of(f)
    status = status_of(f)

    league = val(f, "league_name", "league", default="Lig bilgisi yok")
    if isinstance(league, dict):
        league = val(league, "name", default="Lig bilgisi yok")

    st.divider()
    st.caption(f"🏆 {league}")
    st.subheader(f"{home}  {hs} - {aws}  {away}")

    if status == "HT":
        st.warning("Devre arası")
    elif minute is not None:
        st.success(f"Canlı maç • {minute}. dakika")
    else:
        st.success("Canlı maç")

    stats, error = get_stats(fid)

    st.markdown("### 🔎 Maçın baskı analizi")

    if stats is None:
        st.warning("Baskı analizi yapılamıyor: " + str(error))
        st.info(
            "Bu karşılaşmada API istatistik sağlamadığı için "
            "hangi takımın baskılı oynadığı güvenilir biçimde belirlenemiyor."
        )
    else:
        home_stats = stats["home"]
        away_stats = stats["away"]

        pressure, reason = pressure_verdict(
            home, away, home_stats, away_stats
        )

        if pressure == "Dengeli":
            st.info("⚖️ İki takımın baskısı dengeli görünüyor.")
        elif pressure == "Belirlenemedi":
            st.warning("Baskılı oynayan takım belirlenemedi.")
        else:
            st.success(f"🔥 Baskılı oynayan takım: **{pressure}**")

        st.caption(reason)

        col1, col2 = st.columns(2)
        with col1:
            show_team_stats(home, home_stats)
        with col2:
            show_team_stats(away, away_stats)

        st.markdown("### ⚽ Gol atma ihtimali değerlendirmesi")

        h_level, h_reason = threat_level(home_stats)
        a_level, a_reason = threat_level(away_stats)

        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"**{home}**")
            st.subheader(h_level)
            st.caption(h_reason)

        with col2:
            st.markdown(f"**{away}**")
            st.subheader(a_level)
            st.caption(a_reason)

        if h_level == a_level:
            st.info("İki takımın mevcut şut verilerine göre gol tehdidi benzer.")
        else:
            levels = {
                "Çok düşük": 0,
                "Düşük": 1,
                "Düşük-orta": 2,
                "Orta": 3,
                "Yüksek": 4
            }

            if levels[h_level] > levels[a_level]:
                st.success(f"Gol bulmaya daha yakın görünen takım: **{home}**")
            else:
                st.success(f"Gol bulmaya daha yakın görünen takım: **{away}**")

        st.caption(
            "Bu değerlendirme kesin gol olasılığı değildir. "
            "Şut verilerine dayalı göreceli bir tehdit yorumudur."
        )

    st.markdown("### 📋 Maç olayları")
    events = get_events(fid)

    if not events:
        st.caption("Henüz maç olayı bulunamadı.")
    else:
        for event in events[-8:]:
            typ, player, minute_text = event_text(event)
            side = event_side(event, home, away)
            team = home if side == "home" else away if side == "away" else "Takım bilinmiyor"

            icon = "⚽" if "goal" in typ.lower() else (
                "🟥" if "red" in typ.lower() else (
                    "🟨" if "yellow" in typ.lower() else "📌"
                )
            )

            st.write(
                f"{icon} {minute_text} • {team} • {typ}"
                + (f" • {player}" if player else "")
            )

    if status == "HT":
        st.info(
            "Devre arası değerlendirmesi: İkinci yarıda gol olup "
            "olmayacağını yalnızca ilk yarı skoru belirlemez."
        )


# ANA EKRAN

if not API_KEY:
    st.error("Streamlit Secrets bölümünde SPORTAPI_API_KEY bulunamadı.")
    st.stop()

if st.button("🔄 Canlı maçları yenile", type="primary"):
    st.rerun()

with st.spinner("Canlı maçlar getiriliyor..."):
    matches, errors = get_live_matches()

st.metric("🟢 Canlı maç sayısı", len(matches))

if not matches:
    st.warning("Şu anda API tarafından canlı maç bulunamadı.")
    for error in errors:
        st.code(error)
else:
    for match in matches:
        show_match(match)

st.divider()
st.caption(
    "Kaynak: SportAPI.ai • Baskı ve gol tehdidi mevcut maç "
    "istatistiklerinden yorumlanır. Kesin gol tahmini değildir."
)
