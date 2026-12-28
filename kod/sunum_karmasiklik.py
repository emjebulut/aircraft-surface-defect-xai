"""Slayt 9 için karmaşıklık matrisleri: dört model yan yana, sunumda okunacak yazı boyutunda.
Eğitim yapmaz; sonuç dosyalarını okur. Raporun şekli (sekil05_karmasiklik.png) değişmez.
Çıktı: sonuclar/rapor_sekilleri/sekil05b_karmasiklik_sunum.png, sonuclar/istatistik/karmasiklik_sunum.json
Çalıştırma: py -3.10 kod/sunum_karmasiklik.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from sklearn.metrics import confusion_matrix

from veri import KOK, SINIFLAR, bolmeyi_yukle

S = KOK / "sonuclar"
MUREKKEP, IKINCIL, SOLUK, TURUNCU = "#0b0b0b", "#52514e", "#898781", "#eb6834"
SIRALI = LinearSegmentedColormap.from_list("mavi", ["#f7fafe", "#cde2fb", "#86b6ef", "#2a78d6", "#1c5cab", "#0d366b"])
KISA = ["Crazing", "Inclusion", "Patches", "Pitted surface", "Rolled-in scale", "Scratches"]
MODELLER = [("HOG+SVM", None), ("SimpleCNN", "simplecnn_scratch"), ("ResNet18", "resnet18_imagenet"),
            ("EfficientNet-B0", "efficientnet_b0_imagenet")]
plt.rcParams.update({"font.family": "Arial", "text.color": MUREKKEP})

df = bolmeyi_yukle()
y = df[df.bolum == "test"].etiket.values
INC, PAT, PIT = (SINIFLAR.index(s) for s in ("inclusion", "patches", "pitted_surface"))


def matris(onek):
    if onek is None:
        t = json.loads((S / "istatistik" / "ozet.json").read_text(encoding="utf-8"))["hog_svm_test_tahmin"]
        return confusion_matrix(y, t, labels=range(6)), 1
    ps = [S / "deneyler" / f"{onek}_s{s}.json" for s in range(5)]
    return sum(confusion_matrix(y, np.array(json.loads(p.read_text(encoding="utf-8"))["test_olasilik"]).argmax(1),
                                labels=range(6)) for p in ps), len(ps)


fig, axes = plt.subplots(1, 4, figsize=(12.1, 3.55))
fig.subplots_adjust(left=0.105, right=0.995, top=0.84, bottom=0.235, wspace=0.09)
ozet = {}
for a, (ax, (ad, onek)) in enumerate(zip(axes, MODELLER)):
    cm, n = matris(onek)
    hata = int(cm.sum() - np.trace(cm))
    ozet[ad] = dict(kosu=n, toplam=int(cm.sum()), hata=hata, inc_pit=int(cm[INC, PIT] + cm[PIT, INC]),
                    patches_dogru=int(cm[PAT, PAT]), patches_toplam=int(cm[PAT].sum()))
    yuzde = cm / cm.sum(1, keepdims=True) * 100
    ax.imshow(yuzde, cmap=SIRALI, vmin=0, vmax=100)
    for i in range(6):
        for j in range(6):
            if cm[i, j]:
                p = yuzde[i, j]
                ax.text(j, i, f"{p:.0f}" if p >= 0.5 else "<1", ha="center", va="center", fontsize=12,
                        color="white" if p > 60 else MUREKKEP, fontweight="bold" if i == j else "normal")
    ax.set_xticks(range(6), KISA, fontsize=10, rotation=35, ha="right", rotation_mode="anchor", color=IKINCIL)
    ax.set_yticks(range(6), KISA if a == 0 else [], fontsize=11, color=IKINCIL)
    ax.set_xticks(np.arange(-.5, 6), minor=True); ax.set_yticks(np.arange(-.5, 6), minor=True)
    ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    vurgu = {"HOG+SVM": [(PAT, PAT)], "SimpleCNN": [(INC, PIT), (PIT, INC)]}.get(ad, [])
    for i, j in vurgu:
        ax.add_patch(plt.Rectangle((j - .47, i - .47), .94, .94, fill=False, ec=TURUNCU, lw=2.5, zorder=5))
    ax.text(0, 1.105, ad, transform=ax.transAxes, fontsize=14, fontweight="bold", va="bottom")
    ax.text(0, 1.02, f"{cm.sum()} tahminde {hata} hata", transform=ax.transAxes, fontsize=11, color=IKINCIL, va="bottom")
axes[0].set_ylabel("Gerçek sınıf", fontsize=11, color=IKINCIL)
fig.savefig(S / "rapor_sekilleri" / "sekil05b_karmasiklik_sunum.png", dpi=170, facecolor="white")
(S / "istatistik" / "karmasiklik_sunum.json").write_text(json.dumps(ozet, indent=1, ensure_ascii=False), encoding="utf-8")
print(ozet)
