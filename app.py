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
        model
