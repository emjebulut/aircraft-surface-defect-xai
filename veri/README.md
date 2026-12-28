# Veri

Veri setleri lisans ve boyut nedeniyle depoya konmaz.

## NEU-DET (ana veri)

Kaggle: `kaustubhdikshit/neu-surface-defect-database` (~26 MB). `~/.kaggle/kaggle.json` gerekli.

```bash
py -3.10 -c "from kaggle.api.kaggle_api_extended import KaggleApi as K; a=K(); a.authenticate(); a.dataset_download_files('kaustubhdikshit/neu-surface-defect-database', path='veri/neu_det_zip')"
cd veri && mkdir -p neu_det && cd neu_det && unzip -q ../neu_det_zip/*.zip
```

Beklenen yapı: `veri/neu_det/NEU-DET/{train,validation}/{images/<sınıf>/*.jpg, annotations/*.xml}`

Bilinen sorunlar (bizim tespitimiz): `crazing_240.jpg` için XML yok; `patches_101 = patches_105` birebir aynı; `inclusion_24 ≈ inclusion_39`.

## Aircraft Skin Defects (aktarım deneyi)

Roboflow Universe: https://universe.roboflow.com/ddiisc/aircraft_skin_defects (CC BY 4.0)

Sürüm v21, Pascal VOC formatında indirilir. Beklenen yapı: `veri/ucak/v21/{train,valid,test}/*.jpg + *.xml`

## Aircraft Skin Defects, ek fotoğraflar (D9)

Roboflow Universe: https://universe.roboflow.com/dibya-dillip/aircraft-skin-defects-new-dataset (CC BY 4.0)

Sürüm v1, Pascal VOC formatında indirilir ve `veri/ucak/ek_v1/` altına açılır. Yalnızca eğitime eklenir.
