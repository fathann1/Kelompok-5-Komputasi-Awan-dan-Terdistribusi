# Jurnal Proses — Tugas 3

## [diskusi 1] — Memahami studi kasus dan pembagian tugas
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka]**
- Poin diskusi:
  - Membaca ulang studi kasus: server FoodGo membuat satu proses OS baru (`fork()`) untuk setiap pesanan. Setiap proses membawa ruang memori dan interpreter sendiri, jadi 100 pesanan bersamaan berarti 100 salinan overhead dan memori server habis.
  - Menghubungkan dengan Tugas 2: Service Pesanan di arsitektur baru harus bisa menerima banyak pesanan sekaligus tanpa membuat satu proses per pesanan.
  - Menyepakati bahwa program harus menunjukkan dua hal: pemrosesan konkuren dengan thread, dan race condition yang muncul lalu diperbaiki.
- Opsi cara memproses pesanan yang dipertimbangkan:
  - **Sekuensial:** pesanan diproses satu per satu. Aman dari race condition, tetapi pesanan ke-100 harus menunggu 99 pesanan sebelumnya. Tidak memenuhi syarat konkuren.
  - **Multiprocessing (satu proses per pesanan):** ini justru masalah awal FoodGo. Setiap proses punya memori sendiri, sehingga boros resource.
  - **Multithreading (satu thread per pesanan di satu proses):** thread berbagi memori yang sama dan hanya butuh stack kecil. Risikonya, data bersama bisa rusak (race condition) jika tidak disinkronkan.
- Pembagian tugas:
  - Gusti → implementasi worker dan simulasi thread (`src/order_simulator.py`).
  - Andika → percobaan tanpa/dengan lock dan pengumpulan bukti (log + screenshot).
  - Dyandra → Dockerfile, build image, dan bukti container jalan.
  - Fathan → analisis di README (kenapa threading, kenapa container).

## Kenapa akhirnya pilih multithreading + Lock
- Beban kerja memproses pesanan didominasi menunggu I/O (database, payment, notifikasi). Selama menunggu I/O, GIL Python dilepas, sehingga thread tetap berjalan konkuren secara efektif.
- Thread hidup di satu proses dan berbagi heap, jadi jauh lebih hemat memori dibanding satu proses OS per pesanan. Ini langsung menjawab masalah "server boros resource".
- Konsekuensi berbagi memori adalah race condition pada data bersama (`counter`). Hal ini ditangani dengan threading.Lock() yang membungkus operasi baca–proses–tulis. Hasilnya benar, tetapi lock yang terlalu besar mengurangi konkurensi (lihat evaluasi di bawah).
- Multiprocessing baru layak dipakai jika pekerjaannya berat di CPU, dan itu tidak berlaku untuk kasus ini.

## [diskusi 2] — Implementasi dan percobaan race condition
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka]**
- Poin diskusi:
  - Satu thread mewakili satu pesanan, 100 thread dijalankan bersamaan, dan setiap thread menambah `counter` pesanan yang diproses.
  - Program dibuat menjalankan dua skenario dalam sekali run (tanpa lock lalu dengan lock) supaya perbandingannya ada di satu output.
  - Baca–proses–tulis dipisah, dengan waktu proses (`sleep` 1 ms) di antaranya, supaya celah race terlihat jelas dan mewakili kondisi nyata (proses pesanan butuh waktu). Dengan `counter += 1` biasa, operasi terlalu singkat untuk disela thread lain sehingga race condition jarang atau tidak muncul.
  - Kendala saat menulis kode: `with lock:` saat ini membungkus baca, `sleep`, dan tulis sekaligus. Hasilnya benar (100 dari 100), tetapi pesanan diproses bergiliran sehingga waktu naik dari ±0,013 s menjadi ±0,16 s dan konkurensinya hilang. Ini dicatat sebagai bahan evaluasi, dan lock yang lebih kecil (hanya `counter += 1` di dalam lock) menjadi perbaikan yang bisa dicoba.

### Percobaan tanpa Lock
Program dijalankan dengan `python src/order_simulator.py` (Python 3.12). Log 3 kali percobaan (lokal):

```
Pakai lock: False | Pesanan diproses: 8 dari 100 | waktu 0.013 s
Pakai lock: False | Pesanan diproses: 8 dari 100 | waktu 0.013 s
Pakai lock: False | Pesanan diproses: 7 dari 100 | waktu 0.013 s
```

