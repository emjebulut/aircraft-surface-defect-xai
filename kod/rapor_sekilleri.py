"""Rapor ve sunum için son şekiller (tüm deneyler bittikten sonra). Eğitim yapmaz; sonuç dosyalarını okur.
Grad-CAM örnek şekli için tohum 0 modellerini yükler (GPU varsa birkaç saniye).
Girdi: sonuclar/{deneyler,istatistik,xai,saglamlik,ucak}
Çıktı: sonuclar/rapor_sekilleri/sekilNN_*.png
Çalıştırma: py -3.10 kod/rapor_sekilleri.py
"""
import json
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from PIL import Image
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from sklearn.metrics import confusion_matrix

from deney import AGIRLIK, CIHAZ, donusumler, hedef_katman, model_kur
from veri import KOK, SINIFLAR, bolmeyi_yukle, kutulari_oku

S = KOK / "sonuclar"
CIKTI = S / "rapor_sekilleri"
CIKTI.mkdir(parents=True, exist_ok=True)

# Doğrulanmış palet (dataviz referans paleti, açık tema) — sekiller.py ile aynı
MAVI, TURUNCU, YESIL, SARI, KIRMIZI = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e34948"
MUREKKEP, IKINCIL, SOLUK, IZGARA, NOTR = "#0b0b0b", "#52514e", "#898781", "#e6e5e1", "#f0efec"
SIRALI = LinearSegmentedColormap.from_list("mavi", ["#f7fafe", "#cde2fb", "#86b6ef", "#2a78d6", "#1c5cab", "#0d366b"])
IKI_YONLU = LinearSegmentedColormap.from_list("iki", [KIRMIZI, NOTR, MAVI])
KISA = {"crazing": "Crazing", "inclusion": "Inclusion", "patches": "Patches", "pitted_surface": "Pitted surface",
        "rolled-in_scale": "Rolled-in scale", "scratches": "Scratches"}
# Model kimliği → renk (her şekilde aynı); HOG+SVM nötr gri
RENK = {"hog_svm": SOLUK, "simplecnn": YESIL, "resnet18": MAVI, "efficientnet_b0": TURUNCU}
AD = {"hog_svm": "HOG+SVM", "simplecnn": "SimpleCNN", "resnet18": "ResNet18", "efficientnet_b0": "EfficientNet-B0"}

plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.titlesize": 9.5, "axes.titleweight": "bold",
    "axes.labelsize": 9, "axes.edgecolor": SOLUK, "axes.labelcolor": IKINCIL, "axes.linewidth": 0.8,
    "xtick.color": IKINCIL, "ytick.color": IKINCIL, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "legend.frameon": False, "legend.fontsize": 8, "savefig.dpi": 300, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white", "text.color": MUREKKEP,
})


def tr(v, f="{:.3f}"):
    return f.format(v).replace(".", ",")


def izgara(ax, eksen="y"):
    getattr(ax, f"{eksen}axis").grid(True, color=IZGARA, lw=0.6)
    ax.set_axisbelow(True)


def ciplak(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def kaydet(fig, ad):
    # Türkçe ondalık ayırıcı: eksen sayılarında nokta yerine virgül
    from matplotlib.ticker import FuncFormatter, ScalarFormatter
    for ax in fig.axes:
        for eksen in (ax.xaxis, ax.yaxis):
            if isinstance(eksen.get_major_formatter(), ScalarFormatter):
                eksen.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    fig.savefig(CIKTI / ad, facecolor="white")
    plt.close(fig)
    print("  ", ad)


def yukle(p):
    return json.loads(p.read_text(encoding="utf-8"))


df = bolmeyi_yukle()
OZ = yukle(S / "istatistik" / "ozet.json")
KOS = defaultdict(dict)
for p in (S / "deneyler").glob("*.json"):
    r = yukle(p)
    KOS[r["ad"].rsplit("_s", 1)[0]][r["seed"]] = r
yt = np.array(KOS["resnet18_imagenet"][0]["test_gercek"])
XAI = yukle(S / "xai" / "xai_sonuclari.json")
SAG = yukle(S / "saglamlik" / "saglamlik.json")
HATA = yukle(S / "saglamlik" / "hatalar.json")
UC = yukle(S / "ucak" / "ozet.json")
UC_SINIF = UC["siniflar"]

# ======================================================================= 1. NEU-DET örnekleri
fig, axes = plt.subplots(2, 6, figsize=(7.2, 2.75), gridspec_kw={"wspace": 0.06, "hspace": 0.08})
for j, s in enumerate(SINIFLAR):
    for i, (_, r) in enumerate(df[(df.sinif == s) & df.xml.notna()].sample(2, random_state=3).iterrows()):
        ax = axes[i, j]
        ax.imshow(Image.open(r.yol).convert("L"), cmap="gray", vmin=0, vmax=255)
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec=TURUNCU, lw=1.1))
        ciplak(ax)
        if i == 0:
            ax.set_title(KISA[s], fontsize=8.5)
