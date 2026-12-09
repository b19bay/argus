# CoinGecko API maximization (8 Dec 2026)

Perintah user 8 Des 2026 ~12:28 WIB: pastiin dulu fungsi CoinGecko API
itu apa saja, terus maksimalkan penggunaannya. Dokumen ini hasil
Fase 1 (riset) + Fase 2 (implementasi) dari perintah itu.

Sumber riset: docs.coingecko.com "Endpoint Overview" (semua endpoint
Pro API, update 1 Des 2026) + halaman referensi per endpoint yang
dibaca 8 Des 2026 + uji live keyless dari VM ini (probe 22 endpoint,
`evidence/probe-2026-12-08.jsonl`). Bukan dari ingatan.

## Ringkasan: apa yang ditambahkan ke agent

Fitur baru yang jalan keyless sekarang:

- Trading venues (`/coins/{id}/tickers`): jumlah venue, top 5 by
  volume, trust score, median bid-ask spread, stale/anomaly, cost to
  move 2% (depth). Masuk ke skor likuiditas: tanpa reserve tapi
  listing di 3+ venue dengan spread median <= 1% naik dari 10 ke 15.
- Volatilitas 7 hari (`/coins/{id}/ohlc`): biggest single-day move,
  widest daily range, posisi harga di range 7 hari.
- Why did it move (`/coins/categories` + `/global` +
  `/search/trending` + `/coins/top_gainers_losers`): perubahan
  kategori 24h, perubahan market global 24h, BTC dominance, fear
  and greed, keanggotaan top gainers/losers, trending search, plus
  satu baris bacaan (moves with category / market / token-specific).
- Contract lookup (`/coins/solana/contract/{mint}`): alamat mint
  langsung jadi data coin lengkap + tickers embedded. Menggantikan
  `/coins/list` sebagai jalur utama untuk input alamat (1 call kecil
  vs download daftar besar).
- Comparables via megafilter: dicoba dulu (401 keyless, fallback
  otomatis ke `/coins/markets`), jadi kodenya siap saat ada kunci.
- Scout mode (`python -m agent --scout-new`): pool Solana terbaru
  dari `/onchain/networks/solana/new_pools`, jalan keyless (200),
  lengkap dengan alamat mint token untuk memo lanjutan.

Fitur baru yang kodenya siap tapi terkunci di balik kunci
(COINGECKO_API_KEY, demo key gratis atau Analyst dari form
hackathon):

- Supply trend 30 hari (`total_supply_chart` +
  `circulating_supply_chart`): pertumbuhan supply + cap skor baru
  (tumbuh >5% dalam 30 hari dengan mint authority live = cap 55).
- Supply breakdown (`/coins/{id}/supply_breakdown`): dompet
  non-circulating berlabel (team, timelock, treasury) + % supply.
- Top traders onchain: realized PnL, buy/sell counts.
- Pool liquidity events: add/remove di top pool (sinyal rug).
- Token OHLCV onchain: histori harga untuk token yang tidak
  terdaftar di CoinGecko (tanpa coin id).

## Tabel lengkap endpoint

Status live: hasil probe keyless 8 Des 2026 dari VM ini (22
endpoint, `evidence/probe-2026-12-08.jsonl`). "200" = jalan tanpa
kunci. "401" = butuh kunci. "tidak dites" = tidak dipanggil live;
status dari docs saja.

### Keluarga /coins (api.coingecko.com/api/v3)

