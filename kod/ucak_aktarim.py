"""İP5: Çelik (NEU-DET) kusurlarından uçak gövdesi kusurlarına aktarım.
Soru: Az uçak verisi varken, NEU-DET'te ince ayar yapılmış ResNet18 ile başlamak, doğrudan ImageNet ile
başlamaktan daha iyi mi?

Veri: Roboflow aircraft_skin_defects v21 (CC BY 4.0) — 5 sınıf, kusur kutuları önceden kesilmiş, gri tonlu,
artırmasız; 3379 kesit, 306 kaynak fotoğraf. Klasör: veri/ucak/v21/{train,valid,test}/*.jpg + *.xml
Değerlendirme: kaynak fotoğrafa göre gruplanmış, sınıf oranı korunmuş 5 katlı çapraz doğrulama (aynı fotoğrafın
kesitleri hiçbir zaman hem eğitimde hem testte olmaz). Her katın eğitim kısmından %15'lik gruplu bir doğrulama
ayrılır; model seçimi doğrulama macro-F1 ile yapılır.
Koşullar: başlangıç {scratch, imagenet, neu} × eğitim verisi oranı {%10, %25, %100} (tam ince ayar)
          + başlangıç {imagenet, neu} × %100 × dondurulmuş gövde (yalnızca sınıflandırıcı; özelliklerin kendisi)
"neu" katı k için NEU-DET ResNet18 tohum k ağırlıkları kullanılır (sonuclar/deneyler/agirliklar).
Sınıf dengesizliği (crack ve scratch az) nedeniyle kayıp sınıf ağırlıklı çapraz entropidir.
Çıktı: sonuclar/ucak/kosular/<ad>.json, sonuclar/ucak/ozet.json
Çalıştırma: py -3.10 kod/ucak_aktarim.py
"""
import os
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import json
import time
import xml.etree.ElementTree as ET
from collections import Counter

import numpy as np
import pandas as pd
import timm
import torch
import torch.nn as nn
from PIL import Image
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from torchvision import transforms as T

from deney import AGIRLIK, CIHAZ, ORT, STD, tohum_ayarla
from veri import KOK

VERI = KOK / "veri" / "ucak" / "v21"
CIKTI = KOK / "sonuclar" / "ucak"
KOSU = CIKTI / "kosular"
SINIFLAR = ["crack", "dent", "missing-head", "paint-peel-off", "scratch"]
KAT, EPOCH, BATCH, SEED = 5, 15, 64, 42
ORANLAR = [0.10, 0.25, 1.0]


def katalog():
    satir = []
    for b in ["train", "valid", "test"]:
        for x in sorted((VERI / b).glob("*.xml")):
            ad = ET.parse(x).getroot().find("object/name").text
            satir.append(dict(yol=str(x.with_suffix(".jpg")), sinif=ad, etiket=SINIFLAR.index(ad),
                              grup=x.name.split("_jpg")[0].split("_png")[0], onek=x.name.split("_")[0]))
    return pd.DataFrame(satir)


def katlar(df):
    """Gruplu + tabakalı 5 kat; her katın eğitiminden gruplu %15 doğrulama ayrılır (iç StratifiedGroupKFold)."""
    dis = StratifiedGroupKFold(KAT, shuffle=True, random_state=SEED)
    sonuc = []
    for k, (egt, tst) in enumerate(dis.split(df, df.etiket, df.grup)):
        ic = StratifiedGroupKFold(7, shuffle=True, random_state=SEED + k)  # 1/7 ≈ %15
        e_idx, d_idx = next(ic.split(df.iloc[egt], df.etiket.iloc[egt], df.grup.iloc[egt]))
        sonuc.append((egt[e_idx], egt[d_idx], tst))
    return sonuc


def alt_kume(df, idx, oran, k):
    """Eğitim gruplarının (fotoğrafların) yalnızca bir oranı kullanılır; her sınıftan en az 1 örnek kalması zorunlu."""
    if oran >= 1:
        return idx
    gruplar = df.grup.values[idx]
    essiz = np.array(sorted(set(gruplar)))
    for deneme in range(100):
        rng = np.random.default_rng(1000 * k + int(oran * 100) + deneme)
        sec = set(rng.choice(essiz, max(1, round(len(essiz) * oran)), replace=False))
        secilen = idx[np.isin(gruplar, list(sec))]
        if len(set(df.etiket.values[secilen])) == len(SINIFLAR):
            return secilen
    raise RuntimeError("alt küme tüm sınıfları içermiyor")


TF_E = T.Compose([T.Resize((224, 224)), T.RandomHorizontalFlip(), T.RandomVerticalFlip(), T.ColorJitter(0.2, 0.2),
                  T.ToTensor(), T.Normalize(ORT, STD)])
TF_D = T.Compose([T.Resize((224, 224)), T.ToTensor(), T.Normalize(ORT, STD)])


