"""D8 kontrolleri: (1) sınıfın ortalama kutu konumunu gösteren sabit harita kaç isabet alır?
(2) yalnız kusur görünürken / kusur gizlenince doğruluk ne olur? (3) önce-sonra şekli.
Çalıştırma: py -3.10 kod/odakli_kontrol.py  ->  sonuclar/odakli/kontrol.json, sonuclar/rapor_sekilleri/sekil13_odakli.png"""
import json
import numpy as np, torch
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from odakli_egitim import AGIRLIK, CIHAZ, CIKTI, KOK, SINIFLAR, TF_D, goruntuler, hedef_katman, maske, model_kur, tahmin_et
v = goruntuler(); (xe, ye, pe), (xt, yt, pt) = v["egitim"], v["test"]; S = {}
me, mt = [maske(p) for p in pe], [maske(p) for p in pt]
on = {c: np.mean([m for m, y in zip(me, ye) if y == c and m is not None], 0) for c in range(6)}
S["sabit_harita_isabet"] = float(np.mean([mt[i].flat[on[yt[i]].argmax()] > 0 for i in range(len(yt))]))
S["sabit_harita_sinif"] = {SINIFLAR[c]: float(np.mean([mt[i].flat[on[c].argmax()] > 0 for i in np.where(yt == c)[0]])) for c in range(6)}
kucuk = [i for i in range(len(yt)) if mt[i].mean() < .5]; S["n_kucuk"] = len(kucuk)
def degistir(i, kusur_kalsin):  # görünmeyecek bölge, görünen bölgenin ortalama grisiyle doldurulur
    a = np.asarray(xt[i]).copy(); g = mt[i] > 0; kalan = g if kusur_kalsin else ~g
    a[~kalan] = int(a[kalan].mean()); return Image.fromarray(a)
yk = yt[kucuk]; A, B = [degistir(i, True) for i in kucuk], [degistir(i, False) for i in kucuk]
nets = {}
for tur, onek in [("D1", "resnet18_imagenet"), ("D8", "resnet18_odakli0.3")]:
    r = {"yalniz_kusur": [], "kusur_gizli": []}
    for s in range(5):
        n = model_kur("resnet18", "scratch").to(CIHAZ); n.load_state_dict(torch.load(AGIRLIK / f"{onek}_s{s}.pt", map_location=CIHAZ, weights_only=True)); n.eval()
        for k, X in [("yalniz_kusur", A), ("kusur_gizli", B)]: r[k].append(float((tahmin_et(n, X, yk, TF_D)[0].argmax(1) == yk).mean()))
        if s == 0: nets[tur] = n
    S[tur] = {k: [float(np.mean(q)), float(np.std(q, ddof=1))] for k, q in r.items()}
def cam(n, i):
    with GradCAM(model=n, target_layers=[hedef_katman(n, "resnet18")]) as c:
        h = c(input_tensor=TF_D(xt[i])[None].to(CIHAZ), targets=[ClassifierOutputTarget(int(yt[i]))])[0]
    return np.asarray(Image.fromarray(h.astype(np.float32)).resize((200, 200), Image.BILINEAR))
f, ax = plt.subplots(2, 6, figsize=(15, 5.4))
for c in range(6):
    i = np.where(yt == c)[0][0]  # seçme yok: her sınıfın ilk test görüntüsü
    for q, (t, n) in zip(ax[:, c], nets.items()):
        h = cam(n, i); q.imshow(xt[i]); q.imshow(h, cmap="jet", alpha=.42); q.contour(mt[i], [.5], colors="w", linewidths=1.6, linestyles="--")
        y, x = np.unravel_index(h.argmax(), h.shape); ic = mt[i][y, x] > 0
        q.plot(x, y, "*", ms=16, mfc="lime" if ic else "red", mec="k"); q.set_xticks([]); q.set_yticks([])
        if t == "D1": q.set_title(SINIFLAR[c])
ax[0, 0].set_ylabel("önce (D1)", fontsize=13); ax[1, 0].set_ylabel("sonra (D8)", fontsize=13)
f.savefig(KOK / "sonuclar/rapor_sekilleri/sekil13_odakli.png", dpi=130, bbox_inches="tight")
json.dump(S, open(CIKTI / "kontrol.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(json.dumps(S, indent=1, ensure_ascii=False))
