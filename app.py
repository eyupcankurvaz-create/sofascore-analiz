import streamlit as st
import streamlit.components.v1 as components
import requests
import math
import json
from datetime import datetime

st.set_page_config(
    page_title="MATCH IQ",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#0b1220,#172943,#101426);
    color: white;
}
.block-container {
    max-width: 1700px;
    padding-top: 1.2rem;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(145deg,#1a2b45,#17243b);
    border: 1px solid #344d70;
    border-radius: 16px;
}
.brand {
    font-size: 36px;
    font-weight: 950;
    letter-spacing: 2px;
}
.brand span {color:#39d6c4;}
.subtitle {
    color:#9bb1d0;
    letter-spacing:2px;
    font-size:12px;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API
# =====================================================

try:
    API_KEY = st.secrets["API_FOOTBALL_KEY"]
except Exception:
    st.error("API_FOOTBALL_KEY bulunamadı. Streamlit Secrets bölümünü kontrol et.")
    st.stop()

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


def api_request(endpoint, params=None):
    try:
        r = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            params=params,
            timeout=15
        )
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            return []
        return data.get("response", []) or []
    except Exception:
        return []


@st.cache_data(ttl=180, show_spinner=False)
def get_live_matches():
    return api_request("/fixtures", {"live": "all"})


@st.cache_data(ttl=60, show_spinner=False)
def get_fixture_stats(fixture_id):
    return api_request(
        "/fixtures/statistics",
        {"fixture": fixture_id}
    )


@st.cache_data(ttl=3600, show_spinner=False)
def get_standings(league_id, season):
    return api_request(
        "/standings",
        {"league": league_id, "season": season}
    )


# =====================================================
# SESSION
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
# PUAN DURUMU - ARKA PLAN
# =====================================================

def table_context(league_id, season, team_id):
    result = {"urgency": 0}

    if not league_id or not season or not team_id:
        return result

    response = get_standings(league_id, season)

    rows = []
    for item in response:
        for group in item.get("league", {}).get("standings", []):
            rows.extend(group)

    if not rows:
        return result

    team_row = None

    for row in rows:
        if row.get("team", {}).get("id") == team_id:
            team_row = row
            break

    if not team_row:
        return result

    try:
        rank = int(team_row.get("rank", 0))
        points = int(team_row.get("points", 0))
    except (TypeError, ValueError):
        return result

    total = len(rows)
    description = (
        team_row.get("description") or ""
    ).lower()

    urgency = 0

    if "relegation" in description:
        urgency = 3

    elif "promotion" in description:
        urgency = 3

    elif rank <= 3:
        urgency = 2

    elif total and rank >= total - 3:
        urgency = 1

    # Yakın puan ve sıralama farklarını da hesaba kat.
    for other in rows:
        other_description = (
            other.get("description") or ""
        ).lower()

        if "relegation" in other_description:
            try:
                gap = abs(
                    points - int(other.get("points", points))
                )
                rank_gap = abs(
                    rank - int(other.get("rank", rank))
                )
                if gap <= 4 or rank_gap <= 2:
                    urgency = max(urgency, 2)
            except (TypeError, ValueError):
                pass

        if "promotion" in other_description:
            try:
                gap = abs(
                    points - int(other.get("points", points))
                )
                rank_gap = abs(
                    rank - int(other.get("rank", rank))
                )
                if gap <= 4 or rank_gap <= 2:
                    urgency = max(urgency, 2)
            except (TypeError, ValueError):
                pass

    result["urgency"] = urgency
    return result


# =====================================================
# İSTATİSTİKLER
# =====================================================

def num(value):
    try:
        if isinstance(value, str):
            value = value.replace("%", "").strip()
        return float(value or 0)
    except (ValueError, TypeError):
        return 0.0


def stat_value(stats, *names):
    for item in stats:
        if item.get("type") in names:
            return num(item.get("value"))
    return 0.0


def team_stats(response, team_id):
    for item in response:
        if item.get("team", {}).get("id") == team_id:
            return item.get("statistics", [])
    return []


def read_metrics(stats):
    return {
        "shots": stat_value(stats, "Total Shots"),
        "target": stat_value(stats, "Shots on Goal"),
        "inside": stat_value(
            stats, "Shots insidebox", "Shots Inside Box"
        ),
        "corners": stat_value(stats, "Corner Kicks"),
        "big": stat_value(stats, "Big Chances"),
        "possession": stat_value(stats, "Ball Possession")
    }


def pressure_score(m):
    return (
        m["target"] * 5
        + m["inside"] * 2.2
        + m["shots"] * 0.65
        + m["corners"] * 1.1
        + m["big"] * 5
        + m["possession"] * 0.06
    )


def attack_rate(m, minute):
    scale = 90 / max(minute, 10)

    shots = m["shots"] * scale
    target = m["target"] * scale
    inside = m["inside"] * scale
    corners = m["corners"] * scale
    big = m["big"] * scale

    rate = (
        0.18
        + target * 0.055
        + inside * 0.018
        + shots * 0.006
        + corners * 0.004
        + big * 0.10
    )

    return max(0.08, min(2.2, rate))


def probability(expected):
    return round(
        (1 - math.exp(-max(0, expected))) * 100,
        1
    )


# =====================================================
# MAÇ ANALİZİ
# =====================================================

def analyze_match(match):
    fixture = match.get("fixture", {})
    status = fixture.get("status", {})
    minute = status.get("elapsed")
    short = status.get("short")

    if minute is None or int(minute) < 10:
        return None

    minute = int(minute)

    if short not in ("1H", "2H", "LIVE", "HT"):
        return None

    if short != "HT" and minute >= 90:
        return None

    teams = match.get("teams", {})
    home = teams.get("home", {})
    away = teams.get("away", {})

    home_id = home.get("id")
    away_id = away.get("id")

    stats_response = get_fixture_stats(fixture.get("id"))

    hs = team_stats(stats_response, home_id)
    aws = team_stats(stats_response, away_id)

    if not hs or not aws:
        return None

    hm = read_metrics(hs)
    am = read_metrics(aws)

    home_name = home.get("name", "Ev sahibi")
    away_name = away.get("name", "Deplasman")

    goals = match.get("goals", {})
    hg = int(goals.get("home") or 0)
    ag = int(goals.get("away") or 0)

    # Lig motivasyonu arka planda kullanılır.
    league = match.get("league", {})
    home_table = table_context(
        league.get("id"), league.get("season"), home_id
    )
    away_table = table_context(
        league.get("id"), league.get("season"), away_id
    )

    motivation = (
        home_table["urgency"] + away_table["urgency"]
    )

    hr = attack_rate(hm, minute)
    ar = attack_rate(am, minute)

    if hg < ag and minute >= 55:
        hr *= 1.08
    elif ag < hg and minute >= 55:
        ar *= 1.08

    if short == "HT":
        remaining = 45
        period = "İKİNCİ YARI"
    elif minute <= 45:
        remaining = max(0, 45 - minute)
        period = "İLK YARI"
    else:
        remaining = max(0, 90 - minute)
        period = "İKİNCİ YARI"

    if remaining <= 0:
        return None

    total_rate = hr + ar

    total_probability = probability(
        total_rate * remaining / 90
    )

    home_probability = probability(
        hr * remaining / 90
    )

    away_probability = probability(
        ar * remaining / 90
    )

    home_share = (
        round(hr / total_rate * 100, 1)
        if total_rate else 50
    )
    away_share = round(100 - home_share, 1)

    hp = pressure_score(hm)
    ap = pressure_score(am)

    if hp > ap * 1.12:
        pressure_team = home_name
    elif ap > hp * 1.12:
        pressure_team = away_name
    else:
        pressure_team = "Dengeli"

    if hr > ar * 1.12:
        next_team = home_name
    elif ar > hr * 1.12:
        next_team = away_name
    else:
        next_team = "Belirgin üstünlük yok"

    if hp > ap * 1.18:
        leader = hm
        alarm_team = home_name
        gap = (hp - ap) / max(hp, 1) * 100
    elif ap > hp * 1.18:
        leader = am
        alarm_team = away_name
        gap = (ap - hp) / max(ap, 1) * 100
    else:
        leader = None
        alarm_team = None
        gap = 0

    signals = 0
    if leader:
        signals = sum([
            leader["target"] >= 3,
            leader["inside"] >= 5,
            leader["shots"] >= 9,
            leader["corners"] >= 3,
            leader["big"] >= 1
        ])

    available = sum([
        hm["shots"] > 0 or am["shots"] > 0,
        hm["target"] > 0 or am["target"] > 0,
        hm["inside"] > 0 or am["inside"] > 0,
        hm["corners"] > 0 or am["corners"] > 0
    ])

    strong_alert = bool(
        alarm_team
        and total_probability >= 62
        and gap >= 18
        and signals >= 2
        and available >= 3
        and remaining >= 5
    )

    first_probability = None
    second_probability = None

    if short == "HT":
        second_probability = probability(total_rate * 45 / 90)

    elif minute <= 45:
        first_probability = probability(
            total_rate * max(0, 45 - minute) / 90
        )
        second_probability = probability(total_rate * 45 / 90)

    else:
        second_probability = total_probability

    return {
        "id": fixture.get("id"),
        "home": home_name,
        "away": away_name,
        "minute": minute,
        "score": f"{hg} - {ag}",
        "goals": hg + ag,
        "period": period,
        "probability": total_probability,
        "home_probability": home_probability,
        "away_probability": away_probability,
        "home_share": home_share,
        "away_share": away_share,
        "pressure": pressure_team,
        "next_team": next_team,
        "first_probability": first_probability,
        "second_probability": second_probability,
        "strong_alert": strong_alert,
        "alarm_team": alarm_team,
        "gap": round(gap, 1),
        "signals": signals,
        "available": available,
        "motivation": motivation
    }


# =====================================================
# ALARM
# =====================================================

def queue_alert(item):
    key = f"{item['id']}-{item['period']}"

    if item["strong_alert"] and key not in st.session_state.miq_sent_alerts:
        st.session_state.miq_sent_alerts.add(key)

        st.session_state.miq_active_alerts[item["id"]] = {
            "goals": item["goals"]
        }

        st.session_state.miq_pending_alert = {
            "id": key,
            "title": "MATCH IQ - Güçlü gol sinyali",
            "body": (
                f"{item['home']} - {item['away']} | "
                f"{item['minute']}. dakika | "
                f"{item['alarm_team']} baskısı | "
                f"Gol ihtimali %{item['probability']}"
            )
        }


def update_alerts(live):
    live_by_id = {
        m.get("fixture", {}).get("id"): m
        for m in live
    }

    for fixture_id, alert in list(
        st.session_state.miq_active_alerts.items()
    ):
        match = live_by_id.get(fixture_id)

        if not match:
            continue

        goals = match.get("goals", {})
        total = (
            int(goals.get("home") or 0)
            + int(goals.get("away") or 0)
        )

        if total > alert["goals"]:
            st.session_state.miq_alert_goals += 1
            del st.session_state.miq_active_alerts[fixture_id]


# =====================================================
# TEK BİLDİRİM BUTONU
# =====================================================

def browser_alert_control():
    payload = json.dumps(
        st.session_state.miq_pending_alert or {},
        ensure_ascii=False
    ).replace("</", "<\\/")

    html = """
    <div style="font-family:Arial;padding:8px;">
      <button id="miq-enable"
       style="background:#20c7b5;color:#071522;border:0;
       border-radius:8px;padding:11px 16px;font-weight:800;">
       🔔 Bildirim ve sesi etkinleştir
      </button>
      <span id="miq-status" style="color:#a9bfdc;margin-left:8px;">
       Bildirim iznini etkinleştir.
      </span>
    </div>

    <script>
    (() => {
      const data = __PAYLOAD__;
      const button = document.getElementById("miq-enable");
      const status = document.getElementById("miq-status");

      function beep() {
        try {
          const C = window.AudioContext || window.webkitAudioContext;
          const ctx = new C();
          ctx.resume();
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.frequency.value = 880;
          gain.gain.value = 0.15;
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start();
          osc.stop(ctx.currentTime + 0.4);
        } catch(e) {}
      }

      function notify() {
        if (!data.id) return;

        if (localStorage.getItem("miq_last_alert") === data.id)
          return;

        localStorage.setItem("miq_last_alert", data.id);
        beep();

        if ("Notification" in window &&
            Notification.permission === "granted") {
          try {
            new Notification(data.title, {
              body: data.body,
              tag: data.id
            });
          } catch(e) {}
        }
      }

      button.addEventListener("click", async () => {
        try {
          if ("Notification" in window) {
            const p = await Notification.requestPermission();
            status.textContent =
              p === "granted" ? "Bildirim izni verildi." :
              "Bildirim izni verilmedi.";
          }
          localStorage.setItem("miq_sound_enabled", "1");
          beep();
          notify();
        } catch(e) {
          status.textContent = "Tarayıcı izni engellendi.";
        }
      });

      if (localStorage.getItem("miq_sound_enabled") === "1")
        notify();
    })();
    </script>
    """

    components.html(
        html.replace("__PAYLOAD__", payload),
        height=65
    )


# =====================================================
# MAÇ KARTLARI
# =====================================================

def show_card(item, rank):
    with st.container(border=True):
        st.markdown(f"### #{rank} {item['home']} - {item['away']}")
        st.caption(f"{item['minute']}' • CANLI")

        c1, c2 = st.columns(2)

        with c1:
            st.markdown(f"## {item['score']}")
            st.caption("Güncel skor")

        with c2:
            st.metric(
                f"KALAN {item['period']} GOL İHTİMALİ",
                f"%{item['probability']}"
            )

        st.divider()
        st.markdown("**⚽ SONRAKİ GOL DAĞILIMI**")

        a, b = st.columns(2)

        with a:
            st.metric(item["home"], f"%{item['home_share']}")

        with b:
            st.metric(item["away"], f"%{item['away_share']}")

        st.progress(item["home_share"] / 100)

        st.caption(
            "Çizgi, gol olması durumunda takımların göreli payını gösterir."
        )

        st.divider()

        st.markdown("**🔥 BASKI ANALİZİ**")
        st.write(f"**Baskı kuran takım:** {item['pressure']}")
        st.write(f"**Sonraki gol için öne çıkan:** {item['next_team']}")

        st.divider()
        st.markdown("**DEVRELERE GÖRE GOL İHTİMALİ**")

        x, y = st.columns(2)

        with x:
            if item["first_probability"] is None:
                st.metric("İLK YARI", "TAMAMLANDI")
            else:
                st.metric(
                    "KALAN İLK YARI",
                    f"%{item['first_probability']}"
                )

        with y:
            if item["second_probability"] is None:
                st.metric("İKİNCİ YARI", "TAMAMLANDI")
            else:
                st.metric(
                    "İKİNCİ YARI",
                    f"%{item['second_probability']}"
                )

        if item["strong_alert"]:
            st.success(
                f"🔔 GÜÇLÜ SİNYAL: {item['alarm_team']} "
                f"• Baskı farkı %{item['gap']}"
            )
        elif item["probability"] >= 45:
            st.warning("Orta seviye sinyal")

        st.caption(
            f"Destekleyici gösterge: {item['signals']}/5"
        )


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

st.markdown("### 🔔 BİLDİRİMLER")

# Buton yalnızca burada, bir defa gösterilir.
browser_alert_control()


@st.fragment(run_every=60)
def goal_radar():

    live = get_live_matches()
    update_alerts(live)

    if not live:
        st.warning("Şu anda canlı maç bulunamadı.")
        return

    analyzed = []

    for match in live:
        result = analyze_match(match)

        if result:
            analyzed.append(result)
            queue_alert(result)

    if not analyzed:
        st.info("Yeterli istatistik verisi bulunan canlı maç yok.")
        return

    analyzed.sort(
        key=lambda x: (
            x["probability"],
            x["motivation"],
            x["gap"]
        ),
        reverse=True
    )

    top = analyzed[:4]

    c1, c2, c3 = st.columns(3)

    c1.metric("CANLI MAÇ", len(live))
    c2.metric("ANALİZ EDİLEN", len(analyzed))
    c3.metric("GÖSTERİLEN", len(top))

    for i in range(0, len(top), 2):
        cols = st.columns(2)

        with cols[0]:
            show_card(top[i], i + 1)

        if i + 1 < len(top):
            with cols[1]:
                show_card(top[i + 1], i + 2)

    st.divider()

    st.markdown("**🔎 ALARM TAKİBİ**")

    a, b, c = st.columns(3)

    a.metric(
        "Alarm sonrası gol",
        st.session_state.miq_alert_goals
    )

    b.metric(
        "Takipteki alarm",
        len(st.session_state.miq_active_alerts)
    )

    c.metric(
        "Taranan maç",
        len(live)
    )

    st.caption(
        f"Son tarama: {datetime.now().strftime('%H:%M:%S')} "
        "• Ekran: 60 saniye • Canlı maç listesi: 180 saniye"
    )


goal_radar()

st.caption(
    "MATCH IQ tahminleri istatistiklerden üretilen yaklaşık model "
    "sonuçlarıdır; garanti gol veya bahis sonucu değildir."
)
