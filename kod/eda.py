"""Veri inceleme (EDA): sınıf dağılımı, görüntü özellikleri, tekrar kontrolü,
kutu istatistikleri ve örnek görseller. Çıktılar: sonuclar/eda/
Çalıştırma: py -3.10 kod/eda.py
"""
import hashlib
import json
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image

from veri import KOK, SINIFLAR, bolmeyi_yukle, kutulari_oku

CIKTI = KOK / "sonuclar" / "eda"
CIKTI.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 9})


def ahash(img: Image.Image, n=8) -> int:
    """Ortalama (perceptual) hash: piksel düzeyinde aynı olmayan ama görsel olarak
    neredeyse aynı görüntüleri yakalamak için."""
    a = np.asarray(img.convert("L").resize((n, n), Image.BILINEAR), dtype=np.float32)
    bits = (a > a.mean()).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


df = bolmeyi_yukle()
rapor = {"toplam_goruntu": len(df)}

# 1) Sınıf dağılımı (orijinal küme ve bizim bölmemiz)
rapor["orijinal_kume"] = df.groupby(["orijinal_kume", "sinif"]).size().unstack(0).to_dict()
rapor["bizim_bolme"] = df.groupby(["bolum", "sinif"]).size().unstack(0).to_dict()

# 2) Görüntü özellikleri + tekrar kontrolü + parlaklık
boyutlar, modlar, md5ler, hashler, ortalama_parlaklik = Counter(), Counter(), {}, {}, {s: [] for s in SINIFLAR}
for _, r in df.iterrows():
    im = Image.open(r.yol)
    boyutlar[im.size] += 1
    modlar[im.mode] += 1
    md5ler.setdefault(hashlib.md5(open(r.yol, "rb").read()).hexdigest(), []).append(r.yol)
    hashler.setdefault(ahash(im), []).append((r.yol, r.bolum))
    ortalama_parlaklik[r.sinif].append(float(np.asarray(im.convert("L")).mean()))
rapor["goruntu_boyutlari"] = {f"{w}x{h}": n for (w, h), n in boyutlar.items()}
rapor["renk_modlari"] = dict(modlar)
rapor["birebir_ayni_dosya_grubu"] = sum(1 for v in md5ler.values() if len(v) > 1)
yakin = [v for v in hashler.values() if len(v) > 1]
rapor["yakin_kopya_grubu_ahash"] = len(yakin)
rapor["farkli_bolumlere_dusen_yakin_kopya_grubu"] = sum(1 for v in yakin if len({b for _, b in v}) > 1)
rapor["parlaklik_ort_std"] = {s: [round(np.mean(v), 1), round(np.std(v), 1)] for s, v in ortalama_parlaklik.items()}

# 3) Kutu istatistikleri
kutu_sayisi, goreli_alan = {s: [] for s in SINIFLAR}, {s: [] for s in SINIFLAR}
rapor["etiketsiz_goruntuler"] = [p.split("\\")[-1] for p in df[df.xml.isna()].yol]
for _, r in df[df.xml.notna()].iterrows():
    kutular = kutulari_oku(r.xml)
    kutu_sayisi[r.sinif].append(len(kutular))
    for _, x1, y1, x2, y2 in kutular:
        goreli_alan[r.sinif].append((x2 - x1) * (y2 - y1) / (200 * 200))
rapor["goruntu_basina_kutu_ort"] = {s: round(np.mean(v), 2) for s, v in kutu_sayisi.items()}
rapor["kutu_goreli_alan_medyan"] = {s: round(float(np.median(v)), 3) for s, v in goreli_alan.items()}
(CIKTI / "eda_rapor.json").write_text(json.dumps(rapor, indent=2, ensure_ascii=False), encoding="utf-8")

# Şekil 1: sınıf başına örnekler + kutular
fig, axes = plt.subplots(3, 6, figsize=(9, 4.8))
for j, s in enumerate(SINIFLAR):
    ornek = df[(df.sinif == s) & df.xml.notna()].sample(3, random_state=0)
    for i, (_, r) in enumerate(ornek.iterrows()):
        ax = axes[i, j]
        ax.imshow(Image.open(r.yol).convert("L"), cmap="gray")
        for _, x1, y1, x2, y2 in kutulari_oku(r.xml):
            ax.add_patch(mpatches.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="red", lw=1))
        ax.axis("off")
        if i == 0:
            ax.set_title(s, fontsize=8)
fig.suptitle("NEU-DET: sınıf başına örnek görüntüler ve kusur kutuları (kırmızı)")
fig.tight_layout()
fig.savefig(CIKTI / "ornekler.png", dpi=200)

# Şekil 2: dağılım grafikleri
fig, axes = plt.subplots(1, 3, figsize=(9, 2.8))
bolum_tab = df.groupby(["sinif", "bolum"]).size().unstack()[["egitim", "dogrulama", "test"]]
bolum_tab.plot.bar(stacked=True, ax=axes[0], color=["#4C72B0", "#DD8452", "#55A868"])
axes[0].set_title("Sınıf dağılımı (bölmeye göre)"); axes[0].set_xlabel(""); axes[0].set_ylabel("Görüntü sayısı")
axes[1].boxplot([kutu_sayisi[s] for s in SINIFLAR], labels=SINIFLAR)
axes[1].set_title("Görüntü başına kutu sayısı"); axes[1].set_ylabel("Kutu")
axes[2].boxplot([goreli_alan[s] for s in SINIFLAR], labels=SINIFLAR)
axes[2].set_title("Kutunun görüntüye oranı"); axes[2].set_ylabel("Alan oranı")
for ax in axes:
    ax.tick_params(axis="x", rotation=45, labelsize=7)
fig.tight_layout()
fig.savefig(CIKTI / "dagilimlar.png", dpi=200)

print(json.dumps(rapor, indent=2, ensure_ascii=False))