| Endpoint | Fungsi | Plan (docs) | Live keyless | Dipakai agent untuk |
| --- | --- | --- | --- | --- |
| GET /ping | health check | keyless | 200 (lama) | tidak dipakai (tidak perlu) |
| GET /simple/price | harga by id | keyless | 200 | tidak dipakai (redundan dengan /coins/{id}) |
| GET /simple/token_price/{id} | harga by contract | keyless | 200 | tidak dipakai (redundan) |
| GET /simple/supported_vs_currencies | daftar mata uang | keyless | tidak dites | tidak dipakai |
| GET /search | cari coin/kategori | keyless | 200 | resolve ticker/nama ke coin id |
| GET /coins/list | semua coin + platform | keyless | 200 (lama) | fallback terakhir mint ke coin id |
| GET /coins/list/new | 200 coin terbaru listing | 401 keyless | 401 | tidak dipakai (respons tanpa data platform/chain; butuh 1 call per kandidat untuk cek chain) |
| GET /asset_platforms | daftar network | keyless | tidak dites | tidak dipakai (network id hardcoded solana) |
| GET /token_lists/{platform}/all.json | daftar token standar | keyless | tidak dites | tidak dipakai |
| GET /coins/markets | market list + filter kategori | keyless | 200 (lama) | fallback comparables |
| GET /coins/{id} | data coin lengkap | keyless | 200 | harga, mcap, FDV, volume, supply, kategori, link, mint |
| GET /coins/{id}/contract/{address} | coin by platform + mint | keyless | 200 | BARU: jalur utama input alamat + tickers embedded |
| GET /coins/{id}/tickers | tickers CEX + DEX | keyless | 200 | BARU: trading venues + spread + trust |
| GET /coins/{id}/history | data di tanggal tertentu | keyless | 200 | tidak dipakai (market_chart sudah mencakup) |
| GET /coins/top_gainers_losers | top 30 gainers/losers | 401 keyless | 401 | BARU: dicoba tiap run, dicatat (market context, siap kunci) |
| GET /coins/{id}/supply_breakdown | dompet non-circulating berlabel | 401 keyless | 401 | BARU: key-only |
| GET /coins/megafilter | filter coin by mcap/volume/FDV/kategori | 401 keyless | 401 | BARU: dicoba dulu, fallback ke /coins/markets |
| GET /coins/{id}/market_chart | histori harga/mcap/volume | keyless | 200 | perubahan 7/30 hari, high/low |
| GET /coins/{id}/market_chart/range | histori dalam range waktu | keyless | tidak dites | tidak dipakai (param days cukup) |
| GET /coins/{id}/contract/.../market_chart | chart by alamat | keyless | tidak dites | tidak dipakai (data sama dengan by id) |
| GET /coins/{id}/ohlc | candle OHLC | keyless | 200 | BARU: volatilitas 7 hari |
| GET /coins/{id}/ohlc/range | OHLC dalam range | keyless | tidak dites | tidak dipakai |
| GET /coins/{id}/circulating_supply_chart | histori circulating supply | 401 keyless | 401 | BARU: key-only |
| GET /coins/{id}/total_supply_chart | histori total supply | 401 keyless | 401 | BARU: key-only |
| GET /coins/categories/list | daftar id kategori | keyless | 200 (lama) | tidak dipakai (kategori dari /coins/{id}) |
| GET /coins/categories | kategori + market data | keyless | 200 | BARU: konteks kategori untuk why-did-it-move |
| GET /search/trending | trending search 24h | keyless | 200 | BARU: konteks trending |
| GET /global | data market global + fear/greed | keyless | 200 | BARU: konteks market |
| GET /global/market_cap_chart | histori mcap global | keyless | tidak dites | tidak dipakai |
| GET /global/decentralized_finance_defi | data DeFi global | keyless | tidak dites | tidak dipakai |
| GET /global/fear_and_greed_chart | histori fear/greed | keyless | tidak dites | tidak dipakai (nilai saat ini dari /global cukup) |
| GET /exchange_rates | kurs BTC | keyless | tidak dites | tidak dipakai |
| GET /exchanges... | data exchange | keyless | tidak dites | tidak dipakai (venue dari tickers) |
| GET /derivatives... | derivatif | - | tidak dites | tidak dipakai (di luar scope) |
| GET /nfts... | NFT | - | tidak dites | tidak dipakai (di luar scope) |
| GET /news, /insights | berita + insight | Pro (dugaan) | tidak dites | tidak dipakai (konten, bukan data skor) |
| GET /rwas... | real world assets | - | tidak dites | tidak dipakai (di luar scope) |
| GET /{entity}/public_treasury... | treasury publik | - | tidak dites | tidak dipakai (di luar scope) |
| GET /key | monitor pemakaian kunci | butuh kunci | tidak dites | tidak dipakai |

### Keluarga /onchain (GeckoTerminal)

