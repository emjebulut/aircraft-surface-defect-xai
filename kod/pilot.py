"""Pilot deney (şekiller: kod/sekiller.py) (öneri formu "ön çalışma" bölümü için).

Aynı sızıntısız bölme üzerinde dört model:
  1) HOG + SVM      (klasik makine öğrenmesi referansı)
  2) SimpleCNN       (sıfırdan eğitilen basit CNN)
  3) ResNet18       (ImageNet ön eğitimli, tüm katmanlar ince ayar)
  4) EfficientNet-B0(ImageNet ön eğitimli, tüm katmanlar ince ayar)
Model seçimi doğrulama macro-F1'e göre yapılır; test kümesi yalnızca en sonda bir kez kullanılır.
Ardından Grad-CAM haritalarının NEU-DET kutularıyla örtüşmesi ölçülür.
Çalıştırma: py -3.10 kod/pilot.py
"""
import json
import random
import time

import numpy as np
import timm
import torch
import torch.nn as nn
from PIL import Image
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from skimage.feature import hog
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

from veri import KOK, SEED, SINIFLAR, bolmeyi_yukle, kutulari_oku

CIKTI = KOK / "sonuclar" / "pilot"
CIKTI.mkdir(parents=True, exist_ok=True)
CIHAZ = "cuda" if torch.cuda.is_available() else "cpu"


def tohum(s=SEED):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


df = bolmeyi_yukle()
kume = {b: df[df.bolum == b].reset_index(drop=True) for b in ["egitim", "dogrulama", "test"]}
sonuc = {"bolme_boyutlari": {b: len(v) for b, v in kume.items()}}

# ---------------------------------------------------------------- 1) HOG + SVM
def hog_oznitelik(yol):
    g = np.asarray(Image.open(yol).convert("L"), dtype=np.float32) / 255.0
    return hog(g, orientations=9, pixels_per_cell=(16, 16), cells_per_block=(2, 2))


t0 = time.time()
X = {b: np.stack([hog_oznitelik(p) for p in v.yol]) for b, v in kume.items()}
y = {b: v.etiket.values for b, v in kume.items()}
en_iyi = None
for C in [0.1, 1, 10, 100]:  # C, doğrulama kümesinde seçilir
    svm = make_pipeline(StandardScaler(), SVC(C=C, kernel="rbf"))  # ölçekleyici yalnızca eğitimden öğrenir
    svm.fit(X["egitim"], y["egitim"])
    f1 = f1_score(y["dogrulama"], svm.predict(X["dogrulama"]), average="macro")
    if en_iyi is None or f1 > en_iyi[0]:
        en_iyi = (f1, C, svm)
tahmin = {"HOG+SVM": en_iyi[2].predict(X["test"])}
sonuc["HOG+SVM"] = {"secilen_C": en_iyi[1], "dogrulama_macroF1": round(en_iyi[0], 4), "sure_sn": round(time.time() - t0, 1)}

# ---------------------------------------------------------------- 2-4) CNN'ler
ORT, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)  # ImageNet istatistikleri (ön eğitimli modellerle uyum)
egitim_tf = T.Compose([T.Resize(224), T.RandomHorizontalFlip(), T.RandomVerticalFlip(),
                       T.ColorJitter(0.2, 0.2), T.ToTensor(), T.Normalize(ORT, STD)])
deger_tf = T.Compose([T.Resize(224), T.ToTensor(), T.Normalize(ORT, STD)])


class NEU(Dataset):
    def __init__(self, tablo, tf):
        self.t, self.tf = tablo, tf

    def __len__(self):
        return len(self.t)

    def __getitem__(self, i):
        r = self.t.iloc[i]
        return self.tf(Image.open(r.yol).convert("RGB")), int(r.etiket)


