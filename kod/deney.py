"""Tek bir eğitim koşusu (İP3). Ayarlar: model, başlangıç (imagenet/scratch), dondurma, veri artırma, tohum.
Bölme sabittir (seed=42, kod/veri.py); tohum yalnızca ağırlık başlatma, karıştırma ve artırmayı değiştirir.
Çıktı: sonuclar/deneyler/<ad>.json (+ ağırlıklar sonuclar/deneyler/agirliklar/<ad>.pt, depoya girmez)

Tek koşu:  py -3.10 kod/deney.py --model resnet18 --init imagenet --seed 0
Hepsi:     py -3.10 kod/deneyleri_calistir.py
"""
import os
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")  # deterministik cuBLAS için torch'tan önce

import argparse
import json
import random
import time

import numpy as np
import timm
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from torchvision import transforms as T

from veri import KOK, bolmeyi_yukle

CIKTI = KOK / "sonuclar" / "deneyler"
AGIRLIK = CIKTI / "agirliklar"
CIHAZ = "cuda" if torch.cuda.is_available() else "cpu"
ORT, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
EPOCH, BATCH = 15, 32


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


def model_kur(ad, init, n=6):
    if ad == "simplecnn":
        return SimpleCNN(n)
    return timm.create_model(ad, pretrained=(init == "imagenet"), num_classes=n)


def hedef_katman(model, ad):
    """Grad-CAM için son evrişim katmanı (İP4 de bunu kullanır)."""
    return {"simplecnn": lambda m: m.ozellik[-4], "resnet18": lambda m: m.layer4[-1],
            "resnet50": lambda m: m.layer4[-1], "efficientnet_b0": lambda m: m.conv_head}[ad](model)


def tohum_ayarla(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True, warn_only=True)


class GaussGurultu:
    """[0,1] aralığındaki tensöre rastgele şiddette Gauss gürültüsü ekler (sigma ~ U(0, smax))."""
    def __init__(self, smax=0.1):
        self.smax = smax

    def __call__(self, x):
        return (x + torch.randn_like(x) * torch.rand(1).item() * self.smax).clamp(0, 1)


def donusumler(artirma):
    """artirma: False (yok), True (standart: çevirme + renk), "guclu" (standart + gürültü + bulanıklık, D6)."""
    deger = T.Compose([T.Resize(224), T.ToTensor(), T.Normalize(ORT, STD)])
    if not artirma:
        return deger, deger
    adimlar = [T.Resize(224), T.RandomHorizontalFlip(), T.RandomVerticalFlip(), T.ColorJitter(0.2, 0.2)]
    if artirma == "guclu":
        adimlar.append(T.RandomApply([T.GaussianBlur(9, sigma=(0.1, 3.0))], p=0.5))
    adimlar.append(T.ToTensor())
    if artirma == "guclu":
        adimlar.append(T.RandomApply([GaussGurultu(0.1)], p=0.5))
    return T.Compose(adimlar + [T.Normalize(ORT, STD)]), deger


_BELLEK = {}


def goruntuler():
    """Tüm görüntüleri bir kez okuyup RAM'de tutar (1800 × 200×200, birkaç yüz MB)."""
    if not _BELLEK:
        df = bolmeyi_yukle()
        for b in ["egitim", "dogrulama", "test"]:
            t = df[df.bolum == b].reset_index(drop=True)
            _BELLEK[b] = ([Image.open(p).convert("RGB") for p in t.yol], t.etiket.values.astype(int), list(t.yol))
    return _BELLEK


def yigin(imgs, etiketler, tf, karistir, uret):
    sira = uret.permutation(len(imgs)) if karistir else np.arange(len(imgs))
    for i in range(0, len(sira), BATCH):
        idx = sira[i:i + BATCH]
        yield torch.stack([tf(imgs[j]) for j in idx]), torch.as_tensor(etiketler[idx])


@torch.no_grad()
def tahmin_et(model, imgs, etiketler, tf):
    model.eval(); olas, kayip = [], 0.0
    for x, t in yigin(imgs, etiketler, tf, False, None):
        o = model(x.to(CIHAZ))
        kayip += nn.functional.cross_entropy(o, t.to(CIHAZ), reduction="sum").item()
        olas.append(o.softmax(1).cpu())
    olas = torch.cat(olas).numpy()
    return olas, kayip / len(etiketler)


def ad_uret(model, init, dondur, artirma, seed):
    ek = "_guclu" if artirma == "guclu" else ("" if artirma else "_artirmasiz")
    return f"{model}_{init}{'_dondur' if dondur else ''}{ek}_s{seed}"