kaydet(fig, "sekil01_neu_ornekler.png")

# ======================================================================= 2. Uçak örnekleri + dağılım
import xml.etree.ElementTree as ET
UCAK = KOK / "veri" / "ucak" / "v21"
uc_kayit = []
for b in ["train", "valid", "test"]:
    for x in sorted((UCAK / b).glob("*.xml")):
        uc_kayit.append((x.with_suffix(".jpg"), ET.parse(x).getroot().find("object/name").text))
rng = np.random.default_rng(7)
fig = plt.figure(figsize=(7.2, 3.3))
gs = fig.add_gridspec(5, 8, width_ratios=[1] * 5 + [1.0, 1.6, 1.6], wspace=0.08, hspace=0.12)
for i, s in enumerate(UC_SINIF):
    secim = [k for k in uc_kayit if k[1] == s]
    for j, idx in enumerate(rng.choice(len(secim), 5, replace=False)):
        ax = fig.add_subplot(gs[i, j])
        im = Image.open(secim[idx][0]).convert("L")
        ax.imshow(im.resize((64, 64), Image.NEAREST), cmap="gray", vmin=0, vmax=255)
        ciplak(ax)
        ax.text(62, 62, f"{im.size[0]}×{im.size[1]}", color="white", fontsize=5.5, ha="right", va="bottom",
                bbox=dict(fc="black", ec="none", alpha=0.55, pad=0.6))
        if j == 0:
            ax.set_ylabel(s, fontsize=7.5, rotation=0, ha="right", va="center", color=MUREKKEP)
ax = fig.add_subplot(gs[:, 6:])
say = [UC["veri"]["sinif_sayisi"][s] for s in UC_SINIF]
y = np.arange(len(UC_SINIF))[::-1]
ax.barh(y, say, 0.6, color=MAVI)
for yy, v in zip(y, say):
    ax.text(v + 20, yy, str(v), va="center", fontsize=8)
ax.set_yticks(y, UC_SINIF, fontsize=8); ax.set_xlim(0, 1450); izgara(ax, "x")
ax.set_xlabel("Kusur kesiti sayısı")
ax.set_title(f"{UC['veri']['n_kesit']} kesit · {UC['veri']['n_foto']} fotoğraf", loc="left", fontsize=8.5)
kaydet(fig, "sekil02_ucak_veri.png")

