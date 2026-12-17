@echo off
rem Demo: tarayicida otomatik acilir (http://127.0.0.1:7860). Kapatmak icin bu pencereyi kapatin.
cd /d "%~dp0"
py -3.10 demo/app.py --tarayici
pause
