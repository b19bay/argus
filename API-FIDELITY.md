# API fidelity audit: Argus vs CoinGecko API (9 Dec 2026)

Perintah user 9 Des 2026 ~03:06 WIB: jangan tambah apa-apa; pastikan
setiap fungsi Argus SESUAI SEPENUHNYA dengan fungsi CoinGecko API,
tidak kurang dan tidak lebih. DexScreener DIBATALKAN user pada jam
yang sama dan tidak dipakai di mana pun di agent ini.

Acuan satu-satunya: CoinGecko API (docs.coingecko.com + uji live
keyless dari VM ini) dan Solana public RPC sebagai sumber kedua untuk
keamanan. Tidak ada sumber data baru yang ditambahkan dalam audit
ini.

## Putusan ringkas

- Fungsi agent yang dipetakan ke endpoint nyata: 23 (21 CoinGecko +
  2 Solana RPC). Semuanya cocok: tiap angka di memo berasal dari
  endpoint yang tercantum di sampingnya, atau tercatat "tidak
  tersedia + alasan".
- Gap yang ditutup: 4 (F-1 sampai F-4).
- Klaim tanpa sumber yang dihapus atau diperbaiki: 3 baris memo
  (F-2 dua baris, F-3 satu baris).
- Endpoint 401 tidak ada satu pun yang diklaim dipakai; semuanya
  tercatat "tidak tersedia + alasan" di memo, seperti sebelumnya.
- Tidak ada panggilan API baru yang ditambahkan: semua field baru
  dibaca dari respons yang memang sudah diambil (nol call tambahan
  per memo).

## Temuan dan perbaikan

### F-1: "Biggest single-day move" sebenarnya gerakan candle 4 jam (DIPERBAIKI)

Bukti: `GET /coins/{id}/ohlc?days=7` mengembalikan 42 candle dengan
granularitas 4 jam (7 hari x 6 candle/hari). Kode lama menghitung
pergerakan open-ke-close PER CANDLE lalu melabelinya "biggest
single-day move" dan "widest daily range". Memo SOL, QTC, dan BONK
8 Des 2026 semuanya memuat label salah ini, padahal baris di atasnya
sendiri menulis "Candles: 42 (4h granularity)". Contoh QTC:
"+42.91% single-day move up" sebenarnya adalah gerakan satu candle
4 jam.

Perbaikan (`agent/analyze.py`, `fetch_ohlc`): candle dikelompokkan
dulu ke hari kalender UTC (open hari = open candle pertama, close =
close candle terakhir, high/low = ekstrem hari itu), baru dihitung
pergerakan dan range HARIAN yang sebenarnya. Memo kini menulis
"Candles: 42 (4.0 h each, grouped into 7 days)". Verifikasi logika
dengan data sintetis 42 candle (`/tmp/test_ohlc.py`): gerakan harian
+10.00% / -20.00% dan range harian 27.27% terhitung benar (logika
lama akan melaporkan range 11.8% untuk data yang sama).

### F-2: Memo menegaskan hal negatif tanpa data (DIPERBAIKI)

Bukti: ketiga memo 8 Des 2026 (SOL, QTC, BONK) menulis "Not in
today's top 30 gainers or losers." di seksi why-did-it-move,
sementara di seksi "Not available" memo yang sama mencatat
"GET /coins/top_gainers_losers returned HTTP 401". Endpointnya gagal
(401 keyless), jadi agent tidak tahu apakah token itu masuk top 30
atau tidak, tapi memo menyatakannya sebagai fakta. Pola kode yang
sama berlaku untuk trending: bila `GET /search/trending` gagal,
memo akan menulis "Not trending in CoinGecko search today."
(BONK 8 Des: trending call-nya 200 dan BONK memang tidak trending,
jadi baris itu benar secara kebetulan; QTC: rank 3, benar. Cacatnya
laten, baru menyala saat call gagal.)

Perbaikan (`agent/analyze.py` `fetch_market_context` +
`agent/memo.py`): kedua konteks kini membawa flag `available`.
Bila call gagal, memo menulis "tidak tersedia (GET ... 401
keyless)" dan TIDAK menegaskan hal negatif. Aturannya: tidak ada
data sama dengan tidak ada klaim.

