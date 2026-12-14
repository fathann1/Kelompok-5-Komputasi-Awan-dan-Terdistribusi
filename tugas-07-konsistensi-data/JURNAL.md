# Jurnal Proses — Tugas 7

## [diskusi 1] — Memahami kasus dan pembagian tugas
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka / online]**
- Poin diskusi:
  - Masalah FoodGo: pelanggan top-up di Jakarta, lalu pesanan di Bandung ditolak karena replikasi lambat.
  - Menghubungkan dengan Tugas 2: arsitektur kita memang menerima data *eventually consistent* sebagai trade-off. Tugas ini menunjukkan kapan trade-off itu **tidak** boleh diterima.
  - Skeleton `src/replica_simulation.py` tidak ada di repo, sehingga simulasi dibuat dari awal.
- Pembagian tugas:
  - **[nama]** → analisis pemilihan model konsistensi.
  - **[nama]** → usulan solusi Read-Your-Writes.
  - **[nama]** → sequence diagram (tanpa solusi dan dengan solusi).
  - **[nama]** → simulasi dan skenario tambahan.

## Diskusi pemilihan model konsistensi
- Argumen yang dipertimbangkan:
  - **Cukup eventual:** replikasi pada akhirnya sampai, jadi saldo juga akan benar. Argumen ini ditolak karena keputusan (menolak pesanan) sudah diambil **sebelum** data konsisten, dan keputusan itu tidak bisa dibatalkan begitu saja. Simulasi skenario 1 membuktikannya: replikasi tiba di t = 2 s, tetapi pesanan sudah ditolak di t = 0,5 s.
  - **Sequential penuh:** aman, tetapi setiap baca saldo ikut menunggu replikasi antar kota, dan jika satu wilayah putus, semua baca berhenti. Terlalu mahal karena masalahnya hanya dialami pelanggan yang baru menulis.
  - **Dipisah per operasi:** tulisan saldo diurutkan di satu home region (mencegah *double spending*), sedangkan baca memakai eventual + Read-Your-Writes.
  - **[tulis argumen atau perdebatan lain yang muncul di kelompok]**
- Kesimpulan akhir dan alasan: **tulisan saldo sequential per akun (home region), baca saldo eventual + Read-Your-Writes dengan session token versi.** Alasannya, kesalahan pada saldo berarti uang dan kepercayaan pelanggan, tetapi jaminan kuat hanya dibutuhkan oleh pelanggan yang baru menulis, sehingga biaya tunggu tidak dibebankan ke semua orang.

## [diskusi 2] — Sequence diagram dan skenario tambahan
- Peserta: Gusti Rifan, Gde Andika Ananta Putra, Dyandra Alifyan Nugroho, Muhammad Rajwa Al Fathan Koessaputra.
- Media: **[tatap muka / online]**
- Poin diskusi:
  - Titik kegagalan ditandai kotak merah (Bandung membaca data basi) dan titik perbaikan kotak hijau (cek token versi), supaya keduanya langsung terlihat di diagram.
  - Diagram dengan solusi memakai blok `alt` untuk dua kemungkinan: replikasi tiba tepat waktu, atau baca diteruskan ke Jakarta.
  - Skenario tambahan dipilih **posisi kurir di peta** karena jawabannya berbeda dari kasus saldo (eventual + Monotonic Reads), sehingga menunjukkan bahwa model dipilih berdasarkan dampak, bukan selalu yang paling kuat.

## Simulasi
Output lengkap ada di `bukti/output_simulasi.txt`. Delay replikasi Jakarta → Bandung disimulasikan 2 detik, dan pesanan dibuat 0,5 detik setelah top-up.

| Skenario | Saldo terbaca di Bandung | Hasil |
|---|---|---|
| Naif (eventual murni) | Rp20.000 (versi 1) | Pesanan **ditolak** |
| Read-Your-Writes, tunggu replikasi | Rp70.000 (versi 2), setelah menunggu 1,5 s | Pesanan **diterima** |
| Read-Your-Writes, batas 0,5 s lalu ke Jakarta | Rp70.000 (versi 2), dari Jakarta | Pesanan **diterima** |

- Catatan: simulasi hanya mencakup **pembacaan** saldo saat memesan. Pemotongan saldo ke home region digambarkan di sequence diagram, tetapi tidak disimulasikan.
- Kendala: **[isi kendala yang benar-benar ditemui saat menjalankan atau memahami simulasi]**

## Review Silang
* **[nama] mengomentari bagian [nama] (pemilihan model konsistensi):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (usulan Read-Your-Writes):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (sequence diagram):**
  **[isi komentar]**

* **[nama] mengomentari bagian [nama] (simulasi & skenario tambahan):**
  **[isi komentar]**

## Log Penggunaan AI (Level 2)

> Wajib diisi sesuai kebijakan Level 2 di [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Tulis "Tidak memakai AI" pada baris pertama jika memang tidak dipakai. Hanya untuk brainstorming ide/outline — bukan untuk kode/analisis/teks akhir.

| Tanggal | Tool AI | Prompt yang diberikan | Ringkasan saran/ide AI | Bagaimana diolah jadi tulisan/kode sendiri |
|---|---|---|---|---|
| 2026-12-14 | Claude Code | Meminta bantuan mengerjakan Tugas 7 (skeleton `src/replica_simulation.py` tidak tersedia di repo; penggunaan AI atas izin dosen) | Membuat simulasi replikasi dan Read-Your-Writes, menjalankannya, serta menyusun draf analisis model konsistensi, usulan solusi, 2 sequence diagram, skenario tambahan, dan kerangka jurnal | **[...]** |
