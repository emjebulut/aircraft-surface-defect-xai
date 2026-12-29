"""YMÜ425 Grup 8 ders sunumu (~12 dakika) üretici. Sayılar sonuç dosyalarından okunur; şekiller rapor şekilleridir.
Her slaytın konuşma notu PowerPoint'in "Notlar" bölümündedir.
Çalıştırma: py -3.10 sunum/sunum_olustur.py  ->  sunum/YMU425_Grup8_Sunum.pptx
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

KOK = Path(__file__).resolve().parents[1]

# Öğrenci numaraları depoda tutulmaz: kök dizindeki ogrenci_no.json ({"emre": "...", "hasan": "..."}) varsa okunur.
_NO_DOSYA = KOK / "ogrenci_no.json"
OGRENCI_NO = json.loads(_NO_DOSYA.read_text(encoding="utf-8")) if _NO_DOSYA.exists() else {}
NO_E, NO_H = OGRENCI_NO.get("emre", ""), OGRENCI_NO.get("hasan", "")
def parantez(no):
    return f" ({no})" if no else ""
S = KOK / "sonuclar"
SEK = S / "rapor_sekilleri"
CIKTI = KOK / "sunum" / "YMU425_Grup8_Sunum.pptx"


def yukle(p):
    return json.loads(p.read_text(encoding="utf-8"))


OZ = yukle(S / "istatistik" / "ozet.json")["ozet"]
XAI = yukle(S / "xai" / "xai_sonuclari.json")
SAG = yukle(S / "saglamlik" / "saglamlik.json")
UC = yukle(S / "ucak" / "ozet.json")
UO = UC["ozet"]
T = yukle(S / "rapor" / "tablolar.json")
ODAK = yukle(S / "odakli" / "test_resnet18_lam0.3.json")  # D8
ODAK_K = yukle(S / "odakli" / "kontrol.json")
EK = yukle(S / "ucak" / "ek_veri" / "ozet.json")  # D9
OD = yukle(S / "odakli" / "diger_ozet.json")  # D8, üç model
UMD = yukle(S / "ucak" / "modeller" / "ozet.json")  # D10
odak = lambda tur, k: float(np.mean([x["gradcam"][k] for x in ODAK if x["tur"] == tur]))


def v(x, n=3):
    return f"{x:.{n}f}".replace(".", ",")


def yz(x, n=0):
    return "%" + f"{100 * x:.{n}f}".replace(".", ",")


def xai(m, y, k):
    return float(np.mean([r["isabet"] for r in XAI if r["model"] == m and r["yontem"] == y and r["katman"] == k]))


def xs(m, k, s):
    return float(np.mean([r["sinif"][s]["isabet"] for r in XAI if r["model"] == m and r["yontem"] == "Grad-CAM"
                          and r["katman"] == k]))


def sag(k, c):
    return float(np.mean(SAG[k][c]))


SANS = float(np.mean([r["sans"] for r in XAI]))
F = lambda k: OZ[k]["test_macroF1"][0]

# ------------------------------------------------------------------ görünüm
MUREKKEP = RGBColor(0x1F, 0x23, 0x28)
IKINCIL = RGBColor(0x52, 0x51, 0x4E)
SOLUK = RGBColor(0x89, 0x87, 0x81)
ZEMIN2 = RGBColor(0xF3, 0xF4, 0xF6)
MAVI = RGBColor(0x2A, 0x78, 0xD6)
TURUNCU = RGBColor(0xEB, 0x68, 0x34)
YESIL = RGBColor(0x1B, 0x8F, 0x64)
KIRMIZI = RGBColor(0xC6, 0x3A, 0x3A)
BEYAZ = RGBColor(0xFF, 0xFF, 0xFF)
KOYU = RGBColor(0x1F, 0x23, 0x28)
YAZI = "Arial"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BOS = prs.slide_layouts[6]
W, H = 13.333, 7.5
SAYFA = [0]
NUMARA = []  # (metin kutusu, sıra, ek mi) — "3 / 18" biçimi en sonda doldurulur


def kucult(yol, en=1800):
    """Sunumda görsellerin takılmaması için gömülen resmi en fazla `en` piksel genişliğe indirir."""
    import io
    yol = Path(yol)
    if yol.stat().st_size < 400_000:  # çizgi grafikleri zaten küçük: olduğu gibi
        return str(yol)
    im = Image.open(yol)
    if im.mode in ("RGBA", "LA", "P"):  # fotoğraf içeren şekiller: beyaz zemine düzleştir, JPEG
        im = im.convert("RGBA")
        zemin = Image.new("RGB", im.size, (255, 255, 255))
        zemin.paste(im, mask=im.split()[-1])
        im = zemin
    if im.width > en:
        im = im.resize((en, round(im.height * en / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=88)
    b.seek(0)
    return b


def metin(sl, x, y, w, h, parcalar, boyut=16, renk=MUREKKEP, kalin=False, hiza=PP_ALIGN.LEFT, dikey=MSO_ANCHOR.TOP,
          aralik=6):
    """parcalar: str | list[paragraf]; paragraf = str | list[(metin, {kalin, renk, boyut, italik})]"""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = dikey
    if isinstance(parcalar, str):
        parcalar = [parcalar]
    for i, par in enumerate(parcalar):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = hiza
        p.space_after = Pt(aralik)
        if isinstance(par, str):
            par = [(par, {})]
        for t, o in par:
            r = p.add_run()
            r.text = t
            r.font.name = YAZI
            r.font.size = Pt(o.get("boyut", boyut))
            r.font.bold = o.get("kalin", kalin)
            r.font.italic = o.get("italik", False)
            r.font.color.rgb = o.get("renk", renk)
    return tb


def maddeler(sl, x, y, w, h, liste, boyut=16, renk=MUREKKEP, aralik=10):
    tb = metin(sl, x, y, w, h, [[("–  ", {"renk": SOLUK})] + (m if isinstance(m, list) else [(m, {})]) for m in liste],
               boyut=boyut, renk=renk, aralik=aralik)
    return tb


def kutu(sl, x, y, w, h, dolgu=ZEMIN2, cizgi=None, sekil=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = sl.shapes.add_shape(sekil, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = dolgu
    if cizgi is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = cizgi; s.line.width = Pt(1)
    s.shadow.inherit = False
    if sekil == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.06
    return s


def resim(sl, ad, x, y, w=None, h=None):
    """Kutuya sığdır, oranı koru, kutu içinde ortala."""
    yol = SEK / ad
    iw, ih = Image.open(yol).size
    oran = iw / ih
    if w is not None and h is not None:
        if w / h > oran:
            gw, gh = h * oran, h
        else:
            gw, gh = w, w / oran
        x, y = x + (w - gw) / 2, y + (h - gh) / 2
    elif w is not None:
        gw, gh = w, w / oran
    else:
        gw, gh = h * oran, h
    return sl.shapes.add_picture(kucult(yol), Inches(x), Inches(y), Inches(gw), Inches(gh))


def istatistik(sl, x, y, w, sayi, etiket, renk=MAVI, boyut=40, h=1.55):
    kutu(sl, x, y, w, h)
    metin(sl, x + 0.25, y + 0.15, w - 0.5, 0.75, sayi, boyut=boyut, kalin=True, renk=renk)
    metin(sl, x + 0.25, y + 0.15 + boyut / 72 * 1.25, w - 0.5, h - 0.3 - boyut / 72 * 1.25, etiket, boyut=13,
          renk=IKINCIL, aralik=2)


def slayt(baslik=None, notlar="", koyu=False, ek=False):
    sl = prs.slides.add_slide(BOS)
    SAYFA[0] += 1
    if koyu:
        bg = sl.background.fill; bg.solid(); bg.fore_color.rgb = KOYU
    if baslik:
        metin(sl, 0.6, 0.42, W - 1.2, 0.8, baslik, boyut=30, kalin=True, renk=BEYAZ if koyu else MUREKKEP,
              dikey=MSO_ANCHOR.TOP)
    if not koyu:
        metin(sl, 0.6, H - 0.42, 6, 0.25, "YMÜ425 · Grup 8" + ("  ·  Ek" if ek else ""), boyut=10, renk=SOLUK)
        NUMARA.append((metin(sl, W - 1.9, H - 0.42, 1.3, 0.25, "", boyut=11, renk=SOLUK, hiza=PP_ALIGN.RIGHT),
                       SAYFA[0], ek))
    if notlar:
        kim = "" if ek else KONUSAN.get(baslik, "EMRE + HASAN" if baslik is None else "EMRE")
        if kim:
            notlar = f"[{kim}] {notlar}"
        sl.notes_slide.notes_text_frame.text = notlar
        METIN.append((SAYFA[0], baslik or ("Kapak" if SAYFA[0] == 1 else "Kapanış"), kim, notlar, ek))
    return sl


# Konuşmacı bölüşümü: kelime sayısı yaklaşık eşit, sık el değiştirme yok.
KONUSAN = {b: "HASAN" for b in [
    "Literatür (2020 sonrası) ve boşluk", "İki veri seti: çelik yüzeyler ve uçak gövdesi",
    "Karmaşıklık matrisi: hatalar nerede?", "Gürültü modelleri çökertiyor, artırma düzeltiyor",
    "Çelikten uçağa aktarım: beklenenin tersi", "Biz ne ekledik?", "Tartışma ve sonuç"]}
METIN = []


def ok(sl, x1, y1, x2, y2, renk=SOLUK):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = renk; c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    from pptx.oxml.ns import qn
    from lxml import etree
    te = etree.SubElement(ln, qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    return c


# ================================================================== 1. Kapak
sl = slayt(koyu=True, notlar=(
    f"EMRE: Merhaba hocam, ben Mustafa Emre Bulut{', ' + NO_E if NO_E else ''}. HASAN: Ben Muhammed Hasan Kurt{', ' + NO_H if NO_H else ''}. EMRE: Metal yüzey kusurlarını "
    "sınıflandıran derin ağları karşılaştırdık. Asıl sorumuz şuydu: model doğru cevap verirken gerçekten kusura mı bakıyor?"))
metin(sl, 0.9, 1.7, 11.5, 2.2, "Metal Yüzey Kusurlarının CNN ile Sınıflandırılması ve Grad-CAM Açıklamalarının Kusur "
      "Konumlarıyla Nicel Doğrulanması", boyut=36, kalin=True, renk=BEYAZ)
metin(sl, 0.9, 4.0, 11.5, 0.5, "Proje konusu (No. 8): Hava Aracı Yüzeylerinde Görüntü Tabanlı Kusur ve Hasar Tespiti",
      boyut=20, renk=RGBColor(0xC9, 0xCD, 0xD3))
metin(sl, 0.9, 5.3, 8, 1.4, [[("Mustafa Emre Bulut", {"kalin": True}), (f"  {NO_E}", {})],
                              [("Muhammed Hasan Kurt", {"kalin": True}), (f"  {NO_H}", {})],
                              "YMÜ425 Uygulamalı Sinir Ağları · Öğretim Üyesi: Fatih Özyurt"],
      boyut=16, renk=RGBColor(0xE6, 0xE8, 0xEB), aralik=4)

# ================================================================== 1b. Sunum planı
sl = slayt("Sunum planı", notlar="Önce problemi ve literatürü, sonra yöntemi, sonuçları ve canlı demoyu göstereceğiz; tartışmayla bitireceğiz.")
plan = [("Problem", "Doğru sınıflandıran model doğru yere mi bakıyor?"),
        ("Literatür", "2020 sonrası çalışmalar ve boşluk"),
        ("Yöntem", "İki veri seti, dört model, nasıl ölçtük"),
        ("Sonuçlar", "Sınıflandırma · ısı haritası · gürültü · uçak"),
        ("Canlı demo", "Web arayüzünde üç örnek"),
        ("Tartışma", "Ne ekledik, sorularımızın cevabı, sınırlar")]
for i, (b, a) in enumerate(plan):
    sut, sat = i % 3, i // 3
    x, y = 0.6 + sut * 4.1, 1.7 + sat * 2.45
    kutu(sl, x, y, 3.85, 2.1)
    metin(sl, x + 0.3, y + 0.25, 1.0, 0.8, f"{i + 1:02d}", boyut=32, kalin=True, renk=MAVI)
    metin(sl, x + 0.3, y + 0.95, 3.3, 0.45, b, boyut=20, kalin=True)
    metin(sl, x + 0.3, y + 1.42, 3.3, 0.6, a, boyut=14, renk=IKINCIL)

# ================================================================== 2. Problem
sl = slayt("Doğru sınıflandıran model doğru yere mi bakıyor?", notlar=(
    "Uçak gövdesi bakımda büyük ölçüde gözle muayene ediliyor; bu yavaş ve kişiye bağlı. Derin ağlar metal kusurlarında yüzde 99'un üzerinde doğruluk veriyor. Ama yüksek doğruluk, modelin kusura baktığını göstermez; model arka plandan da ipucu öğrenebilir. Böyle bir modele bakım hangarında güvenilemez. Üç soru sorduk: önceden eğitilmiş ağlar ne kadar iyi? Doğru cevap veren model doğru yere mi bakıyor? Çelikte öğrenilen bilgi uçağa aktarılabilir mi?"))
maddeler(sl, 0.6, 1.55, 5.4, 4.5, [
    "Uçak gövdesi muayenesi büyük ölçüde gözle yapılıyor: yavaş ve denetçiye bağlı",
    "CNN'ler metal yüzey kusurlarında %99'un üzerinde doğruluk raporluyor",
    [("Ama yüksek doğruluk, modelin ", {}), ("kusura baktığını", {"kalin": True}), (" göstermez", {})],
], boyut=20, aralik=16)
kutu(sl, 0.6, 5.0, 5.4, 1.1, dolgu=KOYU)
metin(sl, 0.85, 5.0, 4.9, 1.1, [[("Kapsam: ", {"kalin": True, "renk": BEYAZ}), ("kusur kesitini sınıflandırma ve kararı "
      "denetleme. Kusurun yerini bulma (tespit) kapsam dışı.", {"renk": RGBColor(0xE6, 0xE8, 0xEB)})]], boyut=15, dikey=MSO_ANCHOR.MIDDLE)
for i, (no, soru, renk) in enumerate([
        ("AS1", "Önceden eğitilmiş CNN'ler klasik yönteme ve sıfırdan eğitilen ağa göre ne kadar iyi?", MAVI),
        ("AS2", "Yüksek doğruluk, modelin kusur bölgesine baktığı anlamına geliyor mu?", TURUNCU),
        ("AS3", "Çelik kusurlarında öğrenilen bilgi uçak gövdesi kusurlarına aktarılabilir mi?", YESIL)]):
    y = 1.55 + i * 1.6
    kutu(sl, 6.6, y, 6.1, 1.35)
    k = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.8), Inches(y + 0.29), Inches(0.78), Inches(0.78))
    k.text_frame.margin_left = k.text_frame.margin_right = 0; k.text_frame.word_wrap = False
    k.fill.solid(); k.fill.fore_color.rgb = renk; k.line.fill.background()
    k.text_frame.text = no
    for p in k.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size = Pt(13); r.font.bold = True; r.font.color.rgb = BEYAZ; r.font.name = YAZI
    metin(sl, 7.8, y + 0.2, 4.7, 0.95, soru, boyut=16, dikey=MSO_ANCHOR.MIDDLE)

# ================================================================== 2b. Literatür
def tablo(sl, x, y, genislik, satirlar, sutun_w, boyut=12, satir_h=0.42, ilk_kalin=False):
    t = sl.shapes.add_table(len(satirlar), len(sutun_w), Inches(x), Inches(y), Inches(genislik),
                            Inches(satir_h * len(satirlar))).table
    for j, w_ in enumerate(sutun_w):
        t.columns[j].width = Inches(w_)
    t.rows[0].height = Inches(min(satir_h, 0.45))
    for i, r_ in enumerate(satirlar):
        for j, c in enumerate(r_):
            cell = t.cell(i, j)
            cell.text = str(c)
            cell.fill.solid(); cell.fill.fore_color.rgb = ZEMIN2 if i == 0 else BEYAZ
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(boyut); run.font.name = YAZI; run.font.color.rgb = MUREKKEP
                    run.font.bold = i == 0 or (ilk_kalin and j == 0)
    return t


sl = slayt("Literatür (2020 sonrası) ve boşluk", notlar=(
    "Literatürü 2020 sonrasıyla sınırladık; raporda 37 kaynak var. Uçakta 2026'da Jiang, ResNet18'e dikkat modülü ekleyip yüzde 98 doğruluk bildirmiş. Çelikte Sharma, temiz test başarısının tek başına yanıltabileceğini gösteriyor. Nauta'nın derlemesine göre ısı haritaları çoğunlukla birkaç örnekle değerlendiriliyor. Haritayı sayıyla denetleyen iki yeni çalışma var, ama yarı iletkende ve manyetik karoda. Bizim boşluğumuz: bunu çelikte, kusur kutularıyla, birkaç model ve beş tohumla, şans düzeyine göre yapmak."))
tablo(sl, 0.6, 1.3, 12.1, [
    ["Çalışma", "Veri", "Ne yaptı / ne buldu", "Bizimle ilişkisi"],
    ["Jiang vd., 2026", "Uçak yüzeyi, 6 sınıf", "ResNet18 + dikkat modülü: %97,9 doğruluk", "Aynı omurga (ResNet18)"],
    ["Sharma vd., 2026", "NEU (çelik)", "Gürültü, bulanıklık, parlaklık altında test", "Aynı soru; biz artırmayla düzelttik"],
    ["Nauta vd., 2023", "XAI derlemesi", "Açıklamalar çoğunlukla örnekle değerlendiriliyor", "Nicel ölçüm gerekçemiz"],
    ["Dudeja ve Sharma, 2026", "Yarı iletken plaka", "Grad-CAM–kusur örtüşmesi: 0,129 IoU", "Nicel denetim, başka alan"],
    ["Nurdiyanto vd., 2026", "Manyetik karo", "En sıcak nokta ≈ %60 kusurda", "Nicel denetim, başka alan"],
], [2.6, 2.4, 4.1, 3.0], boyut=15, satir_h=0.6, ilk_kalin=True)
kutu(sl, 0.6, 5.45, 12.1, 1.25, dolgu=KOYU)
metin(sl, 0.9, 5.45, 11.5, 1.25, [[("Boşluk: ", {"kalin": True, "renk": BEYAZ}),
                                   ("incelediğimiz çalışmalarda ısı haritaları NEU'da kusur kutularıyla, çok model ve tohumla, "
                                    "şans düzeyine göre ölçülmemiş; çelikten uçağa aktarım sınanmamış.",
                                    {"renk": RGBColor(0xE6, 0xE8, 0xEB)})]], boyut=17, dikey=MSO_ANCHOR.MIDDLE)

# ================================================================== 3. Veri
sl = slayt("İki veri seti: çelik yüzeyler ve uçak gövdesi", notlar=(
    "Ana verimiz NEU-DET, Kaggle'dan indirdik: 1800 gri çelik görüntüsü, altı sınıf, her sınıfta 300 görüntü. 1262 eğitim, 268 doğrulama, 270 test. Her görüntüde kusurun yerini gösteren kutular da var; ana deneylerde bunları eğitimde kullanmadık, modeli denetlemek için sakladık. İki kopya çifti bulduk ve sızıntı olmasın diye aynı kümeye koyduk. İkinci verimiz Roboflow'dan uçak gövdesi: 306 fotoğraftan kesilmiş 3379 kusur, beş sınıf. Kesitler çok küçük, ortancası 41'e 33 piksel. Aynı fotoğrafın kesitleri hem eğitimde hem testte olmasın diye fotoğrafa göre böldük."))
resim(sl, "sekil01_neu_ornekler.png", 0.6, 1.45, w=6.2, h=2.6)
metin(sl, 0.6, 4.25, 6.2, 0.4, "NEU-DET (çelik şerit)", boyut=15, kalin=True)
maddeler(sl, 0.6, 4.7, 6.2, 2.3, ["1800 gri JPG + XML kutu (Kaggle) · 6 sınıf × 300 · 200×200 px",
                                     "Bölme (tabakalı): 1262 eğitim · 268 doğrulama · 270 test",
                                     "Ana deneylerde kutular eğitimde yok; yalnızca açıklamayı denetler",
                                     "2 kopya çifti aynı kümeye taşındı (sızıntı önlendi)"], boyut=14, aralik=4)
resim(sl, "sekil02_ucak_veri.png", 7.2, 1.45, w=5.5, h=2.6)
metin(sl, 7.2, 4.25, 5.5, 0.4, "Uçak gövdesi kusurları (Roboflow, CC BY 4.0)", boyut=15, kalin=True)
maddeler(sl, 7.2, 4.7, 5.5, 2.3, [f"{UC['veri']['n_kesit']} kusur kesiti · {UC['veri']['n_foto']} fotoğraf · 5 sınıf",
                                     "crack, dent, missing-head, paint-peel-off, scratch",
                                     "Çok küçük (medyan 41×33 px) ve dengesiz (crack %5)",
                                     "Fotoğrafa göre gruplu 5 kat: aynı fotoğraf iki tarafta olmaz"],
         boyut=14, aralik=4)

# ================================================================== 4b. Modeller ve eğitim
P = {r[1].split(" (")[0]: r[5].split(" / ")[1] for r in T["ana_sonuclar"]["satirlar"] if r[0] == "D1" and "/" in r[5]}
sl = slayt("Modeller ve eğitim ayarları", notlar=(
    "Dört modeli bilerek seçtik. HOG artı SVM klasik referans. SimpleCNN'i sıfırdan eğittik; böylece ön eğitimin katkısını ayırabiliyoruz. ResNet18 ve EfficientNet, ImageNet'te önceden eğitilmiş iki yaygın aile; konu tanımımızda da geçiyorlar. Daha büyük ResNet50'yi de denedik; ResNet18'den farklı çıkmadı. YOLO kullanmadık, çünkü o kusurun yerini bulan bir tespit modeli; bizim sorumuz sınıflandırıcının nereye baktığıydı. Hepsini aynı ayarlarla eğittik: AdamW, 15 epoch, batch 32. En iyi epoch'u doğrulama kümesine göre seçtik, teste bakmadık."))
tablo(sl, 0.6, 1.4, 8.3, [
    ["Model", "Mimari", "Param.", "Neden?"],
    ["HOG+SVM", "Kenar yönelim histogramı + RBF çekirdekli SVM (C = 100)", "–", "Klasik referans"],
    ["SimpleCNN", "4 × (Conv 3×3 – BN – ReLU – MaxPool), 32→256 kanal, GAP, FC", P["SimpleCNN"] + " M", "Ön eğitimsiz referans"],
    ["ResNet18", "18 katman, artık (residual) bağlantılar", P["ResNet18"] + " M", "Yaygın, sağlam omurga"],
    ["EfficientNet-B0", "MBConv blokları, bileşik ölçekleme", P["EfficientNet-B0"] + " M", "Az parametre, yüksek başarı"],
], [1.75, 3.65, 0.95, 1.95], boyut=14, satir_h=0.78, ilk_kalin=True)
kutu(sl, 9.2, 1.4, 3.55, 5.2)
metin(sl, 9.45, 1.55, 3.1, 0.4, "Eğitim ayarları", boyut=16, kalin=True)
maddeler(sl, 9.45, 2.05, 3.15, 4.5, [
    "Girdi 224×224, ImageNet normalizasyonu",
    "AdamW, kosinüs öğrenme oranı",
    "lr 0,0003 (ince ayar), 0,001 (sıfırdan / dondurulmuş)",
    "15 epoch, batch 32, çapraz entropi",
    "Artırma: yatay/dikey çevirme, parlaklık/kontrast",
    "Model seçimi: doğrulama macro-F1",
    "RTX 4070 dizüstü GPU, koşu başı ≈ 2 dk",
], boyut=13, aralik=6)
metin(sl, 0.6, 5.9, 8.3, 0.7, [[("Neden YOLO değil? ", {"kalin": True}),
                                ("YOLO kusurun yerini bulur (tespit). Sorumuz, sınıflandırıcının kendiliğinden kusura bakıp "
                                 "bakmadığı.", {"renk": IKINCIL})]], boyut=15)

# ================================================================== 4. Yöntem
sl = slayt("Nasıl ölçtük?", notlar=(
    "Şans eseri sonuç almamak için her derin modeli beş farklı tohumla eğittik; ortalama ve sapma veriyoruz, farkları McNemar testiyle sınıyoruz. Isı haritalarını da puanladık: haritanın en sıcak noktası kusur kutusunun içinde mi? Buna isabet oranı diyoruz. Rastgele bir nokta da bazen kutuya düşer; bizde bu şans düzeyi yüzde 40. Yani bir model yüzde 40'ın belirgin üstüne çıkmalı. Sonra gürültü ekleyerek ve uçak verisine geçerek modelleri zorladık."))
adim = [("Veri", "Kopyasız bölme\n%70 / 15 / 15\nsabit tohum"),
        ("Modeller", "HOG+SVM · SimpleCNN\nResNet18 · EffNet-B0\n5 tohum · 45 eğitim"),
        ("İstatistik", "Ortalama ± std\nMcNemar testi\nher tohumda"),
        ("Açıklama", "Grad-CAM, LayerCAM\nkusur kutularıyla\nkarşılaştırma"),
        ("Genelleme", "Gürültü, bulanıklık\nparlaklık · uçak\naktarımı (55 koşu)")]
gw, ara = 2.15, 0.35
for i, (b, a) in enumerate(adim):
    x = 0.6 + i * (gw + ara)
    kutu(sl, x, 1.7, gw, 2.3, dolgu=ZEMIN2)
    metin(sl, x + 0.2, 1.88, gw - 0.4, 0.45, f"{i + 1}  {b}", boyut=16, kalin=True, renk=MAVI)
    metin(sl, x + 0.2, 2.45, gw - 0.4, 1.5, a.split("\n"), boyut=13, renk=MUREKKEP, aralik=3)
    if i < len(adim) - 1:
        ok(sl, x + gw + 0.04, 2.85, x + gw + ara - 0.04, 2.85)
metin(sl, 0.6, 4.45, 12, 0.4, "Açıklama haritası nasıl puanlandı?", boyut=18, kalin=True)
for i, (b, a) in enumerate([("İsabet oranı", "Haritanın en sıcak pikseli kusur kutusunun içinde mi?"),
                            ("Kutu içi enerji", "Harita değerlerinin ne kadarı kutunun içinde?"),
                            ("Şans düzeyi", f"Rastgele bir haritanın beklenen değeri = kutu alanı ({yz(SANS)})")]):
    x = 0.6 + i * 4.1
    metin(sl, x, 5.0, 3.8, 1.5, [[(b, {"kalin": True, "renk": TURUNCU})], a], boyut=16, aralik=4)

# ================================================================== 5. Sınıflandırma
sl = slayt("Önceden eğitilmiş ağlar neredeyse hatasız", notlar=(
    f"İlk sonuç: ResNet18, 270 test görüntüsünde ortalama {v(F('resnet18_imagenet'))} macro-F1 aldı. Macro-F1, kaçırmayı ve yanlış alarmı birlikte ölçen F1'in altı sınıftaki ortalaması. Klasik yöntem {v(F('hog_svm'))}'da kaldı; fark beş tohumun beşinde anlamlı. Aynı ResNet'i ImageNet olmadan eğitince {v(F('resnet18_scratch'))}'ye düşüyor, yani ön eğitim önemli. Bu oranlar çok yüksek, çünkü NEU-DET kontrollü ve kolay bir veri. Biz de bu sayıya güvenip durmadık; modeli üç yönden zorladık."))
SATIR5 = [("HOG+SVM", "hog_svm", "#898781"), ("SimpleCNN (sıfırdan)", "simplecnn_scratch", "#1B8F64"),
          ("EfficientNet-B0", "efficientnet_b0_imagenet", "#EB6834"), ("ResNet18", "resnet18_imagenet", "#2A78D6"),
          ("ResNet18, ön eğitimsiz", "resnet18_scratch", "#8DB8EA"), ("ResNet18, gövde donuk", "resnet18_imagenet_dondur", "#8DB8EA")]


def model_sekli():
    """Sunum için sade nokta grafiği: her nokta bir tohum, dikey çizgi ortalama."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Arial"
    fig, ax = plt.subplots(figsize=(5.6, 4.9), dpi=200)
    for i, (ad, k, r) in enumerate(SATIR5):
        y = -i - (0.4 if i > 3 else 0); ort, std = OZ[k]["test_macroF1"][:2]
        xs_ = [yukle(S / "deneyler" / f"{k}_s{s}.json")["test_macroF1"] for s in range(5)] if k != "hog_svm" else [ort]
        ax.scatter(xs_, [y] * len(xs_), s=90, color=r, alpha=0.65, zorder=3, linewidths=0)
        ax.plot([ort, ort], [y - 0.28, y + 0.28], color="#1F2328", lw=3, zorder=4)
        ax.text(1.008, y, v(ort) + ("" if k == "hog_svm" else f" ± {v(std)}"), va="center", fontsize=15, fontweight="bold", color="#1F2328")
        ax.text(0.893, y, ad, va="center", ha="right", fontsize=15, color="#1F2328")
    ax.set_xlim(0.9, 1.003); ax.set_ylim(-6.1, 0.6); ax.set_yticks([])
    ax.set_xticks([0.90, 0.92, 0.94, 0.96, 0.98, 1.0]); ax.set_xticklabels([v(x, 2) for x in (0.90, 0.92, 0.94, 0.96, 0.98, 1.0)], fontsize=13)
    ax.set_xlabel("Test macro-F1  (nokta: bir tohum · çizgi: ortalama)", fontsize=13)
    ax.grid(axis="x", color="#E6E8EB", zorder=0); ax.tick_params(length=0)
    for s_ in ("top", "right", "left"): ax.spines[s_].set_visible(False)
    fig.savefig(SEK / "sunum_modeller.png", bbox_inches="tight", facecolor="white"); plt.close(fig)


