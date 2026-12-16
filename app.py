"""MATCH IQ • Streamlit Cloud • streamlit>=1.40 ve requests
Secrets: API_FOOTBALL_KEY. Yerelde çalıştırmak için streamlit run app.py
"""
import math
import time
from collections import deque
from datetime import datetime, timezone, timedelta
from html import escape
from threading import Lock

import requests
import streamlit as st
import streamlit.components.v1 as components

BASE = "https://v3.football.api-sports.io/fixtures"
RUN = {"1H", "2H", "ET", "LIVE"}
PHASE = {"1H": "İlk yarı", "2H": "İkinci yarı", "HT": "Devre arası",
         "ET": "Uzatma", "BT": "Ara", "P": "Penaltılar", "INT": "Oyun durdu",
         "SUSP": "Askıda", "LIVE": "Canlı", "FT": "Bitti", "AET": "Bitti",
         "PEN": "Bitti", "ABD": "Yarıda kaldı", "PST": "Ertelendi"}
FIELDS = ("Total Shots", "Shots on Goal", "Shots insidebox", "Corner Kicks", "Ball Possession")
LABELS = ("Şut", "İsabetli şut", "Ceza sahası içi şut", "Korner", "Topla oynama")
TR = timezone(timedelta(hours=3))


def num(x):
    try:
        n = float(str(x).strip().rstrip("%"))
        return n if math.isfinite(n) and n >= 0 else None
    except (ValueError, TypeError):
        return None


def stamp(t):
    return datetime.fromtimestamp(t, TR).strftime("%H:%M:%S")


def status(m):
    s = m["fixture"].get("status") or {}
    return s.get("short"), num(s.get("elapsed")), int(num(s.get("extra")) or 0)


def names(m):
    return tuple(str(m["teams"][side].get("name") or "—") for side in ("home", "away"))


def score(m):
    return tuple(num((m.get("goals") or {}).get(k)) for k in ("home", "away"))


def fmt(v):
    return "—" if v is None else f"{v:g}"


def result(m):
    return " – ".join(map(fmt, score(m)))


def index_matches(rows):
    out = {}
    for m in rows:
        try:
            fid = int(m["fixture"]["id"])
            status(m)
            names(m)
            score(m)
            out[fid] = m
        except (TypeError, ValueError, KeyError, AttributeError):
            continue
    if rows and not out:
        raise ValueError
    return out


class Feed:
    """Tek sunucu sürecinde oturumlar arası ortak önbellek ve istek sınırı."""
    def __init__(self):
        self.lock = Lock()
        self.live = None
        self.details = {}
        self.calls = deque()
        self.limit = self.left = None
        self.until = 0
        self.reason = ""
        self.count = 0

    def pause(self, seconds, message):
        self.until = time.time() + seconds
        self.reason = message

    def request(self, key, params):
        now = time.time()
        if now < self.until:
            return None
        while self.calls and now - self.calls[0] >= 61:
            self.calls.popleft()
        if len(self.calls) >= 8:
            self.pause(61 - (now - self.calls[0]), "Yerel dakika sınırı")
            return None
        self.calls.append(now)
        self.count += 1
        try:
            r = requests.get(BASE, params=params, headers={"x-apisports-key": key},
                             timeout=(4, 12), allow_redirects=False)
            h = {k.lower(): v for k, v in r.headers.items()}
            for attr in ("limit", "remaining"):
                v = num(h.get("x-ratelimit-requests-" + attr))
                if v is not None:
                    setattr(self, "limit" if attr == "limit" else "left", int(v))
            if self.left == 0:
                tomorrow = datetime.now(timezone.utc).date() + timedelta(days=1)
                reset = datetime.combine(tomorrow, datetime.min.time(), timezone.utc)
                self.pause(max(65, reset.timestamp() - now + 5), "Günlük kota doldu")
            elif r.status_code == 429 or num(h.get("x-ratelimit-remaining")) == 0:
                self.pause(max(65, num(h.get("retry-after")) or 0), "API hız sınırı")
            if r.status_code in (401, 403):
                self.pause(300, "API anahtarını ve plan erişimini kontrol et")
                return None
            if r.status_code == 204:
                return {}
            r.raise_for_status()
            body = r.json()
            if body.get("errors"):
                if self.until <= now:
                    self.pause(180, "API isteği reddetti. Planı, anahtarı ve kotayı kontrol et")
                return None
            if not isinstance(body.get("response"), list):
                raise ValueError
            return index_matches(body["response"])
        except (requests.RequestException, ValueError, TypeError, AttributeError):
            if self.until <= now:
                self.pause(65, "API bağlantısı veya yanıtı geçersiz")
            return None

    def listing(self, key, ttl):
        with self.lock:
            if not self.live or time.time() - self.live[0] >= ttl:
                rows = self.request(key, {"live": "all"})
                if rows is not None:
                    self.live = time.time(), rows
                    self.details = {i: x for i, x in self.details.items() if i in rows}
            return self.live or (0, {})

    def scan(self, key, ids, ttl):
        with self.lock:
            missing = [i for i in ids[:10] if time.time() - self.details.get(i, (0,))[0] >= ttl]
            if missing:
                params = ({"id": missing[0]} if len(missing) == 1 else
                          {"ids": "-".join(map(str, missing))})
                data = self.request(key, params)
                if data is not None:
                    now = time.time()
                    for i in missing:
                        self.details[i] = now, data.get(i)
            return {i: self.details[i] for i in ids[:10] if i in self.details}

    def summary(self):
        with self.lock:
            wait = math.ceil(self.until - time.time())
            msg = f"{self.reason} · {wait} sn sonra tekrar denenecek." if wait > 0 else ""
            return self.count, self.left, self.limit, msg


