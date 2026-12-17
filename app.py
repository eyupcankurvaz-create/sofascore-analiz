import json
import random
import time
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="LiveScore AI - Gol Alarmi",
    page_icon="⚽",
    layout="wide",
)

# Tam ekran koyu arka plan ve kompakt tek-sayfa yerleşim
st.markdown(
    """
    <style>
      html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #0b1120 !important;
        color: #e2e8f0 !important;
        min-height: 100vh !important;
      }
      [data-testid="stHeader"] {
        background-color: transparent !important;
      }
      .block-container {
        padding-top: 2.4rem !important;
        padding-bottom: 0.75rem !important;
        max-width: 100% !important;
        min-height: 100vh !important;
        background-color: #0b1120 !important;
      }
      div[data-testid="stVerticalBlock"] > div {
        gap: 0.35rem !important;
      }
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #131c2e !important;
        border: 1px solid #1e293b !important;
        border-radius: 10px !important;
        padding: 0.5rem 0.75rem !important;
        margin-bottom: 0.2rem !important;
      }
      div[data-testid="stMetric"] {
        padding: 0 !important;
      }
      div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
      }
      div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-size: 1.45rem !important;
        line-height: 1.15 !important;
      }
      p, span, label, .stMarkdown {
        color: #e2e8f0 !important;
        margin-bottom: 0.1rem !important;
        line-height: 1.25 !important;
      }
      .stCaption, [data-testid="stCaptionContainer"] {
        color: #94a3b8 !important;
        margin-bottom: 0.1rem !important;
        line-height: 1.25 !important;
      }
      .stButton > button {
        background-color: #131c2e !important;
        color: #e2e8f0 !important;
        border: 1px solid #334155 !important;
      }
      .stButton > button:hover {
        border-color: #10b981 !important;
        color: #10b981 !important;
      }
      .stAlert {
        padding-top: 0.35rem !important;
        padding-bottom: 0.35rem !important;
        margin-bottom: 0.25rem !important;
      }
      iframe {
        display: block !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 1) UCRETLI API AYARLARI (BURADAN DUZENLE)
# ==========================================
API_CONFIG = {
    "enabled": False,  # Gercek API cekmek icin True yap
    "provider": "custom_rest",  # "custom_rest" | "api_football" | "sportmonks"
    "api_key": "",  # Ucretli API anahtarini buraya yaz
    "url": "",  # Canli mac endpoint URL
    "header_name": "x-apisports-key",
    "min_delta": 3,
}

REFRESH_SECONDS = 60

DEFAULT_MATCHES = [
    {
        "id": 1, "minute": 78, "home": "ARSENAL", "away": "CHELSEA", "score": "2 - 1",
        "goal_minutes": "19', 54' | 67'",
        "league": "EMIRATES STADIUM - PREMIER LEAGUE",
        "xg_home": 2.35, "xg_away": 0.92, "home_pressure": 84, "pressure_team": "ARSENAL",
        "shots_on_target_5": 3, "corners_5": 2, "dangerous_attacks": 18,
        "momentum_title": "EV SAHIBINDE SIDDETLI BASKI",
        "momentum_desc": "Arsenal ceza sahasinda abluka kurdu; Chelsea savunma blogu baskiya direniyor.",
        "last_prob": 82, "delta": 0,
    },
    {
        "id": 2, "minute": 82, "home": "REAL MADRID", "away": "ATLETICO MADRID", "score": "0 - 1",
        "goal_minutes": "- | 38'",
        "league": "BERNABEU - LA LIGA",
        "xg_home": 2.15, "xg_away": 0.78, "home_pressure": 81, "pressure_team": "REAL MADRID",
        "shots_on_target_5": 4, "corners_5": 3, "dangerous_attacks": 16,
        "momentum_title": "TAM HAKIMIYET - YOGUN SAVUNMA",
        "momentum_desc": "Atletico kendi ceza sahasina cekildi. Real Madrid ceza alanini zorluyor.",
        "last_prob": 80, "delta": 0,
    },
    {
        "id": 3, "minute": 64, "home": "BAYERN MUNICH", "away": "BORUSSIA DORTMUND", "score": "1 - 1",
        "goal_minutes": "27' | 41'",
        "league": "ALLIANZ ARENA - BUNDESLIGA",
        "xg_home": 1.72, "xg_away": 1.15, "home_pressure": 68, "pressure_team": "BAYERN MUNICH",
        "shots_on_target_5": 2, "corners_5": 1, "dangerous_attacks": 12,
        "momentum_title": "DUZENLI ATAK DALGALARI - YUKSEK TEMPO",
        "momentum_desc": "Bayern hucum yari sahasinda topa sahip; ceza sahasina girisler artti.",
        "last_prob": 68, "delta": 0,
    },
    {
        "id": 4, "minute": 71, "home": "INTER MILAN", "away": "JUVENTUS", "score": "1 - 2",
        "goal_minutes": "52' | 12', 63'",
        "league": "SAN SIRO - SERIE A",
        "xg_home": 1.48, "xg_away": 1.05, "home_pressure": 59, "pressure_team": "INTER MILAN",
        "shots_on_target_5": 2, "corners_5": 1, "dangerous_attacks": 9,
        "momentum_title": "DENGELI HUCUM - INTER ZORLUYOR",
        "momentum_desc": "Inter beraberlik icin yukleniyor; Juventus kontra atak ariyor.",
        "last_prob": 60, "delta": 0,
    },
    {
        "id": 5, "minute": 55, "home": "BARCELONA", "away": "SEVILLA", "score": "1 - 0",
        "goal_minutes": "33' | -",
        "league": "CAMP NOU - LA LIGA",
        "xg_home": 1.55, "xg_away": 0.45, "home_pressure": 74, "pressure_team": "BARCELONA",
        "shots_on_target_5": 2, "corners_5": 2, "dangerous_attacks": 11,
        "momentum_title": "BARCELONA RITMI ARTIRIYOR",
        "momentum_desc": "Barcelona kanatlardan etkili geliyor; ikinci gol arayisi hizlandi.",
        "last_prob": 63, "delta": 0,
    },
    {
        "id": 6, "minute": 49, "home": "GALATASARAY", "away": "BESIKTAS", "score": "0 - 0",
        "goal_minutes": "- | -",
        "league": "RAMS PARK - SUPER LIG",
        "xg_home": 1.25, "xg_away": 0.90, "home_pressure": 62, "pressure_team": "GALATASARAY",
        "shots_on_target_5": 1, "corners_5": 2, "dangerous_attacks": 8,
        "momentum_title": "DERBIDE TEMPO YUKSELIYOR",
        "momentum_desc": "Ikinci yari hizli basladi, iki takim da orta sahayi cabuk geciyor.",
        "last_prob": 54, "delta": 0,
    },
]


def calculate_metrics(m: dict) -> dict:
    total_xg = float(m.get("xg_home", 0)) + float(m.get("xg_away", 0))
    pressure_val = float(m.get("home_pressure", 50))
    shots_5 = int(m.get("shots_on_target_5", 0))
    corners_5 = int(m.get("corners_5", 0))

    pressure_index = round(min(9.9, max(3.5, (pressure_val / 10.0) + (shots_5 * 0.25))), 1)
    raw_prob = (total_xg * 17.0) + (shots_5 * 6.0) + (corners_5 * 3.0) + (pressure_val * 0.16)
    probability = int(min(96, max(40, round(raw_prob))))

    if probability >= 85:
        status = "ASIRI TEHLIKE"
        badge = "EN GUCLU GOL ADAYI"
        color = "#10b981"
    elif probability >= 75:
        status = "KRITIK TEHDIT"
        badge = "KRITIK BASKI"
        color = "#10b981"
    else:
        status = "ORTA-YUKSEK RISK"
        badge = "ALARM AKTIF"
        color = "#f59e0b"

    return {
        "probability": probability,
        "pressure_index": pressure_index,
        "status": status,
        "badge": badge,
        "color": color,
    }


def format_goal_minutes(item: dict, fallback: str = "- | -") -> str:
    if item.get("goalMinutes"):
        return str(item["goalMinutes"])
    if item.get("goal_minutes"):
        return str(item["goal_minutes"])

    events = item.get("events")
    if isinstance(events, list):
        home_mins = []
        away_mins = []
        for ev in events:
            if str(ev.get("type", "")).lower() == "goal":
                mins = str((ev.get("time") or {}).get("elapsed", "")).strip()
                extra = str((ev.get("time") or {}).get("extra", "")).strip()
                label = f"{mins}+{extra}'" if extra else (f"{mins}'" if mins else "")
                side = str((ev.get("team") or {}).get("side") or ev.get("side") or "").lower()
                if label:
                    if side == "away":
                        away_mins.append(label)
                    else:
                        home_mins.append(label)
        if home_mins or away_mins:
            h_txt = ", ".join(home_mins) if home_mins else "-"
            a_txt = ", ".join(away_mins) if away_mins else "-"
            return f"{h_txt} | {a_txt}"

    return fallback


def normalize_api_matches(raw_data, prev_matches: list) -> list:
    if isinstance(raw_data, list):
        items = raw_data
    elif isinstance(raw_data, dict):
        items = raw_data.get("response") or raw_data.get("data") or raw_data.get("matches") or []
    else:
        items = []

    prev_map = {m["id"]: m for m in prev_matches}
    result = []

    for idx, item in enumerate(items):
        teams = item.get("teams") or {}
        goals = item.get("goals") or {}
        fixture = item.get("fixture") or {}
        status_obj = fixture.get("status") or {}
        league_obj = item.get("league") or {}
        xg_obj = item.get("xg") or {}
        pressure_obj = item.get("pressure") or {}

        home_name = str(item.get("home") or (teams.get("home") or {}).get("name") or f"EV {idx + 1}").upper()
        away_name = str(item.get("away") or (teams.get("away") or {}).get("name") or f"DEP {idx + 1}").upper()
        home_goals = item.get("homeGoals", goals.get("home", 0))
        away_goals = item.get("awayGoals", goals.get("away", 0))
        minute = item.get("minute", status_obj.get("elapsed", 45))
        league_name = str(item.get("league") if isinstance(item.get("league"), str) else league_obj.get("name") or "CANLI LIG").upper()

        xg_home = float(item.get("xgHome", xg_obj.get("home", 1.2)))
        xg_away = float(item.get("xgAway", xg_obj.get("away", 0.9)))
        home_pressure = int(item.get("homePressure", pressure_obj.get("home", 55)))
        pressure_team = home_name if home_pressure >= 50 else away_name
        match_id = item.get("id") or fixture.get("id") or (idx + 1)
        prev = prev_map.get(match_id)

        result.append({
            "id": match_id,
            "minute": minute,
            "home": home_name,
            "away": away_name,
            "score": item.get("score") or f"{home_goals} - {away_goals}",
            "goal_minutes": format_goal_minutes(item, prev["goal_minutes"] if prev else "- | -"),
            "league": league_name,
            "xg_home": xg_home,
            "xg_away": xg_away,
            "home_pressure": home_pressure,
            "pressure_team": pressure_team,
            "shots_on_target_5": int(item.get("shotsOnTargetLast5", 2)),
            "corners_5": int(item.get("cornersLast5", 1)),
            "dangerous_attacks": int(item.get("dangerousAttacks", 10)),
            "momentum_title": item.get("momentumTitle") or f"{pressure_team} BASKI KURUYOR",
            "momentum_desc": item.get("momentumDesc") or "Canli istatistik akisindan anlik baski ve gol ihtimali hesaplandi.",
            "last_prob": prev["last_prob"] if prev else 60,
            "delta": 0,
        })

    return result


def fetch_external_matches(prev_matches: list):
    if not API_CONFIG["enabled"] or not API_CONFIG["api_key"]:
        return None

    endpoint = (API_CONFIG["url"] or "").strip()
    headers = {"User-Agent": "LiveScoreAI/1.0"}
    provider = API_CONFIG["provider"]

    if provider == "api_football":
        endpoint = endpoint or "https://v3.football.api-sports.io/fixtures?live=all"
        headers[API_CONFIG["header_name"] or "x-apisports-key"] = API_CONFIG["api_key"]
    elif provider == "sportmonks":
        base = endpoint or "https://api.sportmonks.com/v3/football/livescores/inplay"
        sep = "&" if "?" in base else "?"
        endpoint = f"{base}{sep}api_token={API_CONFIG['api_key']}"
    else:
        if not endpoint:
            return None
        headers[API_CONFIG["header_name"] or "Authorization"] = API_CONFIG["api_key"]

    req = Request(endpoint, headers=headers)
    with urlopen(req, timeout=10) as resp:
        raw_text = resp.read().decode("utf-8")
        data = json.loads(raw_text)
        return normalize_api_matches(data, prev_matches)


def scan_matches():
    current = st.session_state.matches
    try:
        api_list = fetch_external_matches(current)
        if api_list:
            current = api_list
        else:
            for m in current:
                if m["minute"] < 95:
                    m["minute"] = min(95, m["minute"] + 1)
                m["xg_home"] = max(0.5, m["xg_home"] + random.uniform(-0.03, 0.14))
                m["home_pressure"] = min(89, max(45, m["home_pressure"] + random.randint(-2, 4)))
                if random.random() > 0.72:
                    m["dangerous_attacks"] += 1
                    if random.random() > 0.55:
                        m["shots_on_target_5"] += 1
    except Exception as err:
        st.warning(f"Canlı API bağlantı hatası: {err}")

    threshold = int(API_CONFIG.get("min_delta", 3))
    new_alerts = []

    for m in current:
        new_prob = calculate_metrics(m)["probability"]
        diff = new_prob - int(m.get("last_prob", new_prob))
        m["delta"] = diff if diff > 0 else 0
        if diff >= threshold and new_prob >= 65:
            new_alerts.append((m, new_prob, diff))
        m["last_prob"] = new_prob

    st.session_state.matches = current
    st.session_state.alerts = new_alerts
    st.session_state.last_scan = time.time()
    st.session_state.updated_at = datetime.now().strftime("%H:%M:%S")


if "matches" not in st.session_state:
    st.session_state.matches = [dict(x) for x in DEFAULT_MATCHES]
if "last_scan" not in st.session_state:
    st.session_state.last_scan = time.time()
if "updated_at" not in st.session_state:
    st.session_state.updated_at = datetime.now().strftime("%H:%M:%S")
if "alerts" not in st.session_state:
    st.session_state.alerts = []
if "only_rising" not in st.session_state:
    st.session_state.only_rising = False
if "sound_on" not in st.session_state:
    st.session_state.sound_on = True

elapsed = int(time.time() - st.session_state.last_scan)
remaining = max(0, REFRESH_SECONDS - elapsed)
if remaining == 0:
    scan_matches()
    remaining = REFRESH_SECONDS

# Ust Bar
col_title, col_actions = st.columns([3, 2])
with col_title:
    st.markdown("**LIVESCORE AI • GOL ALARMI**")
    st.caption(f"CANLI TARAYICI AKTIF • 60 SANİYEDE BİR YENİLENİYOR • Sonraki Tarama: {remaining}sn • Güncellendi: {st.session_state.updated_at}")

with col_actions:
    b1, b2, b3, b4 = st.columns(4)
    if b1.button("↻ Şimdi Tara", use_container_width=True):
        scan_matches()
        st.rerun()
    if b2.button("Tümü (İlk 4)", use_container_width=True):
        st.session_state.only_rising = False
        st.rerun()
    if b3.button("Yükselenler", use_container_width=True):
        st.session_state.only_rising = True
        st.rerun()
    sound_label = "🔔 Ses Açık" if st.session_state.sound_on else "🔕 Ses Kapalı"
    if b4.button(sound_label, use_container_width=True):
        st.session_state.sound_on = not st.session_state.sound_on
        st.rerun()

# Gol ihtimali yükselen maç bildirimleri
if st.session_state.alerts:
    for alert_match, prob_val, diff_val in st.session_state.alerts:
        st.success(
            f"📈 GOL İHTİMALİ YÜKSELDİ (+%{diff_val}) • {alert_match['home']} {alert_match['score']} "
            f"[{alert_match['goal_minutes']}] {alert_match['away']} ({alert_match['minute']}') — Yeni İhtimal: %{prob_val}"
        )
    if st.session_state.sound_on:
        components.html(
            """
            <script>
            try {
              const ctx = new (window.AudioContext || window.webkitAudioContext)();
              const osc = ctx.createOscillator();
              const gain = ctx.createGain();
              osc.frequency.value = 660;
              gain.gain.value = 0.08;
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              setTimeout(() => { osc.stop(); ctx.close(); }, 180);
            } catch (e) {}
            </script>
            """,
            height=0,
        )

# Siralama ve ilk 4 mac
prepared = []
for m in st.session_state.matches:
    met = calculate_metrics(m)
    item = dict(m)
    item["metrics"] = met
    prepared.append(item)

if st.session_state.only_rising:
    prepared = [m for m in prepared if m.get("delta", 0) > 0]

prepared.sort(
    key=lambda x: (
        1 if x.get("delta", 0) > 0 else 0,
        x["metrics"]["probability"],
    ),
    reverse=True,
)

top4 = prepared[:4]

if not top4:
    st.info("Şu anda son taramada gol ihtimali yükselen yeni bir maç yok. 60 saniyelik tarama devam ediyor.")
else:
    for idx, m in enumerate(top4, start=1):
        met = m["metrics"]
        prob = met["probability"]
        pressure_idx = met["pressure_index"]
        status_txt = met["status"]
        badge_txt = met["badge"]
        color_hex = met["color"]
        home_p = int(m.get("home_pressure", 50))
        away_p = 100 - home_p
        delta_val = int(m.get("delta", 0))
        rising_tag = f" | ↑ YÜKSELDİ (+%{delta_val})" if delta_val > 0 else ""

        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([2.6, 4.1, 3.1, 2.2])

            with c1:
                st.markdown(f"**#{idx} • {m['minute']}' CANLI{rising_tag}** • **{m['home']}** `{m['score']}` **{m['away']}**")
                st.caption(f"Gol Dakikaları: {m['goal_minutes']} • {m['league']}")

            with c2:
                st.markdown(f"**HÜCUM BASKISI: {m['pressure_team']} BASKISI** ({m['home']} %{home_p} — {m['away']} %{away_p})")
                st.progress(min(100, max(0, home_p)) / 100.0)
                st.caption(
                    f"Baskı: {pressure_idx}/10 • {m['shots_on_target_5']} İsabetli Şut (5 dk) • "
                    f"{m['corners_5']} Korner • {m['dangerous_attacks']} Tehlikeli Atak"
                )

            with c3:
                st.markdown(f"**{m['momentum_title']}** • *{status_txt}*")
                st.caption(m["momentum_desc"])

            with c4:
                st.metric(label="GOL İHTİMALİ", value=f"%{prob}")
                st.caption(f"{badge_txt} ({color_hex})")

# 60 saniyelik otomatik yenileme tetikleyici
components.html(
    f"""
    <script>
      setTimeout(function() {{
        window.parent.location.reload();
      }}, {remaining * 1000});
    </script>
    """,
    height=0,
)