model_sekli()
resim(sl, "sunum_modeller.png", 0.5, 1.4, w=8.4, h=5.4)
istatistik(sl, 9.2, 1.45, 3.55, v(F("resnet18_imagenet")), "ResNet18 macro-F1 (5 tohum ort.)", MAVI)
istatistik(sl, 9.2, 3.15, 3.55, v(F("hog_svm")), "HOG+SVM; ön eğitimli ağlar 5/5 tohumda anlamlı üstün (McNemar)", SOLUK)
istatistik(sl, 9.2, 4.85, 3.55, f"{v(F('resnet18_scratch'))}", "ImageNet olmadan aynı ResNet18: ön eğitim belirleyici",
           TURUNCU)

# ================================================================== 5b. Karmaşıklık matrisi
KM = yukle(S / "istatistik" / "karmasiklik_sunum.json")  # kod/sunum_karmasiklik.py üretir
KU = UO["imagenet_p100"]["havuz_karisiklik"]  # satır/sütun sırası: UC["siniflar"]
UI = {s: i for i, s in enumerate(UC["siniflar"])}


def uyz(gercek, tahmin):
    satir = KU[UI[gercek]]
    return yz(satir[UI[tahmin]] / sum(satir))


_h, _c = KM["HOG+SVM"], KM["SimpleCNN"]
_cift = sum(KM[m]["inc_pit"] for m in ("SimpleCNN", "ResNet18", "EfficientNet-B0"))
sl = slayt("Karmaşıklık matrisi: hatalar nerede?", notlar=(
    f"F1 tek sayı; hangi sınıfın neyle karıştığını göstermez. Karmaşıklık matrisinde satır gerçek sınıf, sütun tahmin; köşegen doğru cevaplar. Örneğin turuncu çerçeveli {100 * _h['patches_dogru'] / _h['patches_toplam']:.0f}: test kümesindeki {_h['patches_toplam']} lekenin {_h['patches_dogru']}'i bulunmuş. ResNet18'de beş koşunun toplamında yalnızca {KM['ResNet18']['hata']} hata var. Derin modellerde en çok karışan çift inclusion ile pitted surface; ikisi de koyu lekeler gibi görünüyor. Uçakta en zor sınıf çatlak: yalnızca {uyz('crack', 'crack').replace('%', 'yüzde ')}'ü bulunuyor. Bakımda kaçırılan çatlak en tehlikeli hata olduğu için bu önemli bir eksik."))
