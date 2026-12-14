# Tugas 6 (Pekan 6) — Penamaan & Resolusi Lokasi

**Materi terkait:** Flat Naming, Structured Naming (DNS), Distributed Hash Table (DHT)/Chord.

## Studi Kasus

Pelanggan FoodGo kesulitan menemukan alamat IP server kurir yang **dinamis** (kurir berpindah lokasi/jaringan, IP-nya sering berubah). FoodGo butuh cara memetakan **ID Kurir** (identitas tetap) ke **alamat IP terkininya** tanpa server pusat tunggal yang jadi bottleneck/single point of failure.

## Tugas Kelompok

Implementasikan **simulasi Chord DHT** sederhana (single-process, tidak perlu jaringan sungguhan — cukup simulasi struktur data & algoritma di satu program Python) yang memetakan ID Kurir ke alamat IP mereka.

Konsep yang harus terlihat jalan dalam simulasi kalian:
1. **Consistent hashing**: ID Kurir dan ID Node di-hash ke ruang angka yang sama (mis. 0–255 untuk kesederhanaan, `m=8` bit).
2. **Ring topology**: node-node diurutkan melingkar berdasarkan hasil hash-nya.
3. **Lookup**: fungsi `lookup(kurir_id)` yang menemukan node mana yang bertanggung jawab menyimpan mapping ID Kurir tersebut → alamat IP-nya (aturan Chord: node dengan ID hash **terkecil yang lebih besar atau sama dengan** hash key, disebut *successor*).
4. **Perubahan topologi**: simulasikan minimal satu node baru bergabung (`join`) atau satu node keluar (`leave`), tunjukkan bagaimana mapping berpindah tanggung jawab ke node lain.

Skeleton disediakan di `src/chord_simulation.py` dengan fungsi hashing dan struktur ring sudah ada — bagian `lookup()`, `join()`, dan `leave()` sengaja dikosongkan.

### Cara Menjalankan

```bash
python3 src/chord_simulation.py
```

## Tugas Analisis (`README.md`)

1. Jelaskan **kenapa DHT/Chord** lebih cocok untuk kasus ini dibanding **flat naming sederhana** (mis. tabel pusat ID→IP) atau **DNS konvensional** — kaitkan dengan sifat "IP kurir sering berubah" dan kebutuhan tanpa titik gagal tunggal.
2. Gambarkan (boleh pakai Mermaid, lihat Tugas 2) ring topology dari simulasi kalian, tandai node mana yang bertanggung jawab atas ID Kurir mana.
3. Jelaskan apa yang terjadi pada mapping saat sebuah node **keluar** dari ring (siapa yang mengambil alih tanggung jawabnya) — dukung dengan output program.

## Struktur Submission

```
tugas-06-penamaan-dht/
├── README.md      # Analisis + diagram ring
├── JURNAL.md
├── src/
│   └── chord_simulation.py
└── bukti/          # Output program (screenshot/log) untuk skenario join & leave
```

## Rubrik Penilaian (Tugas 6)

| Komponen | Bobot | Kriteria |
|---|---|---|
| Implementasi lookup/join/leave benar | 35% | Consistent hashing & successor lookup sesuai aturan Chord |
| Bukti perubahan topologi (join/leave) | 25% | Output menunjukkan mapping berpindah dengan benar |
| Analisis kenapa DHT vs flat naming/DNS | 25% | Argumen spesifik ke kasus IP kurir dinamis, bukan definisi umum |
| Proses & kontribusi kelompok | 15% | `JURNAL.md`, commit history |

## Batasan Penggunaan AI (Level 2)

Kebijakan **Level 2 (AI Assisted Idea Generation & Structuring)** berlaku — lihat [`../RUBRIK-UMUM.md`](../RUBRIK-UMUM.md). Boleh bertanya konsep umum consistent hashing/Chord ke AI; **tidak boleh** meminta AI menuliskan isi `# TODO` di `src/chord_simulation.py` (`find_successor`, `join`, `leave`, dst). Catat pemakaian AI di "Log Penggunaan AI" pada `JURNAL.md`.

- `README.md` wajib menelusuri manual (langkah demi langkah) bagaimana `lookup()` menemukan successor untuk salah satu ID Kurir contoh yang dipakai di `chord_simulation.py` — bukan cuma menempelkan output program.

---

## Analisis Kelompok 5

Output lengkap program ada di `bukti/output_simulasi.txt`. Screenshot terminal ada di `bukti/01_ring_awal_lookup_update_ip.png` (ring awal, finger table, lookup, update IP) dan `bukti/02_join_dan_leave.png` (join Node-N dan leave Node-E).

### Isi simulasi (`src/chord_simulation.py`)
- **Consistent hashing:** nama node dan ID Kurir di-hash dengan SHA-1, lalu dimodulo 256 (`m = 8`), sehingga keduanya berada di ruang ID 0–255 yang sama.
- **Ring:** node diurutkan berdasarkan hash. Setiap node menyimpan `successor`, `predecessor`, dan **finger table** 8 baris (`finger[i] = successor(id + 2^i)`).
- **Lookup (`find_successor`):** dimulai dari satu node. Jika key berada di `(node, successor]`, jawabannya adalah successor. Jika tidak, lookup melompat ke finger terjauh yang masih sebelum key. Setiap node hanya memakai finger table miliknya sendiri, tanpa daftar pusat.
- **Join:** node baru mengambil key di interval `(predecessor, node_baru]` dari successor-nya.
- **Leave:** node yang keluar menyerahkan seluruh key-nya ke successor-nya.
- **Self-check:** di akhir program, `assert` memastikan setiap kurir tersimpan di successor yang benar dan tidak ada IP yang hilang.

