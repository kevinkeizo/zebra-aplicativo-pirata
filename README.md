# Baixador YT

Interface web local para o [yt-dlp](https://github.com/yt-dlp/yt-dlp). Baixa áudio (MP3 320/192, M4A, FLAC) e vídeo (MP4 melhor/1080p/720p) do YouTube com botões, fila e barra de progresso.

## Como usar (Windows)

1. Dois cliques em `iniciar.bat` (instala/atualiza yt-dlp e ffmpeg e abre `http://localhost:8765`).
2. Cole o link (um por linha para vários), escolha o formato e clique em **Baixar**.
3. Os arquivos vão para a pasta `downloads/`.

Atalho: `Ctrl+Enter` baixa direto.

## Rodar manualmente

```
pip install -U yt-dlp imageio-ffmpeg
python app.py
```

## Arquivos

- `app.py` - servidor local (Python, sem dependências além do yt-dlp)
- `index.html` - interface
- `iniciar.bat` - launcher para Windows
