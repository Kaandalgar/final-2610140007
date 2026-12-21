"""
Final şablonu: model eğitimi ve ONNX'e dönüştürme (bilgisayarda veya Pi'de).

veri/<etiket>/*.csv dosyalarını okur, pencereler, özellik çıkarır,
Random Forest sınıflandırıcı eğitir ve model.onnx + etiketler.json üretir.
Test kümesi dosya düzeyinde ayrılır: her sınıfın son kaydı test için
saklanır. Böylece aynı kaydın pencereleri hem eğitimde hem testte bulunmaz.
Her sınıf için en az iki ayrı kayıt gerekir.

Kullanım:  python3 egit.py --klasor veri
Gerekli paketler: numpy pandas scikit-learn skl2onnx onnxruntime
"""
import argparse
import glob
import json
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType

from ozellik import SUTUNLAR, ozellik_cikar, pencerele


def veri_yukle(klasor):
    X, y, test_mi = [], [], []
    etiketler = sorted(d for d in os.listdir(klasor) if os.path.isdir(os.path.join(klasor, d)))
    for k, etiket in enumerate(etiketler):
        dosyalar = sorted(glob.glob(os.path.join(klasor, etiket, "*.csv")))
        if len(dosyalar) < 2:
            raise SystemExit(f"'{etiket}' için en az 2 kayıt gerekli (bulunan: {len(dosyalar)})")
        for g, dosya in enumerate(dosyalar):
            veri = pd.read_csv(dosya)[SUTUNLAR].to_numpy(np.float32)
            for p in pencerele(veri):
                X.append(ozellik_cikar(p))
                y.append(k)
                test_mi.append(g == len(dosyalar) - 1)     # son kayıt test
    return np.array(X), np.array(y), np.array(test_mi), etiketler


def main():
    import os
    from pathlib import Path
    os.chdir(Path(__file__).resolve().parents[1])
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", default="veri")
    ap.add_argument("--cikti", default="model/model.onnx")
    a = ap.parse_args()

    X, y, test_mi, etiketler = veri_yukle(a.klasor)
    print(f"{len(X)} pencere, {X.shape[1]} özellik, sınıflar: {etiketler}")

    egitim, test = ~test_mi, test_mi
    print(f"eğitim: {egitim.sum()} pencere, test: {test.sum()} pencere")
    model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=0)
    model.fit(X[egitim], y[egitim])

    tahmin = model.predict(X[test])
    print(classification_report(y[test], tahmin, labels=range(len(etiketler)),
                                target_names=etiketler, zero_division=0))
    print("Karışıklık matrisi (satır: gerçek, sütun: tahmin):")
    print(confusion_matrix(y[test], tahmin, labels=range(len(etiketler))))

    onnx_model = convert_sklearn(
        model, initial_types=[("ozellik", FloatTensorType([None, X.shape[1]]))],
        options={id(model): {"zipmap": False}})
    with open(a.cikti, "wb") as f:
        f.write(onnx_model.SerializeToString())
    with open("model/etiketler.json", "w", encoding="utf-8") as f:
        json.dump(etiketler, f, ensure_ascii=False)
    print(f"Kaydedildi: {a.cikti}, model/etiketler.json")


if __name__ == "__main__":
    main()
