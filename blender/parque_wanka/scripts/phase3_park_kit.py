"""Fase 3: Kit modular del parque (Pileta, Letras HUANCAYO, Parcela, Banca, Farol, Tachos, Arco, Banderines)."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from config import (
    BLEND_PATH,
    FOUNTAIN_RADIUS,
    FOUNTAIN_BASIN_H,
    FOUNTAIN_TOTAL_H,
    PLOT_SOIL_DIAMETER,
    PLOT_BORDER_RADIUS,
    PLOT_BORDER_WIDTH,
    PLOT_BORDER_HEIGHT,
    PARK_LAMP_RADIUS,
    PARK_LAMP_ANGLES,
    PARK_LAMP_BULB_Z,
    LETTERS_RADIUS,
    LETTERS_ANGLE_START,
    LETTERS_ANGLE_END,
    LETTERS_ANGLE_CENTER,
    LETTERS_HEIGHT,
    LETTERS_THICKNESS,
    MAT_AGUA,
    MAT_FOCO,
    MAT_LETRAS_LUZ,
    BUDGETS,
    polar_to_xy,
    facing_center_rot_z,
)
from geo_core import (
    ensure_collections,
    add_box,
    add_box_z0,
    add_frustum,
    add_lathe,
    add_annulus_solid,
    add_quad_sphere,
    add_tube_along_path,
    add_gable_roof_solid,
    cap_even_ring_quads,
    _safe_face,
    finalize_game_mesh,
    count_eval_tris,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


# ---------------------------------------------------------------------------
# 1. Pileta Colonial Central (r = 4.6 m, tazón ~0.72 m, alto total ~2.90 m)
# ---------------------------------------------------------------------------

def build_pileta_colonial(mats, col_name="02_Mobiliario"):
    """Pileta colonial octogonal inspirada en la Plaza de la Constitución de Huancayo."""
    bm = bmesh.new()
    # Índices de material:
    # 0: Mat_Piedra_Pileta (clara / travertino)
    # 1: Mat_Piedra_Pileta_Oscura (paneles rehundidos)
    # 2: Mat_Bronce_Colonial (fuste, copas y remate)
    # 3: Mat_Agua (agua del tazón, copas y chorros)
    mat_list = [
        mats["Mat_Piedra_Pileta"],
        mats["Mat_Piedra_Pileta_Oscura"],
        mats["Mat_Bronce_Colonial"],
        mats["Mat_Agua"],
    ]

    segs_oct = 8
    phase = math.pi / 8.0  # lados planos orientados a los ejes cardinales

    # Escalón base octogonal (r = 4.68 m, z = 0.0..0.14 m)
    add_lathe(
        bm, (0, 0, 0.0),
        [(4.68, 0.0), (4.68, 0.12), (4.42, 0.14)],
        segs=segs_oct, mat_idx=0, cap_bot=False, cap_top=True, smooth=False, phase_rad=phase
    )

    # Muro exterior abocinado del tazón (r = 4.30 -> 4.60 m, z = 0.12..0.72 m) con borde sobresaliente
    # Interior del tazón (hueco) para contener el agua
    basin_prof = [
        (4.32, 0.12),
        (4.54, 0.62),
        (4.68, 0.65),
        (4.68, 0.74),
        (4.06, 0.74),
        (4.06, 0.64),
        (4.14, 0.18),
    ]
    add_lathe(
        bm, (0, 0, 0.0), basin_prof,
        segs=segs_oct, mat_idx=0, cap_bot=False, cap_top=False, smooth=False, phase_rad=phase
    )
    # Fondo interno del tazón
    add_frustum(bm, (0, 0, 0.04), 4.18, 4.18, 0.16, segs=segs_oct, mat_idx=1,
                cap_bot=False, cap_top=True, smooth=False, phase_rad=phase)

    # 8 paneles rehundidos oscuros y 8 ménsulas/pilastras esquineras decorativas
    for i in range(segs_oct):
        a_mid = phase + (i + 0.5) * (2.0 * math.pi / segs_oct)
        r_panel = 4.10  # distancia apotema del octógono (4.44 * cos(22.5°) = 4.10)
        px, py = r_panel * math.cos(a_mid), r_panel * math.sin(a_mid)
        add_box(bm, (px, py, 0.39), (0.14, 2.35, 0.36), mat_idx=1, rot_euler=(0, 0, a_mid))

        # Ménsula escalonada en cada vértice (como las jardineras de concha de la Plaza Constitución)
        a_cor = phase + i * (2.0 * math.pi / segs_oct)
        cx_c, cy_c = 4.46 * math.cos(a_cor), 4.46 * math.sin(a_cor)
        for step_k, (sz_r, z0, sh) in enumerate([(0.32, 0.14, 0.14), (0.38, 0.28, 0.16), (0.44, 0.44, 0.18)]):
            add_frustum(
                bm, (cx_c, cy_c, z0), sz_r * 0.88, sz_r, sh,
                segs=8, mat_idx=0, smooth=False
            )

    # Superficie de agua del tazón principal (Mat_Agua) a z = 0.62 m
    # Anillos concéntricos 100 % quads para reflejos limpios
    ring_segs = 16
    w_radii = [0.85, 2.10, 3.20, 4.02]
    w_rings = []
    for wr in w_radii:
        ring = []
        for i in range(ring_segs):
            a = phase + 2.0 * math.pi * i / ring_segs
            ring.append(bm.verts.new((wr * math.cos(a), wr * math.sin(a), 0.62)))
        w_rings.append(ring)
    cap_even_ring_quads(bm, w_rings[0], mat_idx=3, flip=False, smooth=True)
    for k in range(len(w_rings) - 1):
        r0, r1 = w_rings[k], w_rings[k + 1]
        for i in range(ring_segs):
            ni = (i + 1) % ring_segs
            _safe_face(bm, [r0[i], r1[i], r1[ni], r0[ni]], mat_idx=3, smooth=True)

    # Pedestal central sumergido de piedra (z = 0.18..0.85 m)
    add_lathe(
        bm, (0, 0, 0.18),
        [(0.95, 0.0), (0.88, 0.15), (0.68, 0.28), (0.62, 0.62), (0.72, 0.68)],
        segs=12, mat_idx=0, cap_bot=False, cap_top=True, smooth=False
    )

    # Columna central colonial de bronce y dos copas escalonadas (alto total ~2.90 m)
    # Fuste inferior + copa inferior grande (r = 1.60 m a z = 1.55 m)
    col_lower = [
        (0.50, 0.84), (0.42, 0.92), (0.36, 1.25), (0.58, 1.38),
        (1.18, 1.46), (1.62, 1.58), (1.68, 1.66), (1.56, 1.70),
        (1.42, 1.64), (0.60, 1.50), (0.34, 1.52),
    ]
    add_lathe(bm, (0, 0, 0.0), col_lower, segs=16, mat_idx=2, cap_bot=False, cap_top=False, smooth=True)

    # Agua dentro de la copa inferior
    add_frustum(bm, (0, 0, 1.58), 1.44, 1.44, 0.04, segs=16, mat_idx=3, cap_bot=False, cap_top=True, smooth=True)

    # Fuste medio + copa superior (r = 0.92 m a z = 2.28 m)
    col_upper = [
        (0.32, 1.52), (0.28, 1.68), (0.24, 2.02), (0.42, 2.12),
        (0.76, 2.20), (0.94, 2.28), (0.98, 2.34), (0.88, 2.37),
        (0.76, 2.30), (0.30, 2.22), (0.20, 2.24),
    ]
    add_lathe(bm, (0, 0, 0.0), col_upper, segs=16, mat_idx=2, cap_bot=False, cap_top=False, smooth=True)

    # Agua dentro de la copa superior
    add_frustum(bm, (0, 0, 2.28), 0.78, 0.78, 0.03, segs=16, mat_idx=3, cap_bot=False, cap_top=True, smooth=True)

    # Remate escultórico superior (copa finial colonial, z = 2.24..2.92 m)
    finial = [
        (0.20, 2.24), (0.16, 2.40), (0.24, 2.52), (0.18, 2.66),
        (0.11, 2.78), (0.15, 2.84), (0.04, 2.92),
    ]
    add_lathe(bm, (0, 0, 0.0), finial, segs=12, mat_idx=2, cap_bot=False, cap_top=True, smooth=True)

    # 8 chorros de agua estilizados cayendo desde la copa superior y la copa inferior (Mat_Agua)
    for k in range(8):
        ang = k * (math.pi / 4.0)
        ca, sa = math.cos(ang), math.sin(ang)
        # Chorro copa inferior -> tazón principal
        pts1 = [
            (ca * (1.54 + 0.85 * t), sa * (1.54 + 0.85 * t), 1.62 + 0.10 * t - 1.15 * t * t)
            for t in (0.0, 0.25, 0.5, 0.75, 1.0)
        ]
        add_tube_along_path(bm, pts1, [0.025, 0.030, 0.032, 0.036, 0.045], segs=4, mat_idx=3, cap_start=True, cap_end=True)

        # 4 chorros copa superior -> copa inferior
        if k % 2 == 0:
            pts2 = [
                (ca * (0.88 + 0.45 * t), sa * (0.88 + 0.45 * t), 2.30 + 0.06 * t - 0.78 * t * t)
                for t in (0.0, 0.33, 0.67, 1.0)
            ]
            add_tube_along_path(bm, pts2, [0.020, 0.024, 0.028, 0.035], segs=4, mat_idx=3, cap_start=True, cap_end=True)

    obj = finalize_game_mesh(
        "Pileta_Colonial", bm, mat_list, col_name,
        location=(0.0, 0.0, 0.0), budget=BUDGETS["pileta"]
    )
    print(f"[KIT] Pileta_Colonial: {count_eval_tris(obj)} tris (max {BUDGETS['pileta']})")
    return obj


# ---------------------------------------------------------------------------
# 2. Letras 3D "HUANCAYO" (r = 32 m, 25°..65°, centradas en 45°, mirando a pileta)
# ---------------------------------------------------------------------------

def _add_letter_strokes(bm, char, origin_pos, rot_z, body_mat_idx, light_mat_idx,
                        h=LETTERS_HEIGHT, thick=LETTERS_THICKNESS):
    """Construye una letra corpórea 3D 100 % quads con frente luminoso Mat_Letras_Luz.
    En local: X izq->der, Z 0..h, Y -thick/2..+thick/2 (frente en -Y).
    """
    mat_rot = Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix().to_4x4()
    orig = Vector(origin_pos)
    t_body = thick * 0.86
    t_light = thick * 0.14
    y_body = t_light * 0.5
    y_light = -thick * 0.5 + t_light * 0.5

    def stroke(x0, z0, x1, z1, width=0.36):
        """Agrega un trazo recto (cuerpo colorido + bisel frontal luminoso)."""
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 1e-4:
            return
        ux, uz = dx / length, dz / length
        nx, nz = -uz * (width * 0.5), ux * (width * 0.5)
        # Extremos ligeramente extendidos para solapar esquinas limpiamente
        p0 = (x0 - ux * 0.02, z0 - uz * 0.02)
        p1 = (x1 + ux * 0.02, z1 + uz * 0.02)

        def emit_prism(y_front, y_back, w_scale, m_idx):
            s = w_scale
            c2d = [
                (p0[0] - nx * s, p0[1] - nz * s),
                (p1[0] - nx * s, p1[1] - nz * s),
                (p1[0] + nx * s, p1[1] + nz * s),
                (p0[0] + nx * s, p0[1] + nz * s),
            ]
            vf = [bm.verts.new(orig + (mat_rot @ Vector((cx, y_front, cz)))) for cx, cz in c2d]
            vb = [bm.verts.new(orig + (mat_rot @ Vector((cx, y_back,  cz)))) for cx, cz in c2d]
            _safe_face(bm, vf, m_idx)
            _safe_face(bm, list(reversed(vb)), m_idx)
            for i in range(4):
                ni = (i + 1) % 4
                _safe_face(bm, [vf[i], vb[i], vb[ni], vf[ni]], m_idx)

        emit_prism(y_body - t_body * 0.5, y_body + t_body * 0.5, 1.0, body_mat_idx)
        emit_prism(y_light - t_light * 0.5, y_light + t_light * 0.5, 0.28, light_mat_idx)

    def arc_stroke(cx, cz, rx, rz, a0_deg, a1_deg, segs=8, width=0.35):
        """Trazo curvo continuo 100 % quads (ideal para U, C, O)."""
        pts = []
        for i in range(segs + 1):
            a = math.radians(a0_deg + (a1_deg - a0_deg) * (i / segs))
            pts.append((cx + rx * math.cos(a), cz + rz * math.sin(a)))

        def emit_curve(y_front, y_back, half_w, m_idx):
            in_f, out_f, in_b, out_b = [], [], [], []
            for i in range(segs + 1):
                a = math.radians(a0_deg + (a1_deg - a0_deg) * (i / segs))
                ca, sa = math.cos(a), math.sin(a)
                p_in = (cx + (rx - half_w) * ca, cz + (rz - half_w) * sa)
                p_out = (cx + (rx + half_w) * ca, cz + (rz + half_w) * sa)
                in_f.append(bm.verts.new(orig + (mat_rot @ Vector((p_in[0],  y_front, p_in[1])))))
                out_f.append(bm.verts.new(orig + (mat_rot @ Vector((p_out[0], y_front, p_out[1])))))
                in_b.append(bm.verts.new(orig + (mat_rot @ Vector((p_in[0],  y_back,  p_in[1])))))
                out_b.append(bm.verts.new(orig + (mat_rot @ Vector((p_out[0], y_back,  p_out[1])))))
            for i in range(segs):
                _safe_face(bm, [in_f[i], out_f[i], out_f[i + 1], in_f[i + 1]], m_idx)
                _safe_face(bm, [out_b[i], in_b[i], in_b[i + 1], out_b[i + 1]], m_idx)
                _safe_face(bm, [out_f[i], out_b[i], out_b[i + 1], out_f[i + 1]], m_idx)
                _safe_face(bm, [in_b[i], in_f[i], in_f[i + 1], in_b[i + 1]], m_idx)
            # Tapas si no es círculo completo
            if abs((a1_deg - a0_deg) % 360.0) > 1e-3:
                _safe_face(bm, [in_f[0], in_b[0], out_b[0], out_f[0]], m_idx)
                _safe_face(bm, [out_f[-1], out_b[-1], in_b[-1], in_f[-1]], m_idx)

        emit_curve(y_body - t_body * 0.5, y_body + t_body * 0.5, width * 0.5, body_mat_idx)
        emit_curve(y_light - t_light * 0.5, y_light + t_light * 0.5, width * 0.14, light_mat_idx)

    # Dimensiones de cada letra (ancho ~1.65 m, alto h = 2.20 m)
    w = 0.72  # mitad de ancho de ejes
    sw = 0.38
    if char == "H":
        stroke(-w, 0.0, -w, h, sw)
        stroke( w, 0.0,  w, h, sw)
        stroke(-w, h * 0.52, w, h * 0.52, sw * 0.90)
    elif char == "U":
        stroke(-w, h * 0.36, -w, h, sw)
        stroke( w, h * 0.36,  w, h, sw)
        arc_stroke(0.0, h * 0.36, w, h * 0.27, 180.0, 360.0, segs=8, width=sw)
    elif char == "A":
        stroke(-w * 1.08, 0.0, -0.06, h, sw)
        stroke( w * 1.08, 0.0,  0.06, h, sw)
        stroke(-w * 0.58, h * 0.34, w * 0.58, h * 0.34, sw * 0.85)
    elif char == "N":
        stroke(-w, 0.0, -w, h, sw)
        stroke( w, 0.0,  w, h, sw)
        stroke(-w + 0.05, h - 0.14, w - 0.05, 0.14, sw * 0.92)
    elif char == "C":
        arc_stroke(0.08, h * 0.50, w * 1.02, h * 0.41, 42.0, 318.0, segs=12, width=sw)
    elif char == "Y":
        stroke(0.0, 0.0, 0.0, h * 0.48, sw)
        stroke(0.0, h * 0.44, -w * 1.05, h, sw * 0.95)
        stroke(0.0, h * 0.44,  w * 1.05, h, sw * 0.95)
    elif char == "O":
        arc_stroke(0.0, h * 0.50, w * 1.02, h * 0.41, 0.0, 360.0, segs=14, width=sw)


def build_letras_huancayo(mats, col_name="03_Letras_Huancayo"):
    """Letras corpóreas 3D HUANCAYO en r=32 m, 25°..65°, con base jardinera y luz nocturna."""
    bm = bmesh.new()
    wanka_names = [
        "Mat_Wanka_Rojo", "Mat_Wanka_Turquesa", "Mat_Wanka_Dorado", "Mat_Wanka_Esmeralda",
        "Mat_Wanka_Magenta", "Mat_Wanka_Azul", "Mat_Wanka_Naranja", "Mat_Wanka_Purpura",
    ]
    # 0..7: colores Wanka de cada letra
    # 8: Mat_Letras_Luz (frente iluminado de noche)
    # 9: Mat_Piedra_Borde (base/jardinera)
    # 10: Mat_Piedra_Terracota (franja decorativa de la base)
    # 11: Mat_Tierra_Parcela (tierra de la jardinera frontal)
    # 12: Mat_Flor_Roja, 13: Mat_Flor_Amarilla, 14: Mat_Follaje_Verde
    mat_list = [mats[n] for n in wanka_names] + [
        mats[MAT_LETRAS_LUZ],
        mats["Mat_Piedra_Borde"],
        mats["Mat_Piedra_Terracota"],
        mats["Mat_Tierra_Parcela"],
        mats["Mat_Flor_Roja"],
        mats["Mat_Flor_Amarilla"],
        mats["Mat_Follaje_Verde"],
    ]

    # Pivote del objeto en el centro del arco a z = 0 (r=32 m, 45°)
    px, py = polar_to_xy(LETTERS_RADIUS, LETTERS_ANGLE_CENTER)
    pivot = Vector((px, py, 0.0))

    # Base curva escalonada + jardinera baja desde 25° hasta 65° (en sistema polar desde +Y horario!)
    # Convertir ángulo polar a ángulo estándar +X CCW: std = 90° - a_deg
    a_ccw_0 = math.radians(90.0 - LETTERS_ANGLE_END)
    a_ccw_1 = math.radians(90.0 - LETTERS_ANGLE_START)
    base_center_local = -pivot  # centro del parque en coordenadas locales del objeto

    # Escalón inferior de piedra (r = 30.6..33.4 m, h = 0.20 m)
    add_annulus_solid(
        bm, base_center_local, LETTERS_RADIUS - 1.40, LETTERS_RADIUS + 1.40,
        0.20, segs=24, mat_idx=9, a_start=a_ccw_0, a_end=a_ccw_1, skip_bottom=True
    )
    # Pedestal principal donde descansan las letras (r = 31.35..32.65 m, z = 0.20..0.48 m)
    add_annulus_solid(
        bm, base_center_local + Vector((0, 0, 0.20)), LETTERS_RADIUS - 0.65, LETTERS_RADIUS + 0.65,
        0.28, segs=24, mat_idx=10, a_start=a_ccw_0 + 0.015, a_end=a_ccw_1 - 0.015, skip_bottom=True
    )
    # Murete frontal de jardinera (r = 30.70..30.92 m, z = 0.20..0.42 m)
    add_annulus_solid(
        bm, base_center_local + Vector((0, 0, 0.20)), LETTERS_RADIUS - 1.30, LETTERS_RADIUS - 1.08,
        0.22, segs=24, mat_idx=9, a_start=a_ccw_0 + 0.01, a_end=a_ccw_1 - 0.01, skip_bottom=True
    )
    # Tierra de la jardinera frontal (r = 30.92..31.35 m, z = 0.20..0.38 m)
    add_annulus_solid(
        bm, base_center_local + Vector((0, 0, 0.20)), LETTERS_RADIUS - 1.08, LETTERS_RADIUS - 0.65,
        0.18, segs=20, mat_idx=11, a_start=a_ccw_0 + 0.015, a_end=a_ccw_1 - 0.015, skip_bottom=True
    )

    # Pequeñas matas de flores andinas en la jardinera frontal (100 % quads low-poly)
    for k in range(15):
        a_deg = LETTERS_ANGLE_START + 2.5 + k * (35.0 / 14.0)
        fx, fy = polar_to_xy(LETTERS_RADIUS - 0.88, a_deg)
        f_local = Vector((fx, fy, 0.44)) - pivot
        add_quad_sphere(bm, f_local, 0.16, subdivs=1, mat_idx=14, scale=(1.2, 1.0, 0.7))
        fl_mat = 12 if (k % 2 == 0) else 13
        add_quad_sphere(bm, f_local + Vector((0, 0, 0.11)), 0.09, subdivs=1, mat_idx=fl_mat, scale=(1.1, 1.1, 0.7))

    # Las 8 letras corpóreas H U A N C A Y O de 28° a 62° mirando a la pileta
    word = "HUANCAYO"
    ang_start = 28.0
    ang_end = 62.0
    for idx, ch in enumerate(word):
        a_deg = ang_start + (ang_end - ang_start) * (idx / (len(word) - 1))
        wx, wy = polar_to_xy(LETTERS_RADIUS, a_deg)
        pos_local = Vector((wx, wy, 0.48)) - pivot
        rot_z = facing_center_rot_z(a_deg)
        _add_letter_strokes(
            bm, ch, pos_local, rot_z,
            body_mat_idx=idx, light_mat_idx=8,
            h=LETTERS_HEIGHT, thick=LETTERS_THICKNESS
        )

    obj = finalize_game_mesh(
        "Letras_HUANCAYO", bm, mat_list, col_name,
        location=(px, py, 0.0), budget=BUDGETS["letras_huancayo"]
    )
    print(f"[KIT] Letras_HUANCAYO: {count_eval_tris(obj)} tris (max {BUDGETS['letras_huancayo']})")
    return obj


# ---------------------------------------------------------------------------
# 3. Parcela para árboles (tierra Ø 3 m, borde madera r=1.6 m, ancho 0.22 m, alto 0.12 m)
# ---------------------------------------------------------------------------

def build_parcela_variant(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Parcela circular para plantar árboles (<= 600 tris, 100 % quads)."""
    bm = bmesh.new()
    mat_list = [mats["Mat_Tierra_Parcela"], mats["Mat_Madera_Parcela"]]

    segs = 16
    r_soil = PLOT_SOIL_DIAMETER * 0.5  # 1.50 m
    r_in = PLOT_BORDER_RADIUS - PLOT_BORDER_WIDTH * 0.5   # 1.49 m
    r_out = PLOT_BORDER_RADIUS + PLOT_BORDER_WIDTH * 0.5  # 1.71 m
    h_border = PLOT_BORDER_HEIGHT  # 0.12 m

    # Borde de madera poligonal 16 lados
    add_annulus_solid(bm, (0, 0, 0.0), r_in, r_out, h_border, segs=segs, mat_idx=1, skip_bottom=True)

    # Tierra ligeramente abombada en el centro (z = 0.06 en borde -> 0.11 en centro)
    r_mid = 0.78
    ring_out = []
    ring_mid = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_out.append(bm.verts.new((r_soil * ca, r_soil * sa, 0.055)))
        ring_mid.append(bm.verts.new((r_mid * ca, r_mid * sa, 0.105)))
    for i in range(segs):
        ni = (i + 1) % segs
        _safe_face(bm, [ring_mid[i], ring_out[i], ring_out[ni], ring_mid[ni]], mat_idx=0, smooth=True)
    cap_even_ring_quads(bm, ring_mid, mat_idx=0, flip=False, smooth=True)

    obj = finalize_game_mesh(
        "Parcela", bm, mat_list, col_name,
        location=location, budget=BUDGETS["parcela"]
    )
    print(f"[KIT] Parcela: {count_eval_tris(obj)} tris (max {BUDGETS['parcela']})")
    return obj


