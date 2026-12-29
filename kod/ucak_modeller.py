"""D10: Dört model uçak verisinde, eski veriyle ve ek 1115 fotoğrafla. Ayrıca D9'daki "uzun eğitim" bulgusunun ikinci tohumla tekrarı.
Katlar, test kesitleri ve ek veri D7/D9 ile aynıdır; ek kesitler yalnızca eğitime girer.
Koşullar: taban (15 epoch), ek1115 (15 epoch), uzun (ek veri yok, 26 epoch: ek1115 ile yaklaşık eşit güncelleme).
ResNet18'in ilk tohumu D7 (kosular/) ve D9'dan (ek_veri/) okunur; "resnet18_t2" ikinci tohumdur.
Görüntü dönüşümleri iş parçacıklarında çalıştığından koşular tohumlu ama bit düzeyinde birebir tekrarlanabilir değildir.
Çalıştırma: py -3.10 kod/ucak_modeller.py hog | simplecnn | efficientnet_b0 | resnet18_t2 ; ardından ozet
Çıktı: sonuclar/ucak/modeller/<model>/<koşul>/*.json, sonuclar/ucak/modeller/ozet.json  (biten koşu atlanır)
"""
import json
import sys

import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from scipy.stats import binomtest
from sklearn.metrics import f1_score

import ucak_aktarim as U
import ucak_ek_veri as E
from deney import SimpleCNN

CIKTI = U.CIKTI / "modeller"
KOSUL = {"taban": (False, 15), "ek1115": (True, 15), "uzun": (False, 26)}
MODEL = ["hog", "simplecnn", "resnet18", "resnet18_t2", "efficientnet_b0"]
INIT = {"simplecnn": "scratch", "resnet18_t2": "imagenet", "efficientnet_b0": "imagenet"}
_tohum = U.tohum_ayarla


def veri_hazirla():
    df = U.katalog(); kl = U.katlar(df); imgs = [Image.open(p).convert("RGB") for p in df.yol]
    ek, ek_img = E.ek_kesitler(); n = len(df)
    tum = pd.concat([df, ek], ignore_index=True)
    kat = {}
    for ad, (ekli, _) in KOSUL.items():
        for k, (e, d, t) in enumerate(kl):
            egt = np.concatenate([e, np.arange(n, len(tum))]).astype(int) if ekli else e
            assert not set(tum.grup.values[egt]) & set(df.grup.values[np.concatenate([d, t])]), "grup sızıntısı"
            assert max(d.max(), t.max()) < n, "ek veri doğrulama/teste giremez"
            kat[ad, k] = (egt, d, t)
    return tum, imgs + ek_img, kat


def derin(model, kosullar=KOSUL, katlar=range(U.KAT)):
    tum, imgs, kat = veri_hazirla()
    imgs = [im.resize((224, 224), Image.BILINEAR) for im in imgs]  # TF içindeki Resize ile aynı sonuç, bir kez yapılır
    kay = 10 if model == "resnet18_t2" else 0; uret = {}

    def tohum(k):
        _tohum(k + kay); uret["r"] = np.random.default_rng(k + kay)
    U.tohum_ayarla = tohum
    U.yigin = lambda im, y, idx, tf, rng=None: E.yigin(im, y, idx, tf, uret["r"] if rng is not None else None)
    U.model_kur = lambda init, k: SimpleCNN(len(U.SINIFLAR)) if model == "simplecnn" else \
        timm.create_model(model.removesuffix("_t2"), pretrained=True, num_classes=len(U.SINIFLAR))
    for ad in kosullar:
        U.EPOCH = KOSUL[ad][1]; U.KOSU = CIKTI / model / ad; U.KOSU.mkdir(parents=True, exist_ok=True)
        for k in katlar:
            print(model, ad, end=" ", flush=True); U.kos(tum, imgs, kat[ad, k], k, INIT[model], 1.0, False); torch.cuda.empty_cache()


