
import time
from datetime import datetime, timedelta, timezone
from html import escape

import requests
import streamlit as st

st.set_page_config(page_title="Gol Kokusu", page_icon="⚽", layout="wide", initial_sidebar_state="collapsed")

# Renkler
RENKLER = {"base": "dark", "primaryColor": "#2ee6d0", "backgroundColor": "#080d2b", "secondaryBackgroundColor": "#1a2356", "textColor": "#f2f4ff"}
if any(st.get_option(f"theme.{ad}") != renk for ad, renk in RENKLER.items()):
    for ad, renk in RENKLER.items():
        st._config.set_option(f"theme.{ad}", renk)
    st.rerun()

# =====================================================
# AYARLAR
# =====================================================

ORNEK_VERI = True          # kendi API'ni bağlayınca False yap
API_ADRESI = ""            # örnek: "https://api.ornek.com/v1/"
ANAHTAR_BASLIGI = ""       # anahtarın gönderildiği başlık adı, örnek: "X-Auth-Token"

CANLI_SURE = 60            # sn: canlı veriler bu sıklıkta yenilenir. Düşürürsen API'nin günlük sınırı daha çabuk dolar.
UZUN_SURE = 3600           # sn: puan durumu, istatistik ve maç önü verileri bu kadar saklanır
GUCLU_ESIK, ORTA_ESIK = 80, 50   # sinyal puanının renk sınırları
GOL_SURE = 75              # sn: gol atan takımın yanında top bu kadar döner
TR_SAATI = timezone(timedelta(hours=3))
LIGLER = ["Süper Lig", "Premier Lig", "La Liga", "Serie A", "Bundesliga", "Şampiyonlar Ligi"]


# =====================================================
# VERİ (kendi API'ni buraya bağla)
# =====================================================

def anahtar_al():
    """API anahtarı: önce soldaki kutu, yoksa secrets.toml."""
    if st.session_state.get("api_anahtari"):
        return st.session_state.api_anahtari.strip()
    try:
        return st.secrets.get("API_ANAHTARI", "")
    except FileNotFoundError:
        return ""


def api_al(anahtar, yol, **secenek):
    """API'den JSON okur. Örnek: api_al(anahtar, "matches", date="2026-01-31")"""
    r = requests.get(API_ADRESI + yol, headers={ANAHTAR_BASLIGI: anahtar}, params=secenek, timeout=15)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=CANLI_SURE, show_spinner=False)
def canli_maclar(anahtar):
    """Canlı maçların listesi. Her maç:
    {
      "id": "1", "lig": "Süper Lig", "ev": "A Takımı", "dep": "B Takımı", "skor": [1, 0],
      "dakika": 57, "devre": "2",            # "1", "2" ya da "ARA"
      "puan": 72,                            # 0-100 sinyal puanı; hesaplanmadıysa None
      "oran": {"15": 37, "30": 60, "son": 73, "iy": None, "iki": 73},   # gol gelme yüzdeleri; puan None ise None
      "neden": ["Son 8 dakikada 3 şut"],     # kısa açıklamalar, boş olabilir
      "yakin": 0.7,                          # gole yakınlık: 1 ev sahibi, 0 deplasman; yoksa None
      "ist": {"top": [55, 45], "sut": [9, 4], "isabet": [4, 1], "korner": [5, 2], "xg": [1.2, 0.4], "faul": [7, 9], "sari": [1, 2]}
                                             # [ev, deplasman]; istatistik yoksa None. sut, isabet ve korner zorunlu.
    }"""
    raise NotImplementedError  # bu satırı silip API'den okuyan kodunu yaz


@st.cache_data(ttl=CANLI_SURE, show_spinner=False)
def fikstur(anahtar, gun):
    """O günün maçları (gun: datetime.date). Fikstür ve Kuponum sayfaları bunu kullanır. Her maç:
    {
      "id": "1", "lig": "Süper Lig", "zaman": 1767290400,   # başlama anı, saniye cinsinden (Unix)
      "ev": "A Takımı", "dep": "B Takımı", "ev_logo": "", "dep_logo": "",   # logo adresi, yoksa ""
      "durum": "bekliyor",                   # "bekliyor", "canli", "bitti" ya da "ertelendi"
      "dakika": None, "devre": None,         # canlıysa 57 ve "2"
      "skor": [0, 0], "iy": None,            # skor: 90 dakika skoru. iy: ilk yarı skoru [1, 0], bilinmiyorsa None
      "oran": [1.85, 3.4, 4.2],              # 1 X 2 oranları, yoksa None
      "ust25": 58, "kg": 52                  # yüzde, yoksa None
    }"""
    raise NotImplementedError  # bu satırı silip API'den okuyan kodunu yaz


@st.cache_data(ttl=UZUN_SURE, show_spinner=False)
def mac_onu(anahtar, gun):
    """Başlamamış maçların yüzdeleri. Her maç:
    {
      "id": "1", "lig": "Süper Lig", "zaman": 1767290400, "ev": "A Takımı", "dep": "B Takımı", "ev_logo": "", "dep_logo": "",
      "taraf": [48, 27, 25],                 # ev, beraberlik, deplasman; toplamı 100
      "ust15": 76, "ust25": 53, "kg": 55,    # yüzde, yoksa None
      "gol": [1.6, 1.1],                     # beklenen gol, yoksa None
      "skorlar": [["1-1", 12], ["1-0", 11]]  # en olası skorlar, boş olabilir
    }"""
    raise NotImplementedError  # bu satırı silip API'den okuyan kodunu yaz


@st.cache_data(ttl=UZUN_SURE, show_spinner=False)
def puan_durumu(anahtar, lig, kip):
    """Puan durumu, sıralı liste. kip: "Genel", "İç saha" ya da "Deplasman". Her takım:
    {"takim": "A Takımı", "logo": "", "o": 16, "g": 10, "b": 4, "m": 2, "ag": 31, "yg": 14, "p": 34, "form": "GGBMG"}"""
    raise NotImplementedError  # bu satırı silip API'den okuyan kodunu yaz


@st.cache_data(ttl=UZUN_SURE, show_spinner=False)
def istatistikler(anahtar, lig):
    """Takım ortalamaları. Her takım:
    {"takim": "A Takımı", "n": 16, "ago": 1.9, "ygo": 0.9, "u15": 81, "u25": 56, "kg": 50, "sut": 14.2, "isabet": 5.1, "korner": 5.8, "kart": 2.1}"""
    raise NotImplementedError  # bu satırı silip API'den okuyan kodunu yaz


def veri(fonksiyon, *secenek):
    """Veriyi alır; sorun olursa ekrana sade bir açıklama yazar ve None döner. Hata metnini göstermez, içinde anahtar geçebilir."""
    if ORNEK_VERI:
        ornek = {"canli_maclar": ornek_canli, "fikstur": ornek_fikstur, "mac_onu": ornek_mac_onu, "puan_durumu": ornek_puan, "istatistikler": ornek_istatistik}
        return ornek[fonksiyon.__name__](*secenek)
    try:
        return fonksiyon(anahtar_al(), *secenek)
    except NotImplementedError:
        st.info(f"Bu bölüm henüz API'ye bağlanmadı. Kodda {fonksiyon.__name__} fonksiyonunu doldur.")
    except requests.HTTPError as hata:
        st.error(f"API {hata.response.status_code} hatası verdi. Anahtarını ve günlük kullanım sınırını kontrol et.")
    except requests.RequestException:
        st.error("API'ye ulaşılamadı. Adresi ve internet bağlantını kontrol et.")
    return None


# ---------- Örnek veriler (takımlar ve sayılar uydurmadır; yalnızca ORNEK_VERI = True iken kullanılır) ----------

ORNEK_TAKIM = ["Mavi Spor", "Kartepe", "Yıldızlar", "Sahil Gücü", "Demirkent", "Ovaspor", "Çınar SK", "Göller Birliği"]


def ornek_canli():
    ist = lambda *a: dict(zip(("top", "sut", "isabet", "korner", "xg", "faul", "sari"), ([x, y] for x, y in zip(a[::2], a[1::2]))))
    return [
        {"id": "c1", "lig": "Süper Lig", "ev": "Mavi Spor", "dep": "Kartepe", "skor": [1, 1], "dakika": 24, "devre": "1", "puan": 84, "oran": {"15": 48, "30": 74, "son": 93, "iy": 71, "iki": 86},
         "neden": ["Son 10 dakikada 6 şut", "Şut temposu ortalamanın %60 üstünde"], "yakin": 0.71, "ist": ist(61, 39, 8, 3, 4, 2, 4, 1, 1.10, 0.52, 3, 5, 0, 1)},
        {"id": "c2", "lig": "Serie A", "ev": "Yıldızlar", "dep": "Sahil Gücü", "skor": [0, 1], "dakika": 57, "devre": "2", "puan": 63, "oran": {"15": 39, "30": 63, "son": 76, "iy": None, "iki": 76},
         "neden": ["Ev sahibi baskıyı artırdı"], "yakin": 0.64, "ist": ist(55, 45, 10, 6, 3, 3, 6, 2, 0.94, 0.81, 8, 11, 1, 2)},
        {"id": "c3", "lig": "Bundesliga", "ev": "Demirkent", "dep": "Ovaspor", "skor": [0, 0], "dakika": 38, "devre": "1", "puan": 31, "oran": {"15": 25, "30": 46, "son": 78, "iy": 22, "iki": 74},
         "neden": ["Şut temposu düşük"], "yakin": 0.5, "ist": ist(49, 51, 2, 3, 0, 1, 1, 1, 0.12, 0.20, 6, 6, 1, 0)},
        {"id": "c4", "lig": "La Liga", "ev": "Çınar SK", "dep": "Göller Birliği", "skor": [0, 0], "dakika": 6, "devre": "1", "puan": None, "oran": None, "neden": [], "yakin": None, "ist": None},
    ]


