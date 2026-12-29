# Hava Aracı Yüzeylerinde Görüntü Tabanlı Kusur Tespiti ve Açıklanabilirlik

**Doğru sınıflandırma, doğru yere bakmak demek değil.** Bu projede metal yüzey kusurlarını CNN'lerle sınıflandırıyor, modelin "nereye baktığını" gösteren Grad-CAM haritalarını kusur kutularıyla **sayısal olarak** doğruluyor, modellerin gürültüye karşı sağlamlığını ölçüyor ve öğrendiklerimizi uçak gövdesi kusurlarına aktarıyoruz.

> *Image-based defect detection on metal / aircraft surfaces with CNNs. We benchmark HOG+SVM, a small CNN, ResNet18 and EfficientNet-B0 on NEU-DET (5 seeds, McNemar tests), quantitatively validate Grad-CAM / LayerCAM against ground-truth defect boxes, stress-test robustness to noise/blur/brightness, and study transfer to an aircraft-skin defect dataset. Includes a Gradio demo.*

![Model karşılaştırması](sonuclar/rapor_sekilleri/sekil03_model_karsilastirma.png)

## Öne çıkan bulgular

| # | Bulgu | Kanıt |
|---|---|---|
| 1 | ImageNet ön eğitimi açık ara en iyisi | Test macro-F1: HOG+SVM **0,909** · SimpleCNN **0,968** · EfficientNet-B0 **0,991** · ResNet18 **0,998** (5 tohum). ResNet18 > HOG+SVM farkı 5/5 tohumda anlamlı (McNemar, p ≤ 1e-05). ResNet50 kontrolü ResNet18 ile aynı düzeyde: 0,998 |
| 2 | Yüksek doğruluk ≠ doğru yere bakmak | EfficientNet-B0 %99 doğruluğa rağmen Grad-CAM isabet oranı **0,52**, LayerCAM'de **0,36** (şans düzeyi 0,40). Küçük SimpleCNN ise **0,71** |
| 3 | %99'luk modeller hafif gürültüde çöküyor | σ = 0,03 Gauss gürültüsünde EfficientNet-B0 macro-F1 **0,991 → 0,133**. Gürültü + bulanıklık artırmasıyla eğitilen model **0,992**'de kalıyor |
| 4 | Modele nereye bakacağı öğretilebiliyor | Kusur kutuları eğitime ek kayıp terimi olarak verilince isabet oranı ResNet18'de **0,68 → 0,89**, EfficientNet-B0'da **0,52 → 0,82**, SimpleCNN'de **0,71 → 0,86** (5 tohum). Kusur gizlenince doğruluğun daha çok düşmesi ise yalnız ResNet18'de görüldü (%78 → %58); diğer ikisinde harita düzeldi, davranış değişimi gösterilemedi |
| 5 | Ara alan aktarımı her zaman işe yaramıyor | Uçak verisinde ImageNet ile başlamak (0,677) çelik kusurlarıyla ön ince ayardan (0,667) iyi; az veride (%10) fark anlamlı (p = 4,4e-05) |
| 6 | Daha çok fotoğraf tek başına yetmiyor | Dört model uçak verisinde: EfficientNet-B0 0,686 · ResNet18 0,677 · HOG+SVM 0,524 · SimpleCNN 0,498. Başka kaynaktan 1115 fotoğraf eklemek, derin modellerin hiçbirinde ek veri olmadan 26 epoch eğitmekten anlamlı biçimde iyi olmadı (keşif deneyi) |

<table>
<tr>
<td><img src="sonuclar/rapor_sekilleri/sekil08_gradcam_ornekler.png" alt="Grad-CAM örnekleri"></td>
<td><img src="sonuclar/rapor_sekilleri/sekil09_saglamlik.png" alt="Sağlamlık"></td>
</tr>
<tr><td align="center">Grad-CAM haritaları ve gerçek kusur kutuları</td><td align="center">Gürültü / bulanıklık / parlaklık altında performans</td></tr>
</table>

## Veri

