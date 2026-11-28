# 🏴‍☠️ Zebra Aplicativo Pirata

Baixador de música e vídeo do YouTube com botão grande, feito em cima do
[yt-dlp](https://github.com/yt-dlp/yt-dlp).

**Site:** https://kevinkeizo.github.io/zebra-aplicativo-pirata/

## O que ele faz

| | |
|---|---|
| **Música** | MP3 (320/256/192/128k), M4A, OPUS, FLAC, WAV — com capa e tags embutidas |
| **Vídeo** | Melhor, 4K, 1440p, 1080p, 720p, 480p, 360p — em MP4, MKV ou WEBM |
| **Capa** | Só a miniatura em JPG |
| **Busca** | Escreve o nome da música em vez do link. No PC mostra os resultados; na nuvem baixa o 1º |
| **Playlist inteira** | Baixa tudo numa pasta com o nome da playlist, numerado |
| **Pular propaganda** | SponsorBlock: corta patrocínio, intro, outro e falação fora da música |
| **Separar por capítulos** | Álbum completo de 1 vídeo vira uma faixa por capítulo |
| **Capa quadrada** | Corta a miniatura 16:9 pro formato de capa de álbum |
| **Artista e título** | Título "Artista - Música" vira as tags certas no player |
| **Legendas** | PT e EN embutidas no vídeo |
| **Cortar trecho** | Baixa só de `1:20` até `3:45` |
| **Login do navegador** | Usa os cookies do Chrome/Edge/Firefox pra vídeo +18 ou quando o YouTube pede login |
| **Vários de uma vez** | Um link por linha |

## Dois motores, uma tela

O site é o mesmo; em cima você escolhe **onde** o download roda.

### 💻 No PC (o principal)
O download roda no seu computador e o arquivo cai na pasta `downloads/`.

1. Dois cliques no `iniciar.bat` (instala/atualiza Python, ffmpeg e yt-dlp na primeira vez).
2. Deixa a janela preta aberta.
3. Usa em `http://localhost:8765` **ou** no site do GitHub Pages — ele acha o motor do PC sozinho
   (bolinha verde em "No PC").

Em PC novo: baixa o [.zip do repositório](https://github.com/kevinkeizo/zebra-aplicativo-pirata/archive/refs/heads/main.zip),
extrai e roda o `iniciar.bat`.

### ☁️ Na nuvem (sem PC ligado, até no celular)
O site dispara o workflow [`baixar.yml`](.github/workflows/baixar.yml) no GitHub Actions; o arquivo
volta como artifact (guardado 3 dias) e o botão **Baixar arquivo** puxa ele pro aparelho.

Configuração, uma vez por aparelho: botão **Configurar nuvem** → cria um token fine-grained só deste
repositório com **Actions: Read and write** → cola no site.

> ⚠️ **O YouTube bloqueia servidores do GitHub** ("Sign in to confirm you're not a bot"). Sem cookies a
> nuvem falha. Pra liberar:
> 1. Numa janela anônima, entra no YouTube com uma conta (de preferência secundária).
> 2. Exporta os cookies em formato Netscape — ex.: `yt-dlp --cookies-from-browser chrome --cookies cookies.txt --skip-download "https://youtube.com"`
>    ou a extensão "Get cookies.txt LOCALLY".
> 3. `gh secret set YT_COOKIES < cookies.txt -R kevinkeizo/zebra-aplicativo-pirata` (ou Settings → Secrets → Actions).
> 4. Apaga o `cookies.txt` do PC. Cookies vencem: se voltar a falhar, repete.

## Arquivos

- `index.html` — a interface (página única, roda no GitHub Pages e no servidor local)
- `core.py` — traduz as escolhas da tela em argumentos do yt-dlp; usado pelos dois motores
- `app.py` — motor do PC (servidor em `127.0.0.1:8765`, só aceita pedidos do próprio PC e do site oficial)
- `cloud.py` + `.github/workflows/baixar.yml` — motor da nuvem
- `iniciar.bat` — launcher do Windows

## Quando parar de funcionar
O YouTube muda direto. No rodapé do site tem **Atualizar motor (yt-dlp)**; ou só fecha e abre o
`iniciar.bat`, que já atualiza sozinho. A nuvem sempre instala a versão mais nova.
