## veri_neu
| Sınıf | Eğitim | Doğrulama | Test | Toplam |
|---|---|---|---|---|
| crazing | 210 | 45 | 45 | 300 |
| inclusion | 211 | 44 | 45 | 300 |
| patches | 211 | 44 | 45 | 300 |
| pitted_surface | 210 | 45 | 45 | 300 |
| rolled-in_scale | 210 | 45 | 45 | 300 |
| scratches | 210 | 45 | 45 | 300 |
| Toplam | 1262 | 268 | 270 | 1800 |

## veri_ucak
| Sınıf | Kesit sayısı | Oran (%) |
|---|---|---|
| crack | 173 | 5,1 |
| dent | 862 | 25,5 |
| missing-head | 1202 | 35,6 |
| paint-peel-off | 794 | 23,5 |
| scratch | 348 | 10,3 |
| Toplam | 3379 | 100 |

## ana_sonuclar
| Deney | Yapılandırma | Accuracy | Macro-F1 | ROC-AUC (OvR) | Eğitilen / toplam param. (M) | Eğitim süresi (s) | Çıkarım (ms/görüntü) | Seçilen epoch |
|---|---|---|---|---|---|---|---|---|
| D1 | HOG+SVM (referans) | 0,911 | 0,909 | – | – | – | – | – |
| D1 | SimpleCNN (sıfırdan) | 0,968 ± 0,014 | 0,968 ± 0,014 | 0,9989 ± 0,0011 | 0,39 / 0,39 | 113 | 2,36 | 14, 13, 13, 9, 15 |
| D1 | ResNet18 (ImageNet, tam ince ayar) | 0,998 ± 0,003 | 0,998 ± 0,003 | 1,0000 ± 0,0000 | 11,18 / 11,18 | 119 | 2,27 | 4, 4, 6, 3, 3 |
| D1 | EfficientNet-B0 (ImageNet, tam ince ayar) | 0,991 ± 0,007 | 0,991 ± 0,007 | 0,9997 ± 0,0004 | 4,02 / 4,02 | 159 | 2,88 | 1, 1, 4, 6, 4 |
| D2 | ResNet18 (sıfırdan) | 0,952 ± 0,004 | 0,952 ± 0,003 | 0,9969 ± 0,0007 | 11,18 / 11,18 | 117 | 2,40 | 14, 13, 10, 13, 13 |
| D3 | ResNet18 (dondurulmuş gövde) | 0,959 ± 0,004 | 0,959 ± 0,004 | 0,9984 ± 0,0002 | <0,01 / 11,18 | 90 | 2,34 | 11, 6, 7, 7, 7 |
| D3 | EfficientNet-B0 (dondurulmuş gövde) | 0,970 ± 0,004 | 0,969 ± 0,004 | 0,9988 ± 0,0004 | <0,01 / 4,02 | 104 | 3,09 | 11, 11, 10, 9, 11 |
| D4 | ResNet18 (veri artırmasız) | 0,998 ± 0,002 | 0,998 ± 0,002 | 1,0000 ± 0,0001 | 11,18 / 11,18 | 96 | 2,59 | 5, 2, 3, 7, 5 |
| D6 | ResNet18 (+gürültü/bulanıklık artırması) | 0,997 ± 0,002 | 0,997 ± 0,002 | 1,0000 ± 0,0000 | 11,18 / 11,18 | 214 | 3,26 | 4, 7, 9, 5, 6 |
| D6 | EfficientNet-B0 (+gürültü/bulanıklık artırması) | 0,999 ± 0,002 | 0,999 ± 0,002 | 1,0000 ± 0,0001 | 4,02 / 4,02 | 205 | 3,02 | 3, 7, 3, 7, 6 |

