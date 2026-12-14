"""Simulasi dua replika saldo e-wallet (Jakarta & Bandung) dengan replikasi asinkron yang lambat.

Skenario: pelanggan top-up di Jakarta, lalu 0,5 detik kemudian memesan makanan lewat Bandung.
1. Naif            -> Bandung membaca saldo lama, pesanan ditolak (inconsistent read).
2. Read-Your-Writes -> client membawa versi tulisan terakhirnya; Bandung menunggu replikasi
                       sampai versi itu (atau meneruskan ke Jakarta jika terlalu lama).
"""
import threading
import time

DELAY_REPLIKASI = 2.0   # detik, Jakarta -> Bandung
BATAS_TUNGGU_RYW = 3.0  # detik, lewat dari ini Bandung meneruskan baca ke Jakarta
mulai = time.perf_counter()


def log(pesan):
    print(f"[t={time.perf_counter() - mulai:4.1f}s] {pesan}", flush=True)


class Replika:
    def __init__(self, nama):
        self.nama = nama
        self.saldo = {}
        self.versi = {}  # versi per akun, naik setiap ada tulisan
        self.berubah = threading.Condition()
        self.tujuan_replikasi = []

    def tulis(self, akun, saldo_baru):
        with self.berubah:
            self.saldo[akun] = saldo_baru
            self.versi[akun] = self.versi.get(akun, 0) + 1
            versi = self.versi[akun]
        log(f"{self.nama}: tulis saldo {akun} = Rp{saldo_baru:,} (versi {versi})")
        for r in self.tujuan_replikasi:
            # replikasi asinkron: penulis tidak menunggu replika lain
            threading.Timer(DELAY_REPLIKASI, r.terima_replikasi, args=(akun, saldo_baru, versi, self.nama)).start()
        return versi

    def terima_replikasi(self, akun, saldo, versi, asal):
        with self.berubah:
            if versi > self.versi.get(akun, 0):
                self.saldo[akun] = saldo
                self.versi[akun] = versi
                self.berubah.notify_all()
        log(f"{self.nama}: replikasi dari {asal} tiba -> saldo {akun} = Rp{saldo:,} (versi {versi})")

    def baca(self, akun):
        with self.berubah:
            return self.saldo.get(akun, 0), self.versi.get(akun, 0)

    def baca_minimal_versi(self, akun, versi_min, batas):
        """Read-Your-Writes: tunggu sampai replika ini punya versi >= versi_min. False jika lewat batas waktu."""
        with self.berubah:
            ok = self.berubah.wait_for(lambda: self.versi.get(akun, 0) >= versi_min, timeout=batas)
            return self.saldo.get(akun, 0), self.versi.get(akun, 0), ok


class Sesi:
    """Sesi aplikasi pelanggan: mengingat versi tulisan terakhirnya (session token)."""
    def __init__(self, akun):
        self.akun = akun
        self.versi_terakhir = 0


def pesan_makanan(replika, akun, harga, saldo, versi):
    if saldo >= harga:
        log(f"{replika.nama}: saldo terbaca Rp{saldo:,} (versi {versi}) >= Rp{harga:,} -> PESANAN DITERIMA")
        return True
    log(f"{replika.nama}: saldo terbaca Rp{saldo:,} (versi {versi}) < Rp{harga:,} -> PESANAN DITOLAK")
    return False


def siapkan(akun):
    jakarta, bandung = Replika("Jakarta"), Replika("Bandung")
    jakarta.tujuan_replikasi = [bandung]
    bandung.tujuan_replikasi = [jakarta]
    # saldo awal sudah sinkron di kedua replika
    for r in (jakarta, bandung):
        r.saldo[akun], r.versi[akun] = 20000, 1
    return jakarta, bandung


def skenario_naif(akun, harga):
    global mulai
    mulai = time.perf_counter()
    print("\n========== Skenario 1: TANPA jaminan konsistensi (eventual murni) ==========")
    jakarta, bandung = siapkan(akun)
    log("Pelanggan top-up Rp50.000 lewat Jakarta (saldo awal Rp20.000)")
    jakarta.tulis(akun, jakarta.baca(akun)[0] + 50000)
    time.sleep(0.5)
    log(f"Pelanggan memesan makanan Rp{harga:,} lewat Bandung")
    saldo, versi = bandung.baca(akun)
    hasil = pesan_makanan(bandung, akun, harga, saldo, versi)
    time.sleep(DELAY_REPLIKASI)  # tunggu replikasi tiba agar terlihat di log
    log(f"Akhirnya konsisten: Jakarta={jakarta.baca(akun)}, Bandung={bandung.baca(akun)}, tapi pesanan sudah terlanjur ditolak")
    return hasil


def skenario_ryw(akun, harga, batas=BATAS_TUNGGU_RYW, judul="DENGAN Read-Your-Writes"):
    global mulai
    mulai = time.perf_counter()
    print(f"\n========== Skenario {judul} ==========")
    jakarta, bandung = siapkan(akun)
    sesi = Sesi(akun)
    log("Pelanggan top-up Rp50.000 lewat Jakarta (saldo awal Rp20.000)")
    sesi.versi_terakhir = jakarta.tulis(akun, jakarta.baca(akun)[0] + 50000)
    log(f"Aplikasi menyimpan session token: versi_terakhir = {sesi.versi_terakhir}")
    time.sleep(0.5)
    log(f"Pelanggan memesan makanan Rp{harga:,} lewat Bandung, membawa token versi {sesi.versi_terakhir}")
    saldo, versi = bandung.baca(akun)
    if versi < sesi.versi_terakhir:
        log(f"Bandung: versi lokal {versi} < token {sesi.versi_terakhir} -> data basi, tunggu replikasi (maks {batas}s)")
        saldo, versi, ok = bandung.baca_minimal_versi(akun, sesi.versi_terakhir, batas)
        if not ok:
            log("Bandung: replikasi belum tiba dalam batas waktu -> baca diteruskan ke Jakarta")
            saldo, versi = jakarta.baca(akun)
    hasil = pesan_makanan(bandung, akun, harga, saldo, versi)
    time.sleep(DELAY_REPLIKASI)  # biarkan timer replikasi yang tersisa selesai sebelum skenario berikutnya
    return hasil


def main():
    akun, harga = "pelanggan-42", 45000
    hasil_naif = skenario_naif(akun, harga)
    hasil_ryw = skenario_ryw(akun, harga, judul="2: DENGAN Read-Your-Writes (tunggu replikasi)")
    hasil_ryw_cepat = skenario_ryw(akun, harga, batas=0.5,
                                   judul="3: Read-Your-Writes, batas tunggu 0,5 s (diteruskan ke Jakarta)")

    print("\n========== Ringkasan ==========")
    print(f"Naif                          : pesanan {'diterima' if hasil_naif else 'DITOLAK'}")
    print(f"Read-Your-Writes (tunggu)     : pesanan {'diterima' if hasil_ryw else 'DITOLAK'}")
    print(f"Read-Your-Writes (ke Jakarta) : pesanan {'diterima' if hasil_ryw_cepat else 'DITOLAK'}")
    assert not hasil_naif and hasil_ryw and hasil_ryw_cepat, "hasil simulasi tidak sesuai harapan"


if __name__ == "__main__":
    main()