- Hasil: hanya **7–8 dari 100** pesanan tercatat, dan angkanya berubah-ubah di setiap run.
- Penyebab: setiap worker menjalankan tiga langkah, yaitu baca `counter`, proses pesanan (`sleep` 1 ms), lalu tulis `nilai + 1`. Ketiga langkah ini tidak atomik. Selama satu thread tidur, thread lain ikut membaca nilai `counter` lama yang sama. Akibatnya banyak thread menulis angka yang sama dan saling menimpa (*lost update*).
- Kenapa tidak konsisten: hasilnya bergantung pada urutan penjadwalan thread oleh OS, dan urutan itu berbeda di setiap run.

### Percobaan dengan Lock
```
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.164 s
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.165 s
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.159 s
```

- Hasil: **100 dari 100**, konsisten di setiap run.
- `with lock:` menjadikan baca–proses–tulis sebagai *critical section*. Hanya satu thread yang boleh masuk dalam satu waktu, dan thread lain menunggu sampai lock dilepas.
- Harganya: waktu naik dari ±0,013 s menjadi ±0,16 s karena bagian kritis dijalankan bergiliran. Pelajarannya, critical section sebaiknya sekecil mungkin, cukup bagian yang mengubah data bersama.

### Ringkasan perbandingan
| Skenario | Pesanan tercatat | Konsisten? | Waktu rata-rata |
|---|---|---|---|
| Tanpa lock | 7–8 dari 100 | Tidak | ±0,013 s |
| Dengan `threading.Lock()` | 100 dari 100 | Ya | ±0,16 s |

Bukti: `bukti/log_tanpa_vs_dengan_lock.txt`, `bukti/Tanpa_Lock.png`, `bukti/tanpa_lock1.png`, `bukti/pake_lock.png`.

## [diskusi 3] — Kontainerisasi dengan Docker
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka]**
- Poin diskusi:
  - Memilih base image `python:3.12-slim` agar versi Python sama dengan yang dipakai saat percobaan lokal, dan image tetap kecil.
  - `requirements.txt` dibiarkan kosong karena program hanya memakai standard library. Baris `pip install` tetap dipertahankan supaya mudah jika nanti ada dependency.
  - `CMD` memakai `python -u` supaya output `print` tidak tertahan di buffer dan langsung muncul di `docker logs`.
  - Membandingkan container dengan VM: container berbagi kernel host dan tidak membawa OS penuh, sehingga tetap sejalan dengan tujuan menghemat resource server.

### Eksekusi di Docker
Image di-build dengan `docker build -t foodgo-order-sim .` lalu dijalankan dengan `docker run --rm foodgo-order-sim` (Docker 29.10.1). Log 3 kali run (lengkap di `bukti/log_docker.txt`):

```
Pakai lock: False | Pesanan diproses: 13 dari 100 | waktu 0.017 s
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.116 s
Pakai lock: False | Pesanan diproses: 14 dari 100 | waktu 0.018 s
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.121 s
Pakai lock: False | Pesanan diproses: 12 dari 100 | waktu 0.015 s
Pakai lock: True | Pesanan diproses: 100 dari 100 | waktu 0.118 s
```

Perilakunya sama seperti tanpa Docker: tanpa lock hasilnya salah dan berubah-ubah, dengan lock selalu 100. Angka tanpa lock sedikit berbeda (12–14 vs 7–8) kemungkinan karena penjadwalan thread di Linux dalam container berbeda dari Windows

### Kendala Docker
| Kendala | Penyebab | Solusi |
|---|---|---|
| Jumlah pesanan tanpa lock di Docker (12–14 dari 100) berbeda dari run lokal (7–8 dari 100) | Kemungkinan penjadwalan thread di Linux (container) berbeda dari Windows. Ini dugaan, belum diuji di Linux lokal | Bukan bug. Race condition memang bergantung pada penjadwalan, dan dengan lock hasilnya tetap 100 dari 100 di kedua lingkungan |
| Output tidak langsung muncul di log container | `print` di-buffer saat tidak berjalan di terminal interaktif | `CMD` memakai `python -u` |

## Revisi Program
| Versi | Perubahan | Alasan |
|---|---|---|
| v1 → v2 | | v1 → v2 | Memisahkan baca–proses–tulis dan menambah `sleep` 1 ms di antaranya | Dengan `counter += 1` biasa, race condition jarang muncul, dan `sleep` mewakili waktu proses pesanan yang nyata |
| v2 → v3 | Program menjalankan skenario tanpa lock lalu dengan lock sekaligus dalam satu run | Perbandingan kedua skenario muncul dalam satu output |

## Review Silang