@st.cache_resource
def shared_feed():
    return Feed()


def extract(m):
    teams = {}
    for row in m.get("statistics") or []:
        if not isinstance(row, dict):
            continue
        values = {x.get("type"): num(x.get("value")) for x in row.get("statistics") or []
                  if isinstance(x, dict)}
        tid = (row.get("team") or {}).get("id")
        if tid is not None:
            teams[tid] = tuple(values.get(f) for f in FIELDS)
    return tuple(teams.get(m["teams"][side].get("id"), (None,) * 5)
                 for side in ("home", "away"))


def team(v):
    shots, target, inside, corners, possession = (x or 0 for x in v)
    pressure = 2*shots + 4*target + 2*corners + .15*possession + inside
    threat = 5*target + 3*inside + 1.5*shots + corners
    return pressure, threat


def analyse(m, ts, history):
    phase, minute, extra = status(m)
    a, b = extract(m)
    if any(v[0] is None or v[1] is None for v in (a, b)):
        return None
    totals = tuple(None if None in pair else sum(pair) for pair in zip(a, b))
    shots, target, inside, corners, _ = totals
    p, t = zip(team(a), team(b))
    out = dict(values=(a,b), pressure=p, threat=t, totals=totals, points=None, trend=None)
    if minute is None or phase not in RUN:
        return out
    minute += extra
    # Son 3–10 oyun dakikasındaki ağırlıklı üretimi önceki tempoyla kıyasla.
    counters = (shots, target, inside or 0, corners or 0)
    power = sum(x*w for x,w in zip(counters, (.8, 4, 1.5, 1.2)))
    if history:
        last = history[-1]
        if (last[1] != phase or minute < last[2] or ts - last[0] > 720
                or any(x < y for x,y in zip(counters, last[3]))):
            history.clear()
    if not history or ts > history[-1][0]:
        history.append((ts, phase, minute, counters, power))
    change = 0
    for old, _, start, _, prev in history:
        if 3 <= minute-start <= 10 and 0 < ts-old <= 720:
            change = (power-prev)/(minute-start) - prev/max(10, start)
            out["trend"] = change
            break
    hg, ag = score(m)
    close = 0 if None in (hg, ag) else (4 if abs(hg-ag) <= 1 else -4)
    duration = max(18, minute)
    pace = min(70, 48*power/duration)
    pressure = min(15, 6*max(0, sum(p)-15)/duration)
    points = pace + pressure + close + max(-12, min(15, change*10))
    if minute < 15 or target < 2:
        points = min(44, points)
    out["points"] = round(max(0, min(100, points)))
    return out


