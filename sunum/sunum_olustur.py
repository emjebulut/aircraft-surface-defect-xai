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


# Konuşmacı bölüşümü: herkes kendi yaptığı işi anlatır (notlar/IS_DAGILIMI.md); kelime sayısı yaklaşık eşit.
KONUSAN = {
    "Literatür (2020 sonrası) ve boşluk": "HASAN",
    "İki veri seti: çelik yüzeyler ve uçak gövdesi": "HASAN",
    "Karmaşıklık matrisi: hatalar nerede?": "HASAN",
    "Bir sınıfta model kusura değil arka plana bakıyor": "HASAN",
    "Gürültü modelleri çökertiyor, artırma düzeltiyor": "HASAN",
    "Bu projeye ne ekledik?": "HASAN",
    "Tartışma: hipotezler ve başarı ölçütleri": "HASAN",
    "Sonuç": "HASAN",
}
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
    f"EMRE: Merhaba hocam, ben Mustafa Emre Bulut{', ' + NO_E if NO_E else ''}. HASAN: Ben Muhammed Hasan Kurt{', ' + NO_H if NO_H else ''}. EMRE: Grup 8 "
    "olarak hava aracı yüzeylerinde görüntü tabanlı kusur tespiti konusunu çalıştık. Kısaca: metal yüzey kusurlarını "
    "sınıflandıran derin ağları karşılaştırdık; asıl sorumuz ise bu modellerin doğru sınıflandırırken gerçekten kusura "
    "bakıp bakmadığıydı."))
metin(sl, 0.9, 1.7, 11.5, 2.2, "Metal Yüzey Kusurlarının CNN ile Sınıflandırılması ve Grad-CAM Açıklamalarının Kusur "
      "Konumlarıyla Nicel Doğrulanması", boyut=36, kalin=True, renk=BEYAZ)
metin(sl, 0.9, 4.0, 11.5, 0.5, "Proje konusu (No. 8): Hava Aracı Yüzeylerinde Görüntü Tabanlı Kusur ve Hasar Tespiti",
      boyut=20, renk=RGBColor(0xC9, 0xCD, 0xD3))
metin(sl, 0.9, 5.3, 8, 1.4, [[("Mustafa Emre Bulut", {"kalin": True}), (f"  {NO_E}", {})],
                              [("Muhammed Hasan Kurt", {"kalin": True}), (f"  {NO_H}", {})],
                              "YMÜ425 Uygulamalı Sinir Ağları · Öğretim Üyesi: Fatih Özyurt"],
      boyut=16, renk=RGBColor(0xE6, 0xE8, 0xEB), aralik=4)

# ================================================================== 1b. Sunum planı
sl = slayt("Sunum planı", notlar=(
    "Sunumun akışı şöyle: önce problemi ve araştırma sorularımızı, sonra 2020 sonrası literatürü ve oradaki boşluğu "
    "anlatacağım. Ardından veri setleri ve deney düzeni, sonra dört ana bulgu. En sonda bu projeye ne eklediğimizi, "
    "hipotezlerin sonucunu ve canlı demoyu göstereceğiz."))
plan = [("Problem", "Doğru sınıflandıran model doğru yere mi bakıyor?"),
        ("Literatür", "2020 sonrası çalışmalar ve boşluk"),
        ("Veri ve yöntem", "İki veri seti, 4 model, eğitim ayarları"),
        ("Bulgular", "Sınıflandırma · açıklama · sağlamlık · aktarım"),
        ("Katkı ve tartışma", "Ne ekledik, hipotezler, sonuç"),
        ("Demo", "Canlı web arayüzü")]
for i, (b, a) in enumerate(plan):
    sut, sat = i % 3, i // 3
    x, y = 0.6 + sut * 4.1, 1.7 + sat * 2.45
    kutu(sl, x, y, 3.85, 2.1)
    metin(sl, x + 0.3, y + 0.25, 1.0, 0.8, f"{i + 1:02d}", boyut=32, kalin=True, renk=MAVI)
    metin(sl, x + 0.3, y + 0.95, 3.3, 0.45, b, boyut=20, kalin=True)
    metin(sl, x + 0.3, y + 1.42, 3.3, 0.6, a, boyut=14, renk=IKINCIL)

# ================================================================== 2. Problem
sl = slayt("Doğru sınıflandıran model doğru yere mi bakıyor?", notlar=(
    "Uçak bakımında gövde yüzeyi büyük ölçüde gözle muayene ediliyor; bu yavaş ve denetçiye bağlı. Literatürde CNN'lerle "
    "metal yüzey kusurlarında yüzde 99'un üzerinde doğruluk raporlanıyor. Ama yüksek doğruluk, modelin kusura baktığını "
    "göstermez; model arka plan dokusu ya da parlaklık gibi kısayollardan da öğrenebilir. Grad-CAM haritaları bu soruya "
    "cevap için kullanılıyor ama çoğu çalışmada birkaç güzel örnekle gösterilip geçiliyor. Biz bunu sayısal olarak ölçtük. "
    "Üç araştırma sorumuz var: önceden eğitilmiş modeller ne kadar iyi, doğruluk doğru yere bakmak demek mi, ve çelikte "
    "öğrenilen bilgi uçak yüzeyine aktarılabilir mi."))
