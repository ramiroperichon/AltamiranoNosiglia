"""Temporal: busca videos con licencia libre en Wikimedia Commons y genera hojas de fotogramas."""
import json, os, re, subprocess, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw

UA = "AltamiranoNosigliaSite/1.0 (https://github.com/ramiroperichon/AltamiranoNosiglia)"
API = "https://commons.wikimedia.org/w/api.php"
OUT = "video-candidatas"
CONSULTAS = [
  "Iguazu Falls", "Perito Moreno Glacier", "Patagonia drone", "Bariloche", "Nahuel Huapi",
  "Fitz Roy timelapse", "Andes aerial", "Argentina drone", "Quebrada de Humahuaca", "Torres del Paine timelapse",
  "Mendoza Argentina", "Salta Argentina", "aerial lake mountains 4K", "waterfall 4K", "mountains timelapse 4K"
]
LIC_OK = re.compile(r"^(cc0|public domain|pd|cc[ -]by(-sa)?[ -]\d)", re.I)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            print("reintento", e); time.sleep(3 + 3 * i)
    return {}

limpiar = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h or "")).strip()
os.makedirs(OUT, exist_ok=True)
vistos, cands = set(), []
for q in CONSULTAS:
    p = {"action": "query", "format": "json", "generator": "search",
         "gsrsearch": f"{q} filetype:video filew:>1900", "gsrnamespace": 6, "gsrlimit": 15,
         "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata|mediatype"}
    pages = sorted(get(API + "?" + urllib.parse.urlencode(p)).get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99))
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
        if pg["title"] in vistos or not LIC_OK.match(lic.strip()): continue
        if ii.get("width", 0) < 1900 or ii.get("width", 0) < ii.get("height", 1): continue
        dur = float(ii.get("duration") or 0)
        if dur and dur < 8: continue
        vistos.add(pg["title"])
        m = ii.get("extmetadata", {})
        cands.append({"titulo": pg["title"], "consulta": q, "ancho": ii["width"], "alto": ii["height"], "duracion": dur,
                      "bytes": ii.get("size"), "licencia": lic, "licenciaUrl": m.get("LicenseUrl", {}).get("value", ""),
                      "autor": limpiar(m.get("Artist", {}).get("value", "")), "url": ii["url"], "pagina": ii.get("descriptionurl")})
    time.sleep(1)
print(len(cands), "candidatos")

# Hojas de fotogramas (6 cuadros por video) leyendo el original por HTTP
for i, c in enumerate(cands[:45]):
    d = c["duracion"] or 30
    cuadros = []
    for k in range(6):
        t = d * (k + 0.5) / 6
        f = f"/tmp/f{i}_{k}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-user_agent", UA, "-ss", f"{t:.2f}", "-i", c["url"],
                        "-frames:v", "1", "-vf", "scale=320:-2", f], timeout=120)
        if os.path.exists(f): cuadros.append(Image.open(f).convert("RGB"))
    if not cuadros: continue
    h = cuadros[0].height
    hoja = Image.new("RGB", (320 * 3, (h + 4) * 2 + 24), "white")
    for k, im in enumerate(cuadros):
        hoja.paste(im.resize((320, h)), ((k % 3) * 320, 24 + (k // 3) * (h + 4)))
    ImageDraw.Draw(hoja).text((4, 4), f"v{i}: {c['titulo'][5:80]} | {c['ancho']}x{c['alto']} {c['duracion']:.0f}s | {c['licencia']}", fill="black")
    hoja.save(f"{OUT}/v{i}.jpg", quality=78)
    c["hoja"] = f"v{i}.jpg"
    print("hoja", i, c["titulo"])

json.dump(cands, open(f"{OUT}/candidatos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
