# Tugas 5 (Pekan 5) — Koordinasi & Konsensus

**Materi terkait:** Physical/Logical Clock, Election Algorithm (Bully/Raft).

## Studi Kasus

Terjadi konflik urutan waktu pada pesanan FoodGo (dua server mencatat urutan pesanan berbeda karena jam tidak sinkron), dan sistem membutuhkan satu **"Node Leader"** untuk mengelola antrean pesanan pusat agar tidak terjadi konflik pemrosesan ganda.

## Tugas Kelompok

Implementasikan simulasi **Bully Algorithm** untuk memilih leader di antara **5 node virtual** yang berjalan sebagai 5 proses Python terpisah di laptop yang sama (tiap node = satu proses di port berbeda, komunikasi lewat TCP socket di `localhost`).

Skeleton yang disediakan (`src/node.py`) sudah menangani bagian **infrastruktur jaringan** (membuka socket, menerima & mengirim pesan antar node) — bagian **algoritma Bully sendiri sengaja dikosongkan** (`# TODO`), karena itu inti pembelajaran tugas ini.

### Aturan Bully Algorithm yang harus diimplementasikan

1. Node yang mendeteksi leader tidak merespons (atau saat start pertama kali) mengirim pesan `ELECTION` ke semua node dengan ID **lebih besar** darinya.
2. Jika ada node ber-ID lebih besar yang merespons `OK`, node yang memulai election **berhenti mencalonkan diri** dan menunggu pesan `COORDINATOR`.
3. Jika **tidak ada** node ber-ID lebih besar yang merespons dalam batas waktu tertentu, node tersebut menjadi leader dan mem-broadcast `COORDINATOR` ke semua node lain.
4. Semua node mencatat siapa leader saat ini.

### Cara Menjalankan

Buka 5 terminal terpisah (satu per node):
```bash
python3 src/node.py --id 1 --port 5001 --peers 5002,5003,5004,5005
python3 src/node.py --id 2 --port 5002 --peers 5001,5003,5004,5005
python3 src/node.py --id 3 --port 5003 --peers 5001,5002,5004,5005
python3 src/node.py --id 4 --port 5004 --peers 5001,5002,5003,5005
python3 src/node.py --id 5 --port 5005 --peers 5001,5002,5003,5004
```

### Skenario Wajib Diuji & Dicatat

1. **Start normal**: nyalakan node 1–5 hampir bersamaan, catat siapa yang terpilih jadi leader (harusnya node ber-ID tertinggi, yaitu node 5).
2. **Leader mati**: matikan (Ctrl+C) proses node leader (node 5), amati node lain mendeteksi leader hilang dan memicu election baru. Catat leader baru yang terpilih (harusnya node 4).
3. Simpan log terminal (screenshot atau `> log_nodeX.txt` redirect) dari kedua skenario ke folder `bukti/`.

## Struktur Submission

```
tugas-05-koordinasi-konsensus/
├── README.md      # Analisis: kenapa perlu leader, kenapa Bully (vs Raft), hasil 2 skenario
├── JURNAL.md
├── src/
│   └── node.py
└── bukti/          # Log/screenshot skenario start normal & leader mati
```

## Rubrik Penilaian (Tugas 5)

| Komponen | Bobot | Kriteria |
|---|---|---|
| Implementasi Bully Algorithm benar | 35% | Election, OK, COORDINATOR message bekerja sesuai aturan algoritma |
| Bukti skenario leader mati → re-election | 30% | Log jelas menunjukkan leader baru terpilih otomatis |
| Analisis (kenapa perlu leader, trade-off Bully vs Raft) | 20% | Dikaitkan ke masalah urutan pesanan di skenario FoodGo |
| Proses & kontribusi kelompok | 15% | `JURNAL.md`, commit history |

## Batasan Penggunaan AI (Level 2)

