# Tugas 3 (Pekan 3) — Efisiensi Proses & Kontainer

**Materi terkait:** Threading, Virtualization, Containers.

## Studi Kasus

Server FoodGo boros sumber daya karena setiap permintaan pesanan masuk diproses sebagai **proses baru yang berat** (mis. `fork()` proses OS penuh per request). Saat 100 pesanan masuk bersamaan, server kehabisan memori karena tiap proses membawa overhead-nya sendiri.

## Tugas Kelompok

1. Implementasikan **simulasi pesanan masuk** di Python (`src/order_simulator.py`) yang memproses banyak pesanan **secara konkuren memakai multithreading** (bukan multiprocessing, bukan sekuensial biasa).
2. Program harus mensimulasikan **race condition yang sengaja dibuat lalu diperbaiki** — buktikan pemahaman kalian tentang `Lock`/sinkronisasi dengan cara:
   - Jalankan dulu versi TANPA lock, tunjukkan hasil counter yang salah (screenshot/log).
   - Perbaiki dengan `threading.Lock()`, tunjukkan hasil counter yang benar.
   - Tulis perbandingan ini di `JURNAL.md`.
3. Paketkan program ke dalam **Docker container** (`Dockerfile` disediakan skeleton-nya, lengkapi bagian yang kosong).
4. Jalankan container di laptop, buktikan program tetap berjalan benar di dalam container (screenshot/video di `bukti/`).

## Skeleton yang Disediakan

- `src/order_simulator.py` — kerangka program dengan `# TODO` di bagian logika inti (worker function, penggunaan lock, agregasi hasil). **Kalian wajib mengisi bagian TODO sendiri** — ini bagian penilaian utama.
- `requirements.txt` — kosong/minimal (program ini sengaja hanya pakai standard library Python, tidak perlu dependency eksternal).
- `Dockerfile` — kerangka dengan beberapa baris `# TODO`, lengkapi agar image bisa di-build dan dijalankan.

## Cara Menjalankan (Setelah Skeleton Dilengkapi)

Tanpa Docker (langsung di laptop, untuk debugging cepat):
```bash
cd tugas-03-multithreading-container
python3 src/order_simulator.py
```

Dengan Docker (wajib untuk submission akhir):
```bash
cd tugas-03-multithreading-container
docker build -t foodgo-order-sim .
docker run --rm foodgo-order-sim
```

## Struktur Submission

```
tugas-03-multithreading-container/
├── README.md          # Analisis: race condition, perbaikan, kenapa threading (bukan multiprocessing/proses OS)
├── JURNAL.md           # Log sebelum/sesudah lock, error yang ditemui saat build Docker
├── Dockerfile
├── requirements.txt
├── src/
│   └── order_simulator.py
└── bukti/              # Screenshot/video: hasil counter salah (tanpa lock), hasil benar (dengan lock), container jalan
```

## Rubrik Penilaian (Tugas 3)

| Komponen | Bobot | Kriteria |
|---|---|---|
| Implementasi multithreading benar | 30% | Worker benar-benar konkuren (bukan `time.sleep` yang menyamarkan sekuensial), pakai `threading` |
| Bukti race condition & perbaikan lock | 25% | Ada bukti nyata (log/screenshot) sebelum & sesudah, bukan cuma klaim di teks |
| Dockerfile & eksekusi container | 20% | Image ter-build, container jalan dan hasilkan output yang sama seperti tanpa Docker |
| Analisis (kenapa threading, bukan proses berat) | 15% | Mengaitkan balik ke masalah "server boros resource" di studi kasus |
| Proses & kontribusi kelompok | 10% | `JURNAL.md`, commit history |

## Batasan Penggunaan AI (Level 2)

Kebijakan **Level 2 (AI Assisted Idea Generation & Structuring)** berlaku — lihat [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Boleh bertanya ke AI soal opsi umum menangani race condition (mis. "apa saja cara sinkronisasi thread di Python"); **tidak boleh** meminta AI menuliskan isi bagian `# TODO` di `order_simulator.py`/`Dockerfile`. Catat pemakaian AI di "Log Penggunaan AI" pada `JURNAL.md`.

- Bagian `# TODO` di `order_simulator.py` dan `Dockerfile` sengaja dikosongkan — solusi yang identik persis antar kelompok (termasuk nama variabel, komentar) akan diperiksa lebih lanjut.
- `JURNAL.md` wajib menunjukkan bukti nyata percobaan **sebelum** (race condition muncul) dan **sesudah** (`Lock()` dipasang) — bukan cuma klaim tanpa data pembanding.

---

## Analisis Kelompok 5

### Hasil
| Skenario | Pesanan tercatat | Waktu |
|---|---|---|
| Tanpa lock | 7–8 dari 100 (berubah tiap run) | ±0,013 s |
| Dengan `threading.Lock()` | 100 dari 100 (konsisten) | ±0,16 s |

Detail log ada di `JURNAL.md`, screenshot di `bukti/`.

### Race condition dan perbaikannya
Semua thread berbagi satu variabel `counter`. Operasi `counter = counter + 1` yang diselingi waktu proses pesanan tidak atomik: beberapa thread membaca nilai lama yang sama, lalu saling menimpa saat menulis (*lost update*). `threading.Lock()` menjadikan baca–ubah–tulis sebagai *critical section* yang dijalankan bergantian, sehingga tidak ada update yang hilang. Harganya, bagian tersebut menjadi serial (lebih lambat), jadi lock hanya dipasang di bagian yang menyentuh data bersama.

### Kenapa threading, bukan proses OS per request
Masalah FoodGo: setiap pesanan memicu proses OS baru (`fork()`). Setiap proses membawa ruang memori sendiri, interpreter Python sendiri, dan biaya pembuatan/context switch yang besar. Dengan 100 pesanan bersamaan, berarti ada 100 salinan overhead itu, sehingga memori habis.

Thread berjalan di dalam **satu proses** dan berbagi heap serta interpreter yang sama. Tiap thread hanya butuh stack kecil, sehingga 100 pesanan cukup ditangani dengan 100 thread ringan di satu proses. Ini juga cocok dengan sifat beban kerjanya: memproses pesanan didominasi I/O (menunggu DB, payment, notifikasi). Saat I/O, GIL dilepas, jadi thread tetap berjalan konkuren secara efektif. Multiprocessing baru diperlukan untuk pekerjaan yang berat di CPU. Konsekuensi berbagi memori adalah risiko race condition, dan itu ditangani dengan `Lock`.

Untuk produksi, satu thread per request juga sebaiknya dibatasi memakai *thread pool* (mis. `concurrent.futures.ThreadPoolExecutor`) supaya lonjakan pesanan tidak membuat ribuan thread.

### Kenapa container
Container membungkus program beserta runtime Python yang sama (`python:3.12-slim`), sehingga hasilnya identik di laptop mana pun. Berbeda dengan VM, container berbagi kernel host dan tidak membawa OS penuh, sehingga tetap selaras dengan tujuan menghemat resource server.
