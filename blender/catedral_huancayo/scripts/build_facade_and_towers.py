"""
Phase 2: Main Facade (Fachada Principal) and Twin Bell/Clock Towers
(Torre_Izq_Geo & Torre_Der_Geo) of the Catedral de Huancayo.

- Origin (0, 0, 0) = center of base of main facade, facing -Y.
- Symmetrical central facade components model ONLY the -X half and use a live
  Mirror X modifier for non-destructive editing.
- Twin towers share identical classical proportions; asymmetry is cleanly added
  via Torre_Izq_Reloj_Geo (clock + lattice + slit windows) and
  Torre_Der_Campana_Geo (open belfry + bronze bell + yoke).
- 100% pure-quad topology across every component (including tower domes with
  clean circular-pole grid-fill quads).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from geo_utils import (
    _safe_face,
    add_box,
    add_quad_frustum,
    add_quad_gable_prism,
    sweep_profile_rect,
    sweep_profile_line_x,
    sweep_raking_cornice_half_x,
    add_arched_wall_panel,
    add_circular_wall_panel,
    add_corinthian_pilaster,
    add_quad_dome,
    add_cylinder_quad,
    finalize_mesh,
)


# Material slot indices matching mat_list passed into build_all_facade_and_towers
M_ASHLAR = 0
M_TRIM = 1
M_STUCCO = 2
M_SOCLE = 3
M_TERRA = 4
M_TDOME = 5
M_WOOD = 6
M_BRONZE = 7
M_IRON = 8
M_GLASS = 9
M_DIAL = 10


# Classical multi-stepped entablature profile (Z=13.50..16.40, dz=0..2.90)
MAIN_ENTABLATURE_PROFILE = [
    (0.10, 0.00),
    (0.18, 0.18),
    (0.24, 0.42),
    (0.32, 0.65),   # architrave top
    (0.20, 0.72),   # frieze bottom
    (0.20, 1.65),   # frieze top
    (0.34, 1.78),   # bed molding
    (0.46, 2.02),   # dentil shelf
    (0.76, 2.28),   # corona soffit
    (0.84, 2.62),   # corona face
    (0.92, 2.82),   # cyma crown
    (0.88, 2.90),   # top drip lip
]

# Tower belfry entablature profile (Z=27.15..28.70, dz=0..1.55)
BELFRY_ENTABLATURE_PROFILE = [
    (0.08, 0.00),
    (0.16, 0.25),
    (0.14, 0.75),
    (0.28, 0.92),
    (0.56, 1.15),
    (0.64, 1.40),
    (0.68, 1.55),
]

# Raking pediment cornice profile
PEDIMENT_CORNICE_PROFILE = [
    (0.08, 0.00),
    (0.20, 0.12),
    (0.46, 0.28),
    (0.54, 0.48),
    (0.58, 0.58),
]


def _add_circular_medallion(bm, center, radius_out, radius_in, proj, facing='-Y', n_seg=20):
    """Pure-quad circular relief stone medallion (moldura circular de torres)."""
    from geo_utils import _basis_matrix
    M = _basis_matrix(center, facing)

    def ring_v(r, v):
        return [bm.verts.new(M @ Vector((r * math.cos(2*math.pi*i/n_seg), v,
                                         r * math.sin(2*math.pi*i/n_seg)))) for i in range(n_seg)]

    # Outer frame cylinder + stepped inner molding + flat recessed disc
    r_mid = 0.5 * (radius_out + radius_in)
    v_b_out = ring_v(radius_out, 0.03)
    v_f_out = ring_v(radius_out, -proj)
    v_f_mid = ring_v(r_mid, -proj * 1.15)
    v_f_in  = ring_v(radius_in, -proj * 0.45)

    for i in range(n_seg):
        ni = (i + 1) % n_seg
        _safe_face(bm, (v_b_out[i], v_b_out[ni], v_f_out[ni], v_f_out[i]), M_TRIM)
        _safe_face(bm, (v_f_out[i], v_f_out[ni], v_f_mid[ni], v_f_mid[i]), M_TRIM)
        _safe_face(bm, (v_f_mid[i], v_f_mid[ni], v_f_in[ni], v_f_in[i]), M_TRIM)

    # Pure-quad grid-fill inner recessed disc
    edges = [bm.edges.get((v_f_in[i], v_f_in[(i+1)%n_seg])) for i in range(n_seg)]
    res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=M_ASHLAR)
    for f in res.get("faces", []):
        f.material_index = M_ASHLAR


def _build_single_tower_bmesh(tx, is_left_tower):
    """
    Constructs one complete Huancayo Cathedral bell/clock tower in pure quads.
    tx = -12.0 (left/clock tower) or +12.0 (right/bell tower).
    Tower center Y = 4.25 m (front Y = 0.00 m, back Y = 8.50 m).
    """
    bm = bmesh.new()
    cy = 4.25
    wx, wy = 8.40, 8.50
    hx, hy = wx * 0.5, wy * 0.5

    # ------------------------------------------------------------------
    # TIER 1: Base Plinth & Main Shaft (Z = 0.00 .. 13.50 m)
    # ------------------------------------------------------------------
    # Stepped base plinth (Z = 0.00 .. 2.00 m)
    plinth_prof = [
        (0.32, 0.00),
        (0.32, 0.65),
        (0.24, 0.78),
        (0.24, 1.55),
        (0.14, 1.72),
        (0.14, 2.00),
        (0.00, 2.04),
    ]
    sweep_profile_rect(bm, tx, cy, wx, wy, 0.0, plinth_prof, mat_idx=M_TRIM)
    # Close base floor cleanly
    add_box(bm, tx - hx - 0.30, tx + hx + 0.30, cy - hy - 0.30, cy + hy + 0.30,
            0.0, 0.05, mat_idx=M_TRIM, cap_top=False)

    # Main Lower Tower Body (Z = 2.00 .. 13.50 m)
    # Recessed narrow slit window on front of Left Tower, and outer side of both towers
    if is_left_tower:
        # Build front wall with real recessed slit window at (tx, 0.0, Z=6.2..7.6)
        # Main rear & side solid body behind front wall (Y = 0.65 .. 8.50)
        add_box(bm, tx - hx, tx + hx, 0.65, cy + hy, 2.00, 13.50,
                mat_idx=M_ASHLAR, subdiv_x=2, subdiv_y=2, subdiv_z=4)
        # Front wall around slit window (X = tx-hx..tx+hx, Y = 0.00..0.65)
        sw = 0.24
        sz0, sz1 = 6.20, 7.60
        add_box(bm, tx - hx, tx + hx, 0.00, 0.65, 2.00, sz0, mat_idx=M_ASHLAR, subdiv_x=3)
        add_box(bm, tx - hx, tx + hx, 0.00, 0.65, sz1, 13.50, mat_idx=M_ASHLAR, subdiv_x=3)
        add_box(bm, tx - hx, tx - sw, 0.00, 0.65, sz0, sz1, mat_idx=M_ASHLAR)
        add_box(bm, tx + sw, tx + hx, 0.00, 0.65, sz0, sz1, mat_idx=M_ASHLAR)
        # Dark recessed interior backing & stone surround of slit window
        add_box(bm, tx - sw - 0.02, tx + sw + 0.02, 0.50, 0.65, sz0, sz1, mat_idx=M_IRON)
        add_box(bm, tx - sw - 0.12, tx + sw + 0.12, -0.06, 0.02, sz0 - 0.10, sz0, mat_idx=M_TRIM)
        add_box(bm, tx - sw - 0.12, tx + sw + 0.12, -0.06, 0.02, sz1, sz1 + 0.10, mat_idx=M_TRIM)
    else:
        # Right tower has slit window on +X outer face (matching crop_side.png!)
        add_box(bm, tx - hx, tx + hx - 0.65, 0.00, cy + hy, 2.00, 13.50,
                mat_idx=M_ASHLAR, subdiv_x=2, subdiv_y=2, subdiv_z=4)
        sw = 0.24
        sz0, sz1 = 6.20, 7.60
        add_box(bm, tx + hx - 0.65, tx + hx, 0.00, cy + hy, 2.00, sz0, mat_idx=M_ASHLAR, subdiv_y=3)
        add_box(bm, tx + hx - 0.65, tx + hx, 0.00, cy + hy, sz1, 13.50, mat_idx=M_ASHLAR, subdiv_y=3)
        add_box(bm, tx + hx - 0.65, tx + hx, 0.00, cy - sw, sz0, sz1, mat_idx=M_ASHLAR)
        add_box(bm, tx + hx - 0.65, tx + hx, cy + sw, cy + hy, sz0, sz1, mat_idx=M_ASHLAR)
        add_box(bm, tx + hx - 0.65, tx + hx - 0.50, cy - sw - 0.02, cy + sw + 0.02, sz0, sz1, mat_idx=M_IRON)
        add_box(bm, tx + hx - 0.02, tx + hx + 0.06, cy - sw - 0.12, cy + sw + 0.12, sz0 - 0.10, sz0, mat_idx=M_TRIM)
        add_box(bm, tx + hx - 0.02, tx + hx + 0.06, cy - sw - 0.12, cy + sw + 0.12, sz1, sz1 + 0.10, mat_idx=M_TRIM)

    # Corner Classical Pilasters on ALL 4 corners of Tier 1 (Z = 2.00 .. 13.50 m)
    pw = 1.28
    pd = 0.24
    # Front (-Y) and Back (+Y) corner pilasters
    for sy_f, y_pos, fdir in [(-1, 0.00, '-Y'), (1, cy + hy, '+Y')]:
        for sx_c in (-1, 1):
            px = tx + sx_c * (hx - pw * 0.5 + 0.05)
            add_corinthian_pilaster(bm, px, y_pos, 2.00, 13.50, pw, pd,
                                    facing=fdir, mat_shaft=M_ASHLAR, mat_cap=M_TRIM, flutes=2)
    # Left (-X) and Right (+X) corner pilasters
    for sx_f, x_pos, fdir in [(-1, tx - hx, '-X'), (1, tx + hx, '+X')]:
        for sy_c in (-1, 1):
            py = cy + sy_c * (hy - pw * 0.5 + 0.05)
            add_corinthian_pilaster(bm, x_pos, py, 2.00, 13.50, pw, pd,
                                    facing=fdir, mat_shaft=M_ASHLAR, mat_cap=M_TRIM, flutes=2)

    # Main Entablature & Bold Projecting Cornice wrapping ALL 4 sides (Z = 13.50 .. 16.40 m)
    sweep_profile_rect(bm, tx, cy, wx, wy, 13.50, MAIN_ENTABLATURE_PROFILE, mat_idx=M_TRIM)
    # Top slab of cornice closing roof transition
    add_box(bm, tx - hx - 0.86, tx + hx + 0.86, cy - hy - 0.86, cy + hy + 0.86,
            16.30, 16.42, mat_idx=M_TRIM)

    # ------------------------------------------------------------------
    # TIER 2: Medallion Pedestal Dado (Z = 16.40 .. 19.75 m)
    # ------------------------------------------------------------------
    d2x, d2y = 7.60, 7.60
    hd2x, hd2y = d2x * 0.5, d2y * 0.5
    add_box(bm, tx - hd2x, tx + hd2x, cy - hd2y, cy + hd2y, 16.40, 19.30,
            mat_idx=M_ASHLAR, subdiv_x=2, subdiv_y=2, subdiv_z=2)

    # Stepped corner pilasters on Tier 2 dado
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx_p = tx + sx * (hd2x - 0.45)
            cy_p = cy + sy * (hd2y - 0.45)
            add_box(bm, cx_p - 0.65, cx_p + 0.65, cy_p - 0.65, cy_p + 0.65,
                    16.40, 19.30, mat_idx=M_TRIM)

    # Circular Medallions on ALL 4 faces (Z_center = 17.90 m)
    _add_circular_medallion(bm, (tx, cy - hd2y, 17.90), 1.15, 0.78, 0.22, facing='-Y')
    _add_circular_medallion(bm, (tx, cy + hd2y, 17.90), 1.15, 0.78, 0.22, facing='+Y')
    _add_circular_medallion(bm, (tx - hd2x, cy, 17.90), 1.15, 0.78, 0.22, facing='-X')
    _add_circular_medallion(bm, (tx + hd2x, cy, 17.90), 1.15, 0.78, 0.22, facing='+X')

    # Tier 2 upper cornice molding (Z = 19.20 .. 19.85 m)
    tier2_cornice = [
        (0.06, 0.00),
        (0.18, 0.14),
        (0.42, 0.34),
        (0.48, 0.55),
        (0.44, 0.65),
    ]
    sweep_profile_rect(bm, tx, cy, d2x, d2y, 19.20, tier2_cornice, mat_idx=M_TRIM)
    add_box(bm, tx - hd2x - 0.42, tx + hd2x + 0.42, cy - hd2y - 0.42, cy + hd2y + 0.42,
            19.75, 19.86, mat_idx=M_TRIM)

    # ------------------------------------------------------------------
    # TIER 3: Open 4-Arched Belfry / Campanario (Z = 19.85 .. 28.70 m)
    # ------------------------------------------------------------------
    bw = 7.40
    hbw = bw * 0.5
    wall_t = 1.05
    belfry_z0 = 19.85
    belfry_h = 7.30  # top at Z = 27.15 m
    panel_w = bw - 2.0 * wall_t  # 5.30 m clear span between corner piers

    # Belfry floor slab (inset cleanly inside walls so zero Z-fighting on exterior!)
    add_box(bm, tx - hbw + 0.55, tx + hbw - 0.55, cy - hbw + 0.55, cy + hbw - 0.55,
            belfry_z0, belfry_z0 + 0.45, mat_idx=M_TRIM)

    # 4 Pure-Quad Arched Wall Panels (open through so light shines through!)
    arch_specs = [
        ((tx, cy - hbw, belfry_z0), '-Y'),
        ((tx, cy + hbw, belfry_z0), '+Y'),
        ((tx - hbw, cy, belfry_z0), '-X'),
        ((tx + hbw, cy, belfry_z0), '+X'),
    ]
    for ctr, fdir in arch_specs:
        add_arched_wall_panel(
            bm, center=ctr, width=panel_w, height=belfry_h, depth=wall_t,
            arch_w=2.72, sill_z=0.78, spring_z=4.50,
            facing=fdir, n_arch=12,
            mat_wall=M_ASHLAR, mat_trim=M_TRIM,
            open_through=True, half_neg_u=False,
            add_archivolt=True, archivolt_w=0.26, archivolt_proj=0.14,
            add_keystone=True, add_imposts=True,
        )

    # 4 Solid Corner Piers + Paired Stepped Pilasters on all 4 corners
    pier_s = wall_t + 0.04
    for sx in (-1, 1):
        for sy in (-1, 1):
            px0 = tx + sx * (hbw - pier_s) if sx > 0 else tx - hbw
            px1 = tx + hbw if sx > 0 else tx - hbw + pier_s
            py0 = cy + sy * (hbw - pier_s) if sy > 0 else cy - hbw
            py1 = cy + hbw if sy > 0 else cy - hbw + pier_s
            add_box(bm, px0, px1, py0, py1, belfry_z0, belfry_z0 + belfry_h,
                    mat_idx=M_ASHLAR, subdiv_z=3)
            # Outer stepped corner pilaster cladding
            ox0 = px0 - (0.20 if sx < 0 else 0.08)
            ox1 = px1 + (0.20 if sx > 0 else 0.08)
            oy0 = py0 - (0.20 if sy < 0 else 0.08)
            oy1 = py1 + (0.20 if sy > 0 else 0.08)
            add_box(bm, ox0, ox1, oy0, oy1, belfry_z0 + 0.30, belfry_z0 + belfry_h - 0.30,
                    mat_idx=M_TRIM, subdiv_z=2)
            # Pilaster base & capital blocks
            add_box(bm, ox0 - 0.08, ox1 + 0.08, oy0 - 0.08, oy1 + 0.08,
                    belfry_z0, belfry_z0 + 0.40, mat_idx=M_TRIM)
            add_box(bm, ox0 - 0.10, ox1 + 0.10, oy0 - 0.10, oy1 + 0.10,
                    belfry_z0 + belfry_h - 0.42, belfry_z0 + belfry_h, mat_idx=M_TRIM)

    # Continuous horizontal impost band wrapping around all 4 belfry corner piers (Z=24.15..24.50)
    impost_prof = [(0.16, 0.00), (0.34, 0.12), (0.34, 0.28), (0.16, 0.36)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            pxc = tx + sx * (hbw - pier_s * 0.5)
            pyc = cy + sy * (hbw - pier_s * 0.5)
            sweep_profile_rect(bm, pxc, pyc, pier_s + 0.16, pier_s + 0.16, 24.15, impost_prof, mat_idx=M_TRIM)

    # Belfry ceiling slab (inset cleanly inside walls!) & Entablature Cornice (Z = 27.15 .. 28.70 m)
    add_box(bm, tx - hbw + 0.55, tx + hbw - 0.55, cy - hbw + 0.55, cy + hbw - 0.55, 27.05, 27.35, mat_idx=M_TRIM)
    sweep_profile_rect(bm, tx, cy, bw, bw, 27.15, BELFRY_ENTABLATURE_PROFILE, mat_idx=M_TRIM)
    add_box(bm, tx - hbw - 0.65, tx + hbw + 0.65, cy - hbw - 0.65, cy + hbw + 0.65,
            28.60, 28.72, mat_idx=M_TRIM)

    # 4 Corner Acroteria Piers + 4 Triangular Belfry Pediments (Z = 28.70 .. 29.65 m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax = tx + sx * (hbw - 0.28)
            ay = cy + sy * (hbw - 0.28)
            add_box(bm, ax - 0.62, ax + 0.62, ay - 0.62, ay + 0.62, 28.70, 29.55, mat_idx=M_TRIM)
            add_box(bm, ax - 0.70, ax + 0.70, ay - 0.70, ay + 0.70, 29.55, 29.70, mat_idx=M_TRIM)

    # Front & Back Triangular Pediments (pure quads!)
    ped_span = 5.10
    for y_face, sgn in [(cy - hbw - 0.15, -1), (cy + hbw + 0.15, 1)]:
        ya = y_face if sgn < 0 else y_face - 0.65
        yb = y_face + 0.65 if sgn < 0 else y_face
        add_quad_gable_prism(bm, tx - ped_span*0.5, tx + ped_span*0.5, ya, yb,
                             28.70, 28.76, 29.75, ridge_axis='Y', mat_idx=M_ASHLAR)
        # Raking stone cornice trim slightly projecting over the pediment
        ya_c = y_face - 0.24 if sgn < 0 else y_face - 0.55
        yb_c = y_face + 0.55 if sgn < 0 else y_face + 0.24
        add_quad_gable_prism(bm, tx - ped_span*0.5 - 0.22, tx + ped_span*0.5 + 0.22, ya_c, yb_c,
                             29.02, 29.08, 30.02, ridge_axis='Y', mat_idx=M_TRIM)

    # Left & Right Triangular Pediments (pure quads!)
    for x_face, sgn in [(tx - hbw - 0.15, -1), (tx + hbw + 0.15, 1)]:
        xa = x_face if sgn < 0 else x_face - 0.65
        xb = x_face + 0.65 if sgn < 0 else x_face
        add_quad_gable_prism(bm, xa, xb, cy - ped_span*0.5, cy + ped_span*0.5,
                             28.70, 28.76, 29.75, ridge_axis='X', mat_idx=M_ASHLAR)
        xa_c = x_face - 0.24 if sgn < 0 else x_face - 0.55
        xb_c = x_face + 0.55 if sgn < 0 else x_face + 0.24
        add_quad_gable_prism(bm, xa_c, xb_c, cy - ped_span*0.5 - 0.22, cy + ped_span*0.5 + 0.22,
                             29.02, 29.08, 30.02, ridge_axis='X', mat_idx=M_TRIM)

    # ------------------------------------------------------------------
    # TIER 4: Square Attic -> Circular Drum -> Clean Quad Dome (Z = 28.70 .. 34.15 m)
    # ------------------------------------------------------------------
    # Square stepped base behind pediments
    add_box(bm, tx - 3.35, tx + 3.35, cy - 3.35, cy + 3.35, 28.70, 29.90, mat_idx=M_ASHLAR)
    # Molded circular stone drum & cornice ring (24 pure-quad segments!)
    add_cylinder_quad(bm, tx, cy, 29.85, 30.38, 3.22, 3.22, n_seg=24, mat_idx=M_TRIM, cap_top=True)
    add_cylinder_quad(bm, tx, cy, 30.38, 30.68, 3.38, 3.38, n_seg=24, mat_idx=M_TRIM, cap_top=True, cap_bot=True)

    # Hemispherical Tower Dome (slate-grey finish, clean circular-pole grid-fill quad topology!)
    add_quad_dome(bm, tx, cy, 30.65, radius=3.14, height=2.50,
                  n_lon=24, n_lat=10, mat_idx=M_TDOME, cap_top=True,
                  rib_count=8, mat_rib=M_TRIM)

    # Molded Stone Finial Pedestal at Dome Apex (Z = 33.10 .. 34.15 m)
    add_cylinder_quad(bm, tx, cy, 33.05, 33.42, 0.72, 0.58, n_seg=16, mat_idx=M_TRIM, cap_top=True)
    add_cylinder_quad(bm, tx, cy, 33.42, 33.85, 0.44, 0.38, n_seg=16, mat_idx=M_TRIM, cap_top=True)
    add_cylinder_quad(bm, tx, cy, 33.85, 34.15, 0.50, 0.28, n_seg=16, mat_idx=M_TRIM, cap_top=True)

    return bm


def build_facade_and_towers(collections, root_empty, mat_list):
    """Builds all Phase 2 objects and links them to Fachada_Principal & Torres."""
    col_fac = collections["Fachada_Principal"]
    col_tor = collections["Torres"]
    objs = {}

    # ==================================================================
    # 1. Fachada_Central_Geo (Modeled on -X half + Live Mirror X!)
    # ==================================================================
    bm = bmesh.new()

    # Flanking Side Bay Wall (X = -7.85 .. -3.35 m, recessed at Y = 0.90 .. 2.10 m)
    # Plinth base (Z = 0.00 .. 2.00 m)
    add_box(bm, -7.85, -3.35, 0.72, 2.10, 0.00, 0.70, mat_idx=M_TRIM)
    add_box(bm, -7.85, -3.35, 0.80, 2.10, 0.70, 2.00, mat_idx=M_TRIM)
    # Side bay arched door wall panel (centered at X = -5.45 m, width = 4.20 m -> -7.55..-3.35)
    add_arched_wall_panel(
        bm, center=(-5.45, 0.90, 2.00), width=4.20, height=6.30, depth=1.20,
        arch_w=1.88, sill_z=0.00, spring_z=2.55,
        facing='-Y', n_arch=12,
        mat_wall=M_ASHLAR, mat_trim=M_TRIM,
        open_through=False, half_neg_u=False,
        add_archivolt=True, archivolt_w=0.22, archivolt_proj=0.12,
        add_keystone=True, add_imposts=True,
    )
    # Backing wall behind side bay niche (closes rear cleanly)
    add_box(bm, -7.85, -3.35, 1.55, 2.15, 2.00, 8.30, mat_idx=M_ASHLAR)
    # Strip connecting -7.85 to -7.55
    add_box(bm, -7.85, -7.55, 0.90, 2.10, 2.00, 8.30, mat_idx=M_ASHLAR)

    # Recessed molded stone rectangular plaque above flanking side arch (Z = 6.20 .. 7.85 m)
    add_box(bm, -6.55, -4.35, 0.80, 0.92, 6.20, 6.38, mat_idx=M_TRIM)
    add_box(bm, -6.55, -4.35, 0.80, 0.92, 7.68, 7.86, mat_idx=M_TRIM)
    add_box(bm, -6.55, -6.37, 0.80, 0.92, 6.38, 7.68, mat_idx=M_TRIM)
    add_box(bm, -4.53, -4.35, 0.80, 0.92, 6.38, 7.68, mat_idx=M_TRIM)

    # Intermediate horizontal stringcourse across side bay (Z = 8.20 .. 8.65 m)
    sweep_profile_line_x(bm, -7.85, -3.30, 0.90, 8.20,
                         [(0.12, 0.0), (0.28, 0.18), (0.34, 0.36), (0.22, 0.46)],
                         mat_idx=M_TRIM, cap_xmin=True, cap_xmax=True)

    # Upper Ashlar Wall of Side Bay (Z = 8.65 .. 13.50 m)
    add_box(bm, -7.85, -3.35, 0.90, 2.15, 8.30, 13.50,
            mat_idx=M_ASHLAR, subdiv_x=2, subdiv_z=3)

    # Central Risalit Portal Bay (X = -3.35 .. 0.00 m, steps forward cleanly to Y = 0.45 m!)
    # Lower Half-Arch Portal Wall (Z = 0.00 .. 8.45 m, half_neg_u=True for Mirror X!)
    add_arched_wall_panel(
        bm, center=(0.00, 0.45, 0.00), width=6.70, height=8.45, depth=1.70,
        arch_w=4.60, sill_z=0.00, spring_z=5.20,
        facing='-Y', n_arch=16,
        mat_wall=M_ASHLAR, mat_trim=M_TRIM,
        open_through=False, half_neg_u=True,
        add_archivolt=True, archivolt_w=0.34, archivolt_proj=0.18,
        add_keystone=True, add_imposts=True,
    )
    # Recessed dark vestibule backing behind main door (leave X=0 seam open for Mirror!)
    add_box(bm, -3.35, 0.00, 1.45, 2.15, 0.00, 8.45,
            mat_idx=M_ASHLAR, cap_xmax=False)

    # Intermediate portal cornice molding between doorway and oculus (Z = 8.25 .. 8.70 m)
    sweep_profile_line_x(bm, -3.45, 0.00, 0.45, 8.25,
                         [(0.14, 0.0), (0.30, 0.16), (0.36, 0.34), (0.24, 0.45)],
                         mat_idx=M_TRIM, cap_xmin=True, cap_xmax=False)

    # Upper Half-Oculus Wall (Z = 8.65 .. 13.50 m, center Z = 10.75 m, half_neg_u=True!)
    add_circular_wall_panel(
        bm, center=(0.00, 0.45, 10.75), width=6.70, height=4.85, depth=1.70,
        radius=1.18, facing='-Y', n_seg=24,
        mat_wall=M_ASHLAR, mat_trim=M_TRIM,
        half_neg_u=True, add_surround=True, surround_w=0.36, surround_proj=0.18,
    )
    # Close gap below circular panel (Z = 8.32 .. 8.65) and above (13.175 .. 13.50)
    add_box(bm, -3.35, 0.00, 0.45, 2.15, 13.15, 13.50, mat_idx=M_ASHLAR, cap_xmax=False)
    add_box(bm, -3.35, 0.00, 0.45, 2.15, 8.40, 8.65, mat_idx=M_ASHLAR, cap_xmax=False)

    # Outer Blind Semicircular Arch Hood Molding framing the Oculus (iconic in crop_front.png!)
    n_hood = 12  # half arch from top (pi/2) to left (pi)
    r_h_in, r_h_out = 2.15, 2.52
    y_hf, y_hb = 0.25, 0.49
    z_hc = 10.75
    hi_f, ho_f, hi_b, ho_b = [], [], [], []
    for i in range(n_hood + 1):
        th = math.pi * 0.5 + (math.pi * 0.5) * i / n_hood
        ci, si = math.cos(th), math.sin(th)
        hi_f.append(bm.verts.new((r_h_in * ci, y_hf, z_hc + r_h_in * si)))
        ho_f.append(bm.verts.new((r_h_out * ci, y_hf, z_hc + r_h_out * si)))
        hi_b.append(bm.verts.new((r_h_in * ci, y_hb, z_hc + r_h_in * si)))
        ho_b.append(bm.verts.new((r_h_out * ci, y_hb, z_hc + r_h_out * si)))
    for k in range(n_hood):
        _safe_face(bm, (ho_f[k], ho_f[k+1], hi_f[k+1], hi_f[k]), M_TRIM)
        _safe_face(bm, (hi_f[k], hi_f[k+1], hi_b[k+1], hi_b[k]), M_TRIM)
        _safe_face(bm, (ho_b[k], ho_b[k+1], ho_f[k+1], ho_f[k]), M_TRIM)
    _safe_face(bm, (ho_b[-1], hi_b[-1], hi_f[-1], ho_f[-1]), M_TRIM)
    # Vertical blind-arch legs down to Z = 8.70 m
    add_box(bm, -r_h_out, -r_h_in, y_hf, y_hb, 8.70, z_hc, mat_idx=M_TRIM)

    objs["Fachada_Central_Geo"] = finalize_mesh(
        bm, "Fachada_Central_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.02, subsurf_levels=(1, 2)
    )

    # ==================================================================
    # 2. Fachada_Pilastras_Corintias_Geo (Real 3D Corinthian Pilasters, Mirror X!)
    # ==================================================================
    bm = bmesh.new()

    # Outer colossal Corinthian pilaster flanking the central facade (X = -7.25 m)
    add_box(bm, -8.02, -6.48, 0.42, 0.94, 0.00, 0.72, mat_idx=M_TRIM)
    add_box(bm, -7.94, -6.56, 0.50, 0.94, 0.72, 2.00, mat_idx=M_TRIM)
    add_corinthian_pilaster(
        bm, cx=-7.25, cy=0.90, z0=2.00, z1=13.50, width=1.22, depth=0.34,
        facing='-Y', mat_shaft=M_ASHLAR, mat_cap=M_TRIM, flutes=3
    )

    # Inner portal lower Corinthian pilaster/pier (X = -3.02 m, Z = 0..8.35 m)
    add_box(bm, -3.60, -2.44, -0.07, 0.49, 0.00, 0.72, mat_idx=M_TRIM)
    add_box(bm, -3.52, -2.52, 0.01, 0.49, 0.72, 2.00, mat_idx=M_TRIM)
    add_corinthian_pilaster(
        bm, cx=-3.02, cy=0.45, z0=2.00, z1=8.35, width=0.90, depth=0.40,
        facing='-Y', mat_shaft=M_ASHLAR, mat_cap=M_TRIM, flutes=3
    )

    # Inner portal upper Corinthian pilaster (X = -3.02 m, Z = 8.65..13.50 m)
    add_corinthian_pilaster(
        bm, cx=-3.02, cy=0.45, z0=8.65, z1=13.50, width=0.84, depth=0.36,
        facing='-Y', mat_shaft=M_ASHLAR, mat_cap=M_TRIM, flutes=3
    )

    objs["Fachada_Pilastras_Corintias_Geo"] = finalize_mesh(
        bm, "Fachada_Pilastras_Corintias_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.015, subsurf_levels=(1, 2)
    )

    # ==================================================================
    # 3. Fachada_Entablamento_Fronton_Geo (Entablature, Pediment & Attic, Mirror X!)
    # ==================================================================
    bm = bmesh.new()

    # Side bay entablature spanning X = -8.10 .. -3.35 m at Y = 0.90 m
    sweep_profile_line_x(bm, -8.10, -3.35, 0.90, 13.50,
                         MAIN_ENTABLATURE_PROFILE, mat_idx=M_TRIM,
                         cap_xmin=True, cap_xmax=True)
    # Central projecting portal entablature spanning X = -3.65 .. 0.00 m at Y = 0.45 m
    sweep_profile_line_x(bm, -3.65, 0.00, 0.45, 13.50,
                         MAIN_ENTABLATURE_PROFILE, mat_idx=M_TRIM,
                         cap_xmin=True, cap_xmax=False)
    # Solid entablature masonry backing block (Z = 13.50 .. 16.40 m)
    add_box(bm, -8.10, 0.00, 0.85, 2.20, 13.50, 16.40, mat_idx=M_ASHLAR, cap_xmax=False)
    add_box(bm, -3.65, 0.00, 0.40, 0.90, 13.50, 16.40, mat_idx=M_ASHLAR, cap_xmax=False)

    # Real 3D Triangular Pediment (Fronton Triangular) over central portal bay!
    # Aligned cleanly behind tower front face Y = 0.00 so side ortho silhouette is spotless
    add_quad_gable_prism(
        bm, x0=-4.35, x1=0.00, y0=0.60, y1=1.35,
        z_base=16.10, z_eave=16.22, z_peak=18.55,
        ridge_axis='Y', mat_idx=M_ASHLAR, half_neg_x=True
    )
    # Molded recessed tympanum frame (inner triangular relief step!)
    add_quad_gable_prism(
        bm, x0=-3.45, x1=0.00, y0=0.52, y1=0.64,
        z_base=16.45, z_eave=16.52, z_peak=18.08,
        ridge_axis='Y', mat_idx=M_TRIM, half_neg_x=True
    )
    # Bold projecting raking pediment cornice (pure quad sweep!)
    sweep_raking_cornice_half_x(
        bm, x_outer=-4.75, x_peak=0.00, y_wall=0.60,
        z_outer=16.12, z_peak=18.55,
        profile_pts=PEDIMENT_CORNICE_PROFILE, mat_idx=M_TRIM
    )
    # Pediment horizontal base drip cornice
    sweep_profile_line_x(bm, -4.65, 0.00, 0.60, 16.05,
                         [(0.12, 0.0), (0.36, 0.12), (0.42, 0.28), (0.14, 0.34)],
                         mat_idx=M_TRIM, cap_xmin=True, cap_xmax=False)

    # Central Attic / Parapet Wall behind pediment connecting the two towers
    # Outer flat parapet wing: X = -8.25 .. -3.35 m, Z = 16.40 .. 19.35 m
    add_box(bm, -8.25, -3.35, 0.90, 2.25, 16.40, 19.35, mat_idx=M_ASHLAR, subdiv_x=2)
    sweep_profile_line_x(bm, -8.25, -3.35, 0.90, 19.15,
                         [(0.12, 0.0), (0.28, 0.14), (0.32, 0.32), (0.18, 0.40)],
                         mat_idx=M_TRIM, cap_xmin=True, cap_xmax=True)
    # Central ramped gable attic rising to Z = 21.15 m at X = 0 to crown with Cruz_Fachada_Geo!
    add_quad_gable_prism(
        bm, x0=-3.35, x1=0.00, y0=0.90, y1=2.25,
        z_base=16.40, z_eave=19.35, z_peak=21.15,
        ridge_axis='Y', mat_idx=M_ASHLAR, half_neg_x=True
    )
    # Raking stone coping on the central attic gable
    sweep_raking_cornice_half_x(
        bm, x_outer=-3.42, x_peak=0.00, y_wall=0.90,
        z_outer=19.22, z_peak=21.05,
        profile_pts=[(0.12, 0.0), (0.28, 0.14), (0.34, 0.30), (0.20, 0.38)],
        mat_idx=M_TRIM
    )
    # Central square stone pedestal under facade cross (Z = 20.90 .. 21.55 m)
    add_box(bm, -0.58, 0.00, 0.78, 2.25, 20.80, 21.52, mat_idx=M_TRIM, cap_xmax=False)

    objs["Fachada_Entablamento_Fronton_Geo"] = finalize_mesh(
        bm, "Fachada_Entablamento_Fronton_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.02, subsurf_levels=(1, 2)
    )

    # ==================================================================
    # 4. Fachada_Puerta_Principal_Geo (Coffered Wood Double Door + Studs, Mirror X!)
    # ==================================================================
    bm = bmesh.new()
    y_door = 1.15
    door_r = 2.30

    # Backing door leaf slab (rectangular lower section + arched upper fan in pure quads!)
    add_box(bm, -door_r, 0.00, y_door, y_door + 0.18, 0.00, 5.20,
            mat_idx=M_WOOD, cap_xmax=False, subdiv_x=2, subdiv_z=4)

    # Solid semicircular arched upper door leaf (left half: theta = pi/2 .. pi, 100% pure quads with real depth!)
    n_fan = 10
    r_inner_fan = 0.65
    y_db = y_door + 0.18
    for i in range(n_fan):
        t0 = math.pi * 0.5 + (math.pi * 0.5) * i / n_fan
        t1 = math.pi * 0.5 + (math.pi * 0.5) * (i + 1) / n_fan
        x0o, z0o = door_r * math.cos(t0), 5.20 + door_r * math.sin(t0)
        x1o, z1o = door_r * math.cos(t1), 5.20 + door_r * math.sin(t1)
        x0i, z0i = r_inner_fan * math.cos(t0), 5.20 + r_inner_fan * math.sin(t0)
        x1i, z1i = r_inner_fan * math.cos(t1), 5.20 + r_inner_fan * math.sin(t1)
        # Solid outer fan wedge (front & back at y_door .. y_db)
        pf_o = [(x0o, y_door, z0o), (x1o, y_door, z1o), (x1i, y_door, z1i), (x0i, y_door, z0i)]
        pb_o = [(x0o, y_db,   z0o), (x1o, y_db,   z1o), (x1i, y_db,   z1i), (x0i, y_db,   z0i)]
        add_quad_frustum(bm, pb_o, pf_o, mat_idx=M_WOOD, cap_bot=True, cap_top=True)
        # Solid inner hub down to z=5.20 (skip zero-height degenerate final wedge at t1=pi)
        if z1i > 5.20 + 0.02:
            pf_h = [(x0i, y_door, z0i), (x1i, y_door, z1i), (x1i, y_door, 5.20), (x0i, y_door, 5.20)]
            pb_h = [(x0i, y_db,   z0i), (x1i, y_db,   z1i), (x1i, y_db,   5.20), (x0i, y_db,   5.20)]
            add_quad_frustum(bm, pb_h, pf_h, mat_idx=M_WOOD, cap_bot=True, cap_top=True)
        else:
            # Close tiny bottom corner cleanly with solid box matching x1i..x0i
            add_box(bm, min(x0i, x1i), max(x0i, x1i), y_door, y_db, 5.20, z0i, mat_idx=M_WOOD)

    # Raised heavy timber stiles & rails forming 2 cols x 4 rows of recessed coffers per leaf!
    # Vertical stiles: outer edge, center divider, meeting astragal at X = 0
    for xa, xb in [(-door_r, -door_r + 0.24), (-1.26, -1.04), (-0.16, 0.00)]:
        add_box(bm, xa, xb, y_door - 0.11, y_door + 0.02, 0.00, 5.22,
                mat_idx=M_WOOD, cap_xmax=(xb < -1e-4))
    # Horizontal rails (5 rails framing 4 rows of panels)
    rail_zs = [(0.00, 0.36), (1.38, 1.62), (2.64, 2.88), (3.88, 4.12), (5.04, 5.30)]
    for za, zb in rail_zs:
        add_box(bm, -door_r, 0.00, y_door - 0.12, y_door + 0.02, za, zb,
                mat_idx=M_WOOD, cap_xmax=False)

    # Molded inner bevel panel bosses inside each of the 8 coffered recesses per leaf
    col_xs = [(-door_r + 0.34, -1.36), (-0.94, -0.26)]
    row_zs = [(0.46, 1.28), (1.72, 2.54), (2.98, 3.78), (4.22, 4.94)]
    for xa, xb in col_xs:
        for za, zb in row_zs:
            add_box(bm, xa, xb, y_door - 0.06, y_door + 0.02, za, zb, mat_idx=M_WOOD)
            # Decorative wrought-iron colonial nailhead studs (clavos) along rail intersections
            xc = 0.5 * (xa + xb)
            zc = 0.5 * (za + zb)
            add_box(bm, xc - 0.045, xc + 0.045, y_door - 0.11, y_door - 0.05, zc - 0.045, zc + 0.045, mat_idx=M_IRON)

    # Studs along horizontal rails (iconic colonial cathedral door detail in crop_front.png!)
    for za, zb in rail_zs[1:]:
        zm = 0.5 * (za + zb)
        for sx in (-2.05, -1.60, -1.15, -0.70, -0.32):
            add_box(bm, sx - 0.04, sx + 0.04, y_door - 0.16, y_door - 0.11, zm - 0.04, zm + 0.04, mat_idx=M_IRON)

    # Arched transom radial moldings in upper semicircle
    for a_deg in (105, 130, 155):
        rad = math.radians(a_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        tx_v, tz_v = -uz * 0.045, ux * 0.045
        p0 = [(r_inner_fan*ux - tx_v, y_door - 0.09, 5.20 + r_inner_fan*uz - tz_v),
              (r_inner_fan*ux + tx_v, y_door - 0.09, 5.20 + r_inner_fan*uz + tz_v),
              (r_inner_fan*ux + tx_v, y_door + 0.02, 5.20 + r_inner_fan*uz + tz_v),
              (r_inner_fan*ux - tx_v, y_door + 0.02, 5.20 + r_inner_fan*uz - tz_v)]
        p1 = [(door_r*ux - tx_v, y_door - 0.09, 5.20 + door_r*uz - tz_v),
              (door_r*ux + tx_v, y_door - 0.09, 5.20 + door_r*uz + tz_v),
              (door_r*ux + tx_v, y_door + 0.02, 5.20 + door_r*uz + tz_v),
              (door_r*ux - tx_v, y_door + 0.02, 5.20 + door_r*uz - tz_v)]
        add_quad_frustum(bm, p0, p1, mat_idx=M_WOOD, cap_bot=True, cap_top=True)

    # Threshold Stone Steps leading up to main portal (Z = 0.00 .. 0.34 m)
    add_box(bm, -2.75, 0.00, -0.50, 1.25, 0.00, 0.17, mat_idx=M_TRIM, cap_xmax=False)
    add_box(bm, -2.55, 0.00, -0.15, 1.25, 0.17, 0.34, mat_idx=M_TRIM, cap_xmax=False)

    objs["Fachada_Puerta_Principal_Geo"] = finalize_mesh(
        bm, "Fachada_Puerta_Principal_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.012, subsurf_levels=(1, 1)
    )

    # ==================================================================
    # 5. Fachada_Puertas_Laterales_Geo (Flanking Arched Wood Doors, Mirror X!)
    # ==================================================================
    bm = bmesh.new()
    sx_c = -5.45
    sy_d = 1.40
    sr = 0.94

    # Lower rectangular wooden panel + vertical plank moldings (Z = 2.00 .. 4.55 m)
    add_box(bm, sx_c - sr, sx_c + sr, sy_d, sy_d + 0.14, 2.00, 4.55, mat_idx=M_WOOD, subdiv_x=3, subdiv_z=3)
    # Pure-quad arched top wood fill
    n_sa = 10
    for i in range(n_sa):
        t0 = math.pi * i / n_sa
        t1 = math.pi * (i + 1) / n_sa
        ri = 0.25
        pf = [bm.verts.new((sx_c + sr*math.cos(t0), sy_d, 4.55 + sr*math.sin(t0))),
              bm.verts.new((sx_c + sr*math.cos(t1), sy_d, 4.55 + sr*math.sin(t1))),
              bm.verts.new((sx_c + ri*math.cos(t1), sy_d, 4.55 + ri*math.sin(t1))),
              bm.verts.new((sx_c + ri*math.cos(t0), sy_d, 4.55 + ri*math.sin(t0)))]
        _safe_face(bm, pf, M_WOOD)
        ph = [bm.verts.new((sx_c + ri*math.cos(t0), sy_d, 4.55 + ri*math.sin(t0))),
              bm.verts.new((sx_c + ri*math.cos(t1), sy_d, 4.55 + ri*math.sin(t1))),
              bm.verts.new((sx_c + ri*math.cos(t1), sy_d, 4.55)),
              bm.verts.new((sx_c + ri*math.cos(t0), sy_d, 4.55))]
        _safe_face(bm, ph, M_WOOD)

    # Vertical molded plank ribs & crossbars
    for ox in (-0.64, -0.32, 0.0, 0.32, 0.64):
        add_box(bm, sx_c + ox - 0.03, sx_c + ox + 0.03, sy_d - 0.05, sy_d + 0.02, 2.05, 4.55, mat_idx=M_WOOD)
    for oz in (2.05, 3.25, 4.48):
        add_box(bm, sx_c - sr + 0.04, sx_c + sr - 0.04, sy_d - 0.06, sy_d + 0.02, oz, oz + 0.10, mat_idx=M_WOOD)

    objs["Fachada_Puertas_Laterales_Geo"] = finalize_mesh(
        bm, "Fachada_Puertas_Laterales_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.01, subsurf_levels=(1, 1)
    )

    # ==================================================================
    # 6. Fachada_Oculo_Geo (Circular Oculus Glass & Radial Mullions)
    # ==================================================================
    bm = bmesh.new()
    oz = 10.75
    oy = 0.85
    r_oc = 1.18
    n_oc = 24

    # Pure-quad circular glass pane (concentric ring + grid_fill center!)
    v_out = [bm.verts.new((r_oc * math.cos(2*math.pi*i/n_oc), oy, oz + r_oc * math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
    v_in  = [bm.verts.new((0.55 * r_oc * math.cos(2*math.pi*i/n_oc), oy, oz + 0.55 * r_oc * math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
    for i in range(n_oc):
        ni = (i + 1) % n_oc
        _safe_face(bm, (v_out[i], v_out[ni], v_in[ni], v_in[i]), M_GLASS)
    edges = [bm.edges.get((v_in[i], v_in[(i+1)%n_oc])) for i in range(n_oc)]
    res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=M_GLASS)
    for f in res.get("faces", []):
        f.material_index = M_GLASS

    # Iron oculus outer rim, inner ring, and 4 radial cross mullions
    for r_ring, rw in [(r_oc - 0.04, 0.08), (0.55 * r_oc, 0.05)]:
        r0, r1 = r_ring - rw*0.5, r_ring + rw*0.5
        f0 = [bm.verts.new((r0*math.cos(2*math.pi*i/n_oc), oy - 0.06, oz + r0*math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
        f1 = [bm.verts.new((r1*math.cos(2*math.pi*i/n_oc), oy - 0.06, oz + r1*math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
        b0 = [bm.verts.new((r0*math.cos(2*math.pi*i/n_oc), oy + 0.04, oz + r0*math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
        b1 = [bm.verts.new((r1*math.cos(2*math.pi*i/n_oc), oy + 0.04, oz + r1*math.sin(2*math.pi*i/n_oc))) for i in range(n_oc)]
        for i in range(n_oc):
            ni = (i + 1) % n_oc
            _safe_face(bm, (f1[i], f1[ni], f0[ni], f0[i]), M_IRON)
            _safe_face(bm, (f0[i], f0[ni], b0[ni], b0[i]), M_IRON)
            _safe_face(bm, (b1[i], b1[ni], f1[ni], f1[i]), M_IRON)
    # Cross mullions
    add_box(bm, -r_oc + 0.04, r_oc - 0.04, oy - 0.06, oy + 0.04, oz - 0.03, oz + 0.03, mat_idx=M_IRON)
    add_box(bm, -0.03, 0.03, oy - 0.06, oy + 0.04, oz - r_oc + 0.04, oz + r_oc - 0.04, mat_idx=M_IRON)

    objs["Fachada_Oculo_Geo"] = finalize_mesh(
        bm, "Fachada_Oculo_Geo", col_fac, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.008, subsurf_levels=(1, 1)
    )

    # ==================================================================
    # 7. Torre_Izq_Geo (-X) & Torre_Der_Geo (+X)
    # ==================================================================
    bm_tl = _build_single_tower_bmesh(-12.0, is_left_tower=True)
    objs["Torre_Izq_Geo"] = finalize_mesh(
        bm_tl, "Torre_Izq_Geo", col_tor, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.022, subsurf_levels=(1, 2)
    )

    bm_tr = _build_single_tower_bmesh(+12.0, is_left_tower=False)
    objs["Torre_Der_Geo"] = finalize_mesh(
        bm_tr, "Torre_Der_Geo", col_tor, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.022, subsurf_levels=(1, 2)
    )

    # ==================================================================
    # 8. Torre_Izq_Reloj_Geo (Clock Face + Hands + Lower Lattice on Left Tower!)
    # ==================================================================
    bm = bmesh.new()
    cx_cl = -12.0
    cy_cl = 0.85   # recessed cleanly inside the front belfry opening (Y = 0.55 .. 1.60)
    cz_cl = 24.35
    r_dial = 1.24
    n_cl = 24

    # Molded stone/iron clock bezel ring
    r_bz_out = 1.36
    r_bz_in = 1.18
    f_out = [bm.verts.new((cx_cl + r_bz_out*math.cos(2*math.pi*i/n_cl), cy_cl - 0.16, cz_cl + r_bz_out*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    f_in  = [bm.verts.new((cx_cl + r_bz_in *math.cos(2*math.pi*i/n_cl), cy_cl - 0.16, cz_cl + r_bz_in *math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    b_out = [bm.verts.new((cx_cl + r_bz_out*math.cos(2*math.pi*i/n_cl), cy_cl + 0.12, cz_cl + r_bz_out*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    b_in  = [bm.verts.new((cx_cl + r_bz_in *math.cos(2*math.pi*i/n_cl), cy_cl + 0.12, cz_cl + r_bz_in *math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    for i in range(n_cl):
        ni = (i + 1) % n_cl
        _safe_face(bm, (f_out[i], f_out[ni], f_in[ni], f_in[i]), M_IRON)
        _safe_face(bm, (f_in[i], f_in[ni], b_in[ni], b_in[i]), M_IRON)
        _safe_face(bm, (b_out[i], b_out[ni], f_out[ni], f_out[i]), M_IRON)

    # Solid White Enamel Clock Dial Cylinder (clean outward -Y normal, zero shading split!)
    # Built as concentric quad rings front & back + solid rim
    r_d_mid = r_dial * 0.50
    y_df, y_db_cl = cy_cl - 0.08, cy_cl + 0.08
    # Outer ring front & back
    df_o = [bm.verts.new((cx_cl + r_dial*math.cos(2*math.pi*i/n_cl), y_df, cz_cl + r_dial*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    df_m = [bm.verts.new((cx_cl + r_d_mid*math.cos(2*math.pi*i/n_cl), y_df, cz_cl + r_d_mid*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    db_o = [bm.verts.new((cx_cl + r_dial*math.cos(2*math.pi*i/n_cl), y_db_cl, cz_cl + r_dial*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    db_m = [bm.verts.new((cx_cl + r_d_mid*math.cos(2*math.pi*i/n_cl), y_db_cl, cz_cl + r_d_mid*math.sin(2*math.pi*i/n_cl))) for i in range(n_cl)]
    for i in range(n_cl):
        ni = (i + 1) % n_cl
        _safe_face(bm, (df_o[i], df_o[ni], df_m[ni], df_m[i]), M_DIAL)
        _safe_face(bm, (db_m[i], db_m[ni], db_o[ni], db_o[i]), M_ASHLAR)
        _safe_face(bm, (db_o[i], db_o[ni], df_o[ni], df_o[i]), M_IRON)
    for ring_cap, mat_c in [(df_m, M_DIAL), (db_m, M_ASHLAR)]:
        edges = [bm.edges.get((ring_cap[i], ring_cap[(i+1)%n_cl])) for i in range(n_cl)]
        res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=mat_c)
        for f in res.get("faces", []):
            f.material_index = mat_c

    # 12 Bold Raised 3D Hour Markers around dial
    for h in range(12):
        ang = math.radians(90.0 - h * 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        w_tick = 0.055 if (h % 3 == 0) else 0.038
        tx_v, tz_v = -sa * w_tick, ca * w_tick
        r_a = 0.78 if (h % 3 == 0) else 0.88
        r_b = 1.09
        p0 = [(cx_cl + r_a*ca - tx_v, y_df - 0.05, cz_cl + r_a*sa - tz_v),
              (cx_cl + r_a*ca + tx_v, y_df - 0.05, cz_cl + r_a*sa + tz_v),
              (cx_cl + r_a*ca + tx_v, y_df + 0.01, cz_cl + r_a*sa + tz_v),
              (cx_cl + r_a*ca - tx_v, y_df + 0.01, cz_cl + r_a*sa - tz_v)]
        p1 = [(cx_cl + r_b*ca - tx_v, y_df - 0.05, cz_cl + r_b*sa - tz_v),
              (cx_cl + r_b*ca + tx_v, y_df - 0.05, cz_cl + r_b*sa + tz_v),
              (cx_cl + r_b*ca + tx_v, y_df + 0.01, cz_cl + r_b*sa + tz_v),
              (cx_cl + r_b*ca - tx_v, y_df + 0.01, cz_cl + r_b*sa - tz_v)]
        add_quad_frustum(bm, p0, p1, mat_idx=M_IRON, cap_bot=True, cap_top=True)

    # Bold 3D Clock Hands (set to 10:10 matching crop_front.png!) + center hub
    for ang_deg, length, hw_hand in [(150.0, 0.72, 0.072), (30.0, 1.00, 0.052)]:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        tx_v, tz_v = -sa * hw_hand, ca * hw_hand
        p0 = [(cx_cl - tx_v, y_df - 0.11, cz_cl - tz_v),
              (cx_cl + tx_v, y_df - 0.11, cz_cl + tz_v),
              (cx_cl + tx_v, y_df - 0.03, cz_cl + tz_v),
              (cx_cl - tx_v, y_df - 0.03, cz_cl - tz_v)]
        p1 = [(cx_cl + length*ca - tx_v*0.42, y_df - 0.11, cz_cl + length*sa - tz_v*0.42),
              (cx_cl + length*ca + tx_v*0.42, y_df - 0.11, cz_cl + length*sa + tz_v*0.42),
              (cx_cl + length*ca + tx_v*0.42, y_df - 0.03, cz_cl + length*sa + tz_v*0.42),
              (cx_cl + length*ca - tx_v*0.42, y_df - 0.03, cz_cl + length*sa - tz_v*0.42)]
        add_quad_frustum(bm, p0, p1, mat_idx=M_IRON, cap_bot=True, cap_top=True)
    add_box(bm, cx_cl - 0.11, cx_cl + 0.11, y_df - 0.13, y_df - 0.01, cz_cl - 0.11, cz_cl + 0.11, mat_idx=M_IRON)

    # Horizontal stone divider bar below clock (Z = 22.90 .. 23.12 m)
    add_box(bm, cx_cl - 1.38, cx_cl + 1.38, cy_cl - 0.16, cy_cl + 0.16, 22.90, 23.12, mat_idx=M_TRIM)

    # Lower Ornamental Diamond-Lattice Screen below clock (Z = 20.66 .. 22.90 m, exact match to crop_front.png!)
    # Outer frame
    lx0, lx1 = cx_cl - 1.30, cx_cl + 1.30
    lz0, lz1 = 20.66, 22.90
    add_box(bm, lx0, lx0 + 0.10, cy_cl - 0.10, cy_cl + 0.04, lz0, lz1, mat_idx=M_IRON)
    add_box(bm, lx1 - 0.10, lx1, cy_cl - 0.10, cy_cl + 0.04, lz0, lz1, mat_idx=M_IRON)
    add_box(bm, lx0, lx1, cy_cl - 0.10, cy_cl + 0.04, lz0, lz0 + 0.10, mat_idx=M_IRON)
    add_box(bm, lx0, lx1, cy_cl - 0.10, cy_cl + 0.04, lz1 - 0.10, lz1, mat_idx=M_IRON)
    # Recessed dark backing behind lattice
    add_box(bm, lx0 + 0.06, lx1 - 0.06, cy_cl + 0.00, cy_cl + 0.06, lz0 + 0.06, lz1 - 0.06, mat_idx=M_GLASS)
    # Clean diagonal lattice bars (clipped cleanly to frame bounds!)
    bw_lat = 0.035
    for sgn in (-1.0, 1.0):
        for offset in (-1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8):
            # Line z = (lz0+lz1)/2 + sgn * (x - cx_cl) + offset, clipped to [lx0+0.08, lx1-0.08] x [lz0+0.08, lz1-0.08]
            z_mid = 0.5 * (lz0 + lz1)
            pts = []
            # Intersect with vertical edges x = lx0+0.08, lx1-0.08
            for x_test in (lx0 + 0.08, lx1 - 0.08):
                zt = z_mid + sgn * (x_test - cx_cl) + offset
                if lz0 + 0.07 <= zt <= lz1 - 0.07:
                    pts.append((x_test, zt))
            # Intersect with horizontal edges z = lz0+0.08, lz1-0.08
            for z_test in (lz0 + 0.08, lz1 - 0.08):
                xt = cx_cl + (z_test - z_mid - offset) / sgn
                if lx0 + 0.07 <= xt <= lx1 - 0.07:
                    pts.append((xt, z_test))
            # Deduplicate close points
            uniq = []
            for p in pts:
                if all(math.hypot(p[0]-q[0], p[1]-q[1]) > 0.05 for q in uniq):
                    uniq.append(p)
            if len(uniq) >= 2:
                (xa, za), (xb, zb) = uniq[0], uniq[1]
                dx, dz = xb - xa, zb - za
                L = math.hypot(dx, dz)
                nx, nz = -dz / L * bw_lat, dx / L * bw_lat
                p0 = [(xa - nx, cy_cl - 0.09, za - nz), (xa + nx, cy_cl - 0.09, za + nz),
                      (xa + nx, cy_cl - 0.01, za + nz), (xa - nx, cy_cl - 0.01, za - nz)]
                p1 = [(xb - nx, cy_cl - 0.09, zb - nz), (xb + nx, cy_cl - 0.09, zb + nz),
                      (xb + nx, cy_cl - 0.01, zb + nz), (xb - nx, cy_cl - 0.01, zb - nz)]
                add_quad_frustum(bm, p0, p1, mat_idx=M_IRON, cap_bot=True, cap_top=True)

    objs["Torre_Izq_Reloj_Geo"] = finalize_mesh(
        bm, "Torre_Izq_Reloj_Geo", col_tor, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.006, subsurf_levels=(1, 1)
    )

    # ==================================================================
    # 9. Torre_Der_Campana_Geo (Cast Bronze Bell + Timber Yoke on Right Tower!)
    # ==================================================================
    bm = bmesh.new()
    bx, by = 12.0, 4.25
    bz_top = 24.05  # hung clearly inside open belfry arch (visible from street, front & right side!)

    # Heavy horizontal timber support beam & yoke spanning inside the belfry
    add_box(bm, bx - 2.65, bx + 2.65, by - 0.16, by + 0.16, bz_top + 0.12, bz_top + 0.44, mat_idx=M_WOOD)
    # Sculpted curved timber headstock / yoke
    add_box(bm, bx - 0.72, bx + 0.72, by - 0.24, by + 0.24, bz_top - 0.05, bz_top + 0.38, mat_idx=M_WOOD)
    # Iron suspension straps around yoke
    for sx in (-0.42, 0.0, 0.42):
        add_box(bm, bx + sx - 0.04, bx + sx + 0.04, by - 0.27, by + 0.27, bz_top - 0.08, bz_top + 0.42, mat_idx=M_IRON)

    # Lathe-revolved pure-quad Cast Bronze Church Bell (24 segments!)
    # Profile [(radius, z_world), ...] running bottom rim -> flared lip -> waist -> shoulder -> crown
    bell_profile = [
        (0.68, bz_top - 1.68),   # inner lip rim
        (0.76, bz_top - 1.68),   # outer flared sound bow edge
        (0.74, bz_top - 1.56),
        (0.60, bz_top - 1.38),   # sound bow curve
        (0.49, bz_top - 1.10),   # lower waist
        (0.42, bz_top - 0.78),   # upper waist
        (0.38, bz_top - 0.46),   # shoulder
        (0.32, bz_top - 0.26),   # crown neck
        (0.18, bz_top - 0.10),   # crown top
    ]
    n_b = 24
    rings = []
    for r, z in bell_profile:
        rings.append([bm.verts.new((bx + r*math.cos(2*math.pi*i/n_b),
                                    by + r*math.sin(2*math.pi*i/n_b), z)) for i in range(n_b)])
    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(n_b):
            ni = (i + 1) % n_b
            _safe_face(bm, (r0[i], r0[ni], r1[ni], r1[i]), M_BRONZE)
    # Inner hollow cavity of bell (so looking up from below shows real thickness!)
    inner_bell = [
        (0.68, bz_top - 1.68),
        (0.52, bz_top - 1.35),
        (0.34, bz_top - 0.75),
        (0.24, bz_top - 0.30),
    ]
    irings = [rings[0]]
    for r, z in inner_bell[1:]:
        irings.append([bm.verts.new((bx + r*math.cos(2*math.pi*i/n_b),
                                     by + r*math.sin(2*math.pi*i/n_b), z)) for i in range(n_b)])
    for j in range(len(irings) - 1):
        r0, r1 = irings[j], irings[j + 1]
        for i in range(n_b):
            ni = (i + 1) % n_b
            _safe_face(bm, (r0[ni], r0[i], r1[i], r1[ni]), M_BRONZE)
    # Grid-fill top crown cap & inner ceiling cap (100% pure quads!)
    for cap_ring in (rings[-1], irings[-1]):
        edges = [bm.edges.get((cap_ring[i], cap_ring[(i+1)%n_b])) for i in range(n_b)]
        res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=M_BRONZE)
        for f in res.get("faces", []):
            f.material_index = M_BRONZE

    # Clapper stem & spherical/octagonal clapper ball hanging cleanly at bell mouth
    add_cylinder_quad(bm, bx, by, bz_top - 1.72, bz_top - 0.32, 0.035, 0.035, n_seg=12, mat_idx=M_IRON)
    add_cylinder_quad(bm, bx, by, bz_top - 1.88, bz_top - 1.66, 0.11, 0.11, n_seg=12, mat_idx=M_IRON, cap_top=True, cap_bot=True)

    objs["Torre_Der_Campana_Geo"] = finalize_mesh(
        bm, "Torre_Der_Campana_Geo", col_tor, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.008, subsurf_levels=(1, 2)
    )

    return objs
