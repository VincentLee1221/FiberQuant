@echo off
cd /d "%~dp0"
py -3.12 -m PyInstaller --noconfirm --distpath ..\01_Software --workpath build_cache FiberQuant.spec
pause