# ======================================================================= 3. Model karşılaştırması (5 tohum, nokta grafiği)
SATIR = [  # (anahtar, etiket, deney)
    ("hog_svm", "HOG+SVM (referans)", "D1"), ("simplecnn_scratch", "SimpleCNN (sıfırdan)", "D1"),
    ("resnet18_imagenet", "ResNet18 (ImageNet)", "D1"), ("efficientnet_b0_imagenet", "EfficientNet-B0 (ImageNet)", "D1"),
    ("resnet18_scratch", "ResNet18 (sıfırdan)", "D2"),
    ("resnet18_imagenet_dondur", "ResNet18 (dondurulmuş gövde)", "D3"),
    ("efficientnet_b0_imagenet_dondur", "EfficientNet-B0 (dondurulmuş gövde)", "D3"),
    ("resnet18_imagenet_artirmasiz", "ResNet18 (artırmasız)", "D4"),
    ("resnet18_imagenet_guclu", "ResNet18 (gürültü+bulanıklık art.)", "D6"),
    ("efficientnet_b0_imagenet_guclu", "EfficientNet-B0 (gürültü+bulanıklık art.)", "D6"),
]
fig, ax = plt.subplots(figsize=(7.2, 3.9))
yy = np.arange(len(SATIR))[::-1].astype(float)
onceki = None
for y0, (k, et, d) in zip(yy, SATIR):
    model = "hog_svm" if k == "hog_svm" else next(m for m in ["simplecnn", "resnet18", "efficientnet_b0"] if k.startswith(m))
    if k == "hog_svm":
        v = [OZ["ozet"]["hog_svm"]["test_macroF1"][0]]
    else:
        v = [KOS[k][s]["test_macroF1"] for s in sorted(KOS[k])]
    jit = np.linspace(-0.12, 0.12, len(v)) if len(v) > 1 else [0]
    ax.scatter(v, y0 + np.array(jit), s=22, color=RENK[model], alpha=0.55, lw=0, zorder=3)
    ax.plot([np.mean(v)] * 2, [y0 - 0.3, y0 + 0.3], color=MUREKKEP, lw=2, zorder=4, solid_capstyle="round")
    ax.text(1.003, y0, tr(np.mean(v)) + (f" ± {tr(np.std(v, ddof=1))}" if len(v) > 1 else ""), va="center", fontsize=7.5)
    if d != onceki:
        ax.text(-0.44, y0, d, fontsize=8.5, fontweight="bold", color=IKINCIL, va="center", ha="left",
                transform=ax.get_yaxis_transform())
        if onceki is not None:
            ax.axhline(y0 + 0.5, color=IZGARA, lw=0.8)
        onceki = d
ax.set_yticks(yy, [s[1] for s in SATIR], fontsize=8)
ax.set_xlim(0.9, 1.0); ax.set_ylim(-0.6, len(SATIR) - 0.4)
ax.set_xticks(np.arange(0.90, 1.001, 0.02), [tr(x, "{:.2f}") for x in np.arange(0.90, 1.001, 0.02)])
izgara(ax, "x"); ax.set_xlabel("Test macro-F1 (nokta: tek tohum, çizgi: 5 tohum ortalaması)")
ax.tick_params(axis="y", length=0)
kaydet(fig, "sekil03_model_karsilastirma.png")

# ======================================================================= 4. Eğitim eğrileri (D1, 5 tohum ortalaması ve aralığı)
D1 = [("simplecnn_scratch", "simplecnn"), ("resnet18_imagenet", "resnet18"), ("efficientnet_b0_imagenet", "efficientnet_b0")]
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, gridspec_kw={"hspace": 0.3, "wspace": 0.28})
for j, (k, m) in enumerate(D1):
    E = np.arange(1, 16)
    for i, (alanlar, ylab) in enumerate([((("egitim_kayip", "Eğitim", MAVI), ("dogr_kayip", "Doğrulama", TURUNCU)),
                                           "Çapraz entropi kaybı"),
                                          ((("dogr_f1", "Doğrulama", TURUNCU),), "Doğrulama macro-F1")]):
        ax = axes[i, j]
        for alan, et, renk in alanlar:
            M = np.array([[g[alan] for g in KOS[k][s]["egri"]] for s in sorted(KOS[k])])
            ax.fill_between(E, M.min(0), M.max(0), color=renk, alpha=0.15, lw=0)
            ax.plot(E, M.mean(0), color=renk, lw=2, label=et)
        izgara(ax)
        if i == 0:
            ax.set_title(AD[m]); ax.set_ylim(bottom=0)
            if j == 0:
                ax.legend(loc="upper right")
        else:
            ax.set_ylim(0, 1.02); ax.set_xlabel("Epoch")
            se = [KOS[k][s]["secilen_epoch"] for s in sorted(KOS[k])]
            ax.text(0.97, 0.06, "seçilen epoch: " + ", ".join(map(str, se)), transform=ax.transAxes, ha="right",
                    fontsize=7, color=IKINCIL)
        if j == 0:
            ax.set_ylabel(ylab)
kaydet(fig, "sekil04_egitim_egrileri.png")

