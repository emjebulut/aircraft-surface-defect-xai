"""D8'in EfficientNet-B0 ve SimpleCNN ile tekrarı: özet, McNemar ve kusur gizleme testi (odakli_kontrol.py ile aynı test).
λ = 0,3 ResNet18'in doğrulama kümesinde seçilmişti; bu iki modelde yeniden ayarlanmadan kullanılır.
Çalıştırma: py -3.10 kod/odakli_diger.py  ->  sonuclar/odakli/diger_ozet.json"""
import json

import numpy as np
import torch
from PIL import Image
from scipy.stats import binomtest

from odakli_egitim import AGIRLIK, CIHAZ, CIKTI, INIT, SINIFLAR, TF_D, goruntuler, maske, model_kur, tahmin_et

xt, yt, pt = goruntuler()["test"]; mt = [maske(p) for p in pt]
kucuk = [i for i in range(len(yt)) if mt[i].mean() < .5]; yk = yt[kucuk]


def degistir(i, kusur_kalsin):
    a = np.asarray(xt[i]).copy(); g = mt[i] > 0; kalan = g if kusur_kalsin else ~g
    a[~kalan] = int(a[kalan].mean()); return Image.fromarray(a)


if __name__ == "__main__":
    A, B = [degistir(i, True) for i in kucuk], [degistir(i, False) for i in kucuk]
    kayit = json.loads((CIKTI / "test_resnet18_lam0.3.json").read_text(encoding="utf-8")) + \
        json.loads((CIKTI / "test_efficientnet_b0_simplecnn_lam0.3.json").read_text(encoding="utf-8"))
    S = {"n_kucuk": len(kucuk)}
    for m in ("resnet18", "efficientnet_b0", "simplecnn"):
        S[m] = {}
        for tur, etk in (("D1", INIT[m]), ("D8", "odakli0.3")):
            r = [x for x in kayit if x["model"] == m and x["tur"] == tur]; assert [x["seed"] for x in r] == list(range(5))
            o = dict(f1=[x["f1"] for x in r], f1_gurultu=[x["f1_gurultu"] for x in r], isabet=[x["gradcam"]["isabet"] for x in r],
                     enerji=[x["gradcam"]["enerji"] for x in r], layercam=[x["layercam"]["isabet"] for x in r], yalniz_kusur=[], kusur_gizli=[])
            for s in range(5):
                n = model_kur(m, "scratch").to(CIHAZ)
                n.load_state_dict(torch.load(AGIRLIK / f"{m}_{etk}_s{s}.pt", map_location=CIHAZ, weights_only=True)); n.eval()
                for k, X in (("yalniz_kusur", A), ("kusur_gizli", B)):
                    o[k].append(float((tahmin_et(n, X, yk, TF_D)[0].argmax(1) == yk).mean()))
            S[m][tur] = {k: [float(np.mean(q)), float(np.std(q, ddof=1))] for k, q in o.items()}
            S[m][tur]["sinif_isabet"] = {c: float(np.mean([x["gradcam"]["sinif"][c] for x in r])) for c in SINIFLAR}
            S[m][tur]["dogru"] = [x["dogru"] for x in r]
        M = []
        for a, b in zip(S[m]["D1"].pop("dogru"), S[m]["D8"].pop("dogru")):
            a, b = np.array(a), np.array(b); p, q = int((b & ~a).sum()), int((a & ~b).sum())
            M.append(dict(yalniz_D8=p, yalniz_D1=q, p=float(binomtest(p, p + q).pvalue) if p + q else 1.0))
        S[m]["mcnemar"] = M
    (CIKTI / "diger_ozet.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding="utf-8")
    for m in list(S)[1:]:
        for t in ("D1", "D8"): print(m, t, {k: [round(z, 3) for z in q] if isinstance(q, list) else {c: round(z, 2) for c, z in q.items()} for k, q in S[m][t].items()})
        print([(x["yalniz_D8"], x["yalniz_D1"], round(x["p"], 3)) for x in S[m]["mcnemar"]])
