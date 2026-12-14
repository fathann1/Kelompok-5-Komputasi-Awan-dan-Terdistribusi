"""Simulasi Chord DHT (single-process): memetakan ID Kurir -> alamat IP terkini.

Ruang ID: m = 8 bit (0-255). Node dan ID Kurir di-hash dengan SHA-1 ke ruang yang sama.
"""
import hashlib

M = 8
RUANG = 2 ** M  # 256


def hash_id(teks):
    return int(hashlib.sha1(teks.encode()).hexdigest(), 16) % RUANG


def di_antara(x, a, b):
    """True jika x berada di interval (a, b] pada ring (memperhitungkan wrap-around 255 -> 0)."""
    if a < b:
        return a < x <= b
    return x > a or x <= b  # interval melewati 0, atau a == b (ring berisi 1 node)


class Node:
    def __init__(self, nama):
        self.nama = nama
        self.id = hash_id(nama)
        self.successor = self
        self.predecessor = self
        self.finger = []  # finger[i] = successor(id + 2^i)
        self.data = {}    # ID Kurir -> IP

    def __repr__(self):
        return f"{self.nama}({self.id})"


class ChordRing:
    def __init__(self):
        self.nodes = []  # hanya untuk membangun finger table & mencetak; lookup tidak memakainya

    # ---------- struktur ring ----------
    def _perbarui_ring(self):
        """Urutkan node, sambungkan successor/predecessor, lalu hitung ulang finger table semua node."""
        self.nodes.sort(key=lambda n: n.id)
        for i, n in enumerate(self.nodes):
            n.successor = self.nodes[(i + 1) % len(self.nodes)]
            n.predecessor = self.nodes[i - 1]
        for n in self.nodes:
            n.finger = [self._successor_dari_id((n.id + 2 ** i) % RUANG) for i in range(M)]

    def _successor_dari_id(self, k):
        # dipakai hanya saat membangun finger table (pengganti protokol stabilisasi Chord)
        return next((n for n in self.nodes if n.id >= k), self.nodes[0])

    # ---------- lookup ala Chord ----------
    def find_successor(self, mulai, key_id, jejak):
        """Cari node yang bertanggung jawab atas key_id, berpindah antar node lewat finger table."""
        node = mulai
        jejak.append(node)
        while not di_antara(key_id, node.id, node.successor.id):
            node = self._finger_terdekat(node, key_id)
            jejak.append(node)
        return node.successor

    def _finger_terdekat(self, node, key_id):
        """Finger paling jauh yang masih sebelum key_id (melompat sejauh mungkin tanpa melewati key)."""
        for f in reversed(node.finger):
            if di_antara(f.id, node.id, key_id) and f.id != key_id:
                return f
        return node.successor

    def lookup(self, kurir_id, mulai=None):
        key = hash_id(kurir_id)
        mulai = mulai or self.nodes[0]
        jejak = []
        penanggung_jawab = self.find_successor(mulai, key, jejak)
        if penanggung_jawab not in jejak:
            jejak.append(penanggung_jawab)
        return penanggung_jawab, penanggung_jawab.data.get(kurir_id), jejak

    def simpan(self, kurir_id, ip):
        node, _, _ = self.lookup(kurir_id)
        node.data[kurir_id] = ip
        return node

    # ---------- perubahan topologi ----------
    def join(self, nama):
        baru = Node(nama)
        self.nodes.append(baru)
        self._perbarui_ring()
        # key di interval (predecessor, baru] sekarang milik node baru: ambil dari successor-nya
        lama = baru.successor
        pindah = {k: ip for k, ip in lama.data.items() if di_antara(hash_id(k), baru.predecessor.id, baru.id)}
        for k in pindah:
            del lama.data[k]
        baru.data.update(pindah)
        return baru, lama, pindah

    def leave(self, nama):
        keluar = next(n for n in self.nodes if n.nama == nama)
        penerus = keluar.successor
        penerus.data.update(keluar.data)  # semua key node yang keluar diserahkan ke successor-nya
        pindah = dict(keluar.data)
        self.nodes.remove(keluar)
        self._perbarui_ring()
        return keluar, penerus, pindah

    # ---------- tampilan ----------
    def cetak_ring(self, judul):
        print(f"\n=== {judul} ===")
        for n in self.nodes:
            isi = ", ".join(f"{k}(h={hash_id(k)})" for k in sorted(n.data, key=hash_id)) or "-"
            print(f"  {n.nama:<8} id={n.id:>3}  tanggung jawab ({n.predecessor.id}, {n.id}]  -> {isi}")


