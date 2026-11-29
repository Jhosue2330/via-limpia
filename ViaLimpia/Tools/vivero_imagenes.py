"""
Crea las imágenes de la tienda "Vivero" a partir de las referencias de cada árbol
(referencias/arboles/<n>_<especie>/<especie>_360.jpg): recorta la primera vista y la pone
sobre un fondo de cielo y pasto.

Uso:  blender -b --factory-startup -P ViaLimpia/Tools/vivero_imagenes.py
"""
import glob
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'ViaLimpia', 'Assets', 'Resources', 'ui', 'vivero')
W, H = 512, 320
os.makedirs(OUT, exist_ok=True)

for path in sorted(glob.glob(os.path.join(ROOT, 'referencias', 'arboles', '*', '*_360.jpg'))):
    species = os.path.basename(path).replace('_360.jpg', '')
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    ink = a.min(axis=2) < 0.88
    # Primera vista: el primer grupo ancho de columnas con dibujo.
    cols = ink.sum(axis=0) > 3
    start = None
    x0 = x1 = 0
    gap = 0
    for x in range(w):
        if cols[x]:
            if start is None:
                start = x
            last, gap = x, 0
        elif start is not None:
            gap += 1
            if gap > w // 250:
                if last - start > w // 10:
                    x0, x1 = start, last
                    break
                start = None
    rows = np.where(ink[:, x0:x1 + 1].sum(axis=1) > 3)[0]
    y0, y1 = rows.min(), rows.max()
    crop = a[y0:y1 + 1, x0:x1 + 1]
    ch, cw = crop.shape[:2]

    # Ajustar dentro de 512x320 (suavizado promediando muestras).
    k = min(W * 0.94 / cw, H * 0.94 / ch)
    nw, nh = int(cw * k), int(ch * k)
    small = np.zeros((nh, nw, 3), dtype=np.float32)
    for sy in (0.17, 0.5, 0.83):
        for sx in (0.17, 0.5, 0.83):
            yi = np.minimum(((np.arange(nh) + sy) / k).astype(int), ch - 1)
            xi = np.minimum(((np.arange(nw) + sx) / k).astype(int), cw - 1)
            small += crop[yi][:, xi]
    small /= 9.0

    canvas = np.ones((H, W, 3), dtype=np.float32)
    ox, oy = (W - nw) // 2, int(H * 0.035)
    canvas[oy:oy + nh, ox:ox + nw] = small

    # Fondo: pasto abajo y cielo arriba (se multiplica, así el árbol conserva sus colores).
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None]           # 0 = abajo
    sky = np.array([0.74, 0.88, 1.0]) * t[:, :, None] + np.array([0.95, 0.98, 1.0]) * (1 - t[:, :, None])
    bg = np.repeat(sky, W, axis=1).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    hill = yy < (H * 0.13 + np.sin(xx / W * np.pi) * H * 0.07)
    bg[hill] = (0.74, 0.89, 0.55)
    rgb = canvas * bg
    # En el pasto solo se pinta donde el fondo era blanco, para no teñir los troncos.
    white = np.clip((canvas.min(axis=2) - 0.82) / 0.14, 0, 1)[:, :, None]
    rgb[hill] = (canvas * (1 - white) + bg * white)[hill]
    out = np.dstack([rgb, np.ones((H, W), dtype=np.float32)]).astype(np.float32)

    res = bpy.data.images.new('v_' + species, W, H, alpha=True)
    res.pixels.foreach_set(out.ravel())
    res.filepath_raw = os.path.join(OUT, species + '.png')
    res.file_format = 'PNG'
    res.save()
    print('[VIVERO]', species, cw, ch)