maddeler(sl, 0.6, 1.55, 5.4, 4.5, [
    "Uçak gövdesi muayenesi büyük ölçüde gözle yapılıyor: yavaş ve denetçiye bağlı",
    "CNN'ler metal yüzey kusurlarında %99'un üzerinde doğruluk raporluyor",
    [("Ama yüksek doğruluk, modelin ", {}), ("kusura baktığını", {"kalin": True}), (" göstermez", {})],
    "Grad-CAM haritaları literatürde çoğunlukla birkaç örnekle, nitel olarak gösteriliyor",
], boyut=18, aralik=14)
for i, (no, soru, renk) in enumerate([
        ("AS1", "Önceden eğitilmiş CNN'ler klasik yönteme ve sıfırdan eğitilen ağa göre ne kadar iyi?", MAVI),
        ("AS2", "Yüksek doğruluk, modelin kusur bölgesine baktığı anlamına geliyor mu?", TURUNCU),
        ("AS3", "Çelik kusurlarında öğrenilen bilgi uçak gövdesi kusurlarına aktarılabilir mi?", YESIL)]):
    y = 1.55 + i * 1.6
    kutu(sl, 6.6, y, 6.1, 1.35)
    k = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.85), Inches(y + 0.33), Inches(0.7), Inches(0.7))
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
    "Literatürü 2020 sonrası çalışmalarla, 2026 sonuna kadar taradık; raporda 37 kaynak var. Uçak tarafında 2025'te "
    "Suvittawat İHA görüntülerinde YOLOv9 ile RT-DETR'yi karşılaştırmış, 2026'da Jiang ResNet18'e dikkat modülü ekleyip "
    "yüzde 98 doğruluk bildirmiş. Çelikte 2026'da Sharma, temiz test başarısının tek başına yanıltabileceğini göstermiş. "
    "Açıklama tarafında Nauta, haritaların çoğunlukla örnekle değerlendirildiğini söylüyor. Haritaları sayıyla denetleyen "
    "endüstriyel çalışmalar çok yeni: 2026'da Dudeja yarı iletkende, Nurdiyanto manyetik karoda yapmış. Bizim boşluğumuz: "
    "bunu NEU çelik verisinde kusur kutularıyla, birden çok model ve tohumla, şans düzeyine göre yapmak ve çelikten uçağa "
    "aktarımı sınamak."))
tablo(sl, 0.6, 1.3, 12.1, [
    ["Çalışma", "Veri", "Ne yaptı / ne buldu", "Bizimle ilişkisi"],
    ["Suvittawat vd., 2025", "Uçak, İHA görüntüsü", "YOLOv9 ve RT-DETR: 0,70–0,75 mAP50", "Uçakta tespit; biz sınıflandırma"],
    ["Jiang vd., 2026", "Uçak yüzeyi, 6 sınıf", "ResNet18 + dikkat modülü: %97,9 doğruluk", "Aynı omurga (ResNet18)"],
    ["Aboulhosn vd., 2024", "Çelik kusurları", "CNN + açıklanabilir YZ", "Açıklamalar nitel; biz ölçüyoruz"],
    ["Sharma vd., 2026", "NEU (çelik)", "Gürültü, bulanıklık, parlaklık altında test", "Aynı soru; biz artırmayla düzelttik"],
    ["Nauta vd., 2023", "XAI derlemesi", "Açıklamalar çoğunlukla örnekle değerlendiriliyor", "Nicel ölçüm gerekçemiz"],
    ["Dudeja ve Sharma, 2026", "Yarı iletken plaka", "Grad-CAM–kusur örtüşmesi: 0,129 IoU", "Nicel denetim, başka alan"],
    ["Nurdiyanto vd., 2026", "Manyetik karo", "En sıcak nokta ≈ %60 kusurda", "Nicel denetim, başka alan"],
], [2.6, 2.4, 4.1, 3.0], boyut=13, satir_h=0.47, ilk_kalin=True)
kutu(sl, 0.6, 5.45, 12.1, 1.25, dolgu=KOYU)
metin(sl, 0.9, 5.45, 11.5, 1.25, [[("Boşluk: ", {"kalin": True, "renk": BEYAZ}),
                                   ("incelediğimiz çalışmalarda ısı haritaları NEU'da kusur kutularıyla, çok model ve tohumla, "
                                    "şans düzeyine göre ölçülmemiş; çelikten uçağa aktarım sınanmamış.",
                                    {"renk": RGBColor(0xE6, 0xE8, 0xEB)})]], boyut=17, dikey=MSO_ANCHOR.MIDDLE)

