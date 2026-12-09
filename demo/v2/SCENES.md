# Video demo v2 - Scene spec (step-by-step visual)

Video: `demo/token-due-diligence-agent-demo-v2.mp4`
Target: 170 detik (2:50), 1280x720, 30 fps, H.264 + VO Inggris (Gemini TTS).
Render: HyperFrames per-scene clips + ffmpeg concat + VO mix.
Semua angka dari `demo/v2/data.json` (salinan memo nyata). 0 em dash di semua teks video.

## Mesin per scene (alasan pilihan)

| Scene | Mesin | Alasan |
| --- | --- | --- |
| S1 Intro | HyperFrames | Animasi garis harga + kartu token + kinetic title dari kode; angka presisi; deterministik; sudah smoke-test lolos |
| S2 Input | HyperFrames | Animasi ketik + kartu token muncul; teks/angka presisi; tidak butuh rekaman layar |
| S3 API call | HyperFrames | Diagram alir animasi (agent -> API -> data) + replay terminal verbatim; satu pipeline render |
| S4 Checks | HyperFrames | Gembok/centang animasi + chart range SVG dari data memo + gauge "UNKNOWN"; semua dari kode |
| S5 Score | HyperFrames | Gauge busur animasi + breakdown bar; angka presisi, jarum bergerak |
| S6 Memo | HyperFrames + screenshot memo nyata | Visualnya adalah dokumen asli (1280x720); HyperFrames hanya menganimasikan tampil/sorot |
| S7 Closing | HyperFrames | Perintah run diketik animasi + kartu info; konsisten dengan sistem desain video |

Mesin yang TIDAK dipakai dan kenapa:
- lemo-opuscar: pelat painted sinematik, tidak presisi untuk angka, gauge, dan teks terminal yang harus sama persis dengan memo; menambah pipeline render kedua tanpa manfaat untuk film data ini.
- Remotion: kemampuan sama dengan HyperFrames untuk film ini, tapi scaffold npm 337 paket + boilerplate React lebih berat; HyperFrames satu file HTML lebih cepat diiterasi per scene dan sudah terbukti deterministik di VM ini.
- effectcraft: alpha; authoring .ecproj JSON lebih lambat untuk scene padat teks/data; tidak ada keunggulan untuk film ini.
- huashu-motion: tool film launch 30 detik, bukan alat cerita data multi-scene.
- PIL-teks (v1): DITOLAK user; tidak dipakai sebagai isi utama. Satu-satunya teks statis adalah label langkah singkat + angka nyata; yang berbicara adalah visualnya.

## Adegan

### S1 INTRO (0:00-0:20, 20 dtk)
Visual: latar gelap; garis harga animasi menggambar dirinya sendiri melintasi layar; tiga kartu token (SOL $59.40, QTC $34.50, JUP $0.20) melayang masuk; satu kartu bertanda "?" merah berkedip; judul kinetik "Token Due-Diligence Agent" + sub "Long-tail Solana tokens, checked before you trust them."
Label layar: "THE PROBLEM"
VO seg1.

### S2 LANGKAH 1 - INPUT (0:20-0:40, 20 dtk)
Visual: kolom input; "SOL" terketik huruf per huruf; kartu SOL muncul (Solana, $59.40, mcap $35.28B). Lalu alamat mint terketik (Bn9o...68T8, terpotong) dan kartu QTC muncul (Quantus, $34.50, mcap $13.34M).
Label layar: "STEP 1 - INPUT"
VO seg2.

### S3 LANGKAH 2 - AGENT PANGGIL COINGECKO API (0:40-1:05, 25 dtk)
Visual: diagram alir animasi: kotak AGENT -> panah berdenyut -> kotak COINGECKO API -> paket data (price, market_chart, comparables) mengalir kembali; chip endpoint muncul (/coins/{id}, /coins/{id}/market_chart, /coins/markets, Solana RPC getAccountInfo). Lalu jendela terminal: baris stdout ASLI run SOL muncul berurutan (verbatim dari evidence/runs/sol-stdout.txt), kursor berkedip.
Label layar: "STEP 2 - AGENT CALLS THE API"
VO seg3.

### S4 LANGKAH 3 - PEMERIKSAAN (1:05-1:35, 30 dtk)
Visual: empat kartu cek muncul berurutan:
1. Mint authority: gembok hijau + centang untuk SOL (renounced); untuk QTC gembok MERAH berdenyut + label "LIVE" dan alamat authority terpotong.
2. Freeze authority: centang hijau (renounced) untuk keduanya.
3. Likuiditas: chart range 30 hari SOL (band low $53.95 - high $89.61, titik start $89.21 dan end $59.43) + label "-33.39% in 30 days".
4. Holder concentration: gauge "UNKNOWN" (0/15) + label jujur "not available, not invented".
Label layar: "STEP 3 - FIVE CHECKS"
VO seg4.

### S5 LANGKAH 4 - SKOR (1:35-1:55, 20 dtk)
Visual: gauge busur 0-100; jarum menyapu ke 70/100 SOL (amber, CAUTION) dengan breakdown bar animasi (30/30, 10/25, 0/15, 15/15, 15/15); lalu gauge QTC menyapu ke 55/100 (15/30, 10/25, 0/15, 15/15, 15/15). Pita band: GO 85-100 hijau, CAUTION 55-84 amber, BLOCK <55 merah.
Label layar: "STEP 4 - SCORE"
VO seg5.

### S6 LANGKAH 5 - MEMO JADI (1:55-2:20, 25 dtk)
Visual: screenshot memo SOL asli tampil fullscreen, lalu sorot animasi pada baris "DECISION: CAUTION" dan "Score: 70 / 100"; ganti ke screenshot memo QTC dengan sorot pada "Score: 55 / 100" dan "mint authority LIVE".
Label layar: "STEP 5 - THE MEMO"
VO seg6.

### S7 PENUTUP (2:20-2:50, 30 dtk)
Visual: perintah `pip install -r requirements.txt` lalu `python -m agent SOL` terketik dan "dijalankan" (output singkat: CAUTION 70/100); kartu "Free demo key unlocks onchain endpoints, no code change"; kartu batasan jujur (onchain 401, cap 84); judul penutup + "Data provided by CoinGecko. Research, not financial advice."
Label layar: "RUN IT YOURSELF"
VO seg7.

## Desain sistem (konsisten semua scene)

- Latar: #0b0e14; teks: #ffffff; redup: #94a3b8; aksen cyan: #22d3ee; hijau: #22c55e; amber CAUTION: #f59e0b; merah warning: #ef4444.
- Label langkah: kiri atas, huruf kapital kecil, cyan.
- Progress bar: bawah layar, terisi sesuai waktu (satu bar per scene, berlanjut antar scene).
- Font: sans-serif sistem (tanpa fetch font eksternal).
- Semua animasi fungsi waktu timeline (GSAP paused); tanpa random, tanpa Date.now, tanpa fetch jaringan.

## Verifikasi (sebelum serah)

- ffprobe: durasi <= 180 dtk, 1280x720, H.264, ada audio stream VO.
- Extract 6+ frame (satu per langkah + intro) dan baca: tiap frame menunjukkan proses visual langkahnya, angka cocok dengan data.json, 0 em dash.
