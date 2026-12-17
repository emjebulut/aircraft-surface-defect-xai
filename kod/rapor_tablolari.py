"""Rapordaki tüm sayısal tablolar; değerler doğrudan sonuç dosyalarından hesaplanır (elle sayı yazılmaz).
Çıktı: sonuclar/rapor/tablolar.json (rapor üreticisi okur) ve sonuclar/rapor/tablolar.md (insan okuması için)
Çalıştırma: py -3.10 kod/rapor_tablolari.py
"""
import json
from collections import Counter, defaultdict

import numpy as np
from sklearn.metrics import precision_recall_fscore_support

from veri import KOK, SINIFLAR, bolmeyi_yukle

S = KOK / "sonuclar"
CIKTI = S / "rapor"
CIKTI.mkdir(parents=True, exist_ok=True)


def yukle(p):
    return json.loads(p.read_text(encoding="utf-8"))


def ms(v, n=3):
    v = np.asarray(v, float)
    return f"{v.mean():.{n}f} ± {v.std(ddof=1):.{n}f}".replace(".", ",") if len(v) > 1 else f"{v.mean():.{n}f}".replace(".", ",")


def f(v, n=3):
    return f"{v:.{n}f}".replace(".", ",")


OZ = yukle(S / "istatistik" / "ozet.json")
KOS = defaultdict(dict)
for p in (S / "deneyler").glob("*.json"):
    r = yukle(p)
    KOS[r["ad"].rsplit("_s", 1)[0]][r["seed"]] = r
yt = np.array(KOS["resnet18_imagenet"][0]["test_gercek"])
T = {}

# ---- T1 veri
df = bolmeyi_yukle()
tab = df.groupby(["sinif", "bolum"]).size().unstack()[["egitim", "dogrulama", "test"]]
T["veri_neu"] = {"basliklar": ["Sınıf", "Eğitim", "Doğrulama", "Test", "Toplam"],
                 "satirlar": [[s] + [int(tab.loc[s, b]) for b in ["egitim", "dogrulama", "test"]] + [int(tab.loc[s].sum())]
                              for s in SINIFLAR] +
                             [["Toplam"] + [int(tab[b].sum()) for b in ["egitim", "dogrulama", "test"]] + [int(tab.values.sum())]]}
UC = yukle(S / "ucak" / "ozet.json")
T["veri_ucak"] = {"basliklar": ["Sınıf", "Kesit sayısı", "Oran (%)"],
                  "satirlar": [[s, UC["veri"]["sinif_sayisi"][s], f(100 * UC["veri"]["sinif_sayisi"][s] / UC["veri"]["n_kesit"], 1)]
                               for s in UC["siniflar"]] + [["Toplam", UC["veri"]["n_kesit"], "100"]]}

# ---- T3 ana sonuçlar
SIRA = [("hog_svm", "D1", "HOG+SVM (referans)"), ("simplecnn_scratch", "D1", "SimpleCNN (sıfırdan)"),
        ("resnet18_imagenet", "D1", "ResNet18 (ImageNet, tam ince ayar)"),
        ("efficientnet_b0_imagenet", "D1", "EfficientNet-B0 (ImageNet, tam ince ayar)"),
        ("resnet18_scratch", "D2", "ResNet18 (sıfırdan)"), ("resnet18_imagenet_dondur", "D3", "ResNet18 (dondurulmuş gövde)"),
        ("efficientnet_b0_imagenet_dondur", "D3", "EfficientNet-B0 (dondurulmuş gövde)"),
        ("resnet18_imagenet_artirmasiz", "D4", "ResNet18 (veri artırmasız)"),
        ("resnet18_imagenet_guclu", "D6", "ResNet18 (+gürültü/bulanıklık artırması)"),
        ("efficientnet_b0_imagenet_guclu", "D6", "EfficientNet-B0 (+gürültü/bulanıklık artırması)")]