resim(sl, "sekil05b_karmasiklik_sunum.png", 0.6, 1.25, w=12.1, h=3.55)
KY, KH, KW = 4.98, 1.9, 3.9
for kx, bas, satirlar_ in [
    (0.6, "Nasıl okunur?", [
        "Satır: gerçek sınıf · Sütun: tahmin",
        "Köşegen: doğru · Sayılar: satır yüzdesi",
        f"Her sınıfta {_h['patches_toplam']} test görüntüsü var",
        [(f"{_h['patches_toplam']} lekenin {_h['patches_dogru']}'i doğru → "
                                            f"{yz(_h['patches_dogru'] / _h['patches_toplam'])}", {"kalin": True, "renk": TURUNCU})]]),
    (4.7, "Hatalar hangi modelde?", [
        "En çok SimpleCNN'de (sıfırdan eğitildi)",
        "Derin modeller: 5 koşunun toplamı",
        "En çok karışan: inclusion ↔ pitted surface",
        [(f"Bu {_cift} hatanın {_c['inc_pit']}'ü SimpleCNN'de", {"kalin": True, "renk": TURUNCU})]]),
    (8.8, "Uçak verisi daha zor", [
        f"En iyi: missing-head {uyz('missing-head', 'missing-head')}",
        f"En zor: crack {uyz('crack', 'crack')}",
        f"Çatlakların {uyz('crack', 'paint-peel-off')}'si boya soyulması sanılıyor",
        [("Matrisin tamamı: Ek 5", {"kalin": True, "renk": MAVI})]]),
]:
    kutu(sl, kx, KY, KW, KH)
    metin(sl, kx + 0.2, KY + 0.15, KW - 0.35, KH - 0.25, [[(bas, {"kalin": True, "boyut": 15})]] + satirlar_, boyut=13, aralik=5)

