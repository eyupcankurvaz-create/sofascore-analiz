
import streamlit as st
import requests
import math
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Canlı Maç Analizi", page_icon="⚽", layout="wide")

st.title("⚽ CANLI MAÇ GOL ANALİZİ")
st.caption("Canlı maç seç • Takımların gol olasılıklarını yeşil çubuklarla takip et")

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")
BASE = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

st_autorefresh(interval=30000, key="refresh")

if not API_KEY:
    st.error("API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
    st.stop()

@st.cache_data(ttl=20)
def canli_maclar():
    r = requests.get(
        BASE + "/fixtures",
        headers=HEADERS,
        params={"live": "all"},
        timeout=20
    )
    r.raise_for_status()
    return r.json().get("response", [])

@st.cache_data(ttl=20)
def mac_istatistikleri(fixture_id):
    r = requests.get(
        BASE + "/fixtures/statistics",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=20
    )
    r.raise_for_status()
    return r.json().get("response", [])

def istatistik(stats, takim, isim):
    try:
        for s in stats[takim]["statistics"]:
            if s["type"] == isim:
                value = s["value"]
                if value is None:
                    return 0
                if isinstance(value, str):
                    value = value.replace("%", "")
                return float(value)
    except (IndexError, KeyError, TypeError, ValueError):
        pass
    return 0

def yesil_cubuk(baslik, oran):
    oran = max(0, min(100, round(oran)))
    st.write(f"**{baslik}: %{oran}**")
    st.markdown(
        f"""
        <div style="background:#333; width:100%; height:25px; border-radius:15px; overflow:hidden;">
            <div style="background:#00cc44; width:{oran}%; height:25px; border-radius:15px;"></div>
        </div>
        """,
        unsafe_allow_html=True
    )

def gol_ihtimali(stats, dakika, index):
    sut = istatistik(stats, index, "Total Shots")
    isabetli = istatistik(stats, index, "Shots on Goal")
    korner = istatistik(stats, index, "Corner Kicks")

    kalan_dakika = max(0, 95 - dakika)
    baski = sut * 0.025 + isabetli * 0.09 + korner * 0.025
    oran = 1 - math.exp(-(baski * kalan_dakika / 45 * 0.10))
    return max(0, min(1, oran))

try:
    maclar = canli_maclar()
except Exception as e:
    st.error(f"Canlı maçlar alınamadı: {e}")
    st.stop()

if not maclar:
    st.warning("Şu anda API'de canlı maç bulunmuyor.")
    st.stop()

secenekler = {}
for m in maclar:
    ev = m["teams"]["home"]["name"]
    dep = m["teams"]["away"]["name"]
    ev_gol = m["goals"]["home"]
    dep_gol = m["goals"]["away"]
    dakika = m["fixture"]["status"]["elapsed"]
    lig = m["league"]["name"]

    etiket = f"{ev} {ev_gol}-{dep_gol} {dep} | {dakika or 0}' | {lig}"
    secenekler[etiket] = m

st.subheader("📺 Canlı maçlar")
secim = st.selectbox("Analiz etmek istediğin maçı seç:", list(secenekler.keys()))

mac = secenekler[secim]

ev = mac["teams"]["home"]["name"]
dep = mac["teams"]["away"]["name"]
ev_gol = mac["goals"]["home"] or 0
dep_gol = mac["goals"]["away"] or 0
dakika = mac["fixture"]["status"]["elapsed"] or 0
fixture_id = mac["fixture"]["id"]

st.divider()
st.subheader(f"{ev}  {ev_gol} - {dep_gol}  {dep}")
st.write(f"**Dakika: {dakika}'**")

try:
    stats = mac_istatistikleri(fixture_id)
except Exception as e:
    st.error(f"Maç istatistikleri alınamadı: {e}")
    st.stop()

if len(stats) < 2:
    st.warning("Bu maç için henüz yeterli istatistik verisi yok. Başka bir canlı maç seç.")
    st.stop()

ev_ihtimal = gol_ihtimali(stats, dakika, 0)
dep_ihtimal = gol_ihtimali(stats, dakika, 1)
bir_gol = 1 - (1 - ev_ihtimal) * (1 - dep_ihtimal)

st.divider()
st.subheader("🟢 TAKIMLARIN GOL İHTİMALİ")

sol, sag = st.columns(2)

with sol:
    yesil_cubuk(ev + " gol atar", ev_ihtimal * 100)

with sag:
    yesil_cubuk(dep + " gol atar", dep_ihtimal * 100)

st.divider()
st.subheader("⚽ MAÇTA BİR GOL DAHA OLUR MU?")
yesil_cubuk("Kalan sürede en az bir gol", bir_gol * 100)

st.caption("Olasılıklar basit istatistiksel tahminlerdir; gerçek xG veya garanti değildir.")
