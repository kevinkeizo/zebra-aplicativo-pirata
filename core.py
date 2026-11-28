# Zebra Aplicativo Pirata - nucleo compartilhado (PC e nuvem)
# Traduz as escolhas da interface em argumentos do yt-dlp. Os dois motores
# (app.py no PC e cloud.py no GitHub Actions) usam exatamente esta funcao,
# entao o que funciona num funciona no outro.
import re

AUDIO_FMTS = {"mp3", "m4a", "opus", "flac", "wav"}
AUDIO_QS = {"320", "256", "192", "128", "0"}
VIDEO_RES = {"best", "2160", "1440", "1080", "720", "480", "360"}
VIDEO_CONT = {"mp4", "mkv", "webm"}
BROWSERS = {"", "chrome", "edge", "firefox", "brave", "opera"}
SB_CATS = "sponsor,intro,outro,selfpromo,interaction,preview,music_offtopic"
TIME = re.compile(r"^\d{1,2}(:\d{1,2}){0,2}$")

# Rosto quadrado na capa de musica: corta a miniatura 16:9 no centro.
SQUARE_COVER = ("ThumbnailsConvertor+ffmpeg_o:-c:v mjpeg -qmin 1 -qscale:v 1 "
                "-vf crop=\"'if(gt(ih,iw),iw,ih)':'if(gt(iw,ih),ih,iw)'\"")


def clean(o):
    """Valida o pedido vindo da interface e devolve so valores conhecidos."""
    g = lambda k, d="": str(o.get(k, d) or d).strip()
    c = {
        "kind": g("kind", "audio") if g("kind") in ("audio", "video", "thumb") else "audio",
        "audio_fmt": g("audio_fmt", "mp3") if g("audio_fmt") in AUDIO_FMTS else "mp3",
        "audio_q": g("audio_q", "320") if g("audio_q") in AUDIO_QS else "320",
        "video_res": g("video_res", "1080") if g("video_res") in VIDEO_RES else "1080",
        "video_cont": g("video_cont", "mp4") if g("video_cont") in VIDEO_CONT else "mp4",
        "browser": g("browser") if g("browser") in BROWSERS else "",
        "trim_start": g("trim_start") if TIME.match(g("trim_start")) else "",
        "trim_end": g("trim_end") if TIME.match(g("trim_end")) else "",
    }
    for k in ("playlist", "sponsorblock", "subs", "chapters", "square", "lyrics_title"):
        v = o.get(k, False)
        c[k] = v is True or str(v).lower() in ("1", "true", "on", "sim")
    return c


def target(url):
    """Link vira link; qualquer outro texto vira busca no YouTube (1o resultado)."""
    url = url.strip()
    if re.match(r"^(https?://|www\.)", url, re.I) or re.match(r"^[\w-]{11}$", url):
        return url
    return "ytsearch1:" + url


def label(c):
    if c["kind"] == "thumb":
        return "Capa JPG"
    if c["kind"] == "audio":
        q = "" if c["audio_fmt"] in ("flac", "wav") or c["audio_q"] == "0" else f" {c['audio_q']}k"
        return f"{c['audio_fmt'].upper()}{q}"
    res = "melhor" if c["video_res"] == "best" else ("4K" if c["video_res"] == "2160" else c["video_res"] + "p")
    return f"{c['video_cont'].upper()} {res}"


def build_args(c, outdir, cookies_file=None):
    a = ["--no-warnings", "--newline", "--windows-filenames", "--no-mtime",
         "--retries", "10", "--fragment-retries", "10", "--concurrent-fragments", "4",
         "-P", outdir]

    if c["playlist"]:
        a += ["--yes-playlist", "-o", "%(playlist_title|Playlist)s/%(playlist_index|0)02d - %(title)s.%(ext)s"]
    else:
        a += ["--no-playlist", "-o", "%(title)s.%(ext)s"]

    if c["kind"] == "thumb":
        a += ["--skip-download", "--write-thumbnail", "--convert-thumbnails", "jpg"]

    elif c["kind"] == "audio":
        fmt, q = c["audio_fmt"], c["audio_q"]
        a += ["-f", "bestaudio/best", "-x", "--audio-format", fmt,
              "--audio-quality", "0" if q == "0" or fmt in ("flac", "wav") else q + "K",
              "--embed-metadata"]
        if c["lyrics_title"]:
            # "Artista - Musica" no titulo vira as tags de artista e titulo
            a += ["--parse-metadata", "title:%(artist)s - %(title)s"]
        if fmt != "wav":
            a += ["--embed-thumbnail"]
            if c["square"]:
                a += ["--convert-thumbnails", "jpg", "--ppa", SQUARE_COVER]

    else:
        r, cont = c["video_res"], c["video_cont"]
        h = "" if r == "best" else f"[height<={r}]"
        if cont == "mp4":
            f = f"bv*{h}[ext=mp4]+ba[ext=m4a]/bv*{h}+ba/b{h}/b"
        elif cont == "webm":
            f = f"bv*{h}[ext=webm]+ba[ext=webm]/bv*{h}+ba/b{h}/b"
        else:
            f = f"bv*{h}+ba/b{h}/b"
        a += ["-f", f, "--merge-output-format", cont, "--embed-metadata", "--embed-chapters"]
        if cont != "webm":
            a += ["--embed-thumbnail"]
        if c["subs"]:
            a += ["--write-subs", "--write-auto-subs", "--sub-langs", "pt.*,pt-BR,en,en-orig",
                  "--convert-subs", "srt", "--embed-subs"]

    if c["kind"] != "thumb":
        if c["sponsorblock"]:
            a += ["--sponsorblock-remove", SB_CATS]
        if c["chapters"]:
            a += ["--split-chapters", "-o",
                  "chapter:%(title)s/%(section_number)02d - %(section_title)s.%(ext)s"]
        if c["trim_start"] or c["trim_end"]:
            a += ["--download-sections", f"*{c['trim_start'] or '0'}-{c['trim_end'] or 'inf'}",
                  "--force-keyframes-at-cuts"]

    if cookies_file:
        a += ["--cookies", cookies_file]
    elif c["browser"]:
        a += ["--cookies-from-browser", c["browser"]]
    return a