# ================================================================== 6. Grad-CAM örnekleri
sl = slayt("Isı haritaları kusuru gösteriyor mu?", notlar=(
    "Peki model kusura mı bakıyor? Bunun için Grad-CAM kullandık: kararı en çok etkileyen bölgeyi sıcak renkle gösteren bir harita. Modeli yeniden eğitmek gerekmiyor. Kesikli beyaz çerçeveler gerçek kusurun yeri. Scratches sütununda üç model de çizgiye bakıyor. Ama inclusion sütununda SimpleCNN kusura değil, yanındaki boş yüzeye bakıyor. Birkaç örnek yanıltabilir; o yüzden bütün test kümesinde ölçtük."))
resim(sl, "sekil08_gradcam_ornekler.png", 0.6, 1.35, w=8.6, h=5.7)
kutu(sl, 9.5, 1.4, 3.3, 2.45)
metin(sl, 9.7, 1.52, 2.9, 2.25, [[("Grad-CAM nedir?", {"kalin": True, "renk": MAVI})],
                                 "Son evrişim katmanındaki özellik haritaları, tahmin edilen sınıfın skoruna göre "
                                 "gradyanla ağırlıklandırılıp toplanır → kararı en çok etkileyen bölgeler ısınır."],
      boyut=14, aralik=4)
