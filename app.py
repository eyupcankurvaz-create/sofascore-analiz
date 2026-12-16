
import re
import math
import requests
import streamlit as st
import plotly.graph_objects as go

# --------------------------------
# SAYFA AYARLARI
# --------------------------------

st.set_page_config(
    page_title="Canlı Maç Analiz Merkezi",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.main {background-color: #0e1117;}
h1 {color: #ffffff;}
.metric-card {
    background: #1c2330;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("⚽ CANLI MAÇ ANALİZ MERKEZİ")
st.caption("Canlı futbol verileri • xG • Baskı • Şut • Korner • Gol tahmini")

# --------------------------------
# SOFASCORE BAĞLANTISI
# --------------------------------

BASE_URL = "https://www.sofascore.com/api/v1"

def get_headers():
    return {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Referer": "https://www.sofascore.com/"
    }

def extract_event_id(url):
    url = url.strip()

    if url.isdigit():
        return url

    patterns = [
        r'#id:(\d+)',
        r'/event/(\d+)',
        r'eventId=(\d+)',
        r'(\d{7,})'
    ]

    for pattern in patterns:
        result = re.search(pattern, url)
        if result:
            return result.group(1)

    return None

def fetch(path):
    try:
        response = requests.get(
            f"{BASE_URL}/{path}",
            headers=get_headers(),
            timeout=20
        )

        if response.status_code != 200:
            return None, (
                f"HTTP {response.status_code}: "
                f"{response.text[:300]}"
            )

        return response.json(), None

    except requests.exceptions.Timeout:
        return None, "Sunucu zaman aşımına uğradı."

    except requests.exceptions.RequestException as error:
        return None, str(error)

    except ValueError:
        return None, "Sunucudan geçerli JSON verisi gelmedi."

# --------------------------------
# İSTATİSTİKLERİ OKU
# --------------------------------

def get_statistics(data):
    result = {}

    if not data:
        return result

    for period in data.get("statistics", []):
        if period.get("period") not in ("ALL", "ALL_TIME"):
            continue

        for group in period.get("groups", []):
            for item in group.get("statisticsItems", []):

                name = item.get("name", "").lower()
                key = item.get("key", "").lower()

                home = item.get("homeValue")
                away = item.get("awayValue")

                result[key] = {
                    "name": name,
                    "home": home,
                    "away": away
                }

    return result

def find_stat(stats, words):
    for key, item in stats.items():
        name = item["name"] + " " + key

        if any(word in name for word in words):
            return item["home"], item["away"]

    return None, None

def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def display_value(value):
    if value is None:
        return "Veri yok"
    return str(value)

# --------------------------------
# GOL OLASILIĞI
# --------------------------------

def goal_probability(xg):
    if xg is None:
        return None

    xg = number(xg)

    if xg is None or xg < 0:
        return None

    return (1 - math.exp(-xg)) * 100

# --------------------------------
# KULLANICI GİRİŞİ
# --------------------------------

st.subheader("🔎 Maç seç")

url = st.text_input(
    "SofaScore maç bağlantısı",
    placeholder="https://www.sofascore.com/..."
)

analyze = st.button(
    "⚡ MAÇI ANALİZ ET",
    type="primary",
    use_container_width=True
)

if analyze:

    event_id = extract_event_id(url)

    if not event_id:
        st.error("Geçerli bir SofaScore maç bağlantısı gir.")
        st.stop()

    with st.spinner("Canlı maç verileri kontrol ediliyor..."):

        event, error = fetch(f"event/{event_id}")

        if error:
            st.error("Maç verisi alınamadı.")
            st.error(error)
            st.info(
                "Bu hata SofaScore erişim engeli, "
                "geçersiz maç numarası veya bağlantı sorunu olabilir."
            )
            st.stop()

        event_data = event.get("event", event)

        home_team = event_data.get(
            "homeTeam", {}
        ).get("name", "Ev sahibi")

        away_team = event_data.get(
            "awayTeam", {}
        ).get("name", "Deplasman")

        home_score = event_data.get(
            "homeScore", {}
        ).get("current", 0)

        away_score = event_data.get(
            "awayScore", {}
        ).get("current", 0)

        status_data = event_data.get("status", {})

        status = status_data.get("description", "Bilinmiyor")
        minute = event_data.get("time", {}).get("currentPeriodStartTimestamp")

        st.divider()

        st.subheader("🏟️ MAÇ DURUMU")

        c1, c2, c3 = st.columns(3)

        c1.metric(home_team, home_score)
        c2.metric("MAÇ DURUMU", status)
        c3.metric(away_team, away_score)

        # İSTATİSTİKLER

        stats_data, stats_error = fetch(
            f"event/{event_id}/statistics"
        )

        stats = get_statistics(stats_data)

        st.divider()
        st.subheader("📊 MAÇ İSTATİSTİKLERİ")

        xg_h, xg_a = find_stat(
            stats,
            ["expected goals", "expectedgoals", "xg"]
        )

        possession_h, possession_a = find_stat(
            stats,
            ["ball possession", "possession"]
        )

        shots_h, shots_a = find_stat(
            stats,
            ["total shots", "totalshots"]
        )

        target_h, target_a = find_stat(
            stats,
            ["shots on target", "shotsontarget"]
        )

        corners_h, corners_a = find_stat(
            stats,
            ["corner kicks", "corners"]
        )

        dangerous_h, dangerous_a = find_stat(
            stats,
            ["dangerous attacks", "dangerousattacks"]
        )

        big_h, big_a = find_stat(
            stats,
            ["big chances"]
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "EV xG",
            display_value(xg_h)
        )

        col2.metric(
            "DEP xG",
            display_value(xg_a)
        )

        col3.metric(
            "EV Top Hakimiyeti",
            display_value(possession_h)
        )

        col4.metric(
            "DEP Top Hakimiyeti",
            display_value(possession_a)
        )

        st.subheader("🎯 ŞUT VE KORNER")

        rows = [
            ("Toplam şut", shots_h, shots_a),
            ("İsabetli şut", target_h, target_a),
            ("Korner", corners_h, corners_a),
            ("Tehlikeli atak", dangerous_h, dangerous_a),
            ("Net gol fırsatı", big_h, big_a)
        ]

        for name, home, away in rows:

            a, b, c = st.columns([2, 2, 2])

            a.write(f"**{name}**")
            b.metric(home_team, display_value(home))
            c.metric(away_team, display_value(away))

        # GOL OLASILIĞI

        st.divider()
        st.subheader("⚽ GOL OLASILIĞI TAHMİNİ")

        p_home = goal_probability(xg_h)
        p_away = goal_probability(xg_a)

        if p_home is not None and p_away is not None:

            p_any = (
                100 - (
                    (100 - p_home) *
                    (100 - p_away) / 100
                )
            )

            a, b, c = st.columns(3)

            a.metric(
                "Ev sahibi en az 1 gol",
                f"%{p_home:.1f}"
            )

            b.metric(
                "Deplasman en az 1 gol",
                f"%{p_away:.1f}"
            )

            c.metric(
                "Maçta en az 1 gol",
                f"%{p_any:.1f}"
            )

            st.caption(
                "Bu değerler mevcut xG üzerinden Poisson "
                "yaklaşımıyla hesaplanan kümülatif tahminlerdir; "
                "maçın kalan süresindeki gol olasılığı değildir."
            )

        else:
            st.warning(
                "SofaScore bu maç için xG verisi sağlamadı."
            )

        # BASKI GRAFİĞİ

        st.divider()
        st.subheader("🔥 CANLI BASKI ANALİZİ")

        graph, graph_error = fetch(
            f"event/{event_id}/graph"
        )

        if graph:

            points = (
                graph.get("graphPoints")
                or graph.get("points")
                or []
            )

            if points:

                minutes = [
                    p.get("minute")
                    for p in points
                ]

                values = [
                    p.get("value")
                    for p in points
                ]

                fig = go.Figure()

                fig.add_trace(
                    go.Scatter(
                        x=minutes,
                        y=values,
                        mode="lines",
                        fill="tozeroy",
                        name="Maç momentumu"
                    )
                )

                fig.add_hline(
                    y=0,
                    line_dash="dash"
                )

                fig.update_layout(
                    title="Maçın Momentum Grafiği",
                    xaxis_title="Dakika",
                    yaxis_title="Momentum",
                    template="plotly_dark",
                    height=400
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                last_value = number(values[-1])

                if last_value is not None:

                    if last_value > 0:
                        st.success(
                            "Momentum göstergesi ev sahibi lehine."
                        )

                    elif last_value < 0:
                        st.success(
                            "Momentum göstergesi deplasman lehine."
                        )

                    else:
                        st.info(
                            "Momentum dengede."
                        )

            else:
                st.warning(
                    "Momentum grafiği için veri bulunamadı."
                )

        else:
            st.warning(
                "Baskı grafiği alınamadı: "
                + str(graph_error)
            )

        st.divider()

        st.caption(
            "Analiz yalnızca sağlayıcının döndürdüğü "
            "gerçek veriler üzerinden yapılır. "
            "Eksik veriler tahmin edilerek doldurulmaz."
        )

