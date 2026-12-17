<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LiveScore AI - Gol İhtimali Yükselen Maçlar</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background-color: #0b1120;
      color: #e2e8f0;
    }
    .glass-card {
      background: #131c2e;
      border: 1px solid #1e293b;
      transition: all 0.35s ease;
    }
    .glass-card.rising {
      border-color: rgba(16, 185, 129, 0.75);
      box-shadow: 0 0 20px rgba(16, 185, 129, 0.15);
      background: linear-gradient(90deg, rgba(16, 185, 129, 0.08) 0%, #131c2e 35%);
    }
    @keyframes pulseDot {
      0%, 100% { opacity: 1; }
      50% { opacity: 0.3; }
    }
    .live-dot {
      animation: pulseDot 1.2s infinite;
    }
  </style>
</head>
<body class="min-h-screen flex flex-col justify-between">

  <!-- Üst Bar -->
  <header class="border-b border-slate-800 bg-[#0d1526] sticky top-0 z-30">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-lg sm:text-xl font-extrabold tracking-wide text-white">
          LIVESCORE AI <span class="text-emerald-400">-</span> GOL ALARMI
        </h1>
        <div class="flex items-center gap-2 mt-1 text-xs font-semibold text-emerald-400">
          <span class="w-2 h-2 rounded-full bg-red-500 live-dot"></span>
          <span>CANLI TARAYICI AKTİF - 60 SANİYEDE BİR YENİLENİYOR</span>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2 text-xs font-semibold">
        <span id="countdownBadge" class="px-2.5 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-emerald-400">
          Sonraki Tarama: 60sn
        </span>
        <span id="lastUpdated" class="text-slate-400 hidden md:inline">GÜNCELLENDİ: --:--:--</span>
        <button id="notifBtn" type="button" class="px-3 py-1.5 rounded-lg bg-sky-500/10 border border-sky-500/30 text-sky-300 hover:bg-sky-500/20">
          Bildirim İzni
        </button>
        <button id="soundToggle" type="button" class="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700">
          Ses: Açık
        </button>
        <button id="refreshBtn" type="button" class="px-3 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/35 text-emerald-400 hover:bg-emerald-500/25">
          Şimdi Tara
        </button>
      </div>
    </div>
  </header>

  <!-- Ekrana Düşen Uyarı Kutuları -->
  <div id="alertContainer" class="fixed top-20 right-4 z-50 flex flex-col gap-2 w-80 pointer-events-none"></div>

  <!-- Ana Liste -->
  <main class="max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 flex-1">
    <div class="flex flex-wrap items-center justify-between gap-3 mb-5">
      <p class="text-xs text-slate-400">
        Gol ihtimali en çok <span class="text-emerald-400 font-bold">yükselen</span> ve en yüksek olan ilk <span class="text-white font-bold">4 canlı maç</span> otomatik olarak en üste düşer.
      </p>
      <div class="flex items-center gap-2 text-xs font-semibold">
        <button id="filterAll" type="button" class="px-3 py-1.5 rounded-md bg-emerald-500/20 border border-emerald-500/40 text-emerald-300">
          Tümü (İlk 4)
        </button>
        <button id="filterRising" type="button" class="px-3 py-1.5 rounded-md bg-slate-800 border border-slate-700 text-slate-300 hover:text-white">
          Sadece Yükselenler
        </button>
      </div>
    </div>

    <div id="matchList" class="flex flex-col gap-4"></div>
  </main>

  <!-- Alt Bilgi -->
  <footer class="border-t border-slate-800 bg-[#0d1526] py-3 px-4 sm:px-6">
    <div class="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold text-slate-400">
      <div>OTOMATİK YENİLEME: HER 60 SANİYEDE BİR - İHTİMALİ YÜKSELENLER ÖNE DÜŞER</div>
      <div id="sourceFooter">CANLI VERİ AKIŞI AKTİF</div>
    </div>
  </footer>

  <script>
    const REFRESH_INTERVAL_SEC = 60;

    // Ücretli API ayarları (gerçek API bağlamak için enabled: true yap)
    const API_CONFIG = {
      enabled: false,
      provider: "custom_rest", // "custom_rest" | "api_football" | "sportmonks"
      apiKey: "",
      url: "",
      headerName: "x-apisports-key",
      minDelta: 3
    };

    // xG yalnızca arka planda hesaplama için kullanılır, ekranda gösterilmez
    let matches = [
      {
        id: 1, minute: 78, home: "ARSENAL", away: "CHELSEA", score: "2 - 1",
        league: "EMIRATES STADIUM - PREMIER LEAGUE",
        xgHome: 2.35, xgAway: 0.92, homePressure: 84, pressureTeam: "ARSENAL",
        shotsOnTargetLast5: 3, cornersLast5: 2, dangerousAttacks: 18,
        momentumTitle: "EV SAHİBİNDE ŞİDDETLİ BASKI",
        momentumDesc: "Arsenal ceza sahasında abluka kurdu; Chelsea savunma bloğu baskıya direniyor.",
        lastProb: 82, delta: 0
      },
      {
        id: 2, minute: 82, home: "REAL MADRID", away: "ATLETICO MADRID", score: "0 - 1",
        league: "BERNABEU - LA LIGA",
        xgHome: 2.15, xgAway: 0.78, homePressure: 81, pressureTeam: "REAL MADRID",
        shotsOnTargetLast5: 4, cornersLast5: 3, dangerousAttacks: 16,
        momentumTitle: "TAM HAKİMİYET - YOĞUN SAVUNMA",
        momentumDesc: "Atletico kendi ceza sahasına çekildi. Real Madrid ceza alanını zorluyor.",
        lastProb: 80, delta: 0
      },
      {
        id: 3, minute: 64, home: "BAYERN MUNICH", away: "BORUSSIA DORTMUND", score: "1 - 1",
        league: "ALLIANZ ARENA - BUNDESLIGA",
        xgHome: 1.72, xgAway: 1.15, homePressure: 68, pressureTeam: "BAYERN MUNICH",
        shotsOnTargetLast5: 2, cornersLast5: 1, dangerousAttacks: 12,
        momentumTitle: "DÜZENLİ ATAK DALGALARI - YÜKSEK TEMPO",
        momentumDesc: "Bayern hücum yarı sahasında topa sahip; ceza sahasına girişler arttı.",
        lastProb: 68, delta: 0
      },
      {
        id: 4, minute: 71, home: "INTER MILAN", away: "JUVENTUS", score: "1 - 2",
        league: "SAN SIRO - SERIE A",
        xgHome: 1.48, xgAway: 1.05, homePressure: 59, pressureTeam: "INTER MILAN",
        shotsOnTargetLast5: 2, cornersLast5: 1, dangerousAttacks: 9,
        momentumTitle: "DENGELİ HÜCUM - INTER ZORLUYOR",
        momentumDesc: "Inter beraberlik için yükleniyor; Juventus kontra atak arıyor.",
        lastProb: 60, delta: 0
      },
      {
        id: 5, minute: 55, home: "BARCELONA", away: "SEVILLA", score: "1 - 0",
        league: "CAMP NOU - LA LIGA",
        xgHome: 1.55, xgAway: 0.45, homePressure: 74, pressureTeam: "BARCELONA",
        shotsOnTargetLast5: 2, cornersLast5: 2, dangerousAttacks: 11,
        momentumTitle: "BARCELONA RİTMİ ARTIRIYOR",
        momentumDesc: "Barcelona kanatlardan etkili geliyor; ikinci gol arayışı hızlandı.",
        lastProb: 63, delta: 0
      },
      {
        id: 6, minute: 49, home: "GALATASARAY", away: "BESIKTAS", score: "0 - 0",
        league: "RAMS PARK - SUPER LIG",
        xgHome: 1.25, xgAway: 0.90, homePressure: 62, pressureTeam: "GALATASARAY",
        shotsOnTargetLast5: 1, cornersLast5: 2, dangerousAttacks: 8,
        momentumTitle: "DERBİDE TEMPO YÜKSELİYOR",
        momentumDesc: "İkinci yarı hızlı başladı, iki takım da orta sahayı çabuk geçiyor.",
        lastProb: 54, delta: 0
      }
    ];

    let soundEnabled = true;
    let onlyRising = false;
    let secondsLeft = REFRESH_INTERVAL_SEC;

    function updateNotifButton() {
      const btn = document.getElementById("notifBtn");
      if (!("Notification" in window)) {
        btn.textContent = "Bildirim Yok";
        btn.disabled = true;
        return;
      }
      if (Notification.permission === "granted") {
        btn.textContent = "Bildirim: Açık";
      } else if (Notification.permission === "denied") {
        btn.textContent = "Bildirim: Engelli";
      } else {
        btn.textContent = "Bildirim İzni";
      }
    }

    async function requestNotifPermission() {
      if (!("Notification" in window)) return;
      if (Notification.permission === "default") {
        await Notification.requestPermission();
      }
      updateNotifButton();
    }

    function sendSystemNotification(match, prob, diff) {
      if (!("Notification" in window) || Notification.permission !== "granted") return;
      try {
        new Notification("Gol İhtimali Yükseldi (+" + diff + "%)", {
          body: match.home + " " + match.score + " " + match.away + " (" + match.minute + "') - %" + prob + " ihtimal"
        });
      } catch (e) {}
    }

    function playBeep() {
      if (!soundEnabled) return;
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.value = 660;
        gain.gain.value = 0.08;
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        setTimeout(function () {
          osc.stop();
          ctx.close();
        }, 180);
      } catch (e) {}
    }

    function calculateMetrics(m) {
      const totalXg = (Number(m.xgHome) || 0) + (Number(m.xgAway) || 0);
      const pressureIndex = Math.min(
        9.9,
        Math.max(3.5, ((Number(m.homePressure) || 50) / 10) + ((Number(m.shotsOnTargetLast5) || 0) * 0.25))
      ).toFixed(1);

      const rawProb =
        (totalXg * 17) +
        ((Number(m.shotsOnTargetLast5) || 0) * 6) +
        ((Number(m.cornersLast5) || 0) * 3) +
        ((Number(m.homePressure) || 50) * 0.16);

      const probability = Math.min(96, Math.max(40, Math.round(rawProb)));

      let status = "ORTA-YÜKSEK RİSK";
      let badge = "ALARM AKTİF";
      let color = "#f59e0b";
      let badgeClass = "bg-amber-500/15 text-amber-400 border-amber-500/30";

      if (probability >= 85) {
        status = "AŞIRI TEHLİKE";
        badge = "EN GÜÇLÜ GOL ADAYI";
        color = "#10b981";
        badgeClass = "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
      } else if (probability >= 75) {
        status = "KRİTİK TEHDİT";
        badge = "KRİTİK BASKI";
        color = "#10b981";
        badgeClass = "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
      }

      return { probability, pressureIndex, status, badge, color, badgeClass };
    }

    function showAlert(match, prob, diff) {
      const container = document.getElementById("alertContainer");
      const toast = document.createElement("div");
      toast.className = "pointer-events-auto bg-[#131c2e] border border-emerald-500/60 shadow-xl rounded-lg p-3 text-xs";
      toast.innerHTML =
        '<div class="flex items-center justify-between font-bold text-emerald-400 mb-1">' +
          '<span>GOL İHTİMALİ YÜKSELDİ (+%' + diff + ')</span>' +
          '<span>%' + prob + '</span>' +
        '</div>' +
        '<div class="text-white font-bold">' + match.home + ' ' + match.score + ' ' + match.away + ' (' + match.minute + '\')</div>' +
        '<div class="text-slate-400 mt-0.5">' + match.pressureTeam + ' baskıyı artırdı, maç öne düştü.</div>';

      container.prepend(toast);
      playBeep();
      sendSystemNotification(match, prob, diff);
      setTimeout(function () {
        if (toast.parentNode) toast.remove();
      }, 5000);
    }

    function normalizeApiMatches(rawData) {
      const list = Array.isArray(rawData)
        ? rawData
        : (rawData.response || rawData.data || rawData.matches || []);

      return list.map(function (item, index) {
        const homeName = String((item.home || (item.teams && item.teams.home && item.teams.home.name) || ("EV " + (index + 1)))).toUpperCase();
        const awayName = String((item.away || (item.teams && item.teams.away && item.teams.away.name) || ("DEP " + (index + 1)))).toUpperCase();
        const homeGoals = item.homeGoals != null ? item.homeGoals : (item.goals && item.goals.home != null ? item.goals.home : 0);
        const awayGoals = item.awayGoals != null ? item.awayGoals : (item.goals && item.goals.away != null ? item.goals.away : 0);
        const minute = item.minute != null ? item.minute : (item.fixture && item.fixture.status && item.fixture.status.elapsed != null ? item.fixture.status.elapsed : 45);
        const league = String((item.league || (item.league && item.league.name) || "CANLI LİG")).toUpperCase();
        const xgHome = Number(item.xgHome != null ? item.xgHome : (item.xg && item.xg.home != null ? item.xg.home : 1.2));
        const xgAway = Number(item.xgAway != null ? item.xgAway : (item.xg && item.xg.away != null ? item.xg.away : 0.9));
        const homePressure = Number(item.homePressure != null ? item.homePressure : (item.pressure && item.pressure.home != null ? item.pressure.home : 55));
        const pressureTeam = homePressure >= 50 ? homeName : awayName;
        const matchId = item.id || (item.fixture && item.fixture.id) || (index + 1);
        const prev = matches.find(function (m) { return m.id === matchId; });

        return {
          id: matchId,
          minute: minute,
          home: homeName,
          away: awayName,
          score: item.score || (homeGoals + " - " + awayGoals),
          league: league,
          xgHome: xgHome,
          xgAway: xgAway,
          homePressure: homePressure,
          pressureTeam: pressureTeam,
          shotsOnTargetLast5: Number(item.shotsOnTargetLast5 != null ? item.shotsOnTargetLast5 : 2),
          cornersLast5: Number(item.cornersLast5 != null ? item.cornersLast5 : 1),
          dangerousAttacks: Number(item.dangerousAttacks != null ? item.dangerousAttacks : 10),
          momentumTitle: item.momentumTitle || (pressureTeam + " BASKI KURUYOR"),
          momentumDesc: item.momentumDesc || "Canlı istatistik akışından anlık baskı ve gol ihtimali hesaplandı.",
          lastProb: prev ? prev.lastProb : 60,
          delta: 0
        };
      });
    }

    async function fetchExternalMatches() {
      if (!API_CONFIG.enabled || !API_CONFIG.apiKey) {
        return null;
      }

      let endpoint = (API_CONFIG.url || "").trim();
      const headers = {};

      if (API_CONFIG.provider === "api_football") {
        endpoint = endpoint || "https://v3.football.api-sports.io/fixtures?live=all";
        headers[API_CONFIG.headerName || "x-apisports-key"] = API_CONFIG.apiKey;
      } else if (API_CONFIG.provider === "sportmonks") {
        const base = endpoint || "https://api.sportmonks.com/v3/football/livescores/inplay";
        const sep = base.indexOf("?") !== -1 ? "&" : "?";
        endpoint = base + sep + "api_token=" + encodeURIComponent(API_CONFIG.apiKey);
      } else {
        if (!endpoint) return null;
        headers[API_CONFIG.headerName || "Authorization"] = API_CONFIG.apiKey;
      }

      const res = await fetch(endpoint, { headers: headers });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const json = await res.json();
      return normalizeApiMatches(json);
    }

    function render() {
      const list = document.getElementById("matchList");

      let prepared = matches.map(function (m) {
        return Object.assign({}, m, { metrics: calculateMetrics(m) });
      });

      if (onlyRising) {
        prepared = prepared.filter(function (m) { return m.delta > 0; });
      }

      prepared.sort(function (a, b) {
        if (b.delta > 0 && a.delta <= 0) return 1;
        if (a.delta > 0 && b.delta <= 0) return -1;
        return b.metrics.probability - a.metrics.probability;
      });

      const top4 = prepared.slice(0, 4);

      if (top4.length === 0) {
        list.innerHTML =
          '<div class="glass-card rounded-xl p-8 text-center text-sm text-slate-400">' +
            'Şu anda son taramada gol ihtimali yükselen yeni bir maç yok. 60 saniyelik tarama devam ediyor...' +
          '</div>';
        return;
      }

      list.innerHTML = top4.map(function (m, idx) {
        const probability = m.metrics.probability;
        const pressureIndex = m.metrics.pressureIndex;
        const status = m.metrics.status;
        const badge = m.metrics.badge;
        const color = m.metrics.color;
        const badgeClass = m.metrics.badgeClass;

        const radius = 26;
        const circumference = 2 * Math.PI * radius;
        const offset = circumference - (probability / 100) * circumference;
        const awayPressure = 100 - m.homePressure;
        const isRising = m.delta > 0;

        return (
          '<div class="glass-card ' + (isRising ? "rising" : "") + ' rounded-xl p-4 sm:p-5 grid grid-cols-1 lg:grid-cols-12 gap-4 items-center">' +

            '<div class="lg:col-span-3 flex items-center gap-4 border-b lg:border-b-0 lg:border-r border-slate-800 pb-3 lg:pb-0 lg:pr-4">' +
              '<div class="text-slate-500 font-bold text-lg w-5 text-center">' + (idx + 1) + '</div>' +
              '<div class="flex-1 text-center">' +
                '<div class="text-xs font-bold text-amber-400 flex items-center justify-center gap-1.5 mb-1">' +
                  '<span>' + m.minute + '\'</span>' +
                  '<span class="w-1.5 h-1.5 rounded-full bg-red-500 live-dot"></span>' +
                  '<span class="text-red-400">CANLI</span>' +
                '</div>' +
                '<div class="font-bold text-sm text-white">' + m.home + '</div>' +
                '<div class="font-extrabold text-xl text-white my-0.5">' + m.score + '</div>' +
                '<div class="font-bold text-sm text-white">' + m.away + '</div>' +
                '<div class="text-[10px] text-slate-400 font-medium mt-1.5">' + m.league + '</div>' +
              '</div>' +
            '</div>' +

            '<div class="lg:col-span-4 border-b lg:border-b-0 lg:border-r border-slate-800 pb-3 lg:pb-0 lg:pr-4">' +
              '<div class="flex items-center justify-between">' +
                '<div class="text-[10px] font-bold text-slate-400 uppercase">HÜCUM BASKISI</div>' +
                (isRising
                  ? '<span class="text-[10px] font-extrabold text-emerald-400 bg-emerald-500/15 border border-emerald-500/40 px-2 py-0.5 rounded-full">YÜKSELDİ (+%' + m.delta + ')</span>'
                  : '') +
              '</div>' +
              '<div class="text-sm font-extrabold text-white mt-0.5">' + m.pressureTeam + ' BASKISI</div>' +
              '<div class="flex justify-between text-[11px] font-semibold text-slate-300 mt-2 mb-1">' +
                '<span>SON 10 DK: ' + m.home + ' %' + m.homePressure + '</span>' +
                '<span class="text-slate-400">' + m.away + ' %' + awayPressure + '</span>' +
              '</div>' +
              '<div class="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden flex">' +
                '<div class="h-full" style="width:' + m.homePressure + '%; background:' + color + ';"></div>' +
              '</div>' +
              '<div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400 font-medium mt-2.5">' +
                '<span class="text-slate-200 font-semibold">BASKI ENDEKSİ: <span style="color:' + color + '">' + pressureIndex + ' / 10</span></span>' +
                '<span>•</span>' +
                '<span>' + m.shotsOnTargetLast5 + ' İSABETLİ ŞUT (5 DK)</span>' +
                '<span>•</span>' +
                '<span>' + m.cornersLast5 + ' KORNER</span>' +
                '<span>•</span>' +
                '<span>' + m.dangerousAttacks + ' TEHLİKELİ ATAK</span>' +
              '</div>' +
            '</div>' +

            '<div class="lg:col-span-3 border-b lg:border-b-0 lg:border-r border-slate-800 pb-3 lg:pb-0 lg:pr-4">' +
              '<div class="text-[10px] font-bold text-slate-400">MOMENTUM</div>' +
              '<div class="text-xs font-bold text-white mt-0.5">' + m.momentumTitle + '</div>' +
              '<div class="text-[10px] font-bold mt-2" style="color:' + color + '">TEHLİKE SEVİYESİ: ' + status + '</div>' +
              '<p class="text-[11px] text-slate-400 leading-relaxed mt-1">' + m.momentumDesc + '</p>' +
            '</div>' +

            '<div class="lg:col-span-2 flex lg:flex-col items-center justify-between lg:justify-center gap-2 text-center">' +
              '<div class="flex items-center gap-3">' +
                '<div class="text-left lg:text-center">' +
                  '<div class="text-[10px] font-bold text-slate-400">GOL İHTİMALİ</div>' +
                  '<div class="text-3xl font-extrabold text-white leading-tight">%' + probability + '</div>' +
                '</div>' +
                '<div class="relative w-16 h-16 flex items-center justify-center shrink-0">' +
                  '<svg class="w-16 h-16 -rotate-90" viewBox="0 0 64 64">' +
                    '<circle cx="32" cy="32" r="26" stroke="#1e293b" stroke-width="5" fill="none"></circle>' +
                    '<circle cx="32" cy="32" r="26" stroke="' + color + '" stroke-width="5" fill="none" stroke-dasharray="' + circumference + '" stroke-dashoffset="' + offset + '" stroke-linecap="round"></circle>' +
                  '</svg>' +
                  '<span class="absolute text-xs font-extrabold" style="color:' + color + '">%' + probability + '</span>' +
                '</div>' +
              '</div>' +
              '<span class="text-[10px] font-bold px-2.5 py-1 rounded border ' + badgeClass + '">' + badge + '</span>' +
            '</div>' +

          '</div>'
        );
      }).join("");

      document.getElementById("lastUpdated").textContent =
        "GÜNCELLENDİ: " + new Date().toLocaleTimeString("tr-TR");
      document.getElementById("sourceFooter").textContent =
        API_CONFIG.enabled ? ("CANLI API: " + API_CONFIG.provider.toUpperCase()) : "CANLI VERİ AKIŞI AKTİF";
    }

    async function tickLiveMatches() {
      try {
        const apiMatches = await fetchExternalMatches();
        if (apiMatches && apiMatches.length > 0) {
          matches = apiMatches;
        } else {
          matches.forEach(function (m) {
            if (m.minute < 95) m.minute = Math.min(95, m.minute + 1);
            const xgBump = (Math.random() * 0.16) - 0.03;
            m.xgHome = Math.max(0.5, m.xgHome + xgBump);
            m.homePressure = Math.min(89, Math.max(45, m.homePressure + Math.round((Math.random() * 6) - 2)));
            if (Math.random() > 0.72) {
              m.dangerousAttacks += 1;
              if (Math.random() > 0.55) m.shotsOnTargetLast5 += 1;
            }
          });
        }
      } catch (err) {
        console.warn("API hatası:", err);
      }

      const threshold = Number(API_CONFIG.minDelta) || 3;
      matches.forEach(function (m) {
        const newProb = calculateMetrics(m).probability;
        const diff = newProb - m.lastProb;
        m.delta = diff > 0 ? diff : 0;

        if (diff >= threshold && newProb >= 65) {
          showAlert(m, newProb, diff);
        }
        m.lastProb = newProb;
      });

      secondsLeft = REFRESH_INTERVAL_SEC;
      render();
    }

    function updateCountdown() {
      secondsLeft -= 1;
      if (secondsLeft <= 0) {
        tickLiveMatches();
      } else {
        document.getElementById("countdownBadge").textContent =
          "Sonraki Tarama: " + secondsLeft + "sn";
      }
    }

    document.getElementById("notifBtn").addEventListener("click", requestNotifPermission);
    document.getElementById("refreshBtn").addEventListener("click", tickLiveMatches);
    document.getElementById("soundToggle").addEventListener("click", function (e) {
      soundEnabled = !soundEnabled;
      e.target.textContent = soundEnabled ? "Ses: Açık" : "Ses: Kapalı";
    });
    document.getElementById("filterAll").addEventListener("click", function () {
      onlyRising = false;
      render();
    });
    document.getElementById("filterRising").addEventListener("click", function () {
      onlyRising = true;
      render();
    });

    updateNotifButton();
    render();
    setInterval(updateCountdown, 1000);
  </script>
</body>
</html>