def model_kur(init, k):
    if init == "neu":
        net = timm.create_model("resnet18", pretrained=False, num_classes=6)
        net.load_state_dict(torch.load(AGIRLIK / f"resnet18_imagenet_s{k}.pt", weights_only=True))
        net.reset_classifier(len(SINIFLAR))
        return net
    return timm.create_model("resnet18", pretrained=(init == "imagenet"), num_classes=len(SINIFLAR))


def yigin(imgs, y, idx, tf, rng=None):
    sira = rng.permutation(idx) if rng is not None else idx
    for i in range(0, len(sira), BATCH):
        j = sira[i:i + BATCH]
        yield torch.stack([tf(imgs[t]) for t in j]), torch.as_tensor(y[j])


@torch.no_grad()
def tahmin(net, imgs, y, idx):
    net.eval()
    return torch.cat([net(x.to(CIHAZ)).softmax(1).cpu() for x, _ in yigin(imgs, y, idx, TF_D)]).numpy()


def kos(df, imgs, kat, k, init, oran, dondur):
    ad = f"{init}{'_dondur' if dondur else ''}_p{int(oran * 100):03d}_k{k}"
    yol = KOSU / f"{ad}.json"
    if yol.exists():
        return json.loads(yol.read_text(encoding="utf-8"))
    egt, dog, tst = kat
    egt = alt_kume(df, egt, oran, k)
    y = df.etiket.values
    tohum_ayarla(k)
    rng = np.random.default_rng(k)
    net = model_kur(init, k).to(CIHAZ)
    if dondur:
        for p in net.parameters():
            p.requires_grad = False
        for p in net.get_classifier().parameters():
            p.requires_grad = True
    lr = 1e-3 if (init == "scratch" or dondur) else 3e-4
    opt = torch.optim.AdamW([p for p in net.parameters() if p.requires_grad], lr=lr, weight_decay=1e-4)
    # küçük altkümelerde epoch başına adım az olur; toplam güncelleme sayısını en az 300 tutmak için epoch artar
    adim_ep = int(np.ceil(len(egt) / BATCH))
    epoch = max(EPOCH, int(np.ceil(300 / adim_ep)))
    zam = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epoch * adim_ep)
    say = np.bincount(y[egt], minlength=len(SINIFLAR))
    agirlik = torch.tensor(len(egt) / (len(SINIFLAR) * np.maximum(say, 1)), dtype=torch.float32, device=CIHAZ)
    en_iyi, durum, t0, egri = -1, None, time.time(), []
    for ep in range(epoch):
        net.train()
        if dondur:
            for m in net.modules():
                if isinstance(m, nn.modules.batchnorm._BatchNorm):
                    m.eval()
        for x, t in yigin(imgs, y, egt, TF_E, rng):
            x, t = x.to(CIHAZ), t.to(CIHAZ)
            kayip = nn.functional.cross_entropy(net(x), t, weight=agirlik)
            opt.zero_grad(); kayip.backward(); opt.step(); zam.step()
        f1 = f1_score(y[dog], tahmin(net, imgs, y, dog).argmax(1), average="macro")
        egri.append(round(float(f1), 4))
        if f1 > en_iyi:
            en_iyi, sec_ep = f1, ep + 1
            durum = {a: b.detach().clone() for a, b in net.state_dict().items()}
    net.load_state_dict(durum)
    p = tahmin(net, imgs, y, tst)
    sonuc = dict(ad=ad, init=init, oran=oran, dondur=dondur, kat=k, lr=lr, epoch=epoch, secilen_epoch=sec_ep,
                 n_egitim=int(len(egt)), n_egitim_foto=int(len(set(df.grup.values[egt]))), n_dogrulama=int(len(dog)),
                 n_test=int(len(tst)), dogrulama_macroF1=float(en_iyi), dogrulama_egrisi=egri,
                 test_macroF1=float(f1_score(y[tst], p.argmax(1), average="macro")),
                 test_accuracy=float(accuracy_score(y[tst], p.argmax(1))),
                 test_sinif_f1=f1_score(y[tst], p.argmax(1), average=None, labels=range(len(SINIFLAR))).tolist(),
                 test_idx=tst.tolist(), test_tahmin=p.argmax(1).tolist(), sure_sn=time.time() - t0)
    yol.write_text(json.dumps(sonuc), encoding="utf-8")
    print(f"{ad:22s} n={len(egt):5d} val={en_iyi:.3f} test macro-F1={sonuc['test_macroF1']:.3f} "
          f"({sonuc['sure_sn']:.0f}s)", flush=True)
    return sonuc


