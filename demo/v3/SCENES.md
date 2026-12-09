# Video demo v3 - Scene spec (bright, interactive, faster pace)

Renamed 9 Des 2026: proyek kini bernama Argus (dulu "Token Due-Diligence Agent").
Video final: `demo/argus-demo-v3.mp4`.

Video: `demo/argus-demo-v3.mp4`
Target: 177.5 detik (2:57.5), 1280x720, 30 fps, H.264 + VO Inggris (Gemini TTS, voice Kore).
Render: ONE HyperFrames composition (`demo/v3/hf/index.html`, single paused GSAP timeline,
177.5 s, 10 scenes), rendered to silent MP4, then VO mixed in with ffmpeg.
Semua angka dari memo TERBARU di `memos/` (8 Dec 2026, hasil API maximization).
0 em dash di semua teks video (cek Python, bukan grep).

## ANGKA BERUBAH vs v2 - BACA DULU

Memo terbaru (06:xx UTC 8 Dec 2026) menggantikan angka memo pagi yang dipakai v2:

| Token | v2 (memo pagi) | v3 (memo terbaru, dipakai) |
| --- | --- | --- |
| SOL harga | $59.40 | $59.86 |
| SOL skor | 70 CAUTION | 84 CAUTION (raw 85, cap 84 holders unknown) |
| SOL likuiditas | 10 / 25 | 25 / 25 (reserve $16.05B, 100 venues, spread 0.02%) |
| QTC harga | $34.50 | $34.93 |
| QTC skor | 55 CAUTION | 60 CAUTION |
| QTC likuiditas | 10 / 25 | 15 / 25 (27 venues, spread 0.60%) |
| BONK | tidak tampil | $0.00000195, skor 75 CAUTION, 100 venues, spread 0.51% |
| JUP | kartu intro saja | tidak tampil di v3 (memo JUP dari 03:28 UTC, pra-maximization, tanpa seksi volatilitas) |

Brief tugas menyebut SOL $59.40 / QTC $34.50 dari memo pagi; angka itu SUDAH TIDAK BERLAKU.
Yang benar adalah angka memo terbaru di atas; v3 memakai itu di semua scene dan VO.

## Mesin per scene (alasan pilihan)

Semua 10 scene: HyperFrames. Satu pipeline, satu timeline, presisi angka/gauge,
sudah TERBUKTI di v2 (render deterministik 170 s di VM ini) dan di v3 (check 0 error,
snapshot 16 frame dibaca sebelum render). Palet cerah dicapai langsung di CSS
HyperFrames; tidak butuh mesin kedua untuk warna.

| Scene | Mesin | Alasan |
| --- | --- | --- |
| S1 Intro | HyperFrames | Garis harga ganda animasi + 3 kartu token pop-in + badge "?" merah; angka presisi |
| S2 Input | HyperFrames | Animasi ketik (clip-path steps) + kartu token muncul; teks/angka presisi |
| S3 Safety checks | HyperFrames | Badge RENOUNCED/LIVE pop + bar supply mismatch + UNKNOWN; semua dari kode |
| S4 Market data | HyperFrames | 3 kartu market + volume bar log-scale animasi; angka presisi |
| S5 Liquidity and venues | HyperFrames | Reserve besar + bar jumlah venue + chip venue top; angka presisi |
| S6 Volatility | HyperFrames | Range bar + dot posisi harga meluncur; angka presisi |
| S7 Why did it move | HyperFrames | 3 kartu konteks (kategori, market, fear/greed) + kalimat bacaan; angka presisi |
| S8 Comparables | HyperFrames | Tabel berdampingan, baris masuk berurutan; angka presisi |
| S9 Scout | HyperFrames | Daftar pool baru masuk berurutan + chip perintah; angka presisi |
| S10 Score and memo | HyperFrames | 3 gauge busur + jarum menyapu + panel memo verbatim + terminal ketik; angka presisi |

Mesin yang TIDAK dipakai dan kenapa (dicek, bukan asal ikut):
- lemo-opuscar: style Data Storytelling-nya DIBACA (styles/dataviz/STYLE.md) dan
  render entry-nya dicek (core/render/page.mjs mendukung --size, jadi 1280x720
  mungkin). Tidak dipakai karena gramatikanya adalah chart-as-film dengan
  pensil performer di atas kertas krem, satu ide per adegan, tanpa gauge,
  terminal, atau tabel; membangun film lemo butuh treatment + content.json +
  build engine per proyek + render stills, pipeline yang belum pernah
  smoke-test jalan untuk film data 10 scene di VM ini. HyperFrames memberi
  palet cerah yang sama (krem + teal + oranye + ungu) dengan presisi angka
  penuh dan sudah terbukti. Lemo tetap kandidat untuk scene pembuka sinematik
  di iterasi berikutnya bila ada waktu smoke-test pipeline-nya.
- Remotion: kemampuan sama dengan HyperFrames untuk film ini, tapi scaffold
  npm + boilerplate React lebih berat; HyperFrames satu file HTML lebih cepat
  diiterasi per scene dan sudah terbukti di v2.