def grade(n):
    return "Güçlü" if n >= 70 else "Orta" if n >= 45 else "Düşük"


def level(n):
    return "Yüksek" if n >= 30 else "Orta" if n >= 15 else "Düşük"


def comparison(pair, clubs, word):
    if not sum(pair):
        return "Henüz belirgin bir üstünlük yok"
    if abs(pair[0]-pair[1]) < .1*sum(pair):
        return "İki takım dengede"
    return clubs[int(pair[1] > pair[0])] + " daha " + word


def clock(m, ts, ttl):
    phase, minute, extra = status(m)
    if minute is None:
        st.write(PHASE.get(phase, phase or "Saat bilgisi yok"))
        return
    age = max(0, int(time.time()-ts))
    running = phase in RUN and age < ttl + 30
    # Tarayıcı yalnızca sayısal değer alır. Sekme arka planda kalsa da süre kaymaz.
    render = st.iframe if hasattr(st, "iframe") else components.html
    render(f"""<!doctype html>
    <div id="clock" style="font:700 26px monospace;color:#44e6ce"></div>
    <script>
    const origin=Date.now(), tick={int(running)}, base={int((minute+extra)*60)};
    function draw(){{
      const age={age}+Math.floor((Date.now()-origin)/1000);
      const n=base+tick*Math.min(age,{ttl+30});
      const pad=x=>String(x).padStart(2,'0');
      document.getElementById('clock').textContent=pad(Math.floor(n/60))+':'+pad(n%60);
      if(tick && age<{ttl+30}) setTimeout(draw,250);
    }}
    draw();
    </script>""", height=47)
    st.caption(PHASE.get(phase, phase or "—") + (" · yaklaşık süre" if running else " · saat durdu"))


STYLE = """
<style>
.stApp{background:radial-gradient(ellipse at 90% 0%,#28224e,transparent 50%),
linear-gradient(130deg,#081426,#101a32);color:#eff5ff}
[data-testid=stHeader]{background:transparent}
[data-testid=stSidebar]{background:#101d35;border-right:1px solid #29405e}
.block-container{max-width:none;padding:3.8rem 3.5% 3rem}
.stApp :is(h1,h2,h3,h4,p,label,summary,[data-testid=stMetricValue]){color:#edf4ff}
.stApp [data-testid=stCaptionContainer] p{color:#adc0dd}
.stApp [data-testid=stMetricValue]{font-size:1.65rem;font-weight:750}
.stApp [data-baseweb=select]>div,.stApp [data-testid=stExpander]{background:#172845;color:#f3f7ff}
.stApp [data-baseweb=select] input{color:#fff}
.st-key-signals,.st-key-game,.st-key-pressure,.st-key-threat{
background:linear-gradient(120deg,#122c43,#16233e);border:1px solid #26516b;
border-radius:19px;padding:1.15rem}
.st-key-signals{border-top:3px solid #3adfc5}
.st-key-game,.st-key-threat{background:linear-gradient(115deg,#211e43,#172541);border-color:#524781}
.st-key-pressure{border-top:3px solid #5eb1ff}
.st-key-threat{border-top:3px solid #b397ff}
.brand{color:#f8fbff;font:950 30px system-ui;letter-spacing:1px}
.brand span{color:#43e4cb}
.iqrow{display:grid;grid-template-columns:105px 1fr auto;align-items:center;
gap:14px;padding:13px;background:#0b1931;border-left:3px solid var(--tone);
border-radius:10px;font:500 15px system-ui;color:#f3f8ff;overflow-wrap:anywhere}
.iqrow b{color:var(--tone)}.iqrow small{color:#abc2dc;display:block;margin-top:4px}
@media(max-width:650px){.iqrow{grid-template-columns:1fr auto}.iqrow>div:nth-child(2){grid-row:2;grid-column:1/-1}}
</style>"""
BRAND = '<div class="brand">⚽ MATCH <span>IQ</span></div>'


