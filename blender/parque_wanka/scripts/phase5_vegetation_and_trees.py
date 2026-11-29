"""Fase 5: 8 Árboles Nativos × 5 Etapas (40 modelos) y 12 variantes de vegetación y rocas."""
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
    TREE_SPECIES,
    BUDGETS,
)
from geo_core import (
    ensure_collections,
    clear_collection_objects,
    add_box,
    add_box_z0,
    add_frustum,
    add_quad_sphere,
    add_tube_along_path,
    add_diamond_leaf_quad,
    finalize_game_mesh,
    count_eval_tris,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


# ---------------------------------------------------------------------------
# Helpers orgánicos 100 % quads para botánica estilizada-realista
# ---------------------------------------------------------------------------

def _jitter_fn(seed, amp=0.14):
    """Genera función determinista de deformación orgánica para copas y rocas."""
    s1 = seed * 1.7 + 0.3
    s2 = seed * 2.9 + 1.1
    def fn(v: Vector) -> float:
        n = (math.sin(v.x * 3.7 + s1) * math.cos(v.y * 4.1 + s2)
             + 0.6 * math.sin(v.z * 5.2 + s1 - s2))
        return 1.0 + amp * n
    return fn


def _add_mound_and_seed(bm, mat_soil, mat_bark, mat_leaf, scale=1.0):
    """Etapa 0 (semilla): pequeño montículo de tierra, semilla y dos hojitas brotando."""
    add_quad_sphere(bm, (0, 0, 0.015 * scale), 0.16 * scale, subdivs=1, mat_idx=mat_soil,
                    scale=(1.2, 1.2, 0.36))
    # Semilla a un lado
    add_quad_sphere(bm, (-0.045 * scale, -0.02 * scale, 0.055 * scale), 0.032 * scale, subdivs=1,
                    mat_idx=mat_bark, scale=(1.3, 0.9, 0.8))
    # Tallito vertical
    pts = [(0, 0, 0.04 * scale), (0.006 * scale, 0, 0.12 * scale), (0.01 * scale, 0, 0.18 * scale)]
    add_tube_along_path(bm, pts, [0.012 * scale, 0.009 * scale, 0.006 * scale], segs=4, mat_idx=mat_leaf)
    # Dos cotiledones
    for sx in (-1.0, 1.0):
        add_diamond_leaf_quad(
            bm, (0.01 * scale, 0, 0.17 * scale),
            Vector((sx * 0.85, 0.15 * sx, 0.55)), Vector((0, 0, 1)),
            length=0.095 * scale, width=0.048 * scale, mat_idx=mat_leaf, bend=0.18
        )


def _add_sprout(bm, height, mat_soil, mat_bark, mat_leaf, n_leaves=6):
    """Etapa 1 (brote): tallo joven con hojas alternas y montículo base."""
    add_quad_sphere(bm, (0, 0, 0.015), 0.18, subdivs=1, mat_idx=mat_soil, scale=(1.2, 1.2, 0.32))
    pts = [
        (0.0, 0.0, 0.03),
        (0.015, -0.01, height * 0.35),
        (-0.01, 0.015, height * 0.72),
        (0.005, 0.0, height * 0.96),
    ]
    add_tube_along_path(bm, pts, [0.020, 0.015, 0.011, 0.007], segs=4, mat_idx=mat_bark)
    for i in range(n_leaves):
        t = 0.28 + 0.68 * (i / max(1, n_leaves - 1))
        ang = i * 2.39996  # ángulo áureo
        z = height * t
        d = Vector((math.cos(ang), math.sin(ang), 0.45 + 0.25 * t))
        add_diamond_leaf_quad(
            bm, (0, 0, z), d, Vector((0, 0, 1)),
            length=0.14 + 0.06 * (1.0 - t), width=0.075, mat_idx=mat_leaf, bend=0.16
        )


def _add_trunk_with_roots(bm, height, r_base, r_top, mat_bark, bend_x=0.08, bend_y=0.05,
                          segs=6, n_roots=4, seed=1):
    """Tronco orgánico con raíces acampanadas en la base (z = 0)."""
    pts = [
        Vector((0.0, 0.0, 0.0)),
        Vector((bend_x * 0.35, bend_y * 0.3, height * 0.28)),
        Vector((bend_x * 0.90, -bend_y * 0.4, height * 0.62)),
        Vector((bend_x * 0.45, bend_y * 0.6, height)),
    ]
    radii = [r_base * 1.22, r_base * 0.85, (r_base + r_top) * 0.52, r_top]
    add_tube_along_path(bm, pts, radii, segs=segs, mat_idx=mat_bark, cap_start=False, cap_end=True)

    # Raíces superficiales
    for i in range(n_roots):
        a = (2.0 * math.pi * i / n_roots) + 0.3 * seed
        ca, sa = math.cos(a), math.sin(a)
        r_pts = [
            Vector((ca * r_base * 0.55, sa * r_base * 0.55, height * 0.12)),
            Vector((ca * r_base * 1.35, sa * r_base * 1.35, height * 0.045)),
            Vector((ca * r_base * 2.05, sa * r_base * 2.05, 0.01)),
        ]
        add_tube_along_path(bm, r_pts, [r_base * 0.42, r_base * 0.26, r_base * 0.11], segs=4, mat_idx=mat_bark)
    return pts[-1]


def _add_foliage_puff(bm, center, radius, mat_leaf, seed=1, subdivs=2, scale=(1.0, 1.0, 0.85)):
    """Masa orgánica de follaje 100 % quads."""
    add_quad_sphere(bm, center, radius, subdivs=subdivs, mat_idx=mat_leaf,
                    scale=scale, smooth=True, jitter_fn=_jitter_fn(seed, 0.14))


# ---------------------------------------------------------------------------
# Constructores específicos para cada una de las 8 especies nativas
# ---------------------------------------------------------------------------

def _build_cantuta(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza, 2 follaje, 3 flor cantuta roja, 4 punta amarilla
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=0.95)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=7)
        return

    # Arbusto multi-tallo arqueado (etapas 2, 3, 4)
    n_stems = {2: 3, 3: 5, 4: 6}[stage]
    for i in range(n_stems):
        a = (2.0 * math.pi * i / n_stems) + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(a), math.sin(a)
        reach = h * (0.48 + 0.18 * (i % 2))
        stem_h = h * rng.uniform(0.80, 1.00)
        pts = [
            Vector((ca * 0.03, sa * 0.03, 0.0)),
            Vector((ca * reach * 0.40, sa * reach * 0.40, stem_h * 0.48)),
            Vector((ca * reach * 0.85, sa * reach * 0.85, stem_h * 0.86)),
            Vector((ca * reach * 1.12, sa * reach * 1.12, stem_h * 0.78)),
        ]
        r0 = 0.045 if stage == 4 else (0.035 if stage == 3 else 0.025)
        add_tube_along_path(bm, pts, [r0, r0 * 0.72, r0 * 0.48, r0 * 0.25], segs=4, mat_idx=1)
        # Follaje a lo largo de la rama arqueada
        for k, pt in enumerate(pts[1:]):
            rad = (0.18 + 0.08 * (stage - 2)) * (0.95 - 0.12 * k)
            _add_foliage_puff(bm, pt + Vector((0, 0, 0.06)), rad, 2, seed=i * 10 + k, subdivs=1, scale=(1.1, 1.1, 0.8))

        # Etapa 4 (y algunos brotes en 3): flores tubulares colgantes rojo-amarillo (campanas de cantuta!)
        if stage >= 3:
            n_fl = 4 if stage == 4 else 1
            for f_i in range(n_fl):
                fa = a + (f_i - 1.5) * 0.35
                base_p = pts[2].lerp(pts[3], 0.3 + 0.6 * (f_i / max(1, n_fl))) + Vector((math.cos(fa) * 0.16, math.sin(fa) * 0.16, -0.02))
                # Campana roja colgante + borde amarillo
                add_frustum(bm, base_p - Vector((0, 0, 0.13)), 0.048, 0.018, 0.13, segs=6, mat_idx=3, smooth=True)
                add_frustum(bm, base_p - Vector((0, 0, 0.16)), 0.056, 0.046, 0.035, segs=6, mat_idx=4, smooth=True)

    # Centro arbustivo denso
    _add_foliage_puff(bm, (0, 0, h * 0.56), h * 0.32, 2, seed=99, subdivs=2, scale=(1.1, 1.1, 0.85))


