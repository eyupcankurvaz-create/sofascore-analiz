<?php
/*
 * GOL RADAR - API-FOOTBALL V3
 * Tek dosya: index.php
 *
 * API anahtarını sunucuda APIFOOTBALL_KEY ortam değişkeni olarak tanımla.
 * PHP cURL eklentisi açık olmalı.
 */

date_default_timezone_set('Europe/Istanbul');

$API_KEY = getenv('APIFOOTBALL_KEY') ?: 'BURAYA_API_ANAHTARINI_YAZ';
$API_URL = 'https://v3.football.api-sports.io';
$HISTORY_DIR = __DIR__ . '/radar-history';

function apiGet($endpoint, $apiKey) {
    $ch = curl_init('https://v3.football.api-sports.io/' . $endpoint);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER => ['x-apisports-key: ' . $apiKey],
        CURLOPT_TIMEOUT => 25
    ]);

    $response = curl_exec($ch);
    $error = curl_error($ch);
    $status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);

    if ($response === false) {
        throw new Exception('API bağlantı hatası: ' . $error);
    }

    $data = json_decode($response, true);

    if ($status >= 400 || !is_array($data)) {
        throw new Exception('API yanıt hatası. HTTP: ' . $status);
    }

    if (!empty($data['errors'])) {
        throw new Exception('API hatası: ' . json_encode($data['errors'], JSON_UNESCAPED_UNICODE));
    }

    return $data;
}

function statValue($statistics, $type) {
    $total = 0;

    foreach ($statistics as $teamStats) {
        foreach (($teamStats['statistics'] ?? []) as $stat) {
            if (strcasecmp($stat['type'] ?? '', $type) === 0) {
                $value = $stat['value'] ?? 0;
                $total += (int)str_replace('%', '', (string)$value);
            }
        }
    }

    return $total;
}

function getMatchStats($match) {
    $stats = $match['statistics'] ?? [];

    return [
        'shots' => statValue($stats, 'Total Shots'),
        'sot' => statValue($stats, 'Shots on Goal'),
        'corners' => statValue($stats, 'Corner Kicks'),
        'box' => statValue($stats, 'Shots insidebox')
    ];
}

function clampScore($value) {
    return max(0, min(100, (int)round($value)));
}

function recentMomentum($fixtureId, $stats, $historyDir) {
    if (!is_dir($historyDir)) {
        @mkdir($historyDir, 0755, true);
    }

    if (!is_dir($historyDir) || !is_writable($historyDir)) {
        return ['ready' => false, 'score' => 0, 'shots' => 0, 'sot' => 0, 'corners' => 0];
    }

    $file = $historyDir . '/' . (int)$fixtureId . '.json';
    $history = [];

    if (is_file($file)) {
        $history = json_decode(file_get_contents($file), true) ?: [];
    }

    $now = time();

    $history[] = [
        'time' => $now,
        'shots' => $stats['shots'],
        'sot' => $stats['sot'],
        'corners' => $stats['corners'],
        'box' => $stats['box']
    ];

    // Son 12 dakikalık kayıtları tut.
    $history = array_values(array_filter($history, function ($item) use ($now) {
        return ($now - ($item['time'] ?? 0)) <= 720;
    }));

    @file_put_contents($file, json_encode($history), LOCK_EX);

    // Yaklaşık 9-11 dakika önceki en uygun kaydı bul.
    $oldest = null;
    $bestDiff = PHP_INT_MAX;

    foreach ($history as $item) {
        $age = $now - $item['time'];

        if ($age >= 540 && $age <= 660) {
            $diff = abs(600 - $age);

            if ($diff < $bestDiff) {
                $bestDiff = $diff;
                $oldest = $item;
            }
        }
    }

    if (!$oldest) {
        return ['ready' => false, 'score' => 0, 'shots' => 0, 'sot' => 0, 'corners' => 0];
    }

    $shots = max(0, $stats['shots'] - $oldest['shots']);
    $sot = max(0, $stats['sot'] - $oldest['sot']);
    $corners = max(0, $stats['corners'] - $oldest['corners']);
    $box = max(0, $stats['box'] - $oldest['box']);

    $score = clampScore(
        ($shots * 5) +
        ($sot * 12) +
        ($corners * 5) +
        ($box * 7)
    );

    return [
        'ready' => true,
        'score' => $score,
        'shots' => $shots,
        'sot' => $sot,
        'corners' => $corners
    ];
}

