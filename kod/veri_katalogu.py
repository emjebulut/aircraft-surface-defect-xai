"""Veri kataloğu: iki veri setinin her görüntüsü tek bir Excel dosyasında (sunumda "dosyadan açın" sorusu için).
Çıktı: sonuclar/veri_katalogu/veri_katalogu.xlsx  (sayfalar: Özet, NEU-DET, Uçak)  ve aynı içerikte iki CSV.
Çalıştırma: py -3.10 kod/veri_katalogu.py
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kod"))
from ucak_aktarim import katalog, katlar  # noqa: E402

BOLUM = {"egitim": "eğitim", "dogrulama": "doğrulama", "test": "test"}

# ------------------------------------------------------------------ NEU-DET
neu = pd.read_csv(KOK / "veri" / "split.csv")
satir = []
for r in neu.itertuples():
    yol = Path(r.yol)
    w, h = Image.open(yol).size
    n_kutu, alan = 0, 0.0
    if isinstance(r.xml, str) and Path(r.xml).exists():
        for o in ET.parse(r.xml).getroot().iter("object"):
            b = o.find("bndbox")
            x1, y1, x2, y2 = (int(float(b.find(t).text)) for t in ("xmin", "ymin", "xmax", "ymax"))
            n_kutu += 1
            alan += (x2 - x1) * (y2 - y1)
    satir.append({"dosya": yol.name, "sınıf": r.sinif, "bölüm": BOLUM[r.bolum], "genişlik_px": w, "yükseklik_px": h,
                  "kutu_sayısı": n_kutu, "kutu_alan_oranı": round(min(alan / (w * h), 1.0), 3),
                  "klasör": str(yol.parent.relative_to(KOK))})
neu_df = pd.DataFrame(satir)

# ------------------------------------------------------------------ Uçak (Roboflow aircraft_skin_defects v21)
uc = katalog()
uc["kat"] = -1
for k, (_, _, tst) in enumerate(katlar(uc)):
    uc.loc[uc.index[tst], "kat"] = k + 1
uc_df = pd.DataFrame({
    "dosya": [Path(p).name for p in uc.yol],
    "sınıf": uc.sinif,
    "kaynak_fotoğraf": uc.grup,
    "genişlik_px": [Image.open(p).size[0] for p in uc.yol],
    "yükseklik_px": [Image.open(p).size[1] for p in uc.yol],
    "test_katı": uc.kat,
    "klasör": [str(Path(p).parent.relative_to(KOK)) for p in uc.yol],
})

# ------------------------------------------------------------------ Özet
o1 = pd.crosstab(neu_df["sınıf"], neu_df["bölüm"], margins=True, margins_name="toplam")
o1 = o1[["eğitim", "doğrulama", "test", "toplam"]]
o2 = uc_df.groupby("sınıf").agg(kesit=("dosya", "size"), fotoğraf=("kaynak_fotoğraf", "nunique"),
                                medyan_genişlik=("genişlik_px", "median"), medyan_yükseklik=("yükseklik_px", "median"))
o2.loc["toplam"] = [len(uc_df), uc_df["kaynak_fotoğraf"].nunique(), uc_df["genişlik_px"].median(),
                    uc_df["yükseklik_px"].median()]
o2 = o2.astype({"kesit": int, "fotoğraf": int})
genel = pd.DataFrame([
    ["NEU-DET", "Sıcak haddelenmiş çelik şerit", len(neu_df), 6, "200×200, gri", "kutu (XML)", "NEU (He vd., 2020)"],
    ["Uçak gövdesi", "Uçak gövdesi kusur kesitleri", len(uc_df), 5, "değişken, medyan "
     f"{int(uc_df['genişlik_px'].median())}×{int(uc_df['yükseklik_px'].median())}, gri",
     "kesit başına 1 sınıf", "Roboflow aircraft_skin_defects v21, CC BY 4.0"],
], columns=["veri seti", "içerik", "görüntü", "sınıf", "boyut", "etiket", "kaynak"])

cikti = KOK / "sonuclar" / "veri_katalogu" / "veri_katalogu.xlsx"  # veri/ depoya girmiyor (.gitignore)
cikti.parent.mkdir(exist_ok=True)
r1 = len(genel) + 3
r2 = r1 + len(o1) + 4
with pd.ExcelWriter(cikti, engine="xlsxwriter") as xw:
    genel.to_excel(xw, sheet_name="Özet", index=False, startrow=0)
    o1.to_excel(xw, sheet_name="Özet", startrow=r1)
    o2.to_excel(xw, sheet_name="Özet", startrow=r2)
    neu_df.to_excel(xw, sheet_name="NEU-DET", index=False)
    uc_df.to_excel(xw, sheet_name="Uçak", index=False)
    kalin = xw.book.add_format({"bold": True})
    oz = xw.sheets["Özet"]
    oz.write(r1 - 1, 0, "NEU-DET: sınıf × bölüm (kopya çiftleri aynı kümede)", kalin)
    oz.write(r2 - 1, 0, "Uçak: sınıf başına kesit ve fotoğraf sayısı (5 katlı çapraz doğrulama, fotoğrafa göre gruplu)",
             kalin)
    oz.set_column(0, 0, 22); oz.set_column(1, 6, 18)
    for ad, df in [("NEU-DET", neu_df), ("Uçak", uc_df)]:
        ws = xw.sheets[ad]
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, len(df), len(df.columns) - 1)
        for j, c in enumerate(df.columns):
            ws.set_column(j, j, max(10, min(45, int(df[c].astype(str).str.len().max()) + 2, len(c) + 4)))
neu_df.to_csv(cikti.parent / "neu_det_katalog.csv", index=False, encoding="utf-8-sig")
uc_df.to_csv(cikti.parent / "ucak_katalog.csv", index=False, encoding="utf-8-sig")
print(genel.to_string(index=False)); print(o1); print(o2)
print("Kaydedildi:", cikti)