# ---------------------------------------------------------------------------
# 4. Banca Colonial del Parque (<= 1,500 tris, frente mirando a -Y)
# ---------------------------------------------------------------------------

def build_banca_variant(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Banca de hierro forjado y listones de madera estilo Plaza de la Constitución."""
    bm = bmesh.new()
    mat_list = [mats["Mat_Hierro_Forjado"], mats["Mat_Madera_Banca"], mats["Mat_Bronce_Colonial"]]

    width = 1.92
    # 3 bastidores de hierro forjado (izq, centro, der)
    for x in (-0.82, 0.0, 0.82):
        # Patas delantera (-Y) y trasera (+Y)
        add_box(bm, (x, -0.24, 0.22), (0.055, 0.06, 0.44), mat_idx=0, rot_euler=(0.08, 0, 0))
        add_box(bm, (x,  0.22, 0.22), (0.055, 0.06, 0.44), mat_idx=0, rot_euler=(-0.08, 0, 0))
        # Travesaño de asiento y riostra inferior
        add_box(bm, (x, 0.0, 0.42), (0.055, 0.54, 0.05), mat_idx=0)
        add_box(bm, (x, 0.0, 0.18), (0.04, 0.42, 0.035), mat_idx=0)
        # Soporte inclinado del respaldo (+Y hacia atrás)
        add_box(bm, (x, 0.29, 0.64), (0.05, 0.05, 0.48), mat_idx=0, rot_euler=(-0.22, 0, 0))
        # Apoyabrazos con curva colonial solo en los extremos
        if abs(x) > 0.1:
            pts_arm = [
                (x, -0.25, 0.43),
                (x, -0.26, 0.56),
                (x, -0.18, 0.62),
                (x,  0.04, 0.62),
                (x,  0.24, 0.60),
            ]
            add_tube_along_path(bm, pts_arm, [0.024] * 5, segs=4, mat_idx=0)
            # Voluta ornamental bajo el asiento
            add_quad_sphere(bm, (x, -0.10, 0.30), 0.055, subdivs=1, mat_idx=2, scale=(0.5, 1.0, 1.0))

    # Travesaño longitudinal inferior de refuerzo
    add_box(bm, (0.0, 0.0, 0.22), (1.64, 0.035, 0.035), mat_idx=0)

    # 5 listones de madera del asiento (ergonómicos)
    seat_slats = [
        (-0.22, 0.450,  0.06),
        (-0.11, 0.456,  0.02),
        ( 0.00, 0.454, -0.02),
        ( 0.11, 0.448, -0.04),
        ( 0.21, 0.442, -0.05),
    ]
    for sy, sz, tilt in seat_slats:
        add_box(bm, (0.0, sy, sz), (width, 0.088, 0.032), mat_idx=1, rot_euler=(tilt, 0, 0))

    # 4 listones de madera del respaldo (mirando hacia -Y)
    back_slats = [
        (0.245, 0.55, -0.22),
        (0.270, 0.65, -0.22),
        (0.295, 0.75, -0.22),
        (0.320, 0.85, -0.22),
    ]
    for by, bz, tilt in back_slats:
        add_box(bm, (0.0, by, bz), (width, 0.032, 0.082), mat_idx=1, rot_euler=(tilt, 0, 0))

    obj = finalize_game_mesh(
        "Banca_Parque", bm, mat_list, col_name,
        location=location, budget=BUDGETS["banca"]
    )
    print(f"[KIT] Banca_Parque: {count_eval_tris(obj)} tris (max {BUDGETS['banca']})")
    return obj


# ---------------------------------------------------------------------------
# 5. Farol Colonial del Parque (foco a z = 4.6 m, <= 2,000 tris)
# ---------------------------------------------------------------------------

def build_farol_parque_variant(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Farol colonial de doble linterna inspirado en la Plaza de la Constitución (foco a z = 4.6 m)."""
    bm = bmesh.new()
    mat_list = [mats["Mat_Bronce_Colonial"], mats[MAT_FOCO], mats["Mat_Hierro_Forjado"]]

    # Base y columna torneada de bronce colonial (z = 0.0..4.25 m)
    post_prof = [
        (0.28, 0.00), (0.28, 0.14), (0.22, 0.20), (0.20, 0.72),
        (0.24, 0.78), (0.14, 0.92), (0.11, 2.50), (0.15, 2.58),
        (0.095, 2.66), (0.08, 4.10), (0.15, 4.18), (0.09, 4.26), (0.03, 4.55),
    ]
    add_lathe(bm, (0, 0, 0.0), post_prof, segs=8, mat_idx=0, cap_bot=False, cap_top=True, smooth=False)

    # Dos brazos curvos simétricos en ±X con linternas coloniales centradas en z = 4.60 m
    for sx in (-1.0, 1.0):
        arm_pts = [
            (sx * 0.08, 0.0, 4.00),
            (sx * 0.24, 0.0, 4.06),
            (sx * 0.36, 0.0, 4.16),
            (sx * 0.38, 0.0, 4.30),
        ]
        add_tube_along_path(bm, arm_pts, [0.028, 0.024, 0.022, 0.024], segs=6, mat_idx=0)
        # Voluta de soporte bajo el brazo
        scroll_pts = [
            (sx * 0.09, 0.0, 3.72),
            (sx * 0.22, 0.0, 3.84),
            (sx * 0.30, 0.0, 4.04),
        ]
        add_tube_along_path(bm, scroll_pts, [0.018, 0.016, 0.016], segs=4, mat_idx=2)

        # Base de la linterna (z = 4.30..4.38 m)
        cx = sx * 0.38
        add_frustum(bm, (cx, 0.0, 4.30), 0.07, 0.14, 0.08, segs=6, mat_idx=0, smooth=False)
        # Cuerpo luminoso hexagonal (Mat_Foco, centro exacto en z = 4.60 m!)
        add_frustum(bm, (cx, 0.0, 4.38), 0.125, 0.18, 0.42, segs=6, mat_idx=1, smooth=False)
        # Techo piramidal y remate de la linterna (z = 4.80..5.05 m)
        add_lathe(
            bm, (cx, 0.0, 4.80),
            [(0.22, 0.0), (0.14, 0.10), (0.06, 0.18), (0.02, 0.25)],
            segs=6, mat_idx=0, cap_bot=True, cap_top=True, smooth=False
        )
        # 3 barrotes metálicos exteriores de la linterna
        for k in range(3):
            a = k * (2.0 * math.pi / 3.0)
            bx = cx + math.cos(a) * 0.165
            by = math.sin(a) * 0.165
            add_box(bm, (bx, by, 4.59), (0.02, 0.02, 0.42), mat_idx=2)

    obj = finalize_game_mesh(
        "Farol_Parque", bm, mat_list, col_name,
        location=location, budget=BUDGETS["farol_parque"]
    )
    print(f"[KIT] Farol_Parque: {count_eval_tris(obj)} tris (max {BUDGETS['farol_parque']})")
    return obj


# ---------------------------------------------------------------------------
# 6. Set de Tachos de Reciclaje (verde, amarillo, azul, rojo, <= 1,500 tris)
# ---------------------------------------------------------------------------

def build_tachos_reciclaje_variant(mats, col_name="99_Biblioteca_Variantes", location=(0, 0, 0)):
    """Estación de 4 tachos de reciclaje (verde, amarillo, azul, rojo) sobre marco metálico."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Hierro_Forjado"],      # 0 marco
        mats["Mat_Reciclaje_Verde"],     # 1 orgánico
        mats["Mat_Reciclaje_Amarillo"],  # 2 plástico
        mats["Mat_Reciclaje_Azul"],      # 3 papel
        mats["Mat_Reciclaje_Rojo"],      # 4 no aprovechable/peligroso
        mats["Mat_Cornisa_Blanca"],      # 5 franja/letrero "RECICLA"
    ]

    # Estructura metálica portante (ancho 2.16 m, alto 1.24 m)
    add_box_z0(bm, 0.0, 0.0, 0.0, 2.20, 0.44, 0.05, mat_idx=0)  # zócalo base
    for x in (-1.04, 1.04):
        add_box_z0(bm, x, 0.0, 0.05, 0.06, 0.06, 1.20, mat_idx=0)
    add_box_z0(bm, 0.0, 0.0, 0.50, 2.08, 0.04, 0.04, mat_idx=0)
    # Techo protector liviano + placa superior de letrero
    add_box(bm, (0.0, 0.0, 1.26), (2.26, 0.56, 0.05), mat_idx=0, rot_euler=(0.06, 0, 0))
    add_box(bm, (0.0, -0.22, 1.15), (1.84, 0.04, 0.14), mat_idx=5)

    # 4 tachos de reciclaje de colores exactos
    xs = (-0.76, -0.255, 0.255, 0.76)
    for idx, x in enumerate(xs):
        m_col = idx + 1
        # Cuerpo principal cilíndrico-octogonal (z = 0.06..0.76 m)
        add_frustum(bm, (x, 0.0, 0.06), 0.17, 0.20, 0.70, segs=8, mat_idx=m_col, smooth=False)
        # Borde superior oscuro
        add_frustum(bm, (x, 0.0, 0.76), 0.21, 0.21, 0.05, segs=8, mat_idx=0, smooth=False)
        # Capucha con abertura frontal (-Y)
        add_frustum(bm, (x, 0.02, 0.81), 0.20, 0.14, 0.18, segs=8, mat_idx=m_col, smooth=False)
        # Etiqueta frontal blanca limpia
        add_box(bm, (x, -0.195, 0.52), (0.16, 0.02, 0.16), mat_idx=5)

    obj = finalize_game_mesh(
        "Tachos_Reciclaje", bm, mat_list, col_name,
        location=location, budget=BUDGETS["tachos_reciclaje"]
    )
    print(f"[KIT] Tachos_Reciclaje: {count_eval_tris(obj)} tris (max {BUDGETS['tachos_reciclaje']})")
    return obj


# ---------------------------------------------------------------------------
# 7. Arco de Entrada "Mi Parque Wanka" en el camino sur (180°, <= 5,000 tris)
# ---------------------------------------------------------------------------

def build_arco_entrada(mats, col_name="02_Mobiliario", location=(0.0, -35.8, 0.0)):
    """Arco colonial-andino de bienvenida 'Mi Parque Wanka' sobre el camino sur (180°)."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Piedra_Borde"],      # 0 piedra zócalo/molduras
        mats["Mat_Estuco_Crema"],      # 1 pilares y frontón
        mats["Mat_Madera_Balcon"],     # 2 vigas y tablero de letrero
        mats["Mat_Teja_Arcilla"],      # 3 tejado andino a dos aguas
        mats["Mat_Wanka_Rojo"],        # 4 friso ornamental wanka
        mats["Mat_Wanka_Turquesa"],    # 5 detalle wanka
        mats[MAT_LETRAS_LUZ],          # 6 rótulo luminoso "MI PARQUE WANKA"
    ]

    # Luz libre entre pilares: 3.60 m (camino tiene 2.60 m -> paso totalmente despejado!)
    x_pil = 2.15
    h_pil = 3.55

    for sx in (-1.0, 1.0):
        px = sx * x_pil
        # Zócalo de piedra
        add_box_z0(bm, px, 0.0, 0.0, 0.78, 0.78, 0.72, mat_idx=0)
        add_box_z0(bm, px, 0.0, 0.72, 0.84, 0.84, 0.10, mat_idx=0)
        # Fuste del pilar en estuco crema
        add_box_z0(bm, px, 0.0, 0.82, 0.62, 0.62, h_pil - 0.82, mat_idx=1)
        # Bandas ornamentales Wanka
        add_box_z0(bm, px, 0.0, 1.85, 0.66, 0.66, 0.22, mat_idx=4)
        add_box_z0(bm, px, 0.0, 2.07, 0.65, 0.65, 0.10, mat_idx=5)
        # Capitel moldeado
        add_box_z0(bm, px, 0.0, h_pil, 0.82, 0.82, 0.16, mat_idx=0)
        add_box_z0(bm, px, 0.0, h_pil + 0.16, 0.90, 0.90, 0.12, mat_idx=0)
        # Ménsulas de madera tallada que sostienen el dintel
        add_box(bm, (px - sx * 0.42, 0.0, h_pil - 0.22), (0.36, 0.22, 0.42),
                mat_idx=2, rot_euler=(0, sx * 0.55, 0))

    # Arco rebajado de madera y piedra que une los dos pilares (z = 3.35..3.95 m)
    segs_arc = 12
    arc_pts = []
    for i in range(segs_arc + 1):
        t = i / segs_arc
        ang = math.pi * (1.0 - t)
        ax = (x_pil - 0.25) * math.cos(ang)
        az = 3.35 + 0.58 * math.sin(ang)
        arc_pts.append((ax, 0.0, az))
    add_tube_along_path(bm, arc_pts, [0.16] * (segs_arc + 1), segs=6, mat_idx=0, smooth=False)

    # Friso superior con tablero del letrero "MI PARQUE WANKA" (z = 3.82..4.68 m)
    add_box_z0(bm, 0.0, 0.0, 3.82, 5.10, 0.64, 0.88, mat_idx=1)
    # Marco de madera del letrero en ambas caras (-Y exterior y +Y hacia el parque)
    for sy in (-1.0, 1.0):
        add_box(bm, (0.0, sy * 0.34, 4.26), (4.10, 0.08, 0.64), mat_idx=2)
        # Panel interior luminoso/dorado + franjas geométricas estilizadas
        add_box(bm, (0.0, sy * 0.38, 4.26), (3.80, 0.04, 0.48), mat_idx=6)
        # Rombos wanka flanqueando el rótulo
        for rx in (-2.18, 2.18):
            add_box(bm, (rx, sy * 0.35, 4.26), (0.26, 0.08, 0.26), mat_idx=4, rot_euler=(0, math.pi / 4, 0))
            add_box(bm, (rx, sy * 0.38, 4.26), (0.14, 0.06, 0.14), mat_idx=5, rot_euler=(0, math.pi / 4, 0))

    # Rótulo geométrico 3D legible "MI PARQUE WANKA" (bloques estilizados de letras en ambas caras)
    # Modelamos barras limpias para dar relieve real en el tablero
    def add_sign_bar(cx, cz, sx, sz, sy_sign):
        add_box(bm, (cx, sy_sign * 0.415, cz), (sx, 0.04, sz), mat_idx=2)

    for sy in (-1.0, 1.0):
        # Fila superior: 9 letras estilizadas ("MI PARQUE") + fila inferior: 5 ("WANKA")
        for i in range(9):
            lx = -1.48 + i * 0.37
            add_sign_bar(lx, 4.38, 0.22, 0.14, sy)
        for i in range(5):
            lx = -1.04 + i * 0.52
            add_sign_bar(lx, 4.14, 0.34, 0.14, sy)

    # Techo colonial andino de teja de arcilla a dos aguas sobre el arco (z = 4.70..5.45 m)
    add_gable_roof_solid(
        bm, 0.0, 0.0, 4.70, width_x=5.20, depth_y=0.90, ridge_h=0.68,
        overhang_x=0.38, overhang_y=0.38, thickness=0.14,
        mat_roof=3, mat_gable=1, ridge_along_x=True
    )

    obj = finalize_game_mesh(
        "Arco_Mi_Parque_Wanka", bm, mat_list, col_name,
        location=location, rotation=(0.0, 0.0, 0.0), budget=BUDGETS["arco_entrada"]
    )
    print(f"[KIT] Arco_Mi_Parque_Wanka: {count_eval_tris(obj)} tris (max {BUDGETS['arco_entrada']})")
    return obj