# ======================================================================= 5. Karmaşıklık matrisleri (satır-normalize, 5 tohum toplamı)
fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.9), gridspec_kw={"wspace": 0.5, "hspace": 0.6})
for ax, (k, m) in zip(axes.flat, [("hog_svm", "hog_svm")] + D1):
    if k == "hog_svm":
        cm = confusion_matrix(yt, OZ["hog_svm_test_tahmin"], labels=range(6)); n = 1
    else:
        cm = sum(confusion_matrix(yt, np.array(KOS[k][s]["test_olasilik"]).argmax(1), labels=range(6)) for s in KOS[k])
        n = len(KOS[k])
    yuzde = cm / cm.sum(1, keepdims=True) * 100
    ax.imshow(yuzde, cmap=SIRALI, vmin=0, vmax=100)
    for i in range(6):
        for j in range(6):
            v = yuzde[i, j]
            ax.text(j, i, (f"{v:.0f}" if v >= 0.5 else ("<1" if cm[i, j] else "·")), ha="center", va="center",
                    fontsize=8, color="white" if v > 60 else (MUREKKEP if cm[i, j] else SOLUK),
                    fontweight="bold" if i == j else "normal")
    et = [KISA[s] for s in SINIFLAR]
    ax.set_xticks(range(6), et, fontsize=7, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(6), et, fontsize=7)
    ax.set_xticks(np.arange(-.5, 6), minor=True); ax.set_yticks(np.arange(-.5, 6), minor=True)
    ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel("Tahmin edilen sınıf"); ax.set_ylabel("Gerçek sınıf")
    ax.set_title(AD[m], loc="left", pad=16)
    ax.text(0, 1.015, f"satır yüzdesi · {n} koşu × 270 test görüntüsü" if n > 1 else "satır yüzdesi · 270 test görüntüsü",
            transform=ax.transAxes, fontsize=7.5, color=IKINCIL, va="bottom")
kaydet(fig, "sekil05_karmasiklik.png")

# ======================================================================= 6. XAI özeti: isabet oranı (model × yöntem) ve katman karşılaştırması
def xai_sec(model, yontem, katman=None):
    return [r for r in XAI if r["model"] == model and r["yontem"] == yontem and (katman is None or r["katman"] == katman)]


VARS = {"simplecnn": "son_conv", "resnet18": "layer4", "efficientnet_b0": "conv_head"}
sans = float(np.mean([r["sans"] for r in XAI]))
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.3})
ax = axes[0]
for i, m in enumerate(VARS):
    for dx, y_ad, dolgu in [(-0.18, "Grad-CAM", True), (0.18, "LayerCAM", False)]:
        v = [r["isabet"] for r in xai_sec(m, y_ad, VARS[m])]
        ax.bar(i + dx, np.mean(v), 0.32, color=RENK[m] if dolgu else "white", edgecolor=RENK[m], lw=1.5,
               hatch=None if dolgu else "////")
        ax.scatter(i + dx + np.linspace(-0.08, 0.08, len(v)), v, s=9, color=MUREKKEP, zorder=3, lw=0)
        ax.text(i + dx, max(v) + 0.025, tr(np.mean(v), "{:.2f}"), ha="center", fontsize=7.5)
ax.axhline(sans, color=IKINCIL, lw=0.9, ls=(0, (4, 3)))
ax.set_xticks(range(3), [AD[m] for m in VARS]); ax.set_ylim(0, 1); ax.set_ylabel("İsabet oranı (pointing game)")
izgara(ax)
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
ax.legend(handles=[Patch(fc=IKINCIL, ec=IKINCIL, label="Grad-CAM"), Patch(fc="white", ec=IKINCIL, hatch="////", label="LayerCAM"),
                   Line2D([], [], color=IKINCIL, lw=0.9, ls=(0, (4, 3)), label=f"şans düzeyi ({tr(sans, '{:.2f}')})")],
          loc="upper right", ncol=3, fontsize=7.3, handlelength=1.6, columnspacing=1)
ax.set_title("(a) Model ve yöntem", loc="left")
ax = axes[1]
KAT = [("resnet18", "layer3"), ("resnet18", "layer4"), ("efficientnet_b0", "bn2"), ("efficientnet_b0", "blocks[-1]"),
       ("efficientnet_b0", "conv_head")]
for i, (m, k) in enumerate(KAT):
    v = [r["isabet"] for r in xai_sec(m, "Grad-CAM", k)]
    ax.bar(i, np.mean(v), 0.6, color=RENK[m])
    ax.scatter(i + np.linspace(-0.12, 0.12, len(v)), v, s=9, color=MUREKKEP, zorder=3, lw=0)
    ax.text(i, max(v) + 0.025, tr(np.mean(v), "{:.2f}"), ha="center", fontsize=7.5)
