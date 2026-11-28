# Zebra Aplicativo Pirata - motor do PC
# Servidor local em http://127.0.0.1:8765. Serve a interface e tambem atende a
# versao hospedada no GitHub Pages (kevinkeizo.github.io), que conversa com ele
# pelo navegador. Os arquivos caem na pasta downloads/ deste computador.
import json, os, subprocess, sys, threading, time, uuid, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

try:
    import yt_dlp
except ImportError:
    print("yt-dlp nao instalado. Rode o iniciar.bat"); sys.exit(1)
import shutil
# ffmpeg completo (com ffprobe) do sistema e o ideal: SponsorBlock, capitulos e
# capas precisam do ffprobe. O do imageio-ffmpeg e so o plano B.
FFMPEG = os.path.dirname(shutil.which("ffprobe")) if shutil.which("ffprobe") and shutil.which("ffmpeg") else None
FULL_FFMPEG = bool(FFMPEG)
if not FFMPEG:
    try:
        import imageio_ffmpeg
        FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        FFMPEG = None

import core

BASE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(BASE, "downloads")
os.makedirs(DEST, exist_ok=True)
PORT = 8765
JOBS, LOCK = {}, threading.Lock()
ALLOWED = {"https://kevinkeizo.github.io", f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"}
STATIC = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
          "/icon.svg": ("icon.svg", "image/svg+xml"),
          "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json")}


LOGIN_MSG = "O YouTube pediu login. Em Extras, escolha seu navegador em 'Usar login do navegador'."


class Cancelled(Exception):
    pass


def set_job(jid, **kw):
    with LOCK:
        JOBS[jid].update(kw)


def run_job(jid, url, c):
    job = JOBS[jid]

    def hook(d):
        if job.get("cancel"):
            raise Cancelled()
        info = d.get("info_dict") or {}
        upd = {"title": info.get("title") or job["title"]}
        if info.get("playlist_index") and info.get("n_entries"):
            upd["item"] = f"{info['playlist_index']}/{info['n_entries']}"
        if d["status"] == "downloading":
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            upd.update(status="baixando", progress=round(d.get("downloaded_bytes", 0) / tot * 100, 1) if tot else 0,
                       speed=(d.get("_speed_str") or "").strip(), eta=(d.get("_eta_str") or "").strip())
        elif d["status"] == "finished":
            upd.update(status="convertendo", progress=100, speed="", eta="")
        set_job(jid, **upd)

    class Log:
        def debug(self, m): pass
        def info(self, m): pass
        def warning(self, m): pass
        def error(self, m):
            job["errors"].append(str(m).replace("ERROR: ", "")[:300])

    def pphook(d):
        if job.get("cancel"):
            raise Cancelled()
        inf = d.get("info_dict") or {}
        fp = inf.get("filepath")
        if inf.get("title"):
            set_job(jid, title=inf["title"])
        if d["status"] == "started":
            set_job(jid, status="convertendo", step=d.get("postprocessor", ""))
        if fp and d["status"] == "finished":
            with LOCK:
                if fp not in job["files"]:
                    job["files"].append(fp)

    try:
        args = core.build_args(c, DEST) + [core.target(url)]
        parsed = yt_dlp.parse_options(args)
        opts = parsed.ydl_opts
        opts.update(progress_hooks=[hook], postprocessor_hooks=[pphook], quiet=True, noprogress=True, logger=Log())
        if FFMPEG:
            opts["ffmpeg_location"] = FFMPEG
        with yt_dlp.YoutubeDL(opts) as ydl:
            code = ydl.download(parsed.urls)
        with LOCK:
            job["files"] = [f for f in job["files"] if os.path.exists(f)]
        err = job["errors"][-1] if job["errors"] else "Alguns itens falharam."
        if code and ("Sign in" in err or "bot" in err):
            err = LOGIN_MSG
        set_job(jid, status="pronto" if not code else ("parcial" if job["files"] else "erro"),
                progress=100, step="", error="" if not code else err)
    except Cancelled:
        set_job(jid, status="cancelado", step="")
    except Exception as e:
        msg = str(e).replace("ERROR: ", "")
        if "Sign in" in msg or "bot" in msg:
            msg = LOGIN_MSG
        set_job(jid, status="erro", error=msg[:400], step="")