class SimpleCNN(nn.Module):
    """4 evrişim bloğu (Conv-BN-ReLU-MaxPool) + global ortalama havuzlama + tam bağlı katman."""
    def __init__(self, n=6):
        super().__init__()
        bloklar, kanal = [], 3
        for c in [32, 64, 128, 256]:
            bloklar += [nn.Conv2d(kanal, c, 3, padding=1), nn.BatchNorm2d(c), nn.ReLU(), nn.MaxPool2d(2)]
            kanal = c
        self.ozellik = nn.Sequential(*bloklar)
        self.sinif = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(256, n))

    def forward(self, x):
        return self.sinif(self.ozellik(x))


MODELLER = {
    "SimpleCNN": dict(yap=lambda: SimpleCNN(), lr=1e-3, katman=lambda m: [m.ozellik[-4]]),
    "ResNet18": dict(yap=lambda: timm.create_model("resnet18", pretrained=True, num_classes=6), lr=3e-4,
                     katman=lambda m: [m.layer4[-1]]),
    "EfficientNet-B0": dict(yap=lambda: timm.create_model("efficientnet_b0", pretrained=True, num_classes=6), lr=3e-4,
                            katman=lambda m: [m.conv_head]),
}
EPOCH, BATCH = 15, 32


def degerlendir(model, yukleyici):
    model.eval(); ps, ys, kayip = [], [], 0.0
    with torch.no_grad():
        for x, t in yukleyici:
            o = model(x.to(CIHAZ)); kayip += nn.functional.cross_entropy(o, t.to(CIHAZ), reduction="sum").item()
            ps.append(o.argmax(1).cpu()); ys.append(t)
    ps, ys = torch.cat(ps).numpy(), torch.cat(ys).numpy()
    return kayip / len(ys), accuracy_score(ys, ps), f1_score(ys, ps, average="macro"), ps


yuk = lambda b, tf, karistir: DataLoader(NEU(kume[b], tf), batch_size=BATCH, shuffle=karistir, num_workers=0)
egitilmis, egriler = {}, {}
for ad, ayar in MODELLER.items():
    tohum()
    model = ayar["yap"]().to(CIHAZ)
    opt = torch.optim.AdamW(model.parameters(), lr=ayar["lr"], weight_decay=1e-4)
    zam = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EPOCH)
    tr, va = yuk("egitim", egitim_tf, True), yuk("dogrulama", deger_tf, False)
    gecmis, en_iyi_f1, t0 = [], -1, time.time()
    for ep in range(EPOCH):
        model.train(); top, n, dogru = 0.0, 0, 0
        for x, t in tr:
            x, t = x.to(CIHAZ), t.to(CIHAZ)
            o = model(x); kayip = nn.functional.cross_entropy(o, t)
            opt.zero_grad(); kayip.backward(); opt.step()
            top += kayip.item() * len(t); n += len(t); dogru += (o.argmax(1) == t).sum().item()
        zam.step()
        vk, vacc, vf1, _ = degerlendir(model, va)
        gecmis.append(dict(epoch=ep + 1, egitim_kayip=top / n, egitim_acc=dogru / n, dogr_kayip=vk, dogr_acc=vacc, dogr_f1=vf1))
        if vf1 > en_iyi_f1:  # model seçim kriteri: doğrulama macro-F1
            en_iyi_f1, en_iyi_ep = vf1, ep + 1
            torch.save(model.state_dict(), CIKTI / f"{ad}.pt")
        print(f"{ad} ep{ep + 1:02d} egitim_kayip={top / n:.3f} dogr_kayip={vk:.3f} dogr_f1={vf1:.4f}")
    model.load_state_dict(torch.load(CIKTI / f"{ad}.pt"))
    _, _, _, tahmin[ad] = degerlendir(model, yuk("test", deger_tf, False))
    egitilmis[ad], egriler[ad] = model, gecmis
    sonuc[ad] = {"lr": ayar["lr"], "secilen_epoch": en_iyi_ep, "dogrulama_macroF1": round(en_iyi_f1, 4),
                 "parametre_sayisi_M": round(sum(p.numel() for p in model.parameters()) / 1e6, 2),
                 "egitim_suresi_sn": round(time.time() - t0, 1)}