ax.axhline(sans, color=IKINCIL, lw=0.9, ls=(0, (4, 3)))
ax.set_xticks(range(len(KAT)), [f"{k}" for _, k in KAT], fontsize=7.5, rotation=20, ha="right", rotation_mode="anchor")
ax.text(0.5, -0.27, "ResNet18", transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=MAVI, fontweight="bold")
ax.text(3, -0.27, "EfficientNet-B0", transform=ax.get_xaxis_transform(), ha="center", fontsize=8, color=TURUNCU,
        fontweight="bold")
ax.set_ylim(0, 1); izgara(ax); ax.set_title("(b) Hedef katman (Grad-CAM)", loc="left")
kaydet(fig, "sekil06_xai_ozet.png")

# ======================================================================= 7. Sınıf bazlı açıklama kalitesi (Grad-CAM, varsayılan katman)
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.2), gridspec_kw={"wspace": 0.08})
for ax, anahtar, baslik, norm, cmap, bicim in [
    (axes[0], "isabet", "(a) İsabet oranı", None, SIRALI, "{:.2f}"),
    (axes[1], "enerji_kazanci", "(b) Kutu içi enerji − şans düzeyi", TwoSlopeNorm(0, -0.25, 0.25), IKI_YONLU, "{:+.2f}"),
]:
    M = np.array([[np.mean([r["sinif"][s][anahtar] for r in xai_sec(m, "Grad-CAM", VARS[m])]) for s in SINIFLAR]
                  for m in VARS])
    ax.imshow(M, cmap=cmap, norm=norm, vmin=None if norm else 0, vmax=None if norm else 1, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            koyu = (M[i, j] > 0.62) if norm is None else abs(M[i, j]) > 0.17
            ax.text(j, i, tr(M[i, j], bicim), ha="center", va="center", fontsize=8, color="white" if koyu else MUREKKEP)
    ax.set_xticks(range(6), [KISA[s].replace(" ", "\n") for s in SINIFLAR], fontsize=6.8)
    ax.set_yticks(range(3), [AD[m] for m in VARS] if ax is axes[0] else [])
    ax.set_xticks(np.arange(-.5, 6), minor=True); ax.set_yticks(np.arange(-.5, 3), minor=True)
    ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(baslik, loc="left", fontsize=9)
kaydet(fig, "sekil07_xai_sinif.png")

# ======================================================================= 8. Grad-CAM örnekleri (tohum 0 modelleri)
_, tf = donusumler(False)
test = df[(df.bolum == "test") & df.xml.notna()]
ornek = {s: test[test.sinif == s].iloc[0] for s in SINIFLAR}
satirlar = ["Görüntü"] + [AD[m] for _, m in D1]
fig, axes = plt.subplots(4, 6, figsize=(7.2, 5.15), gridspec_kw={"wspace": 0.04, "hspace": 0.05})
for i, (k, m) in enumerate(D1, 1):
    init = k.split("_")[-1]
    net = model_kur(m, init).to(CIHAZ)
    net.load_state_dict(torch.load(AGIRLIK / f"{k}_s0.pt", weights_only=True)); net.eval()
    cam = GradCAM(model=net, target_layers=[hedef_katman(net, m)])
    for j, s in enumerate(SINIFLAR):
        r = ornek[s]
        h = cam(input_tensor=tf(Image.open(r.yol).convert("RGB")).unsqueeze(0).to(CIHAZ),
                targets=[ClassifierOutputTarget(int(r.etiket))])[0]
        axes[i, j].imshow(np.asarray(Image.open(r.yol).convert("L")), cmap="gray", vmin=0, vmax=255)
        axes[i, j].imshow(np.asarray(Image.fromarray(h.astype(np.float32)).resize((200, 200), Image.BILINEAR)),
                          cmap="inferno", alpha=0.55, vmin=0, vmax=1)
    del net; torch.cuda.empty_cache()
for j, s in enumerate(SINIFLAR):
    r = ornek[s]
    axes[0, j].imshow(np.asarray(Image.open(r.yol).convert("L")), cmap="gray", vmin=0, vmax=255)
    axes[0, j].set_title(KISA[s], fontsize=8.5)
    for i in range(4):
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            axes[i, j].add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False,
                                               ec=TURUNCU if i == 0 else "white", lw=1.1 if i == 0 else 0.8,
                                               ls="-" if i == 0 else (0, (3, 2))))
        ciplak(axes[i, j])
        if j == 0:
            axes[i, j].set_ylabel(satirlar[i], fontsize=8.5, color=MUREKKEP, fontweight="bold")