maddeler(sl, 9.5, 4.1, 3.3, 2.9, [
    "Beyaz kesikli çerçeve: etiketçinin kusur kutusu",
    "Scratches: üç model de çizgiye bakıyor",
    [("Inclusion: ", {"kalin": True}), ("SimpleCNN kusurun yanındaki boş yüzeye bakıyor", {})],
    "Örnekler yanıltabilir → bütün test kümesinde ölçtük",
], boyut=14, aralik=7)

# ================================================================== 7. Ana bulgu
eff_pg, r18_pg, cnn_pg = xai("efficientnet_b0", "Grad-CAM", "conv_head"), xai("resnet18", "Grad-CAM", "layer4"), \
    xai("simplecnn", "Grad-CAM", "son_conv")
sl = slayt("Doğruluk ≠ doğru yere bakmak", notlar=(
    f"Ana bulgumuz bu. EfficientNet yüzde 99 doğru, ama en sıcak noktası kusurun üstüne yalnızca yüzde {100 * eff_pg:.0f} oranında düşüyor; şans zaten yüzde {100 * SANS:.0f}. ResNet18 yüzde {100 * r18_pg:.0f}'de. Sorun Grad-CAM katmanı mı diye başka katmanları da denedik, düzelmedi. SimpleCNN'in inclusion sınıfında ise isabet yalnızca yüzde {100 * xs('simplecnn', 'son_conv', 'inclusion'):.0f}, ama doğruluğu yüzde 91: yani çevredeki dokuyu kullanıyor. Kısacası yalnız doğruluğa bakarak model seçmek yanıltıcı."))
resim(sl, "sekil06_xai_ozet.png", 0.5, 1.4, w=8.4, h=5.5)
istatistik(sl, 9.2, 1.45, 3.55, yz(eff_pg), f"EfficientNet-B0 isabet oranı (şans: {yz(SANS)})",
           TURUNCU)
istatistik(sl, 9.2, 3.15, 3.55, yz(r18_pg), "ResNet18 isabet oranı (layer4)", MAVI)
istatistik(sl, 9.2, 4.85, 3.55, yz(xs("simplecnn", "son_conv", "inclusion")), "SimpleCNN, inclusion: kusura bakmıyor ama %91 doğru (Ek 1)", KIRMIZI)