# ---------------------------------------------------------------- Test sonuçları
yt = y["test"]
tablo = []
for ad, p in tahmin.items():
    sonuc[ad]["test_accuracy"] = round(accuracy_score(yt, p), 4)
    sonuc[ad]["test_macroF1"] = round(f1_score(yt, p, average="macro"), 4)
    sonuc[ad]["test_sinif_raporu"] = classification_report(yt, p, target_names=SINIFLAR, output_dict=True, digits=4)
    tablo.append((ad, sonuc[ad]["test_accuracy"], sonuc[ad]["test_macroF1"]))

# ---------------------------------------------------------------- Grad-CAM ve kutu örtüşmesi
def kutu_maskesi(xml):
    m = np.zeros((200, 200), bool)
    for _, x1, y1, x2, y2 in kutulari_oku(xml):
        m[y1:y2, x1:x2] = True
    return m


test_kutulu = kume["test"][kume["test"].xml.notna()].reset_index(drop=True)
cam_sonuc, ornek_haritalar = {}, {}
for ad, model in egitilmis.items():
    model.eval()
    cam = GradCAM(model=model, target_layers=MODELLER[ad]["katman"](model))
    isabet, enerji, alan, sinif_enerji, sinif_isabet = [], [], [], {s: [] for s in SINIFLAR}, {s: [] for s in SINIFLAR}
    for i, r in test_kutulu.iterrows():
        x = deger_tf(Image.open(r.yol).convert("RGB")).unsqueeze(0).to(CIHAZ)
        h = cam(input_tensor=x, targets=[ClassifierOutputTarget(int(r.etiket))])[0]  # gerçek sınıf için
        h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((200, 200), Image.BILINEAR))
        m = kutu_maskesi(r.xml)
        isabet.append(bool(m.flat[h.argmax()]))  # pointing game: en sıcak nokta kutu içinde mi?
        sinif_isabet[r.sinif].append(isabet[-1])
        e = h[m].sum() / (h.sum() + 1e-8)  # ısı enerjisinin kutu içindeki oranı
        enerji.append(e); alan.append(m.mean()); sinif_enerji[r.sinif].append(e - m.mean())
        if i < 400 and r.sinif not in ornek_haritalar.get(ad, {}):
            ornek_haritalar.setdefault(ad, {})[r.sinif] = (r.yol, r.xml, h)
    cam_sonuc[ad] = {"pointing_game": round(float(np.mean(isabet)), 4),
                     "kutu_ici_enerji_orani": round(float(np.mean(enerji)), 4),
                     "sans_duzeyi_kutu_alani": round(float(np.mean(alan)), 4),
                     "sinif_bazli_isabet": {s: round(float(np.mean(v)), 3) for s, v in sinif_isabet.items()},
                     "sinif_bazli_enerji_kazanci": {s: round(float(np.mean(v)), 3) for s, v in sinif_enerji.items()}}
sonuc["gradcam_kutu_ortusmesi"] = cam_sonuc

np.savez_compressed(CIKTI / "gradcam_ornekler.npz", **{f"{ad}|{s}": h for ad, d in ornek_haritalar.items() for s, (_, _, h) in d.items()})
sonuc["gradcam_ornek_yollari"] = {s: [yol, xml] for s, (yol, xml, _) in ornek_haritalar["ResNet18"].items()}
sonuc["test_tahminleri"] = {ad: [int(v) for v in p] for ad, p in tahmin.items()}
sonuc["test_gercek"] = [int(v) for v in yt]

(CIKTI / "pilot_sonuclari.json").write_text(json.dumps({"sonuc": sonuc, "egriler": egriler}, indent=2, ensure_ascii=False), encoding="utf-8")
print("\n=== TEST ===")
for ad, acc, f1 in tablo:
    print(f"{ad:16s} acc={acc:.4f} macroF1={f1:.4f}")
print(json.dumps(cam_sonuc, indent=2, ensure_ascii=False))
