"""Ek kontrol: daha büyük model (ResNet50) NEU-DET'te fark yaratıyor mu? D1 ile aynı bölme, ayar ve beş tohum.
Doğruluk, Grad-CAM isabeti, gürültü başarısı ve ResNet18'e karşı McNemar testi raporlanır.
Çalıştırma: py -3.10 kod/resnet50_ek.py      Çıktı: sonuclar/resnet50/
"""
import json

import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAM
from scipy.stats import binomtest
from sklearn.metrics import f1_score

import deney
from deney import AGIRLIK, CIHAZ, CIKTI, goruntuler, kos, model_kur, tahmin_et
from odakli_egitim import TF_D, maske, puanla
from veri import KOK

EK = KOK / "sonuclar" / "resnet50"  # ana deney klasörüne yazılmaz; istatistik.py yalnız planlı koşuları okur


def gurultu(im, sigma, tohum):  # saglamlik.py'deki Gauss gürültüsü
    a = np.asarray(im, dtype=np.float32) / 255
    return Image.fromarray((np.clip(a + np.random.default_rng(tohum).normal(0, sigma, a.shape), 0, 1) * 255).astype(np.uint8))


if __name__ == "__main__":
    deney.CIKTI = EK
    xt, yt, yol = goruntuler()["test"]; mt = [maske(p) for p in yol]
    xg = [gurultu(im, 0.03, i) for i, im in enumerate(xt)]; kayit = []
    for s in range(5):
        ad = f"resnet50_imagenet_s{s}"
        if not (EK / f"{ad}.json").exists():
            kos("resnet50", "imagenet", seed=s)
        net = model_kur("resnet50", "scratch").to(CIHAZ)
        net.load_state_dict(torch.load(AGIRLIK / f"{ad}.pt", map_location=CIHAZ, weights_only=True)); net.eval()
        p = tahmin_et(net, xt, yt, TF_D)[0].argmax(1); q = tahmin_et(net, xg, yt, TF_D)[0].argmax(1)
        z = puanla(net, "resnet50", xt, yt, mt, GradCAM)
        r18 = np.argmax(json.loads((CIKTI / f"resnet18_imagenet_s{s}.json").read_text(encoding="utf-8"))["test_olasilik"], 1)
        b, c = int(((p == yt) & (r18 != yt)).sum()), int(((p != yt) & (r18 == yt)).sum())
        kayit.append(dict(seed=s, f1=f1_score(yt, p, average="macro"), f1_gurultu=f1_score(yt, q, average="macro"),
                          isabet=float(np.mean([a["isabet"] for a in z])), yalniz_r50=b, yalniz_r18=c,
                          p=float(binomtest(b, b + c).pvalue) if b + c else 1.0))
        print(kayit[-1], flush=True); torch.cuda.empty_cache()
    oz = {k: [float(np.mean([r[k] for r in kayit])), float(np.std([r[k] for r in kayit], ddof=1))] for k in ("f1", "f1_gurultu", "isabet")}
    (EK / "ozet.json").write_text(json.dumps(dict(ozet=oz, kosular=kayit), indent=1), encoding="utf-8")
    print(oz)