# ================================================================== 8b. Kutu rehberli eğitim (D8)
o1, o8 = odak("D1", "isabet"), odak("D8", "isabet")
sl = slayt("Modele nereye bakacağını öğretebilir miyiz?", notlar=(
    f"Sorunu bulduk, düzeltmeyi de denedik. Modelleri yeniden eğittik; bu kez ısı haritası kusur kutusunun dışına taşınca ceza verdik. ResNet18'de isabet yüzde {100 * o1:.0f}'den {100 * o8:.0f}'a çıktı, doğruluk düşmedi. Diğer iki ağ da yüzde 80 hedefimizi geçti. Test kutularını modele hiç göstermedik. Yalnızca harita mı güzelleşti diye de baktık: kusuru gizleyince ResNet18'in doğruluğu eskiden yüzde {100 * ODAK_K['D1']['kusur_gizli'][0]:.0f}'e, şimdi {100 * ODAK_K['D8']['kusur_gizli'][0]:.0f}'e iniyor; yani kusura daha çok dayanıyor. Diğer iki ağda bu değişimi görmedik. Demek ki harita düzelse bile davranışı ayrıca kontrol etmek gerekiyor."))
resim(sl, "sekil13_odakli.png", 0.5, 1.4, w=8.5, h=3.6)
metin(sl, 0.6, 5.2, 8.3, 1.6, [
    [("Fikir: ", {"kalin": True}), ("ısı haritası kutunun dışına taştıkça kayba ek ceza (λ doğrulamada seçildi)", {})],
    [("Yıldız: ", {"kalin": True}), ("haritanın en sıcak noktası; yeşil kutunun içinde, kırmızı dışında", {})],
    [("Diğer ağlar: ", {"kalin": True}), (f"EfficientNet {yz(OD['efficientnet_b0']['D1']['isabet'][0])} → {yz(OD['efficientnet_b0']['D8']['isabet'][0])}, SimpleCNN {yz(OD['simplecnn']['D1']['isabet'][0])} → {yz(OD['simplecnn']['D8']['isabet'][0])}", {})],
    [("Sınır: ", {"kalin": True, "renk": KIRMIZI}), ("kusura daha çok dayandığı yalnız ResNet18'de görüldü; gürültüye faydası yok", {})]],
      boyut=14, aralik=6)
istatistik(sl, 9.2, 1.45, 3.55, f"{yz(o1)} → {yz(o8)}", "ResNet18 isabet oranı (5 tohum ort.)", YESIL, boyut=32)
istatistik(sl, 9.2, 3.15, 3.55, v(float(np.mean([x["f1"] for x in ODAK if x["tur"] == "D8"]))),
           f"macro-F1; önce {v(float(np.mean([x['f1'] for x in ODAK if x['tur'] == 'D1'])))}: başarı korunuyor", MAVI)
istatistik(sl, 9.2, 4.85, 3.55, f"{yz(ODAK_K['D1']['kusur_gizli'][0])} → {yz(ODAK_K['D8']['kusur_gizli'][0])}",
           "ResNet18, kusur gizlenince doğruluk: kusura daha çok dayanıyor", TURUNCU, boyut=32)

# ================================================================== 9. Sağlamlık
sl = slayt("Gürültü modelleri çökertiyor, artırma düzeltiyor", notlar=(
    f"Modele zor girdi de verdik. Gerçek kamerada gürültü ve bulanıklık olur. Gözle zor fark edilen bir gürültüde EfficientNet {v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'), 2)}'e düştü; bu rastgele tahmin düzeyi. Üstelik yanlış cevaplarında ortalama yüzde 94 emin, yani modelin yüzdesi bizi uyarmıyor. Çözüm olarak eğitime gürültülü ve bulanık örnekler ekledik. Aynı gürültüde başarı {v(sag('efficientnet_b0_imagenet_guclu', 'gurultu|0.03'), 2)}'a çıktı, temiz görüntülerde kayıp olmadı. Sınırımız: çok güçlü bulanıklıkta başarı yine düşüyor."))
resim(sl, "sekil09_saglamlik.png", 0.5, 1.4, w=8.6, h=5.5)
istatistik(sl, 9.35, 1.45, 3.4, f"{v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'), 2)}",
           "EfficientNet, σ = 0,03 gürültüde (temiz: 0,99)", KIRMIZI)
istatistik(sl, 9.35, 3.15, 3.4, f"{v(sag('efficientnet_b0_imagenet_guclu', 'gurultu|0.03'), 2)}",
           "Gürültü + bulanıklık artırmasıyla aynı koşulda", YESIL)
istatistik(sl, 9.35, 4.85, 3.4, f"{v(F('efficientnet_b0_imagenet_guclu'), 3)}",
           "Temiz test başarısı korunuyor (McNemar: fark yok)", MAVI)

# ================================================================== 10. Aktarım
g = lambda a: UO[a]["macroF1_ort"]
sl = slayt("Çelikten uçağa aktarım: beklenenin tersi", notlar=(
    f"Son deney konumuzun uçak tarafı. ResNet18'i üç başlangıçla eğittik: rastgele, ImageNet ve çelik görmüş ImageNet. Çelik kusurlarını tanıyan modelin uçakta öne geçmesini bekliyorduk, tersi oldu: tüm veride fark yok, az veride çelik eğitimi zarar verdi. Buna negatif aktarım deniyor. En iyi sonuç {v(g('imagenet_p100'), 2)}; kesitler çok küçük, sınıflar dengesiz. Dört modeli de denedik: EfficientNet ResNet18 ile aynı düzeyde, diğer ikisi 0,5 civarında. Başka kaynaktan 1115 fotoğraf ekledik; eski veriyle daha uzun eğitmekten iyi olmadı."))
resim(sl, "sekil10_ucak_aktarim.png", 0.5, 1.4, w=8.6, h=5.5)
istatistik(sl, 9.35, 1.45, 3.4, f"{v(g('imagenet_p100'), 2)}", "ResNet18, ImageNet başlangıcı, tüm veri (5 kat ort.)", MAVI)
istatistik(sl, 9.35, 3.15, 3.4, f"{v(g('neu_p100'), 2)}", "ImageNet → NEU-DET: tam veride fark anlamsız", TURUNCU)
istatistik(sl, 9.35, 4.85, 3.4, "p < 0,001", "%10 veride NEU ara eğitimi zarar veriyor (negatif aktarım)", KIRMIZI,
           boyut=32)

# ================================================================== 12. Demo
sl = slayt("Canlı demo", notlar=(
    "Şimdi canlı gösterelim. Bir: scratches görüntüsü, ResNet18; sınıf doğru, harita çizgi bölgesinde. İki: inclusion görüntüsü, SimpleCNN; sınıf doğru ama harita kusurun yanında. Üç: gürültüyü 0,03'e getiriyorum; EfficientNet yüzde 100 emin ama yanlış, gürültüyle eğittiğimiz model doğru. Model yalnız altı çelik kusurunu tanıyor; alakasız bir fotoğrafa da bu altısından birini söyler."))
for i, (b, a, r) in enumerate([
        ("Scratches + ResNet18", "Doğru sınıf, harita çizgi bölgesinde", YESIL),
        ("Inclusion + SimpleCNN", "Doğru sınıf, ama harita kusurun yanında", TURUNCU),
        ("Rolled-in scale + gürültü 0,03", "EfficientNet yanlış ve %100 emin; gürültüyle eğitilen model doğru", KIRMIZI)]):
    y = 1.5 + i * 1.02
    metin(sl, 0.6, y, 0.6, 0.8, str(i + 1), boyut=30, kalin=True, renk=r)
    metin(sl, 1.2, y + 0.02, 5.1, 0.95, [[(b, {"kalin": True, "boyut": 17})], a], boyut=14, aralik=2)