sm = plt.cm.ScalarMappable(cmap="inferno", norm=plt.Normalize(0, 1))
cb = fig.colorbar(sm, ax=axes, fraction=0.015, pad=0.01)
cb.set_label("Grad-CAM önemi", fontsize=8); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=7)
kaydet(fig, "sekil08_gradcam_ornekler.png")

# ======================================================================= 9. Sağlamlık (küçük çoklu: bozulma türü başına bir panel)
SERI = [("hog_svm", "hog_svm", "-"), ("simplecnn_scratch", "simplecnn", "-"), ("resnet18_imagenet", "resnet18", "-"),
        ("efficientnet_b0_imagenet", "efficientnet_b0", "-"), ("resnet18_imagenet_guclu", "resnet18", "--"),
        ("efficientnet_b0_imagenet_guclu", "efficientnet_b0", "--")]
PANEL = [("gurultu", "(a) Gauss gürültüsü", "σ", [0, 0.03, 0.06, 0.1]),
         ("bulaniklik", "(b) Gauss bulanıklığı", "yarıçap (piksel)", [0, 1, 2, 3]),
         ("parlaklik", "(c) Parlaklık", "çarpan", [0.6, 0.8, 1.0, 1.2, 1.4])]
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.8), sharey=True, gridspec_kw={"wspace": 0.12})
for ax, (tur, baslik, xl, xs) in zip(axes, PANEL):
    for k, m, ls in SERI:
        temiz_x = 1.0 if tur == "parlaklik" else 0  # bozulmasız nokta
        y = [np.mean(SAG[k]["temiz|None"] if x == temiz_x else SAG[k][f"{tur}|{x}"]) for x in xs]
        ax.plot(xs, y, ls, color=RENK[m], lw=2, marker="o", ms=4.5, mfc=RENK[m] if ls == "-" else "white", mew=1.3)
    ax.set_title(baslik, loc="left"); ax.set_xlabel(xl); ax.set_xticks(xs, [tr(x, "{:g}") for x in xs])
    izgara(ax); ax.set_ylim(0, 1.03)
axes[0].set_ylabel("Test macro-F1")
from matplotlib.lines import Line2D
el = [Line2D([], [], color=RENK[m], lw=2, ls=ls, marker="o", ms=4, mfc=RENK[m] if ls == "-" else "white",
             label=AD[m] + (" + gürültü/bulanıklık art. (D6)" if ls == "--" else "")) for _, m, ls in SERI]
fig.legend(handles=el, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.2), fontsize=7.5)
kaydet(fig, "sekil09_saglamlik.png")

# ======================================================================= 10. Uçak aktarımı: veri miktarına göre öğrenme eğrisi + sınıf F1
O = UC["ozet"]
BAS = [("scratch", "Rastgele başlangıç", SOLUK), ("imagenet", "ImageNet", MAVI), ("neu", "ImageNet → NEU-DET", TURUNCU)]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.1, 1], "wspace": 0.3})
ax = axes[0]
for b, et, renk in BAS:
    x = [O[f"{b}_p{p:03d}"]["ort_egitim_kesit"] for p in (10, 25, 100)]
    y = np.array([O[f"{b}_p{p:03d}"]["macroF1_ort"] for p in (10, 25, 100)])
    s = np.array([O[f"{b}_p{p:03d}"]["macroF1_std"] for p in (10, 25, 100)])
    ax.fill_between(x, y - s, y + s, color=renk, alpha=0.15, lw=0)
    ax.plot(x, y, "-o", color=renk, lw=2, ms=5, label=et)