# ================================================================== 3. Veri
sl = slayt("İki veri seti: çelik yüzeyler ve uçak gövdesi", notlar=(
    "Ana veri setimiz NEU-DET: Northeastern Üniversitesi'nin sıcak haddelenmiş çelik şerit veri seti, Kaggle'dan indirdik. "
    "Gri tonlu JPG görüntüler ve her görüntü için Pascal VOC biçiminde XML kutu dosyası var. 1800 görüntü, 6 sınıf, her "
    "sınıfta 300 görüntü, yani dengeli. Tabakalı bölmeyle 1262 eğitim, 268 doğrulama, 270 test. Önemli olan, "
    "her görüntüde kusurun yerini gösteren kutu etiketlerinin olması. Ana deneylerde bu kutuları eğitimde kullanmadık, "
    "Grad-CAM haritalarını denetlemek için sakladık. Veriyi incelerken iki kopya görüntü çifti bulduk; rastgele bölmede "
    "bunlar eğitim ve teste ayrılıp sızıntıya yol açacaktı, aynı kümeye taşıdık. İkinci veri seti Roboflow'daki uçak "
    "gövdesi kusurları: 306 fotoğraftan kesilmiş 3379 kusur, 5 sınıf. Kesitler çok küçük, medyanı 41'e 33 piksel, ve "
    "aynı fotoğrafın kesitleri hem eğitimde hem testte olmasın diye bütün bölmeleri fotoğraf düzeyinde yaptık."))
resim(sl, "sekil01_neu_ornekler.png", 0.6, 1.45, w=6.2, h=2.6)
metin(sl, 0.6, 4.25, 6.2, 0.4, "NEU-DET (çelik şerit)", boyut=15, kalin=True)
maddeler(sl, 0.6, 4.7, 6.2, 2.3, ["1800 gri JPG + XML kutu (Kaggle) · 6 sınıf × 300 · 200×200 px",
                                     "Bölme (tabakalı): 1262 eğitim · 268 doğrulama · 270 test",
                                     "Ana deneylerde kutular eğitimde yok; yalnızca açıklamayı denetler",
                                     "2 kopya çifti aynı kümeye taşındı (sızıntı önlendi)"], boyut=13, aralik=4)
resim(sl, "sekil02_ucak_veri.png", 7.2, 1.45, w=5.5, h=2.6)
metin(sl, 7.2, 4.25, 5.5, 0.4, "Uçak gövdesi kusurları (Roboflow, CC BY 4.0)", boyut=15, kalin=True)
maddeler(sl, 7.2, 4.7, 5.5, 2.3, [f"{UC['veri']['n_kesit']} kusur kesiti · {UC['veri']['n_foto']} fotoğraf · 5 sınıf",
                                     "Kesit = fotoğraftaki kusur kutusunun kırpılmış hâli (gri PNG)",
                                     "Çok küçük (medyan 41×33 px) ve dengesiz (crack %5)",
                                     "Bölmeler fotoğraf düzeyinde: aynı fotoğraf hem eğitimde hem testte olmaz"],
         boyut=13, aralik=4)

# ================================================================== 4. Yöntem
sl = slayt("Deney düzeni", notlar=(
    "Deney düzenimiz soldan sağa: veriyi sabit tohumla yüzde 70, 15, 15 böldük; dört model, her derin model beş tohumla. "
    "Şans eseri bir sonuç değil, ortalama ve sapma raporluyoruz ve modelleri McNemar testiyle karşılaştırıyoruz. Sonra "
    "Grad-CAM haritalarını kusur kutularıyla puanladık: en sıcak nokta kutuda mı, haritanın ne kadarı kutuda, ve bunu "
    "rastgele bir haritayla yani şans düzeyiyle kıyasladık. Ana deneylerde toplam 100 eğitim koşusu var; test kümesine en sonda bir kez "
    "bakıldı."))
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
    metin(sl, x, 5.0, 3.8, 1.5, [[(b, {"kalin": True, "renk": TURUNCU})], a], boyut=14, aralik=4)

# ================================================================== 4b. Modeller ve eğitim
P = {r[1].split(" (")[0]: r[5].split(" / ")[1] for r in T["ana_sonuclar"]["satirlar"] if r[0] == "D1" and "/" in r[5]}
sl = slayt("Modeller ve eğitim ayarları", notlar=(
    "Dört modeli bilerek seçtik. HOG artı SVM klasik referans: kenar yönelim histogramı ve RBF çekirdekli SVM, derin "
    "öğrenmenin ne kattığını gösteriyor. SimpleCNN dört evrişim bloklu, 0,39 milyon parametreli küçük bir ağ; ön eğitim "
    "olmadan sıfırdan ne yapılabildiğini gösteriyor. ResNet18 artık bağlantılarıyla en yaygın omurga, EfficientNet-B0 "
    "ise daha az parametreyle, 4 milyon, benzer başarı hedefliyor; ikisi de ImageNet ağırlıklarıyla başlıyor. Eğitim "
    "ayarları sağda: 224 piksel girdi, AdamW, kosinüs öğrenme oranı, 15 epoch. En iyi epoch doğrulama macro-F1'ine göre "
    "seçildi. Hepsi tek bir RTX 4070 dizüstü GPU'da eğitildi, bir koşu yaklaşık iki dakika."))