def _build_molle(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza, 2 follaje molle, 3 bayas rosadas
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=8)
        return

    trunk_h = h * 0.42
    r_base = {2: 0.09, 3: 0.22, 4: 0.36}[stage]
    top = _add_trunk_with_roots(bm, trunk_h, r_base, r_base * 0.58, 1, bend_x=0.18, bend_y=-0.10, segs=6, n_roots=5, seed=2)

    n_boughs = {2: 4, 3: 6, 4: 7}[stage]
    for i in range(n_boughs):
        a = (2.0 * math.pi * i / n_boughs) + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(a), math.sin(a)
        spread = h * (0.34 if stage == 4 else 0.28) * rng.uniform(0.85, 1.15)
        bh = h * rng.uniform(0.76, 0.94)
        p1 = top + Vector((ca * spread * 0.5, sa * spread * 0.5, (bh - trunk_h) * 0.65))
        p2 = top + Vector((ca * spread, sa * spread, bh - trunk_h - 0.15))
        add_tube_along_path(bm, [top, p1, p2], [r_base * 0.45, r_base * 0.28, r_base * 0.12], segs=4, mat_idx=1)

        # Copa llorona: masas alargadas verticalmente cayendo suavemente
        puff_r = h * (0.165 if stage == 4 else 0.15)
        _add_foliage_puff(bm, p2 + Vector((0, 0, 0.12)), puff_r, 2, seed=i * 7 + stage, subdivs=2, scale=(1.15, 1.15, 0.95))
        # Mechones colgantes (aspecto llorón del molle)
        n_drape = 3 if stage == 4 else (2 if stage == 3 else 1)
        for d_i in range(n_drape):
            da = a + (d_i - 1) * 0.55
            dp = p2 + Vector((math.cos(da) * puff_r * 0.72, math.sin(da) * puff_r * 0.72, -puff_r * 0.75))
            _add_foliage_puff(bm, dp, puff_r * 0.55, 2, seed=i * 23 + d_i, subdivs=1, scale=(0.65, 0.65, 1.65))
            # Racimos de bayas rosadas colgantes en etapa 4
            if stage == 4:
                bp = dp + Vector((math.cos(da) * 0.18, math.sin(da) * 0.18, -puff_r * 0.45))
                add_quad_sphere(bm, bp, 0.13, subdivs=1, mat_idx=3, scale=(0.7, 0.7, 1.5))

    # Corona superior
    _add_foliage_puff(bm, top + Vector((0, 0, h * 0.42)), h * 0.24, 2, seed=55, subdivs=2, scale=(1.25, 1.25, 0.78))


