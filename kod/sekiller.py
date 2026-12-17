"""Rapor/form için tüm şekiller. Eğitim yapmaz; eda.py ve pilot.py çıktılarını okur.
Çalıştırma: py -3.10 kod/sekiller.py  ->  sonuclar/sekiller/*.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from PIL import Image
from sklearn.metrics import confusion_matrix, f1_score

from veri import KOK, SINIFLAR, bolmeyi_yukle, kutulari_oku

CIKTI = KOK / "sonuclar" / "sekiller"
CIKTI.mkdir(parents=True, exist_ok=True)

# Doğrulanmış palet (dataviz referans paleti, açık tema)
MAVI, TURUNCU, CAMGOBEGI, SARI, KIRMIZI = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e34948"
MUREKKEP, IKINCIL, SOLUK, IZGARA, NOTR = "#0b0b0b", "#52514e", "#898781", "#e6e5e1", "#f0efec"
SIRALI = LinearSegmentedColormap.from_list("mavi", ["#f7fafe", "#cde2fb", "#86b6ef", "#2a78d6", "#1c5cab", "#0d366b"])
IKI_YONLU = LinearSegmentedColormap.from_list("iki", [KIRMIZI, NOTR, MAVI])
KISA = {"crazing": "Crazing", "inclusion": "Inclusion", "patches": "Patches", "pitted_surface": "Pitted\nsurface",
        "rolled-in_scale": "Rolled-in\nscale", "scratches": "Scratches"}

plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.labelsize": 9, "axes.edgecolor": SOLUK, "axes.labelcolor": IKINCIL, "axes.linewidth": 0.8,
    "xtick.color": IKINCIL, "ytick.color": IKINCIL, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "legend.frameon": False, "legend.fontsize": 8, "savefig.dpi": 300, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white", "text.color": MUREKKEP,
})


def yatay_izgara(ax):
    ax.yaxis.grid(True, color=IZGARA, lw=0.6)
    ax.set_axisbelow(True)


def kaydet(fig, ad):
    fig.savefig(CIKTI / ad, facecolor="white")
    plt.close(fig)


df = bolmeyi_yukle()
eda = json.loads((KOK / "sonuclar" / "eda" / "eda_rapor.json").read_text(encoding="utf-8"))
P = json.loads((KOK / "sonuclar" / "pilot" / "pilot_sonuclari.json").read_text(encoding="utf-8"))
S, EGRI = P["sonuc"], P["egriler"]
CAM = S["gradcam_kutu_ortusmesi"]
MODELLER = ["HOG+SVM", "SimpleCNN", "ResNet18", "EfficientNet-B0"]
DERIN = MODELLER[1:]
yt = np.array(S["test_gercek"])

# ---------------------------------------------------------------- Şekil: örnek görüntüler
fig, axes = plt.subplots(2, 6, figsize=(7.2, 2.75), gridspec_kw={"wspace": 0.06, "hspace": 0.08})
for j, s in enumerate(SINIFLAR):
    ornek = df[(df.sinif == s) & df.xml.notna()].sample(2, random_state=3)
    for i, (_, r) in enumerate(ornek.iterrows()):
        ax = axes[i, j]
        ax.imshow(Image.open(r.yol).convert("L"), cmap="gray", vmin=0, vmax=255)
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec=TURUNCU, lw=1.1))
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        if i == 0:
            ax.set_title(KISA[s].replace("\n", " "), fontsize=8.5)
kaydet(fig, "s1_ornekler.png")

# ---------------------------------------------------------------- Şekil: veri dağılımı
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.3})
ax = axes[0]
tab = df.groupby(["sinif", "bolum"]).size().unstack()[["egitim", "dogrulama", "test"]]
x = np.arange(len(SINIFLAR)); alt = np.zeros(len(SINIFLAR))
for kol, renk, ad in [("egitim", MAVI, "Eğitim"), ("dogrulama", TURUNCU, "Doğrulama"), ("test", CAMGOBEGI, "Test")]:
    v = tab[kol].values
    ax.bar(x, v, 0.62, bottom=alt, color=renk, label=ad, edgecolor="white", linewidth=1)
    alt += v
ax.set_xticks(x, [KISA[s].replace("\n", " ") for s in SINIFLAR], fontsize=7, rotation=35, ha="right", rotation_mode="anchor")
ax.set_ylabel("Görüntü sayısı"); ax.set_ylim(0, 340); yatay_izgara(ax)
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.13), handlelength=1, columnspacing=1)
ax.set_title("(a) Sınıf ve küme dağılımı", loc="left", pad=16)

ax = axes[1]
alanlar = {s: [] for s in SINIFLAR}
for _, r in df[df.xml.notna()].iterrows():
    for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
        alanlar[r.sinif].append((x2 - x1) * (y2 - y1) / 40000)
bp = ax.boxplot([alanlar[s] for s in SINIFLAR], widths=0.5, patch_artist=True, showfliers=True,
                medianprops=dict(color=MUREKKEP, lw=1.2), boxprops=dict(facecolor="#cde2fb", edgecolor=MAVI),
                whiskerprops=dict(color=MAVI), capprops=dict(color=MAVI),
                flierprops=dict(marker="o", ms=2.5, mfc=SOLUK, mec="none", alpha=0.6))
ax.set_xticks(range(1, 7), [KISA[s].replace("\n", " ") for s in SINIFLAR], fontsize=7, rotation=35, ha="right", rotation_mode="anchor")
ax.set_ylabel("Kutu alanı / görüntü alanı"); ax.set_ylim(0, 1.02); yatay_izgara(ax)
ax.set_title("(b) Kusur kutusu büyüklüğü", loc="left", pad=16)
kaydet(fig, "s2_dagilimlar.png")

# ---------------------------------------------------------------- Şekil: ana bulgu (doğruluk ≠ doğru yere bakma)
fig, ax = plt.subplots(figsize=(7.2, 2.7))
x = np.arange(len(MODELLER)); w = 0.34
f1 = [S[m]["test_macroF1"] for m in MODELLER]
pg = [CAM[m]["pointing_game"] if m in CAM else np.nan for m in MODELLER]
b1 = ax.bar(x - w / 2, f1, w, color=MAVI, label="Test macro-F1")
b2 = ax.bar(x + w / 2, pg, w, color=TURUNCU, label="Grad-CAM isabet oranı (pointing game)")
for b, v in list(zip(b1, f1)) + list(zip(b2, pg)):
    if not np.isnan(v):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}".replace(".", ","), ha="center", va="bottom",
                fontsize=8, color=MUREKKEP)
ax.text(x[0] + w / 2, 0.04, "uygulanamaz", ha="center", va="bottom", fontsize=7, color=SOLUK, rotation=90)
sans = CAM["ResNet18"]["sans_duzeyi_kutu_alani"]
ax.axhline(sans, color=IKINCIL, lw=0.9, ls=(0, (4, 3)))
ax.text(len(MODELLER) - 0.5, sans + 0.015, f"şans düzeyi (ortalama kutu alanı) = {sans:.2f}".replace(".", ","),
        ha="right", va="bottom", fontsize=7.5, color=IKINCIL)
ax.set_xticks(x, MODELLER); ax.set_ylim(0, 1.12); ax.set_yticks(np.arange(0, 1.01, 0.2))
ax.set_ylabel("Değer (0–1)"); yatay_izgara(ax)
ax.legend(loc="upper left", ncol=2, bbox_to_anchor=(0, 1.13), handlelength=1.2)
kaydet(fig, "s3_ana_bulgu.png")

# ---------------------------------------------------------------- Şekil: karmaşıklık matrisleri (2×2, büyük)
fig, axes = plt.subplots(2, 2, figsize=(7.2, 7.0), gridspec_kw={"wspace": 0.45, "hspace": 0.55})
for ax, m in zip(axes.flat, MODELLER):
    p = np.array(S["test_tahminleri"][m])
    cm = confusion_matrix(yt, p, labels=range(6))
    ax.imshow(cm, cmap=SIRALI, vmin=0, vmax=45)
    for i in range(6):
        for j in range(6):
            v = cm[i, j]
            ax.text(j, i, v if v else "·", ha="center", va="center", fontsize=8.5 if v else 8,
                    color="white" if v > 28 else (MUREKKEP if v else SOLUK), fontweight="bold" if i == j else "normal")
    etiket = [KISA[s] for s in SINIFLAR]
    ax.set_xticks(range(6), [e.replace("\n", " ") for e in etiket], fontsize=7, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(6), [e.replace("\n", " ") for e in etiket], fontsize=7)
    ax.set_xticks(np.arange(-.5, 6), minor=True); ax.set_yticks(np.arange(-.5, 6), minor=True)
    ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel("Tahmin edilen sınıf"); ax.set_ylabel("Gerçek sınıf")
    acc = (p == yt).mean(); mf1 = f1_score(yt, p, average="macro")
    ax.set_title(m, fontsize=10, loc="left", pad=16)
    ax.text(0, 1.015, f"Accuracy = {acc:.3f}   ·   macro-F1 = {mf1:.3f}".replace(".", ","), transform=ax.transAxes,
            fontsize=8, color=IKINCIL, va="bottom")
kaydet(fig, "s4_karmasiklik.png")

# ---------------------------------------------------------------- Şekil: eğitim eğrileri (küçük çoklu, tek eksen)
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, gridspec_kw={"hspace": 0.28, "wspace": 0.28})
for j, m in enumerate(DERIN):
    g = EGRI[m]; e = [r["epoch"] for r in g]
    ax = axes[0, j]
    ax.plot(e, [r["egitim_kayip"] for r in g], color=MAVI, lw=2, label="Eğitim")
    ax.plot(e, [r["dogr_kayip"] for r in g], color=TURUNCU, lw=2, label="Doğrulama")
    ax.set_title(m, fontsize=9.5); yatay_izgara(ax); ax.set_ylim(bottom=0)
    if j == 0:
        ax.set_ylabel("Çapraz entropi kaybı"); ax.legend(loc="upper right")
    ax = axes[1, j]
    ax.plot(e, [r["dogr_f1"] for r in g], color=TURUNCU, lw=2)
    se = S[m]["secilen_epoch"]
    ax.plot([se], [g[se - 1]["dogr_f1"]], "o", ms=7, mfc="white", mec=MUREKKEP, mew=1.5, zorder=3)
    ax.text(0.97, 0.06, f"seçilen epoch: {se}", transform=ax.transAxes, ha="right", fontsize=7.5, color=IKINCIL)
    ax.set_ylim(0.4, 1.04); yatay_izgara(ax); ax.set_xlabel("Epoch")
    if j == 0:
        ax.set_ylabel("Doğrulama macro-F1")
kaydet(fig, "s5_egitim_egrileri.png")

# ---------------------------------------------------------------- Şekil: sınıf bazlı açıklama kalitesi (iki yönlü ısı haritası)
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.2), gridspec_kw={"wspace": 0.08})
for ax, anahtar, baslik, norm, cmap, bicim in [
    (axes[0], "sinif_bazli_isabet", "(a) İsabet oranı", None, SIRALI, "{:.2f}"),
    (axes[1], "sinif_bazli_enerji_kazanci", "(b) Kutu içi enerji − şans düzeyi", TwoSlopeNorm(0, -0.25, 0.25), IKI_YONLU, "{:+.2f}"),
]:
    M = np.array([[CAM[m][anahtar][s] for s in SINIFLAR] for m in DERIN])
    ax.imshow(M, cmap=cmap, norm=norm, vmin=None if norm else 0, vmax=None if norm else 1, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            koyu = (M[i, j] > 0.62) if norm is None else abs(M[i, j]) > 0.17
            ax.text(j, i, bicim.format(M[i, j]).replace(".", ","), ha="center", va="center", fontsize=8,
                    color="white" if koyu else MUREKKEP)
    ax.set_xticks(range(6), [KISA[s] for s in SINIFLAR], fontsize=6.8)
    ax.set_yticks(range(3), DERIN if ax is axes[0] else [])
    ax.tick_params(axis="both", length=0)
    ax.set_xticks(np.arange(-.5, 6), minor=True); ax.set_yticks(np.arange(-.5, 3), minor=True)
    ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(baslik, loc="left", fontsize=9)
kaydet(fig, "s6_sinif_bazli_cam.png")

# ---------------------------------------------------------------- Şekil: Grad-CAM örnekleri
haritalar = np.load(KOK / "sonuclar" / "pilot" / "gradcam_ornekler.npz")
yollar = S["gradcam_ornek_yollari"]
satirlar = ["Görüntü"] + DERIN
fig, axes = plt.subplots(len(satirlar), 6, figsize=(7.2, 5.15), gridspec_kw={"wspace": 0.04, "hspace": 0.05})
for j, s in enumerate(SINIFLAR):
    yol, xml = yollar[s]
    gri = np.asarray(Image.open(yol).convert("L"))
    for i, satir in enumerate(satirlar):
        ax = axes[i, j]
        ax.imshow(gri, cmap="gray", vmin=0, vmax=255)
        if i > 0:
            ax.imshow(haritalar[f"{satir}|{s}"], cmap="inferno", alpha=0.55, vmin=0, vmax=1)
        for _, x1, y1, x2, y2 in kutulari_oku(xml):
            ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False,
                                       ec=TURUNCU if i == 0 else "white", lw=1.1 if i == 0 else 0.8,
                                       ls="-" if i == 0 else (0, (3, 2))))
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        if i == 0:
            ax.set_title(KISA[s].replace("\n", " "), fontsize=8.5)
        if j == 0:
            ax.set_ylabel(satir, fontsize=8.5, color=MUREKKEP, fontweight="bold")
sm = plt.cm.ScalarMappable(cmap="inferno", norm=plt.Normalize(0, 1))
cb = fig.colorbar(sm, ax=axes, fraction=0.015, pad=0.01)
cb.set_label("Grad-CAM önemi", fontsize=8); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=7)
kaydet(fig, "s7_gradcam.png")

print("Şekiller:", sorted(p.name for p in CIKTI.glob("*.png")))