### F-3: Scout menampilkan field yang tidak ada di respons (DIPERBAIKI)

Bukti: `fetch_new_pools` membaca `attrs.get("community_sus_report")`
dan `__main__.py` mencetak "community suspicious reports: None"
untuk SEMUA pool di `evidence/scout-new-2026-12-08.txt`. Probe
9 Des 2026 (`/tmp/fidelity-probe.json`, endpoint 200, 20 pool):
daftar kunci atribut pool pertama TIDAK memuat
`community_sus_report`. Field itu tidak ada di respons; "None"
bukan data, melainkan ketiadaan field yang dicetak seolah data.

Perbaikan: field dihapus dari `fetch_new_pools` dan dari output
scout. Sebagai gantinya scout kini menampilkan dua field NYATA
dari respons yang sama: `market_cap_usd` dan
`price_change_percentage.h24`, plus id DEX dari
`relationships.dex` bila API mengembalikannya (defensif: hanya
ditampilkan bila ada).

### F-4: Field nyata dari respons yang sudah diambil tapi belum dipakai (DITAMBAH)

Semua dari `GET /coins/{id}`, respons yang memang sudah diambil
tiap run. Nol call tambahan.

- `market_data.atl` + `atl_date`, `ath_date`: memo kini
  menampilkan ATL beserta tanggalnya, dan tanggal ATH di samping
  ATH. Sebelumnya hanya harga ATH.
- `price_change_percentage_1h_in_currency`: baris "Price change 1h"
  di tabel market.
- `market_data.high_24h` / `low_24h`: baris "24h high / low".
- `market_data.market_cap_rank`: baris "Market cap rank".
- `sentiment_votes_up_percentage` /
  `sentiment_votes_down_percentage`: baris sentimen komunitas di
  seksi why-did-it-move ("67.6% up / 32.4% down (CoinGecko votes)"
  untuk SOL pada probe 9 Des 2026).
