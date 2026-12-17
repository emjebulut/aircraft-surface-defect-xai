"""YMÜ425 Proje Öneri Formu üretici.
Şablonun resmî üst bilgisini korur, gövdeyi baştan ve tutarlı bir tasarımla kurar.
Sayısal sonuçlar sonuclar/ altındaki JSON dosyalarından, şekiller sonuclar/sekiller/ altından okunur.
Kaynaklar metindeki [@anahtar] atıflarına göre ilk geçiş sırasıyla IEEE biçiminde numaralanır.
Çalıştırma: py -3.10 oneri_formu/form_doldur.py
"""
import json
import re
from pathlib import Path

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

KOK = Path(__file__).resolve().parents[1]

# Öğrenci numaraları depoda tutulmaz: kök dizindeki ogrenci_no.json ({"emre": "...", "hasan": "..."}) varsa okunur.
_NO_DOSYA = KOK / "ogrenci_no.json"
OGRENCI_NO = json.loads(_NO_DOSYA.read_text(encoding="utf-8")) if _NO_DOSYA.exists() else {}
NO_E, NO_H = OGRENCI_NO.get("emre", ""), OGRENCI_NO.get("hasan", "")
def parantez(no):
    return f" ({no})" if no else ""
SABLON = KOK / "belgeler" / "Proje Öneri Formu (sablon).docx"
CIKTI = KOK / "oneri_formu" / "YMU425_Grup8_ProjeOneriFormu.docx"
SEKIL = KOK / "sonuclar" / "sekiller"
EDA = json.loads((KOK / "sonuclar" / "eda" / "eda_rapor.json").read_text(encoding="utf-8"))
PILOT = json.loads((KOK / "sonuclar" / "pilot" / "pilot_sonuclari.json").read_text(encoding="utf-8"))["sonuc"]
CAM = PILOT["gradcam_kutu_ortusmesi"]
MODELLER = ["HOG+SVM", "SimpleCNN", "ResNet18", "EfficientNet-B0"]

YAZI = "Arial"
SIYAH, SIYAH_HEX = RGBColor(0, 0, 0), "000000"
LACIVERT, LACIVERT_HEX, GRI = SIYAH, SIYAH_HEX, SIYAH  # sade siyah-beyaz stil
ACIK_HEX, KOYU_HEX = "D9D9D9", "595959"


def virgul(x, n=3):
    return f"{x:.{n}f}".replace(".", ",")


def yuzde(x, n=1):
    return "%" + f"{100 * x:.{n}f}".replace(".", ",")


# ---------------------------------------------------------------- Kaynaklar (tamamı doğrulandı)
KAYNAK = {
    "avdelidis": 'N. P. Avdelidis, A. Tsourdos, P. Lafiosca, R. Plaster, A. Plaster, and M. Droznika, "Defects recognition algorithm development from visual UAV inspections," Sensors, vol. 22, no. 13, Art. no. 4682, 2022, doi: 10.3390/s22134682.',
    "plastropoulos": 'A. Plastropoulos et al., "Aircraft skin machine learning-based defect detection and size estimation in visual inspections," Technologies, vol. 12, no. 9, Art. no. 158, 2024, doi: 10.3390/technologies12090158.',
    "brandoli": 'B. Brandoli et al., "Aircraft fuselage corrosion detection using artificial intelligence," Sensors, vol. 21, no. 12, Art. no. 4026, 2021, doi: 10.3390/s21124026.',
    "wen": 'X. Wen, J. Shan, Y. He, and K. Song, "Steel surface defect recognition: A survey," Coatings, vol. 13, no. 1, Art. no. 17, 2023, doi: 10.3390/coatings13010017.',
    "he_det": 'Y. He, K. Song, Q. Meng, and Y. Yan, "An end-to-end steel surface defect detection approach via fusing multiple hierarchical features," IEEE Transactions on Instrumentation and Measurement, vol. 69, no. 4, pp. 1493–1504, 2020, doi: 10.1109/TIM.2019.2915404.',
    "fu": 'G. Fu et al., "A multi-scale pooling convolutional neural network for accurate steel surface defects classification," Frontiers in Neurorobotics, vol. 17, Art. no. 1096083, 2023, doi: 10.3389/fnbot.2023.1096083.',
    "aboulhosn": 'Z. Aboulhosn, A. Musamih, K. Salah, R. Jayaraman, M. Omar, and Z. Aung, "Detection of manufacturing defects in steel using deep learning with explainable artificial intelligence," IEEE Access, vol. 12, pp. 99240–99257, 2024, doi: 10.1109/ACCESS.2024.3430113.',
    "mvtec": 'P. Bergmann, K. Batzner, M. Fauser, D. Sattlegger, and C. Steger, "The MVTec anomaly detection dataset: A comprehensive real-world dataset for unsupervised anomaly detection," International Journal of Computer Vision, vol. 129, no. 4, pp. 1038–1059, 2021, doi: 10.1007/s11263-020-01400-4.',
    "patchcore": 'K. Roth, L. Pemula, J. Zepeda, B. Schölkopf, T. Brox, and P. Gehler, "Towards total recall in industrial anomaly detection," in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR), 2022, pp. 14318–14328.',
    "kirichenko": 'P. Kirichenko, P. Izmailov, and A. G. Wilson, "Last layer re-training is sufficient for robustness to spurious correlations," in Proc. Int. Conf. Learning Representations (ICLR), 2023.',
    "gradcam": 'R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual explanations from deep networks via gradient-based localization," International Journal of Computer Vision, vol. 128, no. 2, pp. 336–359, 2020, doi: 10.1007/s11263-019-01228-7.',
    "layercam": 'P.-T. Jiang, C.-B. Zhang, Q. Hou, M.-M. Cheng, and Y. Wei, "LayerCAM: Exploring hierarchical class activation maps for localization," IEEE Transactions on Image Processing, vol. 30, pp. 5875–5888, 2021, doi: 10.1109/TIP.2021.3089943.',
    "nauta": 'M. Nauta et al., "From anecdotal evidence to quantitative evaluation methods: A systematic review on evaluating explainable AI," ACM Computing Surveys, vol. 55, no. 13s, Art. no. 295, pp. 1–42, 2023, doi: 10.1145/3583558.',
    "quantus": 'A. Hedström et al., "Quantus: An explainable AI toolkit for responsible evaluation of neural network explanations and beyond," Journal of Machine Learning Research, vol. 24, no. 34, pp. 1–11, 2023.',
    "clevrxai": 'L. Arras, A. Osman, and W. Samek, "CLEVR-XAI: A benchmark dataset for the ground truth evaluation of neural network explanations," Information Fusion, vol. 81, pp. 14–40, 2022, doi: 10.1016/j.inffus.2021.11.008.',
    "zhuang": 'F. Zhuang et al., "A comprehensive survey on transfer learning," Proceedings of the IEEE, vol. 109, no. 1, pp. 43–76, 2021, doi: 10.1109/JPROC.2020.3004555.',
    "roboflow": 'DDIISc, "aircraft_skin_defects," Roboflow Universe, veri seti, CC BY 4.0, erişim: Kasım 2026. [Online]. Available: https://universe.roboflow.com/ddiisc/aircraft_skin_defects',
    "kapoor": 'S. Kapoor and A. Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science," Patterns, vol. 4, no. 9, Art. no. 100804, 2023, doi: 10.1016/j.patter.2023.100804.',
    "mumuni": 'A. Mumuni and F. Mumuni, "Data augmentation: A comprehensive survey of modern approaches," Array, vol. 16, Art. no. 100258, 2022.',
    "wightman": 'R. Wightman, H. Touvron, and H. Jégou, "ResNet strikes back: An improved training procedure in timm," in NeurIPS 2021 Workshop on ImageNet: Past, Present, and Future, 2021, arXiv:2110.00476.',
    "efficientnetv2": 'M. Tan and Q. V. Le, "EfficientNetV2: Smaller models and faster training," in Proc. 38th Int. Conf. Machine Learning (ICML), PMLR, vol. 139, 2021, pp. 10096–10106.',
    "rainio": 'O. Rainio, J. Teuho, and R. Klén, "Evaluation metrics and statistical tests for machine learning," Scientific Reports, vol. 14, Art. no. 6086, 2024, doi: 10.1038/s41598-024-56706-x.',
}
SIRA = []


