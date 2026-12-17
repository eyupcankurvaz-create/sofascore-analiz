
import os
import time
import requests
import streamlit as st
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# SAYFA AYARLARI
# =====================================================

st.set_page_config(
    page_title="GOL RADAR",
    page_icon="⚽",
    layout="wide"
)

# =====================================================
# TASARIM
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: #ffffff;
}
.block-container {
    padding: 1rem 1.5rem;
    max-width: 1600px;
}
h1 {
    color: #45e0a1;
}
.match-card {
    background: linear-gradient(135deg,#17243a,#101827);
    border: 1px solid #263b55;
    border-radius: 13px;
    padding: 13px;
    margin-bottom: 12px;
}
.team {
    font-size: 15px;
    font-weight: 700;
}
.score {
    font-size: 23px;
    font-weight: 900;
    color: #45e0a1;
}
.small {
    font-size: 11px;
    color: #aab8ca;
}
.metric {
    background: #0b1423;
    border-radius: 8px;
    padding: 8px;
    text-align: center;
}
.metric-value {
    font-size: 17px;
    font-weight: bold;
    color: #ffffff;
}
.metric-label {
    font-size: 10px;
    color: #91a4ba;
}
.threat {
    font-size: 22px;
    font-weight: 900;
    color: #45e0a1;
}
.stProgress > div > div > div > div {
    background-color: #45e0a1;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# API ANAHTARI
# =====================================================

API_KEY = ""

for key_name in (
    "FOOTBALLDATA_API_KEY",
    "API_KEY",
    "FOOTBALLDATA_KEY"
):
    try:
        value = st.secrets.get(key_name, "")
        if value:
            API_KEY = str(value).strip()
            break
    except Exception:
        pass

if not API_KEY:
    API_KEY = os.getenv("FOOTBALLDATA_API_KEY", "").strip()

if not API_KEY:
    st.error("API anahtarı okunamadı.")
    st.info("""
    Streamlit Cloud → App → Settings → Secrets bölümüne şu formatta ekle:

    FOOTBALLDATA_API_KEY = "KENDİ_API_ANAHTARIN"

    Kaydettikten sonra uygulamayı yeniden başlat.
    """)
    st.stop()

# =====================================================
# API AYARLARI
# =====================================================

BASE_URL = "https://footballdata.io/api/v1"

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json"
}

# =====================================================
# API İSTEKLERİ
# =====================================================

def api_get(endpoint):
    try:
        response = requests.get(
            BASE_URL + endpoint,
            headers=HEADERS,
            timeout=15
        )

        if response.status_code == 401:
            return None, "API anahtarı geçersiz veya yetkisiz."

        if response.status_code == 429:
            return None, "API istek sınırına ulaşıldı."

        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.RequestException as e:
        return None, str(e)

# =====================================================
# VERİLERİ OKUMA
# =====================================================

def get_live_matches():
    data, error = api_get("/fixtures/live")

    if error:
        return [], error

    if isinstance(data, list):
        return data, None

    if isinstance(data, dict):
        for key in ("data", "fixtures", "matches", "response"):
            if isinstance(data.get(key), list):
                return data[key], None

    return [], "Canlı maç verisi beklenen formatta gelmedi."

def get_match_stats(match_id):
    data, error = api_get(f"/matches/{match_id}/stats")

    if error:
        return None

    if isinstance(data, dict):
        if isinstance(data.get("data"), dict):
            return data["data"]
        if isinstance(data.get("stats"), dict):
            return data["stats"]

    return data

# =====================================================
# VERİ YARDIMCILARI
# =====================================================

def find_value(data, names, default=0):
    if not isinstance(data, dict):
        return default

    for name in names:
        if name in data and data[name] is not None:
            try:
                return float(data[name])
            except (ValueError, TypeError):
                pass

    return default

def extract_stats(stats):
    if not isinstance(stats, dict):
        return {}

    # Bazı API'ler ev/deplasman verilerini ayrı nesnelerde döndürür.
    home = stats.get("home", {})
    away = stats.get("away", {})

    if not isinstance(home, dict):
        home = {}
    if not isinstance(away, dict):
        away = {}

    # Alternatif veri biçimleri
    if not home and isinstance(stats.get("teams"), dict):
        home = stats["teams"].get("home", {})
        away = stats["teams"].get("away", {})

    result = {}

    fields = {
        "shots": ["total_shots", "shots", "totalShots"],
        "on_target": ["shots_on_target", "on_target", "shotsOnTarget"],
        "corners": ["corners", "corner_kicks", "cornerKicks"],
        "dangerous": ["dangerous_attacks", "dangerousAttacks"],
        "possession": ["possession", "ball_possession", "ballPossession"],
        "xg": ["xg", "expected_goals", "expectedGoals"]
    }

    for field, keys in fields.items():
        result[field + "_home"] = find_value(home, keys)
        result[field + "_away"] = find_value(away, keys)

    # Liste biçiminde gelen istatistikler için alternatif
    if isinstance(stats, list):
        for item in stats:
            if not isinstance(item, dict):
                continue

            name = str(item.get("type", item.get("name", ""))).lower()
            values = item.get("values", item.get("value", {}))

            if isinstance(values, list) and len(values) >= 2:
                home_value = values[0].get("value", 0)
                away_value = values[1].get("value", 0)
            elif isinstance(values, dict):
                home_value = values.get("home", 0)
                away_value = values.get("away", 0)
            else:
                continue

            if "shot" in name:
                result["shots_home"] = float(home_value or 0)
                result["shots_away"] = float(away_value or 0)
            elif "corner" in name:
                result["corners_home"] = float(home_value or 0)
                result["corners_away"] = float(away_value or 0)
            elif "dangerous" in name:
                result["dangerous_home"] = float(home_value or 0)
                result["dangerous_away"] = float(away_value or 0)
            elif "possession" in name:
                result["possession_home"] = float(str(home_value).replace("%", "") or 0)
                result["possession_away"] = float(str(away_value).replace("%", "") or 0)
            elif "target" in name:
                result["on_target_home"] = float(home_value or 0)
                result["on_target_away"] = float(away_value or 0)

    return result

# =====================================================
# MAÇ ALANLARI
# =====================================================

def get_match_info(match):
    fixture = match.get("fixture", {})
    teams = match.get("teams", {})
    goals = match.get("goals", {})
    league = match.get("league", {})

    if not isinstance(fixture, dict):
        fixture = {}
    if not isinstance(teams, dict):
        teams = {}
    if not isinstance(goals, dict):
        goals = {}
    if not isinstance(league, dict):
        league = {}

    home = teams.get("home", {})
    away = teams.get("away", {})

    if not isinstance(home, dict):
        home = {}
    if not isinstance(away, dict):
        away = {}

    home_name = (
        home.get("name")
        or match.get("home_team")
        or match.get("home")
        or "Ev sahibi"
    )

    away_name = (
        away.get("name")
        or match.get("away_team")
        or match.get("away")
        or "Deplasman"
    )

    home_score = goals.get("home", match.get("home_score", 0))
    away_score = goals.get("away", match.get("away_score", 0))

    minute = (
        fixture.get("status", {}).get("elapsed")
        if isinstance(fixture.get("status"), dict)
        else None
    )

    if minute is None:
        minute = match.get("minute", match.get("elapsed", 0))

    match_id = (
        fixture.get("id")
        or match.get("id")
        or match.get("match_id")
    )

    league_name = league.get("name", match.get("league_name", ""))

    try:
        minute = int(minute or 0)
    except (ValueError, TypeError):
        minute = 0

    return {
        "id": match_id,
        "home": str(home_name),
        "away": str(away_name),
        "home_score": home_score if home_score is not None else 0,
        "away_score": away_score if away_score is not None else 0,
        "minute": minute,
        "league": league_name
    }

# =====================================================
# BASKI VE GOL TEHDİDİ ANALİZİ
# =====================================================

def calculate_pressure(stats):
    h_shots = stats.get("shots_home", 0)
    a_shots = stats.get("shots_away", 0)

    h_target = stats.get("on_target_home", 0)
    a_target = stats.get("on_target_away", 0)

    h_corners = stats.get("corners_home", 0)
    a_corners = stats.get("corners_away", 0)

    h_danger = stats.get("dangerous_home", 0)
    a_danger = stats.get("dangerous_away", 0)

    h_poss = stats.get("possession_home", 0)
    a_poss = stats.get("possession_away", 0)

    h_xg = stats.get("xg_home", 0)
    a_xg = stats.get("xg_away", 0)

    home_score = (
        h_shots * 1.5 +
        h_target * 4 +
        h_corners * 2 +
        h_danger * 0.12 +
        h_poss * 0.04 +
        h_xg * 10
    )

    away_score = (
        a_shots * 1.5 +
        a_target * 4 +
        a_corners * 2 +
        a_danger * 0.12 +
        a_poss * 0.04 +
        a_xg * 10
    )

    total = home_score + away_score

    if total <= 0:
        return 0, 0, "Veri yetersiz", 0

    home_pressure = round(home_score / total * 100)
    away_pressure = 100 - home_pressure

    if home_pressure >= 58:
        dominant = "Ev sahibi baskılı"
        threat = "Ev sahibi"
    elif away_pressure >= 58:
        dominant = "Deplasman baskılı"
        threat = "Deplasman"
    else:
        dominant = "Dengeli oyun"
        threat = "İki takım"

    intensity = min(100, round(total / 2.5))

    return home_pressure, away_pressure, dominant, intensity

# =====================================================
# GOL ÇİZGİSİ
# =====================================================

def next_goal_line(home_score, away_score):
    try:
        total = int(home_score) + int(away_score)
    except (ValueError, TypeError):
        total = 0

    return f"{total + 0.5:.1f} ÜST"

# =====================================================
# BAŞLIK
# =====================================================

st.markdown("""
# ⚽ GOL RADAR
**Canlı maç tarama • Baskı analizi • En yüksek tehditli 4 maç**
""")

st_autorefresh(
    interval=60 * 1000,
    key="gol_radar_refresh"
)

st.caption(
    f"Son kontrol: {datetime.now().strftime('%H:%M:%S')}  •  "
    "Yenileme: 60 saniye"
)

# =====================================================
# CANLI MAÇLARI ÇEK
# =====================================================

@st.cache_data(ttl=45, show_spinner=False)
def cached_live_matches():
    return get_live_matches()

@st.cache_data(ttl=60, show_spinner=False)
def cached_match_stats(match_id):
    return get_match_stats(match_id)

with st.spinner("Canlı maçlar taranıyor..."):
    matches, error = cached_live_matches()

if error:
    st.error(error)
    st.stop()

if not matches:
    st.warning("Şu anda API üzerinden canlı maç bulunamadı.")
    st.stop()

# =====================================================
# TÜM MAÇLARI ANALİZ ET
# =====================================================

analyzed = []
progress = st.progress(0)

valid_matches = [
    match for match in matches
    if get_match_info(match)["id"] is not None
]

total_matches = len(valid_matches)

for index, match in enumerate(valid_matches):
    info = get_match_info(match)

    stats_raw = cached_match_stats(info["id"])
    stats = extract_stats(stats_raw)

    home_pressure, away_pressure, dominant, intensity = calculate_pressure(stats)

    info.update({
        "stats": stats,
        "home_pressure": home_pressure,
        "away_pressure": away_pressure,
        "dominant": dominant,
        "intensity": intensity
    })

    # Çok az veri olan maçları üst sıralara taşımamak için
    data_count = sum(
        1 for key, value in stats.items()
        if value > 0
    )

    info["data_count"] = data_count

    if data_count >= 2:
        analyzed.append(info)

    progress.progress((index + 1) / max(total_matches, 1))

progress.empty()

# =====================================================
# EN İYİ 4 MAÇ
# =====================================================

analyzed.sort(
    key=lambda x: (
        x["intensity"],
        x["data_count"]
    ),
    reverse=True
)

top_matches = analyzed[:4]

st.markdown("## 🔥 En yüksek gol tehdidi bulunan maçlar")

if not top_matches:
    st.warning("Analiz için yeterli istatistik verisi bulunan maç yok.")
    st.stop()

# =====================================================
# MAÇ KARTLARI
# =====================================================

for match in top_matches:
    stats = match["stats"]

    hp = match["home_pressure"]
    ap = match["away_pressure"]

    total_goals = (
        int(match["home_score"] or 0) +
        int(match["away_score"] or 0)
    )

    next_line = next_goal_line(
        match["home_score"],
        match["away_score"]
    )

    if hp > ap:
        likely_team = match["home"]
        likely_color = "#45e0a1"
    elif ap > hp:
        likely_team = match["away"]
        likely_color = "#45e0a1"
    else:
        likely_team = "Belirgin üstünlük yok"
        likely_color = "#ffc857"

    st.markdown(f"""
    <div class="match-card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <div class="small">{match['league']}</div>
            <div style="color:#45e0a1;font-weight:bold;">
                {match['minute']}' 
            </div>
        </div>

        <div style="display:flex;justify-content:space-between;align-items:center;margin:10px 0;">
            <div class="team">{match['home']}</div>
            <div class="score">
                {match['home_score']} - {match['away_score']}
            </div>
            <div class="team" style="text-align:right;">{match['away']}</div>
        </div>

        <div style="display:flex;justify-content:space-between;margin-bottom:5px;">
            <span class="small">BASKI DAĞILIMI</span>
            <span class="small">{hp}% - {ap}%</span>
        </div>

        <div style="height:9px;background:#26364c;border-radius:10px;overflow:hidden;display:flex;">
            <div style="width:{hp}%;background:#45e0a1;"></div>
            <div style="width:{ap}%;background:#4b83df;"></div>
        </div>

        <div style="display:flex;justify-content:space-between;margin-top:10px;gap:8px;flex-wrap:wrap;">
            <div>
                <div class="small">OYUNUN BASKIN TARAFI</div>
                <b>{match['dominant']}</b>
            </div>
            <div>
                <div class="small">GOL TEHDİDİ YÜKSEK TARAF</div>
                <b style="color:{likely_color};">{likely_team}</b>
            </div>
            <div>
                <div class="small">SONRAKİ GOL ÇİZGİSİ</div>
                <b style="color:#ffc857;">{next_line}</b>
            </div>
        </div>

        <div style="margin-top:12px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;">
            <div class="metric">
                <div class="metric-value">{int(stats.get('shots_home',0))} - {int(stats.get('shots_away',0))}</div>
                <div class="metric-label">ŞUT</div>
            </div>
            <div class="metric">
                <div class="metric-value">{int(stats.get('on_target_home',0))} - {int(stats.get('on_target_away',0))}</div>
                <div class="metric-label">İSABETLİ ŞUT</div>
            </div>
            <div class="metric">
                <div class="metric-value">{int(stats.get('corners_home',0))} - {int(stats.get('corners_away',0))}</div>
                <div class="metric-label">KORNER</div>
            </div>
            <div class="metric">
                <div class="metric-value">{int(stats.get('dangerous_home',0))} - {int(stats.get('dangerous_away',0))}</div>
                <div class="metric-label">TEHLİKELİ ATAK</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        f"İstatistik tabanlı baskı endeksi: {match['intensity']}/100. "
        "Bu değer gerçek gol olasılığı değildir."
    )

# =====================================================
# ALT BİLGİ
# =====================================================

st.divider()

st.caption("""
GOL RADAR • Veriler API sağlayıcısından alınır.
Baskı endeksi; şut, isabetli şut, korner, tehlikeli atak,
topa sahip olma ve mevcutsa xG verilerinden hesaplanır.
Eksik istatistikler analiz doğruluğunu düşürebilir.
""")