def info(url, search=False):
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": "in_playlist",
            "noplaylist": False}
    q = f"ytsearch12:{url}" if search else core.target(url)
    with yt_dlp.YoutubeDL(opts) as ydl:
        i = ydl.extract_info(q, download=False)
    pick = lambda e: {"title": e.get("title"), "url": e.get("webpage_url") or e.get("url"),
                      "id": e.get("id"), "duration": e.get("duration"),
                      "uploader": e.get("uploader") or e.get("channel"),
                      "thumb": (e.get("thumbnails") or [{}])[-1].get("url") or e.get("thumbnail")}
    if i.get("_type") == "playlist":
        ents = [pick(e) for e in (i.get("entries") or []) if e]
        return {"playlist": not search, "title": i.get("title"), "uploader": i.get("uploader"),
                "count": i.get("playlist_count") or len(ents), "entries": ents[:200],
                "thumb": ents[0]["thumb"] if ents else None}
    r = pick(i)
    r["playlist"] = False
    r["thumb"] = i.get("thumbnail") or r["thumb"]
    return r


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def cors(self):
        o = self.headers.get("Origin")
        if o in ALLOWED:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def send(self, code, body, ctype="application/json"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.cors()
        self.end_headers()
        self.wfile.write(b)

    def j(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False))

    def foreign(self):
        # Bloqueia sites estranhos de mandarem o seu PC baixar coisas.
        o = self.headers.get("Origin")
        return o is not None and o not in ALLOWED

    def do_OPTIONS(self):
        self.send_response(204 if not self.foreign() else 403)
        self.cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in STATIC:
            name, ctype = STATIC[u.path]
            with open(os.path.join(BASE, name), "rb") as f:
                return self.send(200, f.read(), ctype)
        if self.foreign():
            return self.j({"error": "origem bloqueada"}, 403)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/api/ping":
            return self.j({"ok": True, "ytdlp": yt_dlp.version.__version__, "ffmpeg": bool(FFMPEG), "ffprobe": FULL_FFMPEG, "dest": DEST})
        if u.path == "/api/jobs":
            with LOCK:
                return self.j([{k: v for k, v in x.items() if k not in ("cancel", "errors")} for x in list(JOBS.values())[::-1]])
        if u.path in ("/api/info", "/api/search"):
            try:
                return self.j(info(q.get("q", ""), search=u.path == "/api/search"))
            except Exception as e:
                return self.j({"error": str(e).replace("ERROR: ", "")[:300]}, 400)
        self.j({}, 404)

    def do_POST(self):
        if self.foreign():
            return self.j({"error": "origem bloqueada"}, 403)
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or b"{}")
        p = urlparse(self.path).path
        if p == "/api/download":
            urls = [u.strip() for u in str(data.get("urls", "")).splitlines() if u.strip()]
            if not urls:
                return self.j({"error": "Cola um link ou escreve o nome da musica."}, 400)
            c = core.clean(data.get("opts") or {})
            for url in urls:
                jid = uuid.uuid4().hex[:8]
                with LOCK:
                    JOBS[jid] = {"id": jid, "url": url, "title": url, "preset": core.label(c), "kind": c["kind"],
                                 "status": "na fila", "progress": 0, "speed": "", "eta": "", "error": "",
                                 "step": "", "item": "", "files": [], "errors": [], "t": time.time()}
                threading.Thread(target=run_job, args=(jid, url, c), daemon=True).start()
            return self.j({"ok": True, "count": len(urls)})
        if p == "/api/cancel":
            with LOCK:
                if data.get("id") in JOBS:
                    JOBS[data["id"]]["cancel"] = True
            return self.j({"ok": True})
        if p == "/api/open":
            if sys.platform == "win32":
                os.startfile(DEST)
            else:
                subprocess.Popen(["xdg-open", DEST])
            return self.j({"ok": True})
        if p == "/api/reveal":
            files = (JOBS.get(data.get("id")) or {}).get("files") or []
            f = next((x for x in reversed(files) if os.path.exists(x)), None)
            if f and sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(f)])
            elif sys.platform == "win32":
                os.startfile(DEST)
            return self.j({"ok": True})
        if p == "/api/clear":
            with LOCK:
                for k in [k for k, v in JOBS.items() if v["status"] in ("pronto", "parcial", "erro", "cancelado")]:
                    del JOBS[k]
            return self.j({"ok": True})
        if p == "/api/update":
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "yt-dlp"],
                               capture_output=True, text=True)
            return self.j({"ok": r.returncode == 0, "msg": "Atualizado. Feche e abra o iniciar.bat para usar a versao nova."
                           if r.returncode == 0 else r.stderr[-300:]})
        self.j({}, 404)


if __name__ == "__main__":
    print("=" * 58)
    print("  ZEBRA APLICATIVO PIRATA - motor do PC ligado")
    print(f"  Abra: http://localhost:{PORT}")
    print("  ou:   https://kevinkeizo.github.io/zebra-aplicativo-pirata/")
    print(f"  Arquivos em: {DEST}")
    print("  Feche esta janela para desligar.")
    print("=" * 58)
    if "--no-browser" not in sys.argv:
        threading.Timer(1, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
