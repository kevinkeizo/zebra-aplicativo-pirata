@echo off
chcp 65001 >nul
title Baixador YT
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instalando via winget...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo Feche e abra o iniciar.bat de novo.
  pause & exit /b
)
echo Atualizando yt-dlp e ffmpeg...
python -m pip install -q -U yt-dlp imageio-ffmpeg
python app.py
pause
