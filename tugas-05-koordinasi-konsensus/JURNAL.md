# Jurnal Proses — Tugas 5

## [diskusi 1] — Memahami Bully Algorithm dan pembagian tugas
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka / online]**
- Poin diskusi:
  - Masalah FoodGo: urutan pesanan berbeda antar server karena jam tidak sinkron, dan pesanan bisa diproses ganda. Solusinya, satu node menjadi leader yang mengelola antrean pusat.
  - Membandingkan Bully dan Raft: Bully lebih sederhana untuk disimulasikan, sedangkan Raft lebih aman untuk produksi. Tugas ini meminta Bully.
  - Skeleton `src/node.py` tidak ada di repo, sehingga bagian jaringan (socket, kirim/terima pesan) juga harus dibuat sendiri.
- Pembagian tugas:
  - **[nama]** → infrastruktur socket (`kirim`, `jalankan_server`).
  - **[nama]** → `on_message` dan `start_election`.
  - **[nama]** → `declare_leader` dan `monitor_leader`.
  - **[nama]** → pengujian 2 skenario, bukti, dan analisis README.

## Implementasi Bully
- Format pesan: satu baris JSON `{"type", "from"}` per koneksi TCP. Pengirim menunggu satu baris balasan, sehingga `OK` dan `ALIVE` bisa langsung dibaca sebagai balasan.
- Deteksi leader mati memakai heartbeat: setiap 2 detik node mengirim `PING` ke leader. Jika tidak ada balasan, election dimulai.
- Kendala yang ditemui saat pengujian:

| Kendala | Penyebab | Solusi |
|---|---|---|
| Baris log dari node yang sama tercampur dalam satu baris | Beberapa thread (server dan election) mencetak bersamaan | Fungsi `log` diberi lock sendiri |
| Node mencatat "tunggu COORDINATOR" padahal COORDINATOR sudah diterima | Di Windows, koneksi ke port node yang sudah mati butuh ±2 s sebelum gagal. Selama itu, COORDINATOR dari leader baru sudah datang | Setelah selesai mengirim ELECTION, node mengecek dulu apakah COORDINATOR sudah datang |
| **[isi kendala lain yang ditemui kelompok]** | **[...]** | **[...]** |

## Skenario 1: Start normal
- Node 1–5 dinyalakan berurutan dengan jeda 0,3 detik.
- **Leader yang terpilih: Node 5.**
- Log/observasi (`bukti/log_gabungan.txt`):
  - Node 1 hidup paling awal dan mengirim `ELECTION` ke Node 2–5. Node yang sudah hidup membalas `OK` lalu ikut election, sehingga election "naik" ke ID yang lebih tinggi.
  - Node 5 tidak punya node di atasnya, jadi langsung menyatakan diri leader. Semua node mencatat `leader sekarang Node 5`.
  - Jumlah pesan cukup banyak: 11 `ELECTION` dan 20 `COORDINATOR` diterima. Node 5 mem-broadcast `COORDINATOR` 5 kali karena setiap `ELECTION` yang diterimanya memicu election baru. Ini memperlihatkan langsung kelemahan Bully, yaitu boros pesan.

## Skenario 2: Leader dimatikan
- Node 5 dimatikan pada 22:20:49.864.
- **Leader baru yang terpilih: Node 4.**
- **Berapa lama sampai leader baru terdeteksi:**
  - Node 1 mendeteksi Node 5 mati pada 22:20:49.903, sekitar 0,04 s setelah dimatikan. Ini kebetulan, karena jadwal PING-nya jatuh tepat setelahnya. Dalam kasus terburuk, deteksi butuh hingga 2 s (satu interval heartbeat).
  - Node 4 menyatakan diri leader pada 22:20:51.928, sekitar **2 s** setelah deteksi. Sebagian besar waktu itu habis untuk menunggu koneksi ke Node 5 yang sudah mati gagal.
  - Total waktu tanpa leader: **±2,1 detik**. Selama itu antrean pesanan pusat FoodGo tidak punya pengelola.

```
[22:20:49.903] [Node 1] leader Node 5 tidak merespons PING -> leader dianggap mati
[22:20:49.918] [Node 4] mulai ELECTION -> kirim ke Node [5]
[22:20:51.928] [Node 4] tidak ada node lebih tinggi yang merespons -> SAYA LEADER, broadcast COORDINATOR
[22:20:51.929] [Node 1] terima COORDINATOR -> leader sekarang Node 4
[22:20:51.944] [Node 2] terima COORDINATOR -> leader sekarang Node 4
[22:20:51.945] [Node 3] terima COORDINATOR -> leader sekarang Node 4
```

