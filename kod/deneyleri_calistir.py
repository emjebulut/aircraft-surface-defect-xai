"""İP3 deney ızgarası (formdaki D1–D4). Biten koşular atlanır, yarıda kalırsa kaldığı yerden devam eder.
Çalıştırma: py -3.10 kod/deneyleri_calistir.py
"""
from deney import CIKTI, ad_uret, kos

TOHUMLAR = [0, 1, 2, 3, 4]
IZGARA = [
    # D1 model karşılaştırması
    dict(model="simplecnn", init="scratch"),
    dict(model="resnet18", init="imagenet"),
    dict(model="efficientnet_b0", init="imagenet"),
    # D2 ön eğitimin etkisi (ResNet18 rastgele başlangıç)
    dict(model="resnet18", init="scratch"),
    # D3 ince ayar stratejisi (dondurulmuş gövde)
    dict(model="resnet18", init="imagenet", dondur=True),
    dict(model="efficientnet_b0", init="imagenet", dondur=True),
    # D4 veri artırma ablasyonu
    dict(model="resnet18", init="imagenet", artirma=False),
    # D6 sağlamlık için gürültü + bulanıklık artırması (İP6'da bulunan zayıflığa karşı)
    dict(model="resnet18", init="imagenet", artirma="guclu"),
    dict(model="efficientnet_b0", init="imagenet", artirma="guclu"),
]

if __name__ == "__main__":
    plan = [(ayar, s) for ayar in IZGARA for s in TOHUMLAR]
    for i, (ayar, s) in enumerate(plan, 1):
        ad = ad_uret(ayar["model"], ayar["init"], ayar.get("dondur", False), ayar.get("artirma", True), s)
        if (CIKTI / f"{ad}.json").exists():
            print(f"[{i}/{len(plan)}] {ad} zaten var, atlandı", flush=True)
            continue
        print(f"[{i}/{len(plan)}] {ad} başlıyor", flush=True)
        kos(seed=s, **ayar)
    print("BİTTİ", flush=True)
