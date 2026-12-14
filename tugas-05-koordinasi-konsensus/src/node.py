"""Simulasi Bully Algorithm: satu proses = satu node, komunikasi lewat TCP socket di localhost.

Pesan dikirim sebagai satu baris JSON: {"type": ..., "from": id_pengirim}
Jenis pesan: ELECTION, OK, COORDINATOR, PING/ALIVE (heartbeat ke leader).
"""
import argparse
import json
import socket
import threading
import time
from datetime import datetime

HOST = "127.0.0.1"
TIMEOUT_BALASAN = 2.0      # batas tunggu balasan OK/ALIVE dari satu node
TIMEOUT_COORDINATOR = 5.0  # batas tunggu COORDINATOR setelah dapat OK
INTERVAL_HEARTBEAT = 2.0   # seberapa sering leader dicek


class Node:
    def __init__(self, node_id, port, peer_ports):
        self.id = node_id
        self.port = port
        # shortcut: ID peer = port - 5000 (sesuai perintah di README), ganti dengan --peers id:port jika port bebas
        self.peers = {p - 5000: p for p in peer_ports}
        self.leader = None
        self.sedang_election = False
        self.lock = threading.Lock()
        self.coordinator_datang = threading.Event()
        self.lock_log = threading.Lock()  # agar baris log dari thread berbeda tidak bercampur

    def log(self, pesan):
        with self.lock_log:
            print(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] [Node {self.id}] {pesan}", flush=True)

    # ---------- infrastruktur jaringan ----------
    def kirim(self, peer_id, tipe):
        """Kirim pesan ke peer, kembalikan balasannya (dict) atau None jika peer mati/tidak membalas."""
        try:
            with socket.create_connection((HOST, self.peers[peer_id]), timeout=TIMEOUT_BALASAN) as s:
                s.sendall((json.dumps({"type": tipe, "from": self.id}) + "\n").encode())
                baris = s.makefile().readline()
                return json.loads(baris) if baris else {}
        except OSError:
            return None

    def jalankan_server(self):
        server = socket.create_server((HOST, self.port))
        while True:
            conn, _ = server.accept()
            threading.Thread(target=self.tangani_koneksi, args=(conn,), daemon=True).start()

    def tangani_koneksi(self, conn):
        with conn:
            baris = conn.makefile().readline()
            if not baris:
                return
            balasan = self.on_message(json.loads(baris))
            if balasan:
                conn.sendall((json.dumps(balasan) + "\n").encode())

    # ---------- Bully Algorithm ----------
    def on_message(self, pesan):
        tipe, pengirim = pesan["type"], pesan["from"]
        if tipe == "ELECTION":
            # aturan 2: node yang lebih tinggi membalas OK lalu mencalonkan diri sendiri
            self.log(f"terima ELECTION dari Node {pengirim} -> balas OK, lalu ikut election")
            threading.Thread(target=self.start_election, daemon=True).start()
            return {"type": "OK", "from": self.id}
        if tipe == "COORDINATOR":
            if pengirim < self.id:
                # node lebih rendah mengaku leader padahal saya hidup: lawan dengan election
                self.log(f"Node {pengirim} mengaku leader, padahal ID saya lebih tinggi -> election")
                threading.Thread(target=self.start_election, daemon=True).start()
                return None
            with self.lock:
                self.leader = pengirim
                self.sedang_election = False
                self.coordinator_datang.set()
            self.log(f"terima COORDINATOR -> leader sekarang Node {pengirim}")
            return None
        if tipe == "PING":
            return {"type": "ALIVE", "from": self.id}
        return None

    def start_election(self):
        with self.lock:
            if self.sedang_election:
                return
            self.sedang_election = True
            self.coordinator_datang.clear()

        lebih_tinggi = sorted(p for p in self.peers if p > self.id)
        self.log(f"mulai ELECTION -> kirim ke Node {lebih_tinggi}")
        yang_ok = []
        for p in lebih_tinggi:
            balasan = self.kirim(p, "ELECTION")
            if balasan and balasan.get("type") == "OK":
                yang_ok.append(p)

        if not yang_ok:
            # aturan 3: tidak ada node lebih tinggi yang hidup -> saya leader
            self.declare_leader()
            return

        if self.coordinator_datang.is_set():
            return  # COORDINATOR sudah datang selagi menunggu balasan ELECTION
        # aturan 2: berhenti mencalonkan diri, tunggu COORDINATOR
        self.log(f"dapat OK dari Node {yang_ok} -> berhenti mencalonkan diri, tunggu COORDINATOR")
        if not self.coordinator_datang.wait(TIMEOUT_COORDINATOR):
            self.log("COORDINATOR tidak datang dalam batas waktu -> ulangi election")
            with self.lock:
                self.sedang_election = False
            self.start_election()

    def declare_leader(self):
        with self.lock:
            self.leader = self.id
            self.sedang_election = False
        self.log("tidak ada node lebih tinggi yang merespons -> SAYA LEADER, broadcast COORDINATOR")
        for p in self.peers:
            self.kirim(p, "COORDINATOR")

    def monitor_leader(self):
        while True:
            time.sleep(INTERVAL_HEARTBEAT)
            leader = self.leader
            if leader is None or leader == self.id or self.sedang_election:
                continue
            if self.kirim(leader, "PING") is None:
                self.log(f"leader Node {leader} tidak merespons PING -> leader dianggap mati")
                self.leader = None
                self.start_election()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--peers", required=True, help="port node lain, dipisah koma")
    args = parser.parse_args()

    node = Node(args.id, args.port, [int(p) for p in args.peers.split(",")])
    threading.Thread(target=node.jalankan_server, daemon=True).start()
    node.log(f"hidup di port {args.port}")
    time.sleep(1)  # beri waktu server siap
    node.start_election()  # aturan 1: saat start pertama kali, langsung election
    threading.Thread(target=node.monitor_leader, daemon=True).start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        node.log("dimatikan")


if __name__ == "__main__":
    main()
