"""Canlı demo: görüntü yükle -> kusur sınıfı, olasılıklar ve Grad-CAM / LayerCAM ısı haritası.
Her model için doğrulama macro-F1'i en yüksek tohum yüklenir (test kümesine bakılmadan seçilir).
Çalıştırma: py -3.10 demo/app.py   ->  http://127.0.0.1:7860
"""
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kod"))

import gradio as gr
import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAM, LayerCAM
from pytorch_grad_cam.utils.image import show_cam_on_image
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

from deney import AGIRLIK, CIHAZ, CIKTI as DENEY, donusumler, hedef_katman, model_kur
from veri import SINIFLAR, VERI, bolmeyi_yukle

# ad -> (mimari, başlangıç, koşu adı öneki); "+gürültü art." = D6 (gürültü + bulanıklık artırmasıyla eğitilen)
MODELLER = {"ResNet18": ("resnet18", "imagenet", "resnet18_imagenet"),
            "EfficientNet-B0": ("efficientnet_b0", "imagenet", "efficientnet_b0_imagenet"),
            "SimpleCNN": ("simplecnn", "scratch", "simplecnn_scratch"),
            "EfficientNet-B0 +gürültü art.": ("efficientnet_b0", "imagenet", "efficientnet_b0_imagenet_guclu")}
TR = {"crazing": "Crazing (ağ çatlak)", "inclusion": "Inclusion (kalıntı)", "patches": "Patches (leke)",
      "pitted_surface": "Pitted surface (oyuk)", "rolled-in_scale": "Rolled-in scale (hadde tufalı)",
      "scratches": "Scratches (çizik)"}
_, TF = donusumler(False)
_yuklu = {}


def model_getir(ad):
    if ad not in _yuklu:
        m, _, onek = MODELLER[ad]
        kosular = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(DENEY.glob(f"{onek}_s*.json"))]
        en_iyi = max(kosular, key=lambda r: r["dogrulama_macroF1"])
        net = model_kur(m, "scratch").to(CIHAZ)  # ağırlıklar aşağıda yükleniyor; ImageNet indirmesine gerek yok
        net.load_state_dict(torch.load(AGIRLIK / f"{en_iyi['ad']}.pt", map_location=CIHAZ, weights_only=True))
        net.eval()
        _yuklu[ad] = (net, m, en_iyi)
    return _yuklu[ad]


def calistir(goruntu, model_ad, yontem_ad, sigma=0.0):
    if goruntu is None:
        return None, None, ""
    net, m, bilgi = model_getir(model_ad)
    img = Image.fromarray(goruntu).convert("RGB")
    if sigma > 0:  # sağlamlık deneyindeki Gauss gürültüsünün aynısı (kod/saglamlik.py: gurultu)
        a = np.asarray(img, dtype=np.float32) / 255
        a = np.clip(a + np.random.default_rng(0).normal(0, sigma, a.shape), 0, 1)
        img = Image.fromarray((a * 255).astype(np.uint8))
    x = TF(img).unsqueeze(0).to(CIHAZ)
    with torch.no_grad():
        net(x)  # ısınma (ilk çağrıdaki CUDA başlatma süresi ölçüme girmesin)
        if CIHAZ == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        olas = net(x).softmax(1)[0].cpu().numpy()  # .cpu() GPU'nun bitmesini bekler
    sure = (time.perf_counter() - t0) * 1000
    tahmin = int(olas.argmax())
    yontem = {"Grad-CAM": GradCAM, "LayerCAM": LayerCAM}[yontem_ad]
    harita = yontem(model=net, target_layers=[hedef_katman(net, m)])(input_tensor=x,
                                                                       targets=[ClassifierOutputTarget(tahmin)])[0]
    arka = np.asarray(img.resize((x.shape[3], x.shape[2])), dtype=np.float32) / 255  # kare olmayan görüntüde de ısı haritasıyla aynı boyut
    ust = show_cam_on_image(arka, harita, use_rgb=True, image_weight=0.55)
    etiketler = {TR[s]: float(p) for s, p in zip(SINIFLAR, olas)}
    not_ = (f"**Tahmin:** {TR[SINIFLAR[tahmin]]} (%{100 * olas[tahmin]:.1f})  \n"
            f"**Model:** {model_ad}, tohum {bilgi['seed']} (doğrulama macro-F1 {bilgi['dogrulama_macroF1']:.3f}, "
            f"test macro-F1 {bilgi['test_macroF1']:.3f})  \n**Gürültü σ:** {sigma:.2f}  \n"
              f"**Çıkarım süresi:** {sure:.1f} ms")
    return etiketler, ust, not_


ornekler = []
if any(VERI.rglob("*.jpg")):  # veri seti depoda yok; yoksa hazır örnekler gizlenir, görüntü yükleyerek çalışır
    df = bolmeyi_yukle()
    ornekler = [[r.yol, "ResNet18", "Grad-CAM", 0.0] for s in SINIFLAR
                for _, r in df[(df.bolum == "test") & (df.sinif == s)].head(1).iterrows()]
    # Sunumdaki iki bulgu için hazır örnekler: inclusion'da SimpleCNN arka plana bakıyor; σ=0,03'te EfficientNet çöküyor
    _inc = df[(df.bolum == "test") & (df.sinif == "inclusion")].iloc[0].yol
    _scr = df[(df.bolum == "test") & (df.sinif == "rolled-in_scale")].iloc[0].yol  # gürültüde "pitted surface" deniyor
    ornekler = [[_inc, "SimpleCNN", "Grad-CAM", 0.0], [_scr, "EfficientNet-B0", "Grad-CAM", 0.03],
                [_scr, "EfficientNet-B0 +gürültü art.", "Grad-CAM", 0.03]] + ornekler  # sunumda gösterilenler en başta

with gr.Blocks(title="Yüzey Kusuru Tespiti") as demo:
    gr.Markdown("## Metal Yüzey Kusuru Sınıflandırma ve Açıklama\nYMÜ425 Grup 8 · NEU-DET üzerinde eğitilmiş modeller")
    with gr.Row():
        with gr.Column():
            giris = gr.Image(label="Yüzey görüntüsü", type="numpy")
            model_sec = gr.Radio(list(MODELLER), value="ResNet18", label="Model")
            yontem_sec = gr.Radio(["Grad-CAM", "LayerCAM"], value="Grad-CAM", label="Açıklama yöntemi")
            sigma_sec = gr.Slider(0, 0.1, value=0, step=0.01, label="Gauss gürültüsü σ (sağlamlık testi)")
            dugme = gr.Button("Analiz et", variant="primary")
        with gr.Column():
            olasilik = gr.Label(label="Sınıf olasılıkları", num_top_classes=6)
            isi = gr.Image(label="Isı haritası (modelin baktığı bölgeler)")
            bilgi = gr.Markdown()
    dugme.click(calistir, [giris, model_sec, yontem_sec, sigma_sec], [olasilik, isi, bilgi])
    if ornekler:
        gr.Examples(ornekler, [giris, model_sec, yontem_sec, sigma_sec],
                    label="Test kümesinden örnekler (ilk üçü: inclusion/SimpleCNN, σ=0,03 gürültü; sonra her sınıftan bir)")

if __name__ == "__main__":
    import sys
    demo.launch(inbrowser="--tarayici" in sys.argv)  # demo_baslat.bat tarayıcıyı da açar
