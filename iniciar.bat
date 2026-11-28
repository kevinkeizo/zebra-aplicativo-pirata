@echo off
chcp 65001 >nul
title Zebra Aplicativo Pirata
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instalando via winget...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo Feche e abra o iniciar.bat de novo.
  pause & exit /b
)
where ffprobe >nul 2>nul
if errorlevel 1 (
  echo ffmpeg completo nao encontrado. Instalando via winget ^(so na primeira vez^)...
  winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
  echo Se instalou agora, feche e abra o iniciar.bat de novo.
)
echo Atualizando yt-dlp...
python -m pip install -q -U yt-dlp imageio-ffmpeg mutagen
python app.py
pause