| Endpoint | Fungsi | Plan (docs) | Live keyless | Dipakai agent untuk |
| --- | --- | --- | --- | --- |
| GET /onchain/networks | daftar network | 401 keyless | 401 | tidak dipakai (id hardcoded) |
| GET /onchain/networks/{n}/dexes | daftar DEX | 401 keyless | 401 | tidak dipakai |
| GET /onchain/simple/networks/{n}/token_price/{addr} | harga by alamat (batch 100 di Analyst+) | 401 keyless | 401 | tidak dipakai (token endpoint sudah memberi harga; batch baru berguna untuk multi-token) |
| GET /onchain/simple/token_price/multi | harga lintas network | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/search/pools | cari pool | 401 keyless | 401 (lama) | tidak dipakai |
| GET /onchain/networks/{n}/pools/{addr} | data pool | 401 keyless | 401 (lama) | tidak dipakai |
| GET /onchain/networks/{n}/pools/multi | batch pool | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/pools/{pool}/info | metadata pool | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/pools | top pool network | 401 keyless | 401 (lama) | tidak dipakai |
| GET /onchain/networks/{n}/dexes/{dex}/pools | top pool per DEX | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/pools | top pool per token | 401 keyless | 401 | gated probe (dicoba tiap run) |
| GET /onchain/pools/megafilter | filter pool | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/new_pools | pool terbaru semua network | 401 keyless | tidak dites | tidak dipakai (versi solana yang dipakai) |
| GET /onchain/networks/{n}/new_pools | pool terbaru per network | keyless | 200 | BARU: --scout-new |
| GET /onchain/networks/trending_pools | pool trending semua network | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/trending_pools | pool trending per network | 401 keyless | 401 (lama) | tidak dipakai |
| GET /onchain/pools/trending_search | pool trending search | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr} | data token onchain | fluktuatif | 200 lalu 401 (lama) | harga/FDV/reserve/volume onchain |
| GET /onchain/networks/{n}/tokens/multi | batch token | 401 keyless | 401 | tidak dipakai |
| GET /onchain/tokens/multi | batch token lintas network | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/info | Token Info, GT scores, authority | 401 keyless | 401 | gated probe (dicoba tiap run) |
| GET /onchain/tokens/info_recently_updated | 100 info token terbaru | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/pools/{pool}/ohlcv/{tf} | OHLCV pool | 401 keyless | 401 (lama) | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/ohlcv/{tf} | OHLCV token | 401 keyless | 401 | BARU: key-only, hanya token tanpa coin id |
| GET /onchain/networks/{n}/pools/{pool}/trades | trade per pool | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/pools/{pool}/trades/range | trade per pool dalam range | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/pools/{pool}/liquidity_events | add/remove likuiditas (Solana: PumpSwap + Meteora DAMM v2) | 401 keyless | tidak dites live (butuh alamat pool dari endpoint gated) | BARU: key-only, rantai dari top pool |
| GET /onchain/networks/{n}/tokens/{addr}/trades | trade per token | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/trades/range | trade per token dalam range | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/top_traders | top trader by PnL (beta, token dibuat setelah 1 Sep 2023, bukan stable/wrapped) | 401 keyless | 401 | BARU: key-only |
| GET /onchain/wallets/{addr}/balances | saldo token wallet | 401 keyless | tidak dites | tidak dipakai (fitur wallet, di luar scope memo) |
| GET /onchain/networks/{n}/wallets/{addr}/transfers | transfer wallet | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/wallets/{addr}/trades | trade wallet | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/wallets/{addr}/pnl | PnL wallet | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/networks/{n}/tokens/{addr}/top_holders | top holder | 401 keyless | 401 | gated probe (dicoba tiap run) |
| GET /onchain/networks/{n}/tokens/{addr}/holders_chart | riwayat jumlah holder | 401 keyless | 401 (lama) | tidak dipakai (top_holders sudah memberi distribusi; chart jumlah holder nilainya lebih rendah untuk memo) |
| GET /onchain/categories | kategori GeckoTerminal | 401 keyless | tidak dites | tidak dipakai |
| GET /onchain/categories/{id}/pools | pool per kategori | Analyst+ | tidak dites | tidak dipakai (dilarang: plan Analyst ke atas) |

## Peta gap: sudah dipakai vs baru vs terkunci

Sudah dipakai sebelum riset ini (7 endpoint + 3 gated probe):
/search, /coins/{id}, /coins/list, /coins/markets, /coins/{id}/market_chart,
/onchain/.../tokens/{address}, gated: /info, /top_holders, /pools.

Baru ditambahkan dan jalan keyless (7 endpoint + 1 mode):
/coins/{id}/contract/{address}, /coins/{id}/tickers, /coins/{id}/ohlc,
/coins/categories, /global, /search/trending,
/onchain/networks/solana/new_pools (--scout-new),
plus /coins/megafilter dan /coins/top_gainers_losers yang dicoba
tiap run dan fallback/dicatat saat 401.