* **Muhammad Rajwa Al Fathan Koessaputra mengomentari bagian Gusti Rifan (implementasi thread):**
  Pemisahan baca-proses-tulis dengan `sleep` 1 ms membuat race condition terlihat jelas, dan alasannya masuk akal karena mewakili waktu proses pesanan. Satu thread per pesanan juga sesuai dengan studi kasus. Saran: coba `ThreadPoolExecutor` dengan jumlah worker terbatas. Di server sungguhan, 1000 pesanan sebaiknya tidak membuat 1000 thread, dan ini tetap sejalan dengan tujuan menghemat resource.

* **Gusti Rifan mengomentari bagian Gde Andika Ananta Putra (bukti race condition & lock):**
  Bukti sudah kuat: tiga kali run per skenario, angka tanpa lock berubah-ubah (7–8), dan penjelasan *lost update* tepat. Satu hal perlu diperjelas. Jurnal menyebut critical section sebaiknya sekecil mungkin, tetapi `with lock:` saat ini membungkus baca–proses–tulis termasuk `sleep`. Akibatnya semua thread berjalan bergiliran, dan waktu naik dari 0,013 s ke 0,16 s (kira-kira 100 × 1,6 ms). Jika `sleep` dipindah ke luar lock dan hanya `counter += 1` yang dikunci, hasil tetap 100 dan waktunya jauh lebih cepat. Itu bisa jadi perbandingan ketiga yang bagus.

* **Gde Andika Ananta Putra mengomentari bagian Dyandra Alifyan Nugroho (Dockerfile & container):**
  Pilihan `python:3.12-slim` tepat karena versinya sama dengan percobaan lokal dan ukurannya kecil. Alasan `python -u` juga masuk akal, dan perbandingan container dengan VM relevan dengan masalah resource di studi kasus. Saran: tambahkan `.dockerignore` (misalnya untuk `bukti/` dan `__pycache__`) dan pertimbangkan menjalankan program sebagai non-root user. Klaim bahwa perbedaan 12–14 vs 7–8 disebabkan penjadwalan Linux vs Windows masih berupa dugaan. Sebaiknya ditulis "kemungkinan", atau dibuktikan dengan menjalankan skrip lokal di Linux/WSL.

* **Dyandra Alifyan Nugroho mengomentari bagian Muhammad Rajwa Al Fathan Koessaputra (analisis README):**
  Argumen memilih multithreading sudah runtut: beban kerja I/O-bound, GIL dilepas saat menunggu, thread berbagi heap sehingga hemat memori, dan multiprocessing hanya cocok untuk beban CPU-bound. Ini menjawab masalah `fork()` per pesanan di FoodGo dan nyambung ke Tugas 2. Saran: tegaskan bahwa `sleep` di simulasi hanya mewakili I/O sungguhan (database, payment, notifikasi), dan sebutkan batasannya. Jika pekerjaan berubah menjadi CPU-bound, GIL akan menghambat dan multiprocessing perlu dipertimbangkan. Menambahkan satu angka atau perbandingan memori thread vs proses, sekalipun perkiraan, akan membuat argumen lebih meyakinkan.

## Log Penggunaan AI (Level 2)

| Tanggal | Tool AI | Prompt yang diberikan | Ringkasan saran/ide AI | Bagaimana diolah jadi tulisan/kode sendiri |
|---|---|---|---|---|
| 2026-12-13 | Claude Code | Meminta penjelasan mengenai konsep multithreading, race condition, penggunaan Lock, dan kontainerisasi Docker pada studi kasus FoodGo. | Memberikan gambaran konsep penggunaan thread, penyebab race condition, fungsi Lock, serta alasan penggunaan Docker untuk menjalankan aplikasi dalam lingkungan terisolasi. | Penjelasan digunakan sebagai referensi untuk memahami materi dan menentukan pendekatan pengerjaan tugas. Implementasi program, pengujian, pengumpulan bukti, dan analisis hasil disesuaikan berdasarkan hasil pengerjaan kelompok. |
| 2026-12-14 | Claude Code | Meminta bantuan menyusun outline jurnal proses Tugas 3 berdasarkan tahapan diskusi, implementasi, pengujian, dan evaluasi kelompok. | Memberikan saran mengenai struktur jurnal, urutan pembahasan, serta poin-poin penting yang perlu dicatat pada setiap tahap pengerjaan. | Outline digunakan sebagai panduan penyusunan jurnal. Isi akhir ditulis dan disesuaikan kembali berdasarkan diskusi, hasil pengujian, dan dokumentasi kelompok. |