ETIKET = {k: e for k, _, e in SIRA}
satir = []
for k, d, et in SIRA:
    if k == "hog_svm":
        o = OZ["ozet"]["hog_svm"]
        satir.append([d, et, f(o["test_accuracy"][0]), f(o["test_macroF1"][0]), "–", "–", "–", "–", "–"])
        continue
    ks = KOS[k].values()
    r0 = KOS[k][0]
    satir.append([d, et, ms([r["test_accuracy"] for r in ks]), ms([r["test_macroF1"] for r in ks]),
                  ms([r["test_rocauc_ovr"] for r in ks], 4), (f(r0["egitilen_parametre_M"], 2) if r0["egitilen_parametre_M"] >= 0.01 else "<0,01") + " / " + f(r0["parametre_M"], 2),
                  f(np.mean([r["egitim_suresi_sn"] for r in ks]), 0), f(np.mean([r["cikarim_ms_goruntu"] for r in ks]), 2),
                  ", ".join(str(r["secilen_epoch"]) for r in ks)])
T["ana_sonuclar"] = {"basliklar": ["Deney", "Yapılandırma", "Accuracy", "Macro-F1", "ROC-AUC (OvR)",
                                   "Eğitilen / toplam param. (M)", "Eğitim süresi (s)", "Çıkarım (ms/görüntü)",
                                   "Seçilen epoch"], "satirlar": satir}

# ---- T4 McNemar özeti
grup = defaultdict(list)
for t in OZ["mcnemar"]:
    grup[(t["deney"], t["A"], t["B"])].append(t)
T["mcnemar"] = {"basliklar": ["Deney", "A", "B", "Yalnız A doğru (ort.)", "Yalnız B doğru (ort.)", "p < 0,05 olan tohum",
                              "p aralığı"],
                "satirlar": [[d, ETIKET[a], ETIKET[b], f(np.mean([t["yalniz_A_dogru"] for t in ts]), 1),
                              f(np.mean([t["yalniz_B_dogru"] for t in ts]), 1),
                              f"{sum(t['p'] < 0.05 for t in ts)}/{len(ts)}",
                              f"{min(t['p'] for t in ts):.2g} – {max(t['p'] for t in ts):.2g}".replace(".", ",")]
                             for (d, a, b), ts in grup.items()]}

# ---- T5 sınıf bazlı P/R/F1
sinif = []
for k in ["hog_svm", "simplecnn_scratch", "resnet18_imagenet", "efficientnet_b0_imagenet"]:
    if k == "hog_svm":
        prf = [precision_recall_fscore_support(yt, OZ["hog_svm_test_tahmin"], labels=range(6), zero_division=0)]
    else:
        prf = [precision_recall_fscore_support(yt, np.array(r["test_olasilik"]).argmax(1), labels=range(6), zero_division=0)
               for r in KOS[k].values()]
    P, R, F = (np.mean([x[i] for x in prf], 0) for i in range(3))
    for j, s in enumerate(SINIFLAR):
        sinif.append([ETIKET[k].split(" (")[0], s, f(P[j]), f(R[j]), f(F[j])])
T["sinif_bazli"] = {"basliklar": ["Model", "Sınıf", "Kesinlik (P)", "Duyarlılık (R)", "F1"], "satirlar": sinif}

# ---- T6 XAI
XAI = yukle(S / "xai" / "xai_sonuclari.json")
g = defaultdict(list)
for r in XAI:
    g[(r["model"], r["yontem"], r["katman"])].append(r)
AD = {"simplecnn": "SimpleCNN", "resnet18": "ResNet18", "efficientnet_b0": "EfficientNet-B0"}
T["xai"] = {"basliklar": ["Model", "Yöntem", "Hedef katman", "İsabet oranı", "Kutu içi enerji", "Şans (kutu alanı)",
                          "IoU", "IoU eşiği (doğrulamada)"],
            "satirlar": [[AD[m], y, k, ms([r["isabet"] for r in rs]), ms([r["enerji"] for r in rs]), f(rs[0]["sans"]),
                          ms([r["iou"] for r in rs]), ", ".join(f(r["iou_esigi"], 1) for r in rs)]
                         for (m, y, k), rs in g.items()]}

# ---- T7 sağlamlık
SAG = yukle(S / "saglamlik" / "saglamlik.json")
KOSUL = [("temiz|None", "Temiz"), ("gurultu|0.03", "Gürültü σ=0,03"), ("gurultu|0.06", "Gürültü σ=0,06"),
         ("gurultu|0.1", "Gürültü σ=0,10"), ("bulaniklik|1", "Bulanıklık r=1"), ("bulaniklik|2", "Bulanıklık r=2"),
         ("bulaniklik|3", "Bulanıklık r=3"), ("parlaklik|0.6", "Parlaklık ×0,6"), ("parlaklik|0.8", "Parlaklık ×0,8"),
         ("parlaklik|1.2", "Parlaklık ×1,2"), ("parlaklik|1.4", "Parlaklık ×1,4")]
