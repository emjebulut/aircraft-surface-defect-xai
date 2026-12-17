"""İP3 sonuçlarının özeti ve istatistiksel karşılaştırma.
- Her yapılandırma için 5 tohum ortalama ± standart sapma (test accuracy, macro-F1, ROC-AUC, süre)
- McNemar testi (kesin, iki yönlü binom): her tohumda iki yapılandırmanın aynı test örneklerindeki hataları
- HOG+SVM referansı (deterministik, tek koşu) aynı bölmede yeniden hesaplanır
Çıktı: sonuclar/istatistik/ozet.json
Çalıştırma: py -3.10 kod/istatistik.py
"""
import json
from collections import defaultdict

import numpy as np
from PIL import Image
from scipy.stats import binomtest
from skimage.feature import hog
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from deney import CIKTI as DENEY
from veri import KOK, bolmeyi_yukle

CIKTI = KOK / "sonuclar" / "istatistik"
CIKTI.mkdir(parents=True, exist_ok=True)

ETIKET = {
    "simplecnn_scratch": "SimpleCNN (sıfırdan)",
    "resnet18_imagenet": "ResNet18 (ImageNet, tüm katmanlar)",
    "efficientnet_b0_imagenet": "EfficientNet-B0 (ImageNet, tüm katmanlar)",
    "resnet18_scratch": "ResNet18 (sıfırdan)",
    "resnet18_imagenet_dondur": "ResNet18 (dondurulmuş gövde)",
    "efficientnet_b0_imagenet_dondur": "EfficientNet-B0 (dondurulmuş gövde)",
    "resnet18_imagenet_artirmasiz": "ResNet18 (veri artırmasız)",
    "resnet18_imagenet_guclu": "ResNet18 (gürültü + bulanıklık artırması)",
    "efficientnet_b0_imagenet_guclu": "EfficientNet-B0 (gürültü + bulanıklık artırması)",
}
KARSILASTIRMA = [  # (A, B, hangi deney)
    ("resnet18_imagenet", "hog_svm", "D1"), ("efficientnet_b0_imagenet", "hog_svm", "D1"),
    ("resnet18_imagenet", "simplecnn_scratch", "D1"), ("efficientnet_b0_imagenet", "simplecnn_scratch", "D1"),
    ("efficientnet_b0_imagenet", "resnet18_imagenet", "D1"),
    ("resnet18_imagenet", "resnet18_scratch", "D2"),
    ("resnet18_imagenet", "resnet18_imagenet_dondur", "D3"),
    ("efficientnet_b0_imagenet", "efficientnet_b0_imagenet_dondur", "D3"),
    ("resnet18_imagenet", "resnet18_imagenet_artirmasiz", "D4"),
    ("resnet18_imagenet_guclu", "resnet18_imagenet", "D6"),
    ("efficientnet_b0_imagenet_guclu", "efficientnet_b0_imagenet", "D6"),
]


def mcnemar(dogru_a, dogru_b):
    b = int(np.sum(dogru_a & ~dogru_b)); c = int(np.sum(~dogru_a & dogru_b))
    p = 1.0 if b + c == 0 else binomtest(b, b + c, 0.5).pvalue
    return b, c, p


# HOG+SVM (pilot ile aynı ayarlar, C doğrulamada seçilir)
df = bolmeyi_yukle()
kume = {b: df[df.bolum == b].reset_index(drop=True) for b in ["egitim", "dogrulama", "test"]}
hogf = lambda p: hog(np.asarray(Image.open(p).convert("L"), dtype=np.float32) / 255, orientations=9,
                     pixels_per_cell=(16, 16), cells_per_block=(2, 2))
X = {b: np.stack([hogf(p) for p in v.yol]) for b, v in kume.items()}
y = {b: v.etiket.values for b, v in kume.items()}
en_iyi = max(((f1_score(y["dogrulama"], make_pipeline(StandardScaler(), SVC(C=C)).fit(X["egitim"], y["egitim"])
               .predict(X["dogrulama"]), average="macro"), C) for C in [0.1, 1, 10, 100]))
svm = make_pipeline(StandardScaler(), SVC(C=en_iyi[1])).fit(X["egitim"], y["egitim"])
svm_tahmin = svm.predict(X["test"])
yt = y["test"]

# Koşuları topla
kosular = defaultdict(dict)
for p in DENEY.glob("*.json"):
    r = json.loads(p.read_text(encoding="utf-8"))
    anahtar = r["ad"].rsplit("_s", 1)[0]
    kosular[anahtar][r["seed"]] = r
    assert r["test_gercek"] == yt.tolist(), "test sırası farklı"

ozet = {"hog_svm": {"etiket": "HOG+SVM (referans)", "C": en_iyi[1], "n": 1,
                    "test_accuracy": [accuracy_score(yt, svm_tahmin), 0.0],
                    "test_macroF1": [f1_score(yt, svm_tahmin, average="macro"), 0.0]}}
dogru = {"hog_svm": {s: svm_tahmin == yt for s in range(5)}}
for k, ks in sorted(kosular.items()):
    v = lambda alan: [float(np.mean([r[alan] for r in ks.values()])), float(np.std([r[alan] for r in ks.values()], ddof=1))
                      if len(ks) > 1 else 0.0]
    ozet[k] = {"etiket": ETIKET.get(k, k), "n": len(ks), "test_accuracy": v("test_accuracy"),
               "test_macroF1": v("test_macroF1"), "test_rocauc_ovr": v("test_rocauc_ovr"),
               "dogrulama_macroF1": v("dogrulama_macroF1"), "egitim_suresi_sn": v("egitim_suresi_sn"),
               "cikarim_ms_goruntu": v("cikarim_ms_goruntu"), "parametre_M": ks[min(ks)]["parametre_M"],
               "egitilen_parametre_M": ks[min(ks)]["egitilen_parametre_M"],
               "secilen_epoch": [r["secilen_epoch"] for r in ks.values()]}
    dogru[k] = {s: np.array(r["test_olasilik"]).argmax(1) == yt for s, r in ks.items()}

testler = []
for a, b, deney_ad in KARSILASTIRMA:
    if a not in dogru or b not in dogru:
        continue
    for s in sorted(set(dogru[a]) & set(dogru[b])):
        bb, cc, p = mcnemar(dogru[a][s], dogru[b][s])
        testler.append({"deney": deney_ad, "A": a, "B": b, "seed": s, "yalniz_A_dogru": bb, "yalniz_B_dogru": cc, "p": p})

sonuc = {"ozet": ozet, "mcnemar": testler, "hog_svm_test_tahmin": svm_tahmin.tolist()}
(CIKTI / "ozet.json").write_text(json.dumps(sonuc, indent=1, ensure_ascii=False), encoding="utf-8")
for k, o in ozet.items():
    print(f"{o['etiket']:45s} n={o['n']} macro-F1={o['test_macroF1'][0]:.4f} ± {o['test_macroF1'][1]:.4f}")
for a, b, d in KARSILASTIRMA:
    ps = [t["p"] for t in testler if t["A"] == a and t["B"] == b]
    if ps:
        print(f"{d} {a} vs {b}: p<0.05 olan tohum {sum(p < 0.05 for p in ps)}/{len(ps)}")