function getTopMatches($apiKey, $historyDir) {
    if (!$apiKey || $apiKey === 'BURAYA_API_ANAHTARINI_YAZ') {
        throw new Exception('API anahtarını index.php dosyasına eklemelisin.');
    }

    // Canlı maçları getir.
    $liveData = apiGet('fixtures?live=all', $apiKey);
    $liveMatches = $liveData['response'] ?? [];

    if (!$liveMatches) {
        return [];
    }

    // API-Football ids parametresi en fazla 20 maç kabul eder.
    $ids = array_map(function ($match) {
        return $match['fixture']['id'];
    }, $liveMatches);

    $detailedMatches = [];

    foreach (array_chunk($ids, 20) as $batch) {
        $idString = implode('-', $batch);
        $detailData = apiGet('fixtures?ids=' . $idString, $apiKey);

        foreach (($detailData['response'] ?? []) as $match) {
            $detailedMatches[] = $match;
        }
    }

    $results = [];

    foreach ($detailedMatches as $match) {
        $fixture = $match['fixture'] ?? [];
        $teams = $match['teams'] ?? [];
        $goals = $match['goals'] ?? [];
        $league = $match['league'] ?? [];

        $fixtureId = $fixture['id'] ?? 0;
        if (!$fixtureId) continue;

        $status = $fixture['status']['short'] ?? '';
        if (!in_array($status, ['1H', '2H', 'HT', 'ET', 'BT', 'LIVE'], true)) {
            continue;
        }

        $stats = getMatchStats($match);

        // Genel maç baskısı puanı.
        $overall = clampScore(
            ($stats['shots'] * 2) +
            ($stats['sot'] * 8) +
            ($stats['corners'] * 3) +
            ($stats['box'] * 4)
        );

        $momentum = recentMomentum($fixtureId, $stats, $historyDir);

        // Son 10 dakika verisi hazırsa ivmeye daha fazla ağırlık ver.
        $finalScore = $momentum['ready']
            ? clampScore(($overall * 0.45) + ($momentum['score'] * 0.55))
            : $overall;

        $results[] = [
            'id' => $fixtureId,
            'home' => $teams['home']['name'] ?? 'Ev sahibi',
            'away' => $teams['away']['name'] ?? 'Deplasman',
            'homeLogo' => $teams['home']['logo'] ?? '',
            'awayLogo' => $teams['away']['logo'] ?? '',
            'homeGoals' => $goals['home'] ?? 0,
            'awayGoals' => $goals['away'] ?? 0,
            'minute' => $fixture['status']['elapsed'] ?? 0,
            'status' => $status,
            'league' => $league['name'] ?? '',
            'country' => $league['country'] ?? '',
            'score' => $finalScore,
            'overall' => $overall,
            'momentum' => $momentum,
            'stats' => $stats
        ];
    }

    usort($results, function ($a, $b) {
        return $b['score'] <=> $a['score'];
    });

    return array_slice($results, 0, 4);
}