- effectcraft: alpha (v0.26.0, ~45% siap produksi); authoring .ecproj JSON
  lebih lambat untuk scene padat teks/data; uji asap render 15 detik di VM
  ini BELUM pernah jalan.
- muse-animated-short-film dan muse-video-prompt: DIREKTORI SKILL-NYA TIDAK
  ADA di ~/workspace/custom-skills/ (hanya muse-video yang ada), jadi tidak
  bisa dibaca; struktur storyboard yang dipakai di sini mengikuti pola v2
  (SCENES.md + SCRIPT.md) yang sudah terbukti.
- PIL-teks (v1): DITOLAK user; tidak dipakai sebagai isi utama.

## Palet warna v3 (cerah, konsisten semua scene)

- Latar: krem hangat #FFF9EF, dengan lingkaran pastel teal/oranye/ungu redup.
- Panel: putih #FFFFFF, border #E7DCC3, bayangan lembut.
- Teks: navy gelap #17233B; redup #5B6B7F.
- Aksen: teal #0D9488, oranye #EA580C (digelapkan dari #F97316 agar kontras
  teks-oranye di atas putih lolos 3:1), ungu #7C3AED, hijau #16A34A,
  amber CAUTION #D97706, merah warning #DC2626, biru #2563EB.
- Label langkah: pill putih ber-border teal, teks teal + nomor oranye.
- Progress bar: track krem #EADFC8, isi gradien teal ke oranye.
- Terminal: satu-satunya elemen gelap (#17233B) agar perintah terbaca sebagai terminal.
- Font: sans-serif sistem; mono hanya untuk alamat/perintah.

## Adegan (durasi = VO + 0.2 s, total 177.5 s)

### S1 INTRO (0:00-0:18.9, 18.9 dtk)
Visual: dua garis harga (teal + oranye) menggambar diri melintasi layar krem;
judul "Argus" + tagline "The hundred-eyed watcher of Solana tokens"; tiga kartu token pop-in berurutan
(SOL $59.86 ungu, QTC $34.93 oranye + badge "?" merah, BONK $0.00000195 teal).
Label layar: "THE PROBLEM". VO seg1.

### S2 LANGKAH 1 - INPUT (0:18.9-0:35.5, 16.6 dtk)
Visual: "SOL" terketik huruf per huruf, kartu SOL muncul ($59.86, mcap $35.55B,
FDV $38.24B). Lalu alamat mint terketik (Bn9oW3GV...68T8) dan kartu QTC muncul
($34.93, mcap $13.52M, FDV $203.89M).
Label layar: "STEP 1 - INPUT". VO seg2.

### S3 LANGKAH 2 - SAFETY CHECKS (0:35.5-1:00.1, 24.6 dtk)
Visual: empat kartu 2x2 muncul berurutan:
1. Mint authority: SOL RENOUNCED hijau; QTC LIVE merah + alamat authority
   FvULaw...51NYds, badge berdenyut sekali.
2. Freeze authority: RENOUNCED hijau untuk keduanya.
3. Supply mismatch QTC: bar RPC 49,039 (2%, merah) vs bar CoinGecko 5,836,328
   (100%, teal) + "99% apart".
4. Holder concentration: UNKNOWN besar + bar 0% + "Top 10 holder share: 0 / 15"
   + "Not available, not invented."
Label layar: "STEP 2 - SAFETY CHECKS". VO seg3.

### S4 LANGKAH 3 - MARKET DATA (1:00.1-1:17.9, 17.8 dtk)
Visual: tiga kartu berdampingan (SOL, QTC, BONK): harga, 24h, mcap, FDV,
volume 24h, 7d, 30d + volume bar log-scale animasi (SOL 100%, QTC 17%,
BONK 44%).
Label layar: "STEP 3 - MARKET DATA". VO seg4.

### S5 LANGKAH 4 - LIQUIDITY AND VENUES (1:17.9-1:33.6, 15.7 dtk)
Visual: SOL reserve $16.05B + 100 venues + spread 0.02% + chip
Binance SOL/USDT $258.20M + cost to move 2% ($1.28M up / $1.85M down);
QTC 27 venues + spread 0.60% + chip Raydium $473.06K (tanpa reserve, 401);
BONK 100 venues + spread 0.51% + chip BloFin $2.60M (tanpa reserve, 401).
Bar jumlah venue animasi (SOL 100%, QTC 27%, BONK 100%).
Label layar: "STEP 4 - LIQUIDITY AND VENUES". VO seg5.

### S6 LANGKAH 5 - 7 DAY VOLATILITY (1:33.6-1:47.0, 13.4 dtk)
Visual: tiga kartu range bar; dot posisi harga meluncur ke tempatnya:
SOL range $53.21-$73.98, dot 29%, widest +15.42%, up +6.13%, down -7.17%;
QTC range $23.57-$69.24, dot 24%, widest +38.49%, up +42.91%, down -19.94%;
BONK range $0.00000162-$0.00000223, dot 51%, widest +19.41%, up +4.46%,
down -12.82%.
Label layar: "STEP 5 - 7 DAY VOLATILITY". VO seg6.

### S7 LANGKAH 6 - WHY DID IT MOVE (1:47.0-2:00.7, 13.7 dtk)
Visual: tiga kartu konteks: SOL 24h -2.90% (kategori -0.74%, market -1.98%,
BTC dom 54.34%, fear/greed 12 EXTREME FEAR, trending rank 10) - "Moves with
the whole market today."; QTC 7d +42.59% (24h -9.34%, 30d -44.75%, kategori
Layer 1 -0.86%, market -2.04%, trending rank 3) - "Token-specific move.";
BONK 24h +0.64% (kategori Meme +0.96%, market -1.98%, fear/greed 12) -
"Quiet day."
Label layar: "STEP 6 - WHY DID IT MOVE". VO seg7.