def kos(model="resnet18", init="imagenet", dondur=False, artirma=True, seed=0, lr=None):
    ad = ad_uret(model, init, dondur, artirma, seed)
    CIKTI.mkdir(parents=True, exist_ok=True); AGIRLIK.mkdir(parents=True, exist_ok=True)
    veri = goruntuler()
    tohum_ayarla(seed)
    uret = np.random.default_rng(seed)
    net = model_kur(model, init).to(CIHAZ)
    if dondur:  # yalnızca sınıflandırıcı eğitilir
        for p in net.parameters():
            p.requires_grad = False
        for p in net.get_classifier().parameters():
            p.requires_grad = True
    if lr is None:
        lr = 1e-3 if (model == "simplecnn" or init == "scratch" or dondur) else 3e-4
    opt = torch.optim.AdamW([p for p in net.parameters() if p.requires_grad], lr=lr, weight_decay=1e-4)
    zam = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EPOCH)
    tf_e, tf_d = donusumler(artirma)
    (xe, ye, _), (xd, yd, _), (xt, yt, yt_yol) = veri["egitim"], veri["dogrulama"], veri["test"]

    gecmis, en_iyi, t0 = [], (-1, 0), time.time()
    for ep in range(EPOCH):
        net.train()
        if dondur:  # dondurulmuş gövdede BatchNorm istatistikleri de sabit kalsın
            for m in net.modules():
                if isinstance(m, nn.modules.batchnorm._BatchNorm):
                    m.eval()
        top, n, dogru = 0.0, 0, 0
        for x, t in yigin(xe, ye, tf_e, True, uret):
            x, t = x.to(CIHAZ), t.to(CIHAZ)
            o = net(x); kayip = nn.functional.cross_entropy(o, t)
            opt.zero_grad(); kayip.backward(); opt.step()
            top += kayip.item() * len(t); n += len(t); dogru += (o.argmax(1) == t).sum().item()
        zam.step()
        p_d, k_d = tahmin_et(net, xd, yd, tf_d)
        f1_d = f1_score(yd, p_d.argmax(1), average="macro")
        gecmis.append(dict(epoch=ep + 1, egitim_kayip=top / n, egitim_acc=dogru / n, dogr_kayip=k_d,
                           dogr_acc=accuracy_score(yd, p_d.argmax(1)), dogr_f1=f1_d))
        if f1_d > en_iyi[0]:  # model seçim kriteri: doğrulama macro-F1 (test kümesine bakılmaz)
            en_iyi = (f1_d, ep + 1)
            torch.save(net.state_dict(), AGIRLIK / f"{ad}.pt")
    sure = time.time() - t0

    net.load_state_dict(torch.load(AGIRLIK / f"{ad}.pt", weights_only=True))
    p_t, _ = tahmin_et(net, xt, yt, tf_d)
    t1 = time.time(); tahmin_et(net, xt, yt, tf_d); cikarim_ms = (time.time() - t1) / len(yt) * 1000
    sonuc = {
        "ad": ad, "model": model, "init": init, "dondur": dondur, "artirma": artirma, "seed": seed, "lr": lr,
        "epoch": EPOCH, "batch": BATCH, "secilen_epoch": en_iyi[1], "dogrulama_macroF1": en_iyi[0],
        "egitim_suresi_sn": sure, "cikarim_ms_goruntu": cikarim_ms,
        "parametre_M": sum(p.numel() for p in net.parameters()) / 1e6,
        "egitilen_parametre_M": sum(p.numel() for p in net.parameters() if p.requires_grad) / 1e6,
        "test_accuracy": accuracy_score(yt, p_t.argmax(1)),
        "test_macroF1": f1_score(yt, p_t.argmax(1), average="macro"),
        "test_rocauc_ovr": roc_auc_score(yt, p_t, multi_class="ovr"),
        "test_gercek": yt.tolist(), "test_olasilik": np.round(p_t, 5).tolist(), "test_yollar": yt_yol,
        "egri": gecmis,
    }
    (CIKTI / f"{ad}.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    print(f"{ad}: test macro-F1={sonuc['test_macroF1']:.4f} acc={sonuc['test_accuracy']:.4f} "
          f"epoch={en_iyi[1]} süre={sure:.0f}s", flush=True)
    return sonuc


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--model", default="resnet18", choices=["simplecnn", "resnet18", "resnet50", "efficientnet_b0"])
    a.add_argument("--init", default="imagenet", choices=["imagenet", "scratch"])
    a.add_argument("--dondur", action="store_true")
    a.add_argument("--artirmasiz", action="store_true")
    a.add_argument("--guclu", action="store_true", help="gürültü + bulanıklık artırması (D6)")
    a.add_argument("--seed", type=int, default=0)
    g = a.parse_args()
    kos(g.model, g.init, g.dondur, "guclu" if g.guclu else not g.artirmasiz, g.seed)