## mcnemar
| Deney | A | B | Yalnız A doğru (ort.) | Yalnız B doğru (ort.) | p < 0,05 olan tohum | p aralığı |
|---|---|---|---|---|---|---|
| D1 | ResNet18 (ImageNet, tam ince ayar) | HOG+SVM (referans) | 24,0 | 0,6 | 5/5 | 1,2e-07 – 1e-05 |
| D1 | EfficientNet-B0 (ImageNet, tam ince ayar) | HOG+SVM (referans) | 22,8 | 1,2 | 5/5 | 1,2e-07 – 0,00016 |
| D1 | ResNet18 (ImageNet, tam ince ayar) | SimpleCNN (sıfırdan) | 8,6 | 0,6 | 3/5 | 6,1e-05 – 0,29 |
| D1 | EfficientNet-B0 (ImageNet, tam ince ayar) | SimpleCNN (sıfırdan) | 8,6 | 2,4 | 2/5 | 0,0023 – 1 |
| D1 | EfficientNet-B0 (ImageNet, tam ince ayar) | ResNet18 (ImageNet, tam ince ayar) | 0,6 | 2,4 | 0/5 | 0,22 – 1 |
| D2 | ResNet18 (ImageNet, tam ince ayar) | ResNet18 (sıfırdan) | 13,0 | 0,6 | 5/5 | 0,00012 – 0,0074 |
| D3 | ResNet18 (ImageNet, tam ince ayar) | ResNet18 (dondurulmuş gövde) | 10,8 | 0,4 | 5/5 | 0,00049 – 0,021 |
| D3 | EfficientNet-B0 (ImageNet, tam ince ayar) | EfficientNet-B0 (dondurulmuş gövde) | 7,4 | 1,6 | 1/5 | 0,0078 – 0,23 |
| D4 | ResNet18 (ImageNet, tam ince ayar) | ResNet18 (veri artırmasız) | 0,6 | 0,6 | 0/5 | 1 – 1 |
| D6 | ResNet18 (+gürültü/bulanıklık artırması) | ResNet18 (ImageNet, tam ince ayar) | 0,6 | 0,8 | 0/5 | 1 – 1 |
| D6 | EfficientNet-B0 (+gürültü/bulanıklık artırması) | EfficientNet-B0 (ImageNet, tam ince ayar) | 2,2 | 0,2 | 0/5 | 0,062 – 1 |

## sinif_bazli
| Model | Sınıf | Kesinlik (P) | Duyarlılık (R) | F1 |
|---|---|---|---|---|
| HOG+SVM | crazing | 0,900 | 1,000 | 0,947 |
| HOG+SVM | inclusion | 0,898 | 0,978 | 0,936 |
| HOG+SVM | patches | 0,897 | 0,778 | 0,833 |
| HOG+SVM | pitted_surface | 0,949 | 0,822 | 0,881 |
| HOG+SVM | rolled-in_scale | 0,978 | 1,000 | 0,989 |
| HOG+SVM | scratches | 0,851 | 0,889 | 0,870 |
| SimpleCNN | crazing | 0,988 | 1,000 | 0,994 |
| SimpleCNN | inclusion | 0,919 | 0,911 | 0,915 |
| SimpleCNN | patches | 1,000 | 0,987 | 0,993 |
| SimpleCNN | pitted_surface | 0,914 | 0,933 | 0,923 |
| SimpleCNN | rolled-in_scale | 1,000 | 1,000 | 1,000 |
| SimpleCNN | scratches | 0,991 | 0,978 | 0,984 |
| ResNet18 | crazing | 1,000 | 1,000 | 1,000 |
| ResNet18 | inclusion | 1,000 | 0,987 | 0,993 |
| ResNet18 | patches | 0,996 | 1,000 | 0,998 |
| ResNet18 | pitted_surface | 0,996 | 1,000 | 0,998 |
| ResNet18 | rolled-in_scale | 1,000 | 1,000 | 1,000 |
| ResNet18 | scratches | 0,996 | 1,000 | 0,998 |
| EfficientNet-B0 | crazing | 0,996 | 0,996 | 0,996 |
| EfficientNet-B0 | inclusion | 0,974 | 0,982 | 0,978 |
| EfficientNet-B0 | patches | 0,996 | 1,000 | 0,998 |
| EfficientNet-B0 | pitted_surface | 0,991 | 0,987 | 0,989 |
| EfficientNet-B0 | rolled-in_scale | 1,000 | 1,000 | 1,000 |
| EfficientNet-B0 | scratches | 0,991 | 0,982 | 0,987 |

