from pathlib import Path
import time

import numpy as np
import pandas as pd
import onnxruntime as ort

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType

from ozellik import (
    SUTUNLAR, OZELLIK_ADLARI, ozellik_cikar, pencerele
)

import os
os.chdir(Path(__file__).resolve().parents[1])
Path("deney").mkdir(exist_ok=True)
Path("deney/odunlesim_05_1").mkdir(exist_ok=True)

sonuclar = []
etiketler = sorted(p.name for p in Path("veri").iterdir() if p.is_dir())

for saniye in [0.5, 1]:
    boyut = int(saniye * 50)
    adim = boyut // 2

    X, y, test, ham = [], [], [], []

    for k, etiket in enumerate(etiketler):
        dosyalar = sorted(Path("veri", etiket).glob("*.csv"))

        for i, dosya in enumerate(dosyalar):
            veri = pd.read_csv(dosya)[SUTUNLAR].to_numpy(np.float32)

            for p in pencerele(veri, boyut, adim):
                X.append(ozellik_cikar(p))
                ham.append(p.copy())
                y.append(k)
                test.append(i == len(dosyalar) - 1)

    X = np.array(X)
    y = np.array(y)
    test = np.array(test)
    ham = np.array(ham)

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=0
    )

    model.fit(X[~test], y[~test])
    tahmin = model.predict(X[test])

    acc = accuracy_score(y[test], tahmin)
    f1 = f1_score(y[test], tahmin, average="macro")

    onnx_model = convert_sklearn(
        model,
        initial_types=[("ozellik", FloatTensorType([None, 28]))],
        options={id(model): {"zipmap": False}}
    )

    yol = f"deney/odunlesim_05_1/model_{saniye}s.onnx"

    with open(yol, "wb") as f:
        f.write(onnx_model.SerializeToString())

    oturum = ort.InferenceSession(
        yol, providers=["CPUExecutionProvider"]
    )
    giris = oturum.get_inputs()[0].name

    Xt = X[test]
    ham_test = ham[test]

    for i in range(100):
        oturum.run(None, {giris: Xt[i % len(Xt)][None, :]})

    sureler = []

    for i in range(200):
        t0 = time.perf_counter_ns()
        x = ozellik_cikar(ham_test[i % len(ham_test)])[None, :]
        t1 = time.perf_counter_ns()
        oturum.run(None, {giris: x})
        t2 = time.perf_counter_ns()

        sureler.append([
            (t1 - t0) / 1e6,
            (t2 - t1) / 1e6,
            (t2 - t0) / 1e6
        ])

    sureler = np.array(sureler)

    pd.DataFrame(
        sureler,
        columns=["ozellik_ms", "onnx_ms", "toplam_ms"]
    ).to_csv(f"deney/odunlesim_05_1/sureler_{saniye}s.csv", index=False)

    sonuc = {
        "pencere_saniye": saniye,
        "egitim": int((~test).sum()),
        "test": int(test.sum()),
        "accuracy": acc,
        "macro_f1": f1,
        "medyan_ms": np.median(sureler[:, 2]),
        "p95_ms": np.percentile(sureler[:, 2], 95)
    }

    sonuclar.append(sonuc)
    print(sonuc)

    print("En onemli 5 ozellik:")
    sirali = np.argsort(model.feature_importances_)[::-1][:5]

    for i in sirali:
        print(OZELLIK_ADLARI[i], model.feature_importances_[i])

pd.DataFrame(sonuclar).to_csv(
    "deney/odunlesim_05_1/pencere_karsilastirma.csv", index=False
)

print("Deney tamamlandi.")
