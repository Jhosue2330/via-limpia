"""Fase 4: 6 Casas de Ladrillo, 8 Casas Andinas Coloniales, 6 Edificios Modernos y 3 Vehículos."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh

from config import (
    BLEND_PATH,
    MAT_VIDRIO_VENTANA,
    MAT_FOCO,
    BUDGETS,
)
from geo_core import (
    ensure_collections,
    add_box,
    add_box_z0,
    add_frustum,
    add_lathe,
    add_gable_roof_solid,
    finalize_game_mesh,
    count_eval_tris,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


# ---------------------------------------------------------------------------
# Helpers arquitectónicos comunes (fachada principal en Y = 0 mirando a -Y,
# cuerpo de Y = 0 hacia +Y = depth, pivote en (0, 0, 0))
# ---------------------------------------------------------------------------

def _add_window_unit(bm, cx, y_wall, cz, w, h, mat_frame, mat_glass, mat_sill=None,
                     mullions=1, facing_y=-1.0):
    """Ventana arquitectónica con marco, alféizar, parteluz y vidrio Mat_Vidrio_Ventana."""
    s = facing_y  # -1 para fachada frontal (-Y), +1 para posterior (+Y)
    # Vidrio ligeramente sobresaliente respecto al plano del muro para 0 z-fighting
    add_box(bm, (cx, y_wall + s * 0.04, cz), (w - 0.14, 0.06, h - 0.14), mat_idx=mat_glass)
    # Marco perimetral (4 listones)
    ft = 0.08
    fd = 0.14
    add_box(bm, (cx - w * 0.5 + ft * 0.5, y_wall + s * 0.06, cz), (ft, fd, h), mat_idx=mat_frame)
    add_box(bm, (cx + w * 0.5 - ft * 0.5, y_wall + s * 0.06, cz), (ft, fd, h), mat_idx=mat_frame)
    add_box(bm, (cx, y_wall + s * 0.06, cz + h * 0.5 - ft * 0.5), (w, fd, ft), mat_idx=mat_frame)
    add_box(bm, (cx, y_wall + s * 0.06, cz - h * 0.5 + ft * 0.5), (w, fd, ft), mat_idx=mat_frame)
    # Parteluces
    if mullions >= 1:
        add_box(bm, (cx, y_wall + s * 0.07, cz), (0.045, 0.08, h - 0.14), mat_idx=mat_frame)
    if mullions >= 2:
        add_box(bm, (cx, y_wall + s * 0.07, cz + h * 0.10), (w - 0.14, 0.08, 0.045), mat_idx=mat_frame)
    # Alféizar y dintel
    if mat_sill is not None:
        add_box(bm, (cx, y_wall + s * 0.11, cz - h * 0.5 - 0.04), (w + 0.14, 0.22, 0.09), mat_idx=mat_sill)
        add_box(bm, (cx, y_wall + s * 0.08, cz + h * 0.5 + 0.05), (w + 0.10, 0.18, 0.10), mat_idx=mat_sill)


def _add_side_windows(bm, x_wall, y_positions, cz, w, h, mat_frame, mat_glass, side_sign=1.0):
    """Ventanas en muros laterales (±X) para que las casas se vean completas en 360°."""
    for cy in y_positions:
        add_box(bm, (x_wall + side_sign * 0.04, cy, cz), (0.06, w - 0.12, h - 0.12), mat_idx=mat_glass)
        add_box(bm, (x_wall + side_sign * 0.06, cy - w * 0.5 + 0.04, cz), (0.12, 0.08, h), mat_idx=mat_frame)
        add_box(bm, (x_wall + side_sign * 0.06, cy + w * 0.5 - 0.04, cz), (0.12, 0.08, h), mat_idx=mat_frame)
        add_box(bm, (x_wall + side_sign * 0.06, cy, cz + h * 0.5 - 0.04), (0.12, w, 0.08), mat_idx=mat_frame)
        add_box(bm, (x_wall + side_sign * 0.06, cy, cz - h * 0.5 + 0.04), (0.12, w, 0.08), mat_idx=mat_frame)


def _add_water_tank(bm, cx, cy, z0, mat_tank, mat_stand, radius=0.56, height=1.22):
    """Icónico tanque de agua azul de azotea en Huancayo sobre base de concreto."""
    # Base de apoyo
    add_box_z0(bm, cx, cy, z0, radius * 1.9, radius * 1.9, 0.35, mat_idx=mat_stand)
    # Cuerpo del tanque (perfil torneado 100 % quads)
    prof = [
        (radius, 0.0),
        (radius, height * 0.72),
        (radius * 0.80, height * 0.88),
        (radius * 0.32, height * 0.92),
        (radius * 0.34, height),
    ]
    add_lathe(bm, (cx, cy, z0 + 0.35), prof, segs=10, mat_idx=mat_tank, cap_bot=False, cap_top=True, smooth=True)


# ---------------------------------------------------------------------------
# 1. CASAS DE LADRILLO (6 variantes, 2-3 pisos, 6.5-9 m ancho, 8-10 m fondo, <= 8,000 tris)
# ---------------------------------------------------------------------------

BRICK_SPECS = [
    # (idx, width, depth, floors, brick_mat, ground_stucco, has_calamina, balc_floors, tank_pos, accent_mat)
    (1, 6.8,  8.4, 2, "Mat_Ladrillo_Rojo",    "Mat_Estuco_Crema",    False, [1],    (-1.6, 5.2), "Mat_Wanka_Azul"),
    (2, 7.6,  9.0, 3, "Mat_Ladrillo_Naranja", "Mat_Estuco_Celeste",  False, [1, 2], ( 1.9, 6.0), "Mat_Wanka_Rojo"),
    (3, 8.2,  9.4, 2, "Mat_Ladrillo_Rojo",    "Mat_Concreto_Gris",   True,  [1],    (-2.2, 6.6), "Mat_Wanka_Dorado"),
    (4, 7.2,  8.6, 3, "Mat_Ladrillo_Rojo",    "Mat_Estuco_Amarillo", False, [2],    ( 1.5, 5.5), "Mat_Wanka_Esmeralda"),
    (5, 8.8,  9.8, 3, "Mat_Ladrillo_Naranja", "Mat_Estuco_Salvia",   True,  [1, 2], (-2.4, 6.8), "Mat_Wanka_Naranja"),
    (6, 6.6,  8.2, 2, "Mat_Ladrillo_Naranja", "Mat_Estuco_Marfil",   False, [1],    ( 1.6, 4.8), "Mat_Wanka_Turquesa"),
]


def build_casa_ladrillo(spec, mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    idx, w, d, floors, m_brick, m_gf, has_calamina, balc_floors, tank_xy, m_accent = spec
    name = f"Casa_Ladrillo_{idx:02d}"
    bm = bmesh.new()
    # 0: ladrillo, 1: concreto, 2: estuco planta baja, 3: vidrio, 4: hierro/marcos,
    # 5: madera puerta, 6: tanque azul, 7: calamina, 8: color toldo/letrero genérico
    mat_list = [
        mats[m_brick],
        mats["Mat_Concreto_Gris"],
        mats[m_gf],
        mats[MAT_VIDRIO_VENTANA],
        mats["Mat_Hierro_Forjado"],
        mats["Mat_Madera_Balcon"],
        mats["Mat_Tanque_Azul"],
        mats["Mat_Calamina"],
        mats[m_accent],
    ]

    fh = 2.95
    total_h = floors * fh
    cy = d * 0.5

    # Volumen planta baja (tarrajeada en cemento/estuco pastel)
    add_box_z0(bm, 0.0, cy, 0.0, w, d, fh, mat_idx=2, skip_bottom=True)
    # Volúmenes pisos superiores (ladrillo expuesto típico de Huancayo)
    if floors > 1:
        add_box_z0(bm, 0.0, cy, fh, w, d, (floors - 1) * fh, mat_idx=0, skip_bottom=True)

    # Estructura de concreto armado visible: columnas en esquinas/centro y losas entre pisos
    for f in range(1, floors + 1):
        add_box(bm, (0.0, cy, f * fh), (w + 0.10, d + 0.10, 0.22), mat_idx=1)
    for sx in (-1.0, 0.0, 1.0):
        px = sx * (w * 0.5 - 0.14) if sx != 0 else 0.0
        if sx == 0 and w < 7.5:
            continue
        add_box_z0(bm, px, 0.02, 0.0, 0.28, 0.22, total_h, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_box_z0(bm, sx * (w * 0.5 - 0.14), d - 0.06, 0.0, 0.28, 0.22, total_h, mat_idx=1)

    # Planta baja fachada (-Y): portón comercial / enrollable + puerta de vivienda + letrero genérico sin marcas
    # Puerta de vivienda a la izquierda
    door_x = -w * 0.30
    add_box_z0(bm, door_x, -0.05, 0.05, 1.15, 0.14, 2.25, mat_idx=5)
    add_box_z0(bm, door_x, -0.09, 0.0, 1.32, 0.22, 0.08, mat_idx=1)
    # Tienda o cochera a la derecha con cortina metálica o vitrina
    shop_x = w * 0.16
    shop_w = w * 0.44
    if idx % 2 == 1:
        # Vitrina comercial + toldo alegre genérico
        add_box_z0(bm, shop_x, -0.04, 0.20, shop_w, 0.10, 2.05, mat_idx=3)
        add_box_z0(bm, shop_x, -0.07, 0.0, shop_w + 0.16, 0.20, 0.22, mat_idx=1)
        # Toldo inclinado colorido
        add_box(bm, (shop_x, -0.42, 2.42), (shop_w + 0.25, 0.85, 0.08), mat_idx=8, rot_euler=(0.35, 0, 0))
    else:
        # Portón metálico acanalado + friso de letrero genérico
        add_box_z0(bm, shop_x, -0.05, 0.05, shop_w, 0.12, 2.20, mat_idx=7)
        add_box(bm, (shop_x, -0.10, 2.52), (shop_w + 0.16, 0.10, 0.34), mat_idx=8)

    # Ventanas y balcones en pisos superiores (fachada -Y)
    n_win = 3 if w >= 7.8 else 2
    xs = [(-w * 0.32 + i * (w * 0.64 / (n_win - 1))) for i in range(n_win)]
    for f in range(1, floors):
        z_floor = f * fh
        z_win = z_floor + 1.48
        for wx in xs:
            _add_window_unit(bm, wx, 0.0, z_win, 1.38, 1.35, mat_frame=4, mat_glass=3, mat_sill=1, mullions=1)
        if f in balc_floors:
            bw = w * 0.78
            # Losa volada del balcón
            add_box(bm, (0.0, -0.45, z_floor + 0.06), (bw, 0.90, 0.16), mat_idx=1)
            # Baranda de fierro (pasamanos + parantes + barrotes)
            add_box(bm, (0.0, -0.84, z_floor + 1.02), (bw, 0.05, 0.05), mat_idx=4)
            add_box(bm, (0.0, -0.84, z_floor + 0.56), (bw, 0.04, 0.04), mat_idx=4)
            n_posts = max(4, int(bw / 0.85) + 1)
            for p_i in range(n_posts):
                px = -bw * 0.48 + p_i * (bw * 0.96 / (n_posts - 1))
                add_box_z0(bm, px, -0.84, z_floor + 0.14, 0.04, 0.04, 0.90, mat_idx=4)
            for s_side in (-1.0, 1.0):
                add_box(bm, (s_side * bw * 0.49, -0.42, z_floor + 1.02), (0.05, 0.86, 0.05), mat_idx=4)

        # Ventanas laterales simples
        _add_side_windows(bm, -w * 0.5, [d * 0.35, d * 0.70], z_win, 1.10, 1.10, 4, 3, side_sign=-1.0)
        _add_side_windows(bm,  w * 0.5, [d * 0.35, d * 0.70], z_win, 1.10, 1.10, 4, 3, side_sign= 1.0)

    # Azotea: parapeto de ladrillo, caja de escalera, fierros de techo y TANQUE DE AGUA AZUL
    par_h = 0.85
    add_box_z0(bm, 0.0, 0.12, total_h, w, 0.24, par_h, mat_idx=0)
    add_box_z0(bm, 0.0, d - 0.12, total_h, w, 0.24, par_h, mat_idx=0)
    add_box_z0(bm, -w * 0.5 + 0.12, cy, total_h, 0.24, d - 0.48, par_h, mat_idx=0)
    add_box_z0(bm,  w * 0.5 - 0.12, cy, total_h, 0.24, d - 0.48, par_h, mat_idx=0)

    # Caja de escalera en la parte trasera
    stair_x = -tank_xy[0] * 0.85
    add_box_z0(bm, stair_x, d - 2.1, total_h, 2.4, 2.8, 2.35, mat_idx=0)
    add_box(bm, (stair_x, d - 2.1, total_h + 2.40), (2.6, 3.0, 0.16), mat_idx=1)

    # Tanque de agua azul característico
    _add_water_tank(bm, tank_xy[0], tank_xy[1], total_h, mat_tank=6, mat_stand=1)

    # Techo inclinado de calamina opcional sobre mitad delantera o fierros de construcción en esquinas
    if has_calamina:
        add_box(bm, (0.0, d * 0.28, total_h + 1.15), (w + 0.30, d * 0.52, 0.10),
                mat_idx=7, rot_euler=(0.20, 0, 0))
        for sx in (-1.0, 1.0):
            add_box_z0(bm, sx * (w * 0.44), 0.35, total_h, 0.14, 0.14, 0.90, mat_idx=1)
            add_box_z0(bm, sx * (w * 0.44), d * 0.48, total_h, 0.14, 0.14, 1.45, mat_idx=1)
    else:
        # Columnitas / arranques cortos en las 4 esquinas (rasgo muy típico de casas de ladrillo andinas)
        for sx in (-1.0, 1.0):
            for sy in (0.18, d - 0.18):
                add_box_z0(bm, sx * (w * 0.46), sy, total_h + par_h, 0.08, 0.08, 0.55, mat_idx=4)

    obj = finalize_game_mesh(
        name, bm, mat_list, col_name,
        location=location, budget=BUDGETS["casa_ladrillo"]
    )
    print(f"[CIUDAD] {name}: {count_eval_tris(obj)} tris (max {BUDGETS['casa_ladrillo']})")
    return obj


# ---------------------------------------------------------------------------
# 2. CASAS ANDINAS COLONIALES (8 variantes, 3-4 pisos x 3m, 6-10 m ancho, 7 m fondo, <= 10,000 tris)
# ---------------------------------------------------------------------------

ANDINA_SPECS = [
    # (idx, width, floors, wall_mat, roof_mat, balc_style)
    # balc_style: "corrido", "cajon", "mixto"
    (1,  6.4, 3, "Mat_Estuco_Crema",    "Mat_Teja_Arcilla", "corrido"),
    (2,  7.6, 3, "Mat_Estuco_Ocre",     "Mat_Teja_Arcilla", "cajon"),
    (3,  8.8, 4, "Mat_Estuco_Celeste",  "Mat_Teja_Oscura",  "mixto"),
    (4,  7.0, 3, "Mat_Estuco_Rosa",     "Mat_Teja_Arcilla", "corrido"),
    (5,  9.6, 4, "Mat_Estuco_Amarillo", "Mat_Teja_Arcilla", "mixto"),
    (6,  6.8, 3, "Mat_Estuco_Salvia",   "Mat_Teja_Oscura",  "cajon"),
    (7,  8.2, 4, "Mat_Estuco_Coral",    "Mat_Teja_Arcilla", "corrido"),
    (8,  9.2, 3, "Mat_Estuco_Marfil",   "Mat_Teja_Oscura",  "mixto"),
]


def _add_colonial_open_balcony(bm, cx, z_floor, width, mat_wood, mat_roof=None):
    """Balcón corrido colonial de madera con ménsulas, piso y balaustrada."""
    depth = 0.92
    # Piso de madera en voladizo
    add_box(bm, (cx, -depth * 0.5, z_floor + 0.06), (width, depth, 0.14), mat_idx=mat_wood)
    # Ménsulas talladas bajo el balcón
    n_corb = max(3, int(width / 1.4) + 1)
    for i in range(n_corb):
        mx = cx - width * 0.44 + i * (width * 0.88 / (n_corb - 1))
        add_box(bm, (mx, -depth * 0.45, z_floor - 0.18), (0.14, depth * 0.85, 0.34), mat_idx=mat_wood)
    # Pasamanos y zócalo inferior de baranda
    add_box(bm, (cx, -depth + 0.06, z_floor + 1.02), (width, 0.10, 0.08), mat_idx=mat_wood)
    add_box(bm, (cx, -depth + 0.06, z_floor + 0.24), (width, 0.08, 0.12), mat_idx=mat_wood)
    # Balaustres de madera
    n_bal = max(5, int(width / 0.42))
    for i in range(n_bal):
        bx = cx - width * 0.46 + i * (width * 0.92 / (n_bal - 1))
        add_box_z0(bm, bx, -depth + 0.06, z_floor + 0.28, 0.065, 0.065, 0.72, mat_idx=mat_wood)
    # Barandas laterales
    for sx in (-1.0, 1.0):
        add_box(bm, (cx + sx * (width * 0.5 - 0.05), -depth * 0.5, z_floor + 1.02), (0.08, depth, 0.08), mat_idx=mat_wood)
        add_box_z0(bm, cx + sx * (width * 0.5 - 0.05), -depth + 0.06, z_floor + 0.12, 0.10, 0.10, 0.96, mat_idx=mat_wood)


def _add_colonial_box_balcony(bm, cx, z_floor, width, mat_wood, mat_glass, mat_roof):
    """Balcón colonial de cajón cerrado de madera tallada con ventanas y tejadillo."""
    depth = 0.88
    h = 2.42
    # Base y ménsulas
    add_box(bm, (cx, -depth * 0.5, z_floor + 0.08), (width + 0.12, depth + 0.08, 0.18), mat_idx=mat_wood)
    for sx in (-0.42, 0.0, 0.42):
        add_box(bm, (cx + sx * width, -depth * 0.45, z_floor - 0.20), (0.16, depth * 0.82, 0.38), mat_idx=mat_wood)
    # Antepecho ciego tallado inferior (z_floor + 0.16 .. 1.04)
    add_box_z0(bm, cx, -depth * 0.5, z_floor + 0.16, width, depth, 0.88, mat_idx=mat_wood)
    # Franja acristalada superior con madera y vidrio Mat_Vidrio_Ventana
    add_box_z0(bm, cx, -depth * 0.5, z_floor + 1.04, width - 0.08, depth - 0.08, 1.24, mat_idx=mat_glass)
    # Columnillas de madera al frente y esquinas
    n_col = max(3, int(width / 0.85) + 1)
    for i in range(n_col):
        px = cx - width * 0.48 + i * (width * 0.96 / (n_col - 1))
        add_box_z0(bm, px, -depth + 0.04, z_floor + 1.04, 0.11, 0.12, 1.26, mat_idx=mat_wood)
    # Friso superior y tejadillo inclinado de teja
    add_box_z0(bm, cx, -depth * 0.5, z_floor + 2.28, width + 0.16, depth + 0.14, 0.18, mat_idx=mat_wood)
    add_box(bm, (cx, -depth * 0.55, z_floor + h + 0.12), (width + 0.36, depth + 0.36, 0.12),
            mat_idx=mat_roof, rot_euler=(0.28, 0, 0))


def build_casa_andina(spec, mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    idx, w, floors, m_wall, m_roof, balc_style = spec
    name = f"Casa_Andina_{idx:02d}"
    bm = bmesh.new()
    # 0: estuco pastel, 1: zócalo piedra, 2: cornisa blanca, 3: madera balcón/puertas,
    # 4: teja arcilla, 5: vidrio ventana
    mat_list = [
        mats[m_wall],
        mats["Mat_Zocalo_Piedra"],
        mats["Mat_Cornisa_Blanca"],
        mats["Mat_Madera_Balcon"],
        mats[m_roof],
        mats[MAT_VIDRIO_VENTANA],
    ]

    d = 7.0
    fh = 3.0
    total_h = floors * fh
    cy = d * 0.5

    # Cuerpo principal de la casona (Y = 0..7.0 m)
    add_box_z0(bm, 0.0, cy, 0.0, w, d, total_h, mat_idx=0, skip_bottom=True)

    # Zócalo de piedra andina (z = 0..0.95 m) en fachada y costados
    add_box_z0(bm, 0.0, cy, 0.0, w + 0.10, d + 0.10, 0.95, mat_idx=1, skip_bottom=True)
    add_box(bm, (0.0, cy, 0.98), (w + 0.16, d + 0.16, 0.10), mat_idx=2)

    # Molduras entre pisos y cornisa colonial principal
    for f in range(1, floors):
        add_box(bm, (0.0, -0.05, f * fh), (w + 0.16, 0.16, 0.14), mat_idx=2)
    add_box(bm, (0.0, cy, total_h - 0.12), (w + 0.26, d + 0.26, 0.24), mat_idx=2)
    add_box(bm, (0.0, cy, total_h + 0.04), (w + 0.40, d + 0.40, 0.12), mat_idx=2)

    # Planta baja: portón colonial tallado en el centro + ventanas laterales con rejas/postigos
    add_box_z0(bm, 0.0, -0.06, 0.04, 1.75, 0.18, 2.45, mat_idx=3)
    # Pilastras y dintel del portón
    for sx in (-1.0, 1.0):
        add_box_z0(bm, sx * 0.98, -0.10, 0.0, 0.22, 0.22, 2.55, mat_idx=2)
    add_box(bm, (0.0, -0.12, 2.60), (2.25, 0.26, 0.22), mat_idx=2)

    # Ventanas planta baja flanqueando el portón
    if w >= 7.0:
        for sx in (-1.0, 1.0):
            wx = sx * (w * 0.34)
            _add_window_unit(bm, wx, 0.0, 1.62, 1.25, 1.48, mat_frame=3, mat_glass=5, mat_sill=2, mullions=2)

    # Pisos superiores (1 .. floors-1): ventanas coloniales + balcones de madera
    n_bays = 3 if w >= 7.6 else 2
    xs = [(-w * 0.32 + i * (w * 0.64 / (n_bays - 1))) for i in range(n_bays)]

    for f in range(1, floors):
        zf = f * fh
        z_win = zf + 1.50
        for wx in xs:
            _add_window_unit(bm, wx, 0.0, z_win, 1.22, 1.68, mat_frame=3, mat_glass=5, mat_sill=2, mullions=2)

        # Balcón de madera según estilo y piso
        if balc_style == "corrido":
            if f == 1 or (floors == 4 and f == 2):
                _add_colonial_open_balcony(bm, 0.0, zf, w * 0.84, mat_wood=3)
            else:
                for wx in xs:
                    _add_colonial_open_balcony(bm, wx, zf, 1.65, mat_wood=3)
        elif balc_style == "cajon":
            if f == 1:
                _add_colonial_box_balcony(bm, 0.0, zf, min(w * 0.56, 3.6), mat_wood=3, mat_glass=5, mat_roof=4)
            else:
                _add_colonial_open_balcony(bm, 0.0, zf, w * 0.78, mat_wood=3)
        else:  # mixto
            if f == 1:
                _add_colonial_open_balcony(bm, 0.0, zf, w * 0.86, mat_wood=3)
            elif f == 2:
                _add_colonial_box_balcony(bm, 0.0, zf, min(w * 0.48, 3.2), mat_wood=3, mat_glass=5, mat_roof=4)
            else:
                for wx in xs:
                    _add_colonial_open_balcony(bm, wx, zf, 1.55, mat_wood=3)

        # Ventanas laterales
        _add_side_windows(bm, -w * 0.5, [d * 0.35, d * 0.68], z_win, 1.05, 1.35, 3, 5, side_sign=-1.0)
        _add_side_windows(bm,  w * 0.5, [d * 0.35, d * 0.68], z_win, 1.05, 1.35, 3, 5, side_sign= 1.0)

    # Techo de teja de arcilla a dos aguas con aleros y canecillos de madera
    ridge_h = 1.85 + 0.12 * (idx % 3)
    add_gable_roof_solid(
        bm, 0.0, cy, total_h + 0.04, width_x=w, depth_y=d, ridge_h=ridge_h,
        overhang_x=0.36, overhang_y=0.58, thickness=0.18,
        mat_roof=4, mat_gable=0, ridge_along_x=True
    )
    # Canecillos (vigas de alero) en la fachada -Y
    n_rafters = max(5, int(w / 1.15))
    for i in range(n_rafters):
        rx = -w * 0.46 + i * (w * 0.92 / (n_rafters - 1))
        add_box(bm, (rx, -0.32, total_h - 0.02), (0.10, 0.68, 0.12), mat_idx=3)

    obj = finalize_game_mesh(
        name, bm, mat_list, col_name,
        location=location, budget=BUDGETS["casa_andina"]
    )
    print(f"[CIUDAD] {name}: {count_eval_tris(obj)} tris (max {BUDGETS['casa_andina']})")
    return obj


# ---------------------------------------------------------------------------
# 3. EDIFICIOS MODERNOS (6 variantes, 4-8 pisos x 3.1m, 9-16 m ancho, 10 m fondo, <= 12,000 tris)
# ---------------------------------------------------------------------------

EDIFICIO_SPECS = [
    # (idx, width, floors, main_mat, accent_mat, balc_mode)
    (1,  9.6, 4, "Mat_Edificio_Blanco",    "Mat_Edificio_Terracota", "center"),
    (2, 11.4, 5, "Mat_Edificio_Beige",     "Mat_Edificio_AzulGris",  "sides"),
    (3, 13.0, 6, "Mat_Edificio_Blanco",    "Mat_Edificio_VerdeAgua", "alt"),
    (4, 14.5, 7, "Mat_Edificio_AzulGris",  "Mat_Edificio_Blanco",    "full"),
    (5, 11.8, 6, "Mat_Edificio_Terracota", "Mat_Edificio_Beige",     "center"),
    (6, 15.6, 8, "Mat_Edificio_Grafito",   "Mat_Edificio_Blanco",    "alt"),
]


def build_edificio_moderno(spec, mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    idx, w, floors, m_main, m_acc, balc_mode = spec
    name = f"Edificio_Moderno_{idx:02d}"
    bm = bmesh.new()
    # 0: fachada principal, 1: acento arquitectónico, 2: concreto/losas,
    # 3: vidrio ventana, 4: carpintería oscura, 5: tanque azul, 6: tanque negro
    mat_list = [
        mats[m_main],
        mats[m_acc],
        mats["Mat_Concreto_Gris"],
        mats[MAT_VIDRIO_VENTANA],
        mats["Mat_Hierro_Forjado"],
        mats["Mat_Tanque_Azul"],
        mats["Mat_Tanque_Negro"],
    ]

    d = 10.0
    fh = 3.1
    total_h = floors * fh
    cy = d * 0.5

    # Volumen principal
    add_box_z0(bm, 0.0, cy, 0.0, w, d, total_h, mat_idx=0, skip_bottom=True)

    # Aletas verticales y franjas de acento en fachada (-Y)
    for sx in (-1.0, 1.0):
        add_box_z0(bm, sx * (w * 0.5 - 0.55), -0.06, 0.0, 1.15, 0.24, total_h + 0.45, mat_idx=1)

    # Planta baja comercial / lobby moderno con gran mampara acristalada (Mat_Vidrio_Ventana)
    add_box_z0(bm, 0.0, -0.05, 0.15, w * 0.72, 0.12, fh - 0.45, mat_idx=3)
    # Marquesina de ingreso
    add_box(bm, (0.0, -0.75, fh - 0.10), (w * 0.78, 1.50, 0.22), mat_idx=1)
    # Columnas metálicas del lobby
    for sx in (-0.34, -0.11, 0.11, 0.34):
        add_box_z0(bm, sx * w, -0.10, 0.0, 0.16, 0.18, fh - 0.15, mat_idx=4)

    # Pisos superiores (1 .. floors-1): ventanales modernos + balcones con baranda de vidrio/metal
    n_cols = 4 if w >= 13.0 else 3
    span = w - 2.6
    xs = [(-span * 0.5 + (i + 0.5) * (span / n_cols)) for i in range(n_cols)]
    win_w = (span / n_cols) * 0.76

    for f in range(1, floors):
        zf = f * fh
        z_win = zf + 1.55
        # Losa corrida horizontal
        add_box(bm, (0.0, -0.08, zf), (w + 0.16, 0.24, 0.22), mat_idx=2)

        for ci, wx in enumerate(xs):
            _add_window_unit(bm, wx, 0.0, z_win, win_w, 1.85, mat_frame=4, mat_glass=3, mat_sill=2, mullions=1)
            # Determinar si este vano lleva balcón
            has_b = False
            if balc_mode == "full":
                has_b = True
            elif balc_mode == "center":
                has_b = (0 < ci < n_cols - 1) or (n_cols == 3 and ci == 1)
            elif balc_mode == "sides":
                has_b = (ci == 0 or ci == n_cols - 1)
            elif balc_mode == "alt":
                has_b = ((f + ci) % 2 == 0)

            if has_b:
                bw = win_w + 0.26
                add_box(bm, (wx, -0.52, zf + 0.06), (bw, 1.04, 0.18), mat_idx=1)
                # Baranda moderna con panel de vidrio y pasamanos metálico
                add_box(bm, (wx, -0.98, zf + 0.62), (bw - 0.12, 0.05, 0.88), mat_idx=3)
                add_box(bm, (wx, -0.98, zf + 1.08), (bw, 0.07, 0.06), mat_idx=4)
                for sx in (-1.0, 1.0):
                    add_box_z0(bm, wx + sx * (bw * 0.48), -0.98, zf + 0.14, 0.06, 0.06, 0.96, mat_idx=4)
                    add_box(bm, (wx + sx * (bw * 0.48), -0.50, zf + 1.08), (0.06, 0.98, 0.06), mat_idx=4)

        # Ventanas laterales modernas
        _add_side_windows(bm, -w * 0.5, [d * 0.28, d * 0.66], z_win, 1.80, 1.55, 4, 3, side_sign=-1.0)
        _add_side_windows(bm,  w * 0.5, [d * 0.28, d * 0.66], z_win, 1.80, 1.55, 4, 3, side_sign= 1.0)

    # Remate superior, parapeto, caseta de ascensor y tanques elevados en la azotea
    add_box(bm, (0.0, cy, total_h + 0.12), (w + 0.30, d + 0.30, 0.26), mat_idx=1)
    # Parapeto perimetral
    par_h = 1.05
    add_box_z0(bm, 0.0, 0.14, total_h + 0.24, w, 0.28, par_h, mat_idx=0)
    add_box_z0(bm, 0.0, d - 0.14, total_h + 0.24, w, 0.28, par_h, mat_idx=0)
    add_box_z0(bm, -w * 0.5 + 0.14, cy, total_h + 0.24, 0.28, d - 0.56, par_h, mat_idx=0)
    add_box_z0(bm,  w * 0.5 - 0.14, cy, total_h + 0.24, 0.28, d - 0.56, par_h, mat_idx=0)

    # Cuarto de máquinas / ascensor
    add_box_z0(bm, -w * 0.18, d * 0.65, total_h + 0.24, 3.4, 3.8, 2.75, mat_idx=1)
    add_box(bm, (-w * 0.18, d * 0.65, total_h + 3.04), (3.6, 4.0, 0.18), mat_idx=2)

    # Tanques elevados en azotea (azul y negro)
    _add_water_tank(bm, w * 0.24, d * 0.66, total_h + 0.24, mat_tank=5, mat_stand=2, radius=0.68, height=1.45)
    _add_water_tank(bm, w * 0.24, d * 0.42, total_h + 0.24, mat_tank=6, mat_stand=2, radius=0.58, height=1.25)

    obj = finalize_game_mesh(
        name, bm, mat_list, col_name,
        location=location, budget=BUDGETS["edificio"]
    )
    print(f"[CIUDAD] {name}: {count_eval_tris(obj)} tris (max {BUDGETS['edificio']})")
    return obj


# ---------------------------------------------------------------------------
# 4. VEHÍCULOS ESTACIONADOS GENÉRICOS (Auto, Combi, Mototaxi, <= 3,000 tris c/u)
# ---------------------------------------------------------------------------

def _add_wheel(bm, x, y, r, width, mat_tire, mat_rim):
    """Rueda 100 % quads alineada al eje X, tocando el suelo en z = 0."""
    # Rotar cilindro 90° alrededor de Y para que el eje quede sobre X
    add_frustum(
        bm, (x - width * 0.5, y, r), r, r, width, segs=12, mat_idx=mat_tire,
        rot_euler=(0.0, math.pi * 0.5, 0.0), smooth=True
    )
    add_frustum(
        bm, (x - width * 0.54, y, r), r * 0.54, r * 0.54, width * 1.08, segs=8, mat_idx=mat_rim,
        rot_euler=(0.0, math.pi * 0.5, 0.0), smooth=False
    )


def build_vehiculo_auto(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Sedán compacto genérico sin marcas (<= 3,000 tris)."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Auto_Rojo"],     # 0 carrocería
        mats[MAT_VIDRIO_VENTANA],  # 1 vidrios
        mats["Mat_Caucho"],        # 2 llantas/parachoques
        mats["Mat_Cromo"],         # 3 aros/parrilla
        mats[MAT_FOCO],            # 4 faros delanteros
        mats["Mat_Faro_Rojo"],     # 5 faros traseros
    ]

    # Chasis inferior y carrocería (eje largo en Y, frente mirando -Y)
    add_box_z0(bm, 0.0, 0.0, 0.24, 1.72, 4.10, 0.56, mat_idx=0)
    # Cabina superior ligeramente más angosta y redondeada
    add_box_z0(bm, 0.0, 0.18, 0.80, 1.48, 2.08, 0.58, mat_idx=0)
    # Parabrisas delantero (-Y) y trasero (+Y) inclinados
    add_box(bm, (0.0, -0.88, 1.08), (1.38, 0.08, 0.62), mat_idx=1, rot_euler=(-0.48, 0, 0))
    add_box(bm, (0.0,  1.24, 1.08), (1.38, 0.08, 0.58), mat_idx=1, rot_euler=( 0.45, 0, 0))
    # Ventanas laterales
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.75, 0.18, 1.08), (0.05, 1.82, 0.44), mat_idx=1)
        # Espejo retrovisor
        add_box(bm, (sx * 0.92, -0.76, 0.88), (0.16, 0.10, 0.10), mat_idx=0)
    # Parachoques y parrilla
    add_box_z0(bm, 0.0, -2.08, 0.24, 1.70, 0.16, 0.24, mat_idx=2)
    add_box_z0(bm, 0.0,  2.08, 0.24, 1.70, 0.16, 0.24, mat_idx=2)
    add_box(bm, (0.0, -2.07, 0.58), (0.76, 0.08, 0.18), mat_idx=3)
    # Faros delanteros (-Y) y traseros (+Y)
    for sx in (-0.58, 0.58):
        add_box(bm, (sx, -2.06, 0.62), (0.30, 0.08, 0.16), mat_idx=4)
        add_box(bm, (sx,  2.06, 0.64), (0.32, 0.08, 0.16), mat_idx=5)
    # 4 ruedas
    for sx in (-0.82, 0.82):
        for sy in (-1.28, 1.28):
            _add_wheel(bm, sx, sy, 0.31, 0.22, mat_tire=2, mat_rim=3)

    obj = finalize_game_mesh(
        "Vehiculo_Auto", bm, mat_list, col_name,
        location=location, budget=BUDGETS["vehiculo"]
    )
    print(f"[VEHICULO] Vehiculo_Auto: {count_eval_tris(obj)} tris (max {BUDGETS['vehiculo']})")
    return obj


def build_vehiculo_combi(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Combi urbana peruana genérica blanca con franja andina (sin marcas, <= 3,000 tris)."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Combi_Blanca"],  # 0 carrocería blanca
        mats["Mat_Combi_Franja"],  # 1 franja de color genérica
        mats[MAT_VIDRIO_VENTANA],  # 2 ventanas amplias
        mats["Mat_Caucho"],        # 3 llantas/parachoques
        mats["Mat_Cromo"],         # 4 aros/parrilla/parrilla techo
        mats[MAT_FOCO],            # 5 faros delanteros
        mats["Mat_Faro_Rojo"],     # 6 luces traseras
    ]

    # Cuerpo principal tipo furgoneta/minibús (frente hacia -Y)
    add_box_z0(bm, 0.0, 0.0, 0.30, 1.84, 4.65, 1.75, mat_idx=0)
    # Techo ligeramente redondeado + parrilla portaequipajes
    add_box_z0(bm, 0.0, 0.10, 2.05, 1.66, 4.20, 0.12, mat_idx=0)
    add_box_z0(bm, 0.0, 0.35, 2.17, 1.48, 2.80, 0.14, mat_idx=4)
    # Franja lateral de color verde-turquesa
    add_box(bm, (0.0, 0.0, 0.92), (1.88, 4.68, 0.24), mat_idx=1)
    # Parabrisas delantero y posterior
    add_box(bm, (0.0, -2.33, 1.50), (1.62, 0.06, 0.72), mat_idx=2)
    add_box(bm, (0.0,  2.33, 1.52), (1.56, 0.06, 0.66), mat_idx=2)
    # Ventanas laterales largas de pasajeros
    for sx in (-1.0, 1.0):
        for wy in (-1.45, -0.35, 0.75, 1.72):
            add_box(bm, (sx * 0.93, wy, 1.50), (0.05, 0.92, 0.66), mat_idx=2)
    # Parachoques, parrilla y luces
    add_box_z0(bm, 0.0, -2.38, 0.28, 1.86, 0.18, 0.26, mat_idx=3)
    add_box_z0(bm, 0.0,  2.38, 0.28, 1.86, 0.18, 0.26, mat_idx=3)
    add_box(bm, (0.0, -2.34, 0.80), (0.94, 0.06, 0.24), mat_idx=3)
    for sx in (-0.66, 0.66):
        add_box(bm, (sx, -2.34, 0.82), (0.28, 0.08, 0.20), mat_idx=5)
        add_box(bm, (sx,  2.34, 0.86), (0.24, 0.08, 0.34), mat_idx=6)
    # 4 ruedas
    for sx in (-0.86, 0.86):
        for sy in (-1.50, 1.48):
            _add_wheel(bm, sx, sy, 0.34, 0.24, mat_tire=3, mat_rim=4)

    obj = finalize_game_mesh(
        "Vehiculo_Combi", bm, mat_list, col_name,
        location=location, budget=BUDGETS["vehiculo"]
    )
    print(f"[VEHICULO] Vehiculo_Combi: {count_eval_tris(obj)} tris (max {BUDGETS['vehiculo']})")
    return obj


def build_vehiculo_mototaxi(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Mototaxi peruana genérica de 3 ruedas (azul con toldo rojo, <= 3,000 tris)."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Moto_Azul"],     # 0 chasis azul
        mats["Mat_Moto_Toldo"],    # 1 toldo rojo
        mats[MAT_VIDRIO_VENTANA],  # 2 parabrisas frontal
        mats["Mat_Caucho"],        # 3 llantas/asiento
        mats["Mat_Cromo"],         # 4 tubos/aros
        mats[MAT_FOCO],            # 5 faro delantero
        mats["Mat_Faro_Rojo"],     # 6 luces traseras
    ]

    # Plataforma y carrocería trasera de pasajeros (frente hacia -Y)
    add_box_z0(bm, 0.0, 0.25, 0.26, 1.24, 1.55, 0.56, mat_idx=0)
    # Frente aerodinámico de cabina de moto
    add_box_z0(bm, 0.0, -0.88, 0.32, 0.74, 0.72, 0.68, mat_idx=0)
    # Parabrisas frontal con marco
    add_box(bm, (0.0, -1.16, 1.28), (0.70, 0.06, 0.58), mat_idx=2, rot_euler=(-0.18, 0, 0))
    add_box(bm, (0.0, -1.14, 1.58), (0.78, 0.08, 0.06), mat_idx=0)
    # Parantes tubulares de la cabina
    for sx in (-0.56, 0.56):
        add_box_z0(bm, sx,  0.96, 0.80, 0.05, 0.05, 0.88, mat_idx=4)
        add_box_z0(bm, sx, -0.35, 0.80, 0.05, 0.05, 0.88, mat_idx=4)
    # Toldo rojo clásico curvo-trapezoidal
    add_box_z0(bm, 0.0, 0.05, 1.66, 1.28, 2.28, 0.14, mat_idx=1)
    add_box_z0(bm, 0.0, 0.98, 0.82, 1.22, 0.12, 0.84, mat_idx=1)  # respaldo trasero de lona
    # Asiento de pasajeros interno y asiento conductor
    add_box_z0(bm, 0.0, 0.52, 0.42, 1.06, 0.48, 0.24, mat_idx=3)
    add_box_z0(bm, 0.0, -0.45, 0.55, 0.38, 0.44, 0.16, mat_idx=3)
    # Faro delantero central y luces traseras
    add_frustum(bm, (0.0, -1.25, 0.72), 0.10, 0.10, 0.08, segs=8, mat_idx=5,
                rot_euler=(math.pi * 0.5, 0, 0))
    for sx in (-0.46, 0.46):
        add_box(bm, (sx, 1.04, 0.54), (0.16, 0.06, 0.12), mat_idx=6)
    # 3 ruedas: 1 delantera + 2 traseras
    _add_wheel(bm, 0.0, -1.04, 0.26, 0.16, mat_tire=3, mat_rim=4)
    _add_wheel(bm, -0.60, 0.65, 0.26, 0.18, mat_tire=3, mat_rim=4)
    _add_wheel(bm,  0.60, 0.65, 0.26, 0.18, mat_tire=3, mat_rim=4)

    obj = finalize_game_mesh(
        "Vehiculo_Mototaxi", bm, mat_list, col_name,
        location=location, budget=BUDGETS["vehiculo"]
    )
    print(f"[VEHICULO] Vehiculo_Mototaxi: {count_eval_tris(obj)} tris (max {BUDGETS['vehiculo']})")
    return obj


def build_all_city_variants(mats):
    """Construye las 6 casas de ladrillo, 8 casas andinas, 6 edificios y 3 vehículos en biblioteca."""
    ensure_collections()
    col = "99_Biblioteca_Variantes"
    res = {"brick": [], "andina": [], "edificio": [], "vehiculo": []}

    # Fila de casas de ladrillo (y = -280)
    for i, sp in enumerate(BRICK_SPECS):
        res["brick"].append(build_casa_ladrillo(sp, mats, col, location=(-36.0 + i * 14.0, -280.0, 0.0)))

    # Fila de casas andinas coloniales (y = -305)
    for i, sp in enumerate(ANDINA_SPECS):
        res["andina"].append(build_casa_andina(sp, mats, col, location=(-49.0 + i * 14.0, -305.0, 0.0)))

    # Fila de edificios modernos (y = -335)
    for i, sp in enumerate(EDIFICIO_SPECS):
        res["edificio"].append(build_edificio_moderno(sp, mats, col, location=(-50.0 + i * 20.0, -335.0, 0.0)))

    # Fila de vehículos (y = -250)
    res["vehiculo"].append(build_vehiculo_auto(mats, col, location=(8.0, -250.0, 0.0)))
    res["vehiculo"].append(build_vehiculo_combi(mats, col, location=(14.0, -250.0, 0.0)))
    res["vehiculo"].append(build_vehiculo_mototaxi(mats, col, location=(20.0, -250.0, 0.0)))
    return res


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ensure_collections()
    mats = build_all_materials()
    build_all_city_variants(mats)
    save_blend()
    update_progreso(4)
    print("[FASE 4] COMPLETADA.")