def _build_aliso(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza clara aliso, 2 follaje oscuro, 3 amentos marrones
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=7)
        return

    # Tronco recto y claro (como abedul andino)
    r_base = {2: 0.08, 3: 0.18, 4: 0.28}[stage]
    _add_trunk_with_roots(bm, h * 0.84, r_base, r_base * 0.18, 1, bend_x=0.05, bend_y=0.03, segs=6, n_roots=4, seed=3)

    # Copa alta ovalada / piramidal formada por niveles concéntricos de ramas y follaje
    n_tiers = {2: 3, 3: 5, 4: 6}[stage]
    for t_i in range(n_tiers):
        ft = t_i / max(1, n_tiers - 1)
        z = h * (0.34 + 0.56 * ft)
        # Perfil ovoide-piramidal (más ancho abajo-medio, esbelto arriba)
        tier_r = h * 0.24 * math.sin(math.pi * (0.20 + 0.72 * ft))
        n_clumps = max(3, int(6 - 2 * ft)) if stage >= 3 else 3
        for c_i in range(n_clumps):
            a = (2.0 * math.pi * c_i / n_clumps) + t_i * 0.7
            ca, sa = math.cos(a), math.sin(a)
            p_end = Vector((ca * tier_r, sa * tier_r, z + 0.15))
            add_tube_along_path(bm, [(0, 0, z - 0.20), p_end], [r_base * 0.28, r_base * 0.08], segs=4, mat_idx=1)
            puff_r = tier_r * 0.62 + 0.25
            _add_foliage_puff(bm, p_end, puff_r, 2, seed=t_i * 19 + c_i, subdivs=1 if stage == 2 else 2, scale=(1.0, 1.0, 0.90))
            # Amentos (catkins) marrones colgantes en etapa 4
            if stage == 4 and (c_i + t_i) % 2 == 0:
                cp = p_end + Vector((ca * puff_r * 0.75, sa * puff_r * 0.75, -puff_r * 0.55))
                add_frustum(bm, cp - Vector((0, 0, 0.28)), 0.04, 0.025, 0.28, segs=4, mat_idx=3)

    # Cima ovalada
    _add_foliage_puff(bm, (0, 0, h * 0.90), h * 0.13, 2, seed=88, subdivs=2, scale=(0.85, 0.85, 1.25))


def _build_quishuar(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza, 2 follaje gris-verdoso, 3 flores naranjas globosas
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=8)
        return

    trunk_h = h * 0.44
    r_base = {2: 0.08, 3: 0.19, 4: 0.30}[stage]
    top = _add_trunk_with_roots(bm, trunk_h, r_base, r_base * 0.55, 1, bend_x=-0.16, bend_y=0.12, segs=6, n_roots=4, seed=4)

    n_boughs = {2: 4, 3: 6, 4: 7}[stage]
    for i in range(n_boughs):
        a = (2.0 * math.pi * i / n_boughs) + 0.25
        ca, sa = math.cos(a), math.sin(a)
        rad_out = h * 0.24 * rng.uniform(0.85, 1.15)
        bz = h * rng.uniform(0.60, 0.82)
        p_end = Vector((ca * rad_out, sa * rad_out, bz))
        add_tube_along_path(bm, [top, p_end], [r_base * 0.42, r_base * 0.14], segs=4, mat_idx=1)
        pr = h * 0.19
        _add_foliage_puff(bm, p_end, pr, 2, seed=i * 11 + 4, subdivs=2, scale=(1.05, 1.05, 0.95))
        # Flores globosas naranja intenso salpicando toda la copa en etapa 4
        if stage == 4:
            for fl_k in range(4):
                fa = a + fl_k * 1.55
                fp = p_end + Vector((math.cos(fa) * pr * 0.85, math.sin(fa) * pr * 0.85, pr * rng.uniform(-0.15, 0.55)))
                add_quad_sphere(bm, fp, 0.14, subdivs=1, mat_idx=3)

    # Cúpula redonda densa gris-verdosa
    crown_c = Vector((0, 0, h * 0.72))
    _add_foliage_puff(bm, crown_c, h * 0.28, 2, seed=44, subdivs=2, scale=(1.12, 1.12, 0.92))
    if stage == 4:
        for k in range(8):
            a = k * (math.pi * 0.25)
            fp = crown_c + Vector((math.cos(a) * h * 0.22, math.sin(a) * h * 0.22, h * 0.20))
            add_quad_sphere(bm, fp, 0.15, subdivs=1, mat_idx=3)


