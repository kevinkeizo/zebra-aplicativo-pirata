# Zebra Aplicativo Pirata - motor da nuvem (roda dentro do GitHub Actions)
# Le o pedido das variaveis de ambiente, baixa com o mesmo core.py do PC e
# deixa tudo em ./saida para o workflow anexar como artifact.
import json, os, sys
import yt_dlp
import core

OUT = os.path.abspath("saida")
os.makedirs(OUT, exist_ok=True)

urls = [u.strip() for u in os.environ.get("ZAP_URLS", "").replace(",http", "\nhttp").splitlines() if u.strip()]
c = core.clean(json.loads(os.environ.get("ZAP_OPTS") or "{}"))
c["browser"] = ""
cookies = "cookies.txt" if os.path.exists("cookies.txt") and os.path.getsize("cookies.txt") > 10 else None

if not urls:
    print("::error::Nenhum link recebido"); sys.exit(1)

titles = []
def pp(d):
    if d["status"] == "finished" and d.get("postprocessor") == "MoveFiles":
        titles.append((d.get("info_dict") or {}).get("title") or "")

# IPs de datacenter levam "Sign in to confirm you're not a bot" com frequencia.
# Tenta clientes diferentes do YouTube antes de desistir.
CLIENTS = [None, "tv,web_safari", "mweb", "tv_simply", "web_embedded", "android_vr"]

fail = 0
for url in urls:
    print(f"::group::{url}  ->  {core.label(c)}")
    ok = False
    for cl in CLIENTS:
        extra = ["--extractor-args", f"youtube:player_client={cl}"] if cl else []
        p = yt_dlp.parse_options(core.build_args(c, OUT, cookies) + extra + [core.target(url)])
        p.ydl_opts["postprocessor_hooks"] = [pp]
        try:
            with yt_dlp.YoutubeDL(p.ydl_opts) as ydl:
                if ydl.download(p.urls) == 0:
                    ok = True
                    print(f"ok com cliente {cl or 'padrao'}")
                    break
        except Exception as e:
            print(f"cliente {cl or 'padrao'} falhou: {str(e)[:200]}")
    if not ok:
        fail += 1
        print("::error::Todos os clientes falharam para " + url)
    print("::endgroup::")

files = [os.path.join(r, f) for r, _, fs in os.walk(OUT) for f in fs]
name = (titles[0] if len(urls) == 1 and titles else f"{len(files)} arquivos") or "download"
name = "".join(ch for ch in name if ch not in '\\/:*?"<>|\r\n')[:90].strip() or "download"
with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a", encoding="utf-8") as f:
    f.write(f"name={name}\ncount={len(files)}\n")
with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a", encoding="utf-8") as f:
    f.write(f"## 🏴‍☠️ {name}\n\n" + "\n".join(f"- `{os.path.relpath(x, OUT)}`" for x in files) + "\n")
print("\n".join(files) or "nenhum arquivo")
if not files:
    print("::error::Nada foi baixado. Se o erro fala em 'Sign in' / 'bot', cadastre o segredo YT_COOKIES (veja o README).")
    sys.exit(1)
