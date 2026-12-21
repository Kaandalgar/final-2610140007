"""
Final şablonu: etiketli veri toplama (Raspberry Pi).

ESP32'den gelen IMU örneklerini belirtilen süre boyunca veri/<etiket>/ altına
CSV olarak kaydeder. Her hareket için birkaç ayrı kayıt alınması önerilir.

Kullanım:
    python3 veri_topla.py --etiket durgun --sure 30
    python3 veri_topla.py --etiket sallama --sure 30 --port /dev/ttyACM0
"""
import argparse
import csv
import os
import time

import serial

from protokol import coz, imu_coz
from ozellik import SUTUNLAR


def main():
    import os
    from pathlib import Path
    os.chdir(Path(__file__).resolve().parents[1])
    ap = argparse.ArgumentParser()
    ap.add_argument("--etiket", required=True)
    ap.add_argument("--sure", type=float, default=30.0, help="saniye")
    ap.add_argument("--port", default="/dev/serial0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--klasor", default="veri")
    a = ap.parse_args()

    os.makedirs(os.path.join(a.klasor, a.etiket), exist_ok=True)
    dosya = os.path.join(a.klasor, a.etiket, time.strftime("%Y%m%d_%H%M%S") + ".csv")
    ser = serial.Serial(a.port, a.baud, timeout=1)

    for i in (3, 2, 1):
        print(f"{a.etiket}: {i} saniye sonra kayıt başlıyor...")
        time.sleep(1)
    ser.reset_input_buffer()

    n = 0
    bitis = time.monotonic() + a.sure
    with open(dosya, "w", newline="") as f:
        yaz = csv.writer(f)
        yaz.writerow(["esp_zaman_ms"] + SUTUNLAR)
        while time.monotonic() < bitis:
            alanlar = coz(ser.readline().decode("ascii", errors="replace"))
            if alanlar and alanlar[0] == "IMU" and len(alanlar) == 8:
                t, ivme, donu = imu_coz(alanlar)
                yaz.writerow([t] + [f"{v:.4f}" for v in ivme] + [f"{v:.2f}" for v in donu])
                n += 1
    ser.close()
    print(f"{n} örnek kaydedildi: {dosya}")


if __name__ == "__main__":
    main()