Baru ditambahkan, kode siap, terkunci di balik kunci (8 endpoint):
supply_breakdown, total_supply_chart, circulating_supply_chart,
onchain token ohlcv, onchain top_traders, onchain pool
liquidity_events, plus rantai gated yang sudah ada (/info,
/top_holders, /pools).

Sengaja tidak dipakai (dengan alasan):
/simple/price dan /simple/token_price (redundan), /coins/{id}/history
(market_chart mencakup), /coins/list/new (tanpa data platform),
/coins/{id}/market_chart/range dan /ohlc/range (param days cukup),
/onchain wallets/* (fitur wallet, bukan memo token),
/onchain/categories/{id}/pools (Analyst+ saja),
/news dan /insights (konten narasi, bukan data skor),
/derivatives, /nfts, /rwas, treasury (di luar scope).

## Rate limit (verifikasi docs + live)

- Keyless: sekitar 5 call/menit per IP bersama (semua error ikut
  menghitung limit). Agent: maks 4 call/menit, jeda 15 detik,
  hormati Retry-After, cache per run.
- Demo key (gratis, akun CoinGecko): 100 call/menit, 10.000
  credits/bulan, histori 1 tahun.
- Analyst (form gratis hackathon, sampai 31 Des 2026): 500
  call/menit, 500.000 call, histori harian dari 2013.
- Histori keyless/Demo dibatasi 1 tahun ke belakang; Basic 2 tahun;
  Analyst ke atas dari 2013.

## Budget call per memo (sesudah maksimalisasi)

- Jalur ticker keyless: sampai 15 call CoinGecko + 2 RPC Solana
  (sekitar 3,5 menit pada pacing 15 detik).
- Jalur alamat keyless: sampai 13 call + 2 RPC (tickers dari
  contract lookup, tanpa call tickers terpisah).
- Dengan kunci: tambah 3 call supply (total sekitar 16-17 call)
  pada pacing 1 detik (sekitar 17 detik).
- Gated probe onchain (/info, /top_holders, /pools) tetap dicoba
  tiap run dan dicatat 401-nya. Endpoint supply yang baru
  (breakdown + 2 chart) TIDAK dicoba keyless: sudah terverifikasi
  401, jadi mencoba ulang tiap run hanya membakar budget IP bersama
  untuk jawaban yang sudah diketahui. Mereka dicoba hanya bila ada
  kunci.

## Yang masih butuh kunci Analyst (dan apa yang dibukanya)

Form akses gratis tutup 12 Des 2026 23:59 UTC. Dengan kunci itu,
tanpa ubah kode, agent mendapat: holder distribution nyata
(top_holders), Token Info + GT scores (/info), top pool per token
(/pools), supply trend 30 hari + cap 55, dompet berlabel
(supply_breakdown), top traders, pool liquidity events, OHLCV token
untuk token tak terdaftar, megafilter comparables se-band mcap,
top gainers/losers, dan 100 call/menit (Demo) atau 500 call/menit
(Analyst). Tanpa kunci, semua itu tercatat sebagai tidak tersedia
dengan alasannya di tiap memo, bukan dikarang.

## Perubahan skor (vs versi sebelumnya)

- Likuiditas: tanpa reserve tapi listing di 3+ venue dengan median
  spread <= 1% naik dari 10 ke 15 dari 25.
- Cap baru: total supply tumbuh >5% dalam 30 hari dengan mint
  authority live = cap 55 (butuh kunci, dari total_supply_chart).
- Comparables kini dari megafilter (kategori token sendiri + band
  mcap 0.2x-5x) dengan fallback ke /coins/markets saat 401.
  Kategori yang dipakai adalah peer group token yang sama dengan
  why-did-it-move: kategori pertama dalam urutan coin sendiri yang
  bukan label silang (ecosystem, launchpad, holdings, portfolio,
  index dilewati; mis. BONK pakai "Meme", bukan "BNB Chain
  Ecosystem"), dengan id asli dari /coins/categories (bukan nama
  yang di-slugify; "Layer 1 (L1)" id-nya "layer-1").
- Skor memo lama tetap valid; SOL yang dulu 70 bisa berubah
  beberapa poin karena venues boost (lihat memo baru di memos/).
