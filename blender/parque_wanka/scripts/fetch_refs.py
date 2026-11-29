#!/usr/bin/env python3
"""Fetch genuine Huancayo reference photos from Wikimedia Commons and write FUENTES.md."""
import json
import os
import urllib.parse
import urllib.request

REF_DIR = "/home/alejandro/.gemini/antigravity/scratch/parque_wanka/references"
os.makedirs(REF_DIR, exist_ok=True)

# Remove off-topic photo from earlier search if present
bad_file = os.path.join(REF_DIR, "huancayo_centro_01.jpg")
if os.path.exists(bad_file):
    os.remove(bad_file)

UA = "ParqueWankaRefBot/1.0 (Educational 3D Art Reference Research)"

def wiki_search_images(query, limit=6):
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
        "iiurlwidth": 1280,
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    out = []
    for _, p in pages.items():
        title = p.get("title", "")
        ii = (p.get("imageinfo") or [{}])[0]
        mime = ii.get("mime", "")
        if mime in ("image/jpeg", "image/png"):
            out.append({
                "title": title,
                "thumb": ii.get("thumburl") or ii.get("url"),
                "page": f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                "w": ii.get("width", 0),
                "h": ii.get("height", 0),
            })
    return out

def download_first(query, out_name, must_contain=(), exclude=()):
    results = wiki_search_images(query, limit=10)
    for r in results:
        t = r["title"].lower()
        if any(ex in t for ex in exclude):
            continue
        if must_contain and not any(mc in t for mc in must_contain):
            continue
        if r["w"] < 600:
            continue
        dest = os.path.join(REF_DIR, out_name)
        try:
            req = urllib.request.Request(r["thumb"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            print(f"OK {out_name} <- {r['title']} ({len(data)//1024} KB)")
            return r
        except Exception as e:
            print(f"Skip {r['title']}: {e}")
    print(f"WARN no match for {out_name} ({query})")
    return None

sources = []
# Keep verified existing photos
existing_meta = [
    ("plaza_constitucion_01.jpg", "Plaza de la Constitución, Huancayo (árboles, edificios y vía urbana)",
     "https://commons.wikimedia.org/w/index.php?search=Plaza+Constitucion+Huancayo&title=Special:MediaSearch&type=image"),
    ("plaza_constitucion_02.jpg", "Plaza de la Constitución, Huancayo (bancas de hierro y madera, faroles coloniales, piso de laja y borde terracota, arcos, banderines, casonas de teja y Catedral)",
     "https://commons.wikimedia.org/w/index.php?search=Plaza+Constitucion+Huancayo&title=Special:MediaSearch&type=image"),
    ("huaytapallana_01.jpg", "Nevado Huaytapallana desde el Valle del Mantaro y Huancayo (capas de cerros, cordillera y cumbres nevadas)",
     "https://commons.wikimedia.org/w/index.php?search=Nevado+Huaytapallana+Huancayo&title=Special:MediaSearch&type=image"),
    ("huaytapallana_02.jpg", "Cordillera y Nevado Huaytapallana, Junín, Perú",
     "https://commons.wikimedia.org/w/index.php?search=Huaytapallana&title=Special:MediaSearch&type=image"),
    ("identidad_wanka_01.jpg", "Parque de la Identidad Wanka y arquitectura urbana de ladrillo al fondo, Huancayo",
     "https://commons.wikimedia.org/w/index.php?search=Parque+Identidad+Wanka+Huancayo&title=Special:MediaSearch&type=image"),
    ("identidad_wanka_02.jpg", "Parque de la Identidad Wanka, detalles de piedra y arte wanka, Huancayo",
     "https://commons.wikimedia.org/w/index.php?search=Parque+Identidad+Wanka+Huancayo&title=Special:MediaSearch&type=image"),
]
for fname, desc, url in existing_meta:
    if os.path.exists(os.path.join(REF_DIR, fname)):
        sources.append((fname, desc, url))

new_queries = [
    ("plaza_pileta_03.jpg", "Plaza Constitucion Huancayo pileta OR fuente OR catedral",
     ("huancayo", "constitucion", "plaza"), ("oxapampa", "mapa", "map", "escudo"),
     "Plaza de la Constitución de Huancayo: vista abierta de la plaza, pileta y entorno urbano"),
    ("jiron_real_huancayo_01.jpg", "Calle Real Huancayo OR Jiron Real Huancayo",
     ("huancayo", "real", "calle"), ("oxapampa", "mapa", "map"),
     "Calle / Jirón Real en el centro de Huancayo: casonas coloniales, balcones y comercio urbano"),
    ("huancayo_ciudad_01.jpg", "Huancayo Peru ciudad vista casas",
     ("huancayo",), ("oxapampa", "mapa", "map", "escudo", "flag"),
     "Vista urbana de Huancayo: casas de ladrillo expuesto, techos de teja, tanques de agua y cerros"),
    ("huancayo_letras_01.jpg", "Huancayo letras OR Parque Huancayo cartel",
     ("huancayo",), ("oxapampa", "mapa", "map", "escudo"),
     "Referencia de espacio público y señalética en Huancayo"),
]

for fname, q, inc, exc, desc in new_queries:
    r = download_first(q, fname, must_contain=inc, exclude=exc)
    if r:
        sources.append((fname, f"{desc} ({r['title']})", r["page"]))

# Write clean FUENTES.md
md_lines = [
    "# Fuentes de Referencia Visual — Mi Parque Wanka (Huancayo, Perú)",
    "",
    "Todas las imágenes guardadas en `references/` se utilizan **exclusivamente como referencia visual**",
    "(proporciones, paleta cromática, tipologías arquitectónicas y paisaje andino).",
    "Ninguna fotografía se utiliza como textura ni se han descargado modelos 3D o HDRI externos.",
    "",
    "## Referencias descargadas de internet (Wikimedia Commons)",
    "",
    "| Archivo local | Descripción | Enlace fuente |",
    "|---|---|---|",
]
for fname, desc, url in sources:
    md_lines.append(f"| `{fname}` | {desc} | {url} |")

md_lines.extend([
    "",
    "## Referencias locales del proyecto (solo lectura)",
    "",
    "- **Catedral de Huancayo 3D**: `/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/` (`catedral_huancayo.blend`, scripts y renders).",
    "- **Árboles nativos del Perú (8 especies × 5 etapas + vistas 360°)**: `/home/alejandro/Documentos/Piru_Ciudad_Limpia/referencias/arboles/` (`cantuta`, `molle`, `aliso`, `quishuar`, `chachacomo`, `tara`, `quenua`, `puya`).",
    "",
])

with open(os.path.join(REF_DIR, "FUENTES.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))
print("Wrote FUENTES.md cleanly.")