def ozetle(df, kosular):
    y = df.etiket.values
    ozet, gruplar = {}, {}
    for r in kosular:
        gruplar.setdefault((r["init"], r["dondur"], r["oran"]), []).append(r)
    for (init, dondur, oran), rs in sorted(gruplar.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        f = [r["test_macroF1"] for r in rs]
        tah = np.full(len(df), -1)
        for r in rs:
            tah[r["test_idx"]] = r["test_tahmin"]
        ozet[f"{init}{'_dondur' if dondur else ''}_p{int(oran * 100):03d}"] = dict(
            init=init, dondur=dondur, oran=oran, n_kat=len(rs), macroF1_ort=float(np.mean(f)),
            macroF1_std=float(np.std(f, ddof=1)), kat_macroF1=f,
            sinif_f1_ort=np.mean([r["test_sinif_f1"] for r in rs], 0).tolist(),
            havuz_macroF1=float(f1_score(y, tah, average="macro")),
            havuz_karisiklik=confusion_matrix(y, tah, labels=range(len(SINIFLAR))).tolist(),
            ort_egitim_kesit=float(np.mean([r["n_egitim"] for r in rs])),
            ort_egitim_foto=float(np.mean([r["n_egitim_foto"] for r in rs])), _tah=tah)
    # Katlar dışı (out-of-fold) tahminler üzerinde eşli McNemar: her kesit her koşulda tam bir kez tahmin edilir
    testler = []
    for a, b in [("neu", "imagenet"), ("imagenet", "scratch"), ("neu", "scratch")]:
        for oran in ORANLAR:
            ka, kb = f"{a}_p{int(oran * 100):03d}", f"{b}_p{int(oran * 100):03d}"
            if ka in ozet and kb in ozet:
                da, db = ozet[ka]["_tah"] == y, ozet[kb]["_tah"] == y
                bb, cc = int(np.sum(da & ~db)), int(np.sum(~da & db))
                fark = [x - z for x, z in zip(ozet[ka]["kat_macroF1"], ozet[kb]["kat_macroF1"])]
                testler.append(dict(A=ka, B=kb, yalniz_A_dogru=bb, yalniz_B_dogru=cc,
                                    p=float(binomtest(bb, bb + cc, 0.5).pvalue) if bb + cc else 1.0,
                                    kat_fark=fark, A_kazanan_kat=sum(d > 0 for d in fark)))
    if "neu_dondur_p100" in ozet and "imagenet_dondur_p100" in ozet:
        da, db = ozet["neu_dondur_p100"]["_tah"] == y, ozet["imagenet_dondur_p100"]["_tah"] == y
        bb, cc = int(np.sum(da & ~db)), int(np.sum(~da & db))
        testler.append(dict(A="neu_dondur_p100", B="imagenet_dondur_p100", yalniz_A_dogru=bb, yalniz_B_dogru=cc,
                            p=float(binomtest(bb, bb + cc, 0.5).pvalue) if bb + cc else 1.0))
    for v in ozet.values():
        v.pop("_tah")
    return ozet, testler


if __name__ == "__main__":
    KOSU.mkdir(parents=True, exist_ok=True)
    df = katalog()
    imgs = [Image.open(p).convert("RGB") for p in df.yol]
    kl = katlar(df)
    for k, (e, d, t) in enumerate(kl):
        assert not set(df.grup.values[e]) & set(df.grup.values[t]), "grup sızıntısı"
        assert not set(df.grup.values[d]) & set(df.grup.values[t]), "grup sızıntısı"
    veri_bilgi = dict(n_kesit=len(df), n_foto=int(df.grup.nunique()), sinif_sayisi=df.sinif.value_counts().to_dict(),
                      dosya_oneki_foto=df.groupby("onek").grup.nunique().to_dict(),
                      boyut_medyan=[float(np.median([im.size[0] for im in imgs])),
                                    float(np.median([im.size[1] for im in imgs]))],
                      kat_boyutlari=[dict(egitim=len(e), dogrulama=len(d), test=len(t),
                                          test_sinif=dict(Counter(df.sinif.values[t]))) for e, d, t in kl])
    print(json.dumps(veri_bilgi, ensure_ascii=False))
    plan = [(i, o, False) for o in ORANLAR for i in ["scratch", "imagenet", "neu"]] + \
           [(i, 1.0, True) for i in ["imagenet", "neu"]]
    kosular = []
    for init, oran, dondur in plan:
        for k in range(KAT):
            kosular.append(kos(df, imgs, kl[k], k, init, oran, dondur))
    ozet, testler = ozetle(df, kosular)
    (CIKTI / "ozet.json").write_text(json.dumps(dict(veri=veri_bilgi, siniflar=SINIFLAR, ozet=ozet, mcnemar=testler),
                                                indent=1, ensure_ascii=False), encoding="utf-8")
    for a, v in ozet.items():
        print(f"{a:22s} macro-F1 {v['macroF1_ort']:.3f} ± {v['macroF1_std']:.3f}  "
              f"sınıf F1 {[round(x, 2) for x in v['sinif_f1_ort']]}")
    for t in testler:
        print(f"{t['A']} vs {t['B']}: yalnız A doğru {t['yalniz_A_dogru']}, yalnız B doğru {t['yalniz_B_dogru']}, "
              f"p={t['p']:.4f}" + (f", A daha iyi kat {t['A_kazanan_kat']}/5" if "A_kazanan_kat" in t else ""))
    print("BİTTİ")