metin(sl, 0.6, 4.6, 5.6, 0.6, [[("Sınır: ", {"kalin": True, "renk": KIRMIZI}), ("“hiçbiri” seçeneği yok; alakasız fotoğrafa da "
      "altı sınıftan birini söyler.", {})]], boyut=14)
kutu(sl, 0.6, 5.5, 5.6, 1.05, dolgu=KOYU)
metin(sl, 0.85, 5.5, 5.1, 1.05, [[("demo_baslat.bat  (çift tıkla)", {"kalin": True, "renk": BEYAZ})],
                                 [("http://127.0.0.1:7860", {"renk": RGBColor(0xC9, 0xCD, 0xD3)})]],
      boyut=16, dikey=MSO_ANCHOR.MIDDLE, aralik=4)
DEMO = KOK / "sunum" / "demo_ekran.jpg"
if DEMO.exists():
    iw, ih = Image.open(DEMO).size
    gw = min(6.3, 5.4 * iw / ih)
    sl.shapes.add_picture(kucult(DEMO),Inches(6.6 + (6.3 - gw) / 2), Inches(1.5), Inches(gw), Inches(gw * ih / iw))
else:
    resim(sl, "sekil08_gradcam_ornekler.png", 6.6, 1.5, w=6.3, h=5.2)

# ================================================================== 10b. Katkımız
sl = slayt("Biz ne ekledik?", notlar=(
    f"Hazır mimariler kullandık; peki biz ne ekledik? Bir: modelin nereye baktığını sayıyla ölçtük ve ResNet18'i yüzde {100 * o1:.0f}'den {100 * o8:.0f}'a çıkardık. İki: gürültü zayıflığını bulduk ve {v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'), 2)}'ten {v(sag('efficientnet_b0_imagenet_guclu', 'gurultu|0.03'), 2)}'a düzelttik. Üç: çelikten uçağa aktarımı sınadık ve işe yaramadığını gösterdik. Dört: kopyaları ayıkladık, beş tohum ve istatistik testiyle çalıştık; yani sonuçlar tek bir şanslı koşuya dayanmıyor."))
for i, (b, once, biz, renk) in enumerate([
        ("Açıklamayı ölçtük ve düzelttik", "Isı haritaları çoğunlukla birkaç örnekle gösteriliyor",
         f"Kutularla ölçüldü: %99 doğru EfficientNet'te isabet {yz(eff_pg)} (şans {yz(SANS)}). Kutu rehberli eğitim: "
         f"ResNet18 {yz(o1)} → {yz(o8)}", TURUNCU),
        ("Zayıflığı bulup giderdik", "Çoğunlukla temiz test başarısı raporlanıyor",
         "σ = 0,03 gürültüde 0,13'e düşüş bulundu; hedefli artırmayla 0,99, temiz başarı kaybı yok", KIRMIZI),
        ("Uçağa aktarımı sınadık", "İncelediğimiz çalışmalarda çelik → uçak yok",
         "55 koşu, fotoğrafa göre gruplu 5 kat: çelik ara eğitimi yararsız, az veride zararlı", YESIL),
        ("Güvenilir deney düzeni", "Sızıntı ve tek koşu sık görülen sorunlar (Kapoor, 2023)",
         "Kopya çiftleri bulundu (sızıntı önlendi), 5 tohum, McNemar testi, 100 eğitim koşusu", MAVI)]):
    sut, sat = i % 2, i // 2
    x, y = 0.6 + sut * 6.15, 1.45 + sat * 2.75
    kutu(sl, x, y, 5.95, 2.5)
    k = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.25), Inches(y + 0.25), Inches(0.55), Inches(0.55))
    k.fill.solid(); k.fill.fore_color.rgb = renk; k.line.fill.background()
    k.text_frame.text = str(i + 1)
    for p in k.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = BEYAZ; r.font.name = YAZI
    metin(sl, x + 1.0, y + 0.27, 4.7, 0.5, b, boyut=19, kalin=True, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, x + 0.3, y + 0.95, 5.4, 1.45, [[("Literatürde: ", {"kalin": True, "renk": SOLUK}), (once, {"renk": IKINCIL})],
                                            [("Biz: ", {"kalin": True}), (biz, {})]], boyut=16, aralik=6)

# ================================================================== 11. Hipotezler
sl = slayt("Tartışma ve sonuç", notlar=(
    f"Başta üç soru sormuştuk. Bir: önceden eğitilmiş ağlar klasik yöntemi açıkça geçti; küçük ağa karşı fark ise her tohumda anlamlı değil. İki: hayır, doğru cevap doğru yere bakmak demek değil. Hedefimiz yüzde 80 isabetti; standart eğitimle tutturamadık, kutularla eğitince üç ağ da geçti. Üç: çelik bilgisi uçağa fayda sağlamadı. Sınırlarımız: küçük test kümesi, yapay gürültü ve küçük uçak kesitleri. Sırada bütün gövde fotoğrafında kusurun yerini bulan bir tespit modeli var. Öğrendiğimiz şey: tek bir doğruluk sayısına güvenmemek."))
rows = [("AS1", "Önceden eğitilmiş ağlar daha mı iyi?", "Kısmen", "HOG+SVM'ye karşı 5/5 tohum, SimpleCNN'e karşı 2–3/5 tohumda anlamlı", TURUNCU),
        ("AS2", "Doğru cevap = doğru yere bakmak mı?", "Hayır", f"EfficientNet %99 doğru, isabet {yz(eff_pg)}. Hedef ≥ %80: standart eğitimle en çok {yz(cnn_pg)}, kutularla {yz(o8)}", KIRMIZI),
        ("AS3", "Çelik bilgisi uçağa aktarılıyor mu?", "Hayır", "Tüm veride fark yok, az veride zararlı", KIRMIZI)]
for i, (h, a, c, k, r) in enumerate(rows):
    y = 1.4 + i * 1.12
    kutu(sl, 0.6, y, 12.1, 0.98)
    metin(sl, 0.85, y, 0.9, 0.98, h, boyut=18, kalin=True, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 1.8, y, 4.3, 0.98, a, boyut=16, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 6.2, y, 1.5, 0.98, c, boyut=18, kalin=True, renk=r, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 7.7, y, 4.8, 0.98, k, boyut=14, renk=IKINCIL, dikey=MSO_ANCHOR.MIDDLE)
metin(sl, 0.6, 4.9, 5.8, 0.4, "Sınırlılıklar", boyut=17, kalin=True)
maddeler(sl, 0.6, 5.35, 5.8, 1.5, ["Test kümesi küçük (270), modeller tavanda", "Bozulmalar yapay; “kusursuz” sınıfı yok",
                                   "Uçak kesitleri çok küçük, üç uçaktan"], boyut=14, aralik=5)
metin(sl, 6.9, 4.9, 5.8, 0.4, "Sıradaki adım", boyut=17, kalin=True)
maddeler(sl, 6.9, 5.35, 5.8, 1.5, ["Bütün gövde fotoğrafında kusurun yerini bulan tespit modeli", "“Kusursuz / tanımıyorum” seçeneği",
                                   "Gerçek kamera koşullarında deneme"], boyut=14, aralik=5)

# ================================================================== 14. Teşekkürler
sl = slayt(koyu=True, notlar="EMRE: Bizi dinlediğiniz için teşekkür ederiz. HASAN: Sorularınızı alabiliriz.")
metin(sl, 0.9, 2.4, 11.5, 1.0, "Teşekkürler", boyut=44, kalin=True, renk=BEYAZ)
metin(sl, 0.9, 3.5, 11.5, 0.6, "Sorular?", boyut=24, renk=RGBColor(0xC9, 0xCD, 0xD3))
metin(sl, 0.9, 5.6, 11.5, 0.8, ["Kod, sonuçlar ve rapor: github.com/emjebulut/aircraft-surface-defect-xai",
                                "Mustafa Emre Bulut · Muhammed Hasan Kurt"], boyut=14, renk=RGBColor(0xC9, 0xCD, 0xD3),
      aralik=4)

