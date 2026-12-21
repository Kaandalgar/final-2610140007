import argparse
import logging
import csv
import json
import signal
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import numpy as np
import onnxruntime as ort
import serial

from ozellik import ozellik_cikar
PENCERE = 25
ADIM = 12
from protokol import coz, imu_coz, kodla

logger = logging.getLogger("hareket")


def satir_oku(ser):
    try:
        return coz(ser.readline().decode("ascii", errors="replace"))
    except ValueError:
        return None


def led_gonder(ser, durum, kayit, son_okuma=None):
    bas = time.perf_counter()
    ser.write(kodla("LED", durum))

    komut_ms = ""
    if son_okuma is not None:
        komut_ms = (time.perf_counter() - son_okuma) * 1000

    bitis = time.monotonic() + 1.0

    while time.monotonic() < bitis:
        alan = satir_oku(ser)

        if alan == ["ACK", "LED", str(durum)]:
            ack_ms = (time.perf_counter() - bas) * 1000
            logger.info(f"ACK LED={durum} | {ack_ms:.2f} ms")

            kayit("ACK", led=durum,
                  komut_ms=komut_ms, ack_ms=ack_ms)
            return

    kayit("ACK_TIMEOUT", led=durum)
    raise serial.SerialException("LED ACK alinamadi")


def durdur(sinyal, cerceve):
    raise KeyboardInterrupt


def main():
    import os
    from pathlib import Path
    os.chdir(Path(__file__).resolve().parents[1])
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/serial0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--tetik", default="sallama")
    ap.add_argument("--esik", type=float, default=0.80)
    ap.add_argument("--tekrar", type=int, default=2)
    ap.add_argument("--sure", type=float, default=0)
    a = ap.parse_args()

    signal.signal(signal.SIGTERM, durdur)

    with open("model/etiketler.json", encoding="utf-8") as f:
        etiketler = json.load(f)

    if a.tetik not in etiketler:
        raise ValueError("Gecersiz tetik sinifi")

    oturum = ort.InferenceSession(
        "deney/odunlesim_05_1/model_0.5s.onnx",
        providers=["CPUExecutionProvider"]
    )
    giris = oturum.get_inputs()[0].name

    Path("deney").mkdir(exist_ok=True)

    dosya = Path("deney") / (
        "canli_05s_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".csv"
    )

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(dosya.with_suffix(".log"), encoding="utf-8"),
                                  logging.StreamHandler()])
    baslangic = time.monotonic()

    def devam():
        return a.sure <= 0 or time.monotonic() - baslangic < a.sure

    with open(dosya, "w", newline="") as f:
        yaz = csv.writer(f)

        yaz.writerow([
            "zaman", "olay", "tahmin", "guven",
            "karar", "led", "cikarim_ms",
            "okuma_komut_ms", "ack_ms"
        ])

        def kayit(olay, tahmin="", guven="", karar="",
                  led="", cikarim_ms="", komut_ms="", ack_ms=""):
            yaz.writerow([
                datetime.now().isoformat(timespec="milliseconds"),
                olay, tahmin, guven, karar, led,
                cikarim_ms, komut_ms, ack_ms
            ])
            f.flush()

        logger.info("Final hareket tanima sistemi baslatildi")
        logger.info(f"Guven esigi: {a.esik}")
        logger.info(f"Karar icin tekrar: {a.tekrar}")
        logger.info(f"Kayit: {dosya}")

        try:
            while devam():
                ser = None

                try:
                    ser = serial.Serial(
                        a.port, a.baud,
                        timeout=0.2, write_timeout=0.5
                    )
                    ser.reset_input_buffer()

                    logger.info("UART baglandi")
                    kayit("BAGLANDI")

                    led_gonder(ser, 0, kayit)
                    led = 0

                    pencere = deque(maxlen=PENCERE)
                    yeni = 0
                    aday = None
                    tekrar = 0
                    karar = "belirsiz"
                    son_imu = time.monotonic()
                    onceki_t = None

                    while devam():
                        alan = satir_oku(ser)
                        okuma_ani = time.perf_counter()

                        if time.monotonic() - son_imu > 2:
                            raise serial.SerialException(
                                "IMU verisi kesildi"
                            )

                        if not alan or alan[0] != "IMU" or len(alan) != 8:
                            continue

                        try:
                            t, ivme, donu = imu_coz(alan)
                        except ValueError:
                            continue

                        son_imu = time.monotonic()

                        if onceki_t is not None:
                            dt = t - onceki_t
                            if dt <= 0 or dt > 60:
                                pencere.clear()
                                yeni = 0
                                aday = None
                                tekrar = 0

                        onceki_t = t
                        pencere.append(ivme + donu)
                        yeni += 1

                        if len(pencere) < PENCERE or yeni < ADIM:
                            continue

                        yeni = 0
                        x = ozellik_cikar(np.array(pencere))[None, :]

                        t0 = time.perf_counter()
                        sinif, olasilik = oturum.run(None, {giris: x})
                        ms = (time.perf_counter() - t0) * 1000

                        k = int(sinif[0])
                        tahmin = etiketler[k]
                        guven = float(olasilik[0][k])

                        if guven >= a.esik:
                            if tahmin == aday:
                                tekrar += 1
                            else:
                                aday = tahmin
                                tekrar = 1

                            if tekrar >= a.tekrar:
                                karar = aday
                                istenen = int(karar == a.tetik)

                                if istenen != led:
                                    led_gonder(ser, istenen, kayit, okuma_ani)
                                    led = istenen
                        else:
                            aday = None
                            tekrar = 0

                        logger.info(
                            f"Tahmin={tahmin:10} "
                            f"Guven={guven:.2f} "
                            f"Karar={karar:10} "
                            f"LED={led} "
                            f"Cikarim={ms:.3f} ms"
                        )

                        kayit("TAHMIN", tahmin, guven,
                              karar, led, ms)

                except (serial.SerialException, OSError) as hata:
                    logger.error(f"Baglanti hatasi: {hata}")
                    kayit("BAGLANTI_HATASI")

                finally:
                    if ser is not None:
                        try:
                            led_gonder(ser, 0, kayit)
                        except (serial.SerialException, OSError):
                            logger.warning("Uyari: LED kapanis ACK alinamadi")
                            kayit("KAPANIS_ACK_HATASI")
                        finally:
                            ser.close()

                if devam():
                    logger.info("2 saniye sonra yeniden baglaniliyor...")
                    time.sleep(2)

        except KeyboardInterrupt:
            logger.info("\nKullanici sistemi durdurdu")

        finally:
            kayit("BITIS")

    logger.info(f"Kayit tamamlandi: {dosya}")


if __name__ == "__main__":
    main()