tablo(sl, 0.6, 1.4, 8.3, [
    ["Model", "Mimari", "Param.", "Neden?"],
    ["HOG+SVM", "Kenar yönelim histogramı + RBF çekirdekli SVM (C = 100)", "–", "Klasik referans"],
    ["SimpleCNN", "4 × (Conv 3×3 – BN – ReLU – MaxPool), 32→256 kanal, GAP, FC", P["SimpleCNN"] + " M", "Ön eğitimsiz referans"],
    ["ResNet18", "18 katman, artık (residual) bağlantılar", P["ResNet18"] + " M", "Yaygın, sağlam omurga"],
    ["EfficientNet-B0", "MBConv blokları, bileşik ölçekleme", P["EfficientNet-B0"] + " M", "Az parametre, yüksek başarı"],
], [1.75, 3.65, 0.95, 1.95], boyut=13, satir_h=0.85, ilk_kalin=True)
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
metin(sl, 0.6, 5.9, 8.3, 0.7, [[("ImageNet ön eğitimi: ", {"kalin": True}),
                                ("1,2 milyon doğal görüntüde öğrenilmiş kenar/doku filtreleri; küçük veri setinde sıfırdan "
                                 "başlamaktan daha iyi bir başlangıç.", {"renk": IKINCIL})]], boyut=13)

# ================================================================== 5. Sınıflandırma
sl = slayt("Önceden eğitilmiş ağlar neredeyse hatasız", notlar=(
    f"İlk sonuç sınıflandırma. Her nokta bir tohum, siyah çizgiler ortalama. ResNet18 ortalama {v(F('resnet18_imagenet'))} "
    f"macro-F1'e ulaştı, EfficientNet {v(F('efficientnet_b0_imagenet'))}. Klasik HOG artı SVM {v(F('hog_svm'))}'da kaldı ve "
    "McNemar testinde beş tohumun beşinde fark anlamlı. SimpleCNN'i, ön eğitimin katkısını ayırabilmek için sıfırdan "
    "eğitilen küçük bir referans olarak koyduk; ortalaması 0,968 ve tohumlar arasında en çok oynayan model. Ablasyonlarda: aynı ResNet'i ImageNet olmadan eğitince 0,952'ye düşüyor, yani ön eğitim belirleyici. "
    "Gövdeyi dondurmak da yetmiyor; veri artırmayı kaldırmak ise bir şey değiştirmedi, model zaten tavanda."))
resim(sl, "sekil03_model_karsilastirma.png", 0.5, 1.4, w=8.4, h=5.5)
istatistik(sl, 9.2, 1.45, 3.55, v(F("resnet18_imagenet")), "ResNet18 macro-F1 (5 tohum ort.)", MAVI)
istatistik(sl, 9.2, 3.15, 3.55, v(F("hog_svm")), "HOG+SVM; derin modeller 5/5 tohumda anlamlı üstün (McNemar)", SOLUK)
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
    "F1 tek bir sayı; hangi sınıfların birbirine karıştığını göstermez. Bunun için karmaşıklık matrisine bakıyoruz: "
    "satırlar gerçek sınıf, sütunlar tahmin, köşegen doğru tahminler. Sayılar satır yüzdesi. Örneğin turuncu çerçeveli "
    f"{100 * _h['patches_dogru'] / _h['patches_toplam']:.0f}: test kümesindeki {_h['patches_toplam']} lekenin "
    f"{_h['patches_dogru']}'i doğru bulunmuş. HOG artı SVM'de hatalar dağınık. Derin modellerde beş koşuyu topladık; "
    f"hataların çoğu sıfırdan eğittiğimiz SimpleCNN'de, ResNet18'de yalnızca {KM['ResNet18']['hata']} hata var. En çok "
    "karışan çift inclusion ile pitted surface; ikisi de karanlık, noktasal kusurlar ve görsel olarak benziyor. Uçak "
    f"verisi daha zor: çatlakların yalnızca {uyz('crack', 'crack').replace('%', 'yüzde ')} kadarı doğru bulunuyor. "
    "Uçağın matrisi Ek 4'te."))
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
        [("Matrisin tamamı: Ek 4", {"kalin": True, "renk": MAVI})]]),
]:
    kutu(sl, kx, KY, KW, KH)
    metin(sl, kx + 0.2, KY + 0.15, KW - 0.35, KH - 0.25, [[(bas, {"kalin": True, "boyut": 15})]] + satirlar_, boyut=13, aralik=5)

# ================================================================== 6. Grad-CAM örnekleri
sl = slayt("Isı haritaları kusuru gösteriyor mu?", notlar=(
    "Grad-CAM, modelin kararını görüntünün hangi bölgesine dayandırdığını gösteren bir ısı haritası. Son evrişim "
    "katmanının çıktısını alıyor, tahmin edilen sınıfın skorunun bu haritalara göre gradyanıyla her kanalı "
    "ağırlıklandırıp topluyor. Neden kullandık: sorumuz modelin kusura bakıp bakmadığıydı, Grad-CAM modeli yeniden "
    "eğitmeden bunu gösteriyor. Beyaz kesikli kutular etiketçinin işaretlediği kusur. Scratches'te üç model de çizgiyi "
    "buluyor. Ama inclusion sütununda SimpleCNN kusurun olduğu sağ şeridi değil, soldaki boş yüzeyi vurguluyor. Örnekler "
    "seçilebilir; o yüzden bütün test kümesinde sayısal olarak ölçtük."))