def hog_svm():
    """D1'deki HOG+SVM ile aynı ayarlar; kesitler 200×200'e büyütülür, C doğrulamada seçilir, sınıflar ağırlıklandırılır."""
    from joblib import Parallel, delayed
    from skimage.feature import hog
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    tum, imgs, kat = veri_hazirla(); y = tum.etiket.values
    X = np.array(Parallel(6)(delayed(hog)(np.asarray(im.convert("L").resize((200, 200), Image.BILINEAR), np.float32) / 255, orientations=9,
                                          pixels_per_cell=(16, 16), cells_per_block=(2, 2)) for im in imgs), np.float32)
    for ad in ("taban", "ek1115"):
        (CIKTI / "hog" / ad).mkdir(parents=True, exist_ok=True)
        for k in range(U.KAT):
            yol = CIKTI / "hog" / ad / f"k{k}.json"
            if yol.exists():
                continue
            e, d, t = kat[ad, k]
            def dene(C):
                m = make_pipeline(StandardScaler(), SVC(C=C, class_weight="balanced", cache_size=800)).fit(X[e], y[e])
                return f1_score(y[d], m.predict(X[d]), average="macro"), C, m.predict(X[t])
            f, C, p = max(Parallel(4)(delayed(dene)(C) for C in (0.1, 1, 10, 100)), key=lambda s: s[0])
            yol.write_text(json.dumps(dict(C=C, dogrulama_macroF1=f, test_macroF1=f1_score(y[t], p, average="macro"),
                                           test_idx=t.tolist(), test_tahmin=p.tolist())), encoding="utf-8")
            print("hog", ad, k, C, round(f1_score(y[t], p, average="macro"), 3), flush=True)


def dosyalar(model, ad):
    if model == "hog":
        return [CIKTI / "hog" / ad / f"k{k}.json" for k in range(U.KAT)]
    kok = CIKTI / model / ad
    if model == "resnet18":
        kok = U.CIKTI / "kosular" if ad == "taban" else E.CIKTI / ad
    return [kok / f"{INIT.get(model, 'imagenet')}_p100_k{k}.json" for k in range(U.KAT)]


def ozet():
    y = U.katalog().etiket.values; T, S = {}, {}
    for m in MODEL:
        for ad in KOSUL:
            ds = dosyalar(m, ad)
            if not all(d.exists() for d in ds):
                continue
            rs = [json.loads(d.read_text(encoding="utf-8")) for d in ds]; t = np.full(len(y), -1)
            for r in rs: t[r["test_idx"]] = r["test_tahmin"]
            assert (t >= 0).all()
            f = [r["test_macroF1"] for r in rs]; T[m, ad] = t
            S[f"{m}|{ad}"] = dict(macroF1_ort=float(np.mean(f)), macroF1_std=float(np.std(f, ddof=1)), kat=f, accuracy=float((t == y).mean()),
                                  duyarlilik={s: float((t[y == i] == i).mean()) for i, s in enumerate(U.SINIFLAR)},
                                  f1={s: float(v) for s, v in zip(U.SINIFLAR, f1_score(y, t, average=None))})
    def test(a, b):
        da, db = T[a] == y, T[b] == y; p, q = int((da & ~db).sum()), int((~da & db).sum())
        return dict(A="|".join(a), B="|".join(b), yalniz_A=p, yalniz_B=q, p=float(binomtest(p, p + q).pvalue) if p + q else 1.0,
                    A_kazanan_kat=int(sum(u > v for u, v in zip(S["|".join(a)]["kat"], S["|".join(b)]["kat"]))))
    cift = [((m, a), (m, b)) for m in MODEL for a, b in (("ek1115", "taban"), ("uzun", "taban"), ("ek1115", "uzun"))]
    cift += [(("resnet18", "taban"), (m, "taban")) for m in ("hog", "simplecnn", "efficientnet_b0")]
    S["mcnemar"] = [test(a, b) for a, b in cift if a in T and b in T]
    (CIKTI / "ozet.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding="utf-8")
    for a, v in S.items():
        if a != "mcnemar": print(f"{a:26s} {v['macroF1_ort']:.3f} ± {v['macroF1_std']:.3f}  çatlak duy. {v['duyarlilik']['crack']:.2f}")
    for t in S["mcnemar"]: print(t)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        ozet() if a == "ozet" else hog_svm() if a == "hog" else derin(a)
