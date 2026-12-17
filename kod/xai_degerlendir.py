"""İP4: Açıklama haritalarının NEU-DET kusur kutularıyla nicel doğrulanması.
D1 modelleri × 5 tohum × {Grad-CAM, LayerCAM}; EfficientNet ve ResNet için hedef katman karşılaştırması.
Metrikler: isabet oranı (pointing game), kutu içi enerji, şans düzeyi (kutu alanı), eşiklenmiş harita IoU.
IoU eşiği doğrulama kümesinde seçilir, test kümesinde raporlanır.
Çıktı: sonuclar/xai/xai_sonuclari.json
Çalıştırma: py -3.10 kod/xai_degerlendir.py
"""
import json

import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAM, LayerCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

from deney import AGIRLIK, CIHAZ, donusumler, model_kur
from veri import KOK, SINIFLAR, bolmeyi_yukle, kutulari_oku

CIKTI = KOK / "sonuclar" / "xai"
CIKTI.mkdir(parents=True, exist_ok=True)
TOHUMLAR = [0, 1, 2, 3, 4]
ESIKLER = np.round(np.arange(0.1, 0.91, 0.1), 2)
YONTEMLER = {"Grad-CAM": GradCAM, "LayerCAM": LayerCAM}
# (model, başlangıç) -> {katman adı: katmanı döndüren fonksiyon}; ilk katman varsayılan (pilot ile aynı)
KATMANLAR = {
    ("simplecnn", "scratch"): {"son_conv": lambda m: m.ozellik[-4]},
    ("resnet18", "imagenet"): {"layer4": lambda m: m.layer4[-1], "layer3": lambda m: m.layer3[-1]},
    ("efficientnet_b0", "imagenet"): {"conv_head": lambda m: m.conv_head, "bn2": lambda m: m.bn2,
                                      "blocks[-1]": lambda m: m.blocks[-1]},
}

_, tf = donusumler(False)
df = bolmeyi_yukle()
kumeler = {b: df[(df.bolum == b) & df.xml.notna()].reset_index(drop=True) for b in ["dogrulama", "test"]}
maskeler, girdiler = {}, {}
for b, t in kumeler.items():
    for _, r in t.iterrows():
        m = np.zeros((200, 200), bool)
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            m[y1:y2, x1:x2] = True
        maskeler[r.yol] = m
        girdiler[r.yol] = tf(Image.open(r.yol).convert("RGB"))


def haritalar(model, yontem, katman, tablo):
    cam = yontem(model=model, target_layers=[katman])
    sonuc = []
    for i in range(0, len(tablo), 16):
        parca = tablo.iloc[i:i + 16]
        x = torch.stack([girdiler[p] for p in parca.yol]).to(CIHAZ)
        h = cam(input_tensor=x, targets=[ClassifierOutputTarget(int(e)) for e in parca.etiket])
        for hh in h:
            sonuc.append(np.asarray(Image.fromarray(hh.astype(np.float32)).resize((200, 200), Image.BILINEAR)))
    return sonuc


def iou(h, m, esik):
    b = h >= esik
    return (b & m).sum() / max((b | m).sum(), 1)


kayitlar = []
for (model_ad, init), katmanlar in KATMANLAR.items():
    for s in TOHUMLAR:
        ad = f"{model_ad}_{init}_s{s}"
        net = model_kur(model_ad, init).to(CIHAZ)
        net.load_state_dict(torch.load(AGIRLIK / f"{ad}.pt", weights_only=True)); net.eval()
        for katman_ad, katman in katmanlar.items():
            for y_ad, yontem in YONTEMLER.items():
                if katman_ad != list(katmanlar)[0] and y_ad != "Grad-CAM":
                    continue  # katman karşılaştırması yalnızca Grad-CAM ile
                hd = haritalar(net, yontem, katman(net), kumeler["dogrulama"])
                md = [maskeler[p] for p in kumeler["dogrulama"].yol]
                esik = max(ESIKLER, key=lambda e: np.mean([iou(h, m, e) for h, m in zip(hd, md)]))
                ht = haritalar(net, yontem, katman(net), kumeler["test"])
                t = kumeler["test"]
                satir = {"model": model_ad, "seed": s, "yontem": y_ad, "katman": katman_ad, "iou_esigi": float(esik),
                         "sinif": {}}
                isabet, enerji, alan, ious = [], [], [], []
                for (_, r), h in zip(t.iterrows(), ht):
                    m = maskeler[r.yol]
                    isabet.append(bool(m.flat[h.argmax()]))
                    enerji.append(float(h[m].sum() / (h.sum() + 1e-8)))
                    alan.append(float(m.mean()))
                    ious.append(float(iou(h, m, esik)))
                isabet, enerji, alan, ious = map(np.array, (isabet, enerji, alan, ious))
                satir.update(isabet=isabet.mean(), enerji=enerji.mean(), sans=alan.mean(), iou=ious.mean())
                for sn in SINIFLAR:
                    k = (t.sinif == sn).values
                    satir["sinif"][sn] = {"isabet": isabet[k].mean(), "enerji_kazanci": (enerji[k] - alan[k]).mean(),
                                          "iou": ious[k].mean()}
                kayitlar.append(satir)
                print(f"{ad:28s} {y_ad:9s} {katman_ad:10s} isabet={satir['isabet']:.3f} enerji={satir['enerji']:.3f} "
                      f"iou={satir['iou']:.3f}", flush=True)
        del net; torch.cuda.empty_cache()

(CIKTI / "xai_sonuclari.json").write_text(json.dumps(kayitlar, indent=1, ensure_ascii=False, default=float),
                                          encoding="utf-8")
print("BİTTİ")
