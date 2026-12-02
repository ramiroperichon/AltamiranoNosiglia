"""Temporal: descarga una versión liviana de los videos preseleccionados y arma hojas de 8 fotogramas."""
import json, os, subprocess, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw
UA = "AltamiranoNosigliaSite/1.0 (https://github.com/ramiroperichon/AltamiranoNosiglia)"
OUT = "video-candidatas"
SEL = json.load(open(".github/video/preseleccion.json", encoding="utf-8"))
todos = {c["titulo"]: c for c in json.load(open(f"{OUT}/candidatos.json", encoding="utf-8"))}

def bajar(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
                f.write(r.read())
            return True
        except Exception as e:
            print("  fallo", url[-60:], e); time.sleep(5 + 5 * i)
    return False

for n, titulo in enumerate(SEL):
    c = todos[titulo]
    orig = c["url"]
    nombre = orig.rsplit("/", 1)[1]
    ruta = orig.split("/wikipedia/commons/")[1].rsplit("/", 1)[0]
    base = f"https://upload.wikimedia.org/wikipedia/commons/transcoded/{ruta}/{nombre}/{nombre}"
    dest = f"/tmp/p{n}.webm"
    ok = any(bajar(f"{base}.{q}", dest) for q in ("360p.vp9.webm", "480p.vp9.webm", "360p.webm", "480p.webm"))
    if not ok and (c["bytes"] or 0) < 80e6:
        ok = bajar(orig, dest)
    if not ok:
        print("sin video", titulo); continue
    d = c["duracion"] or 20
    cuadros = []
    for k in range(8):
        f = f"/tmp/q{n}_{k}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{d * (k + 0.5) / 8:.2f}", "-i", dest, "-frames:v", "1", "-vf", "scale=320:180:force_original_aspect_ratio=increase,crop=320:180", f])
        if os.path.exists(f): cuadros.append(Image.open(f).convert("RGB"))
    hoja = Image.new("RGB", (320 * 4, 184 * 2 + 24), "white")
    for k, im in enumerate(cuadros):
        hoja.paste(im, ((k % 4) * 320, 24 + (k // 4) * 184))
    ImageDraw.Draw(hoja).text((4, 4), f"s{n}: {titulo[5:90]} | {c['ancho']}x{c['alto']} {d:.0f}s | {c['licencia']} | {c['autor'][:30]}", fill="black")
    hoja.save(f"{OUT}/s{n}.jpg", quality=80)
    print("ok", n, titulo)
    time.sleep(2)