resim(sl, "sekil08_gradcam_ornekler.png", 0.6, 1.35, w=8.6, h=5.7)
kutu(sl, 9.5, 1.4, 3.3, 2.45)
metin(sl, 9.7, 1.52, 2.9, 2.25, [[("Grad-CAM nedir?", {"kalin": True, "renk": MAVI})],
                                 "Son evrişim katmanındaki özellik haritaları, tahmin edilen sınıfın skoruna göre "
                                 "gradyanla ağırlıklandırılıp toplanır → kararı en çok etkileyen bölgeler ısınır."],
      boyut=13, aralik=4)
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
    f"Ana bulgumuz bu grafik. İsabet oranı, haritanın en sıcak noktasının kusur kutusuna düşme oranı. Kesikli çizgi şans "
    f"düzeyi, yaklaşık yüzde {100 * SANS:.0f}; rastgele bir harita bu kadar isabet ederdi. ResNet18 yüzde "
    f"{100 * r18_pg:.0f} ile iyi. Ama EfficientNet, yüzde 99 doğruluğa rağmen yüzde {100 * eff_pg:.0f}'de kalıyor, şansa çok "
    "yakın. Bunun Grad-CAM'in hesaplandığı katmandan kaynaklanabileceğini düşündük; üç farklı katmanı denedik, hiçbiri "
    "düzeltmedi. Yani modeli sadece doğruluğa göre seçmek, kusura bakmayan bir modeli seçmek anlamına gelebilir."))
resim(sl, "sekil06_xai_ozet.png", 0.5, 1.4, w=8.4, h=5.5)
istatistik(sl, 9.2, 1.45, 3.55, yz(eff_pg), f"EfficientNet-B0 isabet oranı (şans: {yz(SANS)})",
           TURUNCU)
istatistik(sl, 9.2, 3.15, 3.55, yz(r18_pg), "ResNet18 isabet oranı (layer4)", MAVI)
kutu(sl, 9.2, 4.85, 3.55, 1.55)
metin(sl, 9.45, 5.0, 3.05, 1.3, [[("Katman değiştirmek düzeltmedi.", {"kalin": True})],
                                  "conv_head = blocks[-1]: bias'sız 1×1 evrişim doğrusal olduğu için Grad-CAM aynı"],
      boyut=13, aralik=4)

# ================================================================== 8. Sınıf bazında
inc = xs("simplecnn", "son_conv", "inclusion")
sl = slayt("Bir sınıfta model kusura değil arka plana bakıyor", notlar=(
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

# ================================================================== 8b. Kutu rehberli eğitim (D8)
o1, o8 = odak("D1", "isabet"), odak("D8", "isabet")
sl = slayt("Modele nereye bakacağını öğretebilir miyiz?", notlar=(
    f"Sorunu bulduk, düzeltmeyi de denedik. ResNet18'i yeniden eğittik; bu kez ısı haritası kusur kutusunun dışına taşınca "
    f"ek ceza verdik. Test kutularını yine eğitimde kullanmadık. İsabet yüzde {100 * o1:.0f}'den {100 * o8:.0f}'a çıktı, "
    "doğruluk düşmedi. Harita mı güzelleşti, model mi değişti diye de baktık: kusuru gizleyince doğruluk yüzde "
    f"{100 * ODAK_K['D1']['kusur_gizli'][0]:.0f}'den {100 * ODAK_K['D8']['kusur_gizli'][0]:.0f}'e iniyor, yani model kusura "
    "daha çok dayanıyor. Ama çevrenin etkisi tamamen bitmedi."))
resim(sl, "sekil13_odakli.png", 0.5, 1.4, w=8.5, h=3.6)
metin(sl, 0.6, 5.2, 8.3, 1.6, [
    [("Fikir: ", {"kalin": True}), ("ısı haritası kutunun dışına taştıkça kayba ek ceza (λ doğrulamada seçildi)", {})],
    [("Yıldız: ", {"kalin": True}), ("haritanın en sıcak noktası; yeşil kutunun içinde, kırmızı dışında", {})],
    [("Sınır: ", {"kalin": True, "renk": KIRMIZI}), ("yalnız ResNet18; eğitim kutusu gerekir; gürültüye karşı fark yok", {})]],
      boyut=14, aralik=6)
istatistik(sl, 9.2, 1.45, 3.55, f"{yz(o1)} → {yz(o8)}", "ResNet18 isabet oranı (5 tohum ort.)", YESIL, boyut=32)
istatistik(sl, 9.2, 3.15, 3.55, v(float(np.mean([x["f1"] for x in ODAK if x["tur"] == "D8"]))),
           f"macro-F1; önce {v(float(np.mean([x['f1'] for x in ODAK if x['tur'] == 'D1'])))}: başarı korunuyor", MAVI)
istatistik(sl, 9.2, 4.85, 3.55, f"{yz(ODAK_K['D1']['kusur_gizli'][0])} → {yz(ODAK_K['D8']['kusur_gizli'][0])}",
           "Kusur gizlenince doğruluk: model kusura daha çok dayanıyor", TURUNCU, boyut=32)

# ================================================================== 9. Sağlamlık
sl = slayt("Gürültü modelleri çökertiyor, artırma düzeltiyor", notlar=(
    "Gerçek muayenede kamera gürültüsü ve odak hatası olur. Test görüntülerine gürültü, bulanıklık ve parlaklık değişimi "
    f"uyguladık. Parlaklığa derin modeller dayanıklı. Ama gözle zor fark edilen 0,03'lük gürültüde EfficientNet "
    f"{v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'), 2)}'e, yani rastgele tahmin düzeyine düşüyor. Üstelik "
    "yanlış cevaplarında ortalama yüzde 94 emin, yani modelin güveni bizi uyarmıyor. "
    "Bunun üzerine modelleri eğitimde gürültü ve bulanıklık ekleyerek yeniden eğittik: kesikli çizgiler. Gürültüde "
    f"başarı {v(sag('efficientnet_b0_imagenet_guclu', 'gurultu|0.03'), 2)}'ye çıktı, temiz görüntülerde hiçbir kayıp yok. "
    "Dürüst olmak gerekirse eğitimdeki aralığın dışındaki en güçlü bulanıklıkta yine düşüş var."))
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
    "Son deney proje başlığındaki uçak bağlamı. ResNet18'i uçak kesitlerinde üç farklı başlangıçla eğittik: rastgele, "
    "ImageNet, ve ImageNet'ten sonra çelikte ince ayar yapılmış hâli. Verinin yüzde 10'u, 25'i ve tamamıyla denedik. "
    "Hipotezimiz çelik kusurlarını görmüş modelin daha iyi olacağıydı. Sonuç tersi: ImageNet her durumda rastgeleden çok "
    "iyi, ama çelik ara eğitimi yarar sağlamadı; az veride anlamlı biçimde zarar verdi. Bunun literatürde adı negatif "
    "aktarım. Nedeni muhtemelen alan farkı: çelik görüntüleri geniş dokular, uçak kesitleri 40 piksellik küçük nesneler. "
    f"Başka kaynaktan 1115 uçak fotoğrafı da ekledik; sonuç yine {v(EK['ek1115']['macroF1_ort'], 2)}'de kaldı. Ayrıntısı Ek 5'te."))
