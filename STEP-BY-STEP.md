# STEP-BY-STEP: Argus + Video Demo 3 Menit

Hackathon: Superteam Earn x CoinGecko, track "Long Tail: AI Agents with Coingecko Data".
Ide: Argus, a token due-diligence agent (ide #1 dari halaman listing).
Submit sebelum 15 Des 2026 23:59 UTC (16 Des 06:59 WIB). Pemenang 22 Des 2026.
Dokumen ini ditulis 8 Des 2026 SETELAH fase riset, dan WAJIB diikuti saat membangun agent dan video.
Bila riset di sini bertentangan dengan brief awal, ikuti dokumen ini.

## 0. Aturan yang tidak berubah

- Tidak ada angka karangan: setiap angka berasal dari API nyata dan disertai sumber + waktu ambil.
- Video maksimal 3 menit, menampilkan agent yang BENAR-BENAR JALAN dengan data nyata.
- media.generate_video JANGAN pernah dipanggil (region-blocked).
- Tidak ada kunci API di repo mana pun. Jangan isi form akses API. Jangan submit ke Superteam (itu keputusan user).
- 0 em dash di semua teks yang ditulis (cek Python s.count('\u2014')).

## 1. Ringkasan riset

### 1.1 Struktur video demo 3 menit (sumber kredibel)

Sumber: AngelHack "10 Hackathon Demo Tips From Behind The Scenes" (angelhack.com); Devpost "How to make a winning hackathon demo video" (info.devpost.com); hackathon.new skill "hackathon-attendee" (github.com/AGI-Ventures-Canada/hackathon.new); opencanviz "How to Make a Devpost Submission Video Judges Actually Watch"; MakerReel; Superteam Balkan/Colosseum "The submission itself" (tr.superteam.fun). Semua sumber sepakat pada bentuk yang sama:

- 0:00-0:30: masalah + solusi dalam satu kalimat. Aplikasi harus tampil di layar dalam 10 detik pertama. Frame pertama = title card (nama proyek + satu kalimat).
- 0:30-2:00: DEMO LIVE (bagian yang juri tunggu). Rekaman layar proyek yang bekerja, data realistis. Video tanpa rekaman proyek yang bekerja bisa didiskualifikasi.
- 2:00-2:30: tech stack + bagian yang benar-benar sulit dikerjakan.
- 2:30-3:00: langkah berikut + dampak.
- Juri menilai: prototipe benar-benar jalan, cocok dengan tema, kedalaman teknis (sebut keputusan tersulit), ada pengguna nyata, kejelasan (juri dari luar bidang bisa mengulang apa yang dibuat produk).
- Aturan Superteam/Colosseum: video demo maksimal 3 menit, teknis, tunjukkan produk berjalan; tautan repo BUKAN demo. 88% submission pemenang memakai video rekaman.
- Kriteria track ini (dari halaman listing): usefulness, data CoinGecko benar-benar menggerakkan produk, execution (jalan end-to-end, juri bisa run dari README), integrasi Solana, desain/demo. Lens: agent bertindak andal sendiri, jawaban grounded di data.
- Penyesuaian untuk video ini (target 2:40-2:55, beri margin dari batas 3:00):
  - 0:00-0:08 title card: nama + satu kalimat + "Data provided by CoinGecko".
  - 0:08-0:25 masalah: beli token long-tail Solana tanpa due diligence = buta (1-2 kalimat).
  - 0:25-2:10 demo live: agent jalan di terminal nyata, 2 token (satu besar + satu long-tail), memo tampil dengan angka nyata.
  - 2:10-2:35 cara kerja: endpoint CoinGecko + RPC Solana + aturan keputusan GO/CAUTION/BLOCK.
  - 2:35-2:50 penutup: repo publik + cara run + apa berikutnya.
  - Tiap segmen menyebut kriteria juri yang dijawabnya (berguna, data CoinGecko, execution, Solana).

### 1.2 Teknis perekaman di VM headless ini (TERVERIFIKASI JALAN)

Yang dicek 8 Des 2026: ffmpeg 8.1.2 + ffprobe ADA; python3 + PIL 10.2.0 ADA; node + npm ADA; font monospace DejaVu Sans Mono ADA; library lemo-opuscar ADA di ~/workspace/tools/lemo-opuscar/; asciinema TIDAK ADA (jangan pakai); tidak ada display GUI (jangan andalkan screen recording GUI).

Metode yang TERBUKTI JALAN (proof test 8 Des 2026): render output terminal nyata ke frame PNG 1280x720 dengan PIL + DejaVu Sans Mono, lalu rakit dengan ffmpeg jadi MP4 H.264 (2 frame uji -> proof.mp4 2,0 detik, terverifikasi ffprobe: h264, 1280x720). Cara kerja:

1. Jalankan agent CLI sungguhan, simpan stdout mentah ke file (tee/script).
2. Render tiap "layar" terminal (potongan output nyata, tanpa edit isi angka) jadi PNG 1280x720 dengan PIL: latar gelap, teks monospace, prompt hijau, output putih, sorotan kuning untuk vonis.
3. Kartu judul/masalah/cara-kerja/penutup: render dengan PIL yang sama (teks besar, konsisten), ATAU lemo-opuscar Data Storytelling bila mau tampilan lebih kaya. Opsi utama = PIL + ffmpeg (deterministik, cepat, sudah terbukti).
4. Rakit semua frame + durasi per frame dengan ffmpeg (concat atau image2 dengan framerate), audio: silent (voiceover hanya bila ada TTS yang jalan; default silent).
5. Verifikasi: ffprobe (durasi <= 180 detik, 1280x720, H.264), tonton 2 frame sampel (bukan blank/hitam, teks terbaca), cek tidak ada angka yang tidak berasal dari output nyata.

### 1.3 API CoinGecko (dari docs.coingecko.com, BUKAN ingatan)

Sumber: docs.coingecko.com "Endpoint Overview" + "Querying Onchain Data" + "Onchain Holders"; verifikasi independen Nov 2026 (fincodelabs, opengizmo, agentapilist).

- Base URL keyless: https://api.coingecko.com/api/v3 (tanpa kunci). Keyless = untuk testing, bukan production.
- RATE LIMIT KEYLESS: sekitar 5 call per menit per IP (shared, berubah dengan beban server). Tes 26 Nov 2026: call ke-6 dalam satu menit kena HTTP 429 dengan Retry-After: 60. Demo key gratis: 100 call/menit, 10.000 credits/bulan (butuh akun + kunci; TIDAK dipakai di build ini).
- Konsekuensi untuk agent: maksimal 4 call per menit; jeda 13-15 detik antar call; hormati Retry-After (tunggu 60 detik, ulangi sekali); cache respons dalam satu run; semua error (4xx/5xx) ikut menghitung limit.
- Endpoint terverifikasi dari docs (network id Solana = solana):
  - GET /onchain/networks/solana/tokens/{address}: harga, FDV, total_reserve_in_usd, volume, market cap.
  - GET /onchain/networks/solana/tokens/{address}/info: Token Info, GT scores, holder distribution, MINT/FREEZE AUTHORITY.
  - GET /onchain/networks/solana/tokens/{address}/pools: top pools token.
  - GET /onchain/networks/solana/pools/{address}: data pool, reserve_in_usd.
  - GET /onchain/networks/solana/tokens/{address}/top_holders: top holders.
  - GET /onchain/networks/solana/tokens/{address}/holders_chart: riwayat jumlah holder.
  - GET /onchain/networks/solana/pools/{pool_address}/ohlcv/{timeframe}: OHLCV pool.
  - GET /onchain/networks/trending_pools, /onchain/networks/new_pools, /onchain/pools/megafilter, /onchain/search/pools.
  - GET /coins/markets, /coins/{id}, /coins/{id}/market_chart, /search.
  - Sudah terverifikasi LIVE dari VM ini (8 Des 2026): /ping OK; /coins/markets SOL OK (harga $59.18 saat itu); /onchain/networks/solana/tokens/So111... OK (Wrapped SOL).
  - JANGAN PAKAI: /onchain/categories/{category_id}/pools (hanya plan Analyst ke atas).
  - Aturan: uji tiap endpoint keyless satu per satu; bila 401/403, catat "tidak tersedia via public API", jangan karang.
- Solana RPC publik https://api.mainnet-beta.solana.com (getAccountInfo mint: mint authority, freeze authority, supply) sebagai verifikasi independen kedua untuk otoritas mint/freeze.
- Atribusi: "Data provided by CoinGecko" di README dan setiap memo.

## 2. Rencana step-by-step

### Fase A: Agent (Tahap 1, sedang jalan)

1. Struktur repo di ~/workspace/coingecko-hackathon/argus/ (public-ready): agent/ atau src/, README.md, .env.example, requirements.txt, LICENSE MIT, .gitignore.
2. CLI Python (stdlib + requests saja): input ticker atau alamat mint Solana; resolve via /search atau /coins/markets, lalu data onchain via endpoint §1.3.
3. Memo due-diligence: harga, market cap, FDV, volume 24j, perubahan harga, histori 7/30 hari, likuiditas pool top + reserve, holder concentration (top_holders + Token Info), security flags (mint/freeze authority dari Token Info + RPC Solana), comparables se-kategori, keputusan GO/CAUTION/BLOCK dengan aturan tertulis, disclaimer bukan nasihat finansial. Setiap angka + sumber + waktu ambil UTC. Data tidak didapat = "tidak tersedia", bukan karangan.
4. Pacing API: <= 4 call/menit, jeda 13-15 detik, Retry-After 60 detik saat 429, cache per run.
5. Uji end-to-end pada 3 token Solana nyata (SOL/Wrapped SOL + 2 long-tail ber-pool). Simpan memo di memos/ + ringkasan test di evidence/.
6. README: install + run dari clone bersih, contoh perintah + contoh output, bagian "How CoinGecko API is used" + "How Solana is used", atribusi, 0 em dash.

### Fase B: Video (Tahap 2, sesudah Fase A selesai + terverifikasi)

1. Pilih 2 run nyata terbaik dari Fase A (satu token besar, satu long-tail) sebagai bahan demo. Ambil stdout mentah + memo-nya.
2. Tulis naskah per segmen mengikuti struktur §1.1 (total target 2:40-2:55). Naskah memakai kalimat dari README/memo yang sama (tidak ada klaim baru).
3. Render frame dengan PIL (terminal nyata + kartu) mengikuti §1.2. Tiap frame demo = potongan output nyata yang tidak diedit angkanya.
4. Rakit dengan ffmpeg (H.264, 1280x720, silent). Simpan di demo/ + 2-4 screenshot/GIF untuk README.
5. Verifikasi: ffprobe durasi <= 180 detik; baca 2 frame sampel; cek semua angka di video ada di output nyata; 0 em dash di semua teks video.

### Fase C: Penyerahan (oleh parent, BUKAN subagent ini)

1. Review repo + video oleh user. 2. Push ke GitHub publik (user). 3. Isi form akses API (user, sebelum 12 Des 23:59 UTC, bila mau). 4. Submit ke Superteam (user, sebelum 15 Des 23:59 UTC).

## 3. Perubahan dari brief awal (dicatat karena riset)

- Pacing API: brief awal "target <= 10 call per memo" TIDAK AMAN untuk keyless (~5 call/menit). Diganti: <= 4 call/menit + jeda + Retry-After. Ini perubahan terpenting.
- Token Info endpoint (/info) memberi GT scores + holder distribution + mint/freeze authority dari docs; ditambahkan sebagai sumber security flags, dengan RPC Solana sebagai verifikasi independen.
- Struktur video mengikuti konsensus AngelHack/Devpost/hackathon.new (bukan karangan): 30 detik masalah, 90 detik demo, 30 detik stack, 30 detik next steps.
- Perekaman: asciinema tidak ada + tidak ada GUI, jadi dipakai render PIL + ffmpeg (sudah proof-test jalan), bukan screen recording.
- Deadline submit dikonfirmasi: 15 Des 2026 23:59 UTC = 16 Des 06:59 WIB.
- /onchain/categories/.../pools dilarang (plan Analyst ke atas).

## 4. Fase D: Maksimalisasi CoinGecko API (8 Des 2026 ~12:28 WIB, perintah user)

Jangan buru-buru; pastiin dulu fungsi API apa saja, terus maksimalkan.
Riset lengkap + implementasi: `API-MAXIMIZATION.md`. Probe 22
endpoint keyless (`probe.py`, hasil di
`evidence/probe-2026-12-08.jsonl`): 10 jalan keyless (tickers, ohlc,
contract lookup, categories, global, history, simple price,
simple token_price, search/trending, onchain new_pools), 12 butuh
kunci (supply breakdown, 2 supply chart, top_gainers_losers,
list/new, megafilter, onchain networks/dexes/simple price/tokens
multi/token ohlcv/top_traders). Kejutan: megafilter,
top_gainers_losers, list/new, dan supply chart 401 keyless padahal
docs mencantumkannya di "Demo / Keyless API"; satu-satunya endpoint
onchain yang terbuka keyless adalah new_pools (200).

Yang ditambahkan ke agent: trading venues (tickers, masuk skor
likuiditas +5 bila 3+ venue spread <= 1%), volatilitas OHLC 7 hari,
why-did-it-move (kategori + global + trending + gainers/losers),
contract lookup sebagai jalur utama input alamat, comparables
megafilter dengan fallback markets, mode scout `--scout-new` (jalan
keyless), dan 6 endpoint key-only yang kodenya siap (supply trend +
cap 55, supply breakdown, top traders, pool liquidity events, token
OHLCV untuk token tak terdaftar). Budget per memo naik jadi 15 call
keyless (sekitar 3,5 menit) / 16-17 call dengan kunci (sekitar 17
detik). Uji ulang end-to-end pada SOL + QTC + 1 token baru (BONK)
sesudah perubahan ini; memo baru di `memos/`, log di
`evidence/runs-v2/`.
