"""D8: Kutu rehberli (odaklı) eğitim. Amaç: doğruluğu koruyarak modelin kusura bakma oranını artırmak.
Kayıp = çapraz entropi + lambda * odak kaybı.  Odak kaybı = -log(Grad-CAM haritasının kutu içinde kalan payı)
D1'den tek farkı budur: eğitim görüntülerinin kutuları eğitimde KULLANILIR. Test kutuları yalnızca ölçüm içindir.
Epoch seçimi: doğrulama macro-F1; eşitlikte doğrulama isabet oranı. lambda yalnızca doğrulamada seçilir.
Çalıştırma: py -3.10 kod/odakli_egitim.py egit --model resnet18 --lam 1 --seed 0
            py -3.10 kod/odakli_egitim.py olc  --lam 1      (5 tohum, test kümesi; D1 ile yan yana)
Çıktı: sonuclar/odakli/
"""
import argparse
import json
import time

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from pytorch_grad_cam import GradCAM, LayerCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from sklearn.metrics import f1_score
from torchvision import transforms as T
from torchvision.transforms import functional as TF

import deney
from deney import AGIRLIK, BATCH, CIHAZ, ORT, STD, donusumler, goruntuler, hedef_katman, model_kur, tahmin_et, tohum_ayarla
from veri import KOK, SINIFLAR, bolmeyi_yukle, kutulari_oku

CIKTI = KOK / "sonuclar" / "odakli"
INIT = {"simplecnn": "scratch", "resnet18": "imagenet", "efficientnet_b0": "imagenet"}
_, TF_D = donusumler(False)
XML = {r.yol: r.xml for r in bolmeyi_yukle().itertuples()}


def maske(yol):
    """Kusur kutularının içi 1 (200×200). XML yoksa None."""
    if not isinstance(XML[yol], str):
        return None
    m = np.zeros((200, 200), np.float32)
    for _, x1, y1, x2, y2 in kutulari_oku(XML[yol]):
        m[y1:y2, x1:x2] = 1
    return m


def egit(model, lam, seed, epoch):
    ad = f"{model}_odakli{lam:g}_s{seed}"
    CIKTI.mkdir(parents=True, exist_ok=True)
    (xe, ye, yole), (xd, yd, yold) = goruntuler()["egitim"], goruntuler()["dogrulama"]
    me, md = [maske(p) for p in yole], [maske(p) for p in yold]
    tohum_ayarla(seed); uret = np.random.default_rng(seed)
    net = model_kur(model, INIT[model]).to(CIHAZ)
    ara = {}
    hedef_katman(net, model).register_forward_hook(lambda m, i, o: ara.update(A=o))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3 if model == "simplecnn" else 3e-4, weight_decay=1e-4)
    zam = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epoch)
    renk = T.ColorJitter(0.2, 0.2)
    en_iyi, gecmis, t0 = (-1, -1, 0), [], time.time()
    for ep in range(epoch):
        net.train(); top_ce = top_od = 0.0
        sira = uret.permutation(len(xe))
        for i in range(0, len(sira), BATCH):
            xs, ms, var = [], [], []
            for j in sira[i:i + BATCH]:
                im, m = TF.resize(xe[j], 224), me[j]
                var.append(m is not None); m = torch.from_numpy(m if m is not None else np.ones((200, 200), np.float32))[None]
                if torch.rand(1) < 0.5: im, m = TF.hflip(im), TF.hflip(m)      # kutu görüntüyle birlikte çevrilir
                if torch.rand(1) < 0.5: im, m = TF.vflip(im), TF.vflip(m)
                xs.append(TF.normalize(TF.to_tensor(renk(im)), ORT, STD)); ms.append(m)
            x, m = torch.stack(xs).to(CIHAZ), torch.stack(ms).to(CIHAZ)
            t = torch.as_tensor(ye[sira[i:i + BATCH]]).to(CIHAZ); var = torch.tensor(var, device=CIHAZ).float()
            o = net(x); A = ara["A"]; ce = nn.functional.cross_entropy(o, t)
            g, = torch.autograd.grad(o.gather(1, t[:, None]).sum(), A, create_graph=True)
            h = torch.relu((g.mean((2, 3), keepdim=True) * A).sum(1, keepdim=True))
            h = nn.functional.interpolate(h, (56, 56), mode="bilinear", align_corners=False)
            mk = nn.functional.adaptive_avg_pool2d(m, 56)
            pay = (h * mk).sum((1, 2, 3)) / (h.sum((1, 2, 3)) + 1e-6)
            od = (-torch.log(pay + 1e-3) * var).sum() / var.sum().clamp_min(1)
            opt.zero_grad(); (ce + lam * od).backward(); opt.step()
            top_ce += ce.item() * len(t); top_od += od.item() * len(t)
        zam.step()
        p, _ = tahmin_et(net, xd, yd, TF_D); f1 = f1_score(yd, p.argmax(1), average="macro")
        isb = np.mean([o_["isabet"] for o_ in puanla(net, model, xd, yd, md, GradCAM)])
        gecmis.append(dict(epoch=ep + 1, ce=top_ce / len(xe), odak=top_od / len(xe), dogr_f1=f1, dogr_isabet=isb))
        if (f1, isb) > en_iyi[:2]:
            en_iyi = (f1, isb, ep + 1); torch.save(net.state_dict(), AGIRLIK / f"{ad}.pt")
    json.dump(dict(ad=ad, model=model, lam=lam, seed=seed, dogrulama_macroF1=en_iyi[0], dogrulama_isabet=en_iyi[1],
                   secilen_epoch=en_iyi[2], sure=time.time() - t0, egri=gecmis),
              open(CIKTI / f"{ad}.json", "w", encoding="utf-8"), indent=1)
    print(f"{ad}: doğrulama F1={en_iyi[0]:.4f} isabet={en_iyi[1]:.3f} epoch={en_iyi[2]} süre={time.time()-t0:.0f}s | isabet eğrisi "
          + " ".join(f"{g_['dogr_isabet']:.2f}" for g_ in gecmis), flush=True)


