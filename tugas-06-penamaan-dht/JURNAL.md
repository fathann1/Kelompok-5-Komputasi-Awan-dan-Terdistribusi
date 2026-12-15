# Jurnal Proses — Tugas 6

## [diskusi 1] — Memahami Chord dan pembagian tugas
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka / online]**
- Poin diskusi:
  - Masalah FoodGo: IP kurir sering berubah, dan dibutuhkan pemetaan ID Kurir → IP tanpa server pusat.
  - Membandingkan tabel pusat, DNS, dan DHT. Tabel pusat menjadi single point of failure, DNS bermasalah dengan cache untuk IP yang sering berubah, sedangkan DHT menyebar tanggung jawab ke banyak node.
  - Skeleton `src/chord_simulation.py` tidak ada di repo, sehingga fungsi hash dan struktur ring juga harus dibuat sendiri.
- Pembagian tugas:
  - **[nama]** → hashing dan struktur ring (successor, predecessor, finger table).
  - **[nama]** → `find_successor` / `lookup`.
  - **[nama]** → `join` dan `leave`.
  - **[nama]** → diagram ring, penelusuran manual, dan analisis README.

## Implementasi find_successor
- Hal yang perlu diwaspadai, yaitu wrap-around: perbandingan interval biasa (`a < x <= b`) gagal untuk interval yang melewati 0. Contohnya, Node-A (40) bertanggung jawab atas (209, 40], yang mencakup 210–255 dan 0–40. Dengan perbandingan biasa, KURIR-002 (hash 6) tidak akan ditemukan pemiliknya. Karena itu dibuat fungsi `di_antara(x, a, b)` yang membedakan dua kasus. Jika `a < b`, interval normal. Jika tidak, interval melewati 0, sehingga `x > a or x <= b`. Fungsi ini dipakai di lookup, finger table, dan join.
- Kesalahan yang ditemui kelompok: **[tulis kesalahan yang benar-benar dialami, dan cara memperbaikinya]**
- Nama node pertama untuk uji join (Node-F, hash 88) dan leave (Node-C, hash 209) ternyata tidak memindahkan key apa pun, karena tidak ada kurir di interval mereka. Uji diganti ke Node-N (114) dan Node-E (65) supaya perpindahan key terlihat.

## Skenario join/leave
Output lengkap ada di `bukti/output_simulasi.txt`.

- **Join, Node-N (114) bergabung:**

  | Kurir (hash) | Sebelum | Sesudah |
  |---|---|---|
  | KURIR-007 (101) | Node-D (196) | **Node-N (114)** |
  | KURIR-008 (105) | Node-D (196) | **Node-N (114)** |
  | KURIR-003 (107) | Node-D (196) | **Node-N (114)** |
  | KURIR-006 (180) | Node-D (196) | Node-D (196), tetap |

  Hanya key di interval (89, 114] yang pindah. Node lain tidak terpengaruh.

- **Leave, Node-E (65) keluar:**

  | Kurir (hash) | Sebelum | Sesudah |
  |---|---|---|
  | KURIR-005 (43) | Node-E (65) | **Node-B (89)** |
  | KURIR-004 (53) | Node-E (65) | **Node-B (89)** |
  | KURIR-001 (65) | Node-E (65) | **Node-B (89)** |

  Successor Node-E (Node-B) mengambil alih semuanya, dan IP tidak ada yang hilang (dibuktikan oleh self-check di akhir program).

- **Tambahan, IP kurir berubah:** KURIR-003 pindah ke `172.16.9.88`. Update hanya dikirim ke Node-D (penanggung jawabnya), dan lookup berikutnya langsung mengembalikan IP baru.

## Review Silang
* **Muhammad Rajwa Al Fathan Koessaputra mengomentari bagian Gusti Rifan (hashing & struktur ring):**

  Penggunaan fungsi hash dan struktur ring sudah sesuai dengan konsep Chord. Pembagian successor, predecessor, dan finger table membantu setiap node mengetahui posisi node lain dalam jaringan. Penanganan wrap-around juga penting karena pencarian dalam ring tidak selalu berjalan secara berurutan dari ID kecil ke besar. Saran: tambahkan penjelasan atau contoh perhitungan hash agar proses pemetaan ID kurir dan node lebih mudah dipahami.

* **Gusti Rifan mengomentari bagian Gde Andika Ananta Putra (lookup):**

Fungsi find_successor dan lookup sudah sesuai dengan tujuan Chord, yaitu menemukan node yang bertanggung jawab atas suatu key tanpa harus menggunakan server pusat. Penanganan interval yang melewati angka 0 juga sudah diperhatikan sehingga key tetap bisa ditemukan meskipun terjadi wrap-around. Saran: tambahkan pengujian lookup untuk beberapa key yang berada di dekat batas ring agar hasil pencarian semakin meyakinkan.

* **Gde Andika Ananta Putra mengomentari bagian Dyandra Alifyan Nugroho (join & leave):**

  Proses join dan leave sudah menunjukkan bagaimana node dapat bergabung atau keluar dari ring tanpa harus mengatur ulang seluruh jaringan. Perpindahan key saat Node-N bergabung dan Node-E keluar juga terlihat dari hasil simulasi. Saran: tambahkan pengujian ketika beberapa node bergabung atau keluar secara berurutan untuk memastikan successor dan pembagian key tetap benar setelah perubahan struktur ring.

* **Dyandra Alifyan Nugroho mengomentari bagian Muhammad Rajwa Al Fathan Koessaputra (diagram & analisis):**

  Diagram ring dan penelusuran manual membantu memahami hubungan antar-node serta proses pencarian key dalam Chord. Analisis juga sudah dikaitkan dengan permasalahan FoodGo, khususnya kebutuhan pemetaan ID kurir ke IP tanpa bergantung pada satu server pusat. Saran: pastikan diagram menunjukkan perubahan posisi node sebelum dan sesudah join/leave agar perpindahan tanggung jawab key lebih mudah dilihat.

## Log Penggunaan AI (Level 2)

> Wajib diisi sesuai kebijakan Level 2 di [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Tulis "Tidak memakai AI" pada baris pertama jika memang tidak dipakai. Hanya untuk brainstorming ide/outline — bukan untuk kode/analisis/teks akhir.

| Tanggal | Tool AI | Prompt yang diberikan | Ringkasan saran/ide AI | Bagaimana diolah jadi tulisan/kode sendiri |
|---|---|---|---|---|
| 2026-12-14 | Claude | Meminta penjelasan mengenai konsep Chord DHT, hashing, struktur ring, finger table, lookup, join, dan leave, serta gambaran tahapan pengerjaan Tugas 6. | Memberikan gambaran konsep Chord DHT, cara pemetaan ID ke node, mekanisme pencarian successor, serta proses penambahan dan penghapusan node dalam ring. | Saran AI digunakan sebagai referensi untuk memahami konsep dan menyusun rencana pengerjaan. Implementasi kode, pengujian simulasi, pembuatan diagram, penelusuran manual, dan analisis hasil disesuaikan berdasarkan diskusi serta pengerjaan kelompok. |