def _build_chachacomo(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza rojiza, 2 follaje verde intenso, 3 flores blancas en panícula
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=7)
        return

    trunk_h = h * 0.42
    r_base = {2: 0.08, 3: 0.20, 4: 0.32}[stage]
    top = _add_trunk_with_roots(bm, trunk_h, r_base, r_base * 0.58, 1, bend_x=0.14, bend_y=0.08, segs=6, n_roots=5, seed=5)

    n_boughs = {2: 4, 3: 6, 4: 7}[stage]
    for i in range(n_boughs):
        a = (2.0 * math.pi * i / n_boughs) + 0.15
        ca, sa = math.cos(a), math.sin(a)
        rad_out = h * 0.28 * rng.uniform(0.85, 1.15)
        bz = h * rng.uniform(0.62, 0.84)
        p_end = Vector((ca * rad_out, sa * rad_out, bz))
        add_tube_along_path(bm, [top, p_end], [r_base * 0.45, r_base * 0.14], segs=4, mat_idx=1)
        pr = h * 0.18
        _add_foliage_puff(bm, p_end, pr, 2, seed=i * 13 + 5, subdivs=2, scale=(1.12, 1.12, 0.90))
        # Racimos erectos de flores blancas en etapa 4
        if stage == 4:
            for k in range(3):
                fa = a + (k - 1) * 0.85
                fp = p_end + Vector((math.cos(fa) * pr * 0.72, math.sin(fa) * pr * 0.72, pr * 0.68))
                add_frustum(bm, fp, 0.09, 0.04, 0.28, segs=6, mat_idx=3, smooth=True)

    crown_c = Vector((0, 0, h * 0.74))
    _add_foliage_puff(bm, crown_c, h * 0.27, 2, seed=65, subdivs=2, scale=(1.18, 1.18, 0.86))
    if stage == 4:
        for k in range(6):
            a = k * (math.pi / 3.0)
            fp = crown_c + Vector((math.cos(a) * h * 0.19, math.sin(a) * h * 0.19, h * 0.22))
            add_frustum(bm, fp, 0.09, 0.035, 0.30, segs=6, mat_idx=3, smooth=True)


def _build_tara(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza gris-parda, 2 follaje verde plumoso, 3 vainas rojas, 4 espigas amarillas
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=8)
        return

    # Tronco y ramas en copa ancha tipo paraguas (fiel a tara_etapas.jpg!)
    trunk_h = h * 0.38
    r_base = {2: 0.075, 3: 0.17, 4: 0.26}[stage]
    top = _add_trunk_with_roots(bm, trunk_h, r_base, r_base * 0.56, 1, bend_x=-0.10, bend_y=0.06, segs=6, n_roots=4, seed=6)

    n_boughs = {2: 4, 3: 6, 4: 7}[stage]
    for i in range(n_boughs):
        a = (2.0 * math.pi * i / n_boughs) + 0.2
        ca, sa = math.cos(a), math.sin(a)
        spread = h * 0.44 * rng.uniform(0.85, 1.12)
        p1 = top + Vector((ca * spread * 0.55, sa * spread * 0.55, h * 0.24))
        p2 = top + Vector((ca * spread, sa * spread, h * 0.40))
        add_tube_along_path(bm, [top, p1, p2], [r_base * 0.44, r_base * 0.26, r_base * 0.11], segs=4, mat_idx=1)

        # Follaje aplanado en sombrilla / paraguas
        pr = h * 0.19
        _add_foliage_puff(bm, p2 + Vector((0, 0, 0.10)), pr, 2, seed=i * 17 + 6, subdivs=2, scale=(1.40, 1.40, 0.52))

        if stage == 4:
            # Vainas rojas largas colgando bajo la copa
            for vk in range(3):
                va = a + (vk - 1) * 0.65
                vp = p2 + Vector((math.cos(va) * pr * 0.85, math.sin(va) * pr * 0.85, -0.05))
                add_box(bm, vp - Vector((0, 0, 0.26)), (0.09, 0.035, 0.46), mat_idx=3, rot_euler=(0.08, 0.1 * (vk - 1), va))
            # Espigas florales amarillas erectas sobre la copa
            for sk in range(2):
                sa_ang = a + (sk - 0.5) * 0.7
                sp = p2 + Vector((math.cos(sa_ang) * pr * 0.75, math.sin(sa_ang) * pr * 0.75, pr * 0.42))
                add_frustum(bm, sp, 0.065, 0.025, 0.34, segs=6, mat_idx=4, rot_euler=(0.25 * math.sin(sa_ang), -0.25 * math.cos(sa_ang), 0))

    # Sombrilla central alta
    _add_foliage_puff(bm, (0, 0, h * 0.86), h * 0.28, 2, seed=76, subdivs=2, scale=(1.50, 1.50, 0.48))


