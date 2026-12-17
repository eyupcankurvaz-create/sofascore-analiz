<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>GolOlasılık IQ — Canlı Gol İhtimali Motoru</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
    body {
      font-family: 'Inter', sans-serif;
      background-color: #0b0f17;
      color: #e2e8f0;
    }
    /* Özel Kaydırma Çubuğu */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #0f1522; }
    ::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #334155; }

    /* Dairesel İlerleme Animasyonu */
    .circle-progress {
      transition: stroke-dashoffset 0.6s cubic-bezier(0.4, 0, 0.2, 1), stroke 0.4s ease;
      transform: rotate(-90deg);
      transform-origin: 50% 50%;
    }
  </style>
</head>
<body class="min-h-screen flex flex-col selection:bg-emerald-500/30 selection:text-emerald-200">

  <!-- Üst Navigasyon -->
  <header class="border-b border-slate-800/80 bg-[#0d121d]/95 backdrop-blur sticky top-0 z-30">
    <div class="max-w-[1440px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
      <div class="flex items-center gap-6">
        <!-- Logo -->
        <div class="flex items-center gap-2">
          <span class="text-xl font-extrabold tracking-tight text-white">Gol<span class="text-emerald-400 italic">IQ</span></span>
          <span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <span class="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse"></span> CANLI MOTOR
          </span>
        </div>

        <!-- Menü -->
        <nav class="hidden md:flex items-center gap-1 text-sm font-medium">
          <button class="px-3 py-1.5 rounded-lg bg-emerald-500/10 text-emerald-400 font-semibold">Olasılık Akışı</button>
          <button onclick="simulateLiveTick()" class="px-3 py-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/60 transition">Veri Simülasyonu Tetikle ↻</button>
        </nav>
      </div>

      <!-- Sağ Arama & Filtre -->
      <div class="flex items-center gap-3">
        <div class="relative hidden sm:block">
          <svg class="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
          <input id="searchInput" type="text" placeholder="Takım veya lig ara..." class="bg-[#131a29] border border-slate-800 text-sm text-slate-200 placeholder-slate-500 rounded-lg pl-9 pr-4 py-1.5 w-60 focus:outline-none focus:border-emerald-500/50 transition" />
        </div>
      </div>
    </div>
  </header>

  <!-- Alt Başlık & Özet Bilgi -->
  <section class="max-w-[1440px] w-full mx-auto px-4 sm:px-6 pt-6 pb-4">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div class="flex items-center gap-3.5">
        <div class="w-11 h-11 rounded-xl bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-center text-emerald-400 shadow-lg shadow-emerald-950/30">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"/></svg>
        </div>
        <div>
          <h1 class="text-xl sm:text-2xl font-bold text-white tracking-tight">1 Gol Olma İhtimali</h1>
          <p class="text-xs text-slate-400 mt-0.5 flex items-center gap-2">
            <span class="inline-block w-2 h-2 rounded-full bg-emerald-400"></span>
            <span>Ham istatistikler gizlendi • Sadece model olasılık çıktıları gösteriliyor</span>
          </p>
        </div>
      </div>

      <!-- Kaynak Filtresi -->
      <div class="inline-flex p-1 rounded-xl bg-[#121826] border border-slate-800/90 self-start">
        <button onclick="setLeagueFilter('all')" id="btn-all" class="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 text-slate-950 transition">Tüm Canlılar</button>
        <button onclick="setLeagueFilter('top')" id="btn-top" class="px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-white transition">Majör Ligler</button>
      </div>
    </div>
  </section>

  <!-- Ana İçerik Grid -->
  <main class="max-w-[1440px] w-full mx-auto px-4 sm:px-6 pb-12 grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
    
    <!-- SOL PANEL: Maç Listesi (7 Kolon) -->
    <div class="lg:col-span-7 bg-[#111724] border border-slate-800/80 rounded-2xl p-4 sm:p-5 flex flex-col">
      
      <!-- Seviye Sekmeleri -->
      <div class="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800/80">
        <div class="flex flex-wrap items-center gap-1.5" id="tierTabs">
          <button data-tier="all" class="tier-btn active px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 text-white transition">
            Tümü <span id="count-all" class="ml-1 text-slate-400">0</span>
          </button>
          <button data-tier="high" class="tier-btn px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800/50 transition">
            Yüksek İhtimal <span id="count-high" class="ml-1 text-emerald-400">0</span>
          </button>
          <button data-tier="medium" class="tier-btn px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800/50 transition">
            Orta İhtimal <span id="count-medium" class="ml-1 text-amber-400">0</span>
          </button>
          <button data-tier="low" class="tier-btn px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800/50 transition">
            Düşük İhtimal <span id="count-low" class="ml-1 text-slate-500">0</span>
          </button>
        </div>

        <select id="sortSelect" class="bg-[#161e2e] border border-slate-800 text-xs text-slate-300 rounded-lg px-2.5 py-1.5 focus:outline-none">
          <option value="prob_desc">Sırala: En Yüksek İhtimal</option>
          <option value="min_desc">Sırala: Maç Dakikası</option>
        </select>
      </div>

      <!-- Tablo Başlıkları -->
      <div class="grid grid-cols-12 text-[11px] font-semibold uppercase tracking-wider text-slate-500 px-3 pt-4 pb-2">
        <div class="col-span-5">Karşılaşma</div>
        <div class="col-span-2 text-center">Skor</div>
        <div class="col-span-3">Takım Payı</div>
        <div class="col-span-2 text-right">1 Gol İhtimali</div>
      </div>

      <!-- Maç Satırları Container -->
      <div id="matchList" class="space-y-2.5 mt-1 overflow-y-auto max-h-[640px] pr-1">
        <!-- JS ile dinamik dolacak -->
      </div>
    </div>

    <!-- SAĞ PANEL: Seçili Maçın Derin Olasılık Analizi (5 Kolon) -->
    <div id="detailPanel" class="lg:col-span-5 bg-gradient-to-b from-[#131d2b] via-[#111724] to-[#0f1420] border border-slate-800/90 rounded-2xl p-5 sm:p-6 flex flex-col justify-between sticky top-20 h-fit">
      <!-- JS ile dinamik dolacak -->
    </div>

  </main>

  <script>
    // Örnek Canlı Veri Seti (Ham istatistik yok, sadece olasılık modeli çıktıları mevcut)
    let matches = [
      {
        id: 1,
        league: "LaLiga 2",
        isTop: false,
        minute: "68'",
        home: { name: "Reus FC Reddis", short: "RR", score: 1, goalProb: 18 },
        away: { name: "Real Sociedad B", short: "RS", score: 0, goalProb: 64 },
        totalGoalProb: 74, // En az 1 gol daha olma ihtimali (%)
        window10MinProb: 46, // Önümüzdeki 10 dk içinde gol olma ihtimali (%)
        trend: [32, 35, 38, 44, 51, 58, 63, 69, 71, 74], // Son 10 dakikalık olasılık eğrisi
        modelNote: "Deplasman ekibinin gol üretme olasılığı son 10 dakikada ivmelendi."
      },
      {
        id: 2,
        league: "Premier League",
        isTop: true,
        minute: "79'",
        home: { name: "Brighton", short: "BHA", score: 1, goalProb: 54 },
        away: { name: "Sunderland", short: "SUN", score: 1, goalProb: 49 },
        totalGoalProb: 83,
        window10MinProb: 61,
        trend: [48, 50, 55, 60, 64, 70, 74, 78, 81, 83],
        modelNote: "İki takımın da skor üretme olasılığı kritik eşik üzerinde."
      },
      {
        id: 3,
        league: "LaLiga",
        isTop: true,
        minute: "41'",
        home: { name: "Girona", short: "GIR", score: 0, goalProb: 26 },
        away: { name: "Alavés", short: "ALA", score: 1, goalProb: 29 },
        totalGoalProb: 48,
        window10MinProb: 22,
        trend: [52, 50, 49, 47, 45, 46, 48, 47, 49, 48],
        modelNote: "Mevcut oyun temposunda gol olasılığı dengeli seyrediyor."
      },
      {
        id: 4,
        league: "Segunda División",
        isTop: false,
        minute: "54'",
        home: { name: "Castellón", short: "CAS", score: 1, goalProb: 14 },
        away: { name: "Albacete", short: "ALB", score: 1, goalProb: 19 },
        totalGoalProb: 29,
        window10MinProb: 11,
        trend: [41, 39, 37, 35, 34, 32, 31, 30, 29, 29],
        modelNote: "Her iki taraf için de yakın vadeli gol ihtimali düşük."
      },
      {
        id: 5,
        league: "Süper Lig",
        isTop: true,
        minute: "82'",
        home: { name: "Beşiktaş", short: "BJK", score: 2, goalProb: 68 },
        away: { name: "Göztepe", short: "GÖZ", score: 1, goalProb: 31 },
        totalGoalProb: 86,
        window10MinProb: 67,
        trend: [55, 58, 62, 65, 69, 73, 77, 80, 84, 86],
        modelNote: "Maç sonu kırılma olasılığı maksimum seviyeye ulaştı."
      }
    ];

    let selectedMatchId = 2;
    let activeTier = 'all';
    let leagueFilter = 'all';
    let searchQuery = '';

    // Olasılık seviyesine göre renk ve etiket döndürür
    function getProbMeta(prob) {
      if (prob >= 70) {
        return {
          tier: 'high',
          label: 'Yüksek',
          color: '#10b981', // Emerald
          textClass: 'text-emerald-400',
          bgClass: 'bg-emerald-500/10 border-emerald-500/30'
        };
      } else if (prob >= 45) {
        return {
          tier: 'medium',
          label: 'Orta',
          color: '#f59e0b', // Amber
          textClass: 'text-amber-400',
          bgClass: 'bg-amber-500/10 border-amber-500/30'
        };
      } else {
        return {
          tier: 'low',
          label: 'Düşük',
          color: '#64748b', // Slate
          textClass: 'text-slate-400',
          bgClass: 'bg-slate-800/60 border-slate-700/50'
        };
      }
    }

    // Dairesel SVG Gösterge Oluşturucu
    function renderCircleGauge(prob, size = 48, strokeWidth = 4) {
      const meta = getProbMeta(prob);
      const radius = (size - strokeWidth) / 2;
      const circumference = 2 * Math.PI * radius;
      const offset = circumference - (prob / 100) * circumference;

      return `
        <div class="relative inline-flex items-center justify-center" style="width:${size}px;height:${size}px;">
          <svg class="w-full h-full" viewBox="0 0 ${size} ${size}">
            <circle cx="${size/2}" cy="${size/2}" r="${radius}" fill="none" stroke="#1e293b" stroke-width="${strokeWidth}" />
            <circle class="circle-progress" cx="${size/2}" cy="${size/2}" r="${radius}" fill="none"
              stroke="${meta.color}" stroke-width="${strokeWidth}" stroke-linecap="round"
              stroke-dasharray="${circumference}" stroke-dashoffset="${offset}" />
          </svg>
          <span class="absolute text-xs font-extrabold text-white">%${prob}</span>
        </div>
      `;
    }

    // Sol Liste Render
    function renderMatchList() {
      const container = document.getElementById('matchList');
      const sortBy = document.getElementById('sortSelect').value;

      // Sayaçları güncelle
      document.getElementById('count-all').textContent = matches.length;
      document.getElementById('count-high').textContent = matches.filter(m => m.totalGoalProb >= 70).length;
      document.getElementById('count-medium').textContent = matches.filter(m => m.totalGoalProb >= 45 && m.totalGoalProb < 70).length;
      document.getElementById('count-low').textContent = matches.filter(m => m.totalGoalProb < 45).length;

      let filtered = matches.filter(m => {
        const meta = getProbMeta(m.totalGoalProb);
        if (activeTier !== 'all' && meta.tier !== activeTier) return false;
        if (leagueFilter === 'top' && !m.isTop) return false;
        if (searchQuery) {
          const q = searchQuery.toLowerCase();
          const matchText = `${m.home.name} ${m.away.name} ${m.league}`.toLowerCase();
          if (!matchText.includes(q)) return false;
        }
        return true;
      });

      filtered.sort((a, b) => {
        if (sortBy === 'prob_desc') return b.totalGoalProb - a.totalGoalProb;
        return parseInt(b.minute) - parseInt(a.minute);
      });

      if (filtered.length === 0) {
        container.innerHTML = `<div class="text-center py-12 text-sm text-slate-500">Kriterlere uygun karşılaşma bulunamadı.</div>`;
        return;
      }

      container.innerHTML = filtered.map(m => {
        const meta = getProbMeta(m.totalGoalProb);
        const isSelected = m.id === selectedMatchId;

        return `
          <div onclick="selectMatch(${m.id})"
            class="cursor-pointer rounded-xl p-3.5 border transition-all duration-200 ${
              isSelected
                ? 'bg-[#172133] border-emerald-500/50 shadow-lg shadow-emerald-950/20'
                : 'bg-[#131a29]/70 border-slate-800/70 hover:bg-[#161f30] hover:border-slate-700'
            }">
            
            <!-- Üst Satır: Dakika & Lig -->
            <div class="flex items-center justify-between text-[11px] mb-2">
              <div class="flex items-center gap-2">
                <span class="font-bold text-rose-400 flex items-center gap-1">
                  <span class="w-1.5 h-1.5 rounded-full bg-rose-500 animate-ping"></span> ${m.minute}
                </span>
                <span class="text-slate-500 font-medium">${m.league}</span>
              </div>
              <span class="text-[11px] font-medium ${meta.textClass}">${meta.label} Olasılık</span>
            </div>

            <!-- Orta Grid -->
            <div class="grid grid-cols-12 items-center gap-2">
              <!-- Takımlar -->
              <div class="col-span-5 space-y-1.5">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-full bg-slate-800 text-[10px] font-bold flex items-center justify-center text-slate-300 border border-slate-700">${m.home.short}</span>
                  <span class="text-xs sm:text-sm font-semibold text-slate-100 truncate">${m.home.name}</span>
                </div>
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-full bg-slate-800 text-[10px] font-bold flex items-center justify-center text-slate-300 border border-slate-700">${m.away.short}</span>
                  <span class="text-xs sm:text-sm font-semibold text-slate-100 truncate">${m.away.name}</span>
                </div>
              </div>

              <!-- Skor -->
              <div class="col-span-2 flex flex-col items-center justify-center font-bold text-sm text-white space-y-1">
                <span>${m.home.score}</span>
                <span>${m.away.score}</span>
              </div>

              <!-- Takım Bazlı Gol İhtimali Barları -->
              <div class="col-span-3 space-y-2 pr-2">
                <div>
                  <div class="flex justify-between text-[10px] text-slate-400 mb-0.5">
                    <span>Ev</span>
                    <span class="font-semibold text-slate-200">%${m.home.goalProb}</span>
                  </div>
                  <div class="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div class="h-full bg-emerald-400 rounded-full transition-all duration-500" style="width:${m.home.goalProb}%"></div>
                  </div>
                </div>
                <div>
                  <div class="flex justify-between text-[10px] text-slate-400 mb-0.5">
                    <span>Dep</span>
                    <span class="font-semibold text-slate-200">%${m.away.goalProb}</span>
                  </div>
                  <div class="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div class="h-full bg-indigo-400 rounded-full transition-all duration-500" style="width:${m.away.goalProb}%"></div>
                  </div>
                </div>
              </div>

              <!-- Genel 1 Gol İhtimali Halkası -->
              <div class="col-span-2 flex flex-col items-end justify-center">
                ${renderCircleGauge(m.totalGoalProb, 46, 4)}
              </div>
            </div>

            <!-- Alt Model Özeti -->
            <div class="mt-2.5 pt-2 border-t border-slate-800/60 flex items-center justify-between text-[11px] text-slate-400">
              <span class="truncate">⚡ ${m.modelNote}</span>
              <span class="shrink-0 ml-2 text-slate-300 font-medium">10 dk: %${m.window10MinProb}</span>
            </div>
          </div>
        `;
      }).join('');
    }

    // Sağ Detay Paneli Render
    function renderDetailPanel() {
      const panel = document.getElementById('detailPanel');
      const m = matches.find(item => item.id === selectedMatchId) || matches[0];
      if (!m) return;

      const meta = getProbMeta(m.totalGoalProb);
      const homeMeta = getProbMeta(m.home.goalProb);
      const awayMeta = getProbMeta(m.away.goalProb);

      // Takımlar arası olasılık dağılım oranı
      const sumTeamProbs = m.home.goalProb + m.away.goalProb || 1;
      const homeShare = Math.round((m.home.goalProb / sumTeamProbs) * 100);
      const awayShare = 100 - homeShare;

      // Trend çubukları
      const maxTrend = Math.max(...m.trend, 100);
      const barsHtml = m.trend.map((val, idx) => {
        const isLast = idx === m.trend.length - 1;
        return `
          <div class="flex-1 flex flex-col items-center gap-1.5 group">
            <span class="text-[10px] font-semibold ${isLast ? 'text-emerald-400' : 'text-slate-500 opacity-0 group-hover:opacity-100'} transition">%${val}</span>
            <div class="w-full bg-slate-800/70 rounded-t-md h-24 flex items-end overflow-hidden p-0.5">
              <div class="w-full rounded-t transition-all duration-500 ${isLast ? 'bg-emerald-400' : 'bg-emerald-500/40 group-hover:bg-emerald-400/70'}"
                style="height: ${(val / maxTrend) * 100}%"></div>
            </div>
          </div>
        `;
      }).join('');

      panel.innerHTML = `
        <div>
          <!-- Üst Lig & Dakika -->
          <div class="text-center">
            <span class="text-[11px] font-semibold uppercase tracking-widest text-slate-400">${m.league}</span>
          </div>

          <!-- Skorboard -->
          <div class="grid grid-cols-3 items-center text-center my-5">
            <div class="flex flex-col items-center gap-2">
              <div class="w-12 h-12 rounded-2xl bg-slate-800/90 border border-slate-700 flex items-center justify-center text-sm font-extrabold text-white shadow-inner">
                ${m.home.short}
              </div>
              <span class="text-xs sm:text-sm font-bold text-slate-100 line-clamp-1">${m.home.name}</span>
            </div>

            <div class="flex flex-col items-center">
              <div class="text-3xl sm:text-4xl font-black text-white tracking-wider">
                ${m.home.score} : ${m.away.score}
              </div>
              <span class="mt-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                ${m.minute} Canlı
              </span>
            </div>

            <div class="flex flex-col items-center gap-2">
              <div class="w-12 h-12 rounded-2xl bg-slate-800/90 border border-slate-700 flex items-center justify-center text-sm font-extrabold text-white shadow-inner">
                ${m.away.short}
              </div>
              <span class="text-xs sm:text-sm font-bold text-slate-100 line-clamp-1">${m.away.name}</span>
            </div>
          </div>

          <!-- 3'lü Olasılık Göstergesi -->
          <div class="grid grid-cols-3 items-center bg-[#0d131f] border border-slate-800/90 rounded-2xl p-4 my-4">
            <!-- Ev Sahibi -->
            <div class="text-center border-r border-slate-800/80 pr-2">
              <span class="text-[11px] text-slate-400 block mb-1">Ev Gol İhtimali</span>
              <span class="text-2xl font-extrabold text-white">%${m.home.goalProb}</span>
              <span class="block text-[11px] font-medium ${homeMeta.textClass} mt-0.5">${homeMeta.label}</span>
            </div>

            <!-- Merkez: Maçta +1 Gol İhtimali -->
            <div class="flex flex-col items-center justify-center px-2">
              <span class="text-[11px] font-semibold text-slate-300 mb-1.5">+1 Gol İhtimali</span>
              ${renderCircleGauge(m.totalGoalProb, 68, 5)}
              <span class="text-[11px] font-bold ${meta.textClass} mt-1.5">${meta.label}</span>
            </div>

            <!-- Deplasman -->
            <div class="text-center border-l border-slate-800/80 pl-2">
              <span class="text-[11px] text-slate-400 block mb-1">Dep Gol İhtimali</span>
              <span class="text-2xl font-extrabold text-white">%${m.away.goalProb}</span>
              <span class="block text-[11px] font-medium ${awayMeta.textClass} mt-0.5">${awayMeta.label}</span>
            </div>
          </div>

          <!-- Model Çıktı Bandı -->
          <div class="rounded-xl px-3.5 py-2.5 border ${meta.bgClass} flex items-center gap-2.5 text-xs font-medium text-slate-200">
            <svg class="w-4 h-4 shrink-0 ${meta.textClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
            <span>${m.modelNote}</span>
          </div>

          <!-- Son 10 Dakikalık Olasılık Değişimi Grafiği -->
          <div class="mt-6">
            <div class="flex items-center justify-between text-xs mb-2">
              <span class="font-semibold text-slate-300">Olasılık İvmesi (Son 10 Dk)</span>
              <span class="text-emerald-400 font-semibold">10 Dk İçinde Gol: %${m.window10MinProb}</span>
            </div>
            <div class="bg-[#0d131f] border border-slate-800/80 rounded-xl p-3.5">
              <div class="flex items-end gap-1.5 h-28">
                ${barsHtml}
              </div>
              <div class="flex justify-between text-[10px] text-slate-500 mt-2 pt-2 border-t border-slate-800/60">
                <span>10 dk önce</span>
                <span>5 dk önce</span>
                <span class="text-slate-300 font-semibold">Şimdi</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Alt Olasılık Payı Barı -->
        <div class="mt-6 pt-4 border-t border-slate-800/80">
          <div class="flex justify-between text-xs font-bold mb-1.5">
            <span class="text-emerald-400">%${homeShare}</span>
            <span class="text-slate-400 font-medium">Beklenen Golün Takım Dağılımı</span>
            <span class="text-indigo-400">%${awayShare}</span>
          </div>
          <div class="w-full h-2 rounded-full bg-slate-800 overflow-hidden flex">
            <div class="bg-emerald-400 h-full transition-all duration-500" style="width: ${homeShare}%"></div>
            <div class="bg-indigo-400 h-full transition-all duration-500" style="width: ${awayShare}%"></div>
          </div>
        </div>
      `;
    }

    // Etkileşim Fonksiyonları
    function selectMatch(id) {
      selectedMatchId = id;
      renderMatchList();
      renderDetailPanel();
    }

    function setLeagueFilter(type) {
      leagueFilter = type;
      document.getElementById('btn-all').className = type === 'all'
        ? 'px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 text-slate-950 transition'
        : 'px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-white transition';
      document.getElementById('btn-top').className = type === 'top'
        ? 'px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-500 text-slate-950 transition'
        : 'px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-white transition';
      renderMatchList();
    }

    // Canlı Veri Akışı Simülasyonu (Kendi API'nizi buraya bağlayabilirsiniz)
    function simulateLiveTick() {
      matches = matches.map(m => {
        const delta = Math.floor(Math.random() * 9) - 3; // -3 ile +5 arası değişim
        const newTotal = Math.min(96, Math.max(8, m.totalGoalProb + delta));
        const newHome = Math.min(90, Math.max(5, m.home.goalProb + (Math.floor(Math.random() * 7) - 3)));
        const newAway = Math.min(90, Math.max(5, m.away.goalProb + (Math.floor(Math.random() * 7) - 3)));
        const newWin10 = Math.min(88, Math.max(5, Math.round(newTotal * 0.75)));
        const newTrend = [...m.trend.slice(1), newTotal];

        return {
          ...m,
          totalGoalProb: newTotal,
          window10MinProb: newWin10,
          home: { ...m.home, goalProb: newHome },
          away: { ...m.away, goalProb: newAway },
          trend: newTrend
        };
      });
      renderMatchList();
      renderDetailPanel();
    }

    // Event Listeners
    document.querySelectorAll('.tier-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tier-btn').forEach(b => {
          b.classList.remove('active', 'bg-slate-800', 'text-white');
          b.classList.add('text-slate-400');
        });
        btn.classList.add('active', 'bg-slate-800', 'text-white');
        btn.classList.remove('text-slate-400');
        activeTier = btn.dataset.tier;
        renderMatchList();
      });
    });

    document.getElementById('searchInput').addEventListener('input', (e) => {
      searchQuery = e.target.value;
      renderMatchList();
    });

    document.getElementById('sortSelect').addEventListener('change', renderMatchList);

    // İlk Yükleme
    renderMatchList();
    renderDetailPanel();
  </script>
</body>
</html>
