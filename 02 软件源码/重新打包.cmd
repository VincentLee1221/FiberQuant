@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.12 -m PyInstaller --noconfirm --distpath . --workpath 构建缓存 FiberQuant.spec
pause