### S8 LANGKAH 7 - COMPARABLES (2:00.7-2:13.4, 12.7 dtk)
Visual: tabel Solana ecosystem, baris masuk berurutan: SOL $59.86 / $35.55B /
$3.91B / -18.57% / -32.96%; LINK $7.43 / $5.70B / $203.74M / -20.52% /
-30.71%; WBTC $47,533 / $5.58B / $243.67M / -21.29% / -37.17%.
Label layar: "STEP 7 - COMPARABLES". VO seg8.

### S9 LANGKAH 8 - SCOUT NEW POOLS (2:13.4-2:28.3, 14.9 dtk)
Visual: daftar 5 pool terbaru masuk berurutan + chip perintah:
GCR/SOL FDV $7,621 reserve $3,766 vol $2,429 created 06:19:01Z;
GTA$$$$AA/SOL FDV $1,784 reserve $779 vol $46;
Peace/SOL FDV $2,185 reserve $1,698 vol $702;
-_-/SOL FDV $6,316 reserve $11,818 vol $427;
YI/YELLOW FDV $756 reserve $600 vol $0.06.
Perintah: python -m agent AhbQ23fdX358Xr2QZ35kEtvALdxUEygaENEQhP2bpump.
Sumber: /onchain/networks/solana/new_pools, 8 Dec 2026 06:20 UTC.
Label layar: "STEP 8 - SCOUT NEW POOLS". VO seg9.

### S10 LANGKAH 9 - SCORE AND MEMO (2:28.3-2:57.5, 29.2 dtk)
Visual: tiga gauge busur berdampingan, jarum menyapu bersamaan:
SOL 84/100, QTC 60/100, BONK 75/100, ketiganya CAUTION amber.
Lalu panel memo verbatim (teks asli memo 8 Dec 2026): DECISION CAUTION cap 84,
Score 84/100 (raw 85), mint authority LIVE QTC + alamat penuh, skor QTC 60
dan BONK 75. Lalu terminal: pip install + python -m agent SOL terketik,
output "DECISION: CAUTION - Score: 84 / 100", judul penutup +
"Data provided by CoinGecko. Research, not financial advice."
Label layar: "STEP 9 - SCORE AND MEMO". VO seg10.

## Desain sistem (konsisten semua scene)

- Satu visual utama bergerak per scene; tiap kartu/bar/gauge/badge menganimasikan
  masuk (fade + naik + pop) mengikuti VO.
- Label langkah: kiri atas, pill putih ber-border teal.
- Progress bar: bawah layar, gradien teal-oranye, berlanjut antar scene.
- Semua animasi fungsi waktu timeline (GSAP paused); tanpa random, tanpa
  Date.now, tanpa fetch jaringan.
- Bar volume S4 memakai skala log (dinyatakan di layar) karena volume SOL
  ~2.500x volume QTC; bar linear akan membuat QTC/BONK tak terlihat.
- Bar supply S3: RPC 0,84% dari CoinGecko, ditampilkan 2% agar terlihat;
  angkanya tertulis lengkap di atas tiap bar.

## Verifikasi (sebelum serah)

- `hyperframes check`: 0 error; warning tersisa hanya layout overflow
  $0.00000195 (diperbaiki: font 38px di kartu S1) dan kontras oranye
  (diperbaiki: oranye digelapkan ke #EA580C) dan film_silent (wajar: VO
  dicampur sesudah render).
- Snapshot dibaca sebelum render: 8s, 25s, 45s, 56s, 68s, 85s, 100s, 114s,
  127s, 140s, 152s, 153s, 164s, 172s, 176s. Perbaikan dari pembacaan:
  kartu S4 480 ke 500px, kartu S7 470 ke 540px + font read 24px,
  kartu S3 bawah 252 ke 280px + top 372 ke 360px, kartu gauge S10 400 ke
  440px + SVG 320x180, score fade-in dimajukan, oranye digelapkan,
  harga BONK S1 38px.
- Setelah render: ffprobe (durasi <= 180 dtk, 1280x720, H.264, audio VO)
  + volumedetect (target sekitar -18 dB) + 8+ frame hasil render dibaca.
