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
* **[nama] mengomentari bagian [nama] (infrastruktur socket):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (on_message & start_election):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (declare_leader & monitor_leader):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (pengujian & analisis):**
  **[isi komentar]**

## Log Penggunaan AI (Level 2)

> Wajib diisi sesuai kebijakan Level 2 di [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Tulis "Tidak memakai AI" pada baris pertama jika memang tidak dipakai. Hanya untuk brainstorming ide/outline — bukan untuk kode/analisis/teks akhir.

| Tanggal | Tool AI | Prompt yang diberikan | Ringkasan saran/ide AI | Bagaimana diolah jadi tulisan/kode sendiri |
|---|---|---|---|---|
| 2026-12-14 | Claude Code | Meminta bantuan mengerjakan Tugas 5 (skeleton `src/node.py` tidak tersedia di repo; penggunaan AI untuk kode atas izin dosen) | Membuat `src/node.py` (socket dan Bully Algorithm), menjalankan 2 skenario uji, serta menyusun draf analisis README dan kerangka jurnal | **[...]** |