# ================================================================== 8. Sınıf bazında
inc = xs("simplecnn", "son_conv", "inclusion")
sl = slayt("Ek: Sınıf bazında ısı haritası isabeti", ek=True, notlar=(
    f"Sınıf bazında bakınca daha net bir sorun çıkıyor. Soldaki tablo isabet oranı, sağdaki kutu içi enerjinin şans "
    f"düzeyini ne kadar aştığı. SimpleCNN'in inclusion sınıfında isabeti yüzde {100 * inc:.0f}; enerji şans düzeyinin "
    "altında, kırmızı hücre. Yani bu sınıfta model kusuru değil çevresindeki dokuyu kullanıyor, buna rağmen doğruluğu "
    "yüzde 91. Inclusion kutuları görüntünün sadece yüzde 4,5'ini kaplıyor, küçük kusurlarda bu tür bir kısayol doğruluğu "
    "çok düşürmeden öğrenilebiliyor. Aynı sınıfta ResNet18 yüzde 69 isabet ediyor. Hata analizinde de en çok karışan çift "
    "inclusion ile pitted surface çıktı, bu bulguyla örtüşüyor."))
resim(sl, "sekil07_xai_sinif.png", 0.6, 1.45, w=12.1, h=4.3)
kutu(sl, 0.6, 5.85, 12.1, 0.95)
metin(sl, 0.85, 5.95, 11.6, 0.8, [[("SimpleCNN · inclusion: ", {"kalin": True, "renk": KIRMIZI}),
                                    (f"isabet {yz(inc)}, kutu içi enerji şans düzeyinin altında; doğruluğu yine de %91. "
                                     "En sık hata çifti de inclusion ↔ pitted surface.", {})]],
      boyut=16, dikey=MSO_ANCHOR.MIDDLE)

# ================================================================== EK slaytlar (soru gelirse)
sl = slayt("Ek: McNemar testi özeti", ek=True, notlar="Her tohumda iki modelin aynı test görüntülerindeki hataları "
           "karşılaştırıldı. Yalnız A doğru ve yalnız B doğru sayıları; p < 0,05 olan tohum sayısı.")
tb = T["mcnemar"]
rows = [["Deney", "A", "B", "Yalnız A", "Yalnız B", "p<0,05"]] + [[r[0], r[1], r[2], r[3], r[4], r[5]] for r in tb["satirlar"]]
tbl = sl.shapes.add_table(len(rows), 6, Inches(0.6), Inches(1.4), Inches(12.1), Inches(0.42 * len(rows))).table
for j, w in enumerate([0.8, 4.2, 4.2, 1.0, 1.0, 0.9]):
    tbl.columns[j].width = Inches(w)
for i, r in enumerate(rows):
    for j, c in enumerate(r):
        cell = tbl.cell(i, j)
        cell.text = str(c)
        cell.fill.solid(); cell.fill.fore_color.rgb = ZEMIN2 if i == 0 else BEYAZ
        for p in cell.text_frame.paragraphs:
            for run in p.runs:
                run.font.size = Pt(12); run.font.name = YAZI; run.font.bold = i == 0; run.font.color.rgb = MUREKKEP
for ad, bas, nt in [("sekil04_egitim_egrileri.png", "Ek: Eğitim eğrileri", "Önceden eğitilmiş modeller ilk birkaç epoch'ta doyuyor; aşırı öğrenme yok."),
                    ("sekil12_zor_ornekler.png", "Ek: En zor NEU-DET test görüntüleri", "Hatalar küçük ve düşük kontrastlı kusurlarda yoğunlaşıyor."),
                    ("sekil11_ucak_karmasiklik.png", "Ek: Uçak verisinde karmaşıklık matrisleri", "Crack en zor sınıf, çoğunlukla paint-peel-off ile karışıyor.")]:
    sl = slayt(bas, ek=True, notlar=nt)
    resim(sl, ad, 0.6, 1.35, w=12.1, h=5.6)

u10 = lambda m, k: f"{v(UMD[f'{m}|{k}']['macroF1_ort'])} ± {v(UMD[f'{m}|{k}']['macroF1_std'])}" if f"{m}|{k}" in UMD else "–"
sl = slayt("Ek: Uçakta dört model ve ek fotoğraf", ek=True, notlar="Bütün modeller aynı beş katta test edildi. Yeni fotoğraflar yalnız "
           "eğitime eklendi. Son sütun kontrol: ek veri yok, ama güncelleme sayısı yaklaşık aynı. Derin modellerin hiçbirinde ek "
           "fotoğraf, daha uzun eğitmekten anlamlı biçimde iyi değil.")
tablo(sl, 0.6, 1.5, 12.1, [["Test macro-F1", "Başlangıç (15 epoch)", "+1115 fotoğraf (15 epoch)", "Ek veri yok (26 epoch)"]] +
      [[ad, u10(m, "taban"), u10(m, "ek1115"), u10(m, "uzun")] for ad, m in [
          ("HOG+SVM", "hog"), ("SimpleCNN", "simplecnn"), ("ResNet18", "resnet18"), ("ResNet18 (2. tohum)", "resnet18_t2"),
          ("EfficientNet-B0", "efficientnet_b0")]],
      [3.1, 3.0, 3.0, 3.0], boyut=15, satir_h=0.55, ilk_kalin=True)
maddeler(sl, 0.6, 5.15, 12.1, 1.6, [
    "306 fotoğrafa başka kaynaktan 1115 eklendi; yalnız eğitime, test katları aynı",
    "EfficientNet'teki küçük artış, ek veri olmadan uzun eğitimle de elde ediliyor",
    "Olası neden (sınanmadı): yeni kesitler farklı ölçekte (118×106 px; test 41×33), etiketleyen farklı"], boyut=15, aralik=6)

N_ANA = len(prs.slides) - sum(1 for _, _, ek in NUMARA if ek)
k_ek = 0
for tb, n, ek in NUMARA:
    r = tb.text_frame.paragraphs[0].add_run()
    if ek:
        k_ek += 1
        r.text = f"Ek {k_ek}"
    else:
        r.text = f"{n} / {N_ANA}"
    r.font.name = YAZI; r.font.size = Pt(11); r.font.color.rgb = SOLUK

prs.save(CIKTI)

# Prova için konuşma metni (herkes kendi kısmını çalışır)
kelime = {}
satirlar = ["# Konuşma metni — YMÜ425 Grup 8", "",
            "Otomatik üretilir (`py -3.10 sunum/sunum_olustur.py`). Hız ≈ 130 kelime/dk.", ""]
for n, bas, kim, nt, ek in METIN:
    if ek:
        continue
    k = len(nt.split())
    for ad in kim.replace(" ", "").split("+"):
        kelime[ad] = kelime.get(ad, 0) + k / len(kim.replace(" ", "").split("+"))
    satirlar += [f"## {n}. {bas}  —  {kim}  (~{k / 130 * 60:.0f} sn)", "", nt, ""]
toplam = sum(kelime.values())
satirlar[3:3] = [f"Toplam ≈ {toplam / 130:.1f} dk düz konuşma (gösterme ve geçişlerle ≈ 10 dk) + ≈ 1,5 dk demo. " +
                 " · ".join(f"{a}: {v / 130:.1f} dk (%{100 * v / toplam:.0f})" for a, v in kelime.items()), ""]
(KOK / "sunum" / "konusma_metni.md").write_text("\n".join(satirlar), encoding="utf-8")
print(satirlar[3])
print("Kaydedildi:", CIKTI, "| slayt:", len(prs.slides))
