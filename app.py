
import streamlit as st
import requests
import re
import time
from datetime import datetime

st.set_page_config(
    page_title="Canlı Maç Gol Analizi",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.main {background-color:#0e1117;}
.match-card {
    background:#1b2430;
    padding:22px;
    border-radius:15px;
    text-align:center;
    border:1px solid #303b49;
}
.team-name {font-size:20px;font-weight:700;}
.score {font-size:42px;font-weight:800;}
.small {color:#aab4c3;font-size:13px;}
.pressure-title {font-size:18px;font-weight:700;}
</style>
""", unsafe_allow_html=True)

st.title("⚽ Canlı Maç Gol Analizi")
st.caption("SofaScore bağlantısı üzerinden canlı skor, baskı ve gol tehdidi")

DEFAULT_URL = (
    "https://www.sofascore.com/tr/football/match/"
    "sporting-delhi-odisha-fc/RQubsPLHc#id:17212476"
)

if "match_url" not in st.session_state:
    st.session_state.match_url = DEFAULT_URL

if "match_id" not in st.session_state:
    st.session_state.match_id = "17212476"

with st.form("match_form"):
    url_input = st.text_input(
        "SofaScore maç bağlantısını yapıştır",
        value=st.session_state.match_url
    )
    submitted = st.form_submit_button("Maçı analiz et")

if submitted:
    match = re.search(r"(?:id:|/)(\d{6,})(?:\D|$)", url_input)
    if match:
        st.session_state.match_url = url_input
        st.session_state.match_id = match.group(1)
        st.success("Maç bağlantısı alındı.")
    else:
        st.error("Maç ID'si bulunamadı. SofaScore maç bağlantısını kontrol et.")

def get_json(url):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.sofascore.com/"
    }

    last_error = None

    for base in [
        "https://www.sofascore.com/api/v1",
        "https://api.sofascore.com/api/v1"
    ]:
        try:
            response = requests.get(
                base + url,
                headers=headers,
                timeout=12
            )

            if response.status_code == 200:
                return response.json(), None

            last_error = f"HTTP {response.status_code}"

        except requests.RequestException as exc:
            last_error = str(exc)
        except ValueError:
            last_error = "Sunucu geçerli JSON verisi döndürmedi."

    return None, last_error or "Veri alınamadı."

def number(value):
    if value is None:
        return 0.0

    try:
        text_value = str(value).replace("%", "").replace(",", ".")
        found = re.search(r"-?\d+(?:\.\d+)?", text_value)
        return float(found.group()) if found else 0.0
    except Exception:
        return 0.0

def get_statistics(data):
    result = {}

    if not isinstance(data, dict):
        return result

    periods = data.get("statistics", [])

    if isinstance(periods, dict):
        periods = periods.get("statistics", [])

    if not isinstance(periods, list):
        return result

    selected = None

    for period in periods:
        if period.get("period") == "ALL":
            selected = period
            break

    if selected is None and periods:
        selected = periods[0]

    if not selected:
        return result

    for group in selected.get("groups", []):
        for item in group.get("statisticsItems", []):
            name = str(item.get("name", "")).lower()
            home = number(item.get("home"))
            away = number(item.get("away"))

            if "total shots" in name or "shots total" in name:
                result["shots"] = (home, away)

            elif "shots on target" in name or "shot on target" in name:
                result["on_target"] = (home, away)

            elif "corner" in name:
                result["corners"] = (home, away)

            elif "ball possession" in name or "possession" in name:
                result["possession"] = (home, away)

            elif "big chances" in name:
                result["big_chances"] = (home, away)

            elif "shots inside box" in name:
                result["inside_box"] = (home, away)

            elif "dangerous attacks" in name:
                result["dangerous"] = (home, away)

    return result

def calculate_analysis(stats):
    shots = stats.get("shots", (0, 0))
    target = stats.get("on_target", (0, 0))
    corners = stats.get("corners", (0, 0))
    possession = stats.get("possession", (0, 0))
    big = stats.get("big_chances", (0, 0))
    inside = stats.get("inside_box", (0, 0))
    dangerous = stats.get("dangerous", (0, 0))

    pressure = [0.0, 0.0]
    threat = [0.0, 0.0]

    for i in range(2):
        pressure[i] = (
            shots[i] * 2.0
            + target[i] * 4.0
            + corners[i] * 1.5
            + possession[i] * 0.08
            + dangerous[i] * 0.25
            + big[i] * 5.0
        )

        threat[i] = (
            target[i] * 5.0
            + big[i] * 8.0
            + inside[i] * 1.5
            + shots[i] * 0.8
        )

    p_total = sum(pressure)
    t_total = sum(threat)

    pressure_pct = [
        round(pressure[0] / p_total * 100) if p_total else 50,
        round(pressure[1] / p_total * 100) if p_total else 50
    ]

    threat_pct = [
        round(threat[0] / t_total * 100) if t_total else 50,
        round(threat[1] / t_total * 100) if t_total else 50
    ]

    return pressure_pct, threat_pct

def get_minute(event):
    status = event.get("status", {})
    description = status.get("description", "")
    time_data = event.get("time", {})

    start = time_data.get("currentPeriodStartTimestamp")

    if start:
        try:
            elapsed = int(time.time() - int(start))
            minute = max(0, elapsed // 60)

            if description.lower() in ["1st half", "first half"]:
                return f"{minute}'"

            if description.lower() in ["2nd half", "second half"]:
                return f"{45 + minute}'"

            if description.lower() in ["extra time", "1st extra time"]:
                return f"{90 + minute}'"

        except Exception:
            pass

    return description or status.get("type", "Bilinmiyor")

def show_match():
    match_id = st.session_state.match_id

    event_data, event_error = get_json(f"/event/{match_id}")

    if not event_data:
        st.error("SofaScore maç bilgisi alınamadı.")
        st.warning(
            f"Bağlantı hatası: {event_error}. "
            "SofaScore erişimi engellemiş olabilir. Biraz sonra tekrar dene."
        )
        return

    event = event_data.get("event", event_data)

    home = event.get("homeTeam", {}).get("name", "Ev sahibi")
    away = event.get("awayTeam", {}).get("name", "Deplasman")

    home_score = event.get("homeScore", {}).get("current", 0)
    away_score = event.get("awayScore", {}).get("current", 0)

    status = event.get("status", {})
    status_type = status.get("type", "")
    status_desc = status.get("description", "")

    minute = get_minute(event)

    st.markdown(
        f"""
        <div class="match-card">
            <div class="small">{event.get("tournament", {}).get("name", "Futbol")}</div>
            <div style="display:flex;justify-content:space-around;align-items:center;margin-top:15px;">
                <div class="team-name">{home}</div>
                <div class="score">{home_score} - {away_score}</div>
                <div class="team-name">{away}</div>
            </div>
            <div style="color:#42d392;font-size:17px;font-weight:700;margin-top:10px;">
                {minute} · {status_desc}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if status_type not in ["inprogress", "live"]:
        st.info("Bu karşılaşma şu anda canlı görünmüyor. Veriler maç durumuna göre değişebilir.")
    
    stats_data, stats_error = get_json(
        f"/event/{match_id}/statistics"
    )

    if not stats_data:
        st.warning(
            "Skor alındı ancak canlı istatistikler alınamadı. "
            f"Detay: {stats_error}"
        )
        return

    stats = get_statistics(stats_data)

    if not stats:
        st.warning(
            "Bu maç için henüz analiz yapmaya yetecek istatistik verisi gelmedi."
        )
        return

    pressure, threat = calculate_analysis(stats)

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
        st.success(f"Şu an daha baskılı görünen takım: {home}")
    elif pressure[1] > pressure[0]:
        st.success(f"Şu an daha baskılı görünen takım: {away}")
    else:
        st.info("İki takımın baskı endeksi birbirine yakın.")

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
        "Mevcut şut, isabetli şut, korner ve diğer erişilebilir "
        "istatistiklerden oluşturulan göreceli göstergelerdir."
    )

    if not any(key in stats for key in ["shots", "on_target", "big_chances", "dangerous"]):
        st.warning(
            "İstatistiklerin bir kısmı eksik. Bu nedenle baskı ve tehdit "
            "göstergeleri sınırlı veriyle hesaplanmış olabilir."
        )

    st.caption(
        f"Son veri kontrolü: {datetime.now().strftime('%H:%M:%S')} "
        "| Otomatik yenileme: 30 saniye"
    )

if hasattr(st, "fragment"):
    @st.fragment(run_every="30s")
    def live_panel():
        show_match()

    live_panel()
else:
    st.warning(
        "Otomatik yenileme için Streamlit sürümünü güncelle: "
        "pip install --upgrade streamlit"
    )
    show_match()