MOD = [("hog_svm", "HOG+SVM"), ("simplecnn_scratch", "SimpleCNN"), ("resnet18_imagenet", "ResNet18"),
       ("efficientnet_b0_imagenet", "EfficientNet-B0"), ("resnet18_imagenet_guclu", "ResNet18 (D6)"),
       ("efficientnet_b0_imagenet_guclu", "EfficientNet-B0 (D6)")]
T["saglamlik"] = {"basliklar": ["Koşul"] + [a for _, a in MOD],
                  "satirlar": [[et] + [f(np.mean(SAG[m][k])) for m, _ in MOD] for k, et in KOSUL]}

# ---- T8 uçak aktarımı
O = UC["ozet"]
BAS = {"scratch": "Rastgele", "imagenet": "ImageNet", "neu": "ImageNet → NEU-DET"}
sat = []
for k, v in O.items():
    sat.append([BAS[v["init"]] + (" (dondurulmuş gövde)" if v["dondur"] else ""), f"%{int(v['oran'] * 100)}",
                f(v["ort_egitim_kesit"], 0), f(v["ort_egitim_foto"], 0), ms(v["kat_macroF1"]), f(v["havuz_macroF1"])] +
               [f(x, 2) for x in v["sinif_f1_ort"]])
sat.sort(key=lambda s: ("dondur" in s[0], int(s[1][1:]), ["Rastgele", "ImageNet", "ImageNet → NEU-DET"].index(s[0].split(" (")[0])))
T["ucak"] = {"basliklar": ["Başlangıç", "Veri", "Eğitim kesiti", "Eğitim foto.", "Macro-F1 (5 kat)", "Havuz macro-F1"] +
                          [f"F1 {s}" for s in UC["siniflar"]], "satirlar": sat}
T["ucak_mcnemar"] = {"basliklar": ["A", "B", "Yalnız A doğru", "Yalnız B doğru", "p", "A'nın daha iyi olduğu kat"],
                     "satirlar": [[t["A"], t["B"], t["yalniz_A_dogru"], t["yalniz_B_dogru"], f"{t['p']:.2g}".replace(".", ","),
                                   f"{t['A_kazanan_kat']}/5" if "A_kazanan_kat" in t else "–"] for t in UC["mcnemar"]]}

# ---- T9 en sık karışıklıklar (D1 derin modeller, 15 koşu)
H = yukle(S / "saglamlik" / "hatalar.json")
c = Counter()
for k in ["simplecnn_scratch", "resnet18_imagenet", "efficientnet_b0_imagenet"]:
    c.update(H["karisiklik_ciftleri"].get(k, {}))
T["karisiklik_ciftleri"] = {"basliklar": ["Gerçek → tahmin", "Hata sayısı (15 koşu toplamı)"],
                            "satirlar": [[a, n] for a, n in c.most_common(8)]}

# ---- metin içinde kullanılacak tekil sayılar
XS = {(m, y, k): np.mean([r["isabet"] for r in rs]) for (m, y, k), rs in g.items()}
T["sayilar"] = {
    "sans": f(np.mean([r["sans"] for r in XAI]), 2),
    "n_kosu_neu": sum(len(v) for v in KOS.values()), "n_kosu_ucak": sum(v["n_kat"] for v in O.values()),
    "hog_f1": f(OZ["ozet"]["hog_svm"]["test_macroF1"][0]), "hog_C": OZ["ozet"]["hog_svm"]["C"],
}
(CIKTI / "tablolar.json").write_text(json.dumps(T, indent=1, ensure_ascii=False), encoding="utf-8")
md = []
for ad, t in T.items():
    if ad == "sayilar":
        md.append(f"## sayılar\n{t}\n"); continue
    md.append(f"## {ad}\n| " + " | ".join(t["basliklar"]) + " |\n|" + "---|" * len(t["basliklar"]))
    md += ["| " + " | ".join(map(str, s)) + " |" for s in t["satirlar"]]
    md.append("")
(CIKTI / "tablolar.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
