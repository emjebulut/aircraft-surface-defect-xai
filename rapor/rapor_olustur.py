"""YMÜ425 Grup 8 proje raporu (.docx) üretici.
Öneri formuyla aynı sade siyah-beyaz akademik biçim. Tüm sayılar sonuclar/ altındaki dosyalardan okunur;
şekiller sonuclar/rapor_sekilleri/ altından alınır. Atıflar [@anahtar] biçiminde yazılır, IEEE sırasıyla numaralanır.
Önce:  py -3.10 kod/rapor_tablolari.py  ve  py -3.10 kod/rapor_sekilleri.py
Çalıştırma: py -3.10 rapor/rapor_olustur.py  ->  rapor/YMU425_Grup8_ProjeRaporu.docx
"""
import json
import re
from pathlib import Path

import docx
import numpy as np
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from scipy import stats

KOK = Path(__file__).resolve().parents[1]

# Öğrenci numaraları depoda tutulmaz: kök dizindeki ogrenci_no.json ({"emre": "...", "hasan": "..."}) varsa okunur.
_NO_DOSYA = KOK / "ogrenci_no.json"
OGRENCI_NO = json.loads(_NO_DOSYA.read_text(encoding="utf-8")) if _NO_DOSYA.exists() else {}
NO_E, NO_H = OGRENCI_NO.get("emre", ""), OGRENCI_NO.get("hasan", "")
def parantez(no):
    return f" ({no})" if no else ""
S = KOK / "sonuclar"
SEKIL = S / "rapor_sekilleri"
CIKTI = KOK / "rapor" / "YMU425_Grup8_ProjeRaporu.docx"


def yukle(p):
    return json.loads(p.read_text(encoding="utf-8"))


T = yukle(S / "rapor" / "tablolar.json")
OZ = yukle(S / "istatistik" / "ozet.json")["ozet"]
EDA = yukle(S / "eda" / "eda_rapor.json")
UC = yukle(S / "ucak" / "ozet.json")
XAI = yukle(S / "xai" / "xai_sonuclari.json")
SAG = yukle(S / "saglamlik" / "saglamlik.json")
ODAK = yukle(S / "odakli" / "test_resnet18_lam0.3.json")  # D8
ODAK_K = yukle(S / "odakli" / "kontrol.json")
EK = yukle(S / "ucak" / "ek_veri" / "ozet.json")  # D9
OD = yukle(S / "odakli" / "diger_ozet.json")  # D8'in diğer modellerle tekrarı
UMD = yukle(S / "ucak" / "modeller" / "ozet.json")  # D10
UMM = {(t["A"], t["B"]): t for t in UMD["mcnemar"]}
R50 = yukle(S / "resnet50" / "ozet.json")  # ek kontrol

YAZI = "Arial"
SIYAH, SIYAH_HEX = RGBColor(0, 0, 0), "000000"
ACIK_HEX = "E7E6E6"


def v(x, n=3):
    return f"{x:.{n}f}".replace(".", ",")


def yz(x, n=1):
    return "%" + f"{100 * x:.{n}f}".replace(".", ",")


# ------------------------------------------------------------------ türetilmiş sayılar (metinde kullanılanlar)
def ort(k, alan="test_macroF1"):
    return OZ[k][alan][0]


def std(k, alan="test_macroF1"):
    return OZ[k][alan][1]


def xai(model, yontem, katman, alan="isabet"):
    r = [x[alan] for x in XAI if x["model"] == model and x["yontem"] == yontem and x["katman"] == katman]
    return float(np.mean(r))


def xai_sinif(model, katman, sinif, alan):
    return float(np.mean([x["sinif"][sinif][alan] for x in XAI if x["model"] == model and x["yontem"] == "Grad-CAM"
                          and x["katman"] == katman]))


def sag(k, kosul):
    return float(np.mean(SAG[k][kosul]))


def odak(tur, *yol):
    """D8 ile aynı tohumlu D1 modelleri: beş tohumun ortalaması ve standart sapması."""
    r = []
    for x in ODAK:
        if x["tur"] == tur:
            for k in yol:
                x = x[k]
            r.append(x)
    return float(np.mean(r)), float(np.std(r, ddof=1))


def os_(tur, *yol, n=3):
    m, s = odak(tur, *yol)
    return f"{v(m, n)} ± {v(s, n)}"


def od(m, tur, k, n=3):
    a, b = OD[m][tur][k]
    return f"{v(a, n)} ± {v(b, n)}"


def u10(m, kosul):
    return UMD[f"{m}|{kosul}"]


def pd(p):
    return "p < 0,001" if p < 0.001 else f"p = {v(p)}"


SANS = float(np.mean([x["sans"] for x in XAI]))
UO = UC["ozet"]


def fark_ga(a, b):
    """Katlar arası eşli fark: ortalama ve t dağılımına göre %95 güven aralığı (n = 5 kat)."""
    d = np.array(UO[a]["kat_macroF1"]) - np.array(UO[b]["kat_macroF1"])
    m, s = d.mean(), d.std(ddof=1)
    h = stats.t.ppf(0.975, len(d) - 1) * s / np.sqrt(len(d))
    return m, m - h, m + h


UM = {(t["A"], t["B"]): t for t in UC["mcnemar"]}

# ------------------------------------------------------------------ kaynaklar (tamamı doğrulandı; hepsi 2020 ve sonrası, 2025–2026 taraması Aralık 2026)
KAYNAK = {
    "avdelidis": 'N. P. Avdelidis, A. Tsourdos, P. Lafiosca, R. Plaster, A. Plaster, and M. Droznika, "Defects recognition algorithm development from visual UAV inspections," Sensors, vol. 22, no. 13, Art. no. 4682, 2022, doi: 10.3390/s22134682.',
    "plastropoulos": 'A. Plastropoulos et al., "Aircraft skin machine learning-based defect detection and size estimation in visual inspections," Technologies, vol. 12, no. 9, Art. no. 158, 2024, doi: 10.3390/technologies12090158.',
    "brandoli": 'B. Brandoli et al., "Aircraft fuselage corrosion detection using artificial intelligence," Sensors, vol. 21, no. 12, Art. no. 4026, 2021, doi: 10.3390/s21124026.',
    "wen": 'X. Wen, J. Shan, Y. He, and K. Song, "Steel surface defect recognition: A survey," Coatings, vol. 13, no. 1, Art. no. 17, 2023, doi: 10.3390/coatings13010017.',
    "he_det": 'Y. He, K. Song, Q. Meng, and Y. Yan, "An end-to-end steel surface defect detection approach via fusing multiple hierarchical features," IEEE Transactions on Instrumentation and Measurement, vol. 69, no. 4, pp. 1493–1504, 2020, doi: 10.1109/TIM.2019.2915404.',
    "fu": 'G. Fu et al., "A multi-scale pooling convolutional neural network for accurate steel surface defects classification," Frontiers in Neurorobotics, vol. 17, Art. no. 1096083, 2023, doi: 10.3389/fnbot.2023.1096083.',
    "aboulhosn": 'Z. Aboulhosn, A. Musamih, K. Salah, R. Jayaraman, M. Omar, and Z. Aung, "Detection of manufacturing defects in steel using deep learning with explainable artificial intelligence," IEEE Access, vol. 12, pp. 99240–99257, 2024, doi: 10.1109/ACCESS.2024.3430113.',
    "mvtec": 'P. Bergmann, K. Batzner, M. Fauser, D. Sattlegger, and C. Steger, "The MVTec anomaly detection dataset: A comprehensive real-world dataset for unsupervised anomaly detection," International Journal of Computer Vision, vol. 129, no. 4, pp. 1038–1059, 2021, doi: 10.1007/s11263-020-01400-4.',
    "kirichenko": 'P. Kirichenko, P. Izmailov, and A. G. Wilson, "Last layer re-training is sufficient for robustness to spurious correlations," in Proc. Int. Conf. Learning Representations (ICLR), 2023.',
    "gradcam": 'R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual explanations from deep networks via gradient-based localization," International Journal of Computer Vision, vol. 128, no. 2, pp. 336–359, 2020, doi: 10.1007/s11263-019-01228-7.',
    "layercam": 'P.-T. Jiang, C.-B. Zhang, Q. Hou, M.-M. Cheng, and Y. Wei, "LayerCAM: Exploring hierarchical class activation maps for localization," IEEE Transactions on Image Processing, vol. 30, pp. 5875–5888, 2021, doi: 10.1109/TIP.2021.3089943.',
    "nauta": 'M. Nauta et al., "From anecdotal evidence to quantitative evaluation methods: A systematic review on evaluating explainable AI," ACM Computing Surveys, vol. 55, no. 13s, Art. no. 295, pp. 1–42, 2023, doi: 10.1145/3583558.',
    "quantus": 'A. Hedström et al., "Quantus: An explainable AI toolkit for responsible evaluation of neural network explanations and beyond," Journal of Machine Learning Research, vol. 24, no. 34, pp. 1–11, 2023.',
    "clevrxai": 'L. Arras, A. Osman, and W. Samek, "CLEVR-XAI: A benchmark dataset for the ground truth evaluation of neural network explanations," Information Fusion, vol. 81, pp. 14–40, 2022, doi: 10.1016/j.inffus.2021.11.008.',
    "zhuang": 'F. Zhuang et al., "A comprehensive survey on transfer learning," Proceedings of the IEEE, vol. 109, no. 1, pp. 43–76, 2021, doi: 10.1109/JPROC.2020.3004555.',
    "negtransfer": 'W. Zhang, L. Deng, L. Zhang, and D. Wu, "A survey on negative transfer," IEEE/CAA Journal of Automatica Sinica, vol. 10, no. 2, pp. 305–329, 2023, doi: 10.1109/JAS.2022.106004.',
    "roboflow": 'DDIISc, "aircraft_skin_defects," Roboflow Universe, veri seti (sürüm 21), CC BY 4.0, erişim: Aralık 2026. [Online]. Available: https://universe.roboflow.com/ddiisc/aircraft_skin_defects',
    "kapoor": 'S. Kapoor and A. Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science," Patterns, vol. 4, no. 9, Art. no. 100804, 2023, doi: 10.1016/j.patter.2023.100804.',
    "mumuni": 'A. Mumuni and F. Mumuni, "Data augmentation: A comprehensive survey of modern approaches," Array, vol. 16, Art. no. 100258, 2022.',
    "corruption": 'S. Wang, R. Veldhuis, C. Brune, and N. Strisciuglio, "A survey on the robustness of computer vision models against common corruptions," arXiv preprint arXiv:2305.06024, 2023.',
    "wightman": 'R. Wightman, H. Touvron, and H. Jégou, "ResNet strikes back: An improved training procedure in timm," in NeurIPS 2021 Workshop on ImageNet: Past, Present, and Future, 2021, arXiv:2110.00476.',
    "efficientnetv2": 'M. Tan and Q. V. Le, "EfficientNetV2: Smaller models and faster training," in Proc. 38th Int. Conf. Machine Learning (ICML), PMLR, vol. 139, 2021, pp. 10096–10106.',
    "rainio": 'O. Rainio, J. Teuho, and R. Klén, "Evaluation metrics and statistical tests for machine learning," Scientific Reports, vol. 14, Art. no. 6086, 2024, doi: 10.1038/s41598-024-56706-x.',
    "suvittawat": 'N. Suvittawat et al., "Advances in aircraft skin defect detection using computer vision: A survey and comparison of YOLOv9 and RT-DETR performance," Aerospace, vol. 12, no. 4, Art. no. 356, 2025, doi: 10.3390/aerospace12040356.',
    "ishak": 'F. Ishak, M. Awad, and F. Awwad, "Recent advances in deep learning for aircraft surface defect detection: A comprehensive survey," Engineering Research Express, vol. 8, no. 16, Art. no. 162201, 2026, doi: 10.1088/2631-8695/ae94ed.',
    "hqca": 'S. Jiang, H. Peng, D. Zhang, and Y. Zhu, "A simulation-based hybrid quantum-classical channel attention network for reliable aircraft skin defect recognition," Technologies, vol. 14, no. 6, Art. no. 361, 2026, doi: 10.3390/technologies14060361.',
    "wen2026": 'X. Wen, Z. Yu, Y. He, Z. Wang, X. Chen, and K. Song, "Deep learning-based steel surface defect detection: A survey," Coatings, vol. 16, no. 9, Art. no. 1040, 2026, doi: 10.3390/coatings16091040.',
    "gungor": 'M. A. Gungor, "Performance evaluation and misclassification distribution analysis of pre-trained lightweight CNN models for hot-rolled steel strip surface defect classification under degraded imaging conditions," Applied Sciences, vol. 15, no. 18, Art. no. 10176, 2025, doi: 10.3390/app151810176.',
    "sharma": 'N. Sharma et al., "Robustness-aware transfer learning for steel surface defect classification under visual perturbations," Engineering, Technology & Applied Science Research, vol. 16, no. 5, pp. 39061–39067, 2026, doi: 10.48084/etasr.20357.',
    "dudeja": 'T. Dudeja and P. Sharma, "Geometry-aware localization evaluation of grad-CAM for wafer map defect classification," Scientific Reports, vol. 16, Art. no. 23691, 2026, doi: 10.1038/s41598-026-52885-x.',
    "nurdiyanto": 'H. Nurdiyanto and N. A. S. Domingues, "Do saliency maps find the defect? A ground-truth evaluation of explainable AI for safety-critical magnetic tile inspection," Journal of Artificial Intelligence, Machine Learning and Neural Network, pp. 56–72, 2026, doi: 10.55529/jaimlnn.62.56.72.',
    "rao": 'S. Rao, M. Böhle, A. Parchami-Araghi, and B. Schiele, "Studying how to efficiently and effectively guide models with explanations," in Proc. IEEE/CVF Int. Conf. Computer Vision (ICCV), 2023, pp. 1922–1933.',
    "gao": 'Y. Gao, S. Gu, J. Jiang, S. R. Hong, D. Yu, and L. Zhao, "Going beyond XAI: A systematic survey for explanation-guided learning," ACM Computing Surveys, vol. 56, no. 7, pp. 1–39, 2024, doi: 10.1145/3644073.',
    "dembinsky": 'D. Dembinsky, A. Lucieri, and A. Dengel, "Right for the wrong reasons? Evaluating plausibility and behavioral change in explanation-guided learning," arXiv preprint arXiv:2611.14134, 2026.',
    "compton": 'R. Compton, L. Zhang, A. Puli, and R. Ranganath, "When more is less: Incorporating additional datasets can hurt performance by introducing spurious correlations," in Proc. 8th Machine Learning for Healthcare Conf., PMLR, vol. 219, 2023, pp. 110–127.',
    "shen": 'J. H. Shen, I. D. Raji, and I. Y. Chen, "The data addition dilemma," in Proc. 9th Machine Learning for Healthcare Conf., PMLR, vol. 252, 2024.',
    "roboflow_ek": 'dibya-dillip, "aircraft-skin-defects-new-dataset," Roboflow Universe, veri seti (sürüm 1), CC BY 4.0, erişim: Aralık 2026. [Online]. Available: https://universe.roboflow.com/dibya-dillip/aircraft-skin-defects-new-dataset',
}
SIRA = []