## xai
| Model | Yöntem | Hedef katman | İsabet oranı | Kutu içi enerji | Şans (kutu alanı) | IoU | IoU eşiği (doğrulamada) |
|---|---|---|---|---|---|---|---|
| SimpleCNN | Grad-CAM | son_conv | 0,710 ± 0,032 | 0,470 ± 0,008 | 0,399 | 0,440 ± 0,027 | 0,3, 0,3, 0,3, 0,2, 0,2 |
| SimpleCNN | LayerCAM | son_conv | 0,648 ± 0,044 | 0,496 ± 0,005 | 0,399 | 0,413 ± 0,013 | 0,1, 0,1, 0,1, 0,1, 0,1 |
| ResNet18 | Grad-CAM | layer4 | 0,682 ± 0,048 | 0,518 ± 0,011 | 0,399 | 0,449 ± 0,009 | 0,2, 0,2, 0,2, 0,2, 0,2 |
| ResNet18 | LayerCAM | layer4 | 0,681 ± 0,043 | 0,514 ± 0,012 | 0,399 | 0,447 ± 0,009 | 0,2, 0,2, 0,2, 0,2, 0,2 |
| ResNet18 | Grad-CAM | layer3 | 0,427 ± 0,069 | 0,474 ± 0,041 | 0,399 | 0,247 ± 0,056 | 0,1, 0,1, 0,1, 0,1, 0,1 |
| EfficientNet-B0 | Grad-CAM | conv_head | 0,519 ± 0,060 | 0,467 ± 0,008 | 0,399 | 0,417 ± 0,010 | 0,2, 0,2, 0,3, 0,1, 0,3 |
| EfficientNet-B0 | LayerCAM | conv_head | 0,359 ± 0,086 | 0,449 ± 0,009 | 0,399 | 0,397 ± 0,007 | 0,1, 0,1, 0,1, 0,1, 0,1 |
| EfficientNet-B0 | Grad-CAM | bn2 | 0,444 ± 0,074 | 0,481 ± 0,010 | 0,399 | 0,413 ± 0,007 | 0,1, 0,1, 0,1, 0,1, 0,2 |
| EfficientNet-B0 | Grad-CAM | blocks[-1] | 0,519 ± 0,060 | 0,467 ± 0,008 | 0,399 | 0,417 ± 0,010 | 0,2, 0,2, 0,3, 0,1, 0,3 |

## saglamlik
| Koşul | HOG+SVM | SimpleCNN | ResNet18 | EfficientNet-B0 | ResNet18 (D6) | EfficientNet-B0 (D6) |
|---|---|---|---|---|---|---|
| Temiz | 0,909 | 0,968 | 0,998 | 0,991 | 0,997 | 0,999 |
| Gürültü σ=0,03 | 0,554 | 0,547 | 0,681 | 0,133 | 0,995 | 0,992 |
| Gürültü σ=0,06 | 0,312 | 0,340 | 0,202 | 0,149 | 0,985 | 0,985 |
| Gürültü σ=0,10 | 0,105 | 0,266 | 0,122 | 0,168 | 0,952 | 0,957 |
| Bulanıklık r=1 | 0,444 | 0,426 | 0,420 | 0,554 | 0,995 | 0,995 |
| Bulanıklık r=2 | 0,048 | 0,164 | 0,314 | 0,224 | 0,965 | 0,955 |
| Bulanıklık r=3 | 0,048 | 0,107 | 0,225 | 0,100 | 0,789 | 0,726 |
| Parlaklık ×0,6 | 0,845 | 0,900 | 0,957 | 0,976 | 0,994 | 0,985 |
| Parlaklık ×0,8 | 0,898 | 0,962 | 0,987 | 0,992 | 0,997 | 0,996 |
| Parlaklık ×1,2 | 0,770 | 0,960 | 0,993 | 0,976 | 0,996 | 0,993 |
| Parlaklık ×1,4 | 0,595 | 0,887 | 0,957 | 0,922 | 0,959 | 0,952 |