def atiflari_coz(metin):
    """[@a,b] -> [3], [5] biçimine çevirir; numaralar ilk geçiş sırasına göre verilir."""
    def degistir(m):
        out = []
        for k in m.group(1).split(","):
            k = k.strip()
            if k not in KAYNAK:
                raise KeyError(k)
            if k not in SIRA:
                SIRA.append(k)
            out.append(f"[{SIRA.index(k) + 1}]")
        return ", ".join(out)
    return re.sub(r"\[@([^\]]+)\]", degistir, metin)


# ---------------------------------------------------------------- Biçim yardımcıları
def golge(hucre, renk):
    tcPr = hucre._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), renk)
    tcPr.append(shd)


def hucre_kenar(hucre, **kenarlar):
    tcPr = hucre._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for ad, (boyut, renk) in kenarlar.items():
        e = OxmlElement(f"w:{ad}")
        e.set(qn("w:val"), "single" if boyut else "nil"); e.set(qn("w:sz"), str(boyut)); e.set(qn("w:color"), renk)
        b.append(e)
    tcPr.append(b)


def tablo_kenar(t, ust=4, alt=4, ic_yatay=4, renk=SIYAH_HEX, ic_renk=SIYAH_HEX):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for ad, boyut, r in [("top", ust, renk), ("bottom", alt, renk), ("insideH", ic_yatay, ic_renk),
                         ("left", ust, renk), ("right", ust, renk), ("insideV", ic_yatay, renk)]:
        e = OxmlElement(f"w:{ad}")
        e.set(qn("w:val"), "single" if boyut else "nil"); e.set(qn("w:sz"), str(boyut)); e.set(qn("w:color"), r)
        b.append(e)
    tblPr.append(b)


def hucre_bosluk(t, ust=50, alt=50, sol=80, sag=80):
    tblPr = t._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for ad, v in [("top", ust), ("bottom", alt), ("left", sol), ("right", sag)]:
        e = OxmlElement(f"w:{ad}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); m.append(e)
    tblPr.append(m)


def tekrar_eden_baslik(satir):
    trPr = satir._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); trPr.append(e)


def bolunmesin(satir):
    trPr = satir._tr.get_or_add_trPr()
    e = OxmlElement("w:cantSplit"); e.set(qn("w:val"), "true"); trPr.append(e)


def paragraf_alt_cizgi(p, renk=LACIVERT_HEX, boyut=8):
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr"); e = OxmlElement("w:bottom")
    e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(boyut)); e.set(qn("w:space"), "1"); e.set(qn("w:color"), renk)
    b.append(e); pPr.append(b)


def calistir(p, metin, punto=9, kalin=False, italik=False, renk=None):
    """**kalın** işaretlerini ve [@atıf]ları işleyerek metni ekler."""
    metin = atiflari_coz(metin)
    for i, parca in enumerate(metin.split("**")):
        if not parca:
            continue
        r = p.add_run(parca)
        r.font.name = YAZI; r._element.rPr.rFonts.set(qn("w:eastAsia"), YAZI)
        r.font.size = Pt(punto); r.bold = kalin or i % 2 == 1; r.italic = italik
        if renk is not None:
            r.font.color.rgb = renk
    return p