for b, renk in [("imagenet", MAVI), ("neu", TURUNCU)]:
    v = O[f"{b}_dondur_p100"]
    ax.plot([v["ort_egitim_kesit"]], [v["macroF1_ort"]], marker="D", ms=6, mfc="white", mec=renk, mew=1.5, ls="none")
ax.plot([], [], marker="D", ms=6, mfc="white", mec=IKINCIL, ls="none", label="dondurulmuş gövde (%100)")
ax.set_xscale("log"); ax.set_xticks([250, 600, 2300], ["%10\n(~240)", "%25\n(~580)", "%100\n(~2330)"])
ax.minorticks_off(); ax.set_xlabel("Eğitimde kullanılan veri (kesit sayısı)")
ax.set_ylabel("Test macro-F1 (5 kat, ort. ± std)"); ax.set_ylim(0.3, 0.8); izgara(ax)
ax.legend(loc="upper left", fontsize=7.3); ax.set_title("(a) Başlangıç ağırlığının etkisi", loc="left")
ax = axes[1]
w = 0.26
for i, (b, et, renk) in enumerate(BAS):
    v = O[f"{b}_p100"]["sinif_f1_ort"]
    ax.bar(np.arange(5) + (i - 1) * w, v, w, color=renk, label=et, edgecolor="white", lw=0.6)
ax.set_xticks(range(5), UC_SINIF, fontsize=7.5, rotation=20, ha="right", rotation_mode="anchor")
ax.set_ylim(0, 1); ax.set_ylabel("Sınıf F1 (%100 veri)"); izgara(ax)
ax.set_title("(b) Sınıf bazında (renkler (a) ile aynı)", loc="left")
kaydet(fig, "sekil10_ucak_aktarim.png")

# ======================================================================= 11. Uçak karmaşıklık matrisleri (katlar dışı tahminler)
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), gridspec_kw={"wspace": 0.55})
for ax, (b, et) in zip(axes, [("imagenet", "ImageNet"), ("neu", "ImageNet → NEU-DET")]):
    cm = np.array(O[f"{b}_p100"]["havuz_karisiklik"])
    yuzde = cm / cm.sum(1, keepdims=True) * 100
    ax.imshow(yuzde, cmap=SIRALI, vmin=0, vmax=100)
    for i in range(5):
        for j in range(5):
            ax.text(j, i, f"{yuzde[i, j]:.0f}", ha="center", va="center", fontsize=8,
                    color="white" if yuzde[i, j] > 60 else MUREKKEP, fontweight="bold" if i == j else "normal")
    ax.set_xticks(range(5), UC_SINIF, fontsize=7, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(5), UC_SINIF, fontsize=7)
    ax.set_xticks(np.arange(-.5, 5), minor=True); ax.set_yticks(np.arange(-.5, 5), minor=True)
    ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel("Tahmin edilen"); ax.set_ylabel("Gerçek")
    ax.set_title(f"{et} (%100 veri)", loc="left", pad=14)
    ax.text(0, 1.015, f"satır yüzdesi · havuzlanmış macro-F1 {tr(O[f'{b}_p100']['havuz_macroF1'])}",
            transform=ax.transAxes, fontsize=7.3, color=IKINCIL, va="bottom")
kaydet(fig, "sekil11_ucak_karmasiklik.png")

# ======================================================================= 12. En zor NEU test görüntüleri
zor = HATA["en_zor_goruntuler"][:8]
fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.3), gridspec_kw={"wspace": 0.08, "hspace": 0.32})
for ax, z in zip(axes.flat, zor):
    ax.imshow(Image.open(z["yol"]).convert("L"), cmap="gray", vmin=0, vmax=255)
    r = df[df.yol == z["yol"]].iloc[0]
    if isinstance(r.xml, str):
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec=TURUNCU, lw=0.9))
    ciplak(ax)
    yanlis = max(z["tahminler"], key=z["tahminler"].get)
    ax.set_title(f"gerçek: {KISA[z['gercek']]}\ntahmin: {KISA[yanlis]}", fontsize=8)
    ax.text(100, 196, f"{z['yanlis_kosu']}/{z['toplam_kosu']} koşu", color="white", fontsize=7.5, ha="center", va="bottom",
            bbox=dict(fc="black", ec="none", alpha=0.55, pad=0.8))
kaydet(fig, "sekil12_zor_ornekler.png")
print("BİTTİ")