// Sayfa kendi kendine veri yenileyebilir.
if (isset($_GET['data'])) {
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');

    try {
        echo json_encode([
            'success' => true,
            'matches' => getTopMatches($API_KEY, $HISTORY_DIR),
            'updated' => date('H:i:s')
        ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    } catch (Throwable $e) {
        http_response_code(500);
        echo json_encode([
            'success' => false,
            'error' => $e->getMessage()
        ], JSON_UNESCAPED_UNICODE);
    }
    exit;
}
?>
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Gol Radar | Canlı Maç Analizi</title>
<style>
*{box-sizing:border-box}
body{
    margin:0;
    background:#0b1220;
    color:#fff;
    font-family:Arial,sans-serif;
}
.container{
    max-width:850px;
    margin:30px auto;
    padding:16px;
}
.header{
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:10px;
    margin-bottom:22px;
}
h1{font-size:25px;margin:0}
.logo{color:#38e08a}
.updated{font-size:12px;color:#9ba9bd}
.subtitle{color:#9ba9bd;font-size:14px;margin:8px 0 22px}
.card{
    background:#151f31;
    border:1px solid #26364d;
    border-radius:15px;
    padding:17px;
    margin-bottom:14px;
}
.league{
    font-size:12px;
    color:#9ba9bd;
    margin-bottom:15px;
}
.teams{
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:8px;
}
.team{
    flex:1;
    text-align:center;
    font-weight:bold;
    font-size:14px;
}
.team img{
    width:38px;
    height:38px;
    object-fit:contain;
    display:block;
    margin:0 auto 8px;
}
.score{
    font-size:25px;
    font-weight:bold;
    white-space:nowrap;
}
.minute{
    color:#ff6464;
    font-size:13px;
    margin-top:12px;
    text-align:center;
}
.scoreline{
    display:flex;
    justify-content:space-between;
    align-items:center;
    margin-top:17px;
    font-size:13px;
}
.bar{
    height:9px;
    background:#29364b;
    border-radius:20px;
    overflow:hidden;
    margin-top:8px;
}
.bar span{
    display:block;
    height:100%;
    background:#38e08a;
    border-radius:20px;
}
.details{
    display:flex;
    justify-content:space-around;
    flex-wrap:wrap;
    gap:10px;
    margin-top:15px;
    color:#c4cede;
    font-size:12px;
}
.momentum{
    background:#101a2a;
    padding:12px;
    border-radius:10px;
    margin-top:13px;
    font-size:12px;
    color:#c4cede;
    line-height:1.8;
}
.momentum strong{color:#38e08a}
.empty,.error{
    text-align:center;
    padding:30px 15px;
    color:#c4cede;
    background:#151f31;
    border-radius:12px;
}
.error{color:#ff9999}
.footer{
    color:#8492a8;
    font-size:11px;
    line-height:1.6;
    margin-top:20px;
}
.refresh{
    background:#38e08a;
    color:#07130d;
    border:0;
    padding:10px 14px;
    border-radius:8px;
    font-weight:bold;
    cursor:pointer;
}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>⚽ <span class="logo">GOL</span> RADAR</h1>
        <button class="refresh" onclick="loadMatches()">Yenile ↻</button>
    </div>

    <div class="subtitle">
        Canlı maçlar arasından baskısı yüksek ilk 4 karşılaşma.
        <span id="updated" class="updated"></span>
    </div>

    <div id="matches">
        <div class="empty">Canlı maçlar yükleniyor...</div>
    </div>

    <div class="footer">
        Veriler API-Football üzerinden alınır. Gol baskısı ve ivme puanı istatistiksel
        bir sıralama tahminidir; gol olacağını garanti etmez. Son 10 dakika puanı,
        sunucuda biriken istatistik kayıtlarından yaklaşık olarak hesaplanır.
    </div>
</div>

<script>
function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, function(c) {
        return {
            '&':'&amp;',
            '<':'&lt;',
            '>':'&gt;',
            '"':'&quot;',
            "'":'&#39;'
        }[c];
    });
}

function renderMatch(m) {
    const minute = m.minute ? m.minute + "'" : m.status;
    const momentum = m.momentum || {};
    const momentumText = momentum.ready
        ? `<strong>Son 10 dakika:</strong>
           ${momentum.shots} şut ·
           ${momentum.sot} isabetli şut ·
           ${momentum.corners} korner
           <br><strong>İvme puanı: ${momentum.score}/100</strong>`
        : 'Son 10 dakika ivmesi hesaplanıyor. Birkaç dakika sonra tekrar kontrol et.';

    return `
    <div class="card">
        <div class="league">
            ${escapeHtml(m.country)} · ${escapeHtml(m.league)}
        </div>

        <div class="teams">
            <div class="team">
                ${m.homeLogo ? `<img src="${escapeHtml(m.homeLogo)}" alt="">` : ''}
                ${escapeHtml(m.home)}
            </div>

            <div class="score">
                ${escapeHtml(m.homeGoals)} - ${escapeHtml(m.awayGoals)}
            </div>

            <div class="team">
                ${m.awayLogo ? `<img src="${escapeHtml(m.awayLogo)}" alt="">` : ''}
                ${escapeHtml(m.away)}
            </div>
        </div>

        <div class="minute">● CANLI · ${escapeHtml(minute)}</div>

        <div class="scoreline">
            <span>Gol baskısı</span>
            <strong>${m.score}/100</strong>
        </div>

        <div class="bar">
            <span style="width:${Math.max(0, Math.min(100, Number(m.score)))}%"></span>
        </div>

        <div class="details">
            <span>⚽ Şut: ${m.stats.shots}</span>
            <span>🎯 İsabet: ${m.stats.sot}</span>
            <span>🚩 Korner: ${m.stats.corners}</span>
            <span>🥅 Ceza sahası şutu: ${m.stats.box}</span>
        </div>

        <div class="momentum">${momentumText}</div>
    </div>`;
}

async function loadMatches() {
    const container = document.getElementById('matches');
    container.innerHTML = '<div class="empty">Maçlar kontrol ediliyor...</div>';

    try {
        const response = await fetch('?data=1&_=' + Date.now(), {
            cache: 'no-store'
        });

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || 'Veriler alınamadı.');
        }

        document.getElementById('updated').textContent =
            ' · Son güncelleme: ' + data.updated;

        if (!data.matches.length) {
            container.innerHTML =
                '<div class="empty">Şu anda canlı maç bulunamadı.</div>';
            return;
        }

        container.innerHTML = data.matches.map(renderMatch).join('');

    } catch (error) {
        container.innerHTML =
            '<div class="error">Hata: ' + escapeHtml(error.message) + '</div>';
    }
}

loadMatches();
setInterval(loadMatches, 60000);
</script>
</body>
</html>