def ornek_fikstur(gun):
    bas = datetime(gun.year, gun.month, gun.day, 19, tzinfo=TR_SAATI).timestamp()
    fark, takim = (gun - datetime.now(TR_SAATI).date()).days, ORNEK_TAKIM
    liste = []
    for i in range(6):
        durum = "bitti" if fark < 0 else "bekliyor" if fark > 0 else ("bitti", "canli", "canli", "bekliyor", "bekliyor", "bekliyor")[i]
        skor = [0, 0] if durum == "bekliyor" else [(i + gun.day) % 3, (i * 2 + gun.day) % 3]
        liste.append({"id": f"{gun}-{i}", "lig": LIGLER[i // 2], "zaman": bas + i * 1800, "ev": takim[(i + gun.day) % 8], "dep": takim[(i + gun.day + 3) % 8], "ev_logo": "", "dep_logo": "", "durum": durum,
                      "dakika": 35 + i * 15 if durum == "canli" else None, "devre": "2" if durum == "canli" else None, "skor": skor, "iy": [0, 0] if durum != "bekliyor" else None,
                      "oran": [1.7 + i * 0.2, 3.4, 4.3 - i * 0.3], "ust25": 45 + i * 5, "kg": 48 + i * 3})
    return liste


def ornek_mac_onu(gun):
    return [{**m, "taraf": [52 - i * 5, 26, 22 + i * 5], "ust15": 70 + i * 3, "gol": [1.8 - i * 0.1, 1.0 + i * 0.1], "skorlar": [["1-1", 12], ["2-1", 10], ["1-0", 9]]}
            for i, m in enumerate(ornek_fikstur(gun)) if m["durum"] == "bekliyor"]


def ornek_puan(lig, kip):
    kay, o = LIGLER.index(lig), 14 if kip == "Genel" else 7
    liste = []
    for i in range(8):
        g = round((10 - i) * o / 14)
        b = min(o - g, 1 + i % 3)
        liste.append({"takim": ORNEK_TAKIM[(i + kay) % 8], "logo": "", "o": o, "g": g, "b": b, "m": o - g - b, "ag": g * 2 + b + 3, "yg": (o - g) * 2 - b + 2, "p": g * 3 + b,
                      "form": ("GGBGM", "GBGGB", "MGGBG", "BGMGB", "MBGMG", "BMMGB", "MMBGM", "MMBMM")[i]})
    return sorted(liste, key=lambda x: (-x["p"], x["yg"] - x["ag"]))


def ornek_istatistik(lig):
    return [{"takim": x["takim"], "n": x["o"], "ago": x["ag"] / x["o"], "ygo": x["yg"] / x["o"], "u15": 84 - i * 4, "u25": 64 - i * 4, "kg": 58 - i * 2,
             "sut": 15.5 - i, "isabet": 5.8 - i * 0.4, "korner": 6.2 - i * 0.3, "kart": 1.6 + i * 0.2} for i, x in enumerate(ornek_puan(lig, "Genel"))]


# =====================================================
# GÖRÜNÜM
# =====================================================

STIL = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Saira+Condensed:wght@500;600;700;800&family=Saira:wght@400;500;600&display=swap');

/* Not: st.html, içinde '<' ve harf yan yana geçen stilleri siler; bu yüzden aşağıda \\3c yazıyor.
   Saniyeli saat: tarayıcıda ilerler, sunucuya istek göndermez */
@property --m0 {syntax:'\\3c integer>'; inherits:true; initial-value:0}
@property --m {syntax:'\\3c integer>'; inherits:true; initial-value:0}
@property --s {syntax:'\\3c integer>'; inherits:true; initial-value:0}
@keyframes dkA {from{--m:var(--m0)} to{--m:calc(var(--m0) + 60)}}
@keyframes dkB {from{--m:var(--m0)} to{--m:calc(var(--m0) + 60)}}
@keyframes snA {from{--s:0} to{--s:60}}
@keyframes snB {from{--s:0} to{--s:60}}
.saat {font-variant-numeric:tabular-nums; white-space:nowrap}
.saat.kos {--m:var(--m0)}
.saat.kos.a {animation:dkA 3600s steps(60,end) var(--g) both, snA 60s steps(60,end) var(--g) infinite}
.saat.kos.b {animation:dkB 3600s steps(60,end) var(--g) both, snB 60s steps(60,end) var(--g) infinite}
.saat.kos::after {counter-reset:m var(--m) s var(--s); content:counter(m,decimal-leading-zero) ":" counter(s,decimal-leading-zero)}

:root {
  --gece:#080d2b; --yuzey:#111840; --yuzey2:#1a2356; --cizgi:#2b3675; --yazi:#f2f4ff; --soluk:#a9b3e0;
  --turkuaz:#2ee6d0; --mor:#9b7bff; --mavi:#4aa8ff; --amber:#ffb84d; --pembe:#ff7ac8;
  --baslik:'Saira Condensed','Arial Narrow',sans-serif; --metin:'Saira','Segoe UI',sans-serif;
}
.stApp {color-scheme:dark; color:var(--yazi); font-family:var(--metin);
  background:radial-gradient(900px 520px at 88% -8%,#43259a 0%,transparent 70%),radial-gradient(900px 560px at 0% 0%,#0c4a73 0%,transparent 65%),var(--gece)}
header[data-testid="stHeader"] {background:#0b1238d9; backdrop-filter:blur(8px)}
.block-container, [data-testid="stMainBlockContainer"] {max-width:none; padding:4.6rem 2rem 3rem}
.stApp p, .stApp label, .stApp li {color:var(--yazi); font-family:var(--metin)}
[data-testid="stCaptionContainer"] p {color:var(--soluk)}
section[data-testid="stSidebar"] {background:#0c1236; border-right:1px solid var(--cizgi)}
[data-testid="stElementContainer"]:has(>[data-testid="stHtml"]>style:only-child) {display:none}

/* Streamlit bileşenleri */
.stButton button {background:transparent; color:var(--yazi); border:1px solid var(--cizgi); border-radius:8px; font-weight:600; min-height:38px}
.stButton button:hover, .stButton button:focus-visible {border-color:var(--turkuaz); color:var(--turkuaz); background:#2ee6d014}
.stButton button p {color:inherit}
[data-baseweb="select"]>div, [data-testid="stSelectbox"] [role="group"] {background:var(--yuzey2); border-color:var(--cizgi); color:var(--yazi)}
[data-testid="stSelectbox"] *:not(svg):not(path) {color:var(--yazi)}
[data-baseweb="popover"] ul, [data-testid="stSelectboxVirtualDropdown"], [role="listbox"] {background:var(--yuzey2)!important}
[data-baseweb="popover"] li, [data-baseweb="popover"] li *, [role="listbox"] [role="option"], [role="listbox"] [role="option"] * {color:var(--yazi)}
[data-testid="stExpander"] details {background:#11184099; border:1px solid var(--cizgi); border-radius:12px}
[data-testid="stExpander"] summary:hover {color:var(--turkuaz)}
[data-testid="stAlert"] {border-radius:10px}
[data-testid="stButtonGroup"] button {background:var(--yuzey); border-color:var(--cizgi); color:var(--yazi)}
[data-testid="stButtonGroup"] button p {color:inherit}
[data-testid="stButtonGroup"] button[kind$="Active"], [data-testid="stButtonGroup"] button[aria-checked="true"] {background:var(--turkuaz)!important; color:#05231f!important; border-color:var(--turkuaz)!important}
[data-testid="stButtonGroup"] button[aria-checked="true"] p {color:#05231f; font-weight:600}

/* Üst bant */
.ust {display:flex; align-items:center; justify-content:flex-start; gap:18px 40px; flex-wrap:wrap; margin-bottom:6px}
.logo {font:800 clamp(36px,3.5vw,50px)/1 var(--baslik); letter-spacing:.5px; color:#fff; margin-right:auto; white-space:nowrap}
.logo b {display:inline-block; width:.78em; height:.82em; margin-left:10px; vertical-align:-.03em; background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 38 40' fill='none' stroke='%232ee6d0' stroke-width='3.6' stroke-linecap='round'%3E%3Cpath d='M6 37c-5-6 5-11 0-17s5-11 0-17'/%3E%3Cpath opacity='.62' d='M19 37c-5-6 5-11 0-17s5-11 0-17'/%3E%3Cpath opacity='.32' d='M32 37c-5-6 5-11 0-17s5-11 0-17'/%3E%3C/svg%3E") center/contain no-repeat}
.logo span {color:var(--gece); background:var(--turkuaz); padding:0 10px 0 9px; margin-left:8px; border-radius:6px; display:inline-block; transform:skewX(-8deg)}
.logo small {display:block; font:600 13px/1 var(--baslik); letter-spacing:1.3px; color:var(--soluk); margin-top:10px}
.olc b {display:block; font:700 27px/1 var(--baslik); font-variant-numeric:tabular-nums}
.olc span {font-size:13px; color:var(--soluk)}

.bb {display:flex; align-items:baseline; gap:14px; margin:10px 0 4px}
.bb h2 {font:700 31px/1.1 var(--baslik); margin:0; padding:0; color:#fff}
.bb span {color:var(--soluk); font-size:14px}

/* Sinyal kadranı */
.kad {--c:var(--soluk); position:relative; width:var(--b,92px); height:var(--b,92px); border-radius:50%; flex:none; display:grid; place-items:center;
  background:conic-gradient(from 220deg,var(--c) calc(var(--p)*2.8deg),#ffffff1c 0 280deg,transparent 0)}
.kad::before {content:""; position:absolute; inset:calc(var(--b,92px)*.095); border-radius:50%; background:var(--ic,var(--yuzey))}
.kad b {position:relative; font:800 calc(var(--b,92px)*.44)/1 var(--baslik); color:#fff; font-variant-numeric:tabular-nums}
.guclu {--c:var(--turkuaz)} .orta {--c:var(--amber)} .dusuk {--c:#8792cc}
.sev {font:700 18px/1 var(--baslik); color:var(--c)}

/* Saha: parlaklık, o kaleye yönelen gol tehdidi */
.saha {position:relative; aspect-ratio:2.1; border-radius:8px; overflow:hidden; border:1.5px solid #ffffff3d;
  background:radial-gradient(58% 90% at 100% 50%,rgb(74 168 255/var(--e)),transparent),radial-gradient(58% 90% at 0% 50%,rgb(255 122 200/var(--d)),transparent),repeating-linear-gradient(90deg,#101a4c 0 10%,#131e57 10% 20%)}
.saha::before {content:""; position:absolute; inset:0 auto 0 50%; border-left:1.5px solid #ffffff3d}
.saha i {position:absolute; border:1.5px solid #ffffff3d}
.saha .o {width:22%; aspect-ratio:1; border-radius:50%; left:39%; top:50%; transform:translateY(-50%)}
.saha .l, .saha .r {width:15%; height:56%; top:22%} .saha .l {left:-2px} .saha .r {right:-2px}
.saha .l2, .saha .r2 {width:6%; height:28%; top:36%} .saha .l2 {left:-2px} .saha .r2 {right:-2px}
.saha em {position:absolute; bottom:6px; font:600 14px/1 var(--baslik); color:#fff; font-style:normal; max-width:46%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
.saha em.sol {left:9px} .saha em.sag {right:9px}
/* Canlı saha anlatımı: yazılar sırayla belirir, top olayların yerlerini izler */
.saha .top {position:absolute; z-index:2; width:20px; height:20px; margin:-10px 0 0 -10px; font:normal 18px/20px 'Segoe UI Emoji','Apple Color Emoji',sans-serif; text-align:center; text-decoration:none; filter:drop-shadow(0 0 5px #fff9); animation:linear forwards}
.saha .oly {position:absolute; inset:0; z-index:1; display:flex; flex-direction:column; align-items:center; padding-top:4.5%; gap:3px; opacity:0; animation:olygor linear both; color:#fff; text-align:center; text-shadow:0 1px 6px #060a24}
.saha .oly span {font:800 22px/1.05 var(--baslik); letter-spacing:.02em} .saha .oly small {font:600 14px/1.1 var(--baslik); color:#fffc}
.saha .n0 span {font-size:18px; font-weight:700; color:#fffc} .saha .n2 span, .saha .n3 span {color:var(--amber)} .saha .n4 span {color:var(--pembe); font-size:26px} .saha .n5 span {color:var(--turkuaz); font-size:38px}
.saha .te.n2, .saha .te.n3, .saha .te.n5 {background:linear-gradient(270deg,rgb(74 168 255/.5),transparent 42%)} .saha .td.n2, .saha .td.n3, .saha .td.n5 {background:linear-gradient(90deg,rgb(255 122 200/.5),transparent 42%)}
@keyframes olygor {0% {opacity:0} 4%,97% {opacity:1} 100% {opacity:0}}
.kup .kb {display:flex; justify-content:space-between; align-items:center; gap:12px} .kup .kb h3 {margin:0} .kup .kb>b {font:700 17px/1 var(--baslik); padding:7px 12px; border-radius:6px; background:#ffffff14; color:#fff}
.kup.tuttu .kb>b {background:var(--turkuaz); color:#08102e} .kup.yatti .kb>b {background:#ff5d7a; color:#fff} .kup .kp {margin:4px 0 8px !important; color:var(--soluk); font-size:14.5px}
.kay1 {display:grid; grid-template-columns:64px minmax(0,1fr) minmax(150px,auto); gap:14px; align-items:center; padding:12px 0; border-top:1px solid #2b3675} .kay1 .kz b {font:700 19px/1.1 var(--baslik); display:block} .kay1 .kz small {color:var(--soluk)} .kay1 .cn {color:var(--turkuaz)}
.kay1 .kt {display:flex; flex-wrap:wrap; gap:3px 10px; font:700 20px/1.2 var(--baslik)} .kay1 .kt b {color:var(--turkuaz); white-space:nowrap} .kay1 .ks {font-size:15px; margin-top:3px} .kay1 .md {color:var(--soluk); font-size:13px}
.kay1 .kd {text-align:right} .kay1 .kd b {font:700 17px/1.1 var(--baslik)} .kay1 .kd small {display:block; color:var(--soluk); font-size:13.5px; margin-top:3px}
.kay1 {--rk:#ff6b85} .kay1.tuttu, .kay1.evet {--rk:#3ddc84} .kay1:is(.tuttu,.evet,.yatti,.hayir) .kd b {color:var(--rk)} .kay1.belirsiz .kd b {color:var(--amber)} .kay1 .gt {margin:0 5px}
.kay1 .kd b {display:inline-flex; align-items:center; gap:8px} .isr {font:700 17px/1 system-ui,sans-serif; width:28px; height:28px; border-radius:50%; display:grid; place-items:center; border:2px solid var(--rk); color:var(--rk)}
.kay1:is(.tuttu,.yatti) .isr {background:var(--rk); color:#08102e} .kay1.yatti .kt {opacity:.65}
@media (max-width:640px) {.kay1 {grid-template-columns:52px minmax(0,1fr); gap:4px 10px} .kay1 .kd {grid-column:2; text-align:left}}
.sonol {list-style:none; margin:10px 0 0 !important; padding:0 !important; display:grid; grid-template-columns:1fr 1fr; gap:4px 14px; text-align:left; font-size:14px} .sonol li {margin:0 !important; padding:0 !important; overflow:hidden; text-overflow:ellipsis; white-space:nowrap} .sonol b {color:var(--turkuaz); font:700 15px/1 var(--baslik); margin-right:3px} @media (max-width:640px) {.sonol {grid-template-columns:1fr}}
.sn {margin-top:8px; font-size:13px; line-height:1.4; color:#b9c1ee; text-align:left}

/* Manşet sinyal */
.man {--ic:#141d52; border-radius:16px; padding:22px 26px; position:relative; overflow:hidden; border:1px solid var(--c);
  background:linear-gradient(110deg,#141d52 35%,#2a2075)}
.man .sat {display:grid; grid-template-columns:minmax(0,1.25fr) minmax(210px,1fr) auto; gap:28px; align-items:center}
.lig {font-size:13.5px; color:var(--soluk); overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
.man .tk {display:grid; grid-template-columns:minmax(0,1fr) auto; gap:2px 14px; font:700 35px/1.12 var(--baslik); margin:8px 0 10px}
.man .tk b {font-weight:800; font-variant-numeric:tabular-nums}
.man .zam {font:700 25px/1 var(--baslik); color:var(--turkuaz)}
.devre {font:500 14.5px/1 var(--metin); color:var(--soluk); margin-left:9px}
.ned {display:flex; flex-wrap:wrap; gap:4px 18px; margin-top:12px; font-size:14.5px; color:#dfe4ff}
.ned span::before {content:""; display:inline-block; width:7px; height:7px; border-radius:2px; background:var(--c); margin-right:7px; vertical-align:2px}
.man .kk {text-align:center} .man .kk .sev {font-size:23px; margin-top:8px}
.sayi {display:grid; grid-template-columns:repeat(auto-fit,minmax(92px,1fr)); gap:10px 18px; margin-top:18px; padding-top:14px; border-top:1px solid #ffffff24}
.sayi b {display:block; font:700 25px/1.05 var(--baslik); font-variant-numeric:tabular-nums} .sayi span {font-size:13px; color:var(--soluk)}

/* Sinyal satırı */
[class*="st-key-satir"] {background:var(--yuzey); border:1px solid var(--cizgi); border-radius:12px; padding:11px 16px}
[class*="st-key-satir"]:hover {background:var(--yuzey2)}
[class*="st-key-satir_sec"] {border-color:var(--mor); background:#1d1d5c}
.sr {--b:62px; display:grid; grid-template-columns:62px minmax(150px,1.5fr) 92px minmax(150px,1.2fr); gap:16px; align-items:center}
.sr .tk {display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; gap:0 10px; font-weight:600; font-size:16px; line-height:1.35}
.sr .tk span {overflow:hidden; text-overflow:ellipsis; white-space:nowrap} .sr .tk b {font:700 20px/1.1 var(--baslik); text-align:right}
.sr .zam {font:700 23px/1 var(--baslik)} .sr .zam small {display:block; font:400 12.5px/1.3 var(--metin); color:var(--soluk); margin-top:3px}
.sr .oz {font-size:13.5px; line-height:1.4; color:#dfe4ff}

/* Analiz paneli */
.pan {border-radius:14px; background:var(--yuzey); border:1px solid var(--cizgi); padding:16px 18px; margin-bottom:12px}
.pan h3 {font:700 20px/1.1 var(--baslik); margin:0 0 10px; padding:0; color:var(--r,#fff)}
.skb {text-align:center; background:linear-gradient(160deg,#1b2768,#2b1d6e)}
.skb .ic {display:grid; grid-template-columns:1fr auto 1fr; gap:12px; align-items:center; margin:8px 0 2px}
.skb .ad {font:700 23px/1.08 var(--baslik); overflow-wrap:anywhere} .skb .sk {font:800 58px/1 var(--baslik); font-variant-numeric:tabular-nums; white-space:nowrap}
.skb .zam {font:700 30px/1 var(--baslik); color:var(--turkuaz); margin-bottom:12px}
.yorum {font:700 22px/1.15 var(--baslik)}
.bar {display:flex; gap:3px; height:10px; margin:9px 0 5px} .bar i {min-width:4px; border-radius:5px; background:var(--mavi)} .bar i:last-child {background:var(--pembe)}
.uc {display:flex; justify-content:space-between; gap:10px; font-size:13.5px; color:var(--soluk); font-variant-numeric:tabular-nums}
.dl {display:grid; grid-template-columns:repeat(3,1fr); gap:10px} .dl>div {background:var(--yuzey2); border-radius:10px; padding:11px 12px}
.dl span {display:block; font-size:13px; color:var(--soluk)} .dl b {font:700 21px/1.1 var(--baslik)}
.yuksek {color:var(--turkuaz)} .ortaS {color:var(--amber)} .dusukS {color:#b4bdec}
.iki {display:grid; grid-template-columns:1fr 1fr; gap:10px 18px}
.teh b {font:700 24px/1 var(--baslik)} .teh .cz {height:8px; border-radius:4px; background:#ffffff1c; margin:7px 0 4px} .teh .cz i {display:block; height:100%; border-radius:4px; background:var(--mavi)} .teh.d .cz i {background:var(--pembe)}
.ist {display:grid; grid-template-columns:44px 1fr 44px; gap:3px 10px; align-items:center; padding:5px 0; font-variant-numeric:tabular-nums}
.ist b {font:700 18px/1 var(--baslik)} .ist b:last-child {text-align:right} .ist span {text-align:center; font-size:13.5px; color:var(--soluk)} .ist .bar {grid-column:1/-1; height:5px; margin:0}

.blt {display:grid; grid-template-columns:70px minmax(0,1fr) 46px minmax(0,.9fr); gap:4px 14px; font-size:14.5px; align-items:center}
.blt>* {padding:5px 0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap} .blt .s {color:var(--soluk)} .blt b {text-align:center}
.bos {border:1px dashed var(--cizgi); border-radius:14px; padding:34px 24px; text-align:center; color:var(--soluk)} .bos b {display:block; font:700 25px/1.2 var(--baslik); color:#fff; margin-bottom:6px}
.not {font-size:13px; color:var(--soluk); margin:4px 0}

/* Üst gezinme */
.st-key-gezinme {border-bottom:1px solid var(--cizgi); padding-bottom:14px; margin-bottom:4px}
.st-key-sayfa [data-testid="stButtonGroup"] button, .st-key-sayfa button {min-height:46px; padding:0 22px}
.st-key-sayfa button p {font:700 19px/1 var(--baslik)!important}
[data-testid="stDateInputField"], [data-testid="stDateInput"] [role="group"], [data-testid="stDateInput"] [data-baseweb] {background:var(--yuzey2)!important; color:var(--yazi)!important; border-color:var(--cizgi)!important}

/* Fikstür */
[class*="st-key-lk_"] {background:var(--yuzey); border:1px solid var(--cizgi); border-radius:14px; overflow:hidden; gap:0!important; margin-bottom:12px}
[class*="st-key-mr_"] {position:relative; gap:0!important; border-top:1px solid #2b367599}
[class*="st-key-mr_"]:hover {background:var(--yuzey2)}
[class*="st-key-mr_"]:has(button:focus-visible) {outline:2px solid var(--turkuaz); outline-offset:-2px}
[class*="st-key-mb_"] {position:absolute!important; inset:0; width:100%!important; height:100%!important}
[class*="st-key-mb_"] * {width:100%; height:100%} [class*="st-key-mb_"] button {opacity:0; cursor:pointer}
.lg {width:22px; height:22px; object-fit:contain; flex:none; display:inline-block; filter:drop-shadow(0 0 1px #fff) drop-shadow(0 0 1px #ffffffb0)} .lg.b {width:64px; height:64px}
.lh {font-size:13.5px; color:var(--soluk)} .lh b {font:700 20px/1.1 var(--baslik); color:#fff; margin-right:7px} .lh.tek {padding:12px 16px}
.fb, .fs {display:grid; grid-template-columns:66px minmax(0,1fr) 54px 54px 138px; gap:10px; align-items:center; padding:9px 16px; font-variant-numeric:tabular-nums}
.fb {grid-template-columns:minmax(0,1fr) 54px 54px 138px; padding:12px 16px; font-size:12.5px; color:var(--soluk); background:#1a235680; text-align:center} .fb .lh {text-align:left}
.fs .sa {font:600 17px/1.1 var(--baslik); color:var(--soluk)} .fs .sa.pre {color:#fff; font-size:19px} .fs .sa.in {color:var(--turkuaz); font-size:19px} .fs .sa small {display:block; font:400 12px/1.3 var(--metin); color:var(--soluk); margin-top:2px}
.fs .tk {display:flex; align-items:center; gap:9px; font-size:15px; line-height:1.75} .fs .tk span:not(.lg) {overflow:hidden; text-overflow:ellipsis; white-space:nowrap} .fs .tk b {margin-left:auto; font:700 18px/1 var(--baslik)} .fs .kz {font-weight:600}
.fs .yz {text-align:center; font:600 17px/1 var(--baslik)} .or {text-align:center} span.or {display:grid; grid-template-columns:repeat(3,1fr); gap:5px} span.or i {font-style:normal} .fs span.or i {background:#ffffff12; border-radius:5px; padding:6px 0; font-size:13px}
.fs.dar {grid-template-columns:92px minmax(0,1fr) 26px} .fs.dar .sa {font-size:15.5px; color:#fff}
.fo {display:inline-flex; gap:3px} .fo i {width:21px; height:21px; border-radius:5px; display:grid; place-items:center; font:700 13px/1 var(--baslik); background:#4d5897; color:#fff} .fo .G {background:#159b7d} .fo .M {background:#b8366e}

/* Tablolar ve ayrıntı sayfaları */
.pan.kay {overflow-x:auto; padding:6px 10px} .pt {width:100%; border-collapse:collapse; font-size:14.5px; font-variant-numeric:tabular-nums}
.pt th {font-weight:500; font-size:13px; color:var(--soluk); text-align:center; padding:8px 8px; border:0} .pt td {padding:8px 8px; text-align:center; border:0; border-top:1px solid #2b367580; white-space:nowrap}
.pt td:first-child, .pt th:first-child {text-align:left; white-space:normal} .puan td:nth-child(2), .puan th:nth-child(2) {text-align:left} .pt .sag {text-align:right; white-space:normal} .pt .sol {text-align:left; white-space:normal} .pt .s {color:var(--soluk)}
.puan tr:hover td {background:var(--yuzey2)} .puan .no {box-shadow:inset 4px 0 0 var(--b,transparent); padding-left:14px; width:44px} .puan .pu {font:700 20px/1 var(--baslik); color:var(--turkuaz)} .tka {display:inline-flex; align-items:center; gap:10px; font-weight:500; white-space:nowrap}
.isi td {min-width:38px; border-color:var(--yuzey)} .bb h2.k {font-size:22px} .lej {display:flex; flex-wrap:wrap; gap:6px 20px; font-size:13.5px; color:var(--soluk)} .lej i {display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:7px; vertical-align:-1px}
.pan.ozt {margin-top:0; padding:16px 18px; border:1px solid var(--cizgi); grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); background:linear-gradient(100deg,#141d52,#2a2075)}
.skb.buyuk {padding:24px} .skb.buyuk .ad {font-size:29px} .skb .ad .lg {display:block; margin:0 auto 10px} .tkb {align-items:center; flex-wrap:wrap}
.ikz {display:grid; gap:4px} .ikz>div {display:grid; grid-template-rows:88px 88px 16px; text-align:center; border-radius:5px} .ikz>div:hover {background:#ffffff0d} .ikz span {display:flex; flex-direction:column; align-items:center; font-size:11px; line-height:1.2}
.ikz .u {justify-content:flex-end; border-bottom:1px solid #ffffff45} .ikz i {width:min(70%,28px); border-radius:4px 4px 0 0; background:var(--mavi)} .ikz .a i {background:var(--pembe); border-radius:0 0 4px 4px} .ikz em {font-style:normal; font-size:12.5px; color:#dfe4ff} .ikz small {font-size:12px; color:var(--soluk)}
.nk {display:inline-block; width:10px; height:10px; border-radius:3px; background:var(--mavi); margin-right:5px} .nk.p {background:var(--pembe); margin-left:14px}
.oly {display:grid; grid-template-columns:1fr 54px 1fr; gap:8px 10px; font-size:14.5px} .oly span:nth-child(3n+1) {text-align:right} .oly em {font:700 16px/1.3 var(--baslik); text-align:center; color:var(--soluk); font-style:normal} .oly b {font-weight:600} .oly .gol, .oly .pen, .oly .kk {color:var(--turkuaz)} .oly .sari {color:var(--amber)} .oly .kirmizi {color:#ff6b81}
.oy {font-size:14.5px; padding:3px 0} .oy em {display:inline-block; width:30px; font-style:normal; color:var(--soluk)}
@media (max-width:1100px) {[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-lk_"]), [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] .pan) {flex-direction:column} [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-lk_"])>[data-testid="stColumn"], [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] .pan)>[data-testid="stColumn"] {width:100%!important; flex:1 1 auto!important}}
@media (max-width:640px) {.fs {grid-template-columns:56px minmax(0,1fr) 42px 42px; padding:9px 12px; gap:8px} .fb {grid-template-columns:minmax(0,1fr) 42px 42px; padding:11px 12px; gap:8px} .fs:not(.dar) span.or, .fb span.or {display:none} .fs .yz {font-size:15.5px} .gz {display:none} .pt td, .pt th {padding:8px 5px} .skb.buyuk .ad {font-size:21px} .skb.buyuk .sk {font-size:44px} .st-key-sayfa button {padding:0 9px!important; min-height:42px} .st-key-sayfa button p {font-size:15.5px!important; letter-spacing:0}}

.dvk {display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-top:16px} .dvk>div {--c:#8f9ad6; display:flex; align-items:baseline; gap:10px; padding:11px 15px; border-radius:11px; background:#ffffff0d; border-left:4px solid var(--c)} .dvk>.guclu {--c:var(--turkuaz)} .dvk>.orta {--c:var(--amber)}
.dvk span {font-size:14.5px; color:#dfe4ff} .dvk b {font:700 25px/1 var(--baslik); color:#fff; margin-left:auto} .dvk em {font:600 15px/1 var(--baslik); color:var(--c); min-width:46px; text-align:right}
.dvk.ks {grid-column:1/-1; display:flex; flex-wrap:wrap; margin:0; gap:8px} .dvk.ks>div {padding:5px 11px; border-left-width:3px; border-radius:8px; gap:7px} .dvk.ks b {font-size:17px; margin:0} .dvk.ks em {min-width:0} .dvk.ks span {font-size:13.5px}
.krt b.iy, .krt b.iki, .krn b.iy, .krn b.iki {color:var(--mavi)}
.gt {display:inline-block; font:normal 1.05em/1 'Segoe UI Emoji','Apple Color Emoji',sans-serif; margin-right:12px; vertical-align:-.06em; filter:drop-shadow(0 0 7px var(--turkuaz)); animation:topdon 1.1s linear infinite,topgit .4s linear var(--k) forwards}
.man .tk b {text-align:right; white-space:nowrap} .sr .tk b {white-space:nowrap} @media (max-width:640px) {.man .tk {gap:2px 6px} .man .tk span {overflow-wrap:anywhere} .man .gt {font-size:17px; margin-right:5px; vertical-align:.08em}}
.skb .ad .gt {display:block; width:fit-content; margin:8px auto 0; font-size:30px} .sr .gt {font-size:22px; margin-right:9px}
@keyframes topdon {to {transform:rotate(360deg)}} @keyframes topgit {to {opacity:0; visibility:hidden}} @media (prefers-reduced-motion:reduce) {.gt {animation:topgit .1s linear var(--k) forwards}}
.kpl {font-style:normal; font-size:12px; margin-left:8px; padding:1px 7px; border:1px solid #ffffff2e; border-radius:6px; white-space:nowrap}
.okart {padding:16px 18px 12px} .obas {display:flex; justify-content:space-between; align-items:baseline} .obas b {font:700 20px/1 var(--baslik); color:#fff}
.otk {display:flex; justify-content:space-between; gap:14px; margin:8px 0 14px; font:700 23px/1.15 var(--baslik); color:#fff} .otk span {display:flex; align-items:center; gap:9px; min-width:0} .otk span:last-child {text-align:right}
.otr {display:grid; grid-template-columns:repeat(3,1fr); font-size:14px; color:var(--soluk)} .otr span:nth-child(2) {text-align:center} .otr span:nth-child(3) {text-align:right} .otr b {display:block; font:700 27px/1.05 var(--baslik); color:var(--yazi)} .otr .on {color:#fff; font-weight:600} .otr .on b {color:var(--turkuaz)}
.ocb {display:flex; gap:3px; height:8px; margin:7px 0 5px} .ocb i {border-radius:4px; background:var(--turkuaz)} .ocb i:nth-child(2) {background:#8390cf} .ocb i:nth-child(3) {background:var(--mor)}
.okart small {font-size:12.5px; color:var(--soluk)} .oik {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:18px; margin:14px 0 10px} .oik h4 {margin:0 0 5px; padding:0; font:600 16px/1.2 var(--baslik); color:#fff}
.cf {display:flex; justify-content:space-between; gap:6px; font-size:14px; color:var(--soluk)} .cf b {font:700 18px/1 var(--baslik)} .cf .on {color:#fff} .cf .on b {color:var(--turkuaz)} .oik u {display:block; height:5px; border-radius:3px; background:#ffffff1f; margin:6px 0 4px; overflow:hidden} .oik u i {display:block; height:100%; background:var(--turkuaz)}
.eks {margin-top:10px; padding-top:10px; border-top:1px solid #2b367580} .eks h5 {margin:0 0 6px; padding:0; font:600 16px/1.2 var(--baslik); color:var(--amber)} .eks .iki {gap:18px} .eks h4 {margin:0 0 2px; padding:0; font:600 14.5px/1.3 var(--metin); color:var(--soluk)} .eks ul {margin:0; padding:0; list-style:none} .eks li {margin:0; padding:2px 0; font-size:14px; line-height:1.35; color:#fff} .eks li b {font-weight:600}
.okr {margin-top:6px} .okr td, .okr th {padding:6px 4px!important; font-size:13.5px} .okart .not {margin:8px 0 0}
@media (max-width:640px) {.okart {padding:14px 13px 10px} .oik {grid-template-columns:1fr; gap:12px} .otk {font-size:20px} .okr td, .okr th {font-size:12.5px; padding:6px 2px!important}}
.rz {width:fit-content; margin:7px 0 4px; padding:4px 11px; border-radius:8px; background:#ff7ac826; border:1px solid var(--pembe); color:#ffd3ec; font:600 14.5px/1.25 var(--baslik)} .rz b {color:#fff; font-size:16px} .kk .rz {margin:9px auto 0}
.hrk {grid-column:1/-1; font-size:13.5px; color:var(--soluk)} .hrk.art {color:var(--turkuaz)} .hrk.azl {color:var(--pembe)}
.yen {display:flex; align-items:center; gap:14px; flex-wrap:wrap; padding:13px 18px; margin:2px 0 8px; border-radius:12px; border:1px solid var(--turkuaz); background:#2ee6d01f; color:#fff; font:600 17px/1.3 var(--baslik)} .yen em {font-style:normal; color:#06122e; background:var(--turkuaz); border-radius:6px; padding:3px 9px; font-weight:700}
.krt b.son {color:var(--pembe)} .krn b.son {color:var(--pembe)}
.orn {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px 18px; margin-top:16px; padding-top:14px; border-top:1px solid #ffffff1f; text-align:left} .orn h4 {grid-column:1/-1; margin:0; padding:0; font:600 15px/1.2 var(--baslik); color:var(--soluk)}
.orn span {display:block; font-size:13.5px; color:var(--soluk)} .orn b {display:block; font:700 30px/1.1 var(--baslik); color:#fff} .orn u {display:block; height:5px; border-radius:3px; background:#ffffff1f; margin-top:5px; overflow:hidden} .orn u i {display:block; height:100%; border-radius:3px; background:var(--turkuaz)}
.bb h2 {white-space:nowrap}
.go b {font:700 18px/1.2 var(--baslik); color:#fff}
.krt {display:grid; grid-template-columns:repeat(5,auto); gap:6px 12px; font-size:14.5px; margin-bottom:14px; padding-bottom:12px; border-bottom:1px solid #ffffff1f} .krt h4 {grid-column:1/-1; margin:0; padding:0; font:600 16px/1.2 var(--baslik); color:#fff} .krt i {font-style:normal; font-size:13px; color:var(--soluk)} .krt b.guclu {color:var(--turkuaz)} .krt b.orta {color:var(--amber)}
.yon {margin-top:10px; font-weight:600; color:var(--turkuaz)}
.saha.bosta {--e:.08; --d:.08; opacity:.55}
.krn {display:grid; grid-template-columns:auto minmax(0,1fr) auto auto; gap:8px 14px; align-items:baseline; font-size:14.5px} .krn small {opacity:.65} .krn b.guclu {color:var(--turkuaz)} .krn b.orta {color:var(--amber)} .krn .gol {color:var(--turkuaz); font-weight:600} .krn .yok,.krn .bek,.krn .belirsiz {opacity:.7}
@media (max-width:1250px) {.man .sat {grid-template-columns:minmax(0,1fr) auto} .man .saha {grid-column:1/-1; grid-row:2; aspect-ratio:3.4}}
@media (max-width:1100px) {[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] .man),[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] .bb) {flex-direction:column} [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] .bb)>[data-testid="stColumn"] {width:100%!important; flex:1 1 auto!important}}
@media (max-width:640px) {.block-container,[data-testid="stMainBlockContainer"] {padding:4.4rem .8rem 2rem} .logo {font-size:40px; width:100%} .ust {gap:12px 26px}
  .man {padding:16px} .man .tk {font-size:27px} .sr {grid-template-columns:54px minmax(0,1fr) auto; --b:54px; gap:12px} .sr .oz {grid-column:1/-1}}
@media (prefers-reduced-motion:no-preference) {.man.guclu::after {content:""; position:absolute; inset:0; border-radius:16px; box-shadow:inset 0 0 46px #2ee6d066; animation:nabiz 2.4s ease-in-out infinite; pointer-events:none} @keyframes nabiz {50% {opacity:.25}}}
</style>
"""


# =====================================================
# EKRAN PARÇALARI
# =====================================================

GUN_AD = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
GUN_KISA = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
AY_AD = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
SEV_AD = {"guclu": "GÜÇLÜ SİNYAL", "orta": "ORTA SİNYAL", "dusuk": "DÜŞÜK SİNYAL"}
DSEV_AD = {"guclu": "Güçlü", "orta": "Orta", "dusuk": "Düşük"}
DEVRE_AD = {"1": "1. yarı", "2": "2. yarı", "ARA": "Devre arası"}


def tr_sayi(deger, basamak=2):
    return f"{deger:.{basamak}f}".replace(".", ",")


def buyuk(yazi):
    return yazi.replace("i", "İ").replace("ı", "I").upper()


def gun_yaz(g, yil=False):
    return f"{g.day} {AY_AD[g.month - 1]}" + (f" {g.year}" if yil else "")


def saat_dk(t):
    return datetime.fromtimestamp(t, TR_SAATI).strftime("%H:%M")


def form_html(f):
    return '<span class="fo">' + "".join(f'<i class="{c}">{c}</i>' for c in f) + "</span>"


def bar(a, b):
    t = a + b
    return f'<div class="bar"><i style="width:{a / t * 100:.0f}%"></i><i style="width:{b / t * 100:.0f}%"></i></div>' if t else '<div class="bar"></div>'


def bos(baslik, metin):
    st.html(f'<div class="bos"><b>{escape(baslik)}</b>{escape(metin)}</div>')


def seviye(puan, guclu=GUCLU_ESIK, orta=ORTA_ESIK):
    return "guclu" if puan >= guclu else "orta" if puan >= orta else "dusuk"


def yuzde(v):
    return "-" if v is None else f"%{v:.0f}"


def amblem(adres):
    return f'<img class="lg" src="{escape(adres)}" alt="" loading="lazy">' if adres else ""


def gol_izle(maclar):
    """Skor değişince golü not eder; dönen top bu nota bakar. Geri alınan golde top kaybolur."""
    kayit, simdi = st.session_state.setdefault("skor_kaydi", {}), time.time()
    for m in maclar:
        skor, goller = kayit.get(m["id"], (m["skor"], []))
        goller = [g for g in goller if simdi - g[0] < GOL_SURE]
        for r in (0, 1):
            if m["skor"][r] > skor[r]:
                goller.append((simdi, r))
            elif m["skor"][r] < skor[r]:
                goller = [g for g in goller if g[1] != r]
        kayit[m["id"]] = (list(m["skor"]), goller)


def gol_topu(m, r):
    """Az önce gol atan takımın yanında dönen top."""
    goller = st.session_state.get("skor_kaydi", {}).get(m["id"], (None, []))[1]
    kalan = max((GOL_SURE - (time.time() - t) for t, q in goller if q == r), default=0)
    return f'<i class="gt" title="Gol!" style="--k:{kalan:.0f}s">⚽</i>' if kalan > 1 else ""


def kadran(puan, boy=None):
    return f'<div class="kad {seviye(puan)}" style="--p:{puan}{f";--b:{boy}px" if boy else ""}"><b>{puan}</b></div>'


def tehdit(m):
    """Sahanın parlaklığı ve tehdit çubukları için 0-100 arası basit gösterge (şut, isabet ve korner temposu). Tahmin değildir."""
    s, dk = m["ist"], max(10, m["dakika"])
    return [min(100, (s["isabet"][i] * 3 + s["sut"][i] + s["korner"][i] * 0.5) / dk * 90 / 40 * 100) for i in (0, 1)]


def saha(m):
    cizgi = '<i class="o"></i><i class="l"></i><i class="r"></i><i class="l2"></i><i class="r2"></i>'
    if not m["ist"]:
        return f'<div class="saha bosta">{cizgi}<em class="sol">İstatistik yok</em></div>'
    e, d = tehdit(m)
    return (f'<div class="saha" style="--e:{0.08 + e * 0.0082:.2f};--d:{0.08 + d * 0.0082:.2f}">{cizgi}'
            f'<em class="sol">← {escape(m["dep"])}</em><em class="sag">{escape(m["ev"])} →</em></div>')


def zaman_html(m):
    dakika = "45'" if m["devre"] == "ARA" else f"{m['dakika']}'"
    return f'<span class="saat">{dakika}</span><span class="devre">{DEVRE_AD.get(m["devre"], "")}</span>'


def yakin_yaz(m):
    if m["yakin"] is None:
        return ""
    p, ad = max(m["yakin"], 1 - m["yakin"]), m["ev"] if m["yakin"] >= 0.5 else m["dep"]
    return "Gole iki taraf da eşit yakın" if p < 0.55 else f"Gole {'belirgin biçimde' if p >= 0.65 else 'biraz'} daha yakın: {ad}"


def skor_satirlari(m):
    return "".join(f'<span>{escape(m[ad])}</span><b>{gol_topu(m, r)}{m["skor"][r]}</b>' for r, ad in enumerate(("ev", "dep")))


def oran_kutusu(m):
    parca = [(m["oran"].get(k), ad) for k, ad in (("15", "15 dk içinde"), ("30", "30 dk içinde"), ("son", "Maç sonuna dek"))]
    return '<div class="orn"><h4>Gol gelme oranı</h4>' + "".join(f'<div><span>{ad}</span><b>{yuzde(v)}</b><u><i style="width:{v or 0:.0f}%"></i></u></div>' for v, ad in parca) + "</div>"


def devre_kutusu(m, kisa=False):
    kutu = ""
    for k, ad, guclu, orta in (("iy", "İlk yarıda gol", 70, 60), ("iki", "İkinci yarıda gol", 85, 80)):
        v = m["oran"].get(k)
        if v is not None:
            sev = seviye(v, guclu, orta)
            kutu += f'<div class="{sev}"><span>{ad}</span><b>{yuzde(v)}</b><em>{DSEV_AD[sev]}</em></div>'
    return f'<div class="dvk{" ks" if kisa else ""}">{kutu}</div>' if kutu else ""


def ozet_sayilar(m):
    s = m["ist"] or {}
    adlar = (("sut", "Şut"), ("isabet", "İsabetli şut"), ("xg", "Gol beklentisi (xG)"), ("korner", "Korner"))
    return "".join(f'<div><b>{tr_sayi(sum(s[k])) if k == "xg" else int(sum(s[k]))}</b><span>{ad}</span></div>' for k, ad in adlar if k in s)


def manset(m):
    sev = seviye(m["puan"])
    nedenler = "".join(f"<span>{escape(x)}</span>" for x in m["neden"])
    return f"""<div class="man {sev}"><div class="sat"><div><div class="lig">{escape(m['lig'])}</div><div class="tk">{skor_satirlari(m)}</div>
<div class="zam">{zaman_html(m)}</div><div class="ned">{nedenler}</div><div class="yon">{escape(yakin_yaz(m))}</div></div>
{saha(m)}<div class="kk">{kadran(m['puan'], 148)}<div class="sev">{SEV_AD[sev]}</div></div></div>{devre_kutusu(m)}{oran_kutusu(m)}<div class="sayi">{ozet_sayilar(m)}</div></div>"""


def satir(m):
    s, sev = m["ist"], seviye(m["puan"])
    ozet = f"{int(sum(s['sut']))} şut, {int(sum(s['isabet']))} isabet, {int(sum(s['korner']))} korner" if s else "Maç istatistiği yok"
    neden = f"{escape(m['neden'][0])}<br>" if m["neden"] else ""
    return f"""<div class="sr {sev}">{kadran(m['puan'])}<div><div class="lig">{escape(m['lig'])}</div><div class="tk">{skor_satirlari(m)}</div></div>
<div class="zam">{m['dakika']}'<small>{DEVRE_AD.get(m['devre'], '')}</small></div>
<div class="oz"><div class="sev">{SEV_AD[sev]}</div><div class="go">30 dk içinde gol: <b>{yuzde(m['oran'].get('30'))}</b></div>{neden}{ozet}<br>{escape(yakin_yaz(m))}</div>{devre_kutusu(m, True)}</div>"""


# =====================================================
# CANLI SİNYALLER
# =====================================================

def mac_sec(kimlik):
    st.session_state.secili = st.session_state.mac_secimi = kimlik


def sinyal_paneli(maclar):
    puanli = sorted((m for m in maclar if m["puan"] is not None), key=lambda m: -m["puan"])
    st.html('<div class="bb"><h2>Gol sinyalleri</h2><span>Puan yükseldikçe gol ihtimali artar.</span></div>')
    secenek = {"Tümü": None, "Güçlü": "guclu", "Orta": "orta", "Düşük": "dusuk"}
    secim = st.segmented_control("Sinyal seviyesi", list(secenek), default="Tümü", required=True, key="seviye_filtre", label_visibility="collapsed")
    gosterilen = [m for m in puanli if secenek[secim] in (None, seviye(m["puan"]))]
    if not maclar:
        bos("Şu anda canlı maç yok", "Bir maç başladığında burada görünür.")
    elif not gosterilen:
        bos("Bu seviyede sinyal yok" if puanli else "Henüz puanlanan maç yok", "Başka bir seviye seçebilir ya da sonraki yenilemeyi bekleyebilirsin.")
    for i, m in enumerate(gosterilen):
        secili = m["id"] == st.session_state.secili
        if i == 0:
            st.html(manset(m))
            st.button("Analizi açık" if secili else "Bu maçı analiz et", key="ac_manset", on_click=mac_sec, args=(m["id"],), disabled=secili, width="stretch")
            continue
        with st.container(key=f"satir_{'sec_' if secili else ''}{m['id']}"):
            sol, sag = st.columns([5, 1], vertical_alignment="center")
            sol.html(satir(m))
            sag.button("Açık" if secili else "Analiz et", key=f"ac_{m['id']}", on_click=mac_sec, args=(m["id"],), disabled=secili, width="stretch")
    kalan = [m for m in maclar if m["puan"] is None]
    if kalan:
        with st.expander(f"Diğer canlı maçlar ({len(kalan)})", expanded=not puanli):
            st.html('<div class="blt">' + "".join(f"<span>{m['dakika']}'</span><span>{escape(m['ev'])} - {escape(m['dep'])}</span><b>{m['skor'][0]}-{m['skor'][1]}</b><span class='s'>Puan bekleniyor</span>" for m in kalan) + "</div>")


def analiz_paneli(maclar):
    st.html('<div class="bb"><h2>Maç analizi</h2></div>')
    liste = {m["id"]: m for m in sorted(maclar, key=lambda m: -(m["puan"] or 0))}
    if not liste:
        bos("Analiz edilecek maç bekleniyor", "Canlı maç başlayınca burada açılır.")
        return
    if st.session_state.secili not in liste:
        st.session_state.secili = next(iter(liste))
    st.session_state.mac_secimi = st.session_state.secili
    st.selectbox("Analiz edilecek maç", list(liste), format_func=lambda i: f"{liste[i]['ev']} - {liste[i]['dep']}" if i in liste else "", key="mac_secimi",
                 on_change=lambda: mac_sec(st.session_state.mac_secimi), label_visibility="collapsed")
    m = liste[st.session_state.secili]
    ev, dep, s = escape(m["ev"]), escape(m["dep"]), m["ist"]
    st.html(f"""<div class="pan skb"><div class="lig">{escape(m['lig'])}</div><div class="ic"><div class="ad">{ev}{gol_topu(m, 0)}</div><div class="sk">{m['skor'][0]} - {m['skor'][1]}</div><div class="ad">{dep}{gol_topu(m, 1)}</div></div>
<div class="zam">{zaman_html(m)}</div>{saha(m)}{oran_kutusu(m) if m['oran'] else ''}</div>""")
    if not s:
        st.info("Bu maçın istatistikleri henüz yok.")
        return
    cubuk = "".join(f'<div class="teh {k}"><span class="lig">{ad}</span><br><b class="{"yuksek" if t >= 72 else "ortaS" if t >= 40 else "dusukS"}">{"YÜKSEK" if t >= 72 else "ORTA" if t >= 40 else "DÜŞÜK"}</b><div class="cz"><i style="width:{max(2, t):.0f}%"></i></div></div>'
                    for k, ad, t in zip("ed", (ev, dep), tehdit(m)))
    st.html(f'<div class="pan" style="--r:var(--turkuaz)"><h3>Takımların gol tehdidi</h3><div class="iki">{cubuk}</div></div>')
    adlar = (("top", "Topla oynama %"), ("sut", "Şut"), ("isabet", "İsabetli şut"), ("xg", "Gol beklentisi (xG)"), ("korner", "Korner"), ("faul", "Faul"), ("sari", "Sarı kart"), ("kirmizi", "Kırmızı kart"))
    yaz = lambda k, i: tr_sayi(s[k][i]) if k == "xg" else int(s[k][i])
    st.html('<div class="pan" style="--r:var(--pembe)"><h3>Maç istatistikleri</h3>' + "".join(f'<div class="ist"><b>{yaz(k, 0)}</b><span>{ad}</span><b>{yaz(k, 1)}</b>{bar(*s[k])}</div>' for k, ad in adlar if k in s) + "</div>")


def canli_sayfasi():
    maclar = veri(canli_maclar)
    if maclar is None:
        return
    gol_izle(maclar)
    puanli = [m for m in maclar if m["puan"] is not None]
    st.html(f"""<div class="ust"><div class="olc"><b>{len(maclar)}</b><span>canlı maç</span></div><div class="olc"><b>{len(puanli)}</b><span>analiz edilen maç</span></div>
<div class="olc"><b style="color:var(--turkuaz)">{sum(seviye(m['puan']) == 'guclu' for m in puanli)}</b><span>güçlü sinyal</span></div></div>""")
    sol, sag = st.columns([1.65, 1], gap="large")
    with sag:
        analiz_paneli(maclar)
    with sol:
        sinyal_paneli(maclar)


# =====================================================
# MAÇ ÖNÜ, FİKSTÜR, PUAN DURUMU, İSTATİSTİKLER
# =====================================================

def gun_secici(anahtar, geri, ileri):
    bugun = datetime.now(TR_SAATI).date()
    adlar = {-1: "Dün", 0: "Bugün", 1: "Yarın"}
    return st.segmented_control("Gün", [bugun + timedelta(days=i) for i in range(-geri, ileri + 1)], default=bugun, required=True, key=anahtar, label_visibility="collapsed",
                                format_func=lambda g: adlar.get((g - bugun).days, f"{GUN_KISA[g.weekday()]} {g.day}"))


def lig_secici(anahtar):
    return st.pills("Lig", LIGLER, default=LIGLER[0], required=True, key=anahtar, label_visibility="collapsed")


def iki_secenek(ad, p, evet, hayir):
    if p is None:
        return f'<div><h4>{ad}</h4><div class="cf"><span>Veri yok</span></div></div>'
    p = round(p)
    parca = "".join(f'<span class="{"on" if x >= 50 else ""}">{a} <b>%{x}</b></span>' for a, x in ((evet, p), (hayir, 100 - p)))
    return f'<div><h4>{ad}</h4><div class="cf">{parca}</div><u><i style="width:{p}%"></i></u></div>'


def onu_karti(m):
    en, adlar = m["taraf"].index(max(m["taraf"])), (m["ev"], "Berabere", m["dep"])
    taraf = "".join(f'<span class="{"on" if i == en else ""}"><b>%{x:.0f}</b>{escape(adlar[i])}</span>' for i, x in enumerate(m["taraf"]))
    cubuk = "".join(f'<i style="width:{x:.0f}%"></i>' for x in m["taraf"])
    alt = [f"Beklenen gol {tr_sayi(m['gol'][0], 1)} - {tr_sayi(m['gol'][1], 1)}."] if m["gol"] else []
    alt += ["En olası skorlar: " + ", ".join(f"{escape(s)} (%{p:.0f})" for s, p in m["skorlar"])] if m["skorlar"] else []
    return (f'<div class="okart"><div class="obas"><span class="lig">{escape(m["lig"])}</span><b>{saat_dk(m["zaman"])}</b></div>'
            f'<div class="otk"><span>{amblem(m["ev_logo"])}{escape(m["ev"])}</span><span>{escape(m["dep"])}{amblem(m["dep_logo"])}</span></div>'
            f'<div class="otr">{taraf}</div><div class="ocb">{cubuk}</div>'
            f'<div class="oik">{iki_secenek("1,5 gol", m["ust15"], "Üst", "Alt")}{iki_secenek("2,5 gol", m["ust25"], "Üst", "Alt")}{iki_secenek("Karşılıklı gol", m["kg"], "Var", "Yok")}</div><p class="not">{" ".join(alt)}</p></div>')


def onu_sayfasi():
    gun = gun_secici("on_gun", 0, 6)
    maclar = veri(mac_onu, gun)
    if maclar is None:
        return
    st.html(f'<div class="bb"><h2>Maç önü yüzdeleri</h2><span>{gun_yaz(gun)} {GUN_AD[gun.weekday()]}, {len(maclar)} maç</span></div>')
    if not maclar:
        bos("Bu günde başlamamış maç yok", "Başka bir gün seçebilirsin.")
    for bas in range(0, len(maclar), 2):
        for sutun, m in zip(st.columns(2, gap="medium"), maclar[bas:bas + 2]):
            with sutun, st.container(key=f"lk_o{m['id']}"):
                st.html(onu_karti(m))
    st.html('<div class="not">Yüzdeler tahmindir, kesinlik taşımaz.</div>')


def fikstur_satiri(m):
    skor = ["", ""] if m["durum"] in ("bekliyor", "ertelendi") else m["skor"]
    sol = {"bekliyor": saat_dk(m["zaman"]), "bitti": "Bitti", "ertelendi": "Ertelendi"}.get(m["durum"]) or ("Devre" if m["devre"] == "ARA" else f"{m['dakika']}'")
    renk = {"bekliyor": "pre", "canli": "in"}.get(m["durum"], "")
    tk = "".join(f'<div class="tk{" kz" if m["durum"] == "bitti" and m["skor"][r] > m["skor"][1 - r] else ""}">{amblem(m[a + "_logo"])}<span>{escape(m[a])}</span><b>{gol_topu(m, r)}{skor[r]}</b></div>' for r, a in enumerate(("ev", "dep")))
    oran = "".join(f"<i>{tr_sayi(x)}</i>" for x in m["oran"]) if m["oran"] else ""
    return f'<div class="fs"><span class="sa {renk}">{sol}</span><div class="tks">{tk}</div><span class="yz">{yuzde(m["ust25"])}</span><span class="yz">{yuzde(m["kg"])}</span><span class="or">{oran}</span></div>'


def fikstur_sayfasi():
    gun = gun_secici("fik_gun", 2, 5)
    maclar = veri(fikstur, gun)
    if maclar is None:
        return
    gol_izle(maclar)
    canli = sum(m["durum"] == "canli" for m in maclar)
    st.html(f'<div class="bb"><h2>{gun_yaz(gun)} {GUN_AD[gun.weekday()]}</h2><span>{len(maclar)} maç{f", {canli} tanesi canlı" if canli else ""}</span></div>')
    if not maclar:
        bos("Bu günde maç yok", "Başka bir gün seçebilirsin.")
        return
    sutun = st.columns(2, gap="medium")
    for no, lig in enumerate(dict.fromkeys(m["lig"] for m in maclar)):
        with sutun[no % 2], st.container(key=f"lk_{no}"):
            st.html(f'<div class="fb"><div class="lh"><b>{escape(lig)}</b></div><span>2,5 üst</span><span>KG var</span><span class="or"><i>1</i><i>X</i><i>2</i></span></div>' + "".join(fikstur_satiri(m) for m in maclar if m["lig"] == lig))


def puan_sayfasi():
    lig = lig_secici("puan_lig")
    st.html(f'<div class="bb"><h2>{escape(lig)}</h2></div>')
    kip = st.segmented_control("Tablo", ["Genel", "İç saha", "Deplasman"], default="Genel", required=True, key="puan_kip", label_visibility="collapsed")
    tablo = veri(puan_durumu, lig, kip)
    if tablo is None:
        return
    if not tablo:
        bos("Puan durumu yok", "Sezon başlayınca tablo burada görünür.")
        return
    satirlar = "".join(
        f'<tr><td class="no">{i}</td><td><span class="tka">{amblem(x["logo"])}{escape(x["takim"])}</span></td><td>{x["o"]}</td><td>{x["g"]}</td><td>{x["b"]}</td><td>{x["m"]}</td><td class="gz">{x["ag"]}</td><td class="gz">{x["yg"]}</td>'
        f'<td>{x["ag"] - x["yg"]:+d}</td><td class="pu">{x["p"]}</td><td class="gz">{form_html(x["form"])}</td></tr>' for i, x in enumerate(tablo, 1))
    st.html('<div class="pan kay"><table class="pt puan"><tr><th>#</th><th>Takım</th><th>O</th><th>G</th><th>B</th><th>M</th><th class="gz">AG</th><th class="gz">YG</th><th>Av.</th><th>Puan</th><th class="gz">Son 5</th></tr>' + satirlar + "</table></div>")


def istatistik_sayfasi():
    lig = lig_secici("ist_lig")
    st.html(f'<div class="bb"><h2>{escape(lig)}</h2><span>Takım ortalamaları</span></div>')
    tablo = veri(istatistikler, lig)
    if tablo is None:
        return
    if not tablo:
        bos("İstatistik yok", "Sezon başlayınca istatistikler burada görünür.")
        return
    kolon = (("n", "Maç", 0), ("ago", "Attığı", 2), ("ygo", "Yediği", 2), ("u15", "1,5 üst", "%"), ("u25", "2,5 üst", "%"), ("kg", "KG var", "%"), ("sut", "Şut", 1), ("isabet", "İsabet", 1), ("korner", "Korner", 1), ("kart", "Kart", 1))
    ayar = {"Takım": st.column_config.TextColumn(pinned=True, width=170)}
    for _, ad, f in kolon:
        ayar[ad] = st.column_config.ProgressColumn(format="%%%.0f", min_value=0, max_value=100, width=110) if f == "%" else st.column_config.NumberColumn(format=f"%.{f}f", width=84)
    sirali = sorted(tablo, key=lambda x: -x["ago"])
    st.dataframe({"Takım": [x["takim"] for x in sirali], **{ad: [x.get(k) for x in sirali] for k, ad, _ in kolon}}, column_config=ayar, hide_index=True, height=38 * (len(sirali) + 1) + 4, row_height=38, width="stretch")
    st.html('<div class="not">Sıralamak için sütun başlığına tıkla.</div>')


# =====================================================
# KUPONUM (seçimler bu oturumda tutulur, sayfa yenilenince silinir)
# =====================================================

KUPON_TARAF = ("1", "X", "2", "1X", "12", "X2")
KUPON_SECIM = {  # grup -> seçenekler; bir maçta birden çok gruptan seçim yapılırsa hepsi birden tutmalıdır
    "Taraf": [f"ms:{x}" for x in KUPON_TARAF],
    "Toplam gol": [f"gol:{y}:{c}" for c in (0.5, 1.5, 2.5, 3.5, 4.5, 5.5) for y in ("ust", "alt")],
    "Karşılıklı gol": ["kg:var", "kg:yok"],
    "Takım golü": [f"{t}:{y}:{c}" for t in ("ev", "dep") for c in (0.5, 1.5, 2.5, 3.5) for y in ("ust", "alt")],
    "İlk yarı golü": [f"iy:{y}:{c}" for c in (0.5, 1.5, 2.5) for y in ("ust", "alt")],
}
KUPON_DURUM = {"tuttu": "Tuttu", "yatti": "Yattı", "evet": "Şu an tutuyor", "hayir": "Şu an tutmuyor", "bekliyor": "Başlamadı", "belirsiz": "Bekleniyor", "iptal": "Ertelendi ya da iptal"}
KUPON_ISARET = {"tuttu": "✓", "evet": "✓", "yatti": "✕", "hayir": "✕"}


def kosul_adi(k, ev="Ev sahibi", dep="Deplasman"):
    tur, *x = k.split(":")
    if tur == "ms":
        return {"1": f"{ev} kazanır", "X": "Berabere", "2": f"{dep} kazanır", "1X": f"1X ({ev} kaybetmez)", "12": "12 (berabere bitmez)", "X2": f"X2 ({dep} kaybetmez)"}[x[0]]
    if tur == "kg":
        return f"Karşılıklı gol {x[0]}"
    return {"gol": "", "ev": f"{ev} ", "dep": f"{dep} ", "iy": "İlk yarı "}[tur] + f"{x[1].replace('.', ',')} {'üst' if x[0] == 'ust' else 'alt'}"


def kosul_durumu(k, skor, iy, ilk_yari, bitti, ev, dep):
    """(durum, eksik). Durumlar: tuttu ve yatti kesindir; evet ve hayir maç sürerken şu anki hâli anlatır."""
    tur, *x = k.split(":")
    e, d = skor
    if tur == "ms":
        oldu = ("1" if e > d else "2" if e < d else "X") in x[0]
        if bitti:
            return ("tuttu" if oldu else "yatti"), ""
        if oldu:
            return "evet", ""
        if x[0] == "12":
            return "hayir", "berabere bitmemeli"
        if x[0] == "X":
            return "hayir", f"{dep if e > d else ev} {abs(e - d)} gol atmalı"
        takim, fark = (ev, d - e) if "1" in x[0] else (dep, e - d)
        return "hayir", f"{takim} {fark + (x[0] in '12')} gol daha atmalı"
    if tur == "kg":
        if e and d:
            return ("tuttu" if x[0] == "var" else "yatti"), ""
        if bitti:
            return ("yatti" if x[0] == "var" else "tuttu"), ""
        return ("evet", "") if x[0] == "yok" else ("hayir", "iki takım da gol atmalı" if not e and not d else f"{dep if e else ev} gol atmalı")
    if tur == "iy" and not ilk_yari:
        if iy is None:
            return "belirsiz", "ilk yarı skoru bekleniyor"
        n, bitti = sum(iy), True
    else:
        n = {"gol": e + d, "iy": e + d, "ev": e, "dep": d}[tur]
    c, ust = float(x[1]), x[0] == "ust"
    if n > c:
        return ("tuttu" if ust else "yatti"), ""
    if bitti:
        return ("yatti" if ust else "tuttu"), ""
    kalan = int(c) + 1 - n
    kim = {"ev": f"{ev} ", "dep": f"{dep} "}.get(tur, "ilk yarıda " if tur == "iy" else "")
    return ("hayir", f"{kim}{kalan} gol daha {'atmalı' if tur in ('ev', 'dep') else 'lazım'}") if ust else ("evet", f"{kim}{kalan} gol daha olursa yatar")


def kupon_sonucu(durumlar):
    """Kuponun geneli: bir maç yatarsa yatar, hepsi tutunca tutar. Ertelenen maç sayılmaz."""
    d = [x for x in durumlar if x != "iptal"]
    return "yatti" if "yatti" in d else "tuttu" if d and all(x == "tuttu" for x in d) else "iptal" if not d else "suruyor"


def ayak_durumu(a, m):
    """Kupondaki maçın durumu: (durum, eksikler, skor)."""
    if not m or m["durum"] == "bekliyor":
        return "bekliyor", [], None
    if m["durum"] == "ertelendi":
        return "iptal", [], None
    bitti = m["durum"] == "bitti"
    sonuc = [kosul_durumu(k, m["skor"], m["iy"], not bitti and m["devre"] == "1", bitti, a["ev"], a["dep"]) for k in a["kosul"]]
    d = {x for x, _ in sonuc}
    durum = next((x for x in ("yatti", "belirsiz", "hayir", "evet") if x in d), "tuttu")
    return durum, [y for x, y in sonuc if y and x == durum and x != "yatti"], m["skor"]


def ayak_html(a, m):
    durum, eksik, skor = ayak_durumu(a, m)
    if m and m["durum"] == "canli":
        dakika = "Devre" if m["devre"] == "ARA" else f"{m['dakika']}'"
        zaman = f'<b class="cn">{dakika}</b>'
    else:
        zaman = f'<b>{"MS" if m and m["durum"] == "bitti" else saat_dk(a["zaman"])}</b><small>{gun_yaz(datetime.fromtimestamp(a["zaman"], TR_SAATI))}</small>'
    isaret = f'<i class="isr" aria-hidden="true">{KUPON_ISARET[durum]}</i>' if durum in KUPON_ISARET else ""
    gereken = ", ".join(eksik)
    secim = " ve ".join(kosul_adi(k, a["ev"], a["dep"]) for k in a["kosul"])
    return (f'<div class="kay1 {durum}"><div class="kz">{zaman}</div><div class="km"><div class="kt"><span>{escape(a["ev"])}{gol_topu(a, 0)}</span><b>{f"{skor[0]} - {skor[1]}" if skor else "-"}</b><span>{gol_topu(a, 1)}{escape(a["dep"])}</span></div>'
            f'<div class="ks">{escape(secim)}</div></div><div class="kd"><b>{isaret}{KUPON_DURUM[durum]}</b>{f"<small>{escape(buyuk(gereken[0]) + gereken[1:])}</small>" if gereken else ""}</div></div>')


def kupona_ekle(m, kosullar):
    ss = st.session_state
    ss.kupon = [a for a in ss.kupon if a["id"] != m["id"]] + [{"id": m["id"], "zaman": m["zaman"], "ev": m["ev"], "dep": m["dep"], "kosul": kosullar}]
    for grup in KUPON_SECIM:
        ss[f"kp_{grup}"] = None
    ss.kp_mac = None


def kupondan_cikar(kimlik=None):
    st.session_state.kupon = [a for a in st.session_state.kupon if kimlik and a["id"] != kimlik]


def kupon_sayfasi():
    ss = st.session_state
    st.html('<div class="bb"><h2>Kuponum</h2><span>Seçimlerin canlı takip edilir.</span></div>')
    maclar = {}
    for gun in {datetime.fromtimestamp(a["zaman"], TR_SAATI).date() for a in ss.kupon}:
        maclar.update({m["id"]: m for m in veri(fikstur, gun) or []})
    gol_izle(maclar.values())
    if ss.kupon:
        durumlar = [ayak_durumu(a, maclar.get(a["id"]))[0] for a in ss.kupon]
        genel = kupon_sonucu(durumlar)
        adlar = (("tuttu", "tuttu"), ("yatti", "yattı"), ("evet", "şu an tutuyor"), ("hayir", "şu an tutmuyor"), ("belirsiz", "bekleniyor"), ("bekliyor", "başlamadı"), ("iptal", "ertelendi"))
        ozet = ", ".join(f"{durumlar.count(k)} {ad}" for k, ad in adlar if k in durumlar)
        baslik = {"tuttu": "Kupon tuttu", "yatti": "Kupon yattı", "suruyor": "Sürüyor", "iptal": "Ertelendi"}[genel]
        satirlar = "".join(ayak_html(a, maclar.get(a["id"])) for a in sorted(ss.kupon, key=lambda a: a["zaman"]))
        st.html(f'<div class="pan kup {genel}"><div class="kb"><h3>{len(ss.kupon)} maç</h3><b>{baslik}</b></div><p class="kp">{ozet}</p>{satirlar}</div>')
        with st.popover("Düzenle"):
            for a in ss.kupon:
                st.button(f"{a['ev']} - {a['dep']} maçını çıkar", key=f"kps_{a['id']}", on_click=kupondan_cikar, args=(a["id"],), width="stretch")
            st.button("Kuponun tamamını sil", key="kpt", on_click=kupondan_cikar, width="stretch")
    else:
        bos("Kuponunda maç yok", "Aşağıdan maçını ve seçimini ekle.")
    with st.expander("Kupona maç ekle", expanded=not ss.kupon):
        gun = gun_secici("kp_gun", 0, 4)
        secenek = {m["id"]: m for m in veri(fikstur, gun) or [] if m["durum"] in ("bekliyor", "canli")}
        if ss.get("kp_mac") not in secenek:
            ss.kp_mac = None
        kimlik = st.selectbox("Maç", list(secenek), index=None, key="kp_mac", placeholder="Maç seç ya da takım adı yaz",
                              format_func=lambda i: f"{saat_dk(secenek[i]['zaman'])}  {secenek[i]['ev']} - {secenek[i]['dep']}  ({secenek[i]['lig']})" if i in secenek else "")
        m = secenek.get(kimlik)
        ev, dep = (m["ev"], m["dep"]) if m else ("Ev sahibi", "Deplasman")
        for sutun, (grup, liste) in zip(st.columns(len(KUPON_SECIM)), KUPON_SECIM.items()):
            sutun.selectbox(grup, liste, index=None, key=f"kp_{grup}", format_func=lambda k: kosul_adi(k, ev, dep), placeholder="Seçme")
        kosullar = [ss[f"kp_{g}"] for g in KUPON_SECIM if ss.get(f"kp_{g}")]
        st.button("Kupona ekle", key="kp_ekle", type="primary", disabled=not (m and kosullar), on_click=kupona_ekle, args=(m, kosullar))


# =====================================================
# ANA EKRAN
# =====================================================

SAYFALAR = {"Canlı sinyaller": canli_sayfasi, "Maç önü": onu_sayfasi, "Fikstür": fikstur_sayfasi, "Puan durumu": puan_sayfasi, "İstatistikler": istatistik_sayfasi, "Kuponum": kupon_sayfasi}


def main():
    for ad, deger in (("secili", None), ("kupon", [])):
        st.session_state.setdefault(ad, deger)
    st.html(STIL)
    with st.sidebar:
        st.subheader("API")
        st.text_input("API anahtarı", type="password", key="api_anahtari", placeholder="Anahtarını yapıştır")
        st.caption("Yalnızca bu oturumda kalır, dosyaya yazılmaz.")
    with st.container(key="gezinme"):
        sol, sag = st.columns([1, 2.1], vertical_alignment="center")
        sol.html('<div class="logo">GOL<span>KOKUSU</span><b></b><small>CANLI GOL SİNYALLERİ • FUTBOL ANALİZİ</small></div>')
        sayfa = sag.segmented_control("Sayfa", list(SAYFALAR), default="Canlı sinyaller", required=True, key="sayfa", label_visibility="collapsed")
    if ORNEK_VERI:
        st.info("Örnek veriler gösteriliyor. Takımlar, skorlar ve yüzdeler gerçek değildir.")
    canli = sayfa in ("Canlı sinyaller", "Fikstür", "Kuponum")
    st.fragment(SAYFALAR[sayfa], run_every=CANLI_SURE if canli else None)()


main()