Kebijakan **Level 2 (AI Assisted Idea Generation & Structuring)** berlaku — lihat [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Boleh bertanya ke AI tentang gambaran umum algoritma election; **tidak boleh** meminta AI menuliskan isi `# TODO` di `src/node.py` (logika `on_message`, `start_election`, `declare_leader`, `monitor_leader`). Catat pemakaian AI di "Log Penggunaan AI" pada `JURNAL.md`.

- `README.md` wajib menjelaskan kenapa Bully Algorithm selalu memilih node ber-ID tertinggi yang masih hidup, dan apa kelemahannya dibanding algoritma lain (mis. jumlah pesan yang dikirim saat election, single point of failure sebelum leader baru terpilih) — bukan sekadar definisi generik.

---

## Analisis Kelompok 5

### Cara kerja implementasi (`src/node.py`)
- Setiap node adalah satu proses Python dengan server TCP di port-nya sendiri. Pesan berupa satu baris JSON `{"type", "from"}`.
- **`start_election`**: kirim `ELECTION` ke semua node ber-ID lebih besar. Jika tidak ada yang membalas `OK`, node menjalankan `declare_leader`. Jika ada yang membalas, node berhenti mencalonkan diri dan menunggu `COORDINATOR` maksimal 5 detik. Jika tidak datang, election diulang.
- **`on_message`**: `ELECTION` dibalas `OK` lalu node ikut election. `COORDINATOR` dicatat sebagai leader baru. Jika pengirimnya ber-ID lebih kecil, node justru memulai election. `PING` dibalas `ALIVE`.
- **`declare_leader`**: node mencatat dirinya sebagai leader dan mem-broadcast `COORDINATOR` ke semua node.
- **`monitor_leader`**: setiap 2 detik node mengirim `PING` ke leader. Jika tidak ada balasan, leader dianggap mati dan election dimulai.

### Hasil 2 skenario
Log per node ada di `bukti/log_node1.txt` sampai `log_node5.txt`, dan gabungan berurutan waktu ada di `bukti/log_gabungan.txt`. Screenshot terminal 5 node (dari run ulang) ada di `bukti/01_start_normal_leader_node5.png`, `02_node5_mati_node4_jadi_leader.png`, dan `03_node5_hidup_lagi_rebut_leader.png`.

| Skenario | Leader terpilih | Waktu | Pesan yang diterima |
|---|---|---|---|
| 1. Start normal (node 1–5 dinyalakan berurutan, jeda 0,3 s) | **Node 5** | ±1 s setelah Node 5 hidup | 11 `ELECTION`, 20 `COORDINATOR` (Node 5 mem-broadcast 5 kali) |
| 2. Node 5 dimatikan (22:20:49.864) | **Node 4** | Terdeteksi 22:20:49.903, Node 4 leader 22:20:51.928 (±2 s) | 6 `ELECTION`, 3 `COORDINATOR` |

Cuplikan skenario 2:
```
[22:20:49.903] [Node 1] leader Node 5 tidak merespons PING -> leader dianggap mati
[22:20:49.918] [Node 4] mulai ELECTION -> kirim ke Node [5]
[22:20:51.928] [Node 4] tidak ada node lebih tinggi yang merespons -> SAYA LEADER, broadcast COORDINATOR
[22:20:51.929] [Node 1] terima COORDINATOR -> leader sekarang Node 4
```

### Kenapa FoodGo perlu leader
Masalah di studi kasus ada dua: dua server mencatat urutan pesanan berbeda karena jamnya tidak sinkron, dan pesanan bisa diproses ganda. Dengan satu leader, hanya satu node yang mengelola antrean pesanan pusat dan menentukan urutannya. Urutan tidak lagi bergantung pada jam masing-masing server, karena leader yang memberi nomor urut. Node lain cukup mengikuti keputusan leader, sehingga tidak ada dua node yang mengambil pesanan yang sama.

### Kenapa Bully selalu memilih ID tertinggi yang masih hidup
Node hanya "mengalah" kepada node ber-ID lebih besar yang membalas `OK`. Node dengan ID tertinggi yang masih hidup tidak punya siapa pun di atasnya yang membalas, sehingga ia pasti menjalankan `declare_leader`. Semua node di bawahnya pasti menerima `OK` darinya (atau dari node perantara yang akhirnya juga mengalah kepadanya), lalu berhenti mencalonkan diri. Pada skenario 2, Node 5 tidak membalas, sehingga Node 4 menjadi node tertinggi yang hidup dan terpilih.

### Kelemahan Bully (dibanding Raft)
- **Banyak pesan:** pada skenario 1, 5 node menghasilkan 11 `ELECTION` dan 20 `COORDINATOR` karena setiap node yang menerima `ELECTION` memulai election sendiri, dan Node 5 mem-broadcast `COORDINATOR` 5 kali. Kasus terburuknya O(n²) pesan. Raft hanya butuh satu putaran `RequestVote` ke semua node.
- **Ada jeda tanpa leader:** antara Node 5 mati dan Node 4 menjadi leader ada jeda ±2 s (pada skenario 2, deteksi butuh hingga satu interval heartbeat ditambah waktu tunggu koneksi ke Node 5 yang sudah mati). Selama jeda itu antrean pesanan pusat tidak punya pengelola, dan pesanan harus ditahan.
- **Leader ditentukan ID, bukan kondisi:** node ber-ID tertinggi selalu merebut posisi leader saat hidup kembali, walaupun node itu lambat atau datanya tertinggal. Raft memilih kandidat yang log-nya paling mutakhir, sehingga data pesanan yang sudah disepakati tidak hilang.
- **Rentan split-brain:** jika jaringan terpisah, setiap bagian bisa memilih leader sendiri karena Bully tidak memakai mayoritas. Raft mensyaratkan suara mayoritas, sehingga paling banyak ada satu leader.
- **Kelebihannya:** Bully sederhana dan cukup untuk simulasi 5 node di satu jaringan yang stabil, seperti tugas ini. Untuk antrean pesanan FoodGo di produksi, Raft (misalnya lewat etcd) lebih aman.

### Cara menjalankan
Buka 5 terminal di folder `tugas-05-koordinasi-konsensus`:
```bash
python src/node.py --id 1 --port 5001 --peers 5002,5003,5004,5005
python src/node.py --id 2 --port 5002 --peers 5001,5003,5004,5005
python src/node.py --id 3 --port 5003 --peers 5001,5002,5004,5005
python src/node.py --id 4 --port 5004 --peers 5001,5002,5003,5005
python src/node.py --id 5 --port 5005 --peers 5001,5002,5003,5004
```
ID peer diambil dari port (port 500X = Node X).