# ---------------------------------------------------------------------------
# 8. Banderines festivos entre los 8 faroles del parque (opcional liviano)
# ---------------------------------------------------------------------------

def build_banderines_parque(mats, col_name="02_Mobiliario"):
    """Guirnaldas de banderines andinos livianos tendidos entre los 8 faroles del parque."""
    bm = bmesh.new()
    mat_list = [
        mats["Mat_Hierro_Forjado"],  # 0 cuerda
        mats["Mat_Wanka_Rojo"],      # 1
        mats["Mat_Wanka_Dorado"],    # 2
        mats["Mat_Wanka_Turquesa"],  # 3
        mats["Mat_Wanka_Magenta"],   # 4
        mats["Mat_Wanka_Esmeralda"], # 5
    ]

    z_anchor = 4.08
    sag = 0.65
    n_flags = 10

    for i in range(len(PARK_LAMP_ANGLES)):
        a0 = PARK_LAMP_ANGLES[i]
        a1 = PARK_LAMP_ANGLES[(i + 1) % len(PARK_LAMP_ANGLES)]
        p0 = Vector((*polar_to_xy(PARK_LAMP_RADIUS, a0), z_anchor))
        p1 = Vector((*polar_to_xy(PARK_LAMP_RADIUS, a1), z_anchor))

        # Cuerda con catenaria liviana
        rope_pts = []
        for s in range(n_flags + 1):
            t = s / n_flags
            pt = p0.lerp(p1, t)
            pt.z -= sag * 4.0 * t * (1.0 - t)
            rope_pts.append(pt)
        add_tube_along_path(bm, rope_pts, [0.012] * len(rope_pts), segs=4, mat_idx=0, cap_start=False, cap_end=False)

        # Banderines (quads trapezoidales limpios: ancho superior 0.42 m, punta inferior 0.05 m)
        for s in range(n_flags):
            q0 = rope_pts[s]
            q1 = rope_pts[s + 1]
            # Recortar ligeramente los extremos del banderín
            pa = q0.lerp(q1, 0.14)
            pb = q0.lerp(q1, 0.86)
            mid = pa.lerp(pb, 0.5)
            d_tan = (pb - pa).normalized()
            pc = mid + Vector((0, 0, -0.36)) + d_tan * 0.025
            pd = mid + Vector((0, 0, -0.36)) - d_tan * 0.025
            va, vb, vc, vd = (bm.verts.new(p) for p in (pa, pb, pc, pd))
            m_idx = 1 + ((i * 3 + s) % 5)
            _safe_face(bm, [va, vb, vc, vd], mat_idx=m_idx)

    obj = finalize_game_mesh(
        "Banderines_Parque", bm, mat_list, col_name,
        location=(0.0, 0.0, 0.0), smart_uv=True
    )
    print(f"[KIT] Banderines_Parque: {count_eval_tris(obj)} tris")
    return obj