def _build_quenua(bm, stage, h, rng):
    # mats: 0 tierra, 1 corteza rojiza descascarada, 2 follaje verde oliva en nubes
    if stage == 0:
        _add_mound_and_seed(bm, 0, 1, 2, scale=1.0)
        return
    if stage == 1:
        _add_sprout(bm, h, 0, 1, 2, n_leaves=6)
        return

    # Tronco muy retorcido y escultural con capas de corteza rojiza (Polylepis!)
    r_base = {2: 0.09, 3: 0.22, 4: 0.36}[stage]
    pts_main = [
        Vector((0.0, 0.0, 0.0)),
        Vector((0.22 * (stage / 4.0), -0.10, h * 0.22)),
        Vector((-0.14 * (stage / 4.0), 0.16, h * 0.46)),
        Vector((0.10 * (stage / 4.0), 0.06, h * 0.66)),
    ]
    add_tube_along_path(bm, pts_main, [r_base * 1.25, r_base * 0.92, r_base * 0.65, r_base * 0.38], segs=6, mat_idx=1, cap_start=False)
    # Raíces fuertes retorcidas
    for i in range(5):
        a = i * (2.0 * math.pi / 5.0) + 0.4
        ca, sa = math.cos(a), math.sin(a)
        add_tube_along_path(bm, [(ca * r_base * 0.5, sa * r_base * 0.5, h * 0.12),
                                 (ca * r_base * 1.5, sa * r_base * 1.5, h * 0.04),
                                 (ca * r_base * 2.2, sa * r_base * 2.2, 0.01)],
                            [r_base * 0.42, r_base * 0.24, r_base * 0.10], segs=4, mat_idx=1)

    # Láminas de corteza que se descascaran (etapas 3 y 4)
    if stage >= 3:
        for k in range(6):
            a = k * 1.05
            pz = h * (0.14 + 0.07 * k)
            add_box(bm, (math.cos(a) * r_base * 0.95, math.sin(a) * r_base * 0.95, pz),
                    (0.14, 0.03, 0.34), mat_idx=1, rot_euler=(0.18, 0.15, a))

    # Ramas retorcidas y nubes separadas de follaje (aspecto bonsai andino de quenua_etapas.jpg)
    n_boughs = {2: 4, 3: 6, 4: 8}[stage]
    for i in range(n_boughs):
        a = (2.0 * math.pi * i / n_boughs) + rng.uniform(-0.2, 0.2)
        ca, sa = math.cos(a), math.sin(a)
        origin_b = pts_main[2] if i % 2 == 0 else pts_main[3]
        spread = h * rng.uniform(0.32, 0.48)
        p_mid = origin_b + Vector((ca * spread * 0.55, sa * spread * 0.55, h * 0.16))
        p_end = origin_b + Vector((ca * spread, sa * spread, h * rng.uniform(0.20, 0.34)))
        add_tube_along_path(bm, [origin_b, p_mid, p_end], [r_base * 0.36, r_base * 0.22, r_base * 0.10], segs=4, mat_idx=1)
        _add_foliage_puff(bm, p_end + Vector((0, 0, 0.08)), h * 0.155, 2, seed=i * 19 + 7, subdivs=2, scale=(1.22, 1.22, 0.72))

    # Nube de follaje superior
    _add_foliage_puff(bm, pts_main[-1] + Vector((0, 0, h * 0.26)), h * 0.21, 2, seed=77, subdivs=2, scale=(1.25, 1.25, 0.74))


def _build_puya(bm, stage, h, rng):
    # mats: 0 tierra, 1 hoja azul-verdosa espinosa, 2 hojas basales secas, 3 espiga floral gigante crema-verdosa
    if stage == 0:
        add_quad_sphere(bm, (0, 0, 0.015), 0.16, subdivs=1, mat_idx=0, scale=(1.2, 1.2, 0.34))
        for a_deg in (0, 120, 240):
            a = math.radians(a_deg)
            add_diamond_leaf_quad(bm, (0, 0, 0.04), Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 0.94)),
                                  Vector((0, 0, 1)), length=0.22, width=0.04, mat_idx=1, bend=0.1)
        return

    # Roseta esférica de hojas espinosas rígidas (etapas 1, 2, 3, 4)
    ros_r = {1: 0.52, 2: 1.25, 3: 2.25, 4: 2.35}[stage]
    ros_z = ros_r * 0.44
    # Núcleo central de la roseta
    add_quad_sphere(bm, (0, 0, ros_z), ros_r * 0.32, subdivs=1, mat_idx=2 if stage >= 3 else 1)

    # Capas de hojas espada irradiando en 360° (fiel a puya_etapas.jpg!)
    tiers = {
        1: [(-5, 8, 1), (28, 8, 1), (62, 6, 1)],
        2: [(-12, 12, 2), (10, 14, 1), (36, 14, 1), (64, 10, 1)],
        3: [(-35, 16, 2), (-10, 18, 1), (15, 20, 1), (40, 18, 1), (65, 14, 1)],
        4: [(-35, 18, 2), (-10, 20, 1), (15, 22, 1), (40, 18, 1), (65, 14, 1)],
    }[stage]

    for elev_deg, count, mat_i in tiers:
        el = math.radians(elev_deg)
        for k in range(count):
            az = (2.0 * math.pi * k / count) + elev_deg * 0.05
            d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
            orig = Vector((0, 0, ros_z)) + d * (ros_r * 0.16)
            blade_len = ros_r * (0.98 if mat_i == 1 else 0.78) * rng.uniform(0.92, 1.06)
            blade_w = ros_r * 0.105
            add_diamond_leaf_quad(bm, orig, d, Vector((0, 0, 1)), length=blade_len, width=blade_w,
                                  mat_idx=mat_i, bend=0.06)

    # ETAPA 4: La monumental espiga gigante de flores de la Puya Raimondii (hasta 8.0 m!)
    if stage == 4:
        # Tallo floral robusto (z = 1.4..7.85 m)
        add_frustum(bm, (0, 0, 1.20), 0.24, 0.07, 6.65, segs=8, mat_idx=2, smooth=True)
        # Verticilos densos de flores crema-verdosas en espiral de z = 2.60 hasta z = 8.00 m
        n_whorls = 18
        for w_i in range(n_whorls):
            t = w_i / (n_whorls - 1)
            z = 2.55 + t * 5.30
            # Silueta fusiforme-cónica (más ancha en el tercio inferior, punta redondeada arriba)
            env = math.sin(math.pi * (0.14 + 0.82 * t)) * (1.0 - 0.35 * t)
            r_spike = 0.52 * env + 0.12
            n_fl = max(5, int(9 - 3 * t))
            for f_i in range(n_fl):
                a = (2.0 * math.pi * f_i / n_fl) + w_i * 0.55
                ca, sa = math.cos(a), math.sin(a)
                pos = Vector((ca * r_spike * 0.68, sa * r_spike * 0.68, z))
                add_frustum(
                    bm, pos, 0.11 * (1.0 - 0.35 * t), 0.055, 0.26 * (1.0 - 0.25 * t),
                    segs=4, mat_idx=3,
                    rot_euler=(math.sin(a) * 1.15, -math.cos(a) * 1.15, 0.0),
                    smooth=True
                )
        # Punta floral superior a z = 8.0 m
        add_quad_sphere(bm, (0, 0, 7.88), 0.14, subdivs=1, mat_idx=3, scale=(0.8, 0.8, 1.4))


