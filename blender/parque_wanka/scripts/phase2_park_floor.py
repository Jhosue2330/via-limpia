"""Fase 2: Piso completo del parque y blockout exacto de la distribución (01_Suelo_y_Plaza)."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector

from config import (
    PLAZA_RADIUS,
    STRAIGHT_PATH_ANGLES,
    STRAIGHT_PATH_WIDTH,
    STRAIGHT_PATH_R_START,
    STRAIGHT_PATH_R_END,
    RING_PATH_RADIUS,
    RING_PATH_WIDTH,
    LAWN_R_END,
    MEADOW_R_END,
    LETTERS_RADIUS,
    LETTERS_ANGLE_START,
    LETTERS_ANGLE_END,
    BUDGETS,
    RENDERS_DIR,
)
from geo_core import (
    clear_scene_completely,
    ensure_collections,
    clear_collection_objects,
    add_box,
    add_annulus_solid,
    cap_even_ring_quads,
    _safe_face,
    finalize_game_mesh,
    count_eval_tris,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


def _build_annular_ground(bm, r_in, r_out, segs_ang, segs_rad, z_base, mat_idx,
                          undulate=False):
    """Construye un disco anular 100 % quads con espesor sólido inferior."""
    rings_top = []
    rings_bot = []
    z_bot = z_base - 0.25

    for j in range(segs_rad + 1):
        tr = j / segs_rad
        r = r_in + (r_out - r_in) * tr
        ring_t = []
        ring_b = []
        for i in range(segs_ang):
            a = 2.0 * math.pi * i / segs_ang  # rad desde +X CCW
            x = r * math.cos(a)
            y = r * math.sin(a)
            z = z_base
            if undulate and 0 < j < segs_rad:
                # Suave ondulación natural SOLO lejos de los 4 caminos rectos y de las letras
                deg_from_y = (90.0 - math.degrees(a)) % 360.0
                dist_card = min(
                    abs(((deg_from_y - c + 180.0) % 360.0) - 180.0)
                    for c in (0.0, 90.0, 180.0, 270.0)
                )
                in_letters = (22.0 <= deg_from_y <= 68.0 and 29.0 <= r <= 35.5)
                if dist_card > 8.0 and not in_letters:
                    fade = min(1.0, (dist_card - 8.0) / 10.0) * math.sin(math.pi * tr)
                    z += fade * (0.14 * math.sin(a * 5.0 + 0.6) + 0.08 * math.cos(a * 9.0))
            ring_t.append(bm.verts.new((x, y, z)))
            if j in (0, segs_rad):
                ring_b.append(bm.verts.new((x, y, z_bot)))
        rings_top.append(ring_t)
        if j in (0, segs_rad):
            rings_bot.append(ring_b)

    for j in range(segs_rad):
        r0, r1 = rings_top[j], rings_top[j + 1]
        for i in range(segs_ang):
            ni = (i + 1) % segs_ang
            _safe_face(bm, [r0[i], r1[i], r1[ni], r0[ni]], mat_idx=mat_idx, smooth=undulate)

    # Paredes perimetrales interior y exterior (sólido limpio sin bordes abiertos flotantes)
    for i in range(segs_ang):
        ni = (i + 1) % segs_ang
        _safe_face(bm, [rings_bot[1][i], rings_bot[1][ni], rings_top[-1][ni], rings_top[-1][i]], mat_idx=mat_idx)
        _safe_face(bm, [rings_bot[0][ni], rings_bot[0][i], rings_top[0][i], rings_top[0][ni]], mat_idx=mat_idx)


def build_park_floor(mats):
    """Construye todos los elementos del piso del parque en `01_Suelo_y_Plaza`."""
    col_name = "01_Suelo_y_Plaza"
    clear_collection_objects(col_name)
    created = []

    # 1. Plaza central de piedra (r = 9.0 m) con franja decorativa terracota estilo Plaza Constitución
    bm = bmesh.new()
    # Base circular sólida hasta r = 9.0 m (z = 0.04 m)
    segs = 64
    radii_mat = [
        (0.0,  5.2, 0),  # centro bajo pileta y halo
        (5.2,  8.15, 0), # laja gris principal
        (8.15, 8.75, 1), # franja decorativa terracota rosada (ref. Plaza Constitución)
        (8.75, PLAZA_RADIUS, 2), # borde claro perimetral
    ]
    # Disco central interno (r=5.2) cerrado con quads
    ring_c_top = []
    ring_c_bot = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_c_top.append(bm.verts.new((5.2 * ca, 5.2 * sa, 0.04)))
        ring_c_bot.append(bm.verts.new((5.2 * ca, 5.2 * sa, -0.10)))
    cap_even_ring_quads(bm, ring_c_top, mat_idx=0, flip=False)

    # Anillos concéntricos de la plaza
    prev_ring = ring_c_top
    for r0, r1, m_idx in radii_mat[1:]:
        z_top = 0.045 if m_idx == 1 else (0.065 if m_idx == 2 else 0.04)
        cur_ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            cur_ring.append(bm.verts.new((r1 * math.cos(a), r1 * math.sin(a), z_top)))
        for i in range(segs):
            ni = (i + 1) % segs
            _safe_face(bm, [prev_ring[i], cur_ring[i], cur_ring[ni], prev_ring[ni]], mat_idx=m_idx)
        prev_ring = cur_ring

    # Borde vertical exterior de la plaza hasta z = -0.10
    outer_bot = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        outer_bot.append(bm.verts.new((PLAZA_RADIUS * math.cos(a), PLAZA_RADIUS * math.sin(a), -0.10)))
    for i in range(segs):
        ni = (i + 1) % segs
        _safe_face(bm, [outer_bot[i], outer_bot[ni], prev_ring[ni], prev_ring[i]], mat_idx=2)

    obj_plaza = finalize_game_mesh(
        "Plaza_Central_Piedra",
        bm,
        [mats["Mat_Laja_Plaza"], mats["Mat_Piedra_Terracota"], mats["Mat_Piedra_Borde"]],
        col_name,
        smart_uv=True,
    )
    created.append(obj_plaza)

    # 2. Césped cuidado (r = 9.0..24.0 m)
    bm_lawn = bmesh.new()
    _build_annular_ground(bm_lawn, PLAZA_RADIUS - 0.05, LAWN_R_END, 64, 6, 0.0, mat_idx=0, undulate=False)
    obj_lawn = finalize_game_mesh(
        "Cesped_Cuidado", bm_lawn, [mats["Mat_Cesped_Cuidado"]], col_name, smart_uv=True
    )
    created.append(obj_lawn)

    # 3. Pradera natural (r = 24.0..38.5 m)
    bm_mead = bmesh.new()
    _build_annular_ground(bm_mead, LAWN_R_END - 0.05, MEADOW_R_END + 0.05, 64, 8, 0.0, mat_idx=0, undulate=True)
    obj_mead = finalize_game_mesh(
        "Pradera_Natural", bm_mead, [mats["Mat_Pradera_Natural"]], col_name, smart_uv=True
    )
    created.append(obj_mead)

    # 4. 4 Caminos rectos de piedra (0°, 90°, 180°, 270°, ancho 2.6 m, r = 4.5..38.5 m)
    bm_paths = bmesh.new()
    w = STRAIGHT_PATH_WIDTH
    w_in = w - 0.36  # franja central de piedra + dos bandas de borde terracota/piedra
    curb_w = 0.16
    r0 = STRAIGHT_PATH_R_START
    r1 = STRAIGHT_PATH_R_END
    length = r1 - r0
    r_mid = 0.5 * (r0 + r1)

    ring_in = RING_PATH_RADIUS - RING_PATH_WIDTH * 0.5
    ring_out = RING_PATH_RADIUS + RING_PATH_WIDTH * 0.5

    for ang_deg in STRAIGHT_PATH_ANGLES:
        rot_z = -math.radians(ang_deg)
        rad = math.radians(ang_deg)
        dx, dy = math.sin(rad), math.cos(rad)
        # Dirección perpendicular a la derecha
        px, py = math.cos(rad), -math.sin(rad)

        # Calzada principal del camino (z = 0.055 m sobre césped y plaza)
        cx, cy = dx * r_mid, dy * r_mid
        add_box(bm_paths, (cx, cy, 0.0175), (w_in, length, 0.075), mat_idx=0, rot_euler=(0, 0, rot_z))

        # Bandas laterales decorativas terracota dentro del ancho 2.6 m
        side_off = (w_in + 0.18) * 0.5
        for s in (-1.0, 1.0):
            sx_c = cx + px * s * side_off
            sy_c = cy + py * s * side_off
            add_box(bm_paths, (sx_c, sy_c, 0.020), (0.18, length, 0.080), mat_idx=1, rot_euler=(0, 0, rot_z))

        # Bordes / sardineles bajos de piedra a ambos lados (desde r=9.0 hasta r=38.5,
        # interrumpidos en el cruce con el camino circular r=16.2..17.6)
        curb_off = w * 0.5 + curb_w * 0.5
        for seg_a, seg_b in ((PLAZA_RADIUS, ring_in), (ring_out, r1)):
            seg_len = seg_b - seg_a
            seg_mid = 0.5 * (seg_a + seg_b)
            for s in (-1.0, 1.0):
                bx = dx * seg_mid + px * s * curb_off
                by = dy * seg_mid + py * s * curb_off
                add_box(bm_paths, (bx, by, 0.035), (curb_w, seg_len, 0.11), mat_idx=2, rot_euler=(0, 0, rot_z))

    obj_straight = finalize_game_mesh(
        "Caminos_Rectos_Piedra",
        bm_paths,
        [mats["Mat_Piedra_Camino"], mats["Mat_Piedra_Terracota"], mats["Mat_Piedra_Borde"]],
        col_name,
        smart_uv=True,
    )
    created.append(obj_straight)

    # 5. Camino circular de piedra (r = 16.9 m, ancho 1.4 m -> r = 16.2..17.6 m)
    bm_ring = bmesh.new()
    # Base del anillo (z = 0.052 m)
    add_annulus_solid(
        bm_ring, (0.0, 0.0, -0.02),
        RING_PATH_RADIUS - RING_PATH_WIDTH * 0.5,
        RING_PATH_RADIUS + RING_PATH_WIDTH * 0.5,
        0.072, segs=64, mat_idx=0, skip_bottom=True
    )
    # Bordes interior y exterior en los 4 cuadrantes (libres donde cruzan los 4 caminos rectos)
    # Mitad angular del camino recto en r=16.9 m: atan((1.3 + 0.16) / 16.2) ~ 5.2°
    gap_rad = math.radians(5.8)
    for q in range(4):
        a0 = q * (math.pi * 0.5) + gap_rad
        a1 = (q + 1) * (math.pi * 0.5) - gap_rad
        # Borde interior
        add_annulus_solid(
            bm_ring, (0.0, 0.0, -0.02),
            ring_in - 0.12, ring_in, 0.10, segs=14, mat_idx=1,
            a_start=a0, a_end=a1, skip_bottom=True
        )
        # Borde exterior
        add_annulus_solid(
            bm_ring, (0.0, 0.0, -0.02),
            ring_out, ring_out + 0.12, 0.10, segs=14, mat_idx=1,
            a_start=a0, a_end=a1, skip_bottom=True
        )

    obj_ring = finalize_game_mesh(
        "Camino_Circular_Piedra",
        bm_ring,
        [mats["Mat_Piedra_Camino"], mats["Mat_Piedra_Borde"]],
        col_name,
        smart_uv=True,
    )
    created.append(obj_ring)

    total_tris = sum(count_eval_tris(o) for o in created)
    print(f"[FASE 2] Piso del parque creado: {len(created)} objetos, {total_tris} tris (presupuesto {BUDGETS['park_floor']})")
    assert total_tris <= BUDGETS["park_floor"], f"Piso excede presupuesto: {total_tris}"
    return created


def render_quick_blockout_ortho():
    """Render ortográfico rápido para verificar al centímetro la Fase 2."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024

    # Luz solar simple temporal
    world = bpy.data.worlds.new("World_Check")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.75, 0.85, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 1.2
    scene.world = world

    cam_data = bpy.data.cameras.new("Cam_Ortho_Check")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 88.0
    cam_obj = bpy.data.objects.new("Cam_Ortho_Check", cam_data)
    cam_obj.location = (0.0, 0.0, 120.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    os.makedirs(RENDERS_DIR, exist_ok=True)
    out_path = os.path.join(RENDERS_DIR, "_check_fase2_planta.png")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    # Limpiar objetos temporales de prueba
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    bpy.data.worlds.remove(world)
    scene.world = None
    print(f"[FASE 2] Verificación ortográfica guardada en {out_path}")


if __name__ == "__main__":
    clear_scene_completely()
    ensure_collections()
    mats = build_all_materials()
    build_park_floor(mats)
    render_quick_blockout_ortho()
    save_blend()
    update_progreso(2)
    print("[FASE 2] COMPLETADA.")
