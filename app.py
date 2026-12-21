import math
import json
from datetime import datetime

import requests
import streamlit as st
import streamlit.components.v1 as components

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 5% 5%, #173c60 0%, transparent 30%),
        radial-gradient(circle at 95% 5%, #38245c 0%, transparent 30%),
        linear-gradient(135deg,#0b1220,#111c31 55%,#101426);
    color: white;
}
.block-container {
    max-width: 1800px;
    padding: 1.2rem 2rem 2rem;
}
.brand {
    font-size: 35px;
    font-weight: 950;
    letter-spacing: 2px;
}
.brand span {color:#39d6c4;}
.subtitle {
    color:#8fa8ca;
    font-size:12px;
    letter-spacing:2px;
}
.section-heading {
    font-size:21px;
    font-weight:900;
    margin:22px 0 8px;
    color:#e7efff;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#1a2b45,#17243b);
    border:1px solid #344d70;
    border-radius:16px;
    box-shadow:0 8px 25px #0003;
}
div[data-testid="stMetricLabel"] {
    color:#a9bfdc !important;
    font-weight:800;
}
div[data-testid="stMetricValue"] {
    color:white !important;
    font-weight:900;
}
.footer-text {
    color:#8da6c5;
    text-align:center;
    font-size:11px;
    padding:18px 4px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# API AYARLARI
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API anahtarı bulunamadı. Streamlit Cloud → Settings → Secrets bölümünü kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


def api_request(endpoint, params=None):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=18
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            return []

        return data.get("response", []) or []

    except Exception:
        return []


# Canlı maç listesi: 180 saniye
@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


# Maç istatistikleri: 60 saniye
@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


# Lig puan durumu: 1 saat
@st.cache_data(ttl=3600, show_spinner=False)
def get_standings(league_id, season):
    return api_request(
        "/standings",
        {"league": league_id, "season": season}
    )


# =====================================================
# ALARM OTURUM BİLGİLERİ
# =====================================================

if "miq_sent_alerts" not in st.session_state:
    st.session_state.miq_sent_alerts = set()

if "miq_pending_alert" not in st.session_state:
    st.session_state.miq_pending_alert = None

if "miq_active_alerts" not in st.session_state:
    st.session_state.miq_active_alerts = {}

if "miq_alert_goals" not in st.session_state:
    st.session_state.miq_alert_goals = 0

if "miq_alert_no_goal" not in st.session_state:
    st.session_state.miq_alert_no_goal = 0


# =====================================================
# LİG DURUMU - SADECE ARKA PLAN ANALİZİ
# =====================================================

def flatten_standings(response):
    rows = []

    for item in response or []:
        league = item.get("league", {})

        for group in league.get("standings", []) or []:
            rows.extend(group or [])

    return rows


def get_team_table_context(league_id, season, team_id):

    empty = {
        "rank": None,
        "points": None,
        "motivation": "Puan durumu bulunamadı",
        "detail": "Veri yok",
        "urgency": 0
    }

    if not league_id or not season or not team_id:
        return empty

    response = get_standings(league_id, season)
    rows = flatten_standings(response)

    if not rows:
        return empty

    current = None

    for row in rows:
        if row.get("team", {}).get("id") == team_id:
            current = row
            break

    if not current:
        return empty

    try:
        rank = int(current.get("rank"))
        points = int(current.get("points"))
    except (TypeError, ValueError):
        return empty

    total_teams = len(rows)
    description = (
        current.get("description") or ""
    ).lower()

    relegation_rows = [
        row for row in rows
        if "relegation" in (
            row.get("description") or ""
        ).lower()
    ]

    promotion_rows = [
        row for row in rows
        if "promotion" in (
            row.get("description") or ""
        ).lower()
    ]

    urgency = 0
    labels = []

    if "relegation" in description:
        labels.append("Küme düşme hattında")
        urgency = max(urgency, 3)

    elif relegation_rows:
        closest = min(
            relegation_rows,
            key=lambda x: abs(
                int(x.get("rank", 999)) - rank
            )
        )

        zone_rank = int(closest.get("rank", 999))
        point_gap = abs(
            points - int(closest.get("points", points))
        )

        if abs(rank - zone_rank) <= 2 or point_gap <= 4:
            labels.append("Küme düşme hattına yakın")
            urgency = max(urgency, 3)

    if "promotion" in description:
        labels.append("Yükselme / play-off hattında")
        urgency = max(urgency, 3)

    elif promotion_rows:
        closest = min(
            promotion_rows,
            key=lambda x: abs(
                int(x.get("rank", 999)) - rank
            )
        )

        zone_rank = int(closest.get("rank", 999))
        point_gap = abs(
            points - int(closest.get("points", points))
        )

        if abs(rank - zone_rank) <= 2 or point_gap <= 4:
            labels.append("Yükselme / play-off yarışına yakın")
            urgency = max(urgency, 2)

    first_place = min(
        rows,
        key=lambda x: int(x.get("rank", 999))
    )

    first_points = int(first_place.get("points", 0))
    title_gap = first_points - points

    if rank == 1:
        labels.append("Liderlik koltuğunda")
        urgency = max(urgency, 2)

    elif rank <= 3 and title_gap <= 6:
        labels.append("Şampiyonluk yarışında")
        urgency = max(urgency, 2)

    if not labels:
        if total_teams and rank >= total_teams - 3:
            labels.append("Alt sıralarda")
            urgency = 1
        else:
            labels.append("Orta sıralarda")

    return {
        "rank": rank,
        "points": points,
        "motivation": " • ".join(labels),
        "detail": f"{rank}. sıra • {points} puan",
        "urgency": urgency
    }


def match_motivation_text(home_context, away_context):

    home_urgency = home_context["urgency"]
    away_urgency = away_context["urgency"]

    if home_urgency >= 2 and away_urgency >= 2:
        return "İki takımın da puan hedefi önemli"

    if home_urgency >= 2:
        return "Ev sahibi için puan baskısı yüksek"

    if away_urgency >= 2:
        return "Deplasman için puan baskısı yüksek"

    if home_urgency == 1 or away_urgency == 1:
        return "Alt sıra mücadelesi etkili olabilir"

    return "Belirgin puan baskısı tespit edilmedi"


# =====================================================
# İSTATİSTİK YARDIMCILARI
# =====================================================

def number(value):

    if value is None:
        return 0.0

    if isinstance(value, str):
        value = value.replace("%", "").strip()

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def get_stat(stats, *names):

    for name in names:
        for row in stats or []:
            if row.get("type") == name:
                return number(row.get("value"))

    return 0.0


def get_team_stats(stats_response, team_id):

    for item in stats_response or []:
        if item.get("team", {}).get("id") == team_id:
            return item.get("statistics", []) or []

    return []


def read_team_metrics(stats):

    return {
        "shots": get_stat(stats, "Total Shots"),
        "target": get_stat(stats, "Shots on Goal"),
        "inside": get_stat(
            stats,
            "Shots insidebox",
            "Shots Inside Box"
        ),
        "corners": get_stat(stats, "Corner Kicks"),
        "big": get_stat(stats, "Big Chances"),
        "possession": get_stat(stats, "Ball Possession")
    }


def team_attack_rate_per90(metrics, minute):

    elapsed = max(float(minute), 10.0)
    scale = 90.0 / elapsed

    shots90 = metrics["shots"] * scale
    target90 = metrics["target"] * scale
    inside90 = metrics["inside"] * scale
    corners90 = metrics["corners"] * scale
    big90 = metrics["big"] * scale

    rate = (
        0.18
        + target90 * 0.055
        + inside90 * 0.018
        + shots90 * 0.006
        + corners90 * 0.004
        + big90 * 0.10
    )

    return max(0.08, min(2.20, rate))


def team_pressure_score(metrics):

    return (
        metrics["target"] * 5.0
        + metrics["inside"] * 2.2
        + metrics["shots"] * 0.65
        + metrics["corners"] * 1.1
        + metrics["big"] * 5.0
        + metrics["possession"] * 0.06
    )


def poisson_at_least_one(expected_goals):

    expected_goals = max(0.0, expected_goals)

    return round(
        (1.0 - math.exp(-expected_goals)) * 100.0,
        1
    )


def remaining_minutes(minute, status_short):

    if status_short == "HT":
        return 45, "İKİNCİ YARI"

    if status_short == "ET":
        return max(0, 120 - minute), "UZATMALAR"

    if minute <= 45:
        return max(0, 45 - minute), "İLK YARI"

    return max(0, 90 - minute), "İKİNCİ YARI"


# =====================================================
# MAÇ ANALİZİ
# =====================================================

def analyze_live_match(match, stats_response):

    fixture = match.get("fixture", {})
    status = fixture.get("status", {})
    status_short = status.get("short", "")
    minute = status.get("elapsed")

    if minute is None:
        return None

    minute = int(minute)

    if minute < 10:
        return None

    if status_short not in ("1H", "2H", "LIVE", "HT"):
        return None

    if status_short != "HT" and minute >= 90:
        return None

    teams = match.get("teams", {})
    home_team = teams.get("home", {})
    away_team = teams.get("away", {})

    home = home_team.get("name", "Ev sahibi")
    away = away_team.get("name", "Deplasman")

    home_id = home_team.get("id")
    away_id = away_team.get("id")

    home_stats = get_team_stats(stats_response, home_id)
    away_stats = get_team_stats(stats_response, away_id)

    if not home_stats or not away_stats:
        return None

    home_metrics = read_team_metrics(home_stats)
    away_metrics = read_team_metrics(away_stats)

    goals = match.get("goals", {})
    home_goals = int(goals.get("home") or 0)
    away_goals = int(goals.get("away") or 0)

    remaining, period_label = remaining_minutes(
        minute,
        status_short
    )

    if remaining <= 0:
        return None

    home_rate = team_attack_rate_per90(
        home_metrics,
        minute
    )

    away_rate = team_attack_rate_per90(
        away_metrics,
        minute
    )

    # Geride olan takımın hücum eğilimine sınırlı etki
    if home_goals < away_goals and minute >= 55:
        home_rate *= 1.08
        away_rate *= 0.97

    elif away_goals < home_goals and minute >= 55:
        away_rate *= 1.08
        home_rate *= 0.97

    # Puan tablosu arka planda okunur.
    # Ekranda hiçbir puan/sıralama bilgisi gösterilmez.
    league = match.get("league", {})
    league_id = league.get("id")
    season = league.get("season")

    home_table = get_team_table_context(
        league_id,
        season,
        home_id
    )

    away_table = get_team_table_context(
        league_id,
        season,
        away_id
    )

    motivation_text = match_motivation_text(
        home_table,
        away_table
    )

    motivation_score = (
        home_table["urgency"] +
        away_table["urgency"]
    )

    home_expected = home_rate * remaining / 90.0
    away_expected = away_rate * remaining / 90.0

    total_expected = home_expected + away_expected

    goal_probability = poisson_at_least_one(
        total_expected
    )

    home_score_probability = poisson_at_least_one(
        home_expected
    )

    away_score_probability = poisson_at_least_one(
        away_expected
    )

    rate_sum = home_rate + away_rate

    home_next_goal_share = (
        round(home_rate / rate_sum * 100, 1)
        if rate_sum else 50.0
    )

    away_next_goal_share = round(
        100.0 - home_next_goal_share,
        1
    )

    home_pressure = team_pressure_score(home_metrics)
    away_pressure = team_pressure_score(away_metrics)

    if home_pressure > away_pressure * 1.12:
        pressure_team = home
    elif away_pressure > home_pressure * 1.12:
        pressure_team = away
    else:
        pressure_team = "İki takım dengede"

    if home_rate > away_rate * 1.12:
        likely_next_team = home
    elif away_rate > home_rate * 1.12:
        likely_next_team = away
    else:
        likely_next_team = "Belirgin üstünlük yok"

    # Devre bazlı olasılıklar
    first_probability = None
    second_probability = None
    first_remaining = 0
    second_remaining = 0

    if status_short in ("1H", "LIVE") and minute <= 45:

        first_remaining = max(0, 45 - minute)

        first_probability = poisson_at_least_one(
            (home_rate + away_rate)
            * first_remaining / 90.0
        )

        second_probability = poisson_at_least_one(
            (home_rate + away_rate) * 45.0 / 90.0
        )

        second_label = "TAHMİNİ İKİNCİ YARI"

    elif status_short == "HT":

        second_remaining = 45

        second_probability = poisson_at_least_one(
            (home_rate + away_rate) * 45.0 / 90.0
        )

        second_label = "İKİNCİ YARI"

    else:

        second_remaining = remaining
        second_probability = goal_probability
        second_label = "KALAN İKİNCİ YARI"

    available_signals = sum([
        home_metrics["shots"] > 0 or away_metrics["shots"] > 0,
        home_metrics["target"] > 0 or away_metrics["target"] > 0,
        home_metrics["inside"] > 0 or away_metrics["inside"] > 0,
        home_metrics["corners"] > 0 or away_metrics["corners"] > 0
    ])

    if available_signals >= 3:
        data_quality = "Orta"
    elif available_signals >= 1:
        data_quality = "Sınırlı"
    else:
        data_quality = "Çok sınırlı"

    # Güçlü alarm şartları
    if home_pressure > away_pressure * 1.18:
        alarm_team = home
        leader_metrics = home_metrics
        pressure_gap = (
            (home_pressure - away_pressure)
            / max(home_pressure, 1)
        ) * 100

    elif away_pressure > home_pressure * 1.18:
        alarm_team = away
        leader_metrics = away_metrics
        pressure_gap = (
            (away_pressure - home_pressure)
            / max(away_pressure, 1)
        ) * 100

    else:
        alarm_team = None
        leader_metrics = None
        pressure_gap = 0.0

    corroborating_signals = 0

    if leader_metrics:
        corroborating_signals = sum([
            leader_metrics["target"] >= 3,
            leader_metrics["inside"] >= 5,
            leader_metrics["shots"] >= 9,
            leader_metrics["corners"] >= 3,
            leader_metrics["big"] >= 1
        ])

    strong_alert = bool(
        alarm_team
        and goal_probability >= 62
        and pressure_gap >= 18
        and corroborating_signals >= 2
        and available_signals >= 3
        and remaining >= 5
    )

    return {
        "fixture_id": fixture.get("id"),
        "total_goals": home_goals + away_goals,
        "strong_alert": strong_alert,
        "alarm_team": alarm_team or "Belirgin üstünlük yok",
        "pressure_gap": round(pressure_gap, 1),
        "corroborating_signals": corroborating_signals,
        "home": home,
        "away": away,
        "minute": minute,
        "score": f"{home_goals} - {away_goals}",
        "probability": goal_probability,
        "home_score_probability": home_score_probability,
        "away_score_probability": away_score_probability,
        "home_next_goal_share": home_next_goal_share,
        "away_next_goal_share": away_next_goal_share,
        "likely_next_team": likely_next_team,
        "pressure_team": pressure_team,
        "first_probability": first_probability,
        "first_remaining": first_remaining,
        "second_probability": second_probability,
        "second_remaining": second_remaining,
        "second_label": second_label,
        "period_label": period_label,
        "data_quality": data_quality,
        "home_pressure": home_pressure,
        "away_pressure": away_pressure,

        # Puan ihtiyacı yalnızca arka planda tutulur.
        "motivation_score": motivation_score,
        "motivation_text": motivation_text
    }


# =====================================================
# MAÇ KARTI
# LİG PUANI VE PUAN İHTİYACI GÖSTERİLMEZ
# =====================================================

def show_match_card(item, rank):

    with st.container(border=True):

        st.markdown(
            f"**#{rank}  {item['home']} – {item['away']}**"
        )

        st.markdown(
            f"<span style='color:#9db8d8'>"
            f"{item['minute']}' • CANLI</span>",
            unsafe_allow_html=True
        )

        score_col, probability_col = st.columns(2)

        with score_col:
            st.markdown(
                f"<h2 style='margin:0'>{item['score']}</h2>",
                unsafe_allow_html=True
            )
            st.caption("Güncel skor")

        with probability_col:
            st.metric(
                f"KALAN {item['period_label']} GOL İHTİMALİ",
                f"%{item['probability']}"
            )
            st.caption(
                f"Veri seviyesi: {item['data_quality']}"
            )

        st.divider()

        st.markdown("**⚽ SONRAKİ GOLÜ ATMA DAĞILIMI**")

        home_col, away_col = st.columns(2)

        with home_col:
            st.metric(
                item["home"],
                f"%{item['home_next_goal_share']}"
            )
            st.caption(
                f"Kalan sürede gol atma: "
                f"%{item['home_score_probability']}"
            )

        with away_col:
            st.metric(
                item["away"],
                f"%{item['away_next_goal_share']}"
            )
            st.caption(
                f"Kalan sürede gol atma: "
                f"%{item['away_score_probability']}"
            )

        st.progress(
            max(
                0.0,
                min(
                    1.0,
                    item["home_next_goal_share"] / 100
                )
            )
        )

        st.caption(
            "Dağılım, gol olması durumunda takımların göreli payıdır."
        )

        st.divider()

        st.markdown("**🔥 MAÇ BASKI ANALİZİ**")

        st.write(
            f"**Baskı durumu:** {item['pressure_team']}"
        )

        st.write(
            f"**Hücum verilerine göre öne çıkan:** "
            f"{item['likely_next_team']}"
        )

        st.divider()

        st.markdown("**DEVRELERE GÖRE GOL BEKLENTİSİ**")

        first_col, second_col = st.columns(2)

        with first_col:

            if item["first_probability"] is None:
                st.metric("İLK YARI", "TAMAMLANDI")

            else:
                st.metric(
                    "KALAN İLK YARI",
                    f"%{item['first_probability']}"
                )

                st.caption(
                    f"Kalan süre: {item['first_remaining']} dakika"
                )

        with second_col:

            if item["second_probability"] is None:
                st.metric("İKİNCİ YARI", "TAMAMLANDI")

            else:
                st.metric(
                    item["second_label"],
                    f"%{item['second_probability']}"
                )

                if item["second_remaining"]:
                    st.caption(
                        f"Kalan süre: {item['second_remaining']} dakika"
                    )

        if item.get("strong_alert"):

            st.success(
                f"🔔 GÜÇLÜ SİNYAL: {item['alarm_team']} baskısı "
                f"• Baskı farkı %{item['pressure_gap']:.0f}"
            )

        elif item.get("probability", 0) >= 45:

            st.warning(
                "Orta seviye sinyal • Alarm koşulları henüz tamamlanmadı"
            )

        st.caption(
            f"Alarm kontrolü: "
            f"{item.get('corroborating_signals', 0)}/5 destekleyici gösterge "
            f"• Baskı farkı: %{item.get('pressure_gap', 0)}"
        )

        if item["data_quality"] == "Çok sınırlı":

            st.warning(
                "İstatistik verisi yetersiz. Tahmin güvenilirliği düşüktür."
            )

        elif item["data_quality"] == "Sınırlı":

            st.info(
                "Bazı temel istatistikler eksik. "
                "Tahmin belirsizliği yüksek olabilir."
            )


# =====================================================
# ALARM SONUÇ TAKİBİ
# =====================================================

def update_alert_results(live_matches):

    live_by_id = {
        m.get("fixture", {}).get("id"): m
        for m in live_matches
        if m.get("fixture", {}).get("id")
    }

    for fixture_id, alert in list(
        st.session_state.miq_active_alerts.items()
    ):

        current = live_by_id.get(fixture_id)

        if not current:
            continue

        goals = current.get("goals", {})

        total = (
            int(goals.get("home") or 0)
            + int(goals.get("away") or 0)
        )

        if total > alert["starting_goals"]:

            st.session_state.miq_alert_goals += 1
            del st.session_state.miq_active_alerts[fixture_id]

        elif current.get("fixture", {}).get(
            "status", {}
        ).get("short") in ("FT", "AET", "PEN"):

            st.session_state.miq_alert_no_goal += 1
            del st.session_state.miq_active_alerts[fixture_id]


def queue_strong_alert(item):

    key = f"{item['fixture_id']}-{item['period_label']}"

    if (
        item.get("strong_alert")
        and key not in st.session_state.miq_sent_alerts
    ):

        st.session_state.miq_sent_alerts.add(key)

        st.session_state.miq_active_alerts[item["fixture_id"]] = {
            "starting_goals": item["total_goals"],
            "team": item["alarm_team"]
        }

        st.session_state.miq_pending_alert = {
            "id": key,
            "title": "MATCH IQ • Güçlü gol sinyali",
            "body": (
                f"{item['home']} - {item['away']} | "
                f"{item['minute']}. dakika | "
                f"{item['alarm_team']} baskısı | "
                f"kalan devre tahmini %{item['probability']}"
            )
        }


# =====================================================
# TARAYICI SES VE BİLDİRİM
# =====================================================

def browser_alert_control():

    payload = json.dumps(
        st.session_state.miq_pending_alert or {},
        ensure_ascii=False
    ).replace("</", "<\\/")

    components.html(f"""
    <div style="font-family:Arial;background:#14243a;color:#eaf2ff;
                border:1px solid #385477;border-radius:12px;padding:10px;">
      <button id="miq-enable" style="background:#20c7b5;color:#071522;
        border:0;border-radius:8px;padding:10px 14px;
        font-weight:800;cursor:pointer;">
        🔔 Bildirim ve sesi etkinleştir
      </button>

      <span id="miq-status" style="font-size:12px;margin-left:8px;">
        Butona bir kez basarak ses ve bildirim izni ver.
      </span>
    </div>

    <script>
    (() => {{
      const data = {payload};
      const status = document.getElementById("miq-status");
      const button = document.getElementById("miq-enable");

      function playBeep() {{
        try {{
          const AudioCtx = window.AudioContext || window.webkitAudioContext;
          if (!AudioCtx) return;

          const ctx = new AudioCtx();
          if (ctx.state === "suspended") ctx.resume();

          const osc = ctx.createOscillator();
          const gain = ctx.createGain();

          osc.type = "sine";
          osc.frequency.value = 880;

          gain.gain.setValueAtTime(0.001, ctx.currentTime);
          gain.gain.exponentialRampToValueAtTime(
            0.18, ctx.currentTime + 0.04
          );
          gain.gain.exponentialRampToValueAtTime(
            0.001, ctx.currentTime + 0.45
          );

          osc.connect(gain);
          gain.connect(ctx.destination);

          osc.start();
          osc.stop(ctx.currentTime + 0.48);

        }} catch(e) {{}}
      }}

      function sendAlert() {{

        if (!data.id) return;

        if (localStorage.getItem("miq_last_alert") === data.id) {
          return;
        }

        localStorage.setItem("miq_last_alert", data.id);

        playBeep();

        if (
          "Notification" in window &&
          Notification.permission === "granted"
        ) {{
          try {{
            new Notification(data.title, {{
              body: data.body,
              tag: data.id
            }});
          }} catch(e) {{}}
        }}
      }}

      button.addEventListener("click", async () => {{

        try {{

          if ("Notification" in window) {{

            const permission =
              await Notification.requestPermission();

            status.textContent =
              permission === "granted"
              ? "İzin verildi. Uygulama sekmesi açıkken uyarı alabilirsin."
              : "Bildirim izni verilmedi; ses için uygulama sekmesi açık kalmalı.";

          }} else {{

            status.textContent =
              "Bu tarayıcı masaüstü bildirimini desteklemiyor.";
          }}

          localStorage.setItem("miq_sound_enabled", "1");

          playBeep();

          if (data.id) sendAlert();

        }} catch(e) {{

          status.textContent =
            "Tarayıcı izni engelledi. Site izinlerini kontrol et.";
        }}
      }});

      if (
        localStorage.getItem("miq_sound_enabled") === "1"
        && data.id
      ) {{
        sendAlert();
      }}

    }})();
    </script>
    """, height=78)


# =====================================================
# ANA EKRAN
# =====================================================

st.markdown(
    '<div class="brand">MATCH <span>IQ</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">LIVE MATCH CENTER • NEXT GOAL RADAR</div>',
    unsafe_allow_html=True
)

browser_alert_control()

st.markdown(
    '<div class="section-heading">'
    '🔥 SONRAKİ GOL İÇİN EN GÜÇLÜ 4 CANLI MAÇ'
    '</div>',
    unsafe_allow_html=True
)

st.caption(
    "Canlı maç istatistikleri ve takımların lig hedefleri "
    "birlikte değerlendirilir."
)


# =====================================================
# 60 SANİYELİK OTOMATİK TARAMA
# =====================================================

@st.fragment(run_every=60)
def goal_radar():

    current_live = get_live_matches()

    update_alert_results(current_live)

    if not current_live:
        st.warning("Şu anda canlı maç bulunamadı.")
        return

    analyzed = []

    for match in current_live:

        fixture = match.get("fixture", {})
        fixture_id = fixture.get("id")

        if not fixture_id:
            continue

        minute = fixture.get(
            "status", {}
        ).get("elapsed")

        status = fixture.get(
            "status", {}
        ).get("short", "")

        if minute is None or int(minute) < 10:
            continue

        if status not in ("1H", "2H", "LIVE", "HT"):
            continue

        stats = get_fixture_stats(fixture_id)

        result = analyze_live_match(match, stats)

        if result:
            analyzed.append(result)
            queue_strong_alert(result)

    if not analyzed:

        st.info(
            "Şu anda yeterli istatistik verisi bulunan canlı maç yok."
        )
        return

    # Gol olasılığı ana kriter.
    # Lig puan ihtiyacı yalnızca eşitliğe yakın maçlarda
    # yardımcı sıralama kriteri olarak kullanılır.
    analyzed.sort(
        key=lambda x: (
            x["probability"],
            max(
                x["home_pressure"],
                x["away_pressure"]
            ),
            x["motivation_score"]
        ),
        reverse=True
    )

    top_four = analyzed[:4]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "TARANAN CANLI MAÇ",
            len(current_live)
        )

    with col2:
        st.metric(
            "ANALİZ EDİLEN",
            len(analyzed)
        )

    with col3:
        st.metric(
            "GÖSTERİLEN",
            len(top_four)
        )

    for row_start in range(0, len(top_four), 2):

        cols = st.columns(2)

        for offset, col in enumerate(cols):

            idx = row_start + offset

            if idx >= len(top_four):
                continue

            with col:
                show_match_card(
                    top_four[idx],
                    idx + 1
                )

    st.divider()

    st.markdown("**🔎 ALARM SONUÇ TAKİBİ**")

    track1, track2, track3 = st.columns(3)

    track1.metric(
        "Alarm sonrası gol",
        st.session_state.miq_alert_goals
    )

    track2.metric(
        "Gol olmadan biten alarm",
        st.session_state.miq_alert_no_goal
    )

    track3.metric(
        "Takipteki alarm",
        len(st.session_state.miq_active_alerts)
    )

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} • "
        "Ekran: 60 saniye • "
        "Canlı maç listesi: 180 saniye • "
        "Puan durumu: 1 saat"
    )


goal_radar()


st.markdown(
    "<div class='footer-text'>MATCH IQ • SONRAKİ GOL ANALİZİ</div>",
    unsafe_allow_html=True
)

st.caption(
    "Önemli: Yüzdeler API-Football istatistiklerinden türetilen "
    "yaklaşık model tahminleridir. Lig puan ihtiyacı arka planda "
    "yardımcı kriter olarak kullanılır. Bu tahminler gerçek xG "
    "veya garanti bahis sonucu değildir."
)