## ucak
| Başlangıç | Veri | Eğitim kesiti | Eğitim foto. | Macro-F1 (5 kat) | Havuz macro-F1 | F1 crack | F1 dent | F1 missing-head | F1 paint-peel-off | F1 scratch |
|---|---|---|---|---|---|---|---|---|---|---|
| Rastgele | %10 | 229 | 21 | 0,416 ± 0,063 | 0,428 | 0,10 | 0,62 | 0,77 | 0,38 | 0,21 |
| ImageNet | %10 | 229 | 21 | 0,509 ± 0,028 | 0,518 | 0,22 | 0,66 | 0,84 | 0,43 | 0,41 |
| ImageNet → NEU-DET | %10 | 229 | 21 | 0,466 ± 0,028 | 0,475 | 0,16 | 0,65 | 0,81 | 0,40 | 0,31 |
| Rastgele | %25 | 578 | 53 | 0,459 ± 0,057 | 0,465 | 0,18 | 0,65 | 0,80 | 0,39 | 0,28 |
| ImageNet | %25 | 578 | 53 | 0,598 ± 0,027 | 0,606 | 0,29 | 0,74 | 0,87 | 0,50 | 0,58 |
| ImageNet → NEU-DET | %25 | 578 | 53 | 0,577 ± 0,046 | 0,582 | 0,29 | 0,73 | 0,87 | 0,49 | 0,51 |
| Rastgele | %100 | 2329 | 211 | 0,523 ± 0,042 | 0,528 | 0,22 | 0,71 | 0,82 | 0,45 | 0,41 |
| ImageNet | %100 | 2329 | 211 | 0,677 ± 0,027 | 0,684 | 0,38 | 0,81 | 0,90 | 0,60 | 0,71 |
| ImageNet → NEU-DET | %100 | 2329 | 211 | 0,667 ± 0,037 | 0,674 | 0,35 | 0,81 | 0,89 | 0,59 | 0,69 |
| ImageNet (dondurulmuş gövde) | %100 | 2329 | 211 | 0,577 ± 0,023 | 0,585 | 0,26 | 0,73 | 0,87 | 0,48 | 0,55 |
| ImageNet → NEU-DET (dondurulmuş gövde) | %100 | 2329 | 211 | 0,532 ± 0,041 | 0,539 | 0,28 | 0,67 | 0,83 | 0,42 | 0,46 |

## ucak_mcnemar
| A | B | Yalnız A doğru | Yalnız B doğru | p | A'nın daha iyi olduğu kat |
|---|---|---|---|---|---|
| neu_p010 | imagenet_p010 | 234 | 332 | 4,4e-05 | 0/5 |
| neu_p025 | imagenet_p025 | 225 | 305 | 0,00059 | 1/5 |
| neu_p100 | imagenet_p100 | 207 | 225 | 0,41 | 2/5 |
| imagenet_p010 | scratch_p010 | 542 | 290 | 1,8e-18 | 5/5 |
| imagenet_p025 | scratch_p025 | 644 | 219 | 3e-49 | 5/5 |
| imagenet_p100 | scratch_p100 | 650 | 206 | 2,7e-54 | 5/5 |
| neu_p010 | scratch_p010 | 488 | 334 | 8,7e-08 | 5/5 |
| neu_p025 | scratch_p025 | 618 | 273 | 1,7e-31 | 5/5 |
| neu_p100 | scratch_p100 | 629 | 203 | 1,9e-51 | 5/5 |
| neu_dondur_p100 | imagenet_dondur_p100 | 234 | 409 | 5,1e-12 | – |

## karisiklik_ciftleri
| Gerçek → tahmin | Hata sayısı (15 koşu toplamı) |
|---|---|
| inclusion -> pitted_surface | 21 |
| pitted_surface -> inclusion | 17 |
| scratches -> inclusion | 7 |
| inclusion -> scratches | 5 |
| patches -> crazing | 3 |
| scratches -> pitted_surface | 2 |
| inclusion -> patches | 1 |
| crazing -> patches | 1 |

## sayılar
{'sans': '0,40', 'n_kosu_neu': 45, 'n_kosu_ucak': 55, 'hog_f1': '0,909', 'hog_C': 100}