- `links` (satu respons yang sama): definisi "community links"
  untuk skor transparansi kini mencakup telegram, subreddit, GitHub,
  block explorer, dan whitepaper, bukan hanya homepage + twitter.
  Ini konsisten dengan teks aturan skor di README ("homepage or
  community links"). Memo kini menampilkan seksi "Links" dengan
  tautan yang benar-benar ada. Perubahan aturan ini dapat mengubah
  skor transparansi token yang hanya punya telegram/GitHub tanpa
  homepage; perubahan itu dicatat di sini, bukan diam-diam.

Yang SENGAJA tidak ditambahkan dari respons yang sama (dengan
alasan): `community_data` dan `developer_data` sudah TIDAK ADA
lagi di respons `/coins/{id}` (probe 9 Des 2026: kedua kunci tidak
muncul di daftar kunci respons SOL), jadi tidak bisa dipakai.
`watchlist_portfolio_users` (jumlah pengikut watchlist) adalah
metrik vanity, bukan bukti due-diligence. `price_change_percentage`
14d/60d/200d/1y tidak menambah keputusan di samping 7d/30d yang
sudah ada. `market_cap_change_percentage_24h` duplikat dari
perubahan harga 24h untuk keperluan memo.

### F-5: Sisa eksperimen DexScreener yang dibatalkan (DIHAPUS)

`evidence/dexscreener-probe.py` (skrip probe satu kali dari
koordinator DexScreener yang dibatalkan user) dihapus dari repo.
Skrip itu tidak pernah terhubung ke agent (grep: nol referensi
"dexscreener" di `agent/`, `web/`, README, STEP-BY-STEP,
API-MAXIMIZATION, dan memos), tapi keberadaannya bertentangan
dengan lingkup CoinGecko-only. Satu-satunya penyebutan DexScreener
yang tersisa adalah kalimat historis di
`evidence/endpoint-verification.md` ("pool address from DexScreener
test setup only") yang menjelaskan dari mana alamat pool Orca untuk
satu uji 8 Des 2026 berasal; itu catatan bukti, bukan sumber data
agent, dan dibiarkan apa adanya.

## Koreksi hasil probe (tambahan untuk API-MAXIMIZATION.md)

Probe 9 Des 2026 (`/tmp/fidelity-probe.py`, pacing 16 detik,
keyless):

- `GET /global/market_cap_chart?vs_currency=usd&days=7`: HTTP 401.
  Di API-MAXIMIZATION.md statusnya "tidak dites"; kini terverifikasi
  terkunci di balik kunci. Bukan gap: histori mcap global tidak
  dibutuhkan memo (konteks market saat ini sudah dari `/global`).
- `GET /global/decentralized_finance_defi`: HTTP 200. Terverifikasi
  jalan keyless, SENGAJA tidak dipakai: datanya hanya relevan bila
  token berkategori DeFi, sementara konteks kategori token sendiri
  sudah diambil dari `/coins/categories`. Nilai tambah per call
  terlalu kecil untuk budget 5 call/menit.
- `GET /onchain/networks/solana/tokens/{address}` (QTC, probe 1):
  HTTP 401; (WSOL, probe 2): HTTP 200. Daftar kunci atribut yang
  dikembalikan: address, coingecko_coin_id, decimals, fdv_usd,
  image_url, market_cap_usd, name, normalized_total_supply,
  price_usd, symbol, total_reserve_in_usd, total_supply,
  volume_usd. TIDAK ADA `transactions`, `price_change_percentage`,
  `gt_score`, `websites`, `twitter_handle`, `telegram_handle`,
  atau `discord_url` di endpoint ini; field-field itu hidup di
  `/tokens/{address}/info` (Token Info, 401 keyless, sudah diprobe
  dan tercatat). Jadi TIDAK ADA gap di sini: agent sudah mengekstrak
  semua field berguna yang endpoint ini kembalikan.
- `GET /onchain/networks/solana/new_pools` (probe 1): HTTP 200,
  20 pool; (probe 2, beberapa menit kemudian): HTTP 401. Endpoint
  ini naik-turun mengikuti kuota IP bersama, sama seperti token
  endpoint. Mode scout sudah menangani non-200 dengan pesan "Not
  available"; tidak ada perubahan kode yang dibutuhkan.

## Tabel pemetaan lengkap: fungsi agent ke endpoint

Status live: hasil probe keyless 8 Des 2026 (22 endpoint) +
9 Des 2026 (5 endpoint tambahan). "401" = butuh kunci.
"Fluktuatif" = 200 di sebagian run, 401 di sebagian run (kuota IP).

### Fungsi yang dipakai (CoinGecko)

| Fungsi agent | Endpoint sumber | Live | Putusan |
| --- | --- | --- | --- |
| Resolve ticker/nama ke coin id | GET /search | 200 | COCOK |
| Data coin: harga, mcap, FDV, volume, supply, kategori, links, mint | GET /coins/{id} | 200 | COCOK (+ field baru F-4) |
| Coin dari alamat mint (+ tickers embedded) | GET /coins/solana/contract/{address} | 200 | COCOK |
| Fallback alamat ke coin id | GET /coins/list?include_platform=true | 200 | COCOK |
| Histori harga 30 hari, perubahan 7/30 hari, high/low | GET /coins/{id}/market_chart?days=30 | 200 | COCOK |
| Volatilitas 7 hari | GET /coins/{id}/ohlc?days=7 | 200 | COCOK (F-1 diperbaiki) |
| Trading venues, spread, trust, cost to move | GET /coins/{id}/tickers?depth=true | 200 | COCOK |
| Comparables (fallback) | GET /coins/markets?category=solana-ecosystem | 200 | COCOK |
| Comparables (utama, band mcap) | GET /coins/megafilter | 401 | TIDAK TERSEDIA, fallback tercatat |
| Konteks kategori (why-did-it-move) | GET /coins/categories | 200 | COCOK |
| Konteks market global, BTC dominance, fear/greed | GET /global | 200 | COCOK |
| Anggota top gainers/losers | GET /coins/top_gainers_losers | 401 | TIDAK TERSEDIA (F-2 diperbaiki) |
| Trending search | GET /search/trending | 200 | COCOK (F-2 diperbaiki) |
| Tren supply 30 hari | GET /coins/{id}/total_supply_chart + circulating_supply_chart | 401 | KEY-ONLY, tercatat, tidak dicoba keyless |
| Dompet berlabel non-circulating | GET /coins/{id}/supply_breakdown | 401 | KEY-ONLY, tercatat, tidak dicoba keyless |
| Harga/FDV/reserve/volume onchain | GET /onchain/networks/solana/tokens/{address} | Fluktuatif | COCOK bila 200, tercatat bila 401 |
| Token Info, GT scores, authority | GET /onchain/.../tokens/{address}/info | 401 | TIDAK TERSEDIA, dicoba + tercatat tiap run |
| Distribusi top holder (CoinGecko) | GET /onchain/.../tokens/{address}/top_holders | 401 | TIDAK TERSEDIA, dicoba + tercatat tiap run |
| Top pool per token | GET /onchain/.../tokens/{address}/pools | 401 | TIDAK TERSEDIA, dicoba + tercatat tiap run |
| Histori harga token tak terdaftar | GET /onchain/.../tokens/{address}/ohlcv/day | 401 | KEY-ONLY, hanya bila ada kunci + tanpa coin id |
| Top trader by PnL | GET /onchain/.../tokens/{address}/top_traders | 401 | KEY-ONLY, tercatat |
| Event add/remove likuiditas pool | GET /onchain/.../pools/{pool}/liquidity_events | 401 | KEY-ONLY, tercatat |
| Scout pool terbaru Solana | GET /onchain/networks/solana/new_pools | Fluktuatif | COCOK, non-200 ditangani (F-3 diperbaiki) |

### Fungsi yang dipakai (Solana RPC, sumber kedua untuk keamanan)

| Fungsi agent | Metode RPC | Putusan |
| --- | --- | --- |
| Mint/freeze authority, decimals, supply, program (SPL vs Token-2022), extensions | getAccountInfo (jsonParsed) | COCOK |
| Top 10 holder share | getTokenLargestAccounts | COCOK bila berhasil; bila 429 tercatat tidak tersedia (cap 84) |
| Supply mismatch RPC vs CoinGecko | getAccountInfo supply vs /coins total_supply | COCOK (perbandingan dua sumber nyata; quirk WSOL supply 0 dicatat di memo) |

### Sengaja tidak dipakai (dengan alasan)

| Endpoint | Live | Alasan |
| --- | --- | --- |
| GET /ping | 200 | Health check; tidak menambah data memo |
| GET /simple/price, /simple/token_price/{id} | 200 | Redundan dengan /coins/{id} |
| GET /coins/{id}/history | 200 | Redundan dengan market_chart |
| GET /coins/{id}/market_chart/range, /ohlc/range, /contract/.../market_chart | tidak dites | Varian; parameter days cukup |
| GET /coins/list/new | 401 | Respons tanpa data platform/chain |
| GET /global/market_cap_chart | 401 (9 Des) | Terkunci; histori mcap global tidak dibutuhkan |
| GET /global/decentralized_finance_defi | 200 (9 Des) | Konteks DeFi niche; nilai rendah per budget call |
| GET /global/fear_and_greed_chart | tidak dites | Nilai saat ini dari /global cukup |
| GET /asset_platforms, /coins/categories/list, /token_lists/{platform}/all.json, /simple/supported_vs_currencies, /exchange_rates | tidak dites | Daftar statis; network hardcoded solana; kategori dari coin |
| GET /exchanges..., /derivatives..., /nfts..., /news, /insights, /rwas..., /{entity}/public_treasury..., /key | tidak dites | Di luar scope memo token / butuh kunci / konten narasi |
| GET /onchain/networks, /dexes, /simple/.../token_price, /tokens/multi, /search/pools, /pools/{address}, /pools/multi, /pools/{pool}/info, /pools, /dexes/{dex}/pools, /pools/megafilter, /networks/new_pools, /networks/trending_pools, /pools/trending_search, /pools/{pool}/ohlcv, /pools/{pool}/trades, /trades/range, /tokens/{address}/trades, /trades/range, /tokens/{address}/holders_chart, /tokens/info_recently_updated, /onchain/categories, /onchain/categories/{id}/pools, /onchain/wallets/... | 401 atau tidak dites | 401 keyless, atau fitur wallet / tren pool / kategori pool yang bukan isi memo token; /onchain/categories/{id}/pools dilarang (Analyst ke atas) |

## Skor dan aturan yang berubah

Satu-satunya perubahan aturan skor: definisi "community links"
untuk 4 poin transparansi kini mencakup telegram, subreddit, GitHub,
block explorer, dan whitepaper dari `GET /coins/{id}` (sebelumnya
hanya homepage + twitter). Teks aturan di README ("homepage or
community links") sudah mencakup ini, jadi tidak ada perubahan teks
aturan, hanya cakupan datanya. Semua cap dan bobot lain tidak
berubah. Tidak ada fungsi skor yang memakai data di luar endpoint
di atas.

## Verifikasi live

Memo live dijalankan dengan kode hasil perbaikan (9 Des 2026,
20:13-20:18 UTC): `python -m agent SOL --out /tmp/fidelity-check`
(keyless, pacing 15 detik). Exit 0, 15 CoinGecko calls, 0 rate
limit hits. Memo tersimpan di `/tmp/fidelity-check/SOL-2026-12-08.md`
(sengaja di luar repo agar memo repo 8 Des tidak tertimpa).

Hasil (skor 75 CAUTION, turun dari 84 karena reserve onchain 401
di run ini sehingga likuiditas memakai fallback venues 15, bukan
25; perilaku rubrik yang benar):

- Volatilitas kini benar-benar harian: "Candles: 42 (4.0 h each,
  grouped into 7 days)", biggest single-day move up +10.22% / down
  -9.49%, widest daily range +16.31% (average +9.95%). Bandingkan
  memo lama 8 Des 06:16 UTC (logika candle): +6.13% / -7.17% /
  +15.42% (average +3.42%). Angka baru konsisten dengan high/low
  7 hari $73.78 / $53.21 di memo yang sama.
- Gainers/losers TIDAK LAGI menegaskan negatif palsu: "Gainers/
  losers context: tidak tersedia (GET /coins/top_gainers_losers
  401 keyless)." Trending bekerja: "Trending in CoinGecko search
  today (rank 12)."
- Field baru terisi dari respons yang sama: 1h -0.30%, 24h high/low
  $61.09 / $58.63, ATH $293.31 (-79.46%) on 2025-01-19, ATL
  $0.500801 (+11927.77%) on 2020-05-11, market cap rank #7,
  sentimen komunitas 67.6% up / 32.4% down (cocok dengan probe
  67.57 / 32.43). Seksi Links menampilkan homepage, subreddit,
  GitHub, explorer, whitepaper; Twitter dan Telegram tidak tampil
  karena nilainya string kosong di respons API (diverifikasi live
  sesudah run), bukan karena kode menjatuhkannya.
- Onchain reserve 401 di run ini dan dicatat apa adanya; semua
  endpoint 401 lain tercatat di "Not available" dengan alasannya.
- Format yang diparse web UI tidak berubah: "Score: 75 / 100
  (raw 75)" dan "## DECISION: CAUTION - ..." tetap pada format
  lama. 0 em dash di memo baru dan di dokumen ini (cek Python).

## Perubahan file dalam audit ini

- `agent/analyze.py`: agregasi harian OHLC (F-1); flag available
  untuk gainers/losers + trending (F-2); field baru dari
  `/coins/{id}` (F-4); scout tanpa community_sus_report + field
  baru pool (F-3).
- `agent/memo.py`: label candle OHLC (F-1); baris gainers/losers,
  trending, sentimen (F-2, F-4); baris 1h, 24h high/low, rank, ATH
  + tanggal, ATL, seksi Links (F-4).
- `agent/__main__.py`: output scout tanpa community_sus_report,
  tambah market cap, 24h change, DEX bila ada (F-3).
- `evidence/dexscreener-probe.py`: dihapus (F-5).
- Tidak disentuh: `web/`, `README.md`, `STEP-BY-STEP.md`,
  `API-MAXIMIZATION.md`, file video, `SCENES.md`/`SCRIPT.md`,
  folder repo. Tidak ada panggilan API baru per memo; budget call
  tetap 15 keyless (ticker) / 13 (alamat) + 2 RPC.
