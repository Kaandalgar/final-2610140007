from pathlib import Path
import os, time
import numpy as np
import onnxruntime as ort
from sklearn.ensemble import RandomForestClassifier
from egit import veri_yukle
os.chdir(Path(__file__).resolve().parents[1])
X,y,test,etiketler=veri_yukle("veri")
rf=RandomForestClassifier(n_estimators=100,max_depth=10,random_state=0).fit(X[~test],y[~test])
oturum=ort.InferenceSession("model/model.onnx",providers=["CPUExecutionProvider"])
giris=oturum.get_inputs()[0].name
Xt=X[test]; tahmin,proba=oturum.run(None,{giris:Xt})
print("RF accuracy",rf.score(Xt,y[test]),"ONNX accuracy",np.mean(tahmin==y[test]))
print("Tahmin uyumu",np.mean(rf.predict(Xt)==tahmin),"max olasilik farki",np.max(np.abs(rf.predict_proba(Xt)-proba)))
for i in range(100): oturum.run(None,{giris:Xt[i%len(Xt):i%len(Xt)+1]})
sure=[]
for i in range(200):
 x=Xt[i%len(Xt):i%len(Xt)+1]
 bas=time.perf_counter_ns();oturum.run(None,{giris:x});sure.append((time.perf_counter_ns()-bas)/1e6)
print("median",np.median(sure),"p95",np.percentile(sure,95))
np.savetxt("deney/onnx_sureleri_yeni.csv",sure,delimiter=",",header="sure_ms",comments="")