resim(sl, "sekil10_ucak_aktarim.png", 0.5, 1.4, w=8.6, h=5.5)
istatistik(sl, 9.35, 1.45, 3.4, f"{v(g('imagenet_p100'), 2)}", "ImageNet başlangıcı, tüm veri (5 kat ort.)", MAVI)
istatistik(sl, 9.35, 3.15, 3.4, f"{v(g('neu_p100'), 2)}", "ImageNet → NEU-DET: tam veride fark anlamsız", TURUNCU)
istatistik(sl, 9.35, 4.85, 3.4, "p < 0,001", "%10 veride NEU ara eğitimi zarar veriyor (negatif aktarım)", KIRMIZI,
           boyut=32)

# ================================================================== 10b. Katkımız
sl = slayt("Bu projeye ne ekledik?", notlar=(
    "Hazır modelleri kullandık, peki biz ne ekledik? Dört şey. Bir: ısı haritaları çoğunlukla birkaç örnekle "
    "gösteriliyor; biz kusur kutularıyla bütün test kümesinde, şans düzeyine göre ölçtük; yüzde 99 doğru bir modelin "
    "şansa yakın isabet aldığını gösterdik ve kutu rehberli eğitimle ResNet18'i yüzde 89'a çıkardık. İki: hazır modellerin "
    "hafif gürültüde çöktüğünü bulduk ve hedefli artırmayla temiz başarıyı kaybetmeden düzelttik. Üç: "
    "çelikten uçak gövdesine aktarımı fotoğraf düzeyinde gruplu çapraz doğrulamayla sınadık; işe yaramadığını, az veride "
    "zarar verdiğini istatistiksel olarak gösterdik. Dört: kopya görüntüleri bulup sızıntıyı önledik, beş tohum ve "
    "McNemar testiyle sonuçların şans eseri olmadığını gösterdik."))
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
                                            [("Biz: ", {"kalin": True}), (biz, {})]], boyut=14, aralik=6)

# ================================================================== 11. Hipotezler
sl = slayt("Tartışma: hipotezler ve başarı ölçütleri", notlar=(
    "Öneri formundaki hipotezlere dönersek: H1 kısmen desteklendi; klasik yöntemi her tohumda geçtik, sıfırdan eğitilen "
    "ağa karşı fark hep aynı yönde ama her tohumda anlamlı değil, çünkü test kümesinde ayrıştıkları örnek çok az. H2 "
    "desteklendi: doğruluk ile açıklama kalitesi aynı sıralamayı izlemiyor. H3 reddedildi. Yüzde 80 isabet "
    "hedefini standart eğitimle tutturamadık, en iyi model yüzde 71'de. Hedefi modellerin kusura baktığı varsayımıyla "
    f"koymuştuk, veri bunu doğrulamadı; asıl mesajımız bu. Hedefi ancak kutuları eğitime katınca, yüzde {100 * o8:.0f} ile aştık."))
