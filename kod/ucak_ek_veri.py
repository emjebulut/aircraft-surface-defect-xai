"""D9: Uçak fotoğrafı sayısını artırmak başarıyı artırır mı?
Ek veri: Roboflow dibya-dillip/aircraft-skin-defects-new-dataset v1 (CC BY 4.0), 1115 fotoğraf, artırmasız.
Kusur kutuları kesilip griye çevrilir, v21 gibi uyarlamalı kontrast eşitleme uygulanır ve YALNIZCA eğitime eklenir; doğrulama ve test katları ucak_aktarim.py ile aynıdır.
Koşullar: ek200 (~500 foto), ek400 (~700), ek1115 (~1420) ve kontrol "uzun" (ek veri yok, ek1115 ile eşit güncelleme sayısı).
Karşılaştırma tabanı: ucak_aktarim.py'nin imagenet_p100 koşuları.
Çalıştırma: py -3.10 kod/ucak_ek_veri.py ek1115 uzun ... ; ardından  py -3.10 kod/ucak_ek_veri.py ozet
"""
import json
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import torch
from PIL import Image
from scipy.stats import binomtest
from skimage import exposure

import ucak_aktarim as U

EK = U.KOK / "veri" / "ucak" / "ek_v1"
CIKTI = U.CIKTI / "ek_veri"
AD = {"paint-off": "paint-peel-off"}
KOSUL = {"ek200": (200, 15), "ek400": (400, 15), "ek1115": (1115, 15), "uzun": (0, 26)}  # (ek foto, epoch)
HAVUZ = ThreadPoolExecutor(4)


def yigin(imgs, y, idx, tf, rng=None):  # ucak_aktarim.yigin'in paralel hâli
    sira = rng.permutation(idx) if rng is not None else idx
    for i in range(0, len(sira), U.BATCH):
        j = sira[i:i + U.BATCH]
        yield torch.stack(list(HAVUZ.map(lambda t: tf(imgs[t]), j))), torch.as_tensor(y[j])


def esitle(kesit):
    """v21 kesitleri Roboflow'da "auto-contrast via adaptive equalization" görmüş; ek kesitlere de aynısı uygulanır."""
    a = exposure.equalize_adapthist(np.asarray(kesit), clip_limit=0.03)
    return Image.fromarray((a * 255).astype(np.uint8)).convert("RGB")


def ek_kesitler():
    satir, imgs = [], []
    for x in sorted(EK.rglob("*.xml")):
        im = Image.open(x.with_suffix(".jpg")).convert("L")
        for o in ET.parse(x).getroot().iter("object"):
            b = o.find("bndbox"); x1, y1, x2, y2 = (int(float(b.findtext(k))) for k in ("xmin", "ymin", "xmax", "ymax"))
            if x2 - x1 < 4 or y2 - y1 < 4:
                continue
            s = AD.get(o.findtext("name"), o.findtext("name"))
            satir.append(dict(yol=str(x), sinif=s, etiket=U.SINIFLAR.index(s), grup="ek_" + x.name.split("_jpg")[0], onek="ek"))
            imgs.append(esitle(im.crop((x1, y1, x2, y2))))
    return pd.DataFrame(satir), imgs


def calistir(kosullar):
    U.yigin = yigin
    df = U.katalog(); kl = U.katlar(df); imgs = [Image.open(p).convert("RGB") for p in df.yol]
    ek, ek_img = ek_kesitler(); n = len(df)
    tum = pd.concat([df, ek], ignore_index=True); imgs += ek_img; foto = np.array(sorted(ek.grup.unique()))
    for ad in kosullar:
        adet, U.EPOCH = KOSUL[ad]; U.KOSU = CIKTI / ad; U.KOSU.mkdir(parents=True, exist_ok=True)
        for k in range(U.KAT):
            sec = set(np.random.default_rng(500 + k).permutation(foto)[:adet])
            egt = np.concatenate([kl[k][0], n + np.where(ek.grup.isin(sec))[0]]).astype(int)
            assert not set(tum.grup.values[egt]) & set(df.grup.values[np.concatenate(kl[k][1:])]), "grup sızıntısı"
            print(ad, end=" ", flush=True); U.kos(tum, imgs, (egt, kl[k][1], kl[k][2]), k, "imagenet", 1.0, False)


def ozet():
    y = U.katalog().etiket.values; T, S = {}, {}
    for ad in ["taban", *KOSUL]:
        kok = U.CIKTI / "kosular" if ad == "taban" else CIKTI / ad
        rs = [json.loads((kok / f"imagenet_p100_k{k}.json").read_text(encoding="utf-8")) for k in range(U.KAT)]
        t = np.full(len(y), -1)
        for r in rs: t[r["test_idx"]] = r["test_tahmin"]
        T[ad] = t; f = [r["test_macroF1"] for r in rs]
        S[ad] = dict(macroF1_ort=float(np.mean(f)), macroF1_std=float(np.std(f, ddof=1)), kat=f, accuracy=float((t == y).mean()),
                     dogrulama=float(np.mean([r["dogrulama_macroF1"] for r in rs])), n_kesit=float(np.mean([r["n_egitim"] for r in rs])),
                     n_foto=float(np.mean([r["n_egitim_foto"] for r in rs])), sinif_f1=dict(zip(U.SINIFLAR, np.mean([r["test_sinif_f1"] for r in rs], 0).tolist())),
                     duyarlilik={s: float((t[y == i] == i).mean()) for i, s in enumerate(U.SINIFLAR)})
    for a, b in [("ek200", "taban"), ("ek400", "taban"), ("ek1115", "taban"), ("uzun", "taban"), ("ek1115", "uzun")]:
        da, db = T[a] == y, T[b] == y; p, q = int((da & ~db).sum()), int((~da & db).sum())
        S[f"{a}_vs_{b}"] = dict(yalniz_A=p, yalniz_B=q, p=float(binomtest(p, p + q).pvalue) if p + q else 1.0, kazanan_kat=int(sum(u > v for u, v in zip(S[a]["kat"], S[b]["kat"]))))
    (CIKTI / "ozet.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding="utf-8")
    for a, v in S.items():
        print(a, {k: (round(z, 4) if isinstance(z, float) else {m: round(w, 2) for m, w in z.items()} if isinstance(z, dict) else z) for k, z in v.items() if k != "kat"})


if __name__ == "__main__":
    ozet() if sys.argv[1:] == ["ozet"] else calistir(sys.argv[1:])