def build_all_native_trees(mats):
    """Construye los 40 modelos (8 especies × 5 etapas) con nombres EXACTOS en `05_Biblioteca_Arboles`."""
    col_name = "05_Biblioteca_Arboles"
    clear_collection_objects(col_name)

    species_configs = {
        "cantuta": (
            _build_cantuta,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Comun"], mats["Mat_Follaje_Verde"],
             mats["Mat_Flor_Cantuta"], mats["Mat_Flor_Amarilla"]],
        ),
        "molle": (
            _build_molle,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Comun"], mats["Mat_Follaje_Molle"],
             mats["Mat_Baya_Molle"]],
        ),
        "aliso": (
            _build_aliso,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Aliso"], mats["Mat_Follaje_Oscuro"],
             mats["Mat_Amento_Aliso"]],
        ),
        "quishuar": (
            _build_quishuar,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Comun"], mats["Mat_Follaje_Quishuar"],
             mats["Mat_Flor_Quishuar"]],
        ),
        "chachacomo": (
            _build_chachacomo,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Chachacomo"], mats["Mat_Follaje_Verde"],
             mats["Mat_Flor_Chachacomo"]],
        ),
        "tara": (
            _build_tara,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Tara"], mats["Mat_Follaje_Tara"],
             mats["Mat_Vaina_Tara"], mats["Mat_Espiga_Tara"]],
        ),
        "quenua": (
            _build_quenua,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Corteza_Quenua"], mats["Mat_Follaje_Quenua"]],
        ),
        "puya": (
            _build_puya,
            [mats["Mat_Tierra_Parcela"], mats["Mat_Follaje_Puya"], mats["Mat_Puya_Seca"],
             mats["Mat_Flor_Puya"]],
        ),
    }

    tree_objs = {}
    sp_list = list(TREE_SPECIES.keys())
    for row_idx, sp in enumerate(sp_list):
        builder, mat_list = species_configs[sp]
        stage_heights = TREE_SPECIES[sp]["stages"]
        for st in range(5):
            name = f"{sp}_{st}"
            bm = bmesh.new()
            rng = random.Random(row_idx * 100 + st * 17 + 7)
            builder(bm, st, stage_heights[st], rng)
            budget = BUDGETS[f"arbol_etapa_{st}"]
            # Disposición ordenada en cuadrícula 8×5 dentro de 05_Biblioteca_Arboles
            # (cada objeto mantiene su pivote local exacto en el centro de su base z=0)
            loc = (-24.0 + st * 11.0, -370.0 - row_idx * 11.0, 0.0)
            obj = finalize_game_mesh(
                name, bm, mat_list, col_name,
                location=loc, budget=budget
            )
            tree_objs[name] = obj
        print(f"[ARBOL] {sp}_0..4 tris:", [count_eval_tris(tree_objs[f"{sp}_{s}"]) for s in range(5)])
    return tree_objs


# ---------------------------------------------------------------------------
# Variantes de vegetación del parque, rocas decorativas y árbol de calle (<= 1,500 tris c/u)
# ---------------------------------------------------------------------------

