"""NEU-DET veri setini okuma ve bölme yardımcıları.

Veri seti Kaggle'da train/validation olarak gelir. Biz iki klasörü birleştirip
kendi tabakalı (stratified) %70/%15/%15 bölmemizi sabit seed ile üretiyoruz;
böylece doğrulama ve test kümeleri birbirinden ayrı olur.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd
from sklearn.model_selection import train_test_split

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri" / "neu_det" / "NEU-DET"
SPLIT_CSV = KOK / "veri" / "split.csv"
SINIFLAR = ["crazing", "inclusion", "patches", "pitted_surface", "rolled-in_scale", "scratches"]
SEED = 42
# kopya_kontrol.py ile bulunan (ortalama piksel farkı < 5) kopya çiftleri.
# Sızıntıyı önlemek için ikinci görüntü, birincinin düştüğü kümeye taşınır.
KOPYA_CIFTLERI = [("patches_101.jpg", "patches_105.jpg"), ("inclusion_24.jpg", "inclusion_39.jpg")]


def kutulari_oku(xml_yolu: Path):
    """Pascal VOC XML'den (sınıf, xmin, ymin, xmax, ymax) listesi döndürür."""
    kok = ET.parse(xml_yolu).getroot()
    kutular = []
    for obj in kok.iter("object"):
        bb = obj.find("bndbox")
        kutular.append((
            obj.find("name").text,
            int(float(bb.find("xmin").text)), int(float(bb.find("ymin").text)),
            int(float(bb.find("xmax").text)), int(float(bb.find("ymax").text)),
        ))
    return kutular


def katalog() -> pd.DataFrame:
    """Her görüntü için yol, sınıf, orijinal küme ve XML yolunu içeren tablo."""
    satirlar = []
    for kume in ["train", "validation"]:
        for sinif in SINIFLAR:
            for img in sorted((VERI / kume / "images" / sinif).glob("*.jpg")):
                xml = VERI / kume / "annotations" / (img.stem + ".xml")
                satirlar.append({"yol": str(img), "sinif": sinif, "etiket": SINIFLAR.index(sinif),
                                 "orijinal_kume": kume, "xml": str(xml) if xml.exists() else None})
    return pd.DataFrame(satirlar)


def bolme_olustur(df: pd.DataFrame) -> pd.DataFrame:
    """Tabakalı %70 eğitim / %15 doğrulama / %15 test bölmesi (seed=42)."""
    egitim, gecici = train_test_split(df, test_size=0.30, stratify=df["etiket"], random_state=SEED)
    dogrulama, test = train_test_split(gecici, test_size=0.50, stratify=gecici["etiket"], random_state=SEED)
    df = df.copy()
    df.loc[egitim.index, "bolum"] = "egitim"
    df.loc[dogrulama.index, "bolum"] = "dogrulama"
    df.loc[test.index, "bolum"] = "test"
    ad = df["yol"].map(lambda p: Path(p).name)
    for birinci, ikinci in KOPYA_CIFTLERI:
        df.loc[ad == ikinci, "bolum"] = df.loc[ad == birinci, "bolum"].iloc[0]
    return df


def bolmeyi_yukle() -> pd.DataFrame:
    if not SPLIT_CSV.exists():
        bolme_olustur(katalog()).to_csv(SPLIT_CSV, index=False)
    return pd.read_csv(SPLIT_CSV)
