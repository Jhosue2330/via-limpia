"""Fase 6: Calles, veredas, suelo urbano, farola de avenida y fondo andino (cerros, Huaytapallana, nubes)."""
import math
import os
import random
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector

from config import (
    BLEND_PATH,
    SIDEWALK_INNER_R0,
    SIDEWALK_INNER_R1,
    AVENUE_R0,
    AVENUE_R1,
    AVENUE_CENTERLINE_R,
    SIDEWALK_OUTER_R0,
    SIDEWALK_OUTER_R1,
    RADIAL_AVE_WIDTH,
    RADIAL_AVE_R0,
    RADIAL_AVE_R1,
    RADIAL_SIDEWALK_W,
    STRAIGHT_PATH_ANGLES,
    HILLS_R,
    MOUNTAINS_R,
    MAT_FOCO,
    BUDGETS,
    polar_to_xy,
)
from geo_core import (
    ensure_collections,
    clear_collection_objects,
    add_box,
    add_box_z0,
    add_frustum,
    add_annulus_solid,
    add_quad_sphere,
    add_tube_along_path,
    _safe_face,
    finalize_game_mesh,
    count_eval_tris,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


# ---------------------------------------------------------------------------
# 1. Farola de Avenida (1 variante en 99_Biblioteca_Variantes, <= 1,500 tris)
#    Brazo orientado hacia -Y (al rotar -a, el brazo apunta hacia la pista circular!)
# ---------------------------------------------------------------------------

def build_farola_avenida_variant(mats, col_name="99_Biblioteca_Variantes", location=(28.0, -250.0, 0.0)):
    """Farola urbana de avenida con brazo curvo hacia -Y (hacia la pista) y luminaria Mat_Foco."""
    bm = bmesh.new()
    mat_list = [mats["Mat_Metal_Poste"], mats[MAT_FOCO], mats["Mat_Concreto_Gris"]]

    # Pedestal de concreto base
    add_frustum(bm, (0, 0, 0.0), 0.24, 0.20, 0.45, segs=8, mat_idx=2, cap_bot=False, smooth=False)
    # Poste metálico troncocónico (z = 0.45..6.80 m)
    add_frustum(bm, (0, 0, 0.45), 0.13, 0.075, 6.35, segs=8, mat_idx=0, cap_bot=False, smooth=True)

    # Brazo curvo proyectado hacia -Y (hacia la avenida circular cuando se coloca en r = 48.2 m!)
    arm_pts = [
        (0.0,  0.00, 6.72),
        (0.0, -0.35, 7.12),
        (0.0, -0.95, 7.36),
        (0.0, -1.55, 7.42),
    ]
    add_tube_along_path(bm, arm_pts, [0.062, 0.052, 0.044, 0.038], segs=6, mat_idx=0)
    # Riostra diagonal de refuerzo
    add_tube_along_path(bm, [(0, -0.05, 6.15), (0, -0.68, 7.22)], [0.024, 0.022], segs=4, mat_idx=0)

    # Cabeza luminaria aerodinámica + difusor luminoso Mat_Foco (en y = -1.68, z = 7.35)
    add_box(bm, (0.0, -1.68, 7.43), (0.34, 0.62, 0.11), mat_idx=0, rot_euler=(0.06, 0, 0))
    add_box(bm, (0.0, -1.68, 7.35), (0.28, 0.50, 0.06), mat_idx=1, rot_euler=(0.06, 0, 0))

    obj = finalize_game_mesh(
        "Farola_Avenida", bm, mat_list, col_name,
        location=location, budget=BUDGETS["farola_avenida"]
    )
    print(f"[CALLES] Farola_Avenida: {count_eval_tris(obj)} tris (max {BUDGETS['farola_avenida']})")
    return obj


# ---------------------------------------------------------------------------
# 2. Calles, veredas, sardineles, rampas, sumideros, pasos de cebra y suelo urbano
#    Presupuesto TOTAL en 06_Calles <= 60,000 tris
# ---------------------------------------------------------------------------

def build_streets_and_city_ground(mats):
    """Construye todas las vías, veredas, señalización vial y suelo urbano en `06_Calles`."""
    col_name = "06_Calles"
    clear_collection_objects(col_name)
    created = []

    # 1. Avenida circular de asfalto (r = 40.0..47.0 m) + línea central amarilla (r = 43.5 m) + pasos de cebra
    bm_ave = bmesh.new()
    # 0: asfalto, 1: línea amarilla, 2: paso de cebra blanco
    mat_ave = [mats["Mat_Asfalto"], mats["Mat_Linea_Amarilla"], mats["Mat_Paso_Cebra"]]

    # Calzada circular principal (z = -0.04..0.00 m)
    add_annulus_solid(bm_ave, (0, 0, -0.04), AVENUE_R0 - 0.15, AVENUE_R1 + 0.15, 0.04,
                      segs=72, mat_idx=0, skip_bottom=True)

    # Línea amarilla central en r = 43.5 m (dividida en 4 cuadrantes, interrumpida en los pasos de cebra)
    gap_cross = math.radians(6.8)
    for q in range(4):
        a0 = q * math.pi * 0.5 + gap_cross
        a1 = (q + 1) * math.pi * 0.5 - gap_cross
        add_annulus_solid(
            bm_ave, (0, 0, 0.004),
            AVENUE_CENTERLINE_R - 0.09, AVENUE_CENTERLINE_R + 0.09, 0.008,
            segs=16, mat_idx=1, a_start=a0, a_end=a1, skip_bottom=True
        )

    # Pasos de cebra en los 4 cruces cardinales (0°, 90°, 180°, 270°)
    for ang_deg in STRAIGHT_PATH_ANGLES:
        rot_z = -math.radians(ang_deg)
        rad = math.radians(ang_deg)
        dx, dy = math.sin(rad), math.cos(rad)
        px, py = math.cos(rad), -math.sin(rad)
        # 6 franjas blancas cruzando la pista circular (r = 40.5..46.5 m)
        for s_i in range(-2, 4):
            off = (s_i - 0.5) * 0.62
            cx = dx * AVENUE_CENTERLINE_R + px * off
            cy = dy * AVENUE_CENTERLINE_R + py * off
            add_box(bm_ave, (cx, cy, 0.007), (0.34, 5.60, 0.010), mat_idx=2, rot_euler=(0, 0, rot_z))
        # Paso de cebra cruzando el arranque de cada avenida radial (r = 48.0 m)
        for s_i in range(-4, 5):
            off = s_i * 0.96
            cx = dx * 48.2 + px * off
            cy = dy * 48.2 + py * off
            add_box(bm_ave, (cx, cy, 0.007), (0.48, 2.20, 0.010), mat_idx=2, rot_euler=(0, 0, rot_z))

    obj_ave = finalize_game_mesh("Avenida_Circular_Asfalto", bm_ave, mat_ave, col_name, smart_uv=True)
    created.append(obj_ave)

    # 2. Vereda interior (r = 38.5..40.0 m) y vereda exterior (r = 47.0..49.0 m) con sardineles, rampas y sumideros
    bm_sw = bmesh.new()
    # 0: vereda concreto, 1: sardinel amarillo, 2: rejilla hierro sumidero
    mat_sw = [mats["Mat_Vereda_Concreto"], mats["Mat_Sardinel"], mats["Mat_Hierro_Forjado"]]

    # Vereda interior continua (r = 38.5..39.84 m, h = 0.14 m) + sardinel (r = 39.84..40.0 m, h = 0.16 m)
    add_annulus_solid(bm_sw, (0, 0, 0.0), SIDEWALK_INNER_R0, SIDEWALK_INNER_R1 - 0.16, 0.14,
                      segs=72, mat_idx=0, skip_bottom=True)
    # Sardinel interior interrumpido solo en los 4 cruces peatonales para rampas
    gap_in_ramp = math.radians(3.4)
    for q in range(4):
        a0 = q * math.pi * 0.5 + gap_in_ramp
        a1 = (q + 1) * math.pi * 0.5 - gap_in_ramp
        add_annulus_solid(bm_sw, (0, 0, 0.0), SIDEWALK_INNER_R1 - 0.16, SIDEWALK_INNER_R1, 0.16,
                          segs=16, mat_idx=1, a_start=a0, a_end=a1, skip_bottom=True)

    # Vereda exterior (r = 47.0..49.0 m) dividida en 4 arcos entre las 4 avenidas radiales de 9.8 m!
    # Semiángulo que ocupa la avenida radial (ancho 9.8 m -> mitad 4.9 m) en r = 47.0 m:
    # asin(4.9 / 47.0) = 5.98° -> dejamos 6.2° libres para encuentro limpio!
    gap_out = math.radians(6.2)
    for q in range(4):
        a0 = q * math.pi * 0.5 + gap_out
        a1 = (q + 1) * math.pi * 0.5 - gap_out
        # Sardinel exterior frente a la pista circular (r = 47.0..47.18 m)
        add_annulus_solid(bm_sw, (0, 0, 0.0), SIDEWALK_OUTER_R0, SIDEWALK_OUTER_R0 + 0.18, 0.16,
                          segs=16, mat_idx=1, a_start=a0, a_end=a1, skip_bottom=True)
        # Vereda exterior (r = 47.18..49.0 m)
        add_annulus_solid(bm_sw, (0, 0, 0.0), SIDEWALK_OUTER_R0 + 0.18, SIDEWALK_OUTER_R1, 0.15,
                          segs=16, mat_idx=0, a_start=a0, a_end=a1, skip_bottom=True)

    # Rampas accesibles y sumideros en los 4 cruces cardinales
    for ang_deg in STRAIGHT_PATH_ANGLES:
        rot_z = -math.radians(ang_deg)
        rad = math.radians(ang_deg)
        dx, dy = math.sin(rad), math.cos(rad)
        px, py = math.cos(rad), -math.sin(rad)

        # Rampa peatonal en vereda interior bajando suavemente hacia la pista (r = 39.6..40.25 m)
        rx, ry = dx * 39.92, dy * 39.92
        add_box(bm_sw, (rx, ry, 0.065), (2.40, 0.72, 0.08), mat_idx=0, rot_euler=(0.18, 0, rot_z))

        # 2 sumideros metálicos de drenaje junto al sardinel interior a cada lado del cruce
        for s in (-1.0, 1.0):
            sx = dx * 40.28 + px * s * 2.45
            sy = dy * 40.28 + py * s * 2.45
            add_box(bm_sw, (sx, sy, 0.012), (0.68, 0.42, 0.025), mat_idx=2, rot_euler=(0, 0, rot_z))
            # Sumideros en vereda exterior junto a las esquinas
            sx2 = dx * 46.72 + px * s * 5.35
            sy2 = dy * 46.72 + py * s * 5.35
            add_box(bm_sw, (sx2, sy2, 0.012), (0.68, 0.42, 0.025), mat_idx=2, rot_euler=(0, 0, rot_z))

    obj_sw = finalize_game_mesh("Veredas_Circulares_y_Sardineles", bm_sw, mat_sw, col_name, smart_uv=True)
    created.append(obj_sw)

    # 3. 4 Avenidas Radiales (0°, 90°, 180°, 270°, ancho 9.8 m, r = 47.0..135.0 m) + veredas laterales
    bm_rad = bmesh.new()
    # 0: asfalto, 1: línea amarilla, 2: vereda concreto, 3: sardinel amarillo
    mat_rad = [mats["Mat_Asfalto"], mats["Mat_Linea_Amarilla"], mats["Mat_Vereda_Concreto"], mats["Mat_Sardinel"]]

    r_start_asph = AVENUE_R1 - 0.30
    len_asph = RADIAL_AVE_R1 - r_start_asph
    mid_asph = 0.5 * (r_start_asph + RADIAL_AVE_R1)

    len_sw = RADIAL_AVE_R1 - RADIAL_AVE_R0
    mid_sw = 0.5 * (RADIAL_AVE_R0 + RADIAL_AVE_R1)

    for ang_deg in STRAIGHT_PATH_ANGLES:
        rot_z = -math.radians(ang_deg)
        rad = math.radians(ang_deg)
        dx, dy = math.sin(rad), math.cos(rad)
        px, py = math.cos(rad), -math.sin(rad)

        # Calzada de asfalto (9.8 m de ancho)
        add_box(bm_rad, (dx * mid_asph, dy * mid_asph, -0.02), (RADIAL_AVE_WIDTH, len_asph, 0.04),
                mat_idx=0, rot_euler=(0, 0, rot_z), skip_bottom=True)

        # Línea central amarilla discontinua en la avenida radial
        r_dash = 52.0
        while r_dash < RADIAL_AVE_R1 - 3.0:
            add_box(bm_rad, (dx * r_dash, dy * r_dash, 0.007), (0.18, 3.6, 0.010),
                    mat_idx=1, rot_euler=(0, 0, rot_z), skip_bottom=True)
            r_dash += 7.2

        # Veredas y sardineles a ambos lados de cada avenida radial
        for s in (-1.0, 1.0):
            # Sardinel
            off_curb = RADIAL_AVE_WIDTH * 0.5 + 0.09
            add_box(bm_rad, (dx * mid_sw + px * s * off_curb, dy * mid_sw + py * s * off_curb, 0.08),
                    (0.18, len_sw, 0.16), mat_idx=3, rot_euler=(0, 0, rot_z), skip_bottom=True)
            # Vereda (2.2 m de ancho)
            off_sw = RADIAL_AVE_WIDTH * 0.5 + 0.18 + RADIAL_SIDEWALK_W * 0.5
            add_box(bm_rad, (dx * mid_sw + px * s * off_sw, dy * mid_sw + py * s * off_sw, 0.075),
                    (RADIAL_SIDEWALK_W, len_sw, 0.15), mat_idx=2, rot_euler=(0, 0, rot_z), skip_bottom=True)

    obj_rad = finalize_game_mesh("Avenidas_Radiales_y_Veredas", bm_rad, mat_rad, col_name, smart_uv=True)
    created.append(obj_rad)

    # 4. Suelo urbano (r = 49..135 m, dividido en 4 cuadrantes fuera de las avenidas radiales -> 0 Z-fighting!)
    #    + jardineras urbanas de piedra/tierra a lo largo de la vereda exterior
    bm_urb = bmesh.new()
    # 0: suelo urbano pavimento, 1: borde piedra jardinera, 2: tierra jardinera
    mat_urb = [mats["Mat_Suelo_Urbano"], mats["Mat_Piedra_Borde"], mats["Mat_Tierra_Parcela"]]

    # En cada cuadrante (entre +X/+Y, -X/+Y, -X/-Y, +X/-Y), construimos una malla polar limpia
    # respetando la banda libre de media calzada + vereda = 4.9 + 2.38 = 7.28 m respecto a ejes X e Y!
    half_clear = RADIAL_AVE_WIDTH * 0.5 + 0.18 + RADIAL_SIDEWALK_W  # 7.28 m
    segs_r = 6
    segs_a = 12
    for q in range(4):
        q_a0 = q * math.pi * 0.5
        q_a1 = (q + 1) * math.pi * 0.5
        grid = []
        for jr in range(segs_r + 1):
            r = RADIAL_AVE_R0 + (RADIAL_AVE_R1 - RADIAL_AVE_R0) * (jr / segs_r)
            # Margen angular para no pisar la avenida radial ni sus veredas
            ang_margin = math.asin(min(0.95, half_clear / r))
            a_min = q_a0 + ang_margin
            a_max = q_a1 - ang_margin
            row = []
            for ia in range(segs_a + 1):
                a = a_min + (a_max - a_min) * (ia / segs_a)
                row.append(bm_urb.verts.new((r * math.cos(a), r * math.sin(a), 0.04)))
            grid.append(row)
        for jr in range(segs_r):
            for ia in range(segs_a):
                _safe_face(bm_urb, [grid[jr][ia], grid[jr + 1][ia], grid[jr + 1][ia + 1], grid[jr][ia + 1]], mat_idx=0)

        # Jardineras urbanas en el anillo de vereda exterior (r = 50.1 m) en cada cuadrante
        for j_i in range(4):
            a_deg = q * 90.0 + 18.0 + j_i * 18.0
            jx, jy = polar_to_xy(50.1, a_deg)
            rot_z = -math.radians(a_deg)
            add_box_z0(bm_urb, jx, jy, 0.04, 1.90, 1.35, 0.24, mat_idx=1, rot_z=rot_z, skip_bottom=True)
            add_box_z0(bm_urb, jx, jy, 0.18, 1.62, 1.08, 0.12, mat_idx=2, rot_z=rot_z, skip_bottom=True)

    obj_urb = finalize_game_mesh("Suelo_Urbano_y_Jardineras", bm_urb, mat_urb, col_name, smart_uv=True)
    created.append(obj_urb)

    total_tris = sum(count_eval_tris(o) for o in created)
    print(f"[FASE 6] Calles y suelo urbano: {len(created)} objetos, {total_tris} tris (presupuesto {BUDGETS['calles_y_suelo']})")
    assert total_tris <= BUDGETS["calles_y_suelo"], f"Calles exceden presupuesto: {total_tris}"
    return created


# ---------------------------------------------------------------------------
# 3. Fondo Andino: Cerros (r~175 m, 9-28 m), Cordillera + Nevado Huaytapallana
#    (r~280 m, 32-100 m al NE) y Nubes 3D estilizadas (TOTAL <= 50,000 tris)
# ---------------------------------------------------------------------------

def _build_terrain_ring(bm, r_inner, r_outer, segs_ang, segs_rad, height_fn, mat_idx, smooth=True):
    """Malla topográfica anular 100 % quads con perfil radial acampanado."""
    rings = []
    for jr in range(segs_rad + 1):
        tr = jr / segs_rad
        r = r_inner + (r_outer - r_inner) * tr
        # Perfil de cresta suave: 0 en bordes interior y exterior, máximo en el centro-exterior
        ridge_profile = math.sin(math.pi * tr) ** 1.15
        ring = []
        for ia in range(segs_ang):
            a_ccw = 2.0 * math.pi * ia / segs_ang
            # Ángulo horario desde +Y (Norte) para ubicar el NE (25°..75°) con precisión!
            deg_cw = (90.0 - math.degrees(a_ccw)) % 360.0
            h = height_fn(deg_cw, tr) * ridge_profile
            ring.append(bm.verts.new((r * math.cos(a_ccw), r * math.sin(a_ccw), h - 0.4)))
        rings.append(ring)

    for jr in range(segs_rad):
        r0, r1 = rings[jr], rings[jr + 1]
        for ia in range(segs_ang):
            ni = (ia + 1) % segs_ang
            _safe_face(bm, [r0[ia], r1[ia], r1[ni], r0[ni]], mat_idx=mat_idx, smooth=smooth)


def build_andean_backdrop(mats):
    """Construye cerros cercanos, cordillera con Nevado Huaytapallana al NE, piso de valle y nubes 3D."""
    col_name = "12_Fondo_Montanas_Cielo"
    clear_collection_objects(col_name)
    created = []

    # 1. Extensión del suelo del Valle del Mantaro bajo la ciudad y hasta la cordillera (sin huecos en horizonte)
    bm_val = bmesh.new()
    rings = []
    for r in (133.0, 210.0, 345.0):
        ring = []
        for i in range(48):
            a = 2.0 * math.pi * i / 48
            ring.append(bm_val.verts.new((r * math.cos(a), r * math.sin(a), -0.45)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(48):
            ni = (i + 1) % 48
            _safe_face(bm_val, [rings[k][i], rings[k + 1][i], rings[k + 1][ni], rings[k][ni]], mat_idx=0)
    obj_val = finalize_game_mesh("Suelo_Valle_Mantaro", bm_val, [mats["Mat_Cerros_Andinos"]], col_name, smart_uv=True)
    created.append(obj_val)

    # 2. Cerros cercanos a r ≈ 175 m (alturas exactas entre 9 m y 28 m)
    def hills_height(deg_cw, tr):
        rad = math.radians(deg_cw)
        base = 17.5 + 5.5 * math.sin(rad * 3.0 + 0.5) + 3.8 * math.cos(rad * 7.0 - 0.9) + 2.2 * math.sin(rad * 13.0)
        # Bajar ligeramente a 0° (detrás de la Catedral) para dejar brillar su cúpula y torres contra el nevado/cielo
        d0 = abs(((deg_cw + 180.0) % 360.0) - 180.0)
        if d0 < 22.0:
            base *= 0.68 + 0.32 * (d0 / 22.0)
        # Variación transversal suave
        base *= (0.90 + 0.20 * math.sin(tr * math.pi * 2.5 + rad * 5.0))
        return max(9.0, min(28.0, base))

    bm_hills = bmesh.new()
    _build_terrain_ring(bm_hills, 136.0, 222.0, segs_ang=96, segs_rad=10, height_fn=hills_height, mat_idx=0)
    obj_hills = finalize_game_mesh("Cerros_Andinos", bm_hills, [mats["Mat_Cerros_Andinos"]], col_name, smart_uv=True)
    created.append(obj_hills)

    # 3. Cordillera exterior a r ≈ 280 m (32-84 m) con picos nevados del HUAYTAPALLANA hacia el Noreste (20°..78°)
    def cordillera_height(deg_cw, tr):
        rad = math.radians(deg_cw)
        # Cordillera base de 34 a 48 m en todo el horizonte (deja ver amplio cielo azul andino arriba!)
        h = (40.0
             + 5.5 * math.sin(rad * 4.0 + 1.2)
             + 4.5 * math.cos(rad * 9.0 - 0.4)
             + 3.0 * math.sin(rad * 17.0 + 0.8))
        # Macizo majestuoso del Nevado Huaytapallana al Noreste (picos principales en 30°, 48°, 65°)
        ne_boost = 0.0
        for peak_deg, peak_h, spread in [(28.0, 28.0, 12.0), (47.0, 38.0, 13.0), (64.0, 32.0, 12.0), (14.0, 16.0, 10.0)]:
            dist = abs(((deg_cw - peak_deg + 180.0) % 360.0) - 180.0)
            ne_boost += peak_h * math.exp(-((dist / spread) ** 2))
        ridge_detail = 1.0 + 0.10 * math.sin(rad * 23.0 + tr * 5.0)
        total = (h + ne_boost) * ridge_detail
        return max(32.0, min(84.0, total))

    bm_cord = bmesh.new()
    _build_terrain_ring(bm_cord, 212.0, 348.0, segs_ang=128, segs_rad=14, height_fn=cordillera_height, mat_idx=0, smooth=True)
    obj_cord = finalize_game_mesh("Cordillera_Huaytapallana", bm_cord, [mats["Mat_Cordillera_Nevado"]], col_name, smart_uv=True)
    created.append(obj_cord)

    # 4. Nubes 3D estilizadas (14 cúmulos esponjosos 100 % quads flotando en el cielo andino)
    bm_clouds = bmesh.new()
    rng_c = random.Random(2026)
    cloud_angles = [8, 30, 52, 78, 108, 138, 165, 195, 224, 255, 286, 314, 338, 355]
    for idx, ang in enumerate(cloud_angles):
        r_c = rng_c.uniform(165.0, 255.0)
        z_c = rng_c.uniform(86.0, 128.0)
        cx, cy = polar_to_xy(r_c, ang)
        scale_c = rng_c.uniform(0.95, 1.55)
        rot_a = math.radians(ang)
        tx, ty = math.cos(rot_a), -math.sin(rot_a)  # dirección tangencial

        # Cada nube: 5 esferas quad solapadas con base aplanada
        lobes = [
            ( 0.0,  0.0,  0.0, 9.0,  (1.5, 1.05, 0.72)),
            (-8.5,  1.2, -1.5, 6.8,  (1.3, 1.0,  0.66)),
            ( 8.8, -1.0, -1.2, 7.2,  (1.35, 1.0, 0.68)),
            (-3.8, -1.5,  3.2, 6.4,  (1.15, 0.95, 0.78)),
            ( 4.2,  1.4,  2.8, 6.0,  (1.15, 0.95, 0.75)),
        ]
        for lx, ly, lz, rad_l, sc in lobes:
            px = cx + (tx * lx - ty * ly) * scale_c
            py = cy + (ty * lx + tx * ly) * scale_c
            pz = z_c + lz * scale_c
            add_quad_sphere(bm_clouds, (px, py, pz), rad_l * scale_c, subdivs=2, mat_idx=0, scale=sc, smooth=True)

    obj_clouds = finalize_game_mesh("Nubes_3D_Andinas", bm_clouds, [mats["Mat_Nube_Estilizada"]], col_name, smart_uv=True)
    # Desactivar sombra proyectada por las nubes para que no generen manchas oscuras sobre el valle/ciudad
    if hasattr(obj_clouds, "visible_shadow"):
        obj_clouds.visible_shadow = False
    created.append(obj_clouds)

    total_tris = sum(count_eval_tris(o) for o in created)
    print(f"[FASE 6] Fondo andino y nubes: {len(created)} objetos, {total_tris} tris (presupuesto {BUDGETS['fondo_montanas_nubes']})")
    assert total_tris <= BUDGETS["fondo_montanas_nubes"], f"Fondo excede presupuesto: {total_tris}"
    return created


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ensure_collections()
    mats = build_all_materials()
    build_farola_avenida_variant(mats)
    build_streets_and_city_ground(mats)
    build_andean_backdrop(mats)
    save_blend()
    update_progreso(6)
    print("[FASE 6] COMPLETADA.")
