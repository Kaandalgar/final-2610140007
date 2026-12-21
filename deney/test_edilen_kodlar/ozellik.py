"""
Final şablonu: pencereleme ve özellik çıkarımı.
Eğitimde (egit.py) ve çalıştırmada (cikarim.py) aynı fonksiyon kullanılmalıdır.
"""
import numpy as np

ORNEKLEME_HZ = 50
PENCERE = 50          # 1 saniye
ADIM = 25             # pencereler %50 örtüşür
SUTUNLAR = ["ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps"]


def ozellik_cikar(pencere: np.ndarray) -> np.ndarray:
    """pencere: (PENCERE, 6) -> 28 özellik (7 sinyal x ortalama, std, min, max)."""
    x = np.asarray(pencere, dtype=np.float32)
    buyukluk = np.linalg.norm(x[:, 0:3], axis=1, keepdims=True)   # |a|
    x = np.hstack([x, buyukluk])
    return np.concatenate([x.mean(0), x.std(0), x.min(0), x.max(0)]).astype(np.float32)


def pencerele(veri: np.ndarray, pencere=PENCERE, adim=ADIM):
    """(N, 6) dizisini örtüşen pencerelere böler."""
    for bas in range(0, len(veri) - pencere + 1, adim):
        yield veri[bas:bas + pencere]


OZELLIK_ADLARI = [f"{s}_{e}" for s in ("ort", "std", "min", "max")
                  for e in SUTUNLAR + ["a_buyukluk"]]
