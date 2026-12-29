@echo off
rem Demo: tarayicida otomatik acilir. Kapatmak icin bu pencereyi kapatin.
rem Paketler kurulu degilse ilk acilista .venv klasorune kurulur (internet gerekir).
cd /d "%~dp0"
set "DENE=import importlib.util as u,sys;sys.exit(any(u.find_spec(m) is None for m in ('torch','torchvision','timm','pytorch_grad_cam','gradio','pandas','sklearn')))"
if exist ".venv\Scripts\python.exe" goto venv
py -3.10 -c "%DENE%" >nul 2>nul
if not errorlevel 1 (
  py -3.10 demo/app.py --tarayici
  goto son
)
echo Ilk acilis: hazirlaniyor...
py -3 -m venv .venv 2>nul || python -m venv .venv
if not exist ".venv\Scripts\python.exe" (
  echo HATA: Python bulunamadi. https://www.python.org/downloads/ adresinden kurup tekrar deneyin.
  goto son
)
:venv
".venv\Scripts\python.exe" -c "%DENE%" >nul 2>nul
if errorlevel 1 (
  echo Paketler kuruluyor, birkac dakika surebilir. Pencereyi kapatmayin...
  ".venv\Scripts\python.exe" -m pip install -r demo\requirements.txt
  if errorlevel 1 (
    echo HATA: Paketler kurulamadi. Internet baglantisini kontrol edip tekrar deneyin.
    goto son
  )
)
".venv\Scripts\python.exe" demo/app.py --tarayici
:son
pause