### Uji tambahan (opsional)
- Node 5 dinyalakan lagi setelah Node 4 menjadi leader (`bukti/log_uji_tambahan_node5_hidup_lagi.txt`): Node 5 langsung memulai election, tidak ada node di atasnya, lalu mem-broadcast `COORDINATOR`. Dalam ±1 s semua node mencatat `leader sekarang Node 5`. Jadi Node 5 **merebut kembali** posisi leader ("bully"), walaupun Node 4 masih sehat.

## Review Silang
* **Muhammad Rajwa Al Fathan Koessaputra mengomentari bagian Gusti Rifan (infrastruktur socket):**
  Format pesan satu baris JSON {"type", "from"} per koneksi sederhana dan mudah dibaca. Pengirim yang menunggu satu baris balasan juga membuat OK dan ALIVE langsung bisa dipakai sebagai respons tanpa mekanisme tambahan. Penambahan lock pada fungsi log menyelesaikan masalah baris log yang tercampur antar thread, dan itu terlihat dari log gabungan yang rapi. Saran: timeout koneksi ke node yang mati (±2 s di Windows) sebaiknya dibuat eksplisit dan lebih pendek, misalnya 0,5 s, supaya jeda tanpa leader di skenario 2 bisa berkurang.

* **Gusti Rifan mengomentari bagian Gde Andika Ananta Putra (on_message & start_election):**
  Alurnya sesuai aturan Bully: ELECTION dibalas OK lalu node ikut election, dan COORDINATOR dari node ber-ID lebih kecil memicu election baru. Pengecekan apakah COORDINATOR sudah datang sebelum masuk mode menunggu menyelesaikan kasus log "tunggu COORDINATOR" yang keliru. Saran: pada skenario 1 ada 11 ELECTION. Node bisa diberi penanda "election sedang berjalan" supaya tidak memulai election baru untuk setiap ELECTION yang masuk. Ini mengurangi pesan tanpa mengubah hasilnya.

* **Gde Andika Ananta Putra mengomentari bagian Dyandra Alifyan Nugroho (declare_leader & monitor_leader):**
  declare_leader jelas: node mencatat dirinya sebagai leader lalu mem-broadcast COORDINATOR ke semua node. Heartbeat PING tiap 2 detik cukup masuk akal untuk simulasi dan hasilnya terlihat jelas di log skenario 2. Saran: monitor_leader sekarang menganggap leader mati setelah satu PING gagal. Di jaringan nyata ini bisa memicu election yang tidak perlu, jadi sebaiknya ada retry sekali sebelum menyatakan leader mati. Untuk simulasi localhost cara sekarang masih bisa diterima.

* **Dyandra Alifyan Nugroho mengomentari bagian Muhammad Rajwa Al Fathan Koessaputra (pengujian & analisis):**
  Tabel hasil skenario, timestamp, dan cuplikan log skenario 2 jelas, dan analisisnya dikaitkan ke masalah FoodGo, bukan definisi umum. Uji tambahan Node 5 hidup lagi mendukung argumen bahwa leader ditentukan ID, bukan kondisi node. Saran: tambahkan cuplikan log untuk skenario 1 supaya seimbang dengan skenario 2. Angka 11 ELECTION/20 COORDINATOR dan 6/3 perlu dicek ulang terhadap log_gabungan.txt dengan grep -c. Klaim split-brain sebaiknya diberi catatan bahwa itu kelemahan teoretis yang tidak teramati di simulasi localhost.

## Log Penggunaan AI (Level 2)

> Wajib diisi sesuai kebijakan Level 2 di [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Tulis "Tidak memakai AI" pada baris pertama jika memang tidak dipakai. Hanya untuk brainstorming ide/outline — bukan untuk kode/analisis/teks akhir.

| Tanggal | Tool AI | Prompt yang diberikan | Ringkasan saran/ide AI | Bagaimana diolah jadi tulisan/kode sendiri |
|---|---|---|---|---|
| 2026-12-14 | Claude Code | Meminta bantuan memahami konsep Bully Algorithm, mengidentifikasi kebutuhan implementasi ketika skeleton src/node.py tidak tersedia, serta meminta gambaran pembagian tugas dan tahapan pengujian. | Memberikan gambaran alur implementasi Bully Algorithm, kebutuhan komunikasi antar-node menggunakan socket TCP, mekanisme election, coordinator, heartbeat, serta ide skenario pengujian. | Saran AI digunakan sebagai referensi awal untuk memahami alur pengerjaan dan menyusun pembagian tugas. Implementasi kode, pengujian, pengamatan log, serta analisis hasil dilakukan dan disesuaikan sendiri oleh anggota kelompok. |
