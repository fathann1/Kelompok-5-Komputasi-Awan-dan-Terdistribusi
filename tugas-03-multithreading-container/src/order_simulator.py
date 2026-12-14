import threading
import time

jumlah_pesanan = 100
lock = threading.Lock()
counter = 0


def worker(pakai_lock):
    global counter
    if pakai_lock:
        with lock:
            nilai = counter
            time.sleep(0.001)  # simulasi waktu proses pesanan, memperlebar celah race
            counter = nilai + 1
    else:
        nilai = counter
        time.sleep(0.001)
        counter = nilai + 1


def simulasi(pakai_lock):
    global counter
    counter = 0
    daftar_thread = [threading.Thread(target=worker, args=(pakai_lock,)) for _ in range(jumlah_pesanan)]
    mulai = time.perf_counter()
    for t in daftar_thread:
        t.start()
    for t in daftar_thread:
        t.join()
    durasi = time.perf_counter() - mulai
    print(f"Pakai lock: {pakai_lock} | Pesanan diproses: {counter} dari {jumlah_pesanan} | waktu {durasi:.3f} s")
    return counter


if __name__ == "__main__":
    simulasi(pakai_lock=False)
    hasil = simulasi(pakai_lock=True)
    assert hasil == jumlah_pesanan, "dengan lock, counter harus tepat"
