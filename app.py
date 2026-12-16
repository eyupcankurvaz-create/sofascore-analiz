import streamlit as st
import requests
import re
from scipy.stats import poisson
import plotly.graph_objects as go

st.set_page_config(page_title="SofaScore Canlı Analiz", page_icon="⚽", layout="wide")
st.title("⚽ SofaScore Canlı Maç Analizi")
st.caption("SofaScore maç linkini yapıştır → Baskı + xG + Gol İhtimali")

def extract_event_id(text):
    text = text.strip()
    if text.isdigit():
        return text
    match = re.search(r'(?:id:|#id:|/event/)(\d+)', text)
    if match:
        return match.group(1)
    match = re.search(r'(\d{7,})', text)
    return match.group(1) if match else None

def get_headers():
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Referer": "https://www.sofascore.com/",
    }

def fetch(path):
    try:
        r = requests.get(f"https://www.sofascore.com/api/v1/{path}", headers=get_headers(), timeout=10)
        if r.status_code == 200:
            return r.json()
        return None
    except:
        return None

url = st.text_input("SofaScore maç linkini buraya yapıştır", placeholder="https://www.sofascore.com/....#id:12345678")

if st.button("Analiz Et", type="primary") or url:
    if not url:
        st.stop()
    
    event_id = extract_event_id(url)
    if not event_id:
        st.error("Event ID bulunamadı. Linkte #id: numarası olmalı.")
        st.stop()

    with st.spinner("Veriler çekiliyor..."):
        event = fetch(f"event/{event_id}")
        
        if not event:
            st.error("Veri alınamadı. SofaScore engelliyor olabilir veya maç henüz başlamamış.")
            st.stop()

        home = event.get("homeTeam", {}).get("name", "Ev Sahibi")
        away = event.get("awayTeam", {}).get("name", "Deplasman")
        status = event.get("status", {}).get("description", "-")
        score_h = event.get("homeScore", {}).get("current", 0)
        score_a = event.get("awayScore", {}).get("current", 0)

        st.header(f"{home}  {score_h} - {score_a}  {away}")
        st.write(f"**Durum:** {status}")

        stats = fetch(f"event/{event_id}/statistics")
        xg_home = xg_away = None
        poss_home = poss_away = None

        if stats and "statistics" in stats:
            for period in stats["statistics"]:
                if period.get("period") == "ALL":
                    for group in period.get("groups", []):
                        for item in group.get("statisticsItems", []):
                            name = str(item.get("name", "")).lower()
                            key = str(item.get("key", "")).lower()
                            if "expected goals" in name or "expectedgoals" in key:
                                xg_home = item.get("homeValue")
                                xg_away = item.get("awayValue")
                            if "ball possession" in name or "possession" in key:
                                poss_home = item.get("homeValue")
                                poss_away = item.get("awayValue")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("xG Ev", f"{xg_home:.2f}" if xg_home is not None else "—")
        col2.metric("xG Dep", f"{xg_away:.2f}" if xg_away is not None else "—")
        col3.metric("Top Hakimiyeti Ev", f"%{poss_home}" if poss_home is not None else "—")
        col4.metric("Top Hakimiyeti Dep", f"%{poss_away}" if poss_away is not None else "—")

        if xg_home is not None and xg_away is not None:
            p_home = 1 - poisson.pmf(0, float(xg_home))
            p_away = 1 - poisson.pmf(0, float(xg_away))
            p_any = 1 - (poisson.pmf(0, float(xg_home)) * poisson.pmf(0, float(xg_away)))
            
            st.subheader("Gol Olma İhtimali")
            c1, c2, c3 = st.columns(3)
            c1.metric("Ev sahibi en az 1 gol", f"%{p_home*100:.1f}")
            c2.metric("Deplasman en az 1 gol", f"%{p_away*100:.1f}")
            c3.metric("Maçta en az 1 gol", f"%{p_any*100:.1f}")

        graph = fetch(f"event/{event_id}/graph")
        if not graph:
            graph = fetch(f"event/{event_id}/graph/momentum")

        if graph:
            points = graph.get("graphPoints") or graph.get("points") or []
            if points:
                minutes = [p.get("minute") for p in points]
                values = [p.get("value") for p in points]

                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=minutes, y=values,
                    mode="lines",
                    fill="tozeroy",
                    line=dict(color="#00ff88", width=2),
                    name="Attack Momentum"
                ))
                fig.update_layout(
                    title="Baskı Grafiği (Attack Momentum)",
                    xaxis_title="Dakika",
                    yaxis_title="Momentum",
                    height=450,
                    template="plotly_dark"
                )
                st.plotly_chart(fig, use_container_width=True)