def cetak_lookup(ring, kurir_id, mulai=None):
    node, ip, jejak = ring.lookup(kurir_id, mulai)
    rute = " -> ".join(map(repr, jejak))
    print(f"  lookup({kurir_id}) hash={hash_id(kurir_id)}: {rute}  => disimpan di {node}, IP {ip}")


def main():
    ring = ChordRing()
    for nama in ["Node-A", "Node-B", "Node-C", "Node-D", "Node-E"]:
        ring.nodes.append(Node(nama))
    ring._perbarui_ring()

    kurir = {
        "KURIR-001": "10.0.1.15",
        "KURIR-002": "10.0.2.33",
        "KURIR-003": "10.0.3.7",
        "KURIR-004": "10.0.4.21",
        "KURIR-005": "10.0.5.9",
        "KURIR-006": "10.0.6.44",
        "KURIR-007": "10.0.7.12",
        "KURIR-008": "10.0.8.30",
    }
    for kid, ip in kurir.items():
        ring.simpan(kid, ip)

    ring.cetak_ring("Ring awal (m=8, ruang ID 0-255)")
    print("\nFinger table Node-A (finger[i] = successor(id + 2^i)):")
    a = ring.nodes[[n.nama for n in ring.nodes].index("Node-A")]
    for i, f in enumerate(a.finger):
        print(f"  i={i}  start={(a.id + 2 ** i) % RUANG:>3}  -> {f}")

    print("\nLookup (dimulai dari node dengan ID terkecil):")
    for kid in kurir:
        cetak_lookup(ring, kid)

    print("\n=== IP kurir berubah: KURIR-003 pindah jaringan ===")
    node = ring.simpan("KURIR-003", "172.16.9.88")
    print(f"  update cukup ke node penanggung jawab {node}, node lain tidak perlu tahu")
    cetak_lookup(ring, "KURIR-003")

    print("\n=== JOIN: Node-N bergabung ===")
    baru, lama, pindah = ring.join("Node-N")
    print(f"  {baru} masuk di antara {baru.predecessor} dan {lama}")
    print(f"  key yang pindah dari {lama} ke {baru}: {list(pindah) or 'tidak ada'}")
    ring.cetak_ring("Ring setelah Node-N join")
    for kid in pindah:
        cetak_lookup(ring, kid)

    print("\n=== LEAVE: Node-E keluar ===")
    keluar, penerus, pindah = ring.leave("Node-E")
    print(f"  {keluar} keluar, seluruh key-nya diambil alih successor-nya {penerus}")
    print(f"  key yang pindah: {list(pindah) or 'tidak ada'}")
    ring.cetak_ring("Ring setelah Node-E leave")
    for kid in pindah:
        cetak_lookup(ring, kid)

    # self-check: setiap kurir disimpan tepat di successor dari hash-nya, dan IP-nya tidak hilang
    for kid in kurir:
        h = hash_id(kid)
        node, ip, _ = ring.lookup(kid)
        assert node is ring._successor_dari_id(h), kid
        assert ip is not None, kid
    print("\nSelf-check: semua kurir tersimpan di successor yang benar dan tidak ada IP yang hilang.")


if __name__ == "__main__":
    main()
