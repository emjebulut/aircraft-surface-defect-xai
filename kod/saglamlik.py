"""İP6: Sağlamlık testi ve hata analizi.
Sağlamlık: test görüntülerine Gauss gürültüsü, bulanıklık ve parlaklık değişimi uygulanır (muayenedeki kamera
koşullarına benzetim); D1 ve D6 modelleri (5 tohum) ve HOG+SVM için macro-F1 düşüşü ölçülür.
Hata analizi: her test görüntüsünün kaç koşuda yanlış sınıflandırıldığı ve neyle karıştırıldığı.
Çıktı: sonuclar/saglamlik/saglamlik.json, sonuclar/saglamlik/hatalar.json
Çalıştırma: py -3.10 kod/saglamlik.py
"""
import json
from collections import Counter, defaultdict

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageFilter
from skimage.feature import hog
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from deney import AGIRLIK, CIHAZ, CIKTI as DENEY, donusumler, model_kur
from veri import KOK, SINIFLAR, bolmeyi_yukle

CIKTI = KOK / "sonuclar" / "saglamlik"
CIKTI.mkdir(parents=True, exist_ok=True)
TOHUMLAR = [0, 1, 2, 3, 4]
# (model, başlangıç, dosya öneki): D1 modelleri + D6 (gürültü/bulanıklık artırmalı) modelleri
D1 = [("simplecnn", "scratch", "simplecnn_scratch"), ("resnet18", "imagenet", "resnet18_imagenet"),
      ("efficientnet_b0", "imagenet", "efficientnet_b0_imagenet"),
      ("resnet18", "imagenet", "resnet18_imagenet_guclu"), ("efficientnet_b0", "imagenet", "efficientnet_b0_imagenet_guclu")]


def gurultu(img, sigma, rng):
    a = np.asarray(img, dtype=np.float32) / 255
    return Image.fromarray((np.clip(a + rng.normal(0, sigma, a.shape), 0, 1) * 255).astype(np.uint8))


BOZULMALAR = {"temiz": [None]}
BOZULMALAR["gurultu"] = [0.03, 0.06, 0.10]
BOZULMALAR["bulaniklik"] = [1, 2, 3]
BOZULMALAR["parlaklik"] = [0.6, 0.8, 1.2, 1.4]


def boz(img, tur, siddet, rng):
    if tur == "temiz":
        return img
    if tur == "gurultu":
        return gurultu(img, siddet, rng)
    if tur == "bulaniklik":
        return img.filter(ImageFilter.GaussianBlur(siddet))
    return ImageEnhance.Brightness(img).enhance(siddet)


df = bolmeyi_yukle()
kume = {b: df[df.bolum == b].reset_index(drop=True) for b in ["egitim", "dogrulama", "test"]}
test_img = [Image.open(p).convert("RGB") for p in kume["test"].yol]
yt = kume["test"].etiket.values
# Her bozulma bir kez, sabit tohumla üretilir; tüm modeller aynı bozuk görüntüleri görür
bozuk = {}
for tur, siddetler in BOZULMALAR.items():
    for s in siddetler:
        rng = np.random.default_rng(123)
        bozuk[(tur, s)] = [boz(im, tur, s, rng) for im in test_img]

# HOG+SVM referansı
hogf = lambda im: hog(np.asarray(im.convert("L"), dtype=np.float32) / 255, orientations=9,
                      pixels_per_cell=(16, 16), cells_per_block=(2, 2))
X = {b: np.stack([hogf(Image.open(p)) for p in v.yol]) for b, v in kume.items() if b != "test"}
C = max([0.1, 1, 10, 100], key=lambda c: f1_score(kume["dogrulama"].etiket, make_pipeline(StandardScaler(), SVC(C=c))
        .fit(X["egitim"], kume["egitim"].etiket).predict(X["dogrulama"]), average="macro"))
svm = make_pipeline(StandardScaler(), SVC(C=C)).fit(X["egitim"], kume["egitim"].etiket)

sonuc = defaultdict(dict)
for (tur, s), imgs in bozuk.items():
    p = svm.predict(np.stack([hogf(im) for im in imgs]))
    sonuc["hog_svm"][f"{tur}|{s}"] = [float(f1_score(yt, p, average="macro"))]

_, tf = donusumler(False)
for model_ad, init, anahtar in D1:
    for seed in TOHUMLAR:
        net = model_kur(model_ad, init).to(CIHAZ)
        net.load_state_dict(torch.load(AGIRLIK / f"{anahtar}_s{seed}.pt", weights_only=True)); net.eval()
        for (tur, s), imgs in bozuk.items():
            tahmin = []
            with torch.no_grad():
                for i in range(0, len(imgs), 64):
                    x = torch.stack([tf(im) for im in imgs[i:i + 64]]).to(CIHAZ)
                    tahmin.append(net(x).argmax(1).cpu())
            f1 = float(f1_score(yt, torch.cat(tahmin).numpy(), average="macro"))
            sonuc[anahtar].setdefault(f"{tur}|{s}", []).append(f1)
        print(anahtar, seed, {k: round(v[-1], 3) for k, v in sonuc[anahtar].items()}, flush=True)
        del net; torch.cuda.empty_cache()
(CIKTI / "saglamlik.json").write_text(json.dumps(sonuc, indent=1), encoding="utf-8")

# Hata analizi (temiz test kümesi, tüm koşular)
hatalar = defaultdict(lambda: {"yanlis_kosu": 0, "toplam_kosu": 0, "tahminler": Counter()})
karisiklik = defaultdict(Counter)
for p in DENEY.glob("*.json"):
    r = json.loads(p.read_text(encoding="utf-8"))
    tah = np.array(r["test_olasilik"]).argmax(1)
    yapilandirma = r["ad"].rsplit("_s", 1)[0]
    for yol, g, t in zip(r["test_yollar"], r["test_gercek"], tah):
        h = hatalar[yol]; h["toplam_kosu"] += 1; h["gercek"] = SINIFLAR[g]
        if g != t:
            h["yanlis_kosu"] += 1; h["tahminler"][SINIFLAR[t]] += 1
            karisiklik[yapilandirma][f"{SINIFLAR[g]} -> {SINIFLAR[t]}"] += 1
zor = sorted(((y, h) for y, h in hatalar.items() if h["yanlis_kosu"]), key=lambda kv: -kv[1]["yanlis_kosu"])
(CIKTI / "hatalar.json").write_text(json.dumps({
    "en_zor_goruntuler": [{"yol": y, "gercek": h["gercek"], "yanlis_kosu": h["yanlis_kosu"], "toplam_kosu": h["toplam_kosu"],
                           "tahminler": dict(h["tahminler"])} for y, h in zor[:30]],
    "karisiklik_ciftleri": {k: dict(v.most_common()) for k, v in karisiklik.items()},
}, indent=1, ensure_ascii=False), encoding="utf-8")
print("BİTTİ")
