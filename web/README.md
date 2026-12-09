# Argus Web UI

Satu halaman web untuk Argus: tempel ticker atau contract address (CA),
klik Cek, memo due-diligence muncul. Tanpa terminal, tanpa private key,
tanpa seed phrase.

## Menjalankan

Dari root repo:

```
python web/server.py
```

Lalu buka http://127.0.0.1:8080/ di browser.

Opsi:

```
python web/server.py --host 127.0.0.1 --port 8080
```

Server hanya memakai Python stdlib (http.server). Tidak ada dependensi
baru: requirements.txt tetap stdlib + requests.

## Alur pakai

1. Ketik ticker (contoh: SOL) atau tempel alamat mint Solana di kolom
   besar, lalu klik **Cek**. Atau tekan Enter.
2. Pengecekan berjalan di background dan halaman menampilkan progres
   (jumlah CoinGecko call + waktu berjalan). Tanpa kunci Analyst, satu
   memo memakan waktu sekitar 3-5 menit karena rate limit public API
   (maks 4 call per menit, jeda 15 detik antar call).
3. Hasil tampil di halaman: kartu token (harga, market cap, FDV, volume
   24 jam), gauge skor 0-100 + keputusan GO / CAUTION / BLOCK, lima
   kartu pemeriksaan (mint authority, freeze authority, likuiditas,
   holder, market), volatilitas 7 hari, kenapa harganya bergerak,
   likuiditas dan tempat dagang, pemeriksaan mint Solana, konsentrasi
   holder, perbandingan token sejenis, daftar data yang tidak tersedia
   beserta alasannya, memo lengkap, dan sumber tiap angka.
4. Klik **Scout pool baru** untuk melihat pool Solana terbaru dari
   CoinGecko new_pools. Setiap pool punya tombol **Cek token ini**
   yang langsung mengisi kolom input dengan alamat mint-nya.
5. Riwayat di bawah halaman menampilkan memo yang sudah dibuat (baca
   dari memos/). Klik satu memo untuk membacanya.

## Endpoint API

- `GET /` : halaman utama.
- `GET /api/health` : status server, versi, status kunci Analyst,
  jumlah memo tersimpan, dan apakah ada job yang berjalan.
- `POST /api/check` : body JSON `{"query": "SOL"}`. Mengembalikan
  `{"job_id": "...", "status": "running"}`. Satu pengecekan berjalan
  dalam satu waktu; permintaan kedua mendapat HTTP 409.
- `GET /api/job/<id>` : status job (`running`, `done`, `error`),
  jumlah call, dan hasil lengkap saat selesai.
- `POST /api/scout` : pool Solana terbaru, satu call CoinGecko.
- `GET /api/history` : daftar memo tersimpan beserta skor dan verdict.
- `GET /api/memo?file=NAMA.md` : isi satu memo tersimpan. Nama file
  divalidasi ketat (hanya file .md di dalam memos/).

## Desain

Palet cerah yang sama dengan video demo v3: latar krem #FFF9EF, panel
putih, aksen teal #0D9488, oranye #EA580C, ungu #7C3AED. Responsif,
teks besar terbaca. Semua teks UI bebas em dash.

## Kejujuran data

UI ini menampilkan data yang sama dengan agent CLI, dari fungsi yang
sama di agent/ (tidak ada duplikasi logika cek atau memo). Data yang
tidak tersedia ditulis "tidak tersedia" beserta alasannya, tidak
pernah dikarang. Setiap angka menampilkan sumbernya (CoinGecko atau
Solana RPC). Status kunci Analyst ditampilkan di header dan di hasil:
tanpa kunci, holder concentration dan endpoint onchain yang terkunci
tetap tidak tersedia, dan skor dibatasi 84 (tidak ada GO).

## Keamanan

- Input hanya ticker atau alamat mint publik. UI tidak pernah meminta
  private key, seed phrase, atau kredensial apa pun.
- Tidak ada secret yang disimpan atau di-commit. Kunci API (bila ada)
  hanya dibaca dari environment COINGECKO_API_KEY, seperti agent CLI.
- Endpoint /api/memo menolak path traversal: nama file harus cocok
  pola nama file .md dan tetap di dalam memos/.

## Baris untuk ditambahkan ke README utama

Parent: tambahkan bagian berikut ke README.md utama setelah bagian
Quick start (rename Argus sedang berjalan, jadi tambahkan setelah
rename selesai):

```
## Web UI

Tidak mau pakai terminal? Jalankan:

    python web/server.py

Lalu buka http://127.0.0.1:8080/. Tempel ticker atau contract address,
klik Cek, dan memo muncul di halaman. Detail lengkap di web/README.md.
```