def atiflari_coz(metin):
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


# ------------------------------------------------------------------ biçim yardımcıları
def golge(hucre, renk):
    tcPr = hucre._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), renk)
    tcPr.append(shd)


def tablo_kenar(t, dis=6, ic=2):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for ad, boyut in [("top", dis), ("bottom", dis), ("insideH", ic), ("left", 0), ("right", 0), ("insideV", 0)]:
        e = OxmlElement(f"w:{ad}")
        e.set(qn("w:val"), "single" if boyut else "nil"); e.set(qn("w:sz"), str(boyut)); e.set(qn("w:color"), SIYAH_HEX)
        b.append(e)
    tblPr.append(b)


def hucre_bosluk(t, ust=35, alt=35, sol=70, sag=70):
    m = OxmlElement("w:tblCellMar")
    for ad, x in [("top", ust), ("bottom", alt), ("left", sol), ("right", sag)]:
        e = OxmlElement(f"w:{ad}"); e.set(qn("w:w"), str(x)); e.set(qn("w:type"), "dxa"); m.append(e)
    t._tbl.tblPr.append(m)


def satir_ozellik(satir, ad):
    trPr = satir._tr.get_or_add_trPr()
    e = OxmlElement(f"w:{ad}"); e.set(qn("w:val"), "true"); trPr.append(e)


def calistir(p, metin, punto=10, kalin=False, italik=False):
    metin = atiflari_coz(metin)
    for i, parca in enumerate(metin.split("**")):
        if not parca:
            continue
        for j, alt in enumerate(parca.split("__")):
            if not alt:
                continue
            r = p.add_run(alt)
            r.font.name = YAZI; r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), YAZI)
            r.font.size = Pt(punto); r.bold = kalin or i % 2 == 1; r.italic = italik or j % 2 == 1
            r.font.color.rgb = SIYAH
    return p