rows = [("H1", "Önceden eğitilmiş modeller referansları anlamlı biçimde geçer", "Kısmen", "HOG+SVM'ye 5/5, SimpleCNN'e 2–3/5 tohum", TURUNCU),
        ("H2", "Doğruluk ile açıklama kalitesi aynı sıralamayı izlemez", "Desteklendi", "EfficientNet %99 doğru, isabet ≈ şans", YESIL),
        ("H3", "Çelik ara eğitimi uçak verisinde daha iyidir", "Reddedildi", "Az veride zararlı, tam veride fark yok", KIRMIZI)]
for i, (h, a, d, k, r) in enumerate(rows):
    y = 1.5 + i * 1.15
    kutu(sl, 0.6, y, 12.1, 0.98)
    metin(sl, 0.85, y, 0.8, 0.98, h, boyut=20, kalin=True, renk=MUREKKEP, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 1.7, y, 5.6, 0.98, a, boyut=15, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 7.4, y, 1.9, 0.98, d, boyut=16, kalin=True, renk=r, dikey=MSO_ANCHOR.MIDDLE)
    metin(sl, 9.3, y, 3.2, 0.98, k, boyut=13, renk=IKINCIL, dikey=MSO_ANCHOR.MIDDLE)
metin(sl, 0.6, 5.1, 12, 0.4, "Başarı ölçütleri", boyut=18, kalin=True)
maddeler(sl, 0.6, 5.6, 12.1, 1.4, [
    [("Sağlandı: ", {"kalin": True, "renk": YESIL}), ("sızıntısız veri · macro-F1 ≥ 0,95 · çıkarım < 1 s · yeniden "
                                                      "üretilebilirlik · aktarım farkı güven aralığıyla", {})],
    [("Standart eğitimle sağlanamadı: ", {"kalin": True, "renk": KIRMIZI}),
     (f"isabet oranı ≥ %80 (en iyi {yz(cnn_pg)}). Kutu rehberli eğitimle {yz(o8)}", {})]], boyut=15, aralik=8)

# ================================================================== 12. Demo
sl = slayt("Canlı demo", notlar=(
    "Şimdi demoyu göstereyim. Bir test görüntüsü yüklüyorum, model ve açıklama yöntemini seçiyorum. Arayüz sınıf "
    "olasılıklarını, ısı haritasını ve çıkarım süresini gösteriyor. Önce scratches örneğiyle ResNet18'i, sonra inclusion "
    "örneğiyle SimpleCNN'i gösterip haritanın kusurun dışına kaydığını göstereceğim. Son olarak gürültü kaydırıcısını "
    "0,03'e alıyorum: normal EfficientNet yüzde 100 eminlikle pitted surface diyor, gürültü artırmalı model doğru buluyor."))
maddeler(sl, 0.6, 1.6, 5.6, 4.5, [
    "Görüntü yükle → model ve açıklama yöntemini seç",
    "Çıktı: sınıf olasılıkları, ısı haritası, çıkarım süresi",
    "Gürültü kaydırıcısı: sağlamlık bulgusunu canlı gösterir (normal vs gürültü artırmalı EfficientNet)",
    "Her model için doğrulama başarısı en yüksek tohum yüklenir (teste bakılmadan)",
    "Çıkarım: GPU'da tek görüntü ≈ 20–30 ms",
], boyut=16, aralik=10)
kutu(sl, 0.6, 5.2, 5.6, 1.2, dolgu=KOYU)
metin(sl, 0.85, 5.2, 5.1, 1.2, [[("demo_baslat.bat  (çift tıkla)", {"kalin": True, "renk": BEYAZ})],
                                 [("http://127.0.0.1:7860", {"renk": RGBColor(0xC9, 0xCD, 0xD3)})]],
      boyut=16, dikey=MSO_ANCHOR.MIDDLE, aralik=4)
DEMO = KOK / "sunum" / "demo_ekran.jpg"
if DEMO.exists():
    iw, ih = Image.open(DEMO).size
    gw = min(6.3, 5.4 * iw / ih)
    sl.shapes.add_picture(kucult(DEMO),Inches(6.6 + (6.3 - gw) / 2), Inches(1.5), Inches(gw), Inches(gw * ih / iw))
else:
    resim(sl, "sekil08_gradcam_ornekler.png", 6.6, 1.5, w=6.3, h=5.2)

# ================================================================== 13. Sonuç
sl = slayt("Sonuç", notlar=(
    "Özetle: ön eğitim belirleyici; yüksek doğruluk modelin kusura baktığını garanti etmiyor ama kutularla öğretilebiliyor; gürültü zayıflığı hedefli "
    "artırmayla gideriliyor; çelikten uçağa aktarım işe yaramıyor. Sınırlılıklarımız sağda: küçük test kümesi, yaklaşık "
    "kutular, yapay bozulmalar ve küçük uçak verisi. Gelecekte kutu rehberli eğitimi başka modellerde "
    "denemek ve uçak fotoğraflarında doğrudan nesne tespiti yapmak istiyoruz. Bu proje bize tek bir doğruluk sayısına "
    "güvenmemeyi; veriyi, istatistiği ve modelin neye baktığını birlikte kontrol etmeyi öğretti."))