def build_all_park_kit(mats):
    """Construye todo el kit modular del parque (originales en biblioteca y piezas únicas en escena)."""
    ensure_collections()
    assets = {}
    assets["pileta"] = build_pileta_colonial(mats, col_name="02_Mobiliario")
    assets["letras"] = build_letras_huancayo(mats, col_name="03_Letras_Huancayo")
    assets["arco"] = build_arco_entrada(mats, col_name="02_Mobiliario", location=(0.0, -35.8, 0.0))
    assets["banderines"] = build_banderines_parque(mats, col_name="02_Mobiliario")
    # Variantes reutilizables colocadas temporalmente en 99_Biblioteca_Variantes (se ordenan en fila en Fase 8)
    assets["parcela"] = build_parcela_variant(mats, col_name="99_Biblioteca_Variantes", location=(-24.0, -250.0, 0.0))
    assets["banca"] = build_banca_variant(mats, col_name="99_Biblioteca_Variantes", location=(-18.0, -250.0, 0.0))
    assets["farol_parque"] = build_farol_parque_variant(mats, col_name="99_Biblioteca_Variantes", location=(-12.0, -250.0, 0.0))
    assets["tachos"] = build_tachos_reciclaje_variant(mats, col_name="99_Biblioteca_Variantes", location=(-6.0, -250.0, 0.0))
    return assets


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ensure_collections()
    mats = build_all_materials()
    build_all_park_kit(mats)
    save_blend()
    update_progreso(3)
    print("[FASE 3] COMPLETADA.")