def signal_row(entry):
    fid, m, data = entry
    n = data["points"]
    color = {"Güçlü":"#43e4bc","Orta":"#ffca72","Düşük":"#a5b6d3"}[grade(n)]
    home, away = map(escape, names(m))
    _, minute, extra = status(m)
    minute_text = fmt(minute) + (f"+{extra}" if extra else "")
    s, t, i, c, _ = map(fmt, data["totals"])
    trend = data["trend"]
    label = "Tempo ölçülüyor" if trend is None else (
        "Tempo arttı" if trend > .2 else "Tempo azaldı" if trend < -.2 else "Tempo sabit")
    st.html(f"""<div class="iqrow" style="--tone:{color}">
    <div><b>{grade(n)}</b><small>{minute_text}′ · {result(m)}</small></div>
    <div>{home} &nbsp;–&nbsp; {away}<small>{s} şut · {t} isabet · {i} ceza sahası içi · {c} korner</small></div>
    <div><b>{n} / 100</b><small>{label}</small></div></div>""")


def show_detail(m, ts, ttl, data):
    clubs = names(m)
    with st.container(key="game"):
        st.caption("MAÇ MERKEZİ   /   " + str((m.get("league") or {}).get("name") or "Canlı"))
        left, mid, right = st.columns([2,1,2])
        for col, name, label in zip((left,right), clubs, ("EV SAHİBİ","DEPLASMAN")):
            col.caption(label)
            col.subheader(name)
        with mid:
            st.subheader(result(m))
            clock(m, ts, ttl)
        st.caption(f"Son skor verisi {stamp(ts)} · Türkiye saati")
    if not data:
        st.info("İki takımın şut ve isabet verileri tamamlandığında analiz açılır.")
        return
    columns = st.columns(2)
    for col,key,title,word in zip(columns, ("pressure","threat"), ("Baskı analizi","Gol tehdidi"),
                                  ("baskılı","tehlikeli")):
        pair = data[key]
        with col, st.container(key=key):
            st.subheader(title)
            st.write(comparison(pair, clubs, word))
            st.progress(pair[0]/sum(pair) if sum(pair) else 0.0)
            st.caption(f"Ev {pair[0]:.1f}   •   Deplasman {pair[1]:.1f}")
    a,b = data["threat"]
    phase, minute, extra = status(m)
    first = second = "—"
    if phase == "1H" and minute is not None:
        first = level((a+b)*max(0,45-minute)/45 + (5 if any(score(m)) else 0)) if minute < 45 else "Ek süre"
        second = "Başlamadı"
    elif phase in ("HT","2H","ET","BT","P","FT","PEN","AET"):
        first = "Tamamlandı"
        if phase == "HT":
            second = "Başlamadı"
        elif phase == "2H" and minute is not None:
            second = level((a+b)*(90-minute)/90) if minute < 90 else "Ek süre"
        elif phase != "2H":
            second = "Tamamlandı"
    st.subheader("Gol tehdidi")
    for col, title, val in zip(st.columns(5), ("İlk yarı","İkinci yarı","Genel maç","Ev sahibi","Deplasman"),
                               (first,second,level(a+b),level(a),level(b))):
        col.metric(title,val)
    st.caption("Aktif yarı için kalan süre ve maçın toplam hücum verileri kullanılır. Genel ve takım seviyeleri birikimlidir.")
    st.table([{"Gösterge": label, "Ev sahibi": fmt(x), "Deplasman": fmt(y)}
              for label,x,y in zip(LABELS[:-1]+("Topla oynama (%)",), *data["values"])])
    if any(None in v for v in data["values"]):
        st.caption("Eksik değerler çizgiyle gösterilir ve puana katkı yapmaz.")


def remember():
    st.session_state.chosen = st.session_state.picker