def build_park_vegetation_variants(mats):
    """Construye 12 variantes de arbustos, setos, macizos de flores, ichu, rocas y árbol urbano."""
    col = "99_Biblioteca_Variantes"
    veg = {}

    # 1. Arbusto_01 (arbusto verde ornamental redondeado multilobulado)
    bm = bmesh.new()
    for (cx, cy, cz, r, sc, sd) in [
        (0.0, 0.0, 0.42, 0.56, (1.15, 1.10, 0.85), 11),
        (0.38, 0.16, 0.34, 0.40, (1.05, 1.0, 0.85), 12),
        (-0.36, -0.14, 0.36, 0.42, (1.0, 1.05, 0.88), 13),
        (0.05, -0.34, 0.30, 0.35, (1.1, 0.95, 0.82), 14),
    ]:
        _add_foliage_puff(bm, (cx, cy, cz), r, 0, seed=sd, subdivs=2, scale=sc)
    veg["Arbusto_01"] = finalize_game_mesh(
        "Arbusto_01", bm, [mats["Mat_Follaje_Verde"]], col,
        location=(-45.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 2. Arbusto_02 (arbusto florido andino con flores rojas y amarillas)
    bm = bmesh.new()
    for (cx, cy, cz, r, sd) in [
        (0.0, 0.0, 0.46, 0.52, 21),
        (0.32, -0.18, 0.35, 0.38, 22),
        (-0.30, 0.22, 0.38, 0.40, 23),
    ]:
        _add_foliage_puff(bm, (cx, cy, cz), r, 0, seed=sd, subdivs=2, scale=(1.1, 1.1, 0.9))
    for k in range(10):
        a = k * 0.628
        rr = 0.38 + 0.18 * (k % 2)
        add_quad_sphere(bm, (math.cos(a) * rr, math.sin(a) * rr, 0.52 + 0.18 * (k % 3)),
                        0.09, subdivs=1, mat_idx=1 if k % 2 == 0 else 2)
    veg["Arbusto_02"] = finalize_game_mesh(
        "Arbusto_02", bm, [mats["Mat_Follaje_Oscuro"], mats["Mat_Flor_Roja"], mats["Mat_Flor_Amarilla"]],
        col, location=(-39.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 3. Seto_01 (seto colonial podado rectangular de 2.2 m con textura orgánica)
    bm = bmesh.new()
    add_box_z0(bm, 0.0, 0.0, 0.0, 2.20, 0.72, 0.78, mat_idx=0, skip_bottom=True)
    for sx in (-0.80, -0.25, 0.30, 0.82):
        _add_foliage_puff(bm, (sx, 0.0, 0.76), 0.34, 0, seed=int((sx + 2) * 10), subdivs=1, scale=(1.2, 1.05, 0.55))
    veg["Seto_01"] = finalize_game_mesh(
        "Seto_01", bm, [mats["Mat_Seto"]], col,
        location=(-33.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 4. Seto_02 (seto bajo redondeado de borde 1.4 m)
    bm = bmesh.new()
    for sx in (-0.45, 0.0, 0.45):
        _add_foliage_puff(bm, (sx, 0.0, 0.34), 0.42, 0, seed=int((sx + 5) * 11), subdivs=2, scale=(1.05, 0.92, 0.85))
    veg["Seto_02"] = finalize_game_mesh(
        "Seto_02", bm, [mats["Mat_Seto"]], col,
        location=(-27.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 5. Macizo_Flores_01 (macizo de flores andinas rojas y amarillas)
    bm = bmesh.new()
    add_quad_sphere(bm, (0, 0, 0.06), 0.78, subdivs=1, mat_idx=0, scale=(1.2, 0.95, 0.22))
    for k in range(5):
        a = k * (2.0 * math.pi / 5.0)
        _add_foliage_puff(bm, (math.cos(a) * 0.42, math.sin(a) * 0.34, 0.22), 0.28, 1, seed=31 + k, subdivs=1, scale=(1.2, 1.1, 0.7))
    _add_foliage_puff(bm, (0, 0, 0.28), 0.34, 1, seed=39, subdivs=1, scale=(1.2, 1.1, 0.7))
    for k in range(14):
        a = k * 2.39996
        rr = 0.14 + 0.48 * math.sqrt(k / 14.0)
        add_quad_sphere(bm, (math.cos(a) * rr, math.sin(a) * rr * 0.82, 0.38 + 0.08 * (k % 2)),
                        0.105, subdivs=1, mat_idx=2 if k % 2 == 0 else 3, scale=(1.1, 1.1, 0.72))
    veg["Macizo_Flores_01"] = finalize_game_mesh(
        "Macizo_Flores_01", bm,
        [mats["Mat_Tierra_Parcela"], mats["Mat_Follaje_Verde"], mats["Mat_Flor_Roja"], mats["Mat_Flor_Amarilla"]],
        col, location=(-21.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 6. Macizo_Flores_02 (macizo de flores violetas y amarillas)
    bm = bmesh.new()
    add_quad_sphere(bm, (0, 0, 0.06), 0.72, subdivs=1, mat_idx=0, scale=(1.1, 1.1, 0.22))
    for k in range(5):
        a = k * (2.0 * math.pi / 5.0) + 0.3
        _add_foliage_puff(bm, (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.22), 0.27, 1, seed=41 + k, subdivs=1, scale=(1.15, 1.15, 0.72))
    for k in range(14):
        a = k * 2.39996 + 0.5
        rr = 0.12 + 0.44 * math.sqrt(k / 14.0)
        add_quad_sphere(bm, (math.cos(a) * rr, math.sin(a) * rr, 0.36 + 0.09 * (k % 3)),
                        0.10, subdivs=1, mat_idx=2 if k % 3 != 0 else 3, scale=(1.1, 1.1, 0.75))
    veg["Macizo_Flores_02"] = finalize_game_mesh(
        "Macizo_Flores_02", bm,
        [mats["Mat_Tierra_Parcela"], mats["Mat_Follaje_Verde"], mats["Mat_Flor_Violeta"], mats["Mat_Flor_Amarilla"]],
        col, location=(-15.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 7. Macizo_Flores_03 (jardinera redonda de piedra con flores tricolores andinas)
    bm = bmesh.new()
    add_frustum(bm, (0, 0, 0.0), 0.92, 0.96, 0.24, segs=12, mat_idx=0, cap_bot=False, smooth=False)
    add_quad_sphere(bm, (0, 0, 0.24), 0.72, subdivs=1, mat_idx=1, scale=(1.0, 1.0, 0.32))
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        rr = 0.28 + 0.34 * (k % 2)
        add_quad_sphere(bm, (math.cos(a) * rr, math.sin(a) * rr, 0.44 + 0.08 * (k % 2)),
                        0.11, subdivs=1, mat_idx=2 + (k % 3))
    veg["Macizo_Flores_03"] = finalize_game_mesh(
        "Macizo_Flores_03", bm,
        [mats["Mat_Piedra_Borde"], mats["Mat_Follaje_Verde"],
         mats["Mat_Flor_Roja"], mats["Mat_Flor_Amarilla"], mats["Mat_Flor_Violeta"]],
        col, location=(-9.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 8. Mata_Ichu_01 (mata de ichu andino dorado con briznas arqueadas)
    bm = bmesh.new()
    rng_i = random.Random(501)
    for tier_n, elev, blen in [(14, 0.45, 0.75), (12, 0.78, 0.88), (8, 1.15, 0.95)]:
        for k in range(tier_n):
            a = (2.0 * math.pi * k / tier_n) + rng_i.uniform(-0.15, 0.15)
            d = Vector((math.cos(a) * math.cos(elev), math.sin(a) * math.cos(elev), math.sin(elev)))
            add_diamond_leaf_quad(
                bm, (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.02),
                d, Vector((0, 0, 1)), length=blen * rng_i.uniform(0.85, 1.15),
                width=0.075, mat_idx=0, bend=0.28
            )
    veg["Mata_Ichu_01"] = finalize_game_mesh(
        "Mata_Ichu_01", bm, [mats["Mat_Ichu"]], col,
        location=(-3.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 9. Mata_Ichu_02 (mata de ichu silvestre alta y frondosa)
    bm = bmesh.new()
    rng_i2 = random.Random(502)
    for tier_n, elev, blen in [(18, 0.38, 0.95), (14, 0.72, 1.12), (10, 1.08, 1.18)]:
        for k in range(tier_n):
            a = (2.0 * math.pi * k / tier_n) + rng_i2.uniform(-0.18, 0.18)
            d = Vector((math.cos(a) * math.cos(elev), math.sin(a) * math.cos(elev), math.sin(elev)))
            add_diamond_leaf_quad(
                bm, (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.02),
                d, Vector((0, 0, 1)), length=blen * rng_i2.uniform(0.85, 1.15),
                width=0.085, mat_idx=0, bend=0.32
            )
    veg["Mata_Ichu_02"] = finalize_game_mesh(
        "Mata_Ichu_02", bm, [mats["Mat_Ichu"]], col,
        location=(3.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 10. Roca_Decorativa_01 (roca andina esculpida)
    bm = bmesh.new()
    add_quad_sphere(bm, (0, 0, 0.32), 0.72, subdivs=2, mat_idx=0,
                    scale=(1.35, 1.05, 0.68), smooth=False, jitter_fn=_jitter_fn(91, 0.22))
    veg["Roca_Decorativa_01"] = finalize_game_mesh(
        "Roca_Decorativa_01", bm, [mats["Mat_Roca_Andina"]], col,
        location=(9.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 11. Roca_Decorativa_02 (grupo de 2 rocas andinas con matita de ichu)
    bm = bmesh.new()
    add_quad_sphere(bm, (-0.28, 0.0, 0.38), 0.65, subdivs=2, mat_idx=0,
                    scale=(1.25, 1.0, 0.75), smooth=False, jitter_fn=_jitter_fn(92, 0.20))
    add_quad_sphere(bm, (0.48, 0.22, 0.22), 0.42, subdivs=1, mat_idx=0,
                    scale=(1.2, 0.95, 0.65), smooth=False, jitter_fn=_jitter_fn(93, 0.18))
    for k in range(6):
        a = k * 1.04
        add_diamond_leaf_quad(bm, (0.18, -0.26, 0.02), Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.85)),
                              Vector((0, 0, 1)), length=0.52, width=0.07, mat_idx=1, bend=0.25)
    veg["Roca_Decorativa_02"] = finalize_game_mesh(
        "Roca_Decorativa_02", bm, [mats["Mat_Roca_Andina"], mats["Mat_Ichu"]], col,
        location=(15.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    # 12. Arbol_Calle_01 (árbol urbano compacto para veredas y jardineras de ciudad, <= 1,500 tris)
    bm = bmesh.new()
    add_frustum(bm, (0, 0, 0.0), 0.18, 0.11, 2.35, segs=6, mat_idx=0, cap_bot=False)
    for (cx, cy, cz, r, sd) in [
        (0.0, 0.0, 3.35, 1.32, 81),
        (0.65, 0.25, 2.95, 0.86, 82),
        (-0.62, -0.28, 3.05, 0.88, 83),
        (0.12, -0.58, 2.92, 0.80, 84),
    ]:
        _add_foliage_puff(bm, (cx, cy, cz), r, 1, seed=sd, subdivs=2, scale=(1.05, 1.05, 0.92))
    veg["Arbol_Calle_01"] = finalize_game_mesh(
        "Arbol_Calle_01", bm, [mats["Mat_Corteza_Comun"], mats["Mat_Follaje_Verde"]], col,
        location=(22.0, -230.0, 0.0), budget=BUDGETS["vegetacion_item"]
    )

    for k, o in veg.items():
        print(f"[VEG] {k}: {count_eval_tris(o)} tris (max {BUDGETS['vegetacion_item']})")
    return veg


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ensure_collections()
    mats = build_all_materials()
    build_all_native_trees(mats)
    build_park_vegetation_variants(mats)
    save_blend()
    update_progreso(5)
    print("[FASE 5] COMPLETADA.")