| Veri seti | İçerik | Kullanım |
|---|---|---|
| [NEU-DET](https://www.kaggle.com/datasets/kaustubhdikshit/neu-surface-defect-database) | 1800 gri görüntü, 6 sınıf × 300, 200×200 px, Pascal VOC kusur kutuları | Ana deneyler, XAI doğrulama |
| [Aircraft Skin Defects v21](https://universe.roboflow.com/ddiisc/aircraft_skin_defects) (CC BY 4.0) | 306 fotoğraftan 3379 kusur kesiti, 5 sınıf (crack, dent, missing-head, paint-peel-off, scratch) | Aktarım deneyi |
| [Aircraft Skin Defects (new) v1](https://universe.roboflow.com/dibya-dillip/aircraft-skin-defects-new-dataset) (CC BY 4.0) | 1115 fotoğraftan 1662 kusur kesiti | Yalnız eğitime eklenen ek veri (D9, D10) |

Veri setleri lisans ve boyut nedeniyle depoda yok; indirme adımları [veri/README.md](veri/README.md) içinde.

## Yöntem

- **Sızıntısız bölme:** tabakalı %70 / 15 / 15 (1262 / 268 / 270), sabit seed. Veri setinde bulduğumuz birebir/yakın kopya çiftleri (`patches_101 = patches_105`, `inclusion_24 ≈ inclusion_39`) aynı kümeye zorlanır ([kod/kopya_kontrol.py](kod/kopya_kontrol.py), [kod/veri.py](kod/veri.py)).
- **Modeller:** HOG + SVM (klasik referans), SimpleCNN (0,39 M parametre, sıfırdan), ResNet18 (11,2 M), EfficientNet-B0 (4,0 M).
- **Deney ızgarası:** ön eğitim etkisi, dondurulmuş gövde ve tam ince ayar, veri artırması, gürültü/bulanıklık artırması. Her yapılandırma **5 tohum**, toplam **100 eğitim koşusu** (NEU-DET 45, uçak 55). Sonradan eklenen deneyler: kutu rehberli eğitim (D8, 17 koşu), ek uçak fotoğrafı (D9, 20 koşu), uçakta dört model (D10, 45 derin koşu) ve ResNet50 kontrolü (5 koşu).
- **Eğitim:** AdamW, kosinüs öğrenme oranı, 15 epoch, batch 32. Model seçimi yalnızca doğrulama macro-F1'i ile yapılır, test kümesi en sonda bir kez kullanılır.
- **İstatistik:** ortalama ± std ve aynı test örnekleri üzerinde tohum bazında McNemar testi.
- **XAI doğrulama:** Grad-CAM ve LayerCAM haritaları kusur kutularıyla karşılaştırılır. Ölçütler: isabet oranı (pointing game), kutu içi enerji, eşiklenmiş IoU. Şans düzeyi kutuların görüntüdeki alan oranıdır (0,40); eşik doğrulama kümesinde seçilir.
- **Sağlamlık:** Gauss gürültüsü, bulanıklık ve parlaklık değişimi altında macro-F1. Ayrıca hata analizi: en sık karışan sınıflar *inclusion ↔ pitted_surface*.
- **Aktarım:** fotoğraf bazında gruplanmış 5 katlı çapraz doğrulama (`StratifiedGroupKFold`), %10 / %25 / %100 veri. Rastgele başlatma, ImageNet ve ImageNet → NEU-DET başlangıçları karşılaştırılır.

## Kurulum

```bash
git clone https://github.com/emjebulut/aircraft-surface-defect-xai.git
cd aircraft-surface-defect-xai
pip install -r requirements.txt
```

Python 3.10 ve CUDA'lı PyTorch ile denendi.

## Çalıştırma

| Adım | Komut | Çıktı |
|---|---|---|
| Veri inceleme | `python kod/eda.py` | `sonuclar/eda/`, `veri/split.csv` |
| Kopya kontrolü | `python kod/kopya_kontrol.py` | `sonuclar/eda/kopya_kontrol.txt` |
| Tüm NEU-DET deneyleri | `python kod/deneyleri_calistir.py` | `sonuclar/deneyler/*.json` (yarıda kalırsa kaldığı yerden devam eder) |
| Tek koşu | `python kod/deney.py --model resnet18 --init imagenet --seed 0` | |
| İstatistik + McNemar | `python kod/istatistik.py` | `sonuclar/istatistik/` |
| XAI doğrulama | `python kod/xai_degerlendir.py` | `sonuclar/xai/` |
| Sağlamlık + hata analizi | `python kod/saglamlik.py` | `sonuclar/saglamlik/` |
| Uçak aktarım deneyi | `python kod/ucak_aktarim.py` | `sonuclar/ucak/` |
| Kutu rehberli eğitim (D8) | `python kod/odakli_egitim.py egit --lam 0.3 --seed 0 1 2 3 4` · `… olc --lam 0.3` · `python kod/odakli_kontrol.py` · diğer modeller için `--model` ve `python kod/odakli_diger.py` | `sonuclar/odakli/` |
| Ek uçak fotoğrafı (D9) | `python kod/ucak_ek_veri.py ek1115 uzun ek400 ek200` · `… ozet` | `sonuclar/ucak/ek_veri/` |
| Uçakta dört model (D10) | `python kod/ucak_modeller.py hog simplecnn efficientnet_b0 resnet18_t2` · `… ozet` | `sonuclar/ucak/modeller/` |
| ResNet50 ek kontrolü | `python kod/resnet50_ek.py` | `sonuclar/resnet50/` |
| Tablolar ve şekiller | `python kod/rapor_tablolari.py` · `python kod/rapor_sekilleri.py` · `python kod/sunum_karmasiklik.py` | `sonuclar/rapor/`, `sonuclar/rapor_sekilleri/` |

Rapordaki sonuç tabloları sonuç dosyalarından kodla üretilir. Tablo özeti: [sonuclar/rapor/tablolar.md](sonuclar/rapor/tablolar.md).

### Demo

```bash
python demo/app.py --tarayici
```

Bir görüntü yükleyip model (SimpleCNN, ResNet18, EfficientNet-B0, gürültü artırmalı EfficientNet-B0) ve açıklama yöntemi seçiyorsunuz. Arayüz tahmin edilen sınıfı, sınıf olasılıklarını ve ısı haritasını gösterir. Gürültü kaydırıcısıyla aynı görüntüde sağlamlık testi yapılabilir. Demonun kullandığı dört model ağırlığı depoda. Veri seti depoda olmadığı için hazır örnekler yalnız `veri/neu_det/` klasörü varsa görünür; yoksa kendi görüntünüzü yükleyebilirsiniz.

Windows'ta `demo_baslat.bat` dosyasına çift tıklamak yeter: Python 3.10+ kurulu olmalı, gerekli paketler ilk açılışta kendiliğinden kurulur (internet gerekir, birkaç dakika sürer). Ekran kartı gerekmez.

![Demo](sunum/demo_ekran.jpg)

## Klasör yapısı

```
kod/            veri okuma ve bölme, eğitim, istatistik, XAI, sağlamlık, aktarım, şekil/tablo üreticileri
demo/           Gradio arayüzü
sonuclar/       koşu sonuçları (JSON), şekiller, tablolar, veri kataloğu
rapor/          proje raporu üreticisi (python-docx)
sunum/          sunum üreticisi (python-pptx) ve demo ekran görüntüsü
oneri_formu/    proje öneri formu üreticisi
veri/           veri indirme talimatı (veri depoda yok)
```

## Sınırlılıklar

- NEU-DET kontrollü koşullarda çekilmiş, düşük çözünürlüklü çelik görüntülerinden oluşuyor; %99 doğruluk gerçek muayene performansını göstermez.
- Uçak verisi kesilmiş kusur kutularıyla sınıflandırma yapıyor; kusur yerini bulma (tespit) bu projenin kapsamı dışında.
- Grad-CAM doğrulaması kutu düzeyinde; piksel düzeyinde maske yok.

## Proje hakkında

YMÜ425 Uygulamalı Sinir Ağları dersi (2026-2027 Güz) dönem projesi, Grup 8:

- Mustafa Emre Bulut
- Muhammed Hasan Kurt

Kod MIT lisanslıdır ([LICENSE](LICENSE)). Veri setleri kendi lisanslarına tabidir.
