<!DOCTYPE html>
<html lang="tr" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Canlı Gol Baskısı & Sinyal Paneli</title>
  <!-- Tailwind CSS -->
  <script src="https://cdn.tailwindcss.com"></script>
  <!-- Inter Font -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet" />

  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          fontFamily: {
            sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
          },
          colors: {
            slatebg: '#0b0f14',
            panel: '#111821',
            panelHover: '#16202c',
            borderDark: '#1f2c3a',
            neonGreen: '#00e676',
            neonAmber: '#ffc400',
            neonRed: '#ff3d00',
          }
        }
      }
    }
  </script>

  <style>
    body {
      background-color: #0b0f14;
      color: #e6edf3;
      -webkit-tap-highlight-color: transparent;
    }

    /* Özel kaydırma çubuğu */
    ::-webkit-scrollbar {
      width: 6px;
      height: 6px;
    }
    ::-webkit-scrollbar-track {
      background: #0b0f14;
    }
    ::-webkit-scrollbar-thumb {
      background: #243447;
      border-radius: 9999px;
    }

    /* Canlı nokta animasyonu */
    @keyframes pulseLive {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(0.88); }
    }
    .pulse-live {
      animation: pulseLive 1.5s infinite ease-in-out;
    }

    /* Sayıların hizalı görünmesi için */
    .tabular-nums {
      font-variant-numeric: tabular-nums;
    }

    /* Satır açılış animasyonu */
    @keyframes fadeSlideDown {
      from { opacity: 0; transform: translateY(-4px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .animate-expand {
      animation: fadeSlideDown 0.18s ease-out forwards;
    }
  </style>
</head>
<body class="min-h-screen flex flex-col font-sans antialiased selection:bg-[#00e676]/20 selection:text-[#00e676]">

  <!-- Bildirim / Toast Mesaj Alanı (alert() yerine kullanılır) -->
  <div id="toastContainer" class="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 flex flex-col gap-2 w-[92%] max-w-md pointer-events-none"></div>

  <!-- Üst Başlık ve Kontrol Çubuğu -->
  <header class="sticky top-0 z-30 bg-[#0b0f14]/95 backdrop-blur-md border-b border-[#1f2c3a]">
    <div class="max-w-7xl mx-auto px-3 sm:px-5 py-3">
      <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <!-- Sol: Logo, Başlık ve Canlı Rozeti -->
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-2.5">
            <div class="w-9 h-9 rounded-xl bg-gradient-to-br from-[#00e676]/20 to-[#00b248]/10 border border-[#00e676]/40 flex items-center justify-center shadow-lg shadow-[#00e676]/5 shrink-0">
              <svg class="w-5 h-5 text-[#00e676]" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <div>
              <div class="flex items-center gap-2">
                <h1 class="text-sm sm:text-base font-extrabold tracking-tight text-white">CANLI GOL BASKISI</h1>
                <span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#ff3d00]/15 text-[#ff3d00] border border-[#ff3d00]/40 uppercase tracking-wider">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#ff3d00] pulse-live"></span>
                  CANLI
                </span>
              </div>
              <p class="text-[11px] text-slate-400">Anlık Sinyal & Poisson Gol Olasılığı Analiz Paneli</p>
            </div>
          </div>

          <!-- Mobilde Sağ Üst: Maç Ekle -->
          <button onclick="openMatchModal()" class="lg:hidden inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#00e676] hover:bg-[#00c864] text-[#07130c] font-bold text-xs transition active:scale-95 shadow-lg shadow-[#00e676]/15 shrink-0">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Maç Ekle
          </button>
        </div>

        <!-- Sağ: Filtre, Sıralama ve Yenileme Kontrolleri -->
        <div class="flex flex-wrap items-center gap-2">
          <!-- Filtre Toggle -->
          <div class="inline-flex rounded-xl bg-[#111821] p-1 border border-[#1f2c3a]">
            <button id="filterAllBtn" onclick="setFilter('all')" class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold transition">
              Tümü (<span id="countAll">0</span>)
            </button>
            <button id="filterHighBtn" onclick="setFilter('high')" class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold transition">
              Yüksek Sinyal %75+ (<span id="countHigh">0</span>)
            </button>
          </div>

          <!-- Sıralama Seçici -->
          <select id="sortSelect" onchange="setSort(this.value)" class="bg-[#111821] text-slate-200 text-[11px] font-semibold px-3 py-2 rounded-xl border border-[#1f2c3a] focus:outline-none focus:border-[#00e676]/60 cursor-pointer">
            <option value="prob">Gol Olasılığına Göre</option>
            <option value="pressure">Baskı Skoruna Göre</option>
            <option value="remaining">Kalan Süreye Göre</option>
          </select>

          <!-- Otomatik Yenileme Toggle -->
          <button id="autoRefreshBtn" onclick="toggleAutoRefresh()" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-semibold border transition active:scale-95">
            <span id="autoRefreshDot" class="w-2 h-2 rounded-full"></span>
            <span id="autoRefreshLabel">Oto: Açık</span>
          </button>

          <!-- Manuel Yenile -->
          <button onclick="manualTick()" title="Canlı verileri simüle et / yenile" class="inline-flex items-center gap-1 px-2.5 py-2 rounded-xl bg-[#111821] hover:bg-[#1a2533] text-slate-200 text-[11px] font-semibold border border-[#1f2c3a] transition active:scale-95">
            <svg id="refreshIcon" class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span class="hidden sm:inline">Yenile</span>
          </button>

          <!-- Masaüstü: Maç Ekle -->
          <button onclick="openMatchModal()" class="hidden lg:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#00e676] hover:bg-[#00c864] text-[#07130c] font-bold text-xs transition active:scale-95 shadow-lg shadow-[#00e676]/15">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Maç Ekle / Düzenle
          </button>
        </div>
      </div>
    </div>
  </header>

  <!-- Ana İçerik Alanı -->
  <main class="flex-1 max-w-7xl w-full mx-auto px-3 sm:px-5 py-4 space-y-5">

    <!-- Özet Durum Şeridi -->
    <div class="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 rounded-xl bg-[#111821] border border-[#1f2c3a] text-[11px]">
      <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-slate-300">
        <span class="flex items-center gap-1.5">
          <span class="w-2 h-2 rounded-full bg-[#00e676]"></span>
          Yüksek Sinyal (%75+): <strong id="summaryHigh" class="text-white tabular-nums">0</strong>
        </span>
        <span class="flex items-center gap-1.5">
          <span class="w-2 h-2 rounded-full bg-[#ffc400]"></span>
          Yüksek Baskı (80+): <strong id="summaryPressure" class="text-white tabular-nums">0</strong>
        </span>
        <span class="flex items-center gap-1.5">
          Toplam Takip Edilen Maç: <strong id="summaryTotal" class="text-white tabular-nums">0</strong>
        </span>
      </div>
      <div class="text-slate-400 tabular-nums flex items-center gap-2">
        <span>Son güncelleme: <strong id="lastUpdatedTime" class="text-slate-200">--:--:--</strong></span>
      </div>
    </div>

    <!-- BÖLÜM 1: En Yüksek Gol Olasılıklı İlk 4 Maç -->
    <section aria-labelledby="top4-heading" class="space-y-2.5">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="w-1.5 h-5 rounded-full bg-[#00e676]"></span>
          <h2 id="top4-heading" class="text-xs sm:text-sm font-extrabold uppercase tracking-wider text-white">
            En Yüksek Gol Olasılıklı İlk 4 Maç
          </h2>
        </div>
        <span class="text-[11px] text-slate-400 hidden sm:inline">Satıra dokunarak formül detayını ve hızlı düzenlemeyi açabilirsiniz</span>
      </div>

      <!-- Tek Satırlı İlk 4 Liste -->
      <div id="top4Container" class="flex flex-col gap-2">
        <!-- JS ile doldurulacak -->
      </div>
    </section>

    <!-- BÖLÜM 2: Diğer Takip Edilen Maçlar / Tam Liste -->
    <section aria-labelledby="watchlist-heading" class="space-y-2.5 pt-2">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="w-1.5 h-5 rounded-full bg-[#ffc400]"></span>
          <h2 id="watchlist-heading" class="text-xs sm:text-sm font-extrabold uppercase tracking-wider text-white">
            Detaylı Takip Listesi
          </h2>
        </div>
        <span id="watchlistSubtitle" class="text-[11px] text-slate-400">Canlı istatistik sırası</span>
      </div>

      <!-- Tek Satırlı Tam Liste -->
      <div id="watchlistContainer" class="flex flex-col gap-2">
        <!-- JS ile doldurulacak -->
      </div>
    </section>

    <!-- Bilgilendirme / Sorumluluk Notu -->
    <footer class="mt-6 rounded-xl bg-[#111821]/70 border border-[#1f2c3a] p-3.5 text-[11px] text-slate-400 leading-relaxed">
      <div class="flex items-start gap-2.5">
        <svg class="w-4 h-4 text-[#ffc400] shrink-0 mt-0.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p>
          <strong class="text-slate-200">Önemli Bilgi:</strong> Başlangıçta yüklü olan maçlar <strong class="text-slate-300">düzenlenebilir canlı demo verileridir</strong>.
          Sofascore veya Maçkolik üzerinden takip ettiğiniz gerçek maçların anlık istatistiklerini üstteki
          <strong class="text-[#00e676]">"Maç Ekle / Düzenle"</strong> butonundan ya da herhangi bir maç satırına tıklayarak açılan
          <strong class="text-slate-200">+1 Şut / +1 İsabetli / +1 Korner / +1 Gol / +5 dk</strong> hızlı butonlarıyla girip gerçek zamanlı gol baskısı ve olasılık hesabı alabilirsiniz.
          Bu panel yalnızca istatistiksel analiz amaçlıdır.
        </p>
      </div>
    </footer>

  </main>

  <!-- Maç Ekle / Düzenle Modalı -->
  <div id="matchModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-black/75 backdrop-blur-sm p-3">
    <div class="bg-[#111821] border border-[#243447] rounded-2xl w-full max-w-2xl max-h-[92vh] overflow-y-auto shadow-2xl">
      <!-- Modal Üst -->
      <div class="sticky top-0 bg-[#111821] border-b border-[#1f2c3a] px-4 py-3 flex items-center justify-between z-10">
        <div>
          <h3 id="modalTitle" class="text-sm sm:text-base font-bold text-white">Yeni Maç Ekle</h3>
          <p class="text-[11px] text-slate-400">Canlı verileri girin, baskı ve gol olasılığı otomatik hesaplansın.</p>
        </div>
        <button onclick="closeMatchModal()" class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#1f2c3a] transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <!-- Modal Form -->
      <form id="matchForm" onsubmit="saveMatchFromForm(event)" class="p-4 space-y-4 text-xs">
        <input type="hidden" id="editMatchId" />

        <!-- Lig & Dakika -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="sm:col-span-2">
            <label class="block text-slate-400 font-semibold mb-1">Lig Adı</label>
            <input id="fLeague" type="text" required placeholder="Örn: Romanya Liga 2" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white focus:outline-none focus:border-[#00e676]" />
          </div>
          <div>
            <label class="block text-slate-400 font-semibold mb-1">Dakika (1-95)</label>
            <input id="fMinute" type="number" min="1" max="120" required value="34" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
          </div>
        </div>

        <!-- Takımlar ve Skor -->
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div class="col-span-2 sm:col-span-1">
            <label class="block text-slate-400 font-semibold mb-1">Ev Sahibi</label>
            <input id="fHomeTeam" type="text" required placeholder="Ev Takımı" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white focus:outline-none focus:border-[#00e676]" />
          </div>
          <div>
            <label class="block text-slate-400 font-semibold mb-1">Ev Skor</label>
            <input id="fHomeScore" type="number" min="0" required value="0" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
          </div>
          <div>
            <label class="block text-slate-400 font-semibold mb-1">Dep Skor</label>
            <input id="fAwayScore" type="number" min="0" required value="0" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
          </div>
          <div class="col-span-2 sm:col-span-1">
            <label class="block text-slate-400 font-semibold mb-1">Deplasman</label>
            <input id="fAwayTeam" type="text" required placeholder="Dep Takımı" class="w-full px-3 py-2 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] text-white focus:outline-none focus:border-[#00e676]" />
          </div>
        </div>

        <!-- Ev / Deplasman İstatistikleri -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
          <!-- Ev Sahibi -->
          <div class="p-3 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] space-y-2.5">
            <div class="text-[11px] font-bold text-[#00e676] uppercase tracking-wider">Ev Sahibi İstatistikleri</div>
            <div class="grid grid-cols-2 gap-2.5">
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Toplam Şut</label>
                <input id="fHomeShots" type="number" min="0" value="6" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">İsabetli Şut</label>
                <input id="fHomeSOT" type="number" min="0" value="2" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Korner</label>
                <input id="fHomeCorners" type="number" min="0" value="3" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Tehlikeli Atak</label>
                <input id="fHomeDA" type="number" min="0" value="28" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div class="col-span-2">
                <label class="block text-[10px] text-slate-400 mb-1">Beklenen Gol (xG)</label>
                <input id="fHomeXG" type="number" min="0" step="0.01" value="0.95" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
            </div>
          </div>

          <!-- Deplasman -->
          <div class="p-3 rounded-xl bg-[#0b0f14] border border-[#1f2c3a] space-y-2.5">
            <div class="text-[11px] font-bold text-[#ffc400] uppercase tracking-wider">Deplasman İstatistikleri</div>
            <div class="grid grid-cols-2 gap-2.5">
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Toplam Şut</label>
                <input id="fAwayShots" type="number" min="0" value="9" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">İsabetli Şut</label>
                <input id="fAwaySOT" type="number" min="0" value="4" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Korner</label>
                <input id="fAwayCorners" type="number" min="0" value="5" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div>
                <label class="block text-[10px] text-slate-400 mb-1">Tehlikeli Atak</label>
                <input id="fAwayDA" type="number" min="0" value="36" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
              <div class="col-span-2">
                <label class="block text-[10px] text-slate-400 mb-1">Beklenen Gol (xG)</label>
                <input id="fAwayXG" type="number" min="0" step="0.01" value="1.42" class="w-full px-2.5 py-1.5 rounded-lg bg-[#111821] border border-[#1f2c3a] text-white tabular-nums focus:outline-none focus:border-[#00e676]" />
              </div>
            </div>
          </div>
        </div>

        <!-- Modal Butonlar -->
        <div class="flex items-center justify-end gap-2 pt-2 border-t border-[#1f2c3a]">
          <button type="button" onclick="closeMatchModal()" class="px-4 py-2 rounded-xl bg-[#1f2c3a] hover:bg-[#2a3b4e] text-slate-200 font-semibold transition">
            Vazgeç
          </button>
          <button type="submit" class="px-5 py-2 rounded-xl bg-[#00e676] hover:bg-[#00c864] text-[#07130c] font-bold transition shadow-lg shadow-[#00e676]/15">
            Kaydet ve Hesapla
          </button>
        </div>
      </form>
    </div>
  </div>

  <!-- Uygulama JavaScript Mantığı -->
  <script>
    // =========================================================
    // 1. BAŞLANGIÇ VERİLERİ (Düzenlenebilir Canlı Demo Maçlar)
    // =========================================================
    const INITIAL_MATCHES = [
      {
        id: 'm1',
        league: 'Romanya Liga 2',
        homeTeam: 'CS Concordia Chiajna',
        awayTeam: 'CSA Steaua',
        homeScore: 1,
        awayScore: 0,
        minute: 34,
        homeShots: 7,
        awayShots: 11,
        homeSOT: 3,
        awaySOT: 5,
        homeCorners: 4,
        awayCorners: 6,
        homeDA: 24,
        awayDA: 41,
        homeXG: 1.05,
        awayXG: 1.64,
        lastSignalPulse: true
      },
      {
        id: 'm2',
        league: 'Trendyol Süper Lig',
        homeTeam: 'Trabzonspor',
        awayTeam: 'Başakşehir',
        homeScore: 1,
        awayScore: 1,
        minute: 62,
        homeShots: 13,
        awayShots: 8,
        homeSOT: 6,
        awaySOT: 3,
        homeCorners: 7,
        awayCorners: 3,
        homeDA: 54,
        awayDA: 31,
        homeXG: 1.88,
        awayXG: 0.94,
        lastSignalPulse: true
      },
      {
        id: 'm3',
        league: 'İngiltere Championship',
        homeTeam: 'Leeds United',
        awayTeam: 'Coventry City',
        homeScore: 0,
        awayScore: 1,
        minute: 58,
        homeShots: 14,
        awayShots: 5,
        homeSOT: 5,
        awaySOT: 2,
        homeCorners: 8,
        awayCorners: 2,
        homeDA: 60,
        awayDA: 22,
        homeXG: 1.72,
        awayXG: 0.61,
        lastSignalPulse: true
      },
      {
        id: 'm4',
        league: 'Hollanda Eredivisie',
        homeTeam: 'AZ Alkmaar',
        awayTeam: 'Twente',
        homeScore: 2,
        awayScore: 1,
        minute: 41,
        homeShots: 9,
        awayShots: 7,
        homeSOT: 4,
        awaySOT: 4,
        homeCorners: 3,
        awayCorners: 4,
        homeDA: 34,
        awayDA: 33,
        homeXG: 1.38,
        awayXG: 1.19,
        lastSignalPulse: false
      },
      {
        id: 'm5',
        league: 'Almanya Bundesliga 2',
        homeTeam: 'Hamburg',
        awayTeam: 'St. Pauli',
        homeScore: 0,
        awayScore: 0,
        minute: 71,
        homeShots: 8,
        awayShots: 6,
        homeSOT: 2,
        awaySOT: 2,
        homeCorners: 5,
        awayCorners: 4,
        homeDA: 39,
        awayDA: 31,
        homeXG: 0.89,
        awayXG: 0.72,
        lastSignalPulse: false
      },
      {
        id: 'm6',
        league: 'İtalya Serie B',
        homeTeam: 'Palermo',
        awayTeam: 'Brescia',
        homeScore: 1,
        awayScore: 0,
        minute: 78,
        homeShots: 6,
        awayShots: 5,
        homeSOT: 2,
        awaySOT: 1,
        homeCorners: 3,
        awayCorners: 2,
        homeDA: 27,
        awayDA: 24,
        homeXG: 0.76,
        awayXG: 0.48,
        lastSignalPulse: false
      }
    ];

    // Uygulama Durumu
    let matches = JSON.parse(JSON.stringify(INITIAL_MATCHES));
    let filterMode = 'all'; // 'all' | 'high'
    let sortMode = 'prob';  // 'prob' | 'pressure' | 'remaining'
    let expandedMatchId = null;
    let autoRefresh = true;
    let autoRefreshTimer = null;

    // =========================================================
    // 2. ŞEFFAF HESAPLAMA MOTORU (Baskı & Poisson Gol Modeli)
    // =========================================================
    function analyzeMatch(m) {
      const minute = Math.max(1, Math.min(120, Number(m.minute) || 1));
      const remainingMin = Math.max(1, (90 + 3) - minute);

      const totalShots = (Number(m.homeShots) || 0) + (Number(m.awayShots) || 0);
      const totalSOT = (Number(m.homeSOT) || 0) + (Number(m.awaySOT) || 0);
      const totalCorners = (Number(m.homeCorners) || 0) + (Number(m.awayCorners) || 0);
      const totalDA = (Number(m.homeDA) || 0) + (Number(m.awayDA) || 0);
      const totalXG = (Number(m.homeXG) || 0) + (Number(m.awayXG) || 0);

      // Dakika başı hız (momentum) faktörleri
      const sotPerMin = totalSOT / minute;
      const shotsPerMin = totalShots / minute;
      const cornersPerMin = totalCorners / minute;
      const daPerMin = totalDA / minute;
      const xgPerMin = totalXG / minute;

      // Alt bileşen puanları (0 - 100 aralığına normalize edilir)
      const shotScore = Math.min(100, (sotPerMin * 360) + (shotsPerMin * 95));
      const xgScore = Math.min(100, xgPerMin * 1450);
      const daScore = Math.min(100, daPerMin * 52);
      const cornerScore = Math.min(100, cornersPerMin * 300);

      // Ağırlıklı Gol Baskısı Skoru (0–100)
      const rawPressure = (xgScore * 0.36) + (shotScore * 0.30) + (daScore * 0.22) + (cornerScore * 0.12);
      const pressure = Math.round(Math.max(10, Math.min(100, rawPressure)));

      // Baskı seviyesi etiketi ve rengi
      let pressureLabel = 'Düşük';
      let pressureColor = 'text-slate-400';
      let barColor = 'bg-slate-500';
      if (pressure >= 85) {
        pressureLabel = 'Çok Yüksek';
        pressureColor = 'text-[#00e676]';
        barColor = 'bg-[#00e676]';
      } else if (pressure >= 68) {
        pressureLabel = 'Yüksek';
        pressureColor = 'text-[#ffc400]';
        barColor = 'bg-[#ffc400]';
      } else if (pressure >= 48) {
        pressureLabel = 'Orta';
        pressureColor = 'text-amber-300';
        barColor = 'bg-amber-400';
      }

      // Poisson tabanlı en az 1 gol olasılığı
      // Beklenen kalan gol (lambda) = mevcut xG temposu + baskı katsayısı * kalan süre
      const baseLambdaRate = Math.max(0.015, (xgPerMin * 0.7) + (pressure / 100) * 0.032);
      const expectedRemainingGoals = baseLambdaRate * remainingMin;
      const probRaw = (1 - Math.exp(-expectedRemainingGoals)) * 100;
      const nextGoalProb = Math.round(Math.max(12, Math.min(96, probRaw)));

      // Sıradaki gol tahmini (baskı ağırlığı hangi takımda daha yüksekse)
      const homePower = (m.homeXG * 3.0) + (m.homeSOT * 1.4) + (m.homeShots * 0.45) + (m.homeCorners * 0.5) + (m.homeDA * 0.06);
      const awayPower = (m.awayXG * 3.0) + (m.awaySOT * 1.4) + (m.awayShots * 0.45) + (m.awayCorners * 0.5) + (m.awayDA * 0.06);
      const predictedTeam = homePower >= awayPower ? m.homeTeam : m.awayTeam;
      const totalPower = Math.max(0.1, homePower + awayPower);
      const teamShare = Math.round(((Math.max(homePower, awayPower)) / totalPower) * 100);

      // Sinyal durumu
      let signalText = '';
      let signalClass = '';
      if (nextGoalProb >= 85 && pressure >= 75) {
        signalText = 'GÜÇLÜ SİNYAL';
        signalClass = 'bg-[#00e676]/15 text-[#00e676] border-[#00e676]/50';
      } else if (nextGoalProb >= 75) {
        signalText = '1 SİNYAL';
        signalClass = 'bg-[#ffc400]/15 text-[#ffc400] border-[#ffc400]/50';
      }

      return {
        ...m,
        remainingMin,
        totalShots,
        totalSOT,
        totalCorners,
        totalDA,
        totalXG,
        expectedRemainingGoals,
        pressure,
        pressureLabel,
        pressureColor,
        barColor,
        nextGoalProb,
        predictedTeam,
        teamShare,
        signalText,
        signalClass,
        breakdown: {
          shotScore: Math.round(shotScore),
          xgScore: Math.round(xgScore),
          daScore: Math.round(daScore),
          cornerScore: Math.round(cornerScore),
          timeFactor: Math.round(Math.min(100, (remainingMin / 90) * 100))
        }
      };
    }

    // =========================================================
    // 3. ARAYÜZ ÇİZİMİ (Tek Satırlı Maç Listesi)
    // =========================================================
    function renderApp() {
      const analyzed = matches.map(analyzeMatch);

      // Özet sayıları
      const highCount = analyzed.filter(m => m.nextGoalProb >= 75).length;
      const highPressureCount = analyzed.filter(m => m.pressure >= 80).length;

      document.getElementById('countAll').textContent = analyzed.length;
      document.getElementById('countHigh').textContent = highCount;
      document.getElementById('summaryHigh').textContent = highCount;
      document.getElementById('summaryPressure').textContent = highPressureCount;
      document.getElementById('summaryTotal').textContent = analyzed.length;

      // Filtre buton stilleri
      const filterAllBtn = document.getElementById('filterAllBtn');
      const filterHighBtn = document.getElementById('filterHighBtn');
      if (filterMode === 'all') {
        filterAllBtn.className = 'px-2.5 py-1.5 rounded-lg text-[11px] font-bold bg-[#1f2c3a] text-white transition';
        filterHighBtn.className = 'px-2.5 py-1.5 rounded-lg text-[11px] font-semibold text-slate-400 hover:text-white transition';
      } else {
        filterHighBtn.className = 'px-2.5 py-1.5 rounded-lg text-[11px] font-bold bg-[#00e676]/20 text-[#00e676] transition';
        filterAllBtn.className = 'px-2.5 py-1.5 rounded-lg text-[11px] font-semibold text-slate-400 hover:text-white transition';
      }

      // Oto-yenileme buton stili
      const autoBtn = document.getElementById('autoRefreshBtn');
      const autoDot = document.getElementById('autoRefreshDot');
      const autoLbl = document.getElementById('autoRefreshLabel');
      if (autoRefresh) {
        autoBtn.className = 'inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-semibold border bg-[#00e676]/10 border-[#00e676]/40 text-[#00e676] transition active:scale-95';
        autoDot.className = 'w-2 h-2 rounded-full bg-[#00e676] pulse-live';
        autoLbl.textContent = 'Oto: Açık';
      } else {
        autoBtn.className = 'inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl text-[11px] font-semibold border bg-[#111821] border-[#1f2c3a] text-slate-400 transition active:scale-95';
        autoDot.className = 'w-2 h-2 rounded-full bg-slate-500';
        autoLbl.textContent = 'Oto: Kapalı';
      }

      // Filtreleme
      let filtered = filterMode === 'high' ? analyzed.filter(m => m.nextGoalProb >= 75) : analyzed;

      // Sıralama
      filtered.sort((a, b) => {
        if (sortMode === 'pressure') return b.pressure - a.pressure || b.nextGoalProb - a.nextGoalProb;
        if (sortMode === 'remaining') return b.remainingMin - a.remainingMin || b.nextGoalProb - a.nextGoalProb;
        return b.nextGoalProb - a.nextGoalProb || b.pressure - a.pressure;
      });

      // İlk 4 ve Diğerleri
      const top4 = filtered.slice(0, 4);
      const rest = filtered.slice(4);

      const top4El = document.getElementById('top4Container');
      const watchEl = document.getElementById('watchlistContainer');

      if (top4.length === 0) {
        top4El.innerHTML = `<div class="p-6 text-center rounded-xl bg-[#111821] border border-[#1f2c3a] text-slate-400 text-xs">Bu filtreye uygun yüksek sinyalli maç bulunamadı.</div>`;
      } else {
        top4El.innerHTML = top4.map((m, idx) => renderMatchRow(m, idx + 1, true)).join('');
      }

      if (rest.length === 0) {
        watchEl.innerHTML = `<div class="p-4 text-center rounded-xl bg-[#111821]/60 border border-[#1f2c3a]/70 text-slate-400 text-xs">Tüm maçlar yukarıdaki ilk 4 listede gösteriliyor. Yeni maç ekleyerek listeyi genişletebilirsiniz.</div>`;
        document.getElementById('watchlistSubtitle').textContent = '0 ek maç';
      } else {
        watchEl.innerHTML = rest.map((m, idx) => renderMatchRow(m, idx + 5, false)).join('');
        document.getElementById('watchlistSubtitle').textContent = `${rest.length} ek maç`;
      }

      updateTimestamp();
    }

    // Tek Satırlı Maç Kartı + Açılır Detay Paneli
    function renderMatchRow(m, rank, isTop4) {
      const isExpanded = expandedMatchId === m.id;
      const borderClass = isTop4 && m.nextGoalProb >= 85
        ? 'border-[#00e676]/40 hover:border-[#00e676]/70'
        : isTop4
          ? 'border-[#27384b] hover:border-[#ffc400]/50'
          : 'border-[#1f2c3a] hover:border-[#2e4157]';

      const probTextClass = m.nextGoalProb >= 80 ? 'text-[#00e676]' : m.nextGoalProb >= 65 ? 'text-[#ffc400]' : 'text-slate-200';

      return `
        <div class="rounded-xl bg-[#111821] border ${borderClass} overflow-hidden transition-colors">
          <!-- Tek Satır Ana Görünüm -->
          <div onclick="toggleExpand('${m.id}')" class="cursor-pointer hover:bg-[#16202c] px-3 py-2.5 sm:px-4 sm:py-3 flex flex-col lg:flex-row lg:items-center gap-2.5 lg:gap-4 transition">

            <!-- 1. Sıra + Lig + Dakika -->
            <div class="flex items-center gap-2.5 lg:w-44 shrink-0">
              <span class="w-6 h-6 rounded-lg ${isTop4 ? 'bg-[#00e676]/15 text-[#00e676] border border-[#00e676]/40' : 'bg-[#1f2c3a] text-slate-300'} text-[11px] font-black flex items-center justify-center tabular-nums shrink-0">
                #${rank}
              </span>
              <div class="min-w-0">
                <div class="text-[11px] font-semibold text-slate-300 truncate">${escapeHtml(m.league)}</div>
                <div class="flex items-center gap-1.5 text-[10px] text-slate-400 tabular-nums">
                  <span class="font-bold text-[#ff3d00]">${m.minute}'</span>
                  <span>•</span>
                  <span>kalan ≈ ${m.remainingMin} dk</span>
                </div>
              </div>
            </div>

            <!-- 2. Takımlar ve Skor -->
            <div class="flex items-center justify-between lg:justify-start gap-2 lg:flex-1 min-w-0">
              <div class="flex items-center gap-2 min-w-0 flex-1">
                <span class="text-xs sm:text-[13px] font-bold text-white truncate">${escapeHtml(m.homeTeam)}</span>
                <span class="px-2 py-0.5 rounded-md bg-[#0b0f14] border border-[#243447] text-xs sm:text-[13px] font-black text-[#ffc400] tabular-nums shrink-0">
                  ${m.homeScore} - ${m.awayScore}
                </span>
                <span class="text-xs sm:text-[13px] font-bold text-white truncate">${escapeHtml(m.awayTeam)}</span>
              </div>

              <!-- Mobilde Sinyal Rozeti -->
              ${m.signalText ? `
                <span class="lg:hidden px-2 py-0.5 rounded-full text-[9px] font-extrabold border ${m.signalClass} shrink-0">
                  ${m.signalText}
                </span>
              ` : ''}
            </div>

            <!-- 3. Canlı İstatistik Hapları -->
            <div class="flex flex-wrap items-center gap-1.5 lg:w-64 shrink-0 text-[10px] tabular-nums">
              <span class="px-2 py-1 rounded-lg bg-[#0b0f14] border border-[#1f2c3a] text-slate-300" title="Toplam xG (Beklenen Gol)">
                xG <strong class="text-white">${m.totalXG.toFixed(2)}</strong>
              </span>
              <span class="px-2 py-1 rounded-lg bg-[#0b0f14] border border-[#1f2c3a] text-slate-300" title="İsabetli / Toplam Şut">
                İsab. <strong class="text-white">${m.totalSOT}</strong>/${m.totalShots}
              </span>
              <span class="px-2 py-1 rounded-lg bg-[#0b0f14] border border-[#1f2c3a] text-slate-300" title="Toplam Korner">
                Kor. <strong class="text-white">${m.totalCorners}</strong>
              </span>
              <span class="px-2 py-1 rounded-lg bg-[#0b0f14] border border-[#1f2c3a] text-slate-300" title="Tehlikeli Atak">
                T.Atak <strong class="text-white">${m.totalDA}</strong>
              </span>
            </div>

            <!-- 4. Gol Baskısı Barı -->
            <div class="lg:w-40 shrink-0">
              <div class="flex items-center justify-between text-[10px] mb-1 tabular-nums">
                <span class="font-semibold text-slate-400">Gol Baskısı</span>
                <span class="font-bold ${m.pressureColor}">${m.pressure}/100 <span class="font-medium opacity-80">(${m.pressureLabel})</span></span>
              </div>
              <div class="w-full h-2 rounded-full bg-[#0b0f14] overflow-hidden border border-[#1f2c3a]">
                <div class="h-full rounded-full ${m.barColor} transition-all duration-500" style="width: ${m.pressure}%"></div>
              </div>
            </div>

            <!-- 5. Sonraki Gol Olasılığı & Takım Tahmini -->
            <div class="flex items-center justify-between lg:justify-end gap-3 lg:w-56 shrink-0 pt-1 lg:pt-0 border-t lg:border-t-0 border-[#1f2c3a]/70">
              <div class="min-w-0 lg:text-right">
                <div class="text-[10px] text-slate-400">Sıradaki Gol Tahmini</div>
                <div class="text-[11px] font-bold text-[#00e676] truncate">⚡ ${escapeHtml(m.predictedTeam)}</div>
              </div>

              <div class="flex items-center gap-2 shrink-0">
                <div class="px-2.5 py-1 rounded-xl bg-[#0b0f14] border border-[#243447] text-center min-w-[60px]">
                  <div class="text-[9px] text-slate-400 uppercase font-semibold leading-tight">Olasılık</div>
                  <div class="text-sm sm:text-base font-black ${probTextClass} tabular-nums leading-tight">%${m.nextGoalProb}</div>
                </div>

                ${m.signalText ? `
                  <span class="hidden lg:inline-flex px-2 py-1 rounded-lg text-[9px] font-extrabold border ${m.signalClass} whitespace-nowrap">
                    ${m.signalText}
                  </span>
                ` : `
                  <span class="hidden lg:inline-flex w-[62px]"></span>
                `}

                <svg class="w-4 h-4 text-slate-400 transition-transform duration-200 ${isExpanded ? 'rotate-180 text-[#00e676]' : ''}" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
                </svg>
              </div>
            </div>
          </div>

          <!-- Açılır Detay Paneli: Formül Kırılımı + Hızlı Canlı İstatistik Düzenleme -->
          ${isExpanded ? `
            <div class="animate-expand bg-[#0d131b] border-t border-[#1f2c3a] px-3 py-3 sm:px-4 sm:py-3.5 space-y-3">
              <div class="grid grid-cols-1 lg:grid-cols-2 gap-3">
                <!-- Matematiksel Formül Kırılımı -->
                <div class="p-3 rounded-xl bg-[#111821] border border-[#1f2c3a] space-y-2">
                  <div class="flex items-center justify-between">
                    <h4 class="text-[11px] font-bold text-white uppercase tracking-wider">Hesaplama Kırılımı</h4>
                    <span class="text-[10px] text-slate-400 tabular-nums">Beklenen kalan gol: <strong class="text-[#00e676]">${m.expectedRemainingGoals.toFixed(2)}</strong></span>
                  </div>
                  <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] tabular-nums">
                    <div class="p-2 rounded-lg bg-[#0b0f14] border border-[#1f2c3a]">
                      <div class="text-slate-400">xG İvmesi (%36)</div>
                      <div class="text-xs font-bold text-white mt-0.5">${m.breakdown.xgScore}/100</div>
                    </div>
                    <div class="p-2 rounded-lg bg-[#0b0f14] border border-[#1f2c3a]">
                      <div class="text-slate-400">Şut Yoğunluğu (%30)</div>
                      <div class="text-xs font-bold text-white mt-0.5">${m.breakdown.shotScore}/100</div>
                    </div>
                    <div class="p-2 rounded-lg bg-[#0b0f14] border border-[#1f2c3a]">
                      <div class="text-slate-400">Atak Baskısı (%22)</div>
                      <div class="text-xs font-bold text-white mt-0.5">${m.breakdown.daScore}/100</div>
                    </div>
                    <div class="p-2 rounded-lg bg-[#0b0f14] border border-[#1f2c3a]">
                      <div class="text-slate-400">Korner Baskısı (%12)</div>
                      <div class="text-xs font-bold text-white mt-0.5">${m.breakdown.cornerScore}/100</div>
                    </div>
                  </div>
                </div>

                <!-- Hızlı Canlı Güncelleme Kontrolleri -->
                <div class="p-3 rounded-xl bg-[#111821] border border-[#1f2c3a] space-y-2.5">
                  <div class="flex items-center justify-between">
                    <h4 class="text-[11px] font-bold text-white uppercase tracking-wider">Hızlı Canlı Güncelleme</h4>
                    <div class="flex items-center gap-1.5">
                      <button onclick="event.stopPropagation(); openMatchModal('${m.id}')" class="px-2 py-1 rounded-lg bg-[#1f2c3a] hover:bg-[#2a3b4e] text-slate-200 text-[10px] font-semibold transition">
                        Detaylı Düzenle
                      </button>
                      <button onclick="event.stopPropagation(); deleteMatch('${m.id}')" class="px-2 py-1 rounded-lg bg-[#ff3d00]/15 hover:bg-[#ff3d00]/25 text-[#ff3d00] text-[10px] font-semibold transition">
                        Sil
                      </button>
                    </div>
                  </div>

                  <div class="flex flex-wrap items-center gap-1.5">
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'shot')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-white transition active:scale-95">
                      +1 Şut
                    </button>
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'sot')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-[#00e676] transition active:scale-95">
                      +1 İsabetli
                    </button>
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'corner')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-[#ffc400] transition active:scale-95">
                      +1 Korner
                    </button>
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'goalHome')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-slate-200 transition active:scale-95">
                      +1 Gol (Ev)
                    </button>
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'goalAway')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-slate-200 transition active:scale-95">
                      +1 Gol (Dep)
                    </button>
                    <button onclick="event.stopPropagation(); quickStat('${m.id}', 'min5')" class="px-2.5 py-1.5 rounded-lg bg-[#0b0f14] hover:bg-[#1f2c3a] border border-[#243447] text-[11px] font-semibold text-slate-300 transition active:scale-95">
                      +5 dk
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ` : ''}
        </div>
      `;
    }

    // =========================================================
    // 4. ETKİLEŞİM VE CANLI GÜNCELLEME SİMÜLASYONU
    // =========================================================
    function toggleExpand(id) {
      expandedMatchId = expandedMatchId === id ? null : id;
      renderApp();
    }

    function setFilter(mode) {
      filterMode = mode;
      renderApp();
    }

    function setSort(mode) {
      sortMode = mode;
      renderApp();
    }

    function quickStat(id, action) {
      const m = matches.find(x => x.id === id);
      if (!m) return;

      switch (action) {
        case 'shot':
          m.homeShots += 1;
          m.homeXG = Number((m.homeXG + 0.06).toFixed(2));
          showToast(`${m.homeTeam} maçına +1 şut eklendi.`);
          break;
        case 'sot':
          m.awaySOT += 1;
          m.awayShots += 1;
          m.awayXG = Number((m.awayXG + 0.14).toFixed(2));
          showToast(`${m.awayTeam} maçına +1 isabetli şut eklendi.`);
          break;
        case 'corner':
          m.awayCorners += 1;
          m.awayDA += 2;
          showToast(`+1 korner eklendi, baskı güncellendi.`);
          break;
        case 'goalHome':
          m.homeScore += 1;
          showToast(`GOL! ${m.homeTeam} skoru ${m.homeScore}-${m.awayScore} oldu.`);
          break;
        case 'goalAway':
          m.awayScore += 1;
          showToast(`GOL! ${m.awayTeam} skoru ${m.homeScore}-${m.awayScore} oldu.`);
          break;
        case 'min5':
          m.minute = Math.min(95, m.minute + 5);
          showToast(`Maç dakikası ${m.minute}' olarak güncellendi.`);
          break;
      }
      renderApp();
    }

    function deleteMatch(id) {
      matches = matches.filter(m => m.id !== id);
      if (expandedMatchId === id) expandedMatchId = null;
      showToast('Maç takip listesinden kaldırıldı.');
      renderApp();
    }

    // Canlı veri akışı simülasyonu (küçük artışlar)
    function simulateLiveTick() {
      matches.forEach(m => {
        if (m.minute < 92 && Math.random() > 0.35) {
          m.minute += 1;
        }
        if (Math.random() > 0.55) {
          const isHome = Math.random() > 0.48;
          if (isHome) {
            m.homeDA += Math.floor(Math.random() * 2) + 1;
            if (Math.random() > 0.65) {
              m.homeShots += 1;
              m.homeXG = Number((m.homeXG + 0.04).toFixed(2));
              if (Math.random() > 0.55) m.homeSOT += 1;
            }
          } else {
            m.awayDA += Math.floor(Math.random() * 2) + 1;
            if (Math.random() > 0.65) {
              m.awayShots += 1;
              m.awayXG = Number((m.awayXG + 0.05).toFixed(2));
              if (Math.random() > 0.55) m.awaySOT += 1;
            }
          }
        }
      });
      renderApp();
    }

    function manualTick() {
      const icon = document.getElementById('refreshIcon');
      icon.classList.add('animate-spin');
      setTimeout(() => icon.classList.remove('animate-spin'), 450);
      simulateLiveTick();
      showToast('Canlı baskı verileri güncellendi.');
    }

    function toggleAutoRefresh() {
      autoRefresh = !autoRefresh;
      if (autoRefresh) {
        startAutoRefresh();
        showToast('Otomatik canlı yenileme açıldı.');
      } else {
        stopAutoRefresh();
        showToast('Otomatik yenileme durduruldu.');
      }
      renderApp();
    }

    function startAutoRefresh() {
      stopAutoRefresh();
      autoRefreshTimer = setInterval(() => {
        if (autoRefresh) simulateLiveTick();
      }, 6000);
    }

    function stopAutoRefresh() {
      if (autoRefreshTimer) {
        clearInterval(autoRefreshTimer);
        autoRefreshTimer = null;
      }
    }

    // =========================================================
    // 5. MODAL (Maç Ekle / Düzenle)
    // =========================================================
    function openMatchModal(matchId = null) {
      const modal = document.getElementById('matchModal');
      const title = document.getElementById('modalTitle');
      document.getElementById('editMatchId').value = matchId || '';

      if (matchId) {
        const m = matches.find(x => x.id === matchId);
        if (!m) return;
        title.textContent = 'Maç İstatistiklerini Düzenle';
        document.getElementById('fLeague').value = m.league;
        document.getElementById('fMinute').value = m.minute;
        document.getElementById('fHomeTeam').value = m.homeTeam;
        document.getElementById('fAwayTeam').value = m.awayTeam;
        document.getElementById('fHomeScore').value = m.homeScore;
        document.getElementById('fAwayScore').value = m.awayScore;
        document.getElementById('fHomeShots').value = m.homeShots;
        document.getElementById('fHomeSOT').value = m.homeSOT;
        document.getElementById('fHomeCorners').value = m.homeCorners;
        document.getElementById('fHomeDA').value = m.homeDA;
        document.getElementById('fHomeXG').value = m.homeXG;
        document.getElementById('fAwayShots').value = m.awayShots;
        document.getElementById('fAwaySOT').value = m.awaySOT;
        document.getElementById('fAwayCorners').value = m.awayCorners;
        document.getElementById('fAwayDA').value = m.awayDA;
        document.getElementById('fAwayXG').value = m.awayXG;
      } else {
        title.textContent = 'Yeni Maç Ekle';
        document.getElementById('matchForm').reset();
        document.getElementById('fMinute').value = 35;
      }

      modal.classList.remove('hidden');
      modal.classList.add('flex');
    }

    function closeMatchModal() {
      const modal = document.getElementById('matchModal');
      modal.classList.add('hidden');
      modal.classList.remove('flex');
    }

    function saveMatchFromForm(e) {
      e.preventDefault();
      const id = document.getElementById('editMatchId').value;

      const data = {
        id: id || ('m_' + Date.now()),
        league: document.getElementById('fLeague').value.trim(),
        minute: Number(document.getElementById('fMinute').value) || 1,
        homeTeam: document.getElementById('fHomeTeam').value.trim(),
        awayTeam: document.getElementById('fAwayTeam').value.trim(),
        homeScore: Number(document.getElementById('fHomeScore').value) || 0,
        awayScore: Number(document.getElementById('fAwayScore').value) || 0,
        homeShots: Number(document.getElementById('fHomeShots').value) || 0,
        homeSOT: Number(document.getElementById('fHomeSOT').value) || 0,
        homeCorners: Number(document.getElementById('fHomeCorners').value) || 0,
        homeDA: Number(document.getElementById('fHomeDA').value) || 0,
        homeXG: Number(document.getElementById('fHomeXG').value) || 0,
        awayShots: Number(document.getElementById('fAwayShots').value) || 0,
        awaySOT: Number(document.getElementById('fAwaySOT').value) || 0,
        awayCorners: Number(document.getElementById('fAwayCorners').value) || 0,
        awayDA: Number(document.getElementById('fAwayDA').value) || 0,
        awayXG: Number(document.getElementById('fAwayXG').value) || 0,
      };

      if (id) {
        const idx = matches.findIndex(x => x.id === id);
        if (idx > -1) matches[idx] = data;
        showToast('Maç istatistikleri güncellendi.');
      } else {
        matches.unshift(data);
        showToast('Yeni maç analiz paneline eklendi.');
      }

      closeMatchModal();
      renderApp();
    }

    // =========================================================
    // 6. YARDIMCI FONKSİYONLAR
    // =========================================================
    function updateTimestamp() {
      const now = new Date();
      document.getElementById('lastUpdatedTime').textContent = now.toLocaleTimeString('tr-TR', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      });
    }

    function showToast(message) {
      const container = document.getElementById('toastContainer');
      const el = document.createElement('div');
      el.className = 'px-4 py-2.5 rounded-xl bg-[#16202c] border border-[#00e676]/40 text-white text-xs font-semibold shadow-xl flex items-center gap-2 transition-opacity duration-300';
      el.innerHTML = `<span class="w-2 h-2 rounded-full bg-[#00e676] shrink-0"></span><span>${escapeHtml(message)}</span>`;
      container.appendChild(el);
      setTimeout(() => {
        el.style.opacity = '0';
        setTimeout(() => el.remove(), 300);
      }, 2400);
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
    }

    // Uygulamayı Başlat
    window.onload = function () {
      renderApp();
      startAutoRefresh();
    };
  </script>
</body>
</html>