def puanla(net, model, imgs, etiket, maskeler, yontem):
    """xai_degerlendir.py ile aynı ölçüt: gerçek sınıfın haritası, 200×200'e büyütme, en sıcak piksel kutuda mı?"""
    net.eval(); son = []
    with yontem(model=net, target_layers=[hedef_katman(net, model)]) as cam:
        for i in range(0, len(imgs), 16):
            x = torch.stack([TF_D(im) for im in imgs[i:i + 16]]).to(CIHAZ)
            for k, h in enumerate(cam(input_tensor=x, targets=[ClassifierOutputTarget(int(e)) for e in etiket[i:i + 16]])):
                m = maskeler[i + k]
                if m is None: continue
                h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((200, 200), Image.BILINEAR)); m = m > 0
                son.append(dict(sinif=SINIFLAR[etiket[i + k]], isabet=bool(m.flat[h.argmax()]),
                                enerji=float(h[m].sum() / (h.sum() + 1e-8)), alan=float(m.mean())))
    return son


def olc(modeller, lam):
    def gurultu(im, sigma, tohum):  # saglamlik.py'deki Gauss gürültüsü
        a = np.asarray(im, dtype=np.float32) / 255
        return Image.fromarray((np.clip(a + np.random.default_rng(tohum).normal(0, sigma, a.shape), 0, 1) * 255).astype(np.uint8))
    xt, yt, yolt = goruntuler()["test"]; mt = [maske(p) for p in yolt]
    xg = [gurultu(im, 0.03, i) for i, im in enumerate(xt)]; kayit = []
    for model in modeller:
        for s in range(5):
            for tur, ad in [("D1", f"{model}_{INIT[model]}_s{s}"), ("D8", f"{model}_odakli{lam:g}_s{s}")]:
                net = model_kur(model, "scratch").to(CIHAZ)
                net.load_state_dict(torch.load(AGIRLIK / f"{ad}.pt", map_location=CIHAZ, weights_only=True)); net.eval()
                p, _ = tahmin_et(net, xt, yt, TF_D); q, _ = tahmin_et(net, xg, yt, TF_D)
                r = dict(tur=tur, model=model, seed=s, f1=f1_score(yt, p.argmax(1), average="macro"),
                         dogru=(p.argmax(1) == yt).tolist(), f1_gurultu=f1_score(yt, q.argmax(1), average="macro"))
                for yn, y in [("gradcam", GradCAM), ("layercam", LayerCAM)]:
                    z = puanla(net, model, xt, yt, mt, y)
                    r[yn] = dict(isabet=np.mean([a["isabet"] for a in z]), enerji=np.mean([a["enerji"] for a in z]),
                                 sinif={k: np.mean([a["isabet"] for a in z if a["sinif"] == k]) for k in SINIFLAR})
                kayit.append(r); print(ad, f"F1={r['f1']:.4f} isabet={r['gradcam']['isabet']:.3f} layer={r['layercam']['isabet']:.3f} "
                                          f"enerji={r['gradcam']['enerji']:.3f} gürültüF1={r['f1_gurultu']:.3f}", flush=True)
    json.dump(kayit, open(CIKTI / f"test_{'_'.join(modeller)}_lam{lam:g}.json", "w", encoding="utf-8"), indent=1, default=float)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("is_", choices=["egit", "olc"])
    a.add_argument("--model", nargs="+", default=["resnet18"]); a.add_argument("--lam", type=float, default=1.0)
    a.add_argument("--seed", type=int, nargs="+", default=[0]); a.add_argument("--epoch", type=int, default=deney.EPOCH)
    g = a.parse_args()
    if g.is_ == "egit":
        for mo in g.model:
            for s in g.seed: egit(mo, g.lam, s, g.epoch)
    else:
        olc(g.model, g.lam)