@st.fragment(run_every=15)
def dashboard(key, ttl):
    feed = shared_feed()
    listed, live = feed.listing(key, ttl)
    usage = st.empty()
    warning = st.empty()
    if live:
        ids = sorted(live, key=lambda i: (status(live[i])[0] not in RUN,
                                          -(status(live[i])[1] or 0), i))
        ss = st.session_state
        if ss.get("chosen") not in live:
            ss.chosen = ids[0]
        def label(i):
            return " – ".join(names(live[i])) + f"  ·  {i}"
        selected = st.selectbox("Canlı maç seç", ids, index=ids.index(ss.chosen),
                                key="picker", format_func=label, on_change=remember)
        if selected not in live:
            selected = ss.chosen
        ss.chosen = selected
        scan_ids = [selected] + [i for i in ids if i != selected and status(live[i])[0] in RUN][:9]
        cache = feed.scan(key, scan_ids, ttl)
        histories = ss.setdefault("histories", {})
        for i in list(histories):
            if i not in live:
                del histories[i]
        signals = []
        detail = None
        for i in scan_ids:
            ts, m = cache.get(i, (0,None))
            if not m or time.time()-ts >= ttl+30:
                continue
            if ts < listed and (status(m) != status(live[i]) or score(m) != score(live[i])):
                continue
            data = analyse(m, ts, histories.setdefault(i, deque(maxlen=15)))
            if i == selected:
                detail = m, ts, data
            if data and data["points"] is not None:
                signals.append((i,m,data))
        signals.sort(key=lambda x: -x[2]["points"])
        strong = [x for x in signals if x[2]["points"] >= 70]
        with st.container(key="signals"):
            st.subheader("Gol sinyalleri")
            st.caption(f"{len(live)} canlı   /   {len(scan_ids)} tarama kapsamında   /   {len(signals)} puanlandı   /   {len(strong)} güçlü")
            st.caption("0–100 hücum yoğunluğu puanıdır. Gol olasılığı veya xG değildir.")
            if strong:
                for item in strong:
                    signal_row(item)
            else:
                st.write("Şu an güçlü sinyal yok." if signals else "Puanlama için aktif oyun ve iki takımın istatistikleri bekleniyor.")
            if len(signals) > len(strong):
                with st.expander("Orta ve düşük sinyaller", expanded=not strong):
                    for item in signals[len(strong):]:
                        signal_row(item)
            st.caption("Güçlü ≥ 70 · Orta 45–69 · Düşük 0–44. İlk 15 dakikada veya 2 isabetten azsa en fazla 44 puan.")
        if detail:
            show_detail(detail[0],detail[1],ttl,detail[2])
        else:
            show_detail(live[selected],listed,ttl,None)
    elif listed:
        st.info("Şu anda canlı maç yok. Liste otomatik yenilenecek.")
    else:
        st.info("Canlı liste henüz alınamadı.")
    count,left,limit,msg = feed.summary()
    quota = f"Kalan {fmt(left)} / {fmt(limit)}" if left is not None else "Kota bildirilmedi"
    updated = stamp(listed) if listed else "—"
    usage.caption(f"Liste {updated} TSİ   •   Sunucu açılışından beri {count} istek   •   {quota}")
    if msg:
        warning.warning(msg + " Görünen veriler önbellekten gelebilir.")


def main():
    st.set_page_config(page_title="MATCH IQ", page_icon="⚽", layout="wide")
    st.html(STYLE)
    st.html(BRAND)
    st.caption("LIVE MATCH CENTER   /   CANLI FUTBOL ANALİZİ")
    try:
        key = st.secrets["API_FOOTBALL_KEY"].strip()
    except (FileNotFoundError, KeyError, AttributeError):
        key = ""
    if not key:
        st.error("Streamlit Secrets içinde API_FOOTBALL_KEY tanımla.")
        return
    with st.sidebar:
        st.html(BRAND)
        st.caption("LIVE FOOTBALL INTELLIGENCE")
        st.divider()
        interval = st.selectbox("Veri yenileme aralığı", [2,5,10,15,30], format_func=lambda n:f"{n} dakika")
        st.caption(f"Sabit seçimle saatte yaklaşık {120//interval} istek. Yeni maç seçimleri ek istek oluşturabilir.")
        st.caption("Seçilen maç ve süresi en ilerideki aktif maçlar taranır. Toplam sınır 10 maçtır.")
        st.divider()
        st.write("Puan nasıl hesaplanıyor?")
        st.caption("Şut kalitesi, korner, baskı, skor farkı ve oynanan süre hesaba katılır. Aynı devrede yeterli veri birikince son 3–10 dakikanın temposu önceki bölümle karşılaştırılır.")
        st.caption("Sayaç API’nin bildirdiği dakikadan ilerler. Duraklamalar veri yenilendiğinde algılanır.")
    dashboard(key, interval*60)


if __name__ == "__main__":
    main()