class Form:
    def __init__(self):
        self.d = docx.Document(SABLON)
        govde = self.d.element.body
        for e in list(govde):
            if e.tag != qn("w:sectPr"):
                govde.remove(e)
        st = self.d.styles["Normal"]
        st.font.name = YAZI; st.font.size = Pt(9)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), YAZI)
        s = self.d.sections[0]
        s.left_margin = s.right_margin = Cm(2.2); s.top_margin = Cm(2.0); s.bottom_margin = Cm(1.8)
        self.genislik = (s.page_width - s.left_margin - s.right_margin) / 360000  # cm
        self.n_tablo = self.n_sekil = 0
        self.alt_no = [0, 0]
        self._sayfa_no()

    def _sayfa_no(self):
        alt = self.d.sections[0].footer
        p = alt.paragraphs[0] if alt.paragraphs else alt.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for kod in ["PAGE"]:
            r = p.add_run(); r.font.size = Pt(9); r.font.name = YAZI
            for tip, metin in [("begin", None), (None, kod), ("end", None)]:
                if tip:
                    f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), tip); r._element.append(f)
                else:
                    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = metin; r._element.append(t)

    def p(self, metin="", hiza=WD_ALIGN_PARAGRAPH.JUSTIFY, punto=9, once=0, sonra=4, **kw):
        par = self.d.add_paragraph()
        par.alignment = hiza
        pf = par.paragraph_format
        pf.space_before = Pt(once); pf.space_after = Pt(sonra); pf.line_spacing = 1.15
        if metin:
            calistir(par, metin, punto=punto, **kw)
        return par

    def bolum(self, baslik):
        self.alt_no = [self.alt_no[0] + 1, 0]
        par = self.p(once=10, sonra=5, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(par, f"{self.alt_no[0]}.  {baslik.upper()}", punto=11, kalin=True, renk=LACIVERT)
        par.paragraph_format.keep_with_next = True
        return par

    def alt(self, baslik):
        self.alt_no[1] += 1
        par = self.p(once=6, sonra=3, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(par, f"{self.alt_no[0]}.{self.alt_no[1]}  {baslik}", punto=9.5, kalin=True, renk=LACIVERT)
        par.paragraph_format.keep_with_next = True
        return par

    def madde(self, metin, isaret="•"):
        par = self.p(sonra=2)
        par.paragraph_format.left_indent = Cm(0.55); par.paragraph_format.first_line_indent = Cm(-0.35)
        calistir(par, f"{isaret}  ", renk=LACIVERT, kalin=True)
        calistir(par, metin)
        return par

    def kutu(self, metin, baslik=None):
        par = self.p()
        if baslik:
            calistir(par, baslik + " ", kalin=True)
        calistir(par, metin)
        return par

    def tablo(self, satirlar, genislik_oran, baslik, hiza=None, kalin_ilk_sutun=False, punto=8, vurgu_satir=None):
        self.n_tablo += 1
        cap = self.p(once=6, sonra=3, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(cap, f"Tablo {self.n_tablo}. ", punto=8.5, kalin=True, renk=LACIVERT)
        calistir(cap, baslik, punto=8.5)
        cap.paragraph_format.keep_with_next = True
        t = self.d.add_table(rows=len(satirlar), cols=len(satirlar[0]))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        tablo_kenar(t); hucre_bosluk(t)
        toplam = sum(genislik_oran)
        hiza = hiza or (["L"] + ["C"] * (len(satirlar[0]) - 1))
        for i, satir in enumerate(satirlar):
            bolunmesin(t.rows[i])
            for j, deger in enumerate(satir):
                c = t.cell(i, j)
                c.width = Cm(self.genislik * genislik_oran[j] / toplam)
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                par = c.paragraphs[0]
                par.alignment = {"L": WD_ALIGN_PARAGRAPH.LEFT, "C": WD_ALIGN_PARAGRAPH.CENTER,
                                 "J": WD_ALIGN_PARAGRAPH.JUSTIFY}[hiza[j]]
                if i == 0:
                    calistir(par, str(deger), punto=punto, kalin=True)
                else:
                    calistir(par, str(deger), punto=punto, kalin=(kalin_ilk_sutun and j == 0)
                             or (vurgu_satir is not None and i == vurgu_satir))
        tekrar_eden_baslik(t.rows[0])
        if len(satirlar) <= 12:  # kısa tablolar sayfa arasında bölünmesin
            for satir in t.rows[:-1]:
                for c in satir.cells:
                    for par in c.paragraphs:
                        par.paragraph_format.keep_with_next = True
        self.p(sonra=2)
        return t

    def sekil(self, yol, baslik, oran=1.0):
        self.n_sekil += 1
        par = self.p(hiza=WD_ALIGN_PARAGRAPH.CENTER, once=4, sonra=2)
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(yol), width=Cm(self.genislik * oran))
        cap = self.p(hiza=WD_ALIGN_PARAGRAPH.CENTER, sonra=8)
        calistir(cap, f"Şekil {self.n_sekil}. ", punto=8.5, kalin=True, renk=LACIVERT)
        calistir(cap, baslik, punto=8.5)
        return self.n_sekil

    def sayfa_sonu(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def kaynakca(self):
        for i, k in enumerate(SIRA, 1):
            par = self.p(sonra=2, hiza=WD_ALIGN_PARAGRAPH.LEFT, punto=8)
            par.paragraph_format.left_indent = Cm(0.75); par.paragraph_format.first_line_indent = Cm(-0.75)
            calistir(par, f"[{i}]\t", punto=8, kalin=True, renk=LACIVERT)
            r = par.add_run(KAYNAK[k]); r.font.name = YAZI; r.font.size = Pt(8)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(0.75))


# ---------------------------------------------------------------- İçerik
f = Form()
d = f.d
r18, eff, cnn, svm = (PILOT[m] for m in ["ResNet18", "EfficientNet-B0", "SimpleCNN", "HOG+SVM"])
alan = EDA["kutu_goreli_alan_medyan"]
B = PILOT["bolme_boyutlari"]

# Kapak bloğu
f.p(sonra=2)
baslik = f.p(hiza=WD_ALIGN_PARAGRAPH.CENTER, sonra=4)
calistir(baslik, "Hava Aracı Yüzey Muayenesine Yönelik Metal Yüzey Kusurlarının Evrişimsel Sinir Ağlarıyla "
         "Sınıflandırılması ve Grad-CAM Açıklamalarının Kusur Konumlarıyla Nicel Doğrulanması",
         punto=13, kalin=True, renk=LACIVERT)
baslik.paragraph_format.space_after = Pt(8)
bilgi = d.add_table(rows=3, cols=4)
bilgi.alignment = WD_TABLE_ALIGNMENT.CENTER
tablo_kenar(bilgi, ust=8, alt=8, ic_yatay=2); hucre_bosluk(bilgi, 40, 40, 90, 90)
for i, (a, b, c, e) in enumerate([
    ("Ders", "YMÜ425 Uygulamalı Sinir Ağları", "Dönem", "2026–2027 Güz"),
    ("Öğretim Üyesi", "Fatih Özyurt", "Grup / Konu No", "Grup 8 / Konu 8"),
    ("Atanan Konu", "Hava Aracı Yüzeylerinde Görüntü Tabanlı Kusur ve Hasar Tespiti", "Teslim", "10 Kasım 2026"),
]):
    for j, (v, gen) in enumerate(zip((a, b, c, e), (2.6, 7.4, 2.8, 3.8))):
        hc = bilgi.cell(i, j); hc.width = Cm(gen)
        calistir(hc.paragraphs[0], v, punto=8, kalin=j in (0, 2))
f.p(sonra=2)

f.bolum("Proje Başlığı")
f.p("Hava Aracı Yüzey Muayenesine Yönelik Metal Yüzey Kusurlarının Evrişimsel Sinir Ağlarıyla Sınıflandırılması ve "
    "Grad-CAM Açıklamalarının Kusur Konumlarıyla Nicel Doğrulanması", kalin=True)

f.bolum("Proje Ekibi")
f.tablo([
    ["Öğrenci Adı / Soyadı", "Öğrenci Numarası", "Projedeki Görevi"],
    ["Mustafa Emre Bulut", NO_E or "—", "Derin modellerin (SimpleCNN, ResNet, EfficientNet) eğitimi ve ablasyon deneyleri; "
     "Grad-CAM/LayerCAM nicel değerlendirmesi; uçak veri setine aktarım deneyleri; demo uygulaması; sunum"],
    ["Muhammed Hasan Kurt", NO_H or "—", "HOG+SVM referans modeli; hata ve sağlamlık analizi; proje raporu ve kaynakça; "
     "kod deposunun düzeni ve yeniden üretilebilirlik kontrolü"],
    ["Ortak sorumluluk", "—", "Literatür taraması, veri inceleme ve ön işleme, deney tasarımı ve sonuçların yorumlanması; "
     "her iki üye de tüm aşamalara hâkimdir"],
], [3.2, 2.4, 10.4], "Proje ekibi ve görev dağılımı", hiza=["L", "C", "L"], kalin_ilk_sutun=True)

f.bolum("Proje Özeti")
OZET = (
    "Hava araçlarının bakımında gövde yüzeyindeki çizik, çatlak, göçük ve korozyon gibi kusurlar büyük ölçüde insan gözüyle "
    "muayene edilmekte; bu süreç uzun, maliyetli ve denetçinin deneyimine bağlı kalmaktadır. Bu proje, metal yüzey "
    "kusurlarını görüntüden otomatik olarak sınıflandıran ve kararının görüntünün hangi bölgesine dayandığını gösteren "
    "açıklanabilir bir derin öğrenme sistemi geliştirmeyi amaçlamaktadır. Ana veri kümesi, altı kusur sınıfında 1800 "
    "görüntü ve kusur konumlarını gösteren sınırlayıcı kutu etiketleri içeren NEU-DET veri setidir. Klasik bir referans "
    "yöntem olarak yönlü gradyan histogramı ile destek vektör makinesi, sıfırdan eğitilen basit bir evrişimsel sinir ağı "
    "ve ImageNet üzerinde önceden eğitilmiş ResNet ile EfficientNet modelleri aynı sızıntısız eğitim, doğrulama ve test "
    "bölmesi üzerinde karşılaştırılacaktır. Modellerin karar bölgeleri Grad-CAM ve türevleriyle görselleştirilecek; bu "
    "ısı haritaları veri setindeki kusur kutularıyla isabet oranı ve kutu içi enerji oranı ölçütleri kullanılarak nicel "
    "olarak doğrulanacaktır. Böylece yüksek sınıflandırma başarısının gerçekten kusur bölgesine bakılarak elde edilip "
    "edilmediği sınanacaktır. Ardından NEU üzerinde öğrenilen temsillerin az sayıda etiketli uçak gövdesi kusur "
    "görüntüsüne aktarılabilirliği incelenecektir. Ön çalışmada veri seti incelenmiş, kümeler arasında sızıntıya yol açan "
    "kopya görüntüler giderilmiş ve dört modelle pilot deney yapılmıştır. Pilot deneyde test kümesinde en yüksek "
    "doğruluğa ulaşan modelin ısı haritalarının kusur bölgesini en az yakalayan model olduğu görülmüştür. Proje sonunda "
    "karşılaştırmalı deney sonuçları, hata analizi ve görüntü yüklendiğinde kusur sınıfını ve ısı haritasını gösteren "
    "çalışır bir web arayüzü ortaya konulacaktır."
)
f.kutu(OZET)
f.p("**Anahtar Kelimeler:** Yüzey kusuru tespiti, evrişimsel sinir ağları, transfer öğrenme, açıklanabilir yapay zekâ, Grad-CAM",
    hiza=WD_ALIGN_PARAGRAPH.LEFT, once=2)

# ---------------------------------------------------------------- Özgün değer
f.bolum("Projenin Özgün Değeri")
f.alt("Problemin önemi")
f.p("Hava araçlarının güvenli işletimi, gövde ve kanat yüzeylerinin düzenli muayenesine dayanmaktadır. Bakım "
    "hangarlarında bu muayene çoğunlukla görsel olarak yapılmakta; süreç zaman alıcı, maliyetli ve sonucu büyük ölçüde "
    "denetçinin deneyimine bağlıdır [@avdelidis]. Bu nedenle insansız hava aracıyla görüntü toplama ve evrişimsel sinir "
    "ağları (CNN) ile kusur tanıma yaklaşımları son yıllarda öne çıkmıştır [@avdelidis,plastropoulos,brandoli]. Ancak bu "
    "çalışmaların ortak sınırlılığı, kullanılan uçak verilerinin büyük kısmının kamuya açık olmaması ve veri miktarının "
    "az olmasıdır [@avdelidis]. Endüstriyel metal yüzeylerde ise kamuya açık ve etiketli veri setleri bulunmakta ve "
    "görüntü tabanlı kusur tespiti kapsamlı biçimde çalışılmaktadır [@wen].")
f.alt("Literatürdeki yaklaşımlar ve eksiklik")
f.tablo([
    ["Çalışma", "Veri", "Yöntem", "Bulgu", "Sınırlılık / Bu projeyle ilişki"],
    ["Avdelidis vd. [@avdelidis]", "Bakım hangarında İHA ile toplanan uçak görüntüleri (kamuya kapalı)",
     "Önceden eğitilmiş CNN'lerin yeniden eğitilmesi", "Kusur tanımada DenseNet201 ile %81,82 doğruluk",
     "Veri açık değil; açıklanabilirlik yok"],
    ["Plastropoulos vd. [@plastropoulos]", "İHA ile toplanan uçak gövdesi görüntüleri",
     "Derin öğrenme tabanlı tespit + kusur boyutu tahmini", "Göçük ağırlıklı çok sınıflı kusur tespiti",
     "Veri açık değil; açıklanabilirlik yok"],
    ["Brandoli vd. [@brandoli]", "D-Sight gövde bağlantı görüntüleri", "Transfer öğrenme ile korozyon tespiti",
     "Az veride transfer öğrenmenin yararı", "Tek kusur türü; özel görüntüleme cihazı"],
    ["Aboulhosn vd. [@aboulhosn]", "Çelik yüzey kusurları", "CNN + veri artırma + açıklanabilir YZ",
     "Kusur tespiti ve bölütleme; kararların görselleştirilmesi", "Açıklamalar nitel; kusur konumuyla sayısal doğrulama yok"],
    ["Fu vd. [@fu]", "NEU (gürültüsüz ve gürültülü test)", "SqueezeNet tabanlı çok ölçekli havuzlama CNN",
     "Yüksek doğruluk; sınıf aktivasyon haritasıyla kusur bölgeleri gösterilmiş", "Haritalar yalnızca örneklerle nitel incelenmiş"],
    ["He vd. [@he_det]", "NEU-DET (kutu etiketli)", "Çok seviyeli öznitelik füzyonu + bölge önerisi", "ResNet50 ile 82,3 mAP",
     "Tespit modeli; kutular eğitimde kullanılıyor"],
    ["Roth vd. [@patchcore]", "MVTec AD [@mvtec]", "PatchCore (denetimsiz anomali tespiti)", "Yalnız kusursuz örneklerle eğitim",
     "Opsiyonel ek deney için aday"],
], [2.6, 3.2, 3.2, 3.4, 3.6], "Konuyla ilgili seçilmiş çalışmalar ve bu projeyle ilişkileri",
    hiza=["L", "L", "L", "L", "L"], kalin_ilk_sutun=True, punto=7.5)
f.p("Kamuya açık metal yüzey verileri arasında NEU veri seti öne çıkmakta [@he_det,wen] ve üzerinde CNN tabanlı "
    "yöntemlerle çok yüksek sınıflandırma başarıları raporlanmaktadır [@fu,aboulhosn]. Ancak yüksek doğruluk, modelin kararını "
    "gerçekten kusur bölgesine dayandırdığını göstermez: derin ağlar, eğitim verisindeki arka plan dokusu ya da genel "
    "parlaklık gibi görevle ilgisiz ipuçlarından yararlanarak da yüksek başarı elde edebilir; bu tür sahte (spurious) ilişkiler modelin yeni koşullara genellenmesini bozmaktadır [@kirichenko]. "
    "Ön çalışmamızda sınıfların ortalama parlaklıklarının belirgin biçimde farklılaştığı görülmüştür (örneğin scratches "
    f"için {virgul(EDA['parlaklik_ort_std']['scratches'][0], 1)}, pitted_surface için "
    f"{virgul(EDA['parlaklik_ort_std']['pitted_surface'][0], 1)} gri düzey); bu, böyle bir kısayolun olası olduğunu "
    "göstermektedir. Grad-CAM [@gradcam] ve LayerCAM [@layercam] gibi yöntemler model kararlarını görselleştirmede "
    "yaygın olarak kullanılmakta, fakat kusur tespiti çalışmalarında bu haritalar çoğunlukla birkaç örnek üzerinden nitel "
    "olarak yorumlanmaktadır [@fu,aboulhosn]. XAI literatürünü tarayan sistematik bir derleme de açıklama yöntemlerinin önemli bir kısmının yalnızca örnek görsellerle değerlendirildiğini ortaya koymuştur [@nauta]. Oysa bir açıklama haritasının görsel olarak ikna edici olması, modelin gerçek karar "
    "mekanizmasını yansıttığını garanti etmez [@nauta,quantus].")
f.alt("Projenin katkısı")
f.p("Bu proje söz konusu eksikliği gidermek için genel XAI literatüründe önerilen yer-gerçeği (ground truth) tabanlı değerlendirme yaklaşımını [@clevrxai,quantus] metal yüzey kusuru alanına uyarlamaktadır. NEU-DET'teki kusur kutuları "
    "eğitimde hiç kullanılmadan, yalnızca açıklamaları sınamak için kullanılacak; Grad-CAM haritalarının kusur bölgesiyle "
    "örtüşmesi isabet oranı (pointing game) ve kutu içi enerji oranıyla ölçülüp kutu alanından kaynaklanan "
    "şans düzeyiyle karşılaştırılacaktır. Ön çalışmamız bu sorunun gerçek olduğunu göstermektedir: test kümesinde en "
    f"yüksek macro-F1 değerine ({virgul(eff['test_macroF1'])}) ulaşan EfficientNet-B0'ın isabet oranı "
    f"({yuzde(CAM['EfficientNet-B0']['pointing_game'])}), ResNet18'in isabet oranından "
    f"({yuzde(CAM['ResNet18']['pointing_game'])}) daha düşük çıkmıştır. Bu farkın mimariden mi yoksa Grad-CAM için seçilen hedef katmandan mı kaynaklandığı proje kapsamında ayrıca sınanacaktır. Ayrıca çelik yüzeylerde öğrenilen temsillerin, az "
    "etiketli uçak gövdesi görüntülerine aktarılabilirliği [@zhuang] sınanarak çalışma proje başlığındaki hava "
    "aracı muayenesi bağlamına doğrudan bağlanacaktır [@roboflow].")
f.alt("Araştırma soruları ve hipotezler")
f.tablo([
    ["", "Araştırma sorusu", "Hipotez", "Nasıl sınanacak"],
    ["AS1", "ImageNet ile önceden eğitilmiş CNN'ler, klasik HOG+SVM'ye ve sıfırdan eğitilen CNN'e göre ne kadar üstündür?",
     "H1: Önceden eğitilmiş modeller iki referans yöntemi de aynı test kümesinde anlamlı biçimde geçer.",
     "5 tohum, macro-F1 ortalama ± std, McNemar testi (p < 0,05)"],
    ["AS2", "Yüksek sınıflandırma başarısı, modelin kusur bölgesine bakarak karar verdiği anlamına gelir mi?",
     "H2: Isı enerjisinin kutu içindeki oranı şans düzeyinin üzerindedir; ancak doğruluk ile açıklama kalitesi aynı "
     "sıralamayı izlemez ve sınıfa göre farklılaşır.",
     "İsabet oranı, kutu içi enerji, eşiklenmiş harita IoU; sınıf bazında"],
    ["AS3", "Çelik kusurlarında öğrenilen temsiller az etiketli uçak gövdesi görüntülerine aktarılabilir mi?",
     "H3: NEU ile ara ön eğitim alan model, yalnızca ImageNet ile başlatılan modelden daha yüksek macro-F1 elde eder.",
     "Kaynak görüntüye göre gruplanmış 5 katlı çapraz doğrulama"],
], [1.0, 5.0, 5.4, 4.6], "Araştırma soruları, hipotezler ve sınama yöntemleri", hiza=["C", "L", "L", "L"],
    kalin_ilk_sutun=True, punto=7.5)

# ---------------------------------------------------------------- Amaç ve hedefler
f.bolum("Amaç ve Hedefler")
f.kutu("Metal yüzey kusurlarını görüntüden sınıflandıran, kararlarını kusur konumlarıyla nicel olarak doğrulanmış ısı "
       "haritalarıyla açıklayan ve hava aracı yüzey muayenesine aktarılabilen bir derin öğrenme sistemi geliştirmek.",
       baslik="Genel amaç:")
f.tablo([
    ["Hedef", "Ölçülebilir başarı ölçütü", "Kontrol yöntemi", "İP"],
    ["H-1  Sızıntısız veri hazırlama", "Kümeler arası birebir/yakın kopya = 0; tabakalı %70/15/15 bölme",
     "Kopya kontrol betiği, bölme tablosu", "İP1–2"],
    ["H-2  Model karşılaştırması", "En iyi model test macro-F1 ≥ 0,95 ve referans yöntemleri anlamlı biçimde geçmesi",
     "5 tohum ortalama ± std, McNemar testi", "İP3"],
    ["H-3  Açıklamaların doğrulanması", "Grad-CAM isabet oranı ≥ %80; kutu içi enerji > şans düzeyi (tüm sınıflar)",
     "NEU-DET kutularıyla isabet oranı, enerji oranı, IoU", "İP4"],
    ["H-4  Uçak yüzeyine aktarım", "NEU ara ön eğitimli ve ImageNet başlangıçlı modellerin macro-F1 farkı ve %95 güven aralığı",
     "Gruplanmış 5 katlı çapraz doğrulama", "İP5"],
    ["H-5  Çalışır sistem", "Görüntü başına çıkarım < 1 sn; sınıf, olasılık ve ısı haritası çıktısı", "Gradio arayüzünde canlı gösterim",
     "İP7"],
    ["H-6  Yeniden üretilebilirlik", "Tüm deneylerin tek komutla yeniden çalıştırılabilmesi", "GitHub deposu, seed = 42, "
     "hiperparametre tablosu", "İP7"],
], [3.6, 6.0, 4.9, 1.2], "Hedefler ve başarı ölçütleri", hiza=["L", "L", "L", "C"], kalin_ilk_sutun=True)

# ---------------------------------------------------------------- Yöntem
f.bolum("Yöntem ve Teknikler")
f.p("Çalışma; problem tanımı, literatür, veri inceleme, ön işleme, model eğitimi, karşılaştırmalı deneyler, açıklanabilirlik "
    "değerlendirmesi ve hata analizi adımlarından oluşan bir akışla yürütülmektedir. Her bileşen aşağıda ne, neden ve nasıl "
    "sorularına göre açıklanmıştır.")
f.alt("Veri setleri")
f.tablo([
    ["Özellik", "NEU-DET (ana veri)", "Aircraft Skin Defects (aktarım)"],
    ["Kaynak", "Northeastern Univ. [@he_det]; Kaggle kopyası", "Roboflow Universe [@roboflow]"],
    ["İçerik", "Sıcak haddelenmiş çelik şerit yüzeyleri", "Üç uçak tipinin gövde yüzeyleri"],
    ["Örnek / sınıf", "1800 görüntü, 6 sınıf × 300", "372 görüntü, 5 sınıf"],
    ["Sınıflar", "crazing, inclusion, patches, pitted_surface, rolled-in_scale, scratches",
     "crack, dent, scratch, paint-off, missing-head"],
    ["Görüntü", "200×200 px, gri düzey", "Değişken boyut, renkli"],
    ["Etiket", "Sınıf + sınırlayıcı kutu (Pascal VOC)", "Sınırlayıcı kutu"],
    ["Lisans", "Akademik kullanım", "CC BY 4.0"],
    ["Kullanım", "Model eğitimi, karşılaştırma, açıklama doğrulaması", "Aktarım deneyi (kusur bölgeleri kırpılarak); ayrıntılı inceleme İP5'te"],
], [2.6, 6.7, 6.7], "Kullanılacak veri setleri", hiza=["L", "L", "L"], kalin_ilk_sutun=True)
f.p("**Neden NEU-DET:** sınıflar dengelidir, akademik çalışmalarda yaygın olarak kullanıldığı için sonuçlar literatürle "
    "karşılaştırılabilir ve kutu etiketleri açıklama haritalarının nicel olarak doğrulanmasına imkân verir. **Neden uçak "
    "verisi:** proje başlığındaki hava aracı bağlamını doğrudan sınamak için. Uçak verisindeki kutular kırpılarak "
    "sınıflandırma örneklerine dönüştürülecek; aynı kaynak görüntüden gelen kırpıntılar sızıntıyı önlemek için aynı kümede "
    "tutulacaktır. MVTec AD [@mvtec] üzerinde denetimsiz anomali tespiti zaman kalırsa ek deney olarak planlanmıştır.")
f.alt("Veri inceleme ve ön işleme (gerçekleştirildi)")
f.tablo([
    ["Kontrol", "Bulgu", "Yapılan işlem"],
    ["Boyut ve renk modu", "1800 görüntünün tamamı 200×200; RGB olarak kaydedilmiş gri görüntüler", "224×224'e ölçekleme, 3 kanal korunur"],
    ["Sınıf dağılımı", "Her sınıfta 300 görüntü (tamamen dengeli)", "Tabakalı bölme; sınıf ağırlığı gerekmez"],
    ["Eksik etiket", ", ".join(EDA["etiketsiz_goruntuler"]) + " için XML yok", "Sınıflandırmada tutulur, açıklama değerlendirmesinden çıkarılır"],
    ["Birebir kopya (MD5)", "patches_101 = patches_105; eğitim ve doğrulama kümelerine ayrılıyordu", "Aynı kümeye taşındı"],
    ["Yakın kopya (aHash + piksel farkı)", "inclusion_24 ≈ inclusion_39 (ortalama fark 3,3 gri düzey)", "Aynı kümeye taşındı"],
    ["Parlaklık", "Sınıf ortalamaları 95–177 gri düzey arasında değişiyor", "Kısayol riski; AS2'de incelenecek"],
    ["Kusur boyutu", f"Medyan kutu oranı inclusion {yuzde(alan['inclusion'])} – pitted_surface {yuzde(alan['pitted_surface'])}",
     "Açıklama ölçümünde şans düzeyi ayrıca hesaplanır"],
], [3.4, 7.0, 5.6], "Veri inceleme bulguları ve yapılan işlemler", hiza=["L", "L", "L"], kalin_ilk_sutun=True)
f.sekil(SEKIL / "s1_ornekler.png", "NEU-DET sınıflarından örnek görüntüler; turuncu çerçeveler kusur kutularını gösterir.")
f.sekil(SEKIL / "s2_dagilimlar.png", f"(a) Sızıntısız bölme sonrası sınıf ve küme dağılımı (eğitim {B['egitim']}, doğrulama "
        f"{B['dogrulama']}, test {B['test']}); (b) kusur kutusunun görüntüye oranı. Kusur büyüklüğü sınıflar arasında büyük "
        "farklılık göstermektedir.")
f.p("**Bölme:** Kaggle'daki train/validation klasörleri birleştirilip sabit tohumla (42) **tabakalı %70/%15/%15** bölme "
    "yeniden üretilmiştir; böylece model seçimi için ayrı bir doğrulama kümesi ve yalnızca en sonda bir kez kullanılan bağımsız "
    "bir test kümesi elde edilmiştir [@kapoor]. **Normalizasyon:** önceden eğitilmiş modellerle uyum için sabit ImageNet "
    "ortalama ve standart sapması [@wightman] kullanılır; bu değerler veriden öğrenilmediği için sızıntıya yol açmaz. HOG+SVM'de "
    "öznitelik standardizasyonu yalnızca eğitim kümesinden öğrenilir. **Veri artırma** [@mumuni] yalnızca eğitim kümesine "
    "uygulanır: yatay/dikey çevirme (kusur yönü sınıfı değiştirmez) ile parlaklık/kontrast değişimi (muayenedeki aydınlatma "
    "farkları).")
f.alt("Modeller")
f.tablo([
    ["Model", "Tür", "Neden seçildi", "Uyarlama"],
    ["HOG+SVM [@wen]", "Klasik makine öğrenmesi (referans)", "Derin öğrenme öncesi kusur sınıflandırmasının tipik yaklaşımı",
     "16×16 hücreli HOG + RBF SVM; C doğrulamada seçilir"],
    ["SimpleCNN", "Sıfırdan eğitilen CNN (referans)", "Ön eğitimin katkısını ayrıştırmak", "4 × (Conv–BN–ReLU–MaxPool), GAP, dropout 0,3"],
    ["ResNet18 / 50 [@wightman]", "Önceden eğitilmiş CNN", "Artık bağlantılarla derin ağın kararlı eğitimi; yaygın referans mimari",
     "ImageNet ağırlıkları, 6 sınıflı yeni çıkış katmanı, tüm katmanlarda ince ayar"],
    ["EfficientNet-B0 [@efficientnetv2]", "Önceden eğitilmiş CNN", "Derinlik/genişlik/çözünürlük birlikte ölçeklenir; az parametre, uç "
     "cihaza (İHA) uygun", "ResNet ile aynı; ek olarak dondurulmuş gövde karşılaştırması"],
], [3.3, 3.0, 5.2, 4.5], "Karşılaştırılacak modeller", hiza=["L", "L", "L", "L"], kalin_ilk_sutun=True)
hiper = [["Hiperparametre", "SimpleCNN", "ResNet18", "EfficientNet-B0"],
         ["Başlangıç ağırlıkları", "Rastgele", "ImageNet", "ImageNet"],
         ["Parametre sayısı (milyon)"] + [virgul(PILOT[m]["parametre_sayisi_M"], 2) for m in MODELLER[1:]],
         ["Optimizasyon", "AdamW", "AdamW", "AdamW"],
         ["Öğrenme oranı"] + [f"{PILOT[m]['lr']:.0e}".replace("e-0", "e-") for m in MODELLER[1:]],
         ["Weight decay / Batch / Epoch", "1e-4 / 32 / 15", "1e-4 / 32 / 15", "1e-4 / 32 / 15"],
         ["Zamanlayıcı / Kayıp", "Kosinüs / Çapraz entropi", "Kosinüs / Çapraz entropi", "Kosinüs / Çapraz entropi"],
         ["Model seçim kriteri", "Doğrulama macro-F1", "Doğrulama macro-F1", "Doğrulama macro-F1"],
         ["Seçilen epoch"] + [str(PILOT[m]["secilen_epoch"]) for m in MODELLER[1:]],
         ["Eğitim süresi (sn, RTX 4070 Laptop)"] + [str(round(PILOT[m]["egitim_suresi_sn"])) for m in MODELLER[1:]]]
f.tablo(hiper, [5.2, 3.6, 3.6, 3.6], "Pilot deneyde kullanılan eğitim ayarları (seed = 42)", kalin_ilk_sutun=True)
f.alt("Açıklanabilirlik ve nicel doğrulama")
f.p("Grad-CAM [@gradcam], son evrişim katmanındaki öznitelik haritalarını, hedef sınıf skorunun bu haritalara göre "
    "gradyanlarının uzamsal ortalamasıyla ağırlıklandırıp toplar ve ReLU uygulayarak bir ısı haritası üretir. Grad-CAM, "
    "farklı katmanlardaki haritaları birleştiren LayerCAM [@layercam] ile karşılaştırılacak; ölçümler Quantus [@quantus] kütüphanesindeki yerelleştirme metrikleriyle de doğrulanacaktır. Her test görüntüsü için "
    "gerçek sınıfa ait harita 200×200 boyutuna ölçeklenip NEU-DET kutularından üretilen maske ile karşılaştırılır:")
f.madde("**İsabet oranı (pointing game) [@quantus]:** haritanın en yüksek değerli pikselinin bir kusur kutusu içinde kalma oranı.")
f.madde("**Kutu içi enerji oranı:** harita değerleri toplamının kutu içinde kalan payı.")
f.madde("**Şans düzeyi:** kutuların görüntüye oranı; düzgün dağılmış bir haritanın beklenen enerji oranıdır. Enerji oranından "
        "çıkarılarak sınıflar arası kutu boyutu farkı ortadan kaldırılır.")
f.madde("**IoU:** eşiklenmiş haritanın kutu maskesiyle kesişim/birleşim oranı (eşik doğrulama kümesinde belirlenir).")
f.alt("Deneysel tasarım, metrikler ve istatistik")
f.tablo([
    ["Deney", "Bağımsız değişken", "Sabit tutulanlar", "Yanıtladığı soru"],
    ["D1  Model karşılaştırması", "Mimari (4 model)", "Bölme, artırma, epoch, seed kümesi", "AS1"],
    ["D2  Ön eğitimin etkisi", "Rastgele / ImageNet başlangıç", "Mimari (ResNet18)", "AS1"],
    ["D3  İnce ayar stratejisi", "Tüm katmanlar / dondurulmuş gövde", "Mimari, veri", "AS1"],
    ["D4  Veri artırma ablasyonu", "Artırma var / yok", "Mimari, ön eğitim", "AS1"],
    ["D5  Açıklama kalitesi", "Açıklama yöntemi × model", "Eğitilmiş modeller", "AS2"],
    ["D6  Sağlamlık", "Gürültü, bulanıklık, parlaklık şiddeti", "Eğitilmiş modeller", "AS2"],
    ["D7  Uçak verisine aktarım", "ImageNet / ImageNet→NEU başlangıç", "Mimari, çapraz doğrulama katları", "AS3"],
], [4.0, 4.4, 4.6, 3.0], "Planlanan deneyler", hiza=["L", "L", "L", "C"], kalin_ilk_sutun=True)
f.madde("**Metrikler:** Accuracy, macro Precision / Recall / F1, sınıf bazlı F1, karmaşıklık matrisi, ROC-AUC (bire karşı hepsi), "
        "isabet oranı, kutu içi enerji, IoU ve görüntü başına çıkarım süresi. Macro-F1 her sınıfa eşit ağırlık verdiği için ana "
        "metrik seçilmiştir.")
f.madde("**İstatistik:** Her yapılandırma 5 farklı tohumla eğitilip ortalama ± standart sapma raporlanacak; iki modelin aynı test "
        "örnekleri üzerindeki hataları McNemar testiyle karşılaştırılacaktır [@rainio].")
f.madde("**Sızıntı önlemleri:** Model ve hiperparametre seçimi yalnızca doğrulama kümesiyle yapılır; test kümesi en sonda bir kez "
        "kullanılır; kopya görüntüler aynı kümede tutulur; uçak verisinde bölme kaynak görüntüye göre gruplanır [@kapoor].")
f.madde("**Hata analizi:** Yanlış sınıflandırılan örnekler ısı haritalarıyla birlikte incelenecek; hataların hangi sınıf "
        "çiftlerinde yoğunlaştığı ve görsel nedenleri raporlanacaktır.")

f.alt("Ön çalışma: pilot deney sonuçları")
f.p("Dört model aynı bölme üzerinde tek tohumla eğitilmiş ve test kümesinde değerlendirilmiştir (Tablo "
    f"{f.n_tablo + 1}). Sonuçlar ön çalışma niteliğindedir; nihai sonuçlar çok tohumlu deneylerle raporlanacaktır.")
en_iyi_satir = 1 + MODELLER.index(max(MODELLER, key=lambda m: PILOT[m]["test_macroF1"]))
f.tablo([["Model", "Doğrulama macro-F1", "Test accuracy", "Test macro-F1", "Grad-CAM isabet", "Kutu içi enerji"]] + [
    [m + (f" (C = {PILOT[m]['secilen_C']})" if m == "HOG+SVM" else ""), virgul(PILOT[m]["dogrulama_macroF1"]),
     virgul(PILOT[m]["test_accuracy"]), virgul(PILOT[m]["test_macroF1"]),
     yuzde(CAM[m]["pointing_game"]) if m in CAM else "—", yuzde(CAM[m]["kutu_ici_enerji_orani"]) if m in CAM else "—"]
    for m in MODELLER], [4.0, 2.5, 2.3, 2.3, 2.5, 2.4],
    f"Pilot deney sonuçları (test kümesi, n = {B['test']}; şans düzeyi = "
    f"{yuzde(CAM['ResNet18']['sans_duzeyi_kutu_alani'])}). Kalın satır en yüksek test macro-F1 değerini gösterir.",
    kalin_ilk_sutun=True, vurgu_satir=en_iyi_satir)
f.sekil(SEKIL / "s3_ana_bulgu.png", "Ana ön bulgu: sınıflandırma başarısı (mavi) ile Grad-CAM isabet oranı (turuncu) aynı "
        "sıralamayı izlemiyor. Kesikli çizgi, rastgele bir ısı haritasından beklenen değeri gösterir.")
f.p(f"Tablo {f.n_tablo} ve Şekil {f.n_sekil} birlikte değerlendirildiğinde sınıflandırma başarısı ile açıklama kalitesinin aynı sıralamayı izlemediği "
    "görülmektedir: test kümesinde en yüksek macro-F1 değerine ulaşan EfficientNet-B0'ın ısı haritalarının en sıcak noktası "
    f"yalnızca {yuzde(CAM['EfficientNet-B0']['pointing_game'])} oranında kusur kutusunun içine düşerken bu oran ResNet18 için "
    f"{yuzde(CAM['ResNet18']['pointing_game'])} olmuştur. Klasik HOG+SVM'nin macro-F1 değeri ({virgul(svm['test_macroF1'])}) "
    "derin modellerin belirgin biçimde altındadır; karışıklıklar özellikle patches ile crazing ve scratches arasında "
    "yoğunlaşmaktadır (Şekil 4).")
f.sekil(SEKIL / "s4_karmasiklik.png", f"Test kümesi karmaşıklık matrisleri (n = {B['test']}, sınıf başına 45 örnek). Köşegen "
        "doğru sınıflandırmaları gösterir.")
f.sekil(SEKIL / "s5_egitim_egrileri.png", "Eğitim ve doğrulama kaybı (üst) ile doğrulama macro-F1 (alt). Daire, doğrulama "
        "macro-F1'e göre seçilen epoch'u gösterir; test kümesi model seçiminde kullanılmamıştır.")
f.sekil(SEKIL / "s6_sinif_bazli_cam.png", "Sınıf bazında açıklama kalitesi. (a) Isı haritasının en sıcak noktasının kusur "
        "kutusuna düşme oranı; (b) kutu içi enerjinin şans düzeyini aşan kısmı. Kırmızı değerler ısı enerjisinin şans "
        "düzeyinin altında kaldığını, yani modelin kusur yerine arka plana odaklandığını gösterir.")
neg = [(m, s, v) for m in MODELLER[1:] for s, v in CAM[m]["sinif_bazli_enerji_kazanci"].items() if v < 0]
if neg:
    f.p("Sınıf bazında incelendiğinde " + "; ".join(f"{m} modelinde {s} sınıfı için kutu içi enerji şans düzeyinin altında "
        f"kalmıştır ({virgul(v, 3)})" for m, s, v in neg) + ". Bu durumda model kusur yerine arka plan bilgisinden "
        "yararlanıyor olabilir. Bu bulgular, yalnızca birkaç örneğin görsel incelenmesinin yanıltıcı olabileceğini "
        "göstermektedir ve AS2 kapsamında çok tohumlu deneylerle sınanacaktır.")
else:
    f.p("Sınıf bazında incelendiğinde açıklama kalitesinin sınıfa göre belirgin biçimde değiştiği görülmektedir. Bu bulgular, "
        "yalnızca birkaç örneğin görsel incelenmesinin yanıltıcı olabileceğini göstermektedir ve AS2 kapsamında çok tohumlu "
        "deneylerle sınanacaktır.")
f.sekil(SEKIL / "s7_gradcam.png", "Her sınıftan bir test görüntüsü için Grad-CAM ısı haritaları (gerçek sınıfa göre). Kesikli "
        "beyaz çerçeveler kusur kutularıdır; parlak bölgeler modelin karar verirken dayandığı alanları gösterir.")

f.alt("İş paketleri ve zaman planı")
HAFTA = ["H1", "H2", "H3", "H4", "H5", "H6", "H7"]
ip = [
    ("İP1  Literatür ve veri temini", "H-1", {0}),
    ("İP2  Veri inceleme, ön işleme, bölme", "H-1", {0}),
    ("İP3  Model eğitimi ve ablasyonlar (D1–D4)", "H-2", {0, 1, 2}),
    ("İP4  Açıklama değerlendirmesi (D5)", "H-3", {2, 3}),
    ("İP5  Uçak verisine aktarım (D7)", "H-4", {3, 4}),
    ("İP6  Hata ve sağlamlık analizi (D6)", "H-2, H-3", {4, 5}),
    ("İP7  Demo, rapor ve sunum", "H-5, H-6", {5, 6}),
]
durum = {"İP1": "Tamamlandı", "İP2": "Tamamlandı", "İP3": "Pilot yapıldı", "İP4": "Pilot yapıldı"}
f.tablo([["İş paketi", "Hedef"] + HAFTA + ["Durum"]] + [
    [ad, h] + ["" for _ in HAFTA] + [durum.get(ad[:3], "Planlandı")] for ad, h, _ in ip],
    [5.4, 1.5] + [0.75] * 7 + [2.0], "İş paketleri ve zaman planı (H1 = öneri formu teslimini izleyen hafta; sunumlar "
    "finallerden önceki üç haftada)", hiza=["L", "C"] + ["C"] * 7 + ["C"], kalin_ilk_sutun=True, punto=7.5)
gantt = d.tables[-1]
for i, (_, _, haftalar) in enumerate(ip, start=1):
    for h in haftalar:
        golge(gantt.cell(i, 2 + h), ACIK_HEX if durum.get(ip[i - 1][0][:3]) is None else KOYU_HEX)
f.p("Koyu gri hücreler kısmen veya tamamen yürütülmüş işleri, açık gri hücreler planlanan işleri gösterir.", punto=7.5,
    italik=True, renk=GRI)

f.alt("Riskler ve B planları")
f.tablo([
    ["Risk", "Olasılık", "Etki", "B planı"],
    ["NEU'da doğruluğun tavan yapması (ayırt edicilik kaybı)", "Yüksek", "Orta",
     "Asıl katkı açıklama kalitesi ve sağlamlık analizi olduğundan ağırlık bu deneylere verilir"],
    ["Uçak verisinin az ve gürültülü etiketli olması", "Orta", "Orta",
     "Gruplanmış çapraz doğrulama ve güven aralığı; gerekirse sınıf birleştirme"],
    ["Grad-CAM sonucunun hedef katman seçimine duyarlı olması", "Orta", "Orta", "Farklı hedef katmanlar ve LayerCAM ile karşılaştırma"],
    ["GPU belleği / süre kısıtı", "Düşük", "Düşük", "Karışık duyarlıklı (AMP) eğitim, küçük batch, Google Colab yedeği"],
], [5.6, 1.6, 1.4, 7.4], "Proje riskleri ve önlemler", hiza=["L", "C", "C", "L"], kalin_ilk_sutun=False)

f.alt("Araçlar ve beklenen çıktılar")
f.madde("**Yazılım:** Python 3.10, PyTorch 2.11 (CUDA), timm, pytorch-grad-cam, scikit-learn, scikit-image, Albumentations, "
        "Weights & Biases (deney takibi), Gradio (demo), Git/GitHub (ortak geliştirme).")
f.madde("**Donanım:** NVIDIA RTX 4070 Laptop GPU (8 GB); pilot deneyde bir modelin eğitimi 2 dakikanın altında sürmektedir.")
f.madde("**Çıktılar:** karşılaştırmalı deney tabloları, açıklama kalitesi analizi, eğitilmiş modeller, görüntü yüklendiğinde "
        "sınıf, olasılık ve ısı haritası gösteren web arayüzü, yeniden üretilebilir GitHub deposu ve proje raporu.")

f.bolum("Kaynaklar")
f.kaynakca()

assert len(SIRA) == len(KAYNAK), set(KAYNAK) - set(SIRA)
f.d.save(CIKTI)
print("Kaydedildi:", CIKTI)
print("Özet kelime:", len(OZET.split()), "| kaynak:", len(SIRA), "| tablo:", f.n_tablo, "| şekil:", f.n_sekil)