for i, (no, b, a) in enumerate([
        ("1", "Ön eğitim belirleyici", f"ResNet18 {v(F('resnet18_imagenet'))} macro-F1; ImageNet olmadan {v(F('resnet18_scratch'))}"),
        ("2", "Doğruluk ≠ açıklama", f"EfficientNet %99 doğru, isabet {yz(eff_pg)} (şans {yz(SANS)}); kutu rehberli ResNet18 {yz(o8)}"),
        ("3", "Sağlamlık artırmayla kazanılıyor", "σ = 0,03 gürültüde 0,13 → 0,99, temiz başarı korunuyor"),
        ("4", "Çelikten uçağa aktarım yok", "ImageNet daha iyi başlangıç; az veride negatif aktarım")]):
    y = 1.5 + i * 1.3
    k = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.6), Inches(y + 0.1), Inches(0.62), Inches(0.62))
    k.fill.solid(); k.fill.fore_color.rgb = MAVI; k.line.fill.background()
    k.text_frame.text = no
    for p in k.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = BEYAZ; r.font.name = YAZI
    metin(sl, 1.45, y, 6.4, 1.2, [[(b, {"kalin": True, "boyut": 18})], a], boyut=14, aralik=3)
kutu(sl, 8.3, 1.5, 4.4, 5.0)
metin(sl, 8.55, 1.7, 3.9, 0.4, "Sınırlılıklar", boyut=16, kalin=True)
maddeler(sl, 8.55, 2.2, 3.9, 2.2, ["Küçük test kümesi (270), modeller tavanda",
                                    "Kutular kusurun yaklaşık yeri",
                                    "Bozulmalar yapay",
                                    "Uçak verisi küçük ve kırpılmış"], boyut=13, aralik=5)
metin(sl, 8.55, 4.5, 3.9, 0.4, "Gelecek çalışmalar", boyut=16, kalin=True)
maddeler(sl, 8.55, 5.0, 3.9, 1.4, ["Kutu rehberli eğitimi başka modellerde denemek",
                                    "Uçak fotoğraflarında nesne tespiti"], boyut=13, aralik=5)

# ================================================================== 14. Teşekkürler
sl = slayt(koyu=True, notlar="Teşekkürler. Sorularınızı alabilirim. Ek slaytlarda McNemar tablosu, uçak verisi "
           "karmaşıklık matrisleri, eğitim eğrileri ve hata örnekleri ve ek fotoğraf deneyi var; soru gelirse oradan gösteririm.")
metin(sl, 0.9, 2.4, 11.5, 1.0, "Teşekkürler", boyut=44, kalin=True, renk=BEYAZ)
metin(sl, 0.9, 3.5, 11.5, 0.6, "Sorular?", boyut=24, renk=RGBColor(0xC9, 0xCD, 0xD3))
metin(sl, 0.9, 5.6, 11.5, 0.8, ["Kod, sonuçlar ve rapor: GitHub · ymu425-ucak-kusur-tespiti",
                                "Mustafa Emre Bulut · Muhammed Hasan Kurt"], boyut=14, renk=RGBColor(0xC9, 0xCD, 0xD3),
      aralik=4)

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

sl = slayt("Ek: Uçak fotoğrafı eklemek işe yaradı mı?", ek=True, notlar="Yeni fotoğraflar yalnız eğitime eklendi, test aynı. "
           "Kazanç olmadı. Kontrol koşulu, artışın güncelleme sayısından gelebileceğini gösteriyor. Tek tohumla denendi.")
tablo(sl, 0.6, 1.5, 12.1, [["Koşul", "Toplam fotoğraf", "Test macro-F1", "Çatlak duyarlılığı", "Başlangıcı geçtiği kat"]] +
      [[ad, n, f"{v(EK[k]['macroF1_ort'])} ± {v(EK[k]['macroF1_std'])}", yz(EK[k]["duyarlilik"]["crack"]),
        "–" if k == "taban" else f"{EK[k + '_vs_taban']['kazanan_kat']}/5"] for ad, n, k in [
          ("Başlangıç (15 epoch)", "306", "taban"), ("+200 fotoğraf", "506", "ek200"), ("+400 fotoğraf", "706", "ek400"),
          ("+1115 fotoğraf", "1421", "ek1115"), ("Ek veri yok, 26 epoch", "306", "uzun")]],
      [3.7, 2.0, 2.4, 2.0, 2.0], boyut=15, satir_h=0.55, ilk_kalin=True)
maddeler(sl, 0.6, 5.15, 12.1, 1.6, [
    "Yeni fotoğraflar başka kaynaktan; yalnız eğitime eklendi, test katları aynı",
    "Son satır kontrol: 1115 fotoğraflı koşulla yaklaşık eşit güncelleme sayısı, eski veri",
    "Olası neden (sınanmadı): yeni kesitler farklı ölçekte (118×106 px; test 41×33), etiketleyen farklı. Tek tohum"], boyut=15, aralik=6)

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
satirlar[3:3] = [f"Toplam ≈ {toplam / 130:.1f} dk konuşma + demo. " +
                 " · ".join(f"{a}: {v / 130:.1f} dk (%{100 * v / toplam:.0f})" for a, v in kelime.items()), ""]
(KOK / "sunum" / "konusma_metni.md").write_text("\n".join(satirlar), encoding="utf-8")
print(satirlar[3])
print("Kaydedildi:", CIKTI, "| slayt:", len(prs.slides))