### Diagram ring (kondisi awal)
```mermaid
flowchart LR
    A["Node-A (40)<br/>KURIR-002 (6)"] --> E["Node-E (65)<br/>KURIR-005 (43)<br/>KURIR-004 (53)<br/>KURIR-001 (65)"]
    E --> B["Node-B (89)<br/>—"]
    B --> D["Node-D (196)<br/>KURIR-007 (101)<br/>KURIR-008 (105)<br/>KURIR-003 (107)<br/>KURIR-006 (180)"]
    D --> C["Node-C (209)<br/>—"]
    C -->|"wrap-around 255 → 0"| A
```
Angka dalam kurung adalah hasil hash. Setiap node bertanggung jawab atas key di interval `(ID predecessor, ID dirinya]`. Contohnya, KURIR-002 (hash 6) lebih kecil dari semua ID node, sehingga ia "memutar" melewati 255 → 0 dan disimpan di node pertama, yaitu Node-A (40).

### Penelusuran manual `lookup("KURIR-003")` (ring awal, mulai dari Node-A)
1. **Hash key:** `SHA-1("KURIR-003") mod 256 = 107`.
2. **Di Node-A (40):** successor-nya Node-E (65). Apakah 107 ∈ (40, 65]? **Tidak**, jadi Node-A bukan tempat berhenti.
3. **Cari finger terdekat sebelum 107** di finger table Node-A, mulai dari baris terbawah:
   - `finger[7]` = Node-D (196). Apakah 196 ∈ (40, 107)? Tidak, karena melewati key.
   - `finger[6]` = Node-D (196). Tidak.
   - `finger[5]` = Node-B (89). Apakah 89 ∈ (40, 107)? **Ya**, jadi lompat ke Node-B.
4. **Di Node-B (89):** successor-nya Node-D (196). Apakah 107 ∈ (89, 196]? **Ya**, jadi jawabannya **Node-D (196)**.
5. Hasilnya sama dengan output program:
   ```
   lookup(KURIR-003) hash=107: Node-A(40) -> Node-B(89) -> Node-D(196)  => disimpan di Node-D(196), IP 10.0.3.7
   ```
Lookup hanya melewati 2 lompatan, tidak perlu mengunjungi node satu per satu. Hal ini karena finger table membuat setiap lompatan mendekati key dengan jarak berlipat (O(log N) lompatan).

### Perubahan topologi
**Join, Node-N (hash 114) bergabung** di antara Node-B (89) dan Node-D (196):
```
key yang pindah dari Node-D(196) ke Node-N(114): ['KURIR-003', 'KURIR-007', 'KURIR-008']
```
Hanya key di interval (89, 114] yang pindah, yaitu 3 dari 8 kurir. KURIR-006 (180) tetap di Node-D, dan node lain tidak terpengaruh sama sekali.

**Leave, Node-E (65) keluar:**
```
Node-E(65) keluar, seluruh key-nya diambil alih successor-nya Node-B(89)
key yang pindah: ['KURIR-001', 'KURIR-004', 'KURIR-005']
```
Tanggung jawab Node-E diambil alih **successor-nya**, yaitu Node-B, yang intervalnya melebar dari (65, 89] menjadi (40, 89]. Lookup setelahnya langsung diarahkan ke Node-B, dan IP-nya tetap ada:
```
lookup(KURIR-001) hash=65: Node-A(40) -> Node-B(89)  => disimpan di Node-B(89), IP 10.0.1.15
```
Catatan: dalam simulasi ini Node-E keluar dengan baik-baik (*graceful*), sempat menyerahkan datanya. Jika node mati mendadak, datanya hilang kecuali sudah direplikasi ke beberapa successor, seperti yang dilakukan Chord sungguhan.

### Kenapa DHT/Chord, bukan tabel pusat atau DNS
- **Tabel pusat ID → IP (flat naming terpusat):** setiap kurir yang berpindah jaringan harus meng-update satu server, dan setiap pelanggan yang mencari kurir juga bertanya ke server yang sama. Server itu menjadi bottleneck dan *single point of failure*: jika mati, tidak ada satu kurir pun yang bisa ditemukan. Di Chord, data tersebar. Pada simulasi, 8 kurir tersebar ke 4 node, dan jika satu node keluar, hanya kurir di node itu yang dialihkan ke successor-nya, sementara yang lain tidak terganggu.
- **DNS konvensional:** DNS dirancang untuk nama yang jarang berubah dan memakai cache dengan TTL. IP kurir berubah setiap kali kurir pindah jaringan, sehingga cache DNS di berbagai resolver akan menyimpan IP lama sampai TTL habis, dan pelanggan diarahkan ke alamat yang salah. Jika TTL dibuat sangat kecil, beban justru kembali ke server otoritatif. Di Chord, update IP cukup dikirim ke **satu** node penanggung jawab (pada simulasi, update KURIR-003 ke `172.16.9.88` hanya mengubah Node-D), dan lookup berikutnya langsung mendapat IP terbaru tanpa masalah cache.
- **Consistent hashing membuat perubahan node murah:** saat Node-N join, hanya 3 key yang pindah. Dengan hashing biasa (`hash mod jumlah_node`), menambah satu node akan mengubah hampir semua penempatan key.
- **Harga yang dibayar:** lookup butuh beberapa lompatan antar node (O(log N)), bukan satu kali tanya. Ruang ID 8 bit juga bisa membuat dua nama bertabrakan hash. Di produksi dipakai m = 160 bit (SHA-1 penuh).

### Cara menjalankan
```bash
python src/chord_simulation.py
```
