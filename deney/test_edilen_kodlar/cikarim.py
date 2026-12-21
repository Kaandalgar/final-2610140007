"""
Final şablonu: Raspberry Pi'de canlı çıkarım.

ESP32'den gelen IMU örneklerini kayan pencerede toplar, her ADIM örnekte
bir ONNX modeliyle sınıflandırır, sonucu ve çıkarım süresini yazar.
Tahmin --tetik etiketine eşit olduğunda ESP32'deki LED'i yakar.

Kullanım:
    python3 cikarim.py --tetik sallama
Gerekli paketler: numpy onnxruntime pyserial
"""
import argparse
import json
import time
from collections import deque

import numpy as np
import onnxruntime as ort
import serial

from ozellik import ADIM, PENCERE, ozellik_cikar
from protokol import coz, imu_coz, kodla


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/serial0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--model", default="model.onnx")
    ap.add_argument("--etiketler", default="etiketler.json")
    ap.add_argument("--tetik", default=None, help="LED'i yakacak sınıf adı")
    ap.add_argument("--sure", type=float, default=0, help="saniye; 0 ise sürekli")
    a = ap.parse_args()

    etiketler = json.load(open(a.etiketler, encoding="utf-8"))
    oturum = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
    giris = oturum.get_inputs()[0].name

    ser = serial.Serial(a.port, a.baud, timeout=1)
    ser.reset_input_buffer()
    pencere = deque(maxlen=PENCERE)
    yeni, led, sureler = 0, None, []
    bitis = time.monotonic() + a.sure if a.sure > 0 else None

    while bitis is None or time.monotonic() < bitis:
        alanlar = coz(ser.readline().decode("ascii", errors="replace"))
        if not alanlar or alanlar[0] != "IMU" or len(alanlar) != 8:
            continue
        _, ivme, donu = imu_coz(alanlar)
        pencere.append(ivme + donu)
        yeni += 1
        if len(pencere) < PENCERE or yeni < ADIM:
            continue
        yeni = 0

        x = ozellik_cikar(np.array(pencere))[None, :]
        t0 = time.perf_counter()
        sinif, olasilik = oturum.run(None, {giris: x})
        sureler.append((time.perf_counter() - t0) * 1000)
        k = int(sinif[0])
        print(f"{etiketler[k]:<10} olasılık={olasilik[0][k]:.2f}  çıkarım={sureler[-1]:.2f} ms")

        if a.tetik is not None:
            istenen = 1 if etiketler[k] == a.tetik else 0
            if istenen != led:
                ser.write(kodla("LED", istenen))
                led = istenen
    ser.close()
    if sureler:
        print(f"ortalama çıkarım süresi: {np.mean(sureler):.2f} ms ({len(sureler)} çıkarım)")


if __name__ == "__main__":
    main()