class Rapor:
    def __init__(self):
        self.d = docx.Document()
        st = self.d.styles["Normal"]
        st.font.name = YAZI; st.font.size = Pt(10)
        st.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), YAZI)
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.3); s.top_margin = Cm(2.2); s.bottom_margin = Cm(2.0)
        self.genislik = (s.page_width - s.left_margin - s.right_margin) / 360000
        self.n_tablo = self.n_sekil = 0
        self.no = [0, 0, 0]
        self._altbilgi()

    def _altbilgi(self):
        p = self.d.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(); r.font.size = Pt(9); r.font.name = YAZI
        for tip, metin in [("begin", None), (None, "PAGE"), ("end", None)]:
            if tip:
                f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), tip); r._element.append(f)
            else:
                t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = metin; r._element.append(t)

    def p(self, metin="", hiza=WD_ALIGN_PARAGRAPH.JUSTIFY, punto=10, once=0, sonra=5, girinti=False, **kw):
        par = self.d.add_paragraph()
        par.alignment = hiza
        pf = par.paragraph_format
        pf.space_before = Pt(once); pf.space_after = Pt(sonra); pf.line_spacing = 1.2
        if girinti:
            pf.first_line_indent = Cm(0.6)
        if metin:
            calistir(par, metin, punto=punto, **kw)
        return par

    def bolum(self, baslik, numarasiz=False):
        if not numarasiz:
            self.no = [self.no[0] + 1, 0, 0]
        par = self.p(once=14, sonra=6, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(par, (baslik if numarasiz else f"{self.no[0]}. {baslik}").upper(), punto=11.5, kalin=True)
        par.paragraph_format.keep_with_next = True

    def alt(self, baslik):
        self.no = [self.no[0], self.no[1] + 1, 0]
        par = self.p(once=8, sonra=4, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(par, f"{self.no[0]}.{self.no[1]}. {baslik}", punto=10.5, kalin=True)
        par.paragraph_format.keep_with_next = True

    def alt2(self, baslik):
        self.no[2] += 1
        par = self.p(once=6, sonra=3, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(par, f"{self.no[0]}.{self.no[1]}.{self.no[2]}. {baslik}", punto=10, kalin=True, italik=True)
        par.paragraph_format.keep_with_next = True

    def metin(self, m):
        return self.p(m, girinti=True)

    def madde(self, m, isaret="•"):
        par = self.p(sonra=3)
        par.paragraph_format.left_indent = Cm(0.9); par.paragraph_format.first_line_indent = Cm(-0.4)
        calistir(par, f"{isaret} "); calistir(par, m)
        return par

    def denklem(self, m, no):
        par = self.p(hiza=WD_ALIGN_PARAGRAPH.CENTER, once=3, sonra=5)
        calistir(par, m, italik=True)
        calistir(par, f"\t({no})")
        par.paragraph_format.tab_stops.add_tab_stop(Cm(self.genislik))
        return par

    def tablo(self, satirlar, oran, baslik, hiza=None, punto=8.5, kalin_ilk=False, vurgu=()):
        self.n_tablo += 1
        cap = self.p(once=8, sonra=3, hiza=WD_ALIGN_PARAGRAPH.LEFT)
        calistir(cap, f"Tablo {self.n_tablo}. ", punto=9, kalin=True); calistir(cap, baslik, punto=9)
        cap.paragraph_format.keep_with_next = True
        t = self.d.add_table(rows=len(satirlar), cols=len(satirlar[0]))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        tablo_kenar(t); hucre_bosluk(t)
        hiza = hiza or (["L"] + ["C"] * (len(satirlar[0]) - 1))
        top = sum(oran)
        for i, satir in enumerate(satirlar):
            satir_ozellik(t.rows[i], "cantSplit")
            for j, deger in enumerate(satir):
                c = t.cell(i, j)
                c.width = Cm(self.genislik * oran[j] / top)
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                par = c.paragraphs[0]
                par.alignment = {"L": WD_ALIGN_PARAGRAPH.LEFT, "C": WD_ALIGN_PARAGRAPH.CENTER}[hiza[j]]
                calistir(par, str(deger), punto=punto, kalin=(i == 0) or (kalin_ilk and j == 0) or (i in vurgu))
                if i == 0:
                    golge(c, ACIK_HEX)
        satir_ozellik(t.rows[0], "tblHeader")
        if len(satirlar) <= 14:
            for satir in t.rows[:-1]:
                for c in satir.cells:
                    for par in c.paragraphs:
                        par.paragraph_format.keep_with_next = True
        self.p(sonra=3)
        return self.n_tablo

    def sekil(self, ad, baslik, oran=1.0):
        self.n_sekil += 1
        par = self.p(hiza=WD_ALIGN_PARAGRAPH.CENTER, once=6, sonra=3)
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(SEKIL / ad if not Path(ad).is_absolute() else ad), width=Cm(self.genislik * oran))
        cap = self.p(hiza=WD_ALIGN_PARAGRAPH.JUSTIFY, sonra=10)
        calistir(cap, f"Şekil {self.n_sekil}. ", punto=9, kalin=True); calistir(cap, baslik, punto=9)
        return self.n_sekil

    def sayfa_sonu(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def kaynakca(self):
        for i, k in enumerate(SIRA, 1):
            par = self.p(sonra=3, hiza=WD_ALIGN_PARAGRAPH.LEFT, punto=9)
            par.paragraph_format.left_indent = Cm(0.8); par.paragraph_format.first_line_indent = Cm(-0.8)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(0.8))
            calistir(par, f"[{i}]\t", punto=9)
            r = par.add_run(KAYNAK[k]); r.font.name = YAZI; r.font.size = Pt(9)


def tab(ad, sutunlar=None, donustur=None):
    t = T[ad]
    satirlar = [t["basliklar"]] + t["satirlar"]
    if sutunlar is not None:
        satirlar = [[s[i] for i in sutunlar] for s in satirlar]
    if donustur:
        satirlar = [satirlar[0]] + [donustur(s) for s in satirlar[1:]]
    return satirlar


R = Rapor()
d = R.d

# ================================================================== KAPAK
for _ in range(3):
    R.p()
R.p("YMÜ425 UYGULAMALI SİNİR AĞLARI", hiza=WD_ALIGN_PARAGRAPH.CENTER, punto=11, kalin=True, sonra=2)
R.p("DÖNEM PROJESİ RAPORU", hiza=WD_ALIGN_PARAGRAPH.CENTER, punto=11, kalin=True, sonra=40)
R.p("Hava Aracı Yüzey Muayenesine Yönelik Metal Yüzey Kusurlarının Evrişimsel Sinir Ağlarıyla Sınıflandırılması "
    "ve Grad-CAM Açıklamalarının Kusur Konumlarıyla Nicel Doğrulanması", hiza=WD_ALIGN_PARAGRAPH.CENTER, punto=15,
    kalin=True, sonra=40)
bilgi = d.add_table(rows=5, cols=2)
bilgi.alignment = WD_TABLE_ALIGNMENT.CENTER
tablo_kenar(bilgi, 6, 2); hucre_bosluk(bilgi, 60, 60, 120, 120)
for i, (a, b) in enumerate([("Grup / Konu", "Grup 8 / Konu 8: Hava Aracı Yüzeylerinde Görüntü Tabanlı Kusur ve Hasar Tespiti"),
                            ("Öğrenciler", f"Mustafa Emre Bulut{parantez(NO_E)}\nMuhammed Hasan Kurt{parantez(NO_H)}"),
                            ("Öğretim Üyesi", "Fatih Özyurt"),
                            ("Dönem", "2026–2027 Güz"),
                            ("Kod deposu", "https://github.com/emjebulut/aircraft-surface-defect-xai")]):
    for j, (m, g) in enumerate([(a, 4.0), (b, 10.0)]):
        c = bilgi.cell(i, j); c.width = Cm(g)
        calistir(c.paragraphs[0], m, punto=10, kalin=j == 0)
R.sayfa_sonu()

# ================================================================== ÖZET
R.bolum("Özet", numarasiz=True)
OZET = (
    "Hava aracı gövdelerinin görsel muayenesi uzun süren ve denetçinin deneyimine bağlı bir süreçtir; görüntü tabanlı "
    "otomatik kusur tanıma bu süreci desteklemek için öne çıkmaktadır. Bu çalışmada metal yüzey kusurlarını sınıflandıran "
    "evrişimsel sinir ağları karşılaştırılmış ve modellerin kararlarını gerçekten kusur bölgesine dayandırıp dayandırmadığı "
    "nicel olarak sınanmıştır. Altı sınıflı NEU-DET veri setinde kopya görüntülerden arındırılmış sabit bir bölme üzerinde "
    "HOG+SVM ile sıfırdan eğitilen basit bir ağ, ResNet18 ve EfficientNet-B0 karşılaştırılmış, derin modeller beşer farklı tohumla eğitilmiştir. ImageNet ile "
    f"önceden eğitilmiş ResNet18 test kümesinde {v(ort('resnet18_imagenet'))} macro-F1 değerine ulaşmış ve HOG+SVM'yi "
    f"({v(OZ['hog_svm']['test_macroF1'][0])}) bütün tohumlarda anlamlı biçimde geçmiştir. Grad-CAM ısı haritaları, "
    "bu modellerin eğitiminde kullanılmayan kusur kutularıyla isabet oranı, kutu içi enerji ve IoU ölçütleri üzerinden "
    "karşılaştırılmıştır. Sınıflandırma başarısı ile açıklama kalitesinin aynı sıralamayı izlemediği görülmüştür: "
    f"EfficientNet-B0'ın isabet oranı {yz(xai('efficientnet_b0', 'Grad-CAM', 'conv_head'))} ile şans düzeyine "
    f"({yz(SANS)}) yakın kalmış, sıfırdan eğitilen ağ ise inclusion sınıfında çoğunlukla arka plana odaklanmıştır. "
    f"Kutuların eğitime ek kayıp terimi olarak verildiği ResNet18'de isabet oranı {yz(odak('D1', 'gradcam', 'isabet')[0])} "
    f"düzeyinden {yz(odak('D8', 'gradcam', 'isabet')[0])} düzeyine çıkmış, sınıflandırma başarısı korunmuştur; diğer iki ağda da isabet %80'i geçmiştir. "
    "Sağlamlık testinde hafif Gauss gürültüsü bile modellerin başarısını büyük ölçüde düşürmüş; eğitime gürültü ve "
    "bulanıklık artırması eklendiğinde temiz görüntülerdeki başarı korunurken gürültülü görüntülerde macro-F1 "
    f"{v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'))} düzeyinden {v(sag('efficientnet_b0_imagenet_guclu', 'gurultu|0.03'))} "
    "düzeyine yükselmiştir. Son olarak NEU-DET üzerinde öğrenilen temsillerin uçak gövdesi kusurlarına aktarımı, kaynak "
    "fotoğrafa göre gruplanmış beş katlı çapraz doğrulamayla incelenmiştir. Çelik kusurlarında ince ayar yapılmış "
    "modelden başlamak, doğrudan ImageNet ağırlıklarından başlamaya göre bir yarar sağlamamış, az veri koşulunda "
    "başarıyı anlamlı biçimde düşürmüştür. Başka kaynaktan 1115 fotoğraf eklemek de uçak verisinde derin modellerin hiçbirinde "
    "daha uzun eğitmekten anlamlı biçimde iyi sonuç vermemiştir. Çalışmanın kodu, sonuçları ve canlı demo uygulaması yeniden üretilebilir "
    "biçimde paylaşılmıştır."
)
R.p(OZET)
R.p("**Anahtar kelimeler:** Yüzey kusuru sınıflandırma, evrişimsel sinir ağları, açıklanabilir yapay zekâ, Grad-CAM, "
    "transfer öğrenme, sağlamlık", hiza=WD_ALIGN_PARAGRAPH.LEFT, once=3)

R.bolum("Abstract", numarasiz=True)
R.p("Visual inspection of aircraft skin is slow and depends on inspector experience. We compare convolutional neural "
    "networks for metal surface defect classification and test, quantitatively, whether their decisions rely on the "
    "defect region. On a leakage-free split of the six-class NEU-DET dataset, HOG+SVM was compared with a small CNN trained from "
    "scratch, ResNet18 and EfficientNet-B0, each trained with five seeds. ImageNet-pretrained ResNet18 reached a test macro-F1 "
    f"of {ort('resnet18_imagenet'):.3f} and significantly outperformed HOG+SVM ({OZ['hog_svm']['test_macroF1'][0]:.3f}) on "
    "every seed (McNemar). Grad-CAM maps were scored against bounding boxes that were not used to train these models. "
    "Classification accuracy and explanation quality did not rank the models in the same order: EfficientNet-B0 hit the "
    f"defect box in only {100 * xai('efficientnet_b0', 'Grad-CAM', 'conv_head'):.1f}% of test images, close to the "
    f"{100 * SANS:.1f}% chance level. Adding a box-guided loss term to ResNet18 raised its hit rate from "
    f"{100 * odak('D1', 'gradcam', 'isabet')[0]:.1f}% to {100 * odak('D8', 'gradcam', 'isabet')[0]:.1f}% without losing "
    "accuracy; the other two networks also exceeded 80%. Mild Gaussian noise collapsed all models; adding noise and blur augmentation restored "
    "robustness without hurting clean accuracy. Finally, intermediate fine-tuning on steel defects did not improve "
    "transfer to aircraft skin defects and significantly hurt performance in the low-data regime, compared with starting "
    "directly from ImageNet, and adding 1115 aircraft photographs from another source was not significantly better than simply training longer for any deep model.", italik=False)
R.p("**Keywords:** surface defect classification, CNN, explainable AI, Grad-CAM, transfer learning, robustness",
    hiza=WD_ALIGN_PARAGRAPH.LEFT, once=3)
R.sayfa_sonu()

# ================================================================== 1. GİRİŞ
R.bolum("Giriş")
R.metin("Hava araçlarının güvenli işletimi, gövde ve kanat yüzeylerinin düzenli olarak muayene edilmesine dayanır. Bakım "
        "hangarlarında bu muayene büyük ölçüde gözle yapılmakta; süreç zaman alıcı, maliyetli ve sonucu denetçinin deneyimine "
        "bağlıdır [@avdelidis]. İnsansız hava araçlarıyla görüntü toplanıp evrişimsel sinir ağlarıyla (CNN) kusur tanınması bu "
        "nedenle son yıllarda yoğun ilgi görmektedir [@avdelidis,plastropoulos,brandoli,suvittawat,ishak]. Ancak bu çalışmalarda kullanılan uçak "
        "verilerinin çoğu kamuya açık değildir ve az sayıda görüntüden oluşur. Kamuya açık ve kutu etiketli endüstriyel metal yüzey "
        "veri setleri ise bu alandaki yöntemlerin denetlenebilir biçimde geliştirilmesine imkân verir [@wen,wen2026,he_det].")
R.metin("Metal yüzey kusuru sınıflandırmasında CNN'lerle çok yüksek doğruluklar raporlanmaktadır [@fu,aboulhosn]. Fakat yüksek "
        "doğruluk, modelin kararını kusurun kendisine dayandırdığını göstermez. Derin ağlar arka plan dokusu veya genel parlaklık "
        "gibi görevle ilgisiz ipuçlarından da yararlanabilir; bu tür sahte ilişkiler yeni koşullara genellemeyi bozar "
        "[@kirichenko]. Grad-CAM [@gradcam] gibi açıklama yöntemleri bu soruyu yanıtlamak için yaygın olarak kullanılsa da kusur "
        "tespiti çalışmalarında ısı haritaları genellikle birkaç örnek üzerinden nitel olarak yorumlanmaktadır [@fu,aboulhosn,nauta]. "
        "Görsel olarak ikna edici bir haritanın modelin gerçek karar mekanizmasını yansıttığı ise garanti değildir [@quantus].")
R.metin("Bu çalışma üç soruya yanıt arar. **AS1:** ImageNet ile önceden eğitilmiş CNN'ler klasik bir yönteme ve sıfırdan eğitilen "
        "bir ağa göre ne kadar üstündür? **AS2:** Yüksek sınıflandırma başarısı, modelin kusur bölgesine bakarak karar verdiği "
        "anlamına gelir mi? **AS3:** Çelik yüzey kusurlarında öğrenilen temsiller az etiketli uçak gövdesi görüntülerine "
        "aktarılabilir mi? Bu sorulara karşılık gelen hipotezler öneri formunda belirlenmiş ve Bölüm 6'da tek tek "
        "değerlendirilmiştir.")
R.p("Çalışmanın katkıları şöyle özetlenebilir:", girinti=True, sonra=3)
R.madde("NEU-DET'te kümeler arasına dağılmış kopya görüntüler tespit edilip giderilmiş, tüm modeller aynı sızıntısız bölme "
        "üzerinde beşer tohumla eğitilip McNemar testiyle karşılaştırılmıştır (toplam "
        f"{T['sayilar']['n_kosu_neu']} eğitim koşusu).")
R.madde("Grad-CAM ve LayerCAM haritaları, bu modellerin eğitiminde kullanılmayan kusur kutularıyla üç ölçüt ve şans düzeyine göre nicel olarak "
        "değerlendirilmiş; hedef katman seçiminin etkisi ayrıca sınanmıştır.")
R.madde("Ölçülen açıklama zayıflığına karşı kusur kutuları eğitime ek kayıp terimi olarak verilmiş ve isabet oranı "
        f"{yz(odak('D1', 'gradcam', 'isabet')[0])} düzeyinden {yz(odak('D8', 'gradcam', 'isabet')[0])} düzeyine çıkarılmıştır.")
R.madde("Gürültü, bulanıklık ve parlaklık değişimine karşı sağlamlık ölçülmüş ve bulunan zayıflık hedefli veri artırmayla "
        "giderilmiştir.")
R.madde("Çelik kusurlarından uçak gövdesi kusurlarına aktarım, fotoğraf düzeyinde gruplanmış çapraz doğrulamayla "
        f"{T['sayilar']['n_kosu_ucak']} koşuda incelenmiş; başka kaynaktan fotoğraf eklemenin "
        "etkisi ayrıca ölçülmüştür.")
R.madde("Görüntü yüklendiğinde sınıf, olasılıklar ve ısı haritası gösteren bir web arayüzü geliştirilmiştir.")

# ================================================================== 2. İLGİLİ ÇALIŞMALAR
R.bolum("İlgili Çalışmalar")
R.metin("**Uçak yüzeyi muayenesi.** Avdelidis vd. [@avdelidis] bakım hangarında İHA ile topladıkları görüntülerde önceden "
        "eğitilmiş CNN'leri yeniden eğitmiş ve kusur tanımada %81,82 doğruluk elde etmiştir. Plastropoulos vd. "
        "[@plastropoulos] gövde görüntülerinde kusur tespitiyle birlikte boyut tahmini yapmış, Brandoli vd. [@brandoli] ise az "
        "veriyle korozyon tespitinde transfer öğrenmenin yararını göstermiştir. Suvittawat vd. [@suvittawat] alanı "
        "derledikten sonra kullanım dışı bir uçaktan İHA ile topladıkları görüntülerde YOLOv9 ve RT-DETR modellerini "
        "karşılaştırmış, ikisinde de 0,70–0,75 mAP50 elde etmiştir. Jiang vd. [@hqca] ResNet18 gövdesine eklenen bir kanal "
        "dikkat modülüyle altı sınıflı uçak yüzeyi verisinde %97,93 doğruluk bildirmiş, gürültü testi ve Grad-CAM "
        "görselleri de sunmuştur. Ishak vd. [@ishak] ise 2019–2026 çalışmalarını tarayarak veri kalitesi, farklı gövdelere "
        "genelleme, aydınlatmaya karşı sağlamlık ve yeniden üretilebilirliği alanın süregelen sorunları olarak sıralamıştır.")
R.metin("**Metal yüzey kusurları.** NEU veri seti [@he_det] bu alanın en çok kullanılan kamuya açık veri setidir ve üzerinde "
        "klasik öznitelik tabanlı yöntemlerden derin ağlara kadar geniş bir yöntem yelpazesi çalışılmıştır [@wen,wen2026]. Fu vd. "
        "[@fu] çok ölçekli havuzlamalı bir CNN ile yüksek doğruluk elde etmiş ve sınıf aktivasyon haritalarıyla kusur "
        "bölgelerini göstermiştir. Aboulhosn vd. [@aboulhosn] çelik kusurlarında CNN'leri açıklanabilir YZ yöntemleriyle "
        "birlikte kullanmıştır. Her iki çalışmada da açıklamalar örnek görüntüler üzerinden nitel olarak incelenmiştir.")
R.metin("**Açıklamaların değerlendirilmesi.** Nauta vd. [@nauta] XAI çalışmalarının önemli bir kısmının açıklamaları yalnızca "
        "örneklerle değerlendirdiğini göstermiştir. Yer gerçeği bulunan veri setlerinde açıklamaların nicel olarak "
        "doğrulanması önerilmekte [@clevrxai] ve isabet oranı (pointing game) gibi yerelleştirme ölçütleri Quantus gibi araç "
        "setlerinde tanımlanmaktadır [@quantus]. Endüstriyel kusurlarda bu tür nicel denetimler çok yenidir: Dudeja ve Sharma "
        "[@dudeja] yarı iletken plaka haritalarında Grad-CAM'in kusurla örtüşmesini 0,129 IoU olarak ölçmüş, Nurdiyanto ve "
        "Domingues [@nurdiyanto] manyetik karolarda en sıcak noktanın görüntülerin yaklaşık %60'ında kusura düştüğünü "
        "bulmuştur. İncelenen çalışmalar arasında, NEU-DET üzerinde kusur kutularıyla, birden çok mimari ve tohumla ve şans "
        "düzeyine göre yapılmış bir karşılaştırmaya rastlanmamıştır; bu çalışma bu boşluğu hedeflemektedir.")
R.metin("**Açıklamayla yönlendirilen eğitim.** Açıklamaları yalnızca ölçmek yerine eğitimde kısıt olarak kullanan yöntemler "
        "açıklama rehberli öğrenme adıyla derlenmiştir [@gao]. Rao vd. [@rao] pahalı piksel maskeleri yerine sınırlayıcı "
        "kutularla da modelin yönlendirilebildiğini göstermiştir. Dembinsky vd. [@dembinsky] ise haritanın düzelmesinin tek "
        "başına karar biçiminin değiştiğini kanıtlamadığını, davranışın ayrıca sınanması gerektiğini bildirmiştir.")
R.metin("**Transfer öğrenme ve sağlamlık.** ImageNet ile önceden eğitilmiş ağların küçük veri setlerine aktarılması yaygın bir "
        "uygulamadır [@zhuang]. Kaynak ve hedef alanlar yeterince benzer olmadığında aktarımın başarıyı düşürebildiği "
        "(negatif aktarım) da bilinmektedir [@negtransfer]. Görüntü sınıflandırıcıların gürültü ve bulanıklık gibi yaygın "
        "bozulmalara karşı kırılgan olduğu ve bunun veri artırmayla azaltılabileceği gösterilmiştir [@corruption,mumuni]. Çelik "
        "kusurlarında Gungor [@gungor] ve Sharma vd. [@sharma] önceden eğitilmiş ağları gürültü, bulanıklık ve aydınlatma "
        "değişimi altında karşılaştırmış; ikinci çalışma, yalnızca temiz test başarısının modelin uygunluğunu olduğundan iyi "
        "gösterebileceğini vurgulamıştır. Başka kaynaktan veri eklemenin her zaman yararlı olmadığı da bilinmektedir: Compton "
        "vd. [@compton] göğüs röntgeni deneylerinin %43'ünde ikinci bir hastanenin verisini eklemenin en kötü grup başarısını "
        "düşürdüğünü, Shen vd. [@shen] ise veri miktarının kazancı ile dağılım kaymasının zararı arasında bir ödünleşme "
        "olduğunu göstermiştir.")

# ================================================================== 3. VERİ
R.bolum("Veri Setleri ve Ön İşleme")
R.alt("NEU-DET")
R.metin("NEU-DET [@he_det], sıcak haddelenmiş çelik şerit yüzeylerinden alınmış 200×200 piksel boyutunda 1800 gri düzey "
        "görüntü içerir. Altı sınıfın her birinde 300 görüntü bulunur ve her görüntüdeki kusurlar sınırlayıcı kutularla "
        "işaretlenmiştir (Şekil 1). D1–D7 deneylerinde kutular eğitimde kullanılmamış, yalnızca açıklama haritalarını "
        "doğrulamak için ayrılmıştır; yalnızca D8 deneyinde eğitim görüntülerinin kutuları eğitime verilmiştir.")
R.sekil("sekil01_neu_ornekler.png", "NEU-DET sınıflarından örnek görüntüler. Turuncu çerçeveler kusur kutularını gösterir.")
R.metin("Veri incelemesinde üç önemli bulgu elde edilmiştir. Birincisi, MD5 özetiyle yapılan kontrolde patches_101 ve "
        "patches_105 görüntülerinin birebir aynı olduğu; ortalama özet (aHash) ve piksel farkıyla yapılan kontrolde ise "
        "inclusion_24 ve inclusion_39 görüntülerinin neredeyse aynı olduğu görülmüştür. Rastgele bir bölmede bu çiftler farklı "
        "kümelere düşerek modelin test görüntüsünü eğitimde görmesine yol açabilir [@kapoor]; bu nedenle her çift aynı kümeye "
        f"taşınmıştır. İkincisi, {', '.join(EDA['etiketsiz_goruntuler'])} görüntüsünün kutu dosyası bulunmadığından bu görüntü "
        "açıklama değerlendirmesinden çıkarılmıştır. Üçüncüsü, sınıfların ortalama parlaklıkları belirgin biçimde farklıdır "
        f"(scratches için {v(EDA['parlaklik_ort_std']['scratches'][0], 1)}, pitted_surface için "
        f"{v(EDA['parlaklik_ort_std']['pitted_surface'][0], 1)} gri düzey); bu durum modellerin kusur yerine genel parlaklıktan "
        "yararlanabileceğine işaret ettiği için AS2 kapsamında incelenmiştir. Kusur kutularının görüntüye oranı da sınıflar "
        f"arasında çok farklıdır: medyan değer inclusion için {yz(EDA['kutu_goreli_alan_medyan']['inclusion'])}, "
        f"pitted_surface için {yz(EDA['kutu_goreli_alan_medyan']['pitted_surface'])} düzeyindedir (Şekil 2b).")
R.metin("Veri, sabit tohumla (42) sınıf oranları korunarak %70 eğitim, %15 doğrulama ve %15 test olarak bölünmüştür (Tablo 1). "
        "Model ve hiperparametre seçimi yalnızca doğrulama kümesiyle yapılmış, test kümesi her koşunun sonunda bir kez "
        "kullanılmıştır.")
R.tablo(tab("veri_neu"), [4, 2, 2, 2, 2], "NEU-DET sınıf ve küme dağılımı (kopya çiftleri aynı kümeye taşındıktan sonra)",
        kalin_ilk=True, vurgu=(7,))
R.sekil(KOK / "sonuclar" / "sekiller" / "s2_dagilimlar.png", "(a) Sınıflara göre küme dağılımı; (b) kusur kutusunun "
        "görüntüye oranı. Kusur büyüklüğü sınıflar arasında büyük farklılık gösterir; bu nedenle açıklama ölçümlerinde şans "
        "düzeyi ayrıca hesaplanmıştır.")

R.alt("Uçak gövdesi kusurları")
R.metin("Aktarım deneyi için Roboflow Universe üzerinde paylaşılan aircraft_skin_defects veri seti [@roboflow] kullanılmıştır "
        "(CC BY 4.0). Veri seti üç farklı uçağın gövdesinden çekilmiş fotoğraflardaki beş kusur türünü içerir. Kusurların "
        "önceden kesilip gri düzeye çevrildiği ve veri artırması uygulanmamış sürüm (sürüm 21) seçilmiştir; böylece her örnek "
        f"tek bir kusuru içeren bir sınıflandırma örneğine karşılık gelir. Toplam {UC['veri']['n_kesit']} kusur kesiti "
        f"{UC['veri']['n_foto']} kaynak fotoğraftan gelmektedir. Kesitler çok küçüktür (medyan boyut "
        f"{int(UC['veri']['boyut_medyan'][0])}×{int(UC['veri']['boyut_medyan'][1])} piksel) ve sınıflar dengesizdir: crack "
        "sınıfı verinin yalnızca %5,1'ini oluşturur (Tablo 2, Şekil 3). Aynı fotoğraftan gelen kesitlerin hem eğitimde hem "
        "testte bulunması sızıntıya yol açacağından, dosya adından kaynak fotoğraf çıkarılmış ve bütün bölmeler fotoğraf "
        "düzeyinde yapılmıştır.")
R.tablo(tab("veri_ucak"), [5, 3, 3], "Uçak gövdesi kusur veri setinin sınıf dağılımı", kalin_ilk=True, vurgu=(6,))
R.sekil("sekil02_ucak_veri.png", "Uçak gövdesi kusur kesitlerinden örnekler (gösterim için 64×64 boyutuna büyütülmüştür; "
        "sağ alt köşede özgün boyut) ve sınıf dağılımı. Bazı kesitler yalnızca birkaç pikselden oluşmaktadır.")

# ================================================================== 4. YÖNTEM
R.bolum("Yöntem")
R.alt("Modeller")
R.metin("Dört model karşılaştırılmıştır. **HOG+SVM** klasik referans yöntemdir: gri görüntüden 9 yönlü, 16×16 hücreli ve 2×2 "
        "bloklu yönlü gradyan histogramı çıkarılır, öznitelikler eğitim kümesinden öğrenilen ölçeklerle standartlaştırılır ve "
        f"RBF çekirdekli destek vektör makinesiyle sınıflandırılır; C parametresi doğrulama kümesinde {{0,1; 1; 10; 100}} "
        f"değerleri arasından seçilmiştir (C = {T['sayilar']['hog_C']}). **SimpleCNN**, ön eğitimin katkısını ayırmak için "
        "tasarlanmış dört evrişim bloğundan (Conv–BN–ReLU–MaxPool; 32, 64, 128, 256 kanal), küresel ortalama havuzlamadan ve "
        "0,3 oranlı dropout ile tek tam bağlı katmandan oluşan, sıfırdan eğitilen küçük bir ağdır. **ResNet18** artık "
        "bağlantılarıyla yaygın bir referans mimaridir; **EfficientNet-B0** ise derinlik, genişlik ve çözünürlüğü birlikte "
        "ölçekleyerek az parametreyle yüksek başarı hedefler [@efficientnetv2]. Her iki model timm kütüphanesinden [@wightman] "
        "ImageNet ağırlıklarıyla yüklenmiş, çıkış katmanları altı sınıflı yeni katmanlarla değiştirilmiştir.")
R.alt("Eğitim ayarları")
R.metin("Görüntüler 224×224 boyutuna ölçeklenmiş ve sabit ImageNet ortalaması ile standart sapmasıyla normalize edilmiştir; "
        "bu değerler veriden öğrenilmediği için sızıntıya yol açmaz. Standart veri artırma [@mumuni] yalnızca eğitim "
        "kümesine uygulanmıştır: yatay ve dikey çevirme (kusurun yönü sınıfını değiştirmez) ile ±%20 parlaklık ve kontrast "
        "değişimi (aydınlatma farkları). Tüm derin modeller aynı ayarlarla eğitilmiştir (Tablo 3). Her epoch sonunda doğrulama "
        "macro-F1 değeri hesaplanmış ve en yüksek değerin elde edildiği epoch'un ağırlıkları test için seçilmiştir.")
R.tablo([["Ayar", "Değer"],
         ["Optimizasyon", "AdamW, weight decay 1e-4"],
         ["Öğrenme oranı", "3e-4 (önceden eğitilmiş, tüm katmanlar); 1e-3 (sıfırdan eğitim ve dondurulmuş gövde)"],
         ["Zamanlayıcı", "Kosinüs azalım (15 epoch)"],
         ["Batch boyutu / epoch", "32 / 15"],
         ["Kayıp fonksiyonu", "Çapraz entropi"],
         ["Model seçimi", "Doğrulama macro-F1 (test kümesine bakılmadan)"],
         ["Tohumlar", "0, 1, 2, 3, 4 (bölme tohumu 42 sabit)"],
         ["Belirlenimcilik", "cuDNN deterministic, sabit cuBLAS çalışma alanı; aynı tohumla iki koşu birebir aynı sonucu verir"],
         ["Donanım / yazılım", "NVIDIA RTX 4070 Laptop (8 GB); Python 3.10, PyTorch, timm, pytorch-grad-cam, scikit-learn"]],
        [3.5, 10], "Derin modellerin eğitim ayarları", hiza=["L", "L"], kalin_ilk=True)

R.alt("Deney tasarımı")
R.metin("D1–D7 deneyleri öneri formundaki plana göre yürütülmüştür (Tablo 4). Plandan üç noktada ayrılınmıştır: (i) "
        "yerelleştirme ölçütleri Quantus kütüphanesiyle çapraz doğrulanmamış, doğrudan uygulanmıştır; (ii) uçak veri setinin "
        "öneride 372 görüntü olarak belirtilen sürümü yerine 306 kaynak fotoğraf içeren v21 sürümü kullanılmıştır; (iii) ana "
        "deneylerde ResNet ailesinden ResNet18 kullanılmış, ResNet50 yalnızca ek kontrol olarak D1 ayarlarıyla eğitilmiştir. "
        "İsteğe bağlı olarak belirtilen MVTec AD deneyi yapılmamıştır. D8, D9 ve D10, ilk sonuçlar görüldükten "
        "sonra eklenen keşif amaçlı deneylerdir. D1–D4 sınıflandırma deneyleri ve D6'daki ek "
        "artırma deneyi beşer tohumla tekrarlanmış; böylece her yapılandırma için ortalama ve standart sapma raporlanabilmiştir. "
        "İki yapılandırmanın aynı test görüntülerindeki hataları her tohum için kesin (binom) McNemar testiyle "
        "karşılaştırılmıştır [@rainio]. Bu test, yalnızca birinin doğru sınıflandırdığı örnek sayılarını (b ve c) kullanır ve "
        "aynı test kümesinde iki sınıflandırıcıyı karşılaştırmak için uygundur.")
R.tablo([["Deney", "Bağımsız değişken", "Sabit tutulanlar", "Soru"],
         ["D1 Model karşılaştırması", "Mimari (HOG+SVM, SimpleCNN, ResNet18, EfficientNet-B0)", "Bölme, artırma, epoch, tohumlar", "AS1"],
         ["D2 Ön eğitimin etkisi", "Rastgele / ImageNet başlangıç", "ResNet18", "AS1"],
         ["D3 İnce ayar stratejisi", "Tüm katmanlar / dondurulmuş gövde", "Mimari, veri", "AS1"],
         ["D4 Veri artırma ablasyonu", "Artırma var / yok", "ResNet18, ImageNet", "AS1"],
         ["D5 Açıklama kalitesi", "Yöntem (Grad-CAM, LayerCAM) × model × hedef katman", "D1 modelleri (5 tohum)", "AS2"],
         ["D6 Sağlamlık", "Bozulma türü ve şiddeti; gürültü/bulanıklık artırması", "D1 modelleri", "AS2"],
         ["D7 Uçak verisine aktarım", "Başlangıç ağırlığı × eğitim verisi miktarı", "ResNet18, çapraz doğrulama katları", "AS3"],
         ["D8 Kutu rehberli eğitim", "Odak kaybı var / yok (λ doğrulamada seçildi)", "Mimari, bölme, tohumlar", "AS2"],
         ["D9 Ek uçak fotoğrafı", "Eğitime eklenen fotoğraf sayısı; eğitim süresi", "ResNet18, D7 doğrulama ve test katları", "AS3"],
         ["D10 Uçakta model karşılaştırması", "Mimari × (başlangıç / +1115 fotoğraf / uzun eğitim)", "D7 doğrulama ve test katları", "AS1, AS3"]],
        [3.6, 5.6, 4.2, 1.2], "Deney tasarımı", hiza=["L", "L", "L", "C"], kalin_ilk=True)

R.alt("Açıklamaların nicel değerlendirilmesi")
R.metin("Grad-CAM [@gradcam], hedef katmandaki öznitelik haritalarını (A^k), sınıf skorunun (y^c) bu haritalara göre "
        "gradyanlarının uzamsal ortalamasıyla ağırlıklandırır:")
R.denklem("α_k^c = (1/Z) Σ_i Σ_j ∂y^c / ∂A^k_ij ,     L^c = ReLU( Σ_k α_k^c A^k )", 1)
R.metin("LayerCAM [@layercam] ise kanal başına tek bir ağırlık yerine her konumdaki pozitif gradyanı kullanır "
        "(L^c = ReLU(Σ_k ReLU(∂y^c/∂A^k) ⊙ A^k)) ve daha ince ayrıntılı haritalar üretmesi beklenir. Varsayılan hedef katman "
        "ResNet18 için layer4, EfficientNet-B0 için conv_head, SimpleCNN için son evrişim katmanıdır. Katman seçiminin etkisini "
        "ölçmek için ResNet18'de layer3, EfficientNet-B0'da bn2 ve son blok (blocks[-1]) da denenmiştir. Her test görüntüsü "
        "için gerçek sınıfın haritası 200×200 boyutuna ölçeklenmiş ve kutulardan üretilen M maskesiyle karşılaştırılmıştır:")
R.madde("**İsabet oranı (pointing game):** haritanın en yüksek değerli pikselinin bir kusur kutusunun içinde kalma oranı.")
R.madde("**Kutu içi enerji:** E = Σ L·M / Σ L, yani harita değerlerinin kutu içinde kalan payı.")
R.madde("**Şans düzeyi:** kutuların görüntüdeki alan oranı. Düzgün dağılmış (bilgisiz) bir haritanın beklenen isabet oranı ve "
        f"enerjisi bu değere eşittir; test kümesinde ortalama {v(SANS, 3)} olarak hesaplanmıştır. Sınıf bazında enerji "
        "kazancı, enerjiden kutu alanı çıkarılarak hesaplanır; negatif değer, haritanın kusur yerine arka plana yoğunlaştığını "
        "gösterir.")
R.madde("**IoU:** eşiklenmiş haritanın kutu maskesiyle kesişim/birleşim oranı. Eşik {0,1; 0,2; …; 0,9} arasından doğrulama "
        "kümesinde seçilmiş, test kümesinde raporlanmıştır.")
R.metin("Bu ölçütler Quantus [@quantus] gibi araç setlerindeki yerelleştirme ölçütleriyle aynı tanımlara sahiptir; "
        "hesaplamanın şeffaf olması için doğrudan uygulanmıştır.")

R.alt("Kutu rehberli eğitim (D8)")
R.metin("D5'te ölçülen isabet oranını yükseltmek için ResNet18, kayıp fonksiyonuna bir odak terimi eklenerek yeniden "
        "eğitilmiştir [@rao,gao]:")
R.denklem("Kayıp = Çapraz entropi + λ · [ −log( Σ L·M / Σ L ) ]", 2)
R.metin("Burada L gerçek sınıfın layer4 Grad-CAM haritası, M ise eğitim görüntüsünün kutu maskesidir; harita kutunun dışına "
        "taştıkça ceza artar. λ değeri {0,3; 1; 3} arasından yalnızca doğrulama kümesinde seçilmiştir (λ = 0,3). Test "
        "görüntülerinin kutuları eğitimde kullanılmamıştır. Haritanın düzelmesi tek başına karar biçiminin değiştiğini "
        "göstermediğinden [@dembinsky], kusuru görüntünün yarısından azını kaplayan "
        f"{ODAK_K['n_kucuk']} test görüntüsünde kusur bölgesi ya da kusurun dışı düz griyle kapatılarak doğruluk ayrıca "
        "ölçülmüştür. Yöntem daha sonra EfficientNet-B0 ve SimpleCNN'e de uygulanmıştır; λ bu modeller için yeniden "
        "ayarlanmamış, ResNet18'de seçilen değer kullanılmıştır.")

R.alt("Sağlamlık testi")
R.metin("Muayene sırasında karşılaşılabilecek kamera koşulları, test görüntülerine üç bozulma uygulanarak taklit edilmiştir "
        "[@corruption]: Gauss gürültüsü (σ = 0,03; 0,06; 0,10, piksel değerleri [0, 1] aralığında), Gauss bulanıklığı "
        "(yarıçap 1, 2, 3 piksel) ve parlaklık değişimi (×0,6–×1,4). Her bozulma sabit bir tohumla bir kez üretilmiş, böylece "
        "bütün modeller aynı bozuk görüntülerle sınanmıştır. Bu testte bulunan zayıflığa karşı ResNet18 ve EfficientNet-B0, "
        "standart artırmaya ek olarak %50 olasılıkla Gauss bulanıklığı (σ ∈ [0,1; 3]) ve %50 olasılıkla Gauss gürültüsü "
        "(σ ∈ [0; 0,1]) uygulanarak yeniden eğitilmiştir (D6, beşer tohum).")

R.alt("Uçak verisine aktarım")
R.metin("Aktarım deneyinde ResNet18 üç farklı başlangıçla eğitilmiştir: rastgele ağırlıklar, ImageNet ağırlıkları ve "
        "ImageNet'ten başlayıp NEU-DET üzerinde ince ayar yapılmış ağırlıklar (ImageNet → NEU-DET; k. katta D1'deki k. tohum "
        "modeli). Değerlendirme, kaynak fotoğrafa göre gruplanmış ve sınıf oranlarını koruyan 5 katlı çapraz doğrulamayla "
        "yapılmıştır; her katın eğitim kısmından yine fotoğraf düzeyinde yaklaşık %15'lik bir doğrulama kümesi ayrılmış ve "
        "model seçimi bu kümeyle yapılmıştır. Kod, hiçbir katta bir fotoğrafın kesitlerinin hem eğitimde hem testte "
        "bulunmadığını doğrulamaktadır. Az veri koşulunu incelemek için eğitim fotoğraflarının %10'u, %25'i ve tamamı "
        "kullanılmış; ayrıca öğrenilen özniteliklerin kendisini sınamak için yalnızca sınıflandırıcının eğitildiği dondurulmuş "
        "gövde koşulları eklenmiştir. Sınıf dengesizliği nedeniyle kayıp fonksiyonunda sınıf frekanslarının tersiyle "
        "ağırlıklandırma kullanılmıştır. Küçük alt kümelerde güncelleme sayısı en az 300 olacak şekilde epoch sayısı "
        "artırılmıştır. Her kesit her koşulda tam olarak bir kez test edildiği için koşullar, birleştirilmiş katlar dışı "
        "tahminler üzerinde McNemar testiyle karşılaştırılmıştır.")
R.metin("D9'da başka bir kaynaktan alınan 1115 uçak fotoğrafı [@roboflow_ek] kullanılmıştır. Kusur kutuları kesilip gri düzeye "
        "çevrilmiş, ilk veri setindekine benzer uyarlamalı kontrast eşitleme uygulanmış ve elde edilen 1662 kesit yalnızca "
        "eğitime eklenmiştir; doğrulama ve test katları D7 ile aynıdır. İki veri setinde ortak fotoğraf bulunmadığı dosya "
        "adı ve algısal özetle (dHash) kontrol edilmiştir. Veri arttıkça güncelleme sayısı da arttığından, ek veri içermeyen "
        "ama 1115 fotoğraflı koşulla yaklaşık eşit sayıda güncelleme yapan (26 epoch) bir kontrol koşulu eklenmiştir.")
R.metin("D10'da aynı üç koşul (başlangıç, +1115 fotoğraf, uzun eğitim) HOG+SVM, SimpleCNN ve EfficientNet-B0 ile de "
        "çalıştırılmış, ResNet18 koşuları ikinci bir tohumla tekrarlanmıştır. Epoch kavramı bulunmayan HOG+SVM'de uzun eğitim "
        "koşulu yoktur. Bütün modeller aynı katları ve aynı test kesitlerini kullanır.")

# ================================================================== 5. SONUÇLAR
R.bolum("Deneysel Sonuçlar")
R.alt("Sınıflandırma başarısı (D1–D4)")
r18, eff, cnn = "resnet18_imagenet", "efficientnet_b0_imagenet", "simplecnn_scratch"
R.metin(f"Tablo 5 ve Şekil 4, tüm yapılandırmaların beş tohum üzerindeki test sonuçlarını göstermektedir. ImageNet ile önceden "
        f"eğitilmiş ResNet18 en yüksek ortalamaya ({v(ort(r18))} ± {v(std(r18))}) ulaşmış, EfficientNet-B0 "
        f"({v(ort(eff))} ± {v(std(eff))}) onu yakından izlemiştir. Sıfırdan eğitilen SimpleCNN {v(ort(cnn))} ± {v(std(cnn))} "
        f"değerinde kalmış ve tohumlar arasında en yüksek değişkenliği göstermiştir. HOG+SVM'nin macro-F1 değeri "
        f"{v(OZ['hog_svm']['test_macroF1'][0])} olmuştur. NEU-DET üzerinde önceden eğitilmiş modellerin test kümesinde "
        "neredeyse hatasız çalışması, literatürde de belirtildiği gibi bu veri setinin doyuma yakın olduğunu göstermektedir "
        "[@wen]; bu nedenle modeller arasındaki farkların istatistiksel olarak sınanması önem taşır.")
R.tablo(tab("ana_sonuclar", [0, 1, 2, 3, 4, 5, 6, 7]), [1.0, 5.2, 2.3, 2.3, 2.4, 2.3, 1.5, 1.7],
        "Test kümesi sonuçları (n = 270; beş tohum ortalaması ± standart sapma). Çıkarım süresi batch boyutu 32 ile ölçülmüş "
        "görüntü başına süredir.", hiza=["C", "L"] + ["C"] * 6, punto=7.5)
R.sekil("sekil03_model_karsilastirma.png", "Bütün yapılandırmaların test macro-F1 değerleri. Noktalar tek tohumları, siyah "
        "çizgiler beş tohumun ortalamasını gösterir. Renkler modeli belirtir (gri: HOG+SVM, yeşil: SimpleCNN, mavi: ResNet18, "
        "turuncu: EfficientNet-B0).")
m = {(t[1], t[2]): t for t in T["mcnemar"]["satirlar"]}
R.metin("McNemar testinin özeti Tablo 6'da verilmiştir. Her iki önceden eğitilmiş model de HOG+SVM'yi beş tohumun beşinde "
        "anlamlı biçimde geçmiştir (p < 0,05). Önceden eğitilmiş modellerle SimpleCNN arasındaki fark tutarlı olarak onların "
        "lehine olsa da her tohumda anlamlılık düzeyine ulaşmamıştır; bunun nedeni test kümesinde bu modellerin birbirinden "
        "farklı sınıflandırdığı örnek sayısının çok az olmasıdır. ResNet18 ile EfficientNet-B0 arasında hiçbir tohumda anlamlı "
        "fark bulunmamıştır.")
R.tablo(tab("mcnemar"), [1.0, 4.4, 4.4, 1.7, 1.7, 1.6, 2.2],
        "Kesin McNemar testi özeti (her tohum için ayrı test). \"Yalnız A doğru\": A'nın doğru, B'nin yanlış sınıflandırdığı "
        "test görüntüsü sayısı.", hiza=["C", "L", "L", "C", "C", "C", "C"], punto=7.5)
R.metin(f"Ablasyon deneyleri ön eğitimin belirleyici olduğunu göstermektedir. Aynı mimari rastgele ağırlıklarla "
        f"başlatıldığında (D2) macro-F1 {v(ort('resnet18_scratch'))} düzeyine düşmüş ve fark beş tohumun beşinde anlamlı "
        f"çıkmıştır. Gövdenin dondurulup yalnızca sınıflandırıcının eğitilmesi (D3) ResNet18'de {v(ort('resnet18_imagenet_dondur'))}, "
        f"EfficientNet-B0'da {v(ort('efficientnet_b0_imagenet_dondur'))} başarı vermiştir; yani ImageNet öznitelikleri tek başına "
        "yeterli değildir ve tüm katmanların ince ayarı gerekir. Standart veri artırmanın kaldırılması (D4) ise temiz test "
        f"kümesinde ölçülebilir bir fark yaratmamıştır ({v(ort('resnet18_imagenet_artirmasiz'))}; 0/5 tohumda anlamlı). Bu "
        "olumsuz sonuç bir tavan etkisi olarak yorumlanmıştır: model artırma olmadan da test kümesinde hemen hemen hatasızdır.")
_r = R50["ozet"]
R.metin(f"Daha büyük bir modelin fark yaratıp yaratmadığını görmek için ResNet50 aynı ayarlarla ve beş tohumla ek kontrol olarak "
        f"eğitilmiştir. Macro-F1 {v(_r['f1'][0])} ± {v(_r['f1'][1])} ile ResNet18'le aynı düzeyde kalmış, McNemar testi beş tohumun "
        f"{'hiçbirinde' if not any(k['p'] < 0.05 for k in R50['kosular']) else 'bazılarında'} anlamlı fark göstermemiştir. Grad-CAM isabet oranı "
        f"({yz(_r['isabet'][0])}) da ResNet18'inkine yakındır ve σ = 0,03 gürültüde başarı {v(_r['f1_gurultu'][0])} düzeyine düşmüştür. "
        "Model büyütmek bu veri setinde ne doğruluğu ne de açıklama kalitesini belirgin biçimde değiştirmiştir.")
R.metin("Eğitim eğrileri (Şekil 5), önceden eğitilmiş modellerin ilk birkaç epoch içinde doğrulama kümesinde doyuma ulaştığını, "
        "SimpleCNN'in ise 15 epoch boyunca öğrenmeyi sürdürdüğünü göstermektedir. Doğrulama kaybı eğitim kaybının altında "
        "seyretmekte ve aşırı öğrenme belirtisi görülmemektedir; bunun bir nedeni eğitimde artırma ve dropout kullanılmasıdır.")
R.sekil("sekil04_egitim_egrileri.png", "D1 modellerinin eğitim ve doğrulama kaybı (üst) ile doğrulama macro-F1 değeri (alt). "
        "Çizgiler beş tohumun ortalamasını, gölgeli alanlar en küçük ve en büyük değerleri gösterir.")
R.metin("Karmaşıklık matrisleri (Şekil 6) ve sınıf bazlı ölçütler (Tablo 7), hataların belirli sınıf çiftlerinde "
        "yoğunlaştığını göstermektedir. HOG+SVM'de patches sınıfının duyarlılığı %77,8'de kalmış ve bu sınıf crazing ile "
        "scratches sınıflarıyla karışmıştır. SimpleCNN'in hatalarının büyük kısmı inclusion ile pitted_surface arasındadır. "
        "ResNet18'de beş tohumun toplamında yalnızca birkaç hata oluşmuştur.")
R.sekil("sekil05_karmasiklik.png", "Test kümesi karmaşıklık matrisleri (satır yüzdesi). Derin modeller için beş tohumun "
        "tahminleri birleştirilmiştir. Köşegen doğru sınıflandırmaları gösterir.", oran=0.92)
R.tablo(tab("sinif_bazli"), [3, 3.5, 2.5, 2.5, 2.5], "Sınıf bazlı kesinlik, duyarlılık ve F1 (derin modellerde beş tohum "
        "ortalaması)", hiza=["L", "L", "C", "C", "C"], punto=8)

R.alt("Açıklamaların nicel değerlendirmesi (D5)")
R.metin("Tablo 8 ve Şekil 7a, açıklama haritalarının kusur kutularıyla örtüşmesini özetlemektedir. Bütün modellerde Grad-CAM "
        f"isabet oranı şans düzeyinin ({yz(SANS)}) üzerindedir; ancak modeller arasındaki sıralama sınıflandırma "
        f"başarısından farklıdır. En yüksek isabet oranı SimpleCNN'de ({yz(xai('simplecnn', 'Grad-CAM', 'son_conv'))}) ve "
        f"ResNet18'de ({yz(xai('resnet18', 'Grad-CAM', 'layer4'))}) görülürken, test kümesinde %99'un üzerinde macro-F1 "
        f"elde eden EfficientNet-B0'ın isabet oranı {yz(xai('efficientnet_b0', 'Grad-CAM', 'conv_head'))} ile şans düzeyine "
        "yakın kalmıştır. Başka bir deyişle, sınıflandırma başarısı modelin kusur bölgesine baktığını garanti etmemektedir.")
R.tablo(tab("xai", [0, 1, 2, 3, 4, 6, 7]), [2.6, 1.8, 1.8, 2.3, 2.3, 2.3, 2.6],
        f"Açıklama haritalarının kusur kutularıyla örtüşmesi (test kümesi, beş tohum ortalaması ± std; şans düzeyi "
        f"{v(SANS)}). IoU eşiği her tohum için doğrulama kümesinde seçilmiştir.", hiza=["L", "L", "L", "C", "C", "C", "C"],
        punto=7.5)
R.sekil("sekil06_xai_ozet.png", "(a) Model ve açıklama yöntemine göre isabet oranı; (b) hedef katmanın etkisi (Grad-CAM). "
        "Noktalar tohumları, kesikli çizgi şans düzeyini gösterir.")
R.metin("Öneri formunda, EfficientNet-B0'daki düşük isabet oranının mimariden mi yoksa hedef katman seçiminden mi "
        "kaynaklandığı sorusu açık bırakılmıştı. Şekil 7b bu soruyu yanıtlamaktadır: denenen hiçbir katmanda EfficientNet-B0 "
        f"isabet oranı {yz(max(xai('efficientnet_b0', 'Grad-CAM', k) for k in ['conv_head', 'bn2', 'blocks[-1]']))} "
        "değerini aşmamıştır; dolayısıyla düşük değer katman seçimine bağlı değildir. ResNet18'de ise daha erken bir katmana "
        f"(layer3) geçmek isabet oranını {yz(xai('resnet18', 'Grad-CAM', 'layer4'))} değerinden "
        f"{yz(xai('resnet18', 'Grad-CAM', 'layer3'))} değerine düşürmüştür; bu da Grad-CAM'in son evrişim katmanında "
        "kullanılması gerektiğini doğrular. Dikkat çekici bir gözlem, EfficientNet-B0'da conv_head ve blocks[-1] katmanlarının "
        "birebir aynı sonucu vermesidir. Bunun nedeni matematikseldir: conv_head sapma terimi olmayan 1×1 bir evrişimdir, yani "
        "doğrusal bir dönüşümdür (A = W·B). Grad-CAM'in ağırlıkları gradyanların uzamsal ortalaması olduğundan, "
        "Σ_k ᾱ_k A_k = Σ_j (Σ_k W_kj ᾱ_k) B_j eşitliği gereği iki katmanda üretilen harita aynıdır. LayerCAM, "
        "EfficientNet-B0'da isabet oranını daha da düşürmüş, diğer iki modelde Grad-CAM'e benzer sonuç vermiştir.")
R.metin("Sınıf bazında bakıldığında (Şekil 8) daha önemli bir sorun ortaya çıkmaktadır. SimpleCNN, inclusion sınıfında "
        f"yalnızca {yz(xai_sinif('simplecnn', 'son_conv', 'inclusion', 'isabet'))} isabet oranına sahiptir ve kutu içi "
        f"enerjisi şans düzeyinin altındadır ({v(xai_sinif('simplecnn', 'son_conv', 'inclusion', 'enerji_kazanci'), 2)}). Bu "
        "sınıfta model, kusur yerine çevresindeki dokuya bakarak karar vermektedir; aynı sınıfta ResNet18'in isabet oranı "
        f"{yz(xai_sinif('resnet18', 'layer4', 'inclusion', 'isabet'))} düzeyindedir. Şekil 9'daki örneklerde de SimpleCNN'in "
        "inclusion görüntüsünde kusurun dışındaki geniş bir alanı vurguladığı görülmektedir. Inclusion kutuları görüntünün "
        f"yalnızca {yz(EDA['kutu_goreli_alan_medyan']['inclusion'])} kadarını kapladığından, küçük kusurlarda dokudan "
        "yararlanan bir kısayolun doğruluğu fazla düşürmeden öğrenilebildiği düşünülmektedir.")
R.sekil("sekil07_xai_sinif.png", "Sınıf bazında açıklama kalitesi (Grad-CAM, varsayılan katman, beş tohum ortalaması). (a) "
        "İsabet oranı; (b) kutu içi enerjinin şans düzeyini aşan kısmı. Kırmızı hücre, ısı enerjisinin şans düzeyinin "
        "altında kaldığını, yani modelin arka plana odaklandığını gösterir.")
R.sekil("sekil08_gradcam_ornekler.png", "Her sınıftan bir test görüntüsü için Grad-CAM ısı haritaları (tohum 0 modelleri, "
        "gerçek sınıfa göre). Kesikli beyaz çerçeveler kusur kutularıdır.")

R.alt("Sağlamlık (D6)")
R.metin("Tablo 9 ve Şekil 10, bozulmuş test görüntülerindeki başarıyı göstermektedir. Parlaklık değişimine karşı derin "
        "modeller oldukça sağlamdır; HOG+SVM ise ×1,4 parlaklıkta "
        f"{v(sag('hog_svm', 'parlaklik|1.4'))} değerine düşmüştür. Buna karşın gürültü ve bulanıklık bütün modeller için "
        f"yıkıcıdır: σ = 0,03 gibi gözle zor fark edilen bir gürültüde EfficientNet-B0'ın macro-F1 değeri "
        f"{v(sag('efficientnet_b0_imagenet', 'gurultu|0.03'))} düzeyine, yani rastgele tahmin düzeyine inmiştir. Yanlış "
        "tahminler bütün modellerde aynı sınıfta toplanmamaktadır: beş tohumun toplamında EfficientNet-B0'ın tahminleri "
        "dağınıktır (σ = 0,03'te en çok scratches, %34), SimpleCNN σ = 0,03'te rolled-in_scale (%48), ResNet18 ise "
        "σ = 0,10'da pitted_surface (%59) sınıfına kaymaktadır. Ayrıca EfficientNet-B0 σ = 0,03'te yanlış tahminlerinde "
        "ortalama %94 güven bildirmektedir; yani softmax güveni bu durumda uyarı vermemektedir.")
R.metin("Bu zayıflığa karşı gürültü ve bulanıklık artırmasıyla yeniden eğitilen modeller (D6) bütün gürültü düzeylerinde ve "
        "hafif-orta bulanıklıkta 0,95'in üzerinde macro-F1 korumuştur (Şekil 10'da kesikli çizgiler). Temiz test kümesindeki "
        f"başarı düşmemiştir (ResNet18 {v(ort('resnet18_imagenet_guclu'))}, EfficientNet-B0 "
        f"{v(ort('efficientnet_b0_imagenet_guclu'))}; McNemar 0/5 tohumda anlamlı fark). Bununla birlikte iki sınırlılık "
        "vardır: test edilen bozulmalar eğitimde kullanılanlarla aynı türdendir, ve eğitim aralığının dışına çıkan en güçlü "
        f"bulanıklıkta (r = 3) başarı yine {v(sag('efficientnet_b0_imagenet_guclu', 'bulaniklik|3'))}–"
        f"{v(sag('resnet18_imagenet_guclu', 'bulaniklik|3'))} düzeyine düşmektedir.")
R.tablo(tab("saglamlik"), [3.2, 1.9, 1.9, 1.9, 2.2, 2.2, 2.4],
        "Bozulmuş test kümesinde macro-F1 (derin modellerde beş tohum ortalaması). (D6): gürültü ve bulanıklık artırmasıyla "
        "eğitilmiş modeller.", punto=7.5, kalin_ilk=True)
R.sekil("sekil09_saglamlik.png", "Bozulma şiddetine göre test macro-F1. Düz çizgiler standart artırmayla, kesikli çizgiler "
        "ek gürültü/bulanıklık artırmasıyla eğitilmiş modelleri gösterir.")

R.alt("Uçak verisine aktarım (D7)")
g10, g25, g100 = (fark_ga(f"neu_p{p}", f"imagenet_p{p}") for p in ("010", "025", "100"))
R.metin("Tablo 10 ve Şekil 11 aktarım deneyinin sonuçlarını göstermektedir. Uçak kesitlerinde başarı NEU-DET'e göre çok "
        f"daha düşüktür: tüm eğitim verisiyle en iyi sonuç ImageNet başlangıcıyla {v(UO['imagenet_p100']['macroF1_ort'])} ± "
        f"{v(UO['imagenet_p100']['macroF1_std'])} macro-F1 olmuştur. ImageNet ağırlıkları, her veri miktarında rastgele "
        "başlangıçtan anlamlı biçimde daha iyidir (beş katın beşinde, McNemar p < 0,001). Buna karşın çelik kusurlarında ince "
        "ayar yapılmış modelden başlamak beklenen yararı sağlamamıştır. Katlar arası eşli farkın (NEU − ImageNet) ortalaması "
        f"ve %95 güven aralığı %10 veride {v(g10[0])} [{v(g10[1])}; {v(g10[2])}], %25 veride {v(g25[0])} [{v(g25[1])}; "
        f"{v(g25[2])}] ve tam veride {v(g100[0])} [{v(g100[1])}; {v(g100[2])}] olarak bulunmuştur. Birleştirilmiş tahminler "
        f"üzerindeki McNemar testine göre fark %10 (p = {T['ucak_mcnemar']['satirlar'][0][4]}) ve %25 veride "
        f"(p = {T['ucak_mcnemar']['satirlar'][1][4]}) ImageNet lehine anlamlı, tam veride ise anlamsızdır "
        f"(p = {T['ucak_mcnemar']['satirlar'][2][4]}). Dondurulmuş gövde koşulunda da NEU-DET öznitelikleri ImageNet "
        f"özniteliklerinden daha düşük başarı vermiştir ({v(UO['neu_dondur_p100']['macroF1_ort'])} ve "
        f"{v(UO['imagenet_dondur_p100']['macroF1_ort'])}).")
R.tablo(tab("ucak", [0, 1, 2, 3, 4, 6, 7, 8, 9, 10]), [3.9, 1.1, 1.4, 1.3, 2.4, 1.2, 1.2, 1.5, 1.6, 1.3],
        "Uçak gövdesi kusurlarında aktarım sonuçları (ResNet18, fotoğrafa göre gruplanmış 5 katlı çapraz doğrulama; "
        "macro-F1 ortalama ± std ve sınıf F1 ortalamaları).", hiza=["L"] + ["C"] * 9, punto=7)
R.sekil("sekil10_ucak_aktarim.png", "(a) Eğitim verisi miktarına göre test macro-F1 (5 kat ortalaması ± std; yatay eksen "
        "logaritmik). Elmaslar dondurulmuş gövde koşullarını gösterir. (b) Tam veride sınıf bazlı F1.")
R.metin("Sınıf bazında en zor sınıf crack'tir (F1 ≈ 0,35–0,38). Bu sınıf verinin yalnızca %5'ini oluşturur ve karmaşıklık "
        "matrisine göre (Şekil 12) çoğunlukla paint-peel-off ile karışmaktadır; ince bir çatlak ile boya kalkmasının kenarı "
        "birkaç piksellik bir kesitte birbirine benzemektedir. missing-head (eksik perçin başı) ise belirgin dairesel yapısı "
        "nedeniyle en kolay tanınan sınıftır.")
R.sekil("sekil11_ucak_karmasiklik.png", "Tam veriyle eğitilmiş modellerin uçak verisindeki karmaşıklık matrisleri (beş katın "
        "katlar dışı tahminleri birleştirilmiştir; satır yüzdesi).", oran=0.95)

R.alt("Hata analizi")
R.metin("NEU-DET'te her test görüntüsünün kaç koşuda yanlış sınıflandırıldığı sayılmış ve en zor görüntüler incelenmiştir "
        "(Şekil 13). Derin modellerin hatalarının büyük kısmı iki sınıf çiftinde toplanmaktadır (Tablo 11): inclusion ↔ "
        "pitted_surface ve scratches ↔ inclusion. Zor örneklerin ortak özelliği, kusurun görüntünün çok küçük bir bölümünü "
        "kaplaması ya da düşük kontrastlı olmasıdır. Örneğin inclusion örneklerinde dağınık koyu lekeler pitted_surface "
        "sınıfının oyuklarına, tek ve ince bir inclusion çizgisi ise scratches sınıfına benzemektedir. Bu karışıklıkların, "
        "açıklama analizinde SimpleCNN'in inclusion sınıfında arka plana baktığı bulgusuyla örtüşmesi dikkat çekicidir.")
R.tablo(tab("karisiklik_ciftleri"), [6, 5], "D1 derin modellerinde en sık karışan sınıf çiftleri (3 model × 5 tohum = 15 "
        "koşunun toplamı)", hiza=["L", "C"])
R.sekil("sekil12_zor_ornekler.png", "En çok koşuda yanlış sınıflandırılan NEU-DET test görüntüleri. Başlıkta gerçek sınıf ve "
        "en sık verilen yanlış tahmin, altta yanlış sınıflandırıldığı koşu sayısı yer alır.", oran=0.9)

R.alt("Kutu rehberli eğitim (D8)")
R.metin(f"Tablo 12, kutu rehberli eğitimin sonuçlarını göstermektedir. ResNet18'in Grad-CAM isabet oranı "
        f"{yz(odak('D1', 'gradcam', 'isabet')[0])} düzeyinden {yz(odak('D8', 'gradcam', 'isabet')[0])} düzeyine çıkmış, "
        "sınıflandırma başarısı düşmemiştir. Eğitimde kullanılmayan LayerCAM ile ölçüldüğünde de benzer bir artış görülmesi, "
        "kazancın tek bir açıklama yöntemine özgü olmadığını düşündürmektedir. Her sınıfta kutuların en sık bulunduğu noktayı "
        f"gösteren sabit bir harita yalnızca {yz(ODAK_K['sabit_harita_isabet'])} isabet almaktadır; dolayısıyla sonuç tek başına kutu "
        "konumlarının ezberlenmesiyle açıklanamaz.")
R.tablo([["Ölçüt (test)", "D1 ResNet18", "D8 kutu rehberli"],
         ["Macro-F1", os_("D1", "f1"), os_("D8", "f1")],
         ["Grad-CAM isabet oranı", os_("D1", "gradcam", "isabet"), os_("D8", "gradcam", "isabet")],
         ["Grad-CAM kutu içi enerji", os_("D1", "gradcam", "enerji"), os_("D8", "gradcam", "enerji")],
         ["LayerCAM isabet oranı", os_("D1", "layercam", "isabet"), os_("D8", "layercam", "isabet")],
         ["Doğruluk, yalnız kusur görünürken", *(f"{v(ODAK_K[k]['yalniz_kusur'][0])} ± {v(ODAK_K[k]['yalniz_kusur'][1])}" for k in ("D1", "D8"))],
         ["Doğruluk, kusur kapatılınca", *(f"{v(ODAK_K[k]['kusur_gizli'][0])} ± {v(ODAK_K[k]['kusur_gizli'][1])}" for k in ("D1", "D8"))],
         ["Macro-F1, σ = 0,03 gürültü", os_("D1", "f1_gurultu"), os_("D8", "f1_gurultu")]],
        [6, 4, 4], f"Kutu rehberli eğitimin etkisi (beş tohum ortalaması ± std; kapatma testi {ODAK_K['n_kucuk']} görüntüde)")
R.metin(f"Kapatma testi davranışın da kısmen değiştiğini göstermektedir: kusur kapatıldığında doğruluk "
        f"{yz(ODAK_K['D1']['kusur_gizli'][0])} yerine {yz(ODAK_K['D8']['kusur_gizli'][0])}, yalnız kusur göründüğünde "
        f"{yz(ODAK_K['D1']['yalniz_kusur'][0])} yerine {yz(ODAK_K['D8']['yalniz_kusur'][0])} olmuştur. Yani model kusura daha "
        "çok, çevreye daha az dayanmaktadır; ancak kusur kapatıldığında bile tahminlerin yarısından fazlası doğru kaldığından "
        "çevre dokusunun etkisi tamamen ortadan kalkmamıştır. Gürültüye karşı sağlamlıkta belirgin bir değişim yoktur; bunun "
        "için D6'daki artırma gerekmektedir.")
_mc = lambda m: sum(t["p"] < 0.05 for t in OD[m]["mcnemar"])
R.metin(f"Aynı yöntem diğer iki modelde de isabet oranını %80'in üzerine çıkarmıştır (Tablo 13): EfficientNet-B0'da "
        f"{yz(OD['efficientnet_b0']['D1']['isabet'][0])} düzeyinden {yz(OD['efficientnet_b0']['D8']['isabet'][0])}, SimpleCNN'de "
        f"{yz(OD['simplecnn']['D1']['isabet'][0])} düzeyinden {yz(OD['simplecnn']['D8']['isabet'][0])} düzeyine. SimpleCNN'in "
        f"inclusion sınıfındaki isabeti {yz(OD['simplecnn']['D1']['sinif_isabet']['inclusion'])} düzeyinden "
        f"{yz(OD['simplecnn']['D8']['sinif_isabet']['inclusion'])} düzeyine yükselmiştir. EfficientNet-B0'da sınıflandırma başarısı "
        f"düşmemiş, SimpleCNN'de ise küçük bir düşüş görülmüştür ({v(OD['simplecnn']['D1']['f1'][0])} ve "
        f"{v(OD['simplecnn']['D8']['f1'][0])}; McNemar testi beş tohumun {_mc('simplecnn')} tanesinde anlamlı).")
R.tablo([["Model", "Eğitim", "Macro-F1", "Grad-CAM isabet", "LayerCAM isabet", "Doğruluk, yalnız kusur", "Doğruluk, kusur kapalı"]] +
        [[ad if t == "D1" else "", "standart" if t == "D1" else "kutu rehberli"] +
         [od(m, t, k) for k in ("f1", "isabet", "layercam", "yalniz_kusur", "kusur_gizli")]
         for m, ad in (("resnet18", "ResNet18"), ("efficientnet_b0", "EfficientNet-B0"), ("simplecnn", "SimpleCNN")) for t in ("D1", "D8")],
        [2.5, 2.1, 2.3, 2.3, 2.3, 2.3, 2.3], "Kutu rehberli eğitimin üç modeldeki etkisi (beş tohum ortalaması ± std)", punto=7.5, kalin_ilk=True)
R.metin("Bununla birlikte kapatma testindeki değişim yalnızca ResNet18'de görülmüştür. Kusur kapatıldığında doğruluk "
        f"EfficientNet-B0'da {yz(OD['efficientnet_b0']['D1']['kusur_gizli'][0])} ve {yz(OD['efficientnet_b0']['D8']['kusur_gizli'][0])}, "
        f"SimpleCNN'de {yz(OD['simplecnn']['D1']['kusur_gizli'][0])} ve {yz(OD['simplecnn']['D8']['kusur_gizli'][0])} olarak "
        "neredeyse aynı kalmıştır. Dolayısıyla bu iki modelde haritanın düzeldiği gösterilmiş, kararın kusura daha çok "
        "dayandığı ise gösterilememiştir. EfficientNet-B0'ın kapatılmış görüntülerdeki doğruluğu iki durumda da çok düşük "
        "olduğundan, düz gri bölgelerin yapay etkisi bu model için testi ayrıca belirsizleştirmektedir. Bu sonuç, haritanın "
        "düzelmesinin tek başına yeterli kanıt sayılmaması gerektiği görüşüyle uyumludur [@dembinsky].")
R.sekil("sekil13_odakli.png", "Kutu rehberli eğitimden önce (D1) ve sonra (D8) ResNet18 Grad-CAM haritaları. Yıldız haritanın "
        "en sıcak noktasıdır: yeşil kutunun içinde, kırmızı dışında.")

R.alt("Ek uçak fotoğraflarının etkisi (D9)")
R.metin(f"Eğitim fotoğraflarını artırmak uçak verisinde beklenen kazancı sağlamamıştır (Tablo 14). 1115 fotoğraf eklendiğinde "
        f"macro-F1 pratikte değişmemiş ({v(EK['taban']['macroF1_ort'])} ve {v(EK['ek1115']['macroF1_ort'])}), crack sınıfının duyarlılığı "
        f"{yz(EK['taban']['duyarlilik']['crack'])} düzeyinden {yz(EK['ek1115']['duyarlilik']['crack'])} düzeyine inmiştir. 200 "
        "fotoğrafla görülen küçük artış, fotoğraf sayısı büyüdükçe kaybolmaktadır. Buna karşılık ek veri kullanmadan daha uzun "
        f"eğitmek {v(EK['uzun']['macroF1_ort'])} vermiş ve başlangıç sonucunu beş katın beşinde geçmiştir. Yaklaşık eşit "
        "güncelleme sayısında ek verili koşul beş katın dördünde bu kontrolün gerisinde kalmıştır.")
R.tablo([["Koşul", "Eğitim fotoğrafı (ort.)", "Epoch", "Macro-F1", "crack duyarlılığı", "Başlangıcı geçtiği kat"]] +
        [[ad, f"{EK[k]['n_foto']:.0f}", ep, f"{v(EK[k]['macroF1_ort'])} ± {v(EK[k]['macroF1_std'])}",
          v(EK[k]["duyarlilik"]["crack"], 2), "–" if k == "taban" else f"{EK[k + '_vs_taban']['kazanan_kat']}/5"]
         for ad, k, ep in [("Başlangıç (D7, ImageNet)", "taban", 15), ("+200 fotoğraf", "ek200", 15),
                           ("+400 fotoğraf", "ek400", 15), ("+1115 fotoğraf", "ek1115", 15),
                           ("Ek veri yok, uzun eğitim", "uzun", 26)]],
        [4.6, 2.6, 1.4, 3, 2.4, 2.6], "Ek uçak fotoğraflarının ve eğitim süresinin etkisi (ResNet18, D7 ile aynı beş kat)", punto=8)
R.metin("Bu bulgu, farklı kaynaktan veri eklemenin dağılım kayması nedeniyle yarar sağlamayabileceğini bildiren çalışmalarla "
        "uyumludur [@compton,shen]. Yeni kesitlerin farklı ölçekte olması (medyan 118×106 piksel; "
        "ilk veri setinde 41×33) ve başka kişilerce etiketlenmesi olası nedenlerdir, ancak "
        "bu nedenler ayrıca sınanmamıştır. Uzun eğitim yalnız ImageNet başlangıcı için denenmiştir; Tablo 10'daki "
        "başlangıçların adil karşılaştırılabilmesi için ana sonuç olarak 15 epoch'luk değerler korunmuştur.")

R.alt("Uçak verisinde model karşılaştırması (D10)")
_t = lambda m, a, b: UMM[f"{m}|{a}", f"{m}|{b}"]
R.metin(f"Tablo 15, dört modelin uçak verisindeki sonuçlarını göstermektedir. Başlangıç koşulunda ResNet18 "
        f"({v(u10('resnet18', 'taban')['macroF1_ort'])}) ile EfficientNet-B0 ({v(u10('efficientnet_b0', 'taban')['macroF1_ort'])}) "
        f"arasında anlamlı fark yoktur ({pd(UMM['resnet18|taban', 'efficientnet_b0|taban']['p'])}); ikisi de HOG+SVM'nin "
        f"({v(u10('hog', 'taban')['macroF1_ort'])}) ve SimpleCNN'in ({v(u10('simplecnn', 'taban')['macroF1_ort'])}) belirgin "
        "biçimde önündedir. NEU-DET'te HOG+SVM'yi geçen SimpleCNN'in burada ortalamada onun gerisinde kalması, az ve değişken veride "
        "ön eğitimsiz bir ağın avantajını yitirdiğini düşündürmektedir.")
R.tablo([["Model", "Başlangıç (15 epoch)", "+1115 fotoğraf (15 epoch)", "Ek veri yok (26 epoch)", "crack duyarlılığı (üç koşul)"]] +
        [[ad] + [f"{v(u10(m, k)['macroF1_ort'])} ± {v(u10(m, k)['macroF1_std'])}" if f"{m}|{k}" in UMD else "–" for k in ("taban", "ek1115", "uzun")] +
         [" / ".join(v(u10(m, k)["duyarlilik"]["crack"], 2) if f"{m}|{k}" in UMD else "–" for k in ("taban", "ek1115", "uzun"))]
         for m, ad in (("hog", "HOG+SVM"), ("simplecnn", "SimpleCNN"), ("resnet18", "ResNet18"), ("resnet18_t2", "ResNet18 (2. tohum)"),
                       ("efficientnet_b0", "EfficientNet-B0"))],
        [3.6, 3, 3.3, 3, 3.6], "Dört modelin uçak verisindeki test macro-F1 değerleri (D7 ile aynı beş kat, ortalama ± std)", punto=8, kalin_ilk=True)
R.metin(f"1115 fotoğrafın eklenmesi yalnızca EfficientNet-B0'da küçük bir artış sağlamıştır "
        f"({v(u10('efficientnet_b0', 'taban')['macroF1_ort'])} ve {v(u10('efficientnet_b0', 'ek1115')['macroF1_ort'])}, "
        f"{pd(_t('efficientnet_b0', 'ek1115', 'taban')['p'])}). Ancak ek veri olmadan uzun eğitim de aynı düzeye ulaşmıştır "
        f"({v(u10('efficientnet_b0', 'uzun')['macroF1_ort'])}, {pd(_t('efficientnet_b0', 'ek1115', 'uzun')['p'])}); artış bu nedenle yeni "
        "fotoğraflara bağlanamaz. HOG+SVM'de ek veri doğruluğu düşürmüş, SimpleCNN'de ve ResNet18'in iki tohumunda anlamlı bir "
        "değişim yaratmamıştır. Üç derin modelin tümünde crack duyarlılığı ek veriyle azalmıştır. Buna karşılık uzun eğitimin "
        f"ResNet18'deki kazancı ikinci tohumda da görülmüştür ({v(u10('resnet18_t2', 'taban')['macroF1_ort'])} ve "
        f"{v(u10('resnet18_t2', 'uzun')['macroF1_ort'])}, {_t('resnet18_t2', 'uzun', 'taban')['A_kazanan_kat']}/5 kat). McNemar testleri "
        "birleştirilmiş tahminlerin doğruluğunu karşılaştırır ve çoklu karşılaştırma için düzeltilmemiştir.")

R.alt("Demo uygulaması")
R.metin("Sonuçların uygulamada gösterilebilmesi için Gradio ile bir web arayüzü geliştirilmiştir (demo/app.py). Kullanıcı bir "
        "yüzey görüntüsü yükler, modeli (ResNet18, EfficientNet-B0, SimpleCNN veya gürültü artırmalı EfficientNet-B0) ve "
        "açıklama yöntemini (Grad-CAM veya LayerCAM) seçer; arayüz sınıf olasılıklarını, ısı haritası bindirilmiş görüntüyü ve "
        "çıkarım süresini gösterir. Arayüzdeki gürültü kaydırıcısı, sağlamlık testindeki Gauss gürültüsünü aynı "
        "biçimde uygular; böylece standart modelin hafif gürültüde yanlış sınıfa geçmesi ve gürültü artırmalı modelin doğru "
        "kalması canlı olarak gösterilebilir. Her model için doğrulama macro-F1 değeri en yüksek tohum yüklenir; seçim test "
        "kümesine bakılmadan yapılır. Arayüzde tek görüntü için ölçülen çıkarım süresi GPU'da yaklaşık 20–30 ms'dir; bu, "
        "öneri formundaki 1 saniyelik hedefin çok altındadır.")

# ================================================================== 6. TARTIŞMA
R.bolum("Tartışma")
R.alt("Hipotezlerin değerlendirilmesi")
R.tablo([["Hipotez", "Sonuç", "Kanıt"],
         ["H1: Önceden eğitilmiş modeller iki referans yöntemi de anlamlı biçimde geçer", "Kısmen desteklendi",
          "HOG+SVM'ye karşı 5/5 tohumda anlamlı; SimpleCNN'e karşı fark her tohumda aynı yönde, ancak 2–3/5 tohumda anlamlı "
          "(Tablo 6)"],
         ["H2: Kutu içi enerji şans düzeyinin üzerindedir; doğruluk ile açıklama kalitesi aynı sıralamayı izlemez",
          "Desteklendi (bir istisnayla)", "Ortalama enerji tüm modellerde şansın üzerinde; EfficientNet-B0 en doğru modellerden "
          "biri olmasına rağmen en düşük isabet oranına sahip; SimpleCNN-inclusion'da enerji şansın altında (Şekil 8)"],
         ["H3: NEU-DET ara ön eğitimi uçak verisinde ImageNet başlangıcından daha iyidir", "Reddedildi",
          "Az veride ImageNet anlamlı biçimde daha iyi; tam veride fark anlamsız (Tablo 10)"]],
        [6.0, 2.8, 7.0], "Araştırma hipotezlerinin değerlendirilmesi", hiza=["L", "C", "L"], kalin_ilk=False, punto=8)
R.alt("Başarı ölçütlerinin değerlendirilmesi")
R.tablo([["Hedef", "Öneri formundaki ölçüt", "Gerçekleşen", "Durum"],
         ["H-1 Sızıntısız veri", "Kümeler arası kopya = 0", "2 kopya çifti aynı kümeye taşındı; uçak verisinde fotoğraf düzeyinde "
          "bölme ve otomatik kontrol", "Sağlandı"],
         ["H-2 Model karşılaştırması", "Macro-F1 ≥ 0,95 ve referansları anlamlı geçme",
          f"{v(ort(r18))}; HOG+SVM'ye karşı 5/5, SimpleCNN'e karşı 3/5 tohum", "Büyük ölçüde sağlandı"],
         ["H-3 Açıklama doğrulaması", "İsabet oranı ≥ %80; enerji > şans (tüm sınıflar)",
          f"D1 modellerinde en yüksek isabet {yz(xai('simplecnn', 'Grad-CAM', 'son_conv'))}, bir model-sınıf çiftinde enerji "
          f"şansın altında; kutu rehberli eğitimle (D8) üç modelde de ≥ {yz(min(OD[m]['D8']['isabet'][0] for m in ('resnet18', 'efficientnet_b0', 'simplecnn')))}",
          "Standart eğitimle sağlanamadı; isabet hedefi D8 ile aşıldı"],
         ["H-4 Uçak verisine aktarım", "Farkın %95 güven aralığıyla raporlanması",
          f"Tam veride fark {v(g100[0])} [{v(g100[1])}; {v(g100[2])}]", "Sağlandı (hipotez reddedildi)"],
         ["H-5 Çalışır sistem", "Görüntü başına çıkarım < 1 s", "Gradio arayüzü; ≈ 20–30 ms", "Sağlandı"],
         ["H-6 Yeniden üretilebilirlik", "Deneylerin komutla yeniden çalıştırılması",
          "Betikler, sabit tohumlar, belirlenimci eğitim; Ek A", "Sağlandı"]],
        [3.2, 4.0, 6.2, 2.4], "Öneri formundaki başarı ölçütlerinin karşılanma durumu", hiza=["L", "L", "L", "C"],
        kalin_ilk=True, punto=8)
R.metin("H-3'teki %80'lik isabet hedefine standart eğitimle ulaşılamaması bu çalışmanın en önemli bulgularından birini yansıtmaktadır. Öneri "
        "aşamasında hedef, modellerin kusura baktığı varsayımıyla belirlenmişti. Sonuçlar ise yüksek doğruluğun bu varsayımı "
        "doğrulamadığını göstermiştir. Bu durum, kusur tespiti çalışmalarında açıklama haritalarının yalnızca seçilmiş "
        "örneklerle sunulmasının yanıltıcı olabileceğini göstermektedir [@nauta]. Uygulamada bir muayene sisteminin yalnızca "
        "doğruluğa göre seçilmesi, kararlarını arka plan dokusuna dayandıran bir modelin seçilmesine yol açabilir. D8, "
        "kutu etiketi varsa bu sorunun eğitim sırasında azaltılabildiğini, kararın kusura daha çok dayandığının ise yalnızca ResNet18'de "
        "gösterilebildiğini ortaya koymuştur. Bununla birlikte D8'de "
        "isabet oranı doğrudan eğitilen hedefe yakın bir ölçüttür ve deney D5 sonuçları görüldükten sonra tasarlanmıştır; bu "
        "nedenle D8'in başarısı, modellerin kendiliğinden kusura baktığı anlamına gelmez.")
R.alt("Bulguların yorumu")
R.metin("**Neden EfficientNet-B0'ın haritaları kusuru daha az gösteriyor?** Katman deneyi, sorunun tek bir katman seçiminden "
        "kaynaklanmadığını göstermiştir. Olası bir açıklama, derinlemesine ayrılabilir evrişimler ile sıkıştırma-uyarım blokları "
        "nedeniyle EfficientNet-B0'da sınıf bilgisinin kanallar arasında dağılmasıdır; bu açıklama ayrıca sınanmamıştır. Harita "
        "çözünürlüğü tek başına neden olamaz, çünkü ResNet18'in son katmanı da 7×7 boyutundadır. Ayrıca NEU-DET'te pek çok sınıf (örneğin crazing ve rolled-in_scale) "
        "görüntünün tamamına yayılan dokulardır; bu sınıflarda modelin kutunun dışındaki aynı dokuya bakması yanlış değildir. "
        "Bu nedenle isabet oranı tek başına değil, şans düzeyi ve sınıf bazında birlikte yorumlanmıştır.")
R.metin("**Neden NEU-DET ara ön eğitimi uçak verisine yardımcı olmadı?** İki alan arasında önemli farklar vardır: NEU-DET "
        "görüntüleri 200×200 piksellik, kusurun genellikle geniş bir doku olarak göründüğü çelik şerit yüzeyleridir; uçak "
        f"kesitleri ise medyan {int(UC['veri']['boyut_medyan'][0])}×{int(UC['veri']['boyut_medyan'][1])} piksellik, "
        "uçak gövdesi fotoğraflarından kesilmiş küçük nesnelerdir. Altı sınıflı ve neredeyse hatasız öğrenilmiş bir görevde ince "
        "ayar yapılan ağ, ImageNet'in genel özniteliklerini bu dar göreve özelleştirmiştir. Dondurulmuş gövde sonuçları da bunu "
        "desteklemektedir: NEU-DET öznitelikleri uçak kesitlerini ImageNet özniteliklerinden daha kötü temsil etmektedir. Bu, "
        "literatürde negatif aktarım olarak bilinen duruma uymaktadır [@negtransfer]; kaynak alanın hedefe \"yakın\" görünmesi "
        "(her ikisi de metal yüzey kusuru) aktarımın yararlı olacağını garanti etmez.")
R.metin("**Sağlamlık ve veri artırma.** D4'te standart artırmanın etkisiz görünmesi ve D6'da hedefli artırmanın çok büyük etki "
        "yaratması birlikte değerlendirildiğinde, artırmanın değerinin temiz bir test kümesiyle ölçülemeyeceği görülmektedir. "
        "Gerçek bir muayene sisteminde kamera gürültüsü ve odak hataları kaçınılmazdır; bu nedenle beklenen bozulmalara göre "
        "artırma seçilmesi ve modellerin bozulmuş verilerle de sınanması gerekmektedir [@corruption].")
R.alt("Sınırlılıklar")
R.madde("NEU-DET test kümesi küçüktür (270 görüntü) ve en iyi modeller doyuma ulaşmıştır; bu yüzden üst düzey modeller "
        "arasındaki küçük farklar istatistiksel olarak ayırt edilememektedir.")
R.madde("Açıklama değerlendirmesinde kutular kusurun yaklaşık konumunu verir; dokusal ve yaygın kusurlarda kutunun dışındaki "
        "bölgeler de kusur içerebilir. Ölçütler bu nedenle kusurun gerçek sınırına göre değil, etiketçinin çizdiği kutuya göre "
        "hesaplanmıştır.")
R.madde("Sağlamlık testindeki bozulmalar yapay olarak üretilmiştir ve D6 modelleri aynı tür bozulmalarla eğitilmiştir; "
        "gerçek kamera koşullarında farklı bozulmalar (hareket bulanıklığı, yansıma, sıkıştırma) da görülebilir.")
R.madde("Uçak veri seti küçüktür, üç uçaktan alınmıştır ve sınıflar dengesizdir. Kesitler önceden kırpıldığından kusurun "
        "çevresindeki bağlam kaybolmuştur. Bu nedenle mutlak başarı değerleri gerçek bir muayene sisteminin başarısını "
        "temsil etmez; sonuçlar başlangıç ağırlıklarının göreli karşılaştırması olarak yorumlanmalıdır.")
R.madde("Çalışmada yalnızca sınıflandırma yapılmıştır. Gerçek muayenede kusurların konumlarının da bulunması gerekir; bu, "
        "nesne tespiti modelleriyle ele alınabilir.")
R.madde("D8, D9 ve D10 ilk sonuçlar görüldükten sonra tasarlanmıştır; D9 ile D10'da ResNet18 dışındaki modeller her katta tek "
        "tohumla eğitilmiştir. Bu deneylerin sonuçları ana deneylerden daha temkinli yorumlanmalıdır.")
R.madde("Uçak verisinde McNemar testi kesitleri bağımsız kabul eder. Aynı fotoğraftan gelen kesitler benzer olduğundan p "
        "değerleri olduğundan küçük çıkabilir; bu nedenle kat bazındaki sonuçlar da birlikte verilmiştir.")

# ================================================================== 7. SONUÇ
R.bolum("Sonuç ve Gelecek Çalışmalar")
R.metin("Bu çalışmada metal yüzey kusurlarının sınıflandırılması için klasik ve derin öğrenme yöntemleri sızıntısız bir "
        "deney düzeninde, çok tohumlu ve istatistiksel olarak sınanmış biçimde karşılaştırılmıştır. ImageNet ile önceden "
        "eğitilmiş ağlar NEU-DET'te neredeyse hatasız sınıflandırma yapmış ve klasik yöntemi açık farkla geçmiştir. Ancak "
        "kusur kutularıyla yapılan nicel değerlendirme, yüksek doğruluğun modelin kusura baktığı anlamına gelmediğini "
        "göstermiştir: en doğru modellerden birinin açıklamaları şans düzeyine yakın kalmış, sıfırdan eğitilen ağ ise bir "
        "sınıfta arka plana dayanmıştır. Kusur kutularını eğitime katmak üç ağın da isabet oranını %80'in üzerine çıkarmış, "
        f"ResNet18'de bu oran başarı kaybı olmadan {yz(odak('D8', 'gradcam', 'isabet')[0])} olmuştur; ancak kararın kusura daha çok dayandığı "
        "yalnızca ResNet18'de gösterilebilmiştir. Modellerin yaygın kamera bozulmalarına karşı kırılgan olduğu, bu kırılganlığın hedefli "
        "artırmayla temiz başarı kaybı olmadan giderilebildiği gösterilmiştir. Son olarak çelik kusurlarında öğrenilen "
        "temsillerin uçak gövdesi kusurlarına doğrudan aktarılamadığı; az veri koşulunda genel ImageNet ağırlıklarının daha iyi "
        "bir başlangıç olduğu, başka kaynaktan fotoğraf eklemenin ise derin modellerde daha uzun eğitmekten anlamlı biçimde iyi sonuç vermediği bulunmuştur.")
R.metin("Gelecek çalışmalarda (i) kutu rehberli eğitimin gürültü artırmasıyla birlikte ve kararın kusura dayanmasını "
        "doğrudan hedefleyecek biçimde denenmesi, (ii) uçak verisinde kesit yerine tam fotoğraflar üzerinde nesne tespiti modellerinin "
        "eğitilmesi, (iii) MVTec AD [@mvtec] gibi veri setlerinde yalnızca kusursuz örneklerle eğitilen anomali tespiti "
        "yöntemlerinin denenmesi ve (iv) gerçek muayene koşullarında toplanmış bozulmalarla sağlamlığın sınanması "
        "planlanmaktadır.")

# ================================================================== KAYNAKLAR
R.bolum("Kaynaklar", numarasiz=True)
R.kaynakca()

# ================================================================== EKLER
R.sayfa_sonu()
R.bolum("Ek A. Kod Deposu ve Yeniden Üretim", numarasiz=True)
R.p("Bütün deneyler aşağıdaki sırayla, proje kök dizininde çalıştırılan komutlarla yeniden üretilebilir. Veri setleri "
    "lisans nedeniyle depoya eklenmemiştir; indirme adımları veri/README.md dosyasında verilmiştir. Eğitim sırasında sabit "
    "tohumlar ve belirlenimci GPU ayarları kullanıldığından NEU-DET deneylerinde aynı donanımda aynı sonuçlar elde edilir; uçak deneylerinde "
    "görüntü dönüşümleri iş parçacıklarında yapıldığından küçük farklar oluşabilir.")
R.tablo([["Adım", "Komut", "Çıktı"],
         ["Veri inceleme ve bölme", "py -3.10 kod/eda.py; py -3.10 kod/kopya_kontrol.py", "sonuclar/eda/, veri/split.csv"],
         ["Eğitim (D1–D4, D6; 45 koşu)", "py -3.10 kod/deneyleri_calistir.py", "sonuclar/deneyler/*.json"],
         ["İstatistik ve McNemar", "py -3.10 kod/istatistik.py", "sonuclar/istatistik/ozet.json"],
         ["Açıklama değerlendirmesi (D5)", "py -3.10 kod/xai_degerlendir.py", "sonuclar/xai/xai_sonuclari.json"],
         ["Sağlamlık ve hata analizi (D6)", "py -3.10 kod/saglamlik.py", "sonuclar/saglamlik/"],
         ["Uçak aktarımı (D7; 55 koşu)", "py -3.10 kod/ucak_aktarim.py", "sonuclar/ucak/ozet.json"],
         ["Kutu rehberli eğitim (D8; λ seçimi dahil 17 koşu)", "py -3.10 kod/odakli_egitim.py egit | olc; py -3.10 kod/odakli_kontrol.py; py -3.10 kod/odakli_diger.py",
          "sonuclar/odakli/"],
         ["Ek uçak fotoğrafı (D9; 20 koşu)", "py -3.10 kod/ucak_ek_veri.py ek1115 uzun ek400 ek200; ardından ozet",
          "sonuclar/ucak/ek_veri/"],
         ["Uçakta dört model (D10; 45 derin, 10 HOG+SVM koşusu)", "py -3.10 kod/ucak_modeller.py hog simplecnn efficientnet_b0 resnet18_t2; ardından ozet",
          "sonuclar/ucak/modeller/"],
         ["ResNet50 ek kontrolü (5 koşu)", "py -3.10 kod/resnet50_ek.py", "sonuclar/resnet50/"],
         ["Tablolar ve şekiller", "py -3.10 kod/rapor_tablolari.py; py -3.10 kod/rapor_sekilleri.py",
          "sonuclar/rapor/, sonuclar/rapor_sekilleri/"],
         ["Rapor", "py -3.10 rapor/rapor_olustur.py", "rapor/YMU425_Grup8_ProjeRaporu.docx"],
         ["Demo", "py -3.10 demo/app.py", "http://127.0.0.1:7860"]],
        [3.8, 6.8, 5.2], "Yeniden üretim adımları", hiza=["L", "L", "L"], kalin_ilk=True, punto=8)
R.bolum("Ek B. İş Dağılımı", numarasiz=True)
R.tablo([["Öğrenci", "Sorumlu olduğu işler"],
         [f"Mustafa Emre Bulut{parantez(NO_E)}", "Derin modellerin eğitimi ve ablasyon deneyleri (D1–D4, D6 artırma deneyi); "
          "Grad-CAM/LayerCAM nicel değerlendirmesi (D5); uçak veri setine aktarım deneyi (D7); kutu rehberli eğitim, ek fotoğraf ve uçakta model karşılaştırması deneyleri (D8–D10); demo uygulaması; sunum"],
         [f"Muhammed Hasan Kurt{parantez(NO_H)}", "HOG+SVM referans modeli; hata ve sağlamlık analizi (D6); proje raporu ve "
          "kaynakça; kod deposunun düzeni ve yeniden üretilebilirlik kontrolü"],
         ["Ortak", "Literatür taraması, veri inceleme ve ön işleme, deney tasarımı ve sonuçların yorumlanması"]],
        [4.5, 11.3], "Proje ekibinin görev dağılımı (öneri formundaki dağılım; D8–D10 sonradan eklenmiştir)", hiza=["L", "L"], kalin_ilk=True)

assert len(SIRA) == len(KAYNAK), set(KAYNAK) - set(SIRA)
CIKTI.parent.mkdir(exist_ok=True)
d.save(CIKTI)
print("Kaydedildi:", CIKTI)
print("Özet kelime:", len(OZET.split()), "| kaynak:", len(SIRA), "| tablo:", R.n_tablo, "| şekil:", R.n_sekil)
