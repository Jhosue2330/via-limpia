"""
Phase 3: Main Nave, Pitched Terracotta Roofs, Transept, Apse, Lateral Annexes,
Octagonal Drum, 8-Ribbed Central Dome (via Array + Empty), and Lantern (Cupulin)
of the Catedral de Huancayo.

- Exact alignment with Twin Towers (Y = 0.0..8.5 m) and Crossing Center (0, 43.5 m).
- Uses live SOLIDIFY modifiers on Nave walls and pitched roof shells, live MIRROR X
  on symmetrical transept/apse/roof structures, and live ARRAY + Object Offset Empty
  (45 deg Z rotation, count = 8) for the octagonal drum and main central dome!
- 100% pure-quad topology across every single object.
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
    add_hollow_gable_roof,
    add_hipped_roof_shell,
    add_arched_wall_panel,
    add_quad_dome,
    add_cylinder_quad,
    add_mullioned_window,
    finalize_mesh,
)

# Material slot indices matching mat_list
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


def _add_single_sided_wall_strip(bm, p0, p1, z0, z1, mat_idx=M_STUCCO, subdiv_h=1, subdiv_z=1):
    """Creates a single-sided outward-facing pure-quad wall strip for SOLIDIFY."""
    x0, y0 = p0
    x1, y1 = p1
    grid = []
    for k in range(subdiv_z + 1):
        fz = z0 + (z1 - z0) * k / subdiv_z
        row = []
        for i in range(subdiv_h + 1):
            t = i / subdiv_h
            row.append(bm.verts.new((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, fz)))
        grid.append(row)
    for k in range(subdiv_z):
        for i in range(subdiv_h):
            _safe_face(bm, (grid[k][i], grid[k][i+1], grid[k+1][i+1], grid[k+1][i]), mat_idx)


def _add_single_sided_windowed_wall_x(bm, x_plane, y0, y1, z0, z1, windows,
                                      facing='+X', mat_idx=M_STUCCO):
    """
    Single-sided pure-quad wall along Y on x=x_plane with clean rectangular
    cutouts for windows (ready for SOLIDIFY wall thickness!).
    windows: list of (yc, w, z_sill, z_top) sorted by yc.
    """
    # Build sorted Y cuts and Z cuts
    y_cuts = [y0]
    for yc, w, zs, zt in windows:
        y_cuts.extend([yc - 0.5*w, yc + 0.5*w])
    y_cuts.append(y1)
    y_cuts = sorted(set(round(v, 4) for v in y_cuts))

    z_cuts = [z0, z1]
    for yc, w, zs, zt in windows:
        z_cuts.extend([zs, zt])
    z_cuts = sorted(set(round(v, 4) for v in z_cuts))

    def is_hole(ym, zm):
        for yc, w, zs, zt in windows:
            if (yc - 0.5*w + 1e-3 < ym < yc + 0.5*w - 1e-3) and (zs + 1e-3 < zm < zt - 1e-3):
                return True
        return False

    verts = {}
    def gv(iy, iz):
        key = (iy, iz)
        if key not in verts:
            verts[key] = bm.verts.new((x_plane, y_cuts[iy], z_cuts[iz]))
        return verts[key]

    for iy in range(len(y_cuts) - 1):
        ym = 0.5 * (y_cuts[iy] + y_cuts[iy + 1])
        for iz in range(len(z_cuts) - 1):
            zm = 0.5 * (z_cuts[iz] + z_cuts[iz + 1])
            if is_hole(ym, zm):
                continue
            v00, v10, v11, v01 = gv(iy, iz), gv(iy+1, iz), gv(iy+1, iz+1), gv(iy, iz+1)
            if facing == '+X':
                _safe_face(bm, (v00, v10, v11, v01), mat_idx)
            else:
                _safe_face(bm, (v10, v00, v01, v11), mat_idx)


def _add_octagonal_profile_wedge(bm, z_base, profile_pts, r_apothem, mat_idx=M_TRIM):
    """
    Builds 1/8th mitered octagonal molding wedge (centered on -Y, angles -22.5..+22.5 deg)
    so Array (count=8, 45 deg Z) closes a watertight mitered octagonal cornice/plinth!
    """
    a0 = -math.pi * 0.5 - math.pi / 8.0
    a1 = -math.pi * 0.5 + math.pi / 8.0
    sec = 1.0 / math.cos(math.pi / 8.0)

    rings = []
    for out_d, dz in profile_pts:
        rc = (r_apothem + out_d) * sec
        z = z_base + dz
        v0 = bm.verts.new((rc * math.cos(a0), rc * math.sin(a0), z))
        v1 = bm.verts.new((rc * math.cos(a1), rc * math.sin(a1), z))
        rings.append((v0, v1))

    for i in range(len(rings) - 1):
        a0v, a1v = rings[i]
        b0v, b1v = rings[i + 1]
        _safe_face(bm, (a0v, a1v, b1v, b0v), mat_idx)


def build_nave_and_dome(collections, root_empty, mat_list):
    """Builds all Phase 3 objects and links them to Nave_y_Crucero & Cupula_Central."""
    col_nave = collections["Nave_y_Crucero"]
    col_cup = collections["Cupula_Central"]
    objs = {}

    DOME_Y = 43.50  # Crossing & Central Dome axis Y coordinate

    # ==================================================================
    # 1. Nave_Geo (Single-sided Pure-Quad Wall Shell + Live SOLIDIFY 0.85m!)
    # ==================================================================
    bm = bmesh.new()
    # Nave outer walls span X = -9.00 .. +9.00 m, Y = 8.40 .. 36.90 m, Z = 0.00 .. 13.45 m
    # Right (+X) wall has 2 recessed upper windows matching crop_side.png!
    # Window 1 (narrow arched look): Y = 24.4 m, w = 1.45 m, Z = 7.75 .. 10.75 m
    # Window 2 (wider segmental-arched): Y = 31.8 m, w = 2.05 m, Z = 7.75 .. 11.00 m
    nave_right_wins = [
        (24.40, 1.45, 7.75, 10.75),
        (31.80, 2.05, 7.75, 11.00),
    ]
    _add_single_sided_windowed_wall_x(
        bm, x_plane=9.00, y0=8.40, y1=36.90, z0=0.00, z1=13.45,
        windows=nave_right_wins, facing='+X', mat_idx=M_STUCCO
    )
    # Left (-X) nave wall (matching symmetric upper clerestory windows)
    _add_single_sided_windowed_wall_x(
        bm, x_plane=-9.00, y0=8.40, y1=36.90, z0=0.00, z1=13.45,
        windows=[(15.50, 1.80, 9.80, 11.80), (24.40, 1.80, 9.80, 11.80)],
        facing='-X', mat_idx=M_STUCCO
    )
    # Connect nave front closure seamlessly behind facade attic (Y = 2.10 .. 8.50)
    _add_single_sided_wall_strip(bm, (-9.00, 2.15), (-9.00, 8.40), 0.00, 13.45, mat_idx=M_STUCCO, subdiv_h=2, subdiv_z=3)
    _add_single_sided_wall_strip(bm, (9.00, 8.40), (9.00, 2.15), 0.00, 13.45, mat_idx=M_STUCCO, subdiv_h=2, subdiv_z=3)

    objs["Nave_Geo"] = finalize_mesh(
        bm, "Nave_Geo", col_nave, parent=root_empty,
        materials=mat_list, mirror_x=False,
        solidify_thickness=0.85, solidify_offset=-1.0,
        bevel_width=0.018, subsurf_levels=(1, 1),
        crease_angle_deg=15.0, crease_value=1.0
    )
    # Use Simple subdivision on Nave_Geo's flat rectangular wall shell so 90-deg
    # window openings stay crisp rectangular while preserving Subsurf density control!
    for m in objs["Nave_Geo"].modifiers:
        if m.type == "SUBSURF":
            m.subdivision_type = "SIMPLE"

    # ==================================================================
    # 2. Nave_Ventanas_y_Zocalo_Geo (Socle, Eaves Cornice & Nave Windows)
    # ==================================================================
    bm = bmesh.new()
    # Brown stone base socle along both nave exterior walls (Z = 0.00 .. 1.25 m)
    add_box(bm, 8.95, 9.14, 8.40, 36.90, 0.00, 1.25, mat_idx=M_SOCLE, subdiv_y=6)
    add_box(bm, -9.14, -8.95, 8.40, 36.90, 0.00, 1.25, mat_idx=M_SOCLE, subdiv_y=6)
    # Projecting molded stone eave cornice at top of nave walls (Z = 12.95 .. 13.45 m)
    add_box(bm, 8.95, 9.35, 8.40, 36.90, 12.95, 13.45, mat_idx=M_TRIM, subdiv_y=6)
    add_box(bm, -9.35, -8.95, 8.40, 36.90, 12.95, 13.45, mat_idx=M_TRIM, subdiv_y=6)

    # Right (+X) nave windows (matching crop_side.png!)
    # Narrow arched window at Y = 24.4 m
    add_mullioned_window(
        bm, center=(9.00, 24.40, 7.75), width=1.45, rect_h=2.28, arch_r=0.72,
        depth=0.85, facing='+X', cols=2, rows=3,
        mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=False
    )
    # Stone surround around narrow arched window
    add_box(bm, 8.92, 9.15, 24.40 - 0.92, 24.40 + 0.92, 7.55, 7.78, mat_idx=M_TRIM)
    add_box(bm, 8.92, 9.12, 24.40 - 0.90, 24.40 - 0.72, 7.78, 10.85, mat_idx=M_TRIM)
    add_box(bm, 8.92, 9.12, 24.40 + 0.72, 24.40 + 0.90, 7.78, 10.85, mat_idx=M_TRIM)
    add_box(bm, 8.92, 9.15, 24.40 - 0.92, 24.40 + 0.92, 10.72, 10.96, mat_idx=M_TRIM)

    # Wider upper window at Y = 31.8 m
    add_mullioned_window(
        bm, center=(9.00, 31.80, 7.75), width=2.05, rect_h=3.25, arch_r=0.0,
        depth=0.85, facing='+X', cols=3, rows=4,
        mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=True
    )

    # Left (-X) nave clerestory windows
    for wy_l in (15.50, 24.40):
        add_mullioned_window(
            bm, center=(-9.00, wy_l, 9.80), width=1.80, rect_h=2.00, arch_r=0.0,
            depth=0.85, facing='-X', cols=2, rows=2,
            mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=True
        )

    objs["Nave_Ventanas_y_Zocalo_Geo"] = finalize_mesh(
        bm, "Nave_Ventanas_y_Zocalo_Geo", col_nave, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.015, subsurf_levels=(1, 1)
    )

    # ==================================================================
    # 3. Nave_Techo_Geo (Pitched Gable Roof with Live MIRROR X + SOLIDIFY!)
    # ==================================================================
    bm = bmesh.new()
    # Model ONLY the -X half slope (X = -9.65 .. 0.00 m), Y = 2.25 .. 37.30 m
    # Eave Z = 13.30 m -> Ridge Z = 16.85 m (smooth clean quad grid!)
    nx_r, ny_r = 6, 18
    y_start, y_end = 2.25, 37.30
    x_eave, x_ridge = -9.65, 0.00
    z_eave, z_ridge = 13.30, 16.85

    grid = []
    for j in range(ny_r + 1):
        y = y_start + (y_end - y_start) * j / ny_r
        row = []
        for i in range(nx_r + 1):
            t = i / nx_r
            x = x_eave + (x_ridge - x_eave) * t
            z = z_eave + (z_ridge - z_eave) * t
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny_r):
        for i in range(nx_r):
            _safe_face(bm, (grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]), M_TERRA)

    objs["Nave_Techo_Geo"] = finalize_mesh(
        bm, "Nave_Techo_Geo", col_nave, parent=root_empty,
        materials=mat_list, mirror_x=True,
        solidify_thickness=0.38, solidify_offset=1.0,
        bevel_width=0.015, subsurf_levels=(1, 1), uv_scale=0.30
    )

    # ==================================================================
    # 4. Crucero_y_Abside_Geo (Transept, Crossing Podium, Apse & Rear Sacristies, MIRROR X!)
    # ==================================================================
    bm = bmesh.new()
    ty0, ty1 = 36.80, 50.20   # Transept Y span (13.40 m deep, centered at 43.50 m!)
    tx_out = -15.80           # Transept outer gable wall (-X half -> mirrored to +15.80 m!)

    # Transept main masonry mass (X = -15.80 .. 0.00 m, Z = 0.00 .. 13.45 m)
    add_box(bm, tx_out, 0.00, ty0, ty1, 1.25, 13.45, mat_idx=M_STUCCO, cap_xmax=False, subdiv_x=3, subdiv_y=3, subdiv_z=3)
    # Brown stone socle around transept
    add_box(bm, tx_out - 0.12, 0.00, ty0 - 0.12, ty1 + 0.12, 0.00, 1.25, mat_idx=M_SOCLE, cap_xmax=False)
    # Architectural mid-upper horizontal cornice molding on transept facade (Z = 12.60 .. 13.05 m, visible in crop_side!)
    add_box(bm, tx_out - 0.35, 0.00, ty0 - 0.25, ty1 + 0.25, 12.60, 13.08, mat_idx=M_TRIM, cap_xmax=False)

    # Transept Pure-Quad Gable Wall & Hollow Overhanging Terracotta Roof!
    # White stucco gable wall cleanly fills up to roof soffit (visible on +X and -X ends!)
    add_quad_gable_prism(
        bm, x0=tx_out, x1=0.00, y0=ty0, y1=ty1,
        z_base=13.40, z_eave=13.52, z_peak=17.28,
        ridge_axis='X', mat_idx=M_STUCCO
    )
    # Hollow double-pitched terracotta roof slab (leaves white stucco gable triangle exposed!)
    add_hollow_gable_roof(
        bm, x0=tx_out - 0.68, x1=0.00, y0=ty0 - 0.58, y1=ty1 + 0.58,
        z_eave=13.38, z_peak=17.28, thickness=0.42,
        ridge_axis='X', half_neg_x=True, mat_idx=M_TERRA
    )
    # Stone gable parapet/bargeboard coping along outer transept roof rake (ref_top.jpg!)
    add_hollow_gable_roof(
        bm, x0=tx_out - 0.58, x1=tx_out + 0.35, y0=ty0 - 0.52, y1=ty1 + 0.52,
        z_eave=13.50, z_peak=17.42, thickness=0.46,
        ridge_axis='X', half_neg_x=False, mat_idx=M_TRIM
    )

    # Crossing Square Podium (extends solidly down into nave/transept mass -> ZERO sky gaps!)
    pod_r = 6.95
    add_box(bm, -pod_r, 0.00, DOME_Y - 6.65, DOME_Y + 6.65, 12.50, 17.65,
            mat_idx=M_STUCCO, cap_xmax=False, subdiv_x=2, subdiv_y=2)
    add_box(bm, -pod_r - 0.16, 0.00, DOME_Y - 6.80, DOME_Y + 6.80, 17.45, 17.75,
            mat_idx=M_TRIM, cap_xmax=False)

    # Diagonal Corner Rooflets tucked cleanly at the 4 corners of the Crossing Podium
    for sy_c in (-1, 1):
        cx_r = -5.55
        cy_r = DOME_Y + sy_c * 5.45
        add_hipped_roof_shell(
            bm, cx_r - 1.55, cx_r + 1.55, cy_r - 1.40, cy_r + 1.40,
            z_eave=17.35, z_peak=18.50,
            ridge_inset_x=1.20, ridge_inset_y=1.10,
            mat_idx=M_TERRA, cap_bottom=True
        )

    # Apse / Presbytery behind Transept (X = -7.60 .. 0.00 m, Y = 50.20 .. 58.00 m)
    ap_x = -7.60
    ap_y0, ap_y1 = 50.20, 58.00
    add_box(bm, ap_x, 0.00, ap_y0, ap_y1, 1.25, 13.45,
            mat_idx=M_STUCCO, cap_xmax=False, subdiv_x=2, subdiv_y=2, subdiv_z=3)
    add_box(bm, ap_x - 0.12, 0.00, ap_y0, ap_y1 + 0.12, 0.00, 1.25, mat_idx=M_SOCLE, cap_xmax=False)
    # Apse White Stucco Gable Wall (facing +Y rear, visible in crop_back.png!)
    add_quad_gable_prism(
        bm, x0=ap_x, x1=0.00, y0=ap_y0, y1=ap_y1,
        z_base=13.40, z_eave=13.52, z_peak=16.92,
        ridge_axis='Y', mat_idx=M_STUCCO, half_neg_x=True
    )
    # Apse Hollow Terracotta Pitched Roof (leaves white stucco rear gable triangle cleanly exposed!)
    add_hollow_gable_roof(
        bm, x0=ap_x - 0.65, x1=0.00, y0=ap_y0 - 0.25, y1=ap_y1 + 0.58,
        z_eave=13.38, z_peak=16.92, thickness=0.40,
        ridge_axis='Y', half_neg_x=True, mat_idx=M_TERRA
    )
    # Rear Apse Stone Gable Parapet Coping along rear roof rake (ref_top.jpg & crop_back.png!)
    add_hollow_gable_roof(
        bm, x0=ap_x - 0.52, x1=0.00, y0=ap_y1 - 0.35, y1=ap_y1 + 0.45,
        z_eave=13.50, z_peak=17.06, thickness=0.44,
        ridge_axis='Y', half_neg_x=True, mat_idx=M_TRIM
    )

    # Flanking Rear Sacristy / Side Chapel (X = -13.10 .. -7.50 m, Y = 50.20 .. 56.40 m, mirrored to +X!)
    sac_x0, sac_x1 = -13.10, -7.50
    sac_y0, sac_y1 = 50.20, 56.40
    add_box(bm, sac_x0, sac_x1, sac_y0, sac_y1, 1.25, 7.60, mat_idx=M_STUCCO, subdiv_x=2, subdiv_y=2, subdiv_z=2)
    add_box(bm, sac_x0 - 0.12, sac_x1, sac_y0, sac_y1 + 0.12, 0.00, 1.25, mat_idx=M_SOCLE)
    add_box(bm, sac_x0 - 0.26, sac_x1, sac_y0, sac_y1 + 0.26, 7.45, 7.75, mat_idx=M_TRIM)
    # Sloped hipped/lean-to terracotta roof rising cleanly up against the apse wall (exact match to crop_back!)
    bot_sac = [
        (sac_x0 - 0.55, sac_y0 - 0.10, 7.68),
        (sac_x1 + 0.10, sac_y0 - 0.10, 7.68),
        (sac_x1 + 0.10, sac_y1 + 0.55, 7.68),
        (sac_x0 - 0.55, sac_y1 + 0.55, 7.68),
    ]
    top_sac = [
        (sac_x1 - 0.15, sac_y0 + 0.20, 10.65),
        (sac_x1 + 0.10, sac_y0 + 0.20, 10.65),
        (sac_x1 + 0.10, sac_y1 - 1.95, 10.65),
        (sac_x1 - 0.15, sac_y1 - 1.95, 10.65),
    ]
    add_quad_frustum(bm, bot_sac, top_sac, mat_idx=M_TERRA, cap_bot=True, cap_top=True)

    objs["Crucero_y_Abside_Geo"] = finalize_mesh(
        bm, "Crucero_y_Abside_Geo", col_nave, parent=root_empty,
        materials=mat_list, mirror_x=True, bevel_width=0.02, subsurf_levels=(1, 1), uv_scale=0.28
    )

    # ==================================================================
    # 5. Anexos_Laterales_Geo (Asymmetric Side Buildings matching Top & Side Views!)
    # ==================================================================
    bm = bmesh.new()

    # A. Right Front 2-Story Annex (+X, right behind Bell Tower: X = 9.0..18.2 m, Y = 8.4..22.6 m)
    ax0, ax1 = 8.90, 18.20
    ay0, ay1 = 8.40, 22.60
    # Inner core recessed 0.42 m back from +X face so all 4 windows sit cleanly recessed in real openings!
    add_box(bm, ax0, ax1 - 0.42, ay0, ay1, 1.25, 10.25, mat_idx=M_STUCCO, subdiv_x=2, subdiv_y=4, subdiv_z=3)
    add_box(bm, ax0, ax1 + 0.14, ay0, ay1 + 0.14, 0.00, 1.25, mat_idx=M_SOCLE)
    # Real outer stucco piers & spandrel bands around the 2x2 windows on +X face (X = ax1-0.42 .. ax1)
    # Y cuts: [8.40, 11.36, 13.04, 17.96, 19.64, 22.60]; Z cuts: [1.25, 2.05, 4.60, 5.65, 8.55, 10.25]
    y_bands = [ay0, 11.36, 13.04, 17.96, 19.64, ay1]
    z_bands = [1.25, 2.05, 4.60, 5.65, 8.55, 10.25]
    win_cells = {(1, 1), (3, 1), (1, 3), (3, 3)}  # (iy, iz) cells that are open window bays!
    for iy in range(len(y_bands) - 1):
        for iz in range(len(z_bands) - 1):
            if (iy, iz) in win_cells:
                continue
            add_box(bm, ax1 - 0.42, ax1, y_bands[iy], y_bands[iy+1], z_bands[iz], z_bands[iz+1], mat_idx=M_STUCCO)

    add_box(bm, ax0, ax1 + 0.28, ay0 - 0.10, ay1 + 0.28, 10.05, 10.35, mat_idx=M_TRIM)
    # Hipped Terracotta Roof (eave Z = 10.28 m -> ridge Z = 13.25 m)
    add_hipped_roof_shell(
        bm, ax0 - 0.10, ax1 + 0.68, ay0 - 0.20, ay1 + 0.68,
        z_eave=10.28, z_peak=13.25,
        ridge_inset_x=4.40, ridge_inset_y=3.40,
        mat_idx=M_TERRA, cap_bottom=True
    )
    # 2x2 Recessed Rectangular Windows on +X face (dark glass + wood mullions + upper balconettes!)
    for wy_a in (12.20, 18.80):
        # Ground floor window (Z = 2.05 .. 4.60 m, recessed cleanly inside the 0.42 m opening!)
        add_mullioned_window(
            bm, center=(ax1, wy_a, 2.05), width=1.68, rect_h=2.55, arch_r=0.0,
            depth=0.38, facing='+X', cols=2, rows=3,
            mat_frame=M_WOOD, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=True
        )
        # Second floor tall window with lower wood spandrel/balconette panel (Z = 5.65 .. 8.55 m)
        add_mullioned_window(
            bm, center=(ax1, wy_a, 6.45), width=1.68, rect_h=2.10, arch_r=0.0,
            depth=0.38, facing='+X', cols=2, rows=2,
            mat_frame=M_WOOD, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=True
        )
        # Lower wood balustrade / apron panel recessed cleanly inside upper window bay (Z = 5.65 .. 6.45 m)
        add_box(bm, ax1 - 0.24, ax1 - 0.08, wy_a - 0.84, wy_a + 0.84, 5.65, 6.45, mat_idx=M_WOOD)
        add_box(bm, ax1 - 0.12, ax1 + 0.16, wy_a - 0.96, wy_a + 0.96, 5.48, 5.68, mat_idx=M_TRIM)

    # Low stone courtyard walkway along +X side of exposed nave wall (keeps nave wall & windows 100% open!)
    add_box(bm, 8.95, 11.20, 22.50, 36.90, 0.00, 0.35, mat_idx=M_TRIM)

    # B. Right Rear 1-Story Side Chapel (+X, outside Transept: X = 15.2..22.4 m, Y = 37.0..53.2 m)
    cx0, cx1 = 15.20, 22.40
    cy0, cy1 = 37.00, 53.20
    # Solid interior core + pure-quad front (+X) wall panels with 2 real semicircular arched windows!
    add_box(bm, cx0, cx1 - 0.70, cy0, cy1, 1.25, 7.60, mat_idx=M_STUCCO, subdiv_y=3, subdiv_z=2)
    add_box(bm, cx0, cx1 + 0.14, cy0 - 0.14, cy1 + 0.14, 0.00, 1.25, mat_idx=M_SOCLE)
    # Two pure-quad arched window wall panels along +X face (Y = 37.0..45.1 and 45.1..53.2)
    for wy_c in (41.05, 49.15):
        add_arched_wall_panel(
            bm, center=(cx1, wy_c, 1.25), width=8.10, height=6.35, depth=0.72,
            arch_w=2.15, sill_z=1.15, spring_z=3.85,
            facing='+X', n_arch=12,
            mat_wall=M_STUCCO, mat_trim=M_TRIM,
            open_through=False, half_neg_u=False,
            add_archivolt=True, archivolt_w=0.20, archivolt_proj=0.10,
            add_keystone=False, add_imposts=False,
        )
        add_mullioned_window(
            bm, center=(cx1, wy_c, 2.40), width=2.12, rect_h=2.68, arch_r=1.06,
            depth=0.65, facing='+X', cols=3, rows=3,
            mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=False
        )
    # Cornice & Hipped Terracotta Roof of Right Rear Chapel (eave Z = 7.60 -> peak Z = 10.45 m)
    add_box(bm, cx0, cx1 + 0.28, cy0 - 0.28, cy1 + 0.28, 7.45, 7.72, mat_idx=M_TRIM)
    add_hipped_roof_shell(
        bm, cx0 - 0.10, cx1 + 0.68, cy0 - 0.68, cy1 + 0.68,
        z_eave=7.65, z_peak=10.48,
        ridge_inset_x=3.50, ridge_inset_y=3.80,
        mat_idx=M_TERRA, cap_bottom=True
    )

    # C. Left Side Buttressed Aisle (-X, behind Clock Tower: X = -12.6..-8.9 m, Y = 8.4..28.6 m)
    lx0, lx1 = -12.60, -8.90
    ly0, ly1 = 8.40, 28.60
    add_box(bm, lx0, lx1, ly0, ly1, 1.25, 8.95, mat_idx=M_STUCCO, subdiv_y=4, subdiv_z=2)
    add_box(bm, lx0 - 0.14, lx1, ly0, ly1, 0.00, 1.25, mat_idx=M_SOCLE)
    # Stone parapet coping along outer left edge (matching ref_top.jpg!)
    add_box(bm, lx0 - 0.18, lx0 + 0.55, ly0, ly1, 8.95, 9.65, mat_idx=M_TRIM)
    # Lean-to terracotta aisle roof sloping from X = -12.1 to nave wall X = -8.9
    bot_la = [(lx0 + 0.45, ly0, 8.95), (lx1 + 0.10, ly0, 8.95),
              (lx1 + 0.10, ly1, 8.95), (lx0 + 0.45, ly1, 8.95)]
    top_la = [(lx0 + 0.45, ly0, 9.15), (lx1 + 0.10, ly0, 10.45),
              (lx1 + 0.10, ly1, 10.45), (lx0 + 0.45, ly1, 9.15)]
    add_quad_frustum(bm, bot_la, top_la, mat_idx=M_TERRA, cap_bot=True, cap_top=True)
    # Two prominent transverse stone buttresses on left aisle roof (ref_top.jpg!)
    for by_b in (17.50, 26.20):
        add_box(bm, lx0 - 0.55, lx1, by_b - 0.62, by_b + 0.62, 0.00, 10.35, mat_idx=M_TRIM)

    # D. Left Lateral Gabled Wing (-X, X = -22.2..-8.9 m, Y = 28.6..38.8 m, ref_top.jpg!)
    wx0, wx1 = -22.20, -8.90
    wy0, wy1 = 28.60, 38.80
    add_box(bm, wx0, wx1, wy0, wy1, 1.25, 9.35, mat_idx=M_STUCCO, subdiv_x=3, subdiv_y=2, subdiv_z=2)
    add_box(bm, wx0 - 0.14, wx1, wy0 - 0.14, wy1 + 0.14, 0.00, 1.25, mat_idx=M_SOCLE)
    add_box(bm, wx0 - 0.25, wx1, wy0 - 0.25, wy1 + 0.25, 9.15, 9.45, mat_idx=M_TRIM)
    # White stucco gable infill + hollow overhanging terracotta roof
    add_quad_gable_prism(
        bm, x0=wx0, x1=wx1, y0=wy0, y1=wy1,
        z_base=9.30, z_eave=9.42, z_peak=12.05,
        ridge_axis='X', mat_idx=M_STUCCO
    )
    add_hollow_gable_roof(
        bm, x0=wx0 - 0.55, x1=wx1 + 0.20, y0=wy0 - 0.55, y1=wy1 + 0.55,
        z_eave=9.35, z_peak=12.05, thickness=0.38,
        ridge_axis='X', half_neg_x=False, mat_idx=M_TERRA
    )
    # Narrow flat stone-parapet terrace strip behind left wing (Y = 38.8..41.0 m, ref_top.jpg!)
    add_box(bm, wx0 + 0.45, -15.60, 38.80, 41.00, 0.00, 8.70, mat_idx=M_STUCCO)
    add_box(bm, wx0 + 0.35, -15.60, 38.80, 41.12, 8.70, 9.15, mat_idx=M_TRIM)

    objs["Anexos_Laterales_Geo"] = finalize_mesh(
        bm, "Anexos_Laterales_Geo", col_nave, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.018, subsurf_levels=(1, 1), uv_scale=0.28
    )

    # ==================================================================
    # 6. Cupula_Array_Empty (Object Offset rotated 45 deg around Z for 8-fold radial Array!)
    # ==================================================================
    arr_empty = bpy.data.objects.new("Cupula_Array_Empty", None)
    arr_empty.empty_display_type = "ARROWS"
    arr_empty.empty_display_size = 2.5
    arr_empty.location = (0.0, DOME_Y, 0.0)
    arr_empty.rotation_euler = (0.0, 0.0, math.radians(45.0))
    arr_empty.scale = (1.0, 1.0, 1.0)
    col_cup.objects.link(arr_empty)
    arr_empty.parent = root_empty
    objs["Cupula_Array_Empty"] = arr_empty

    # ==================================================================
    # 7. Cupula_Tambor_Geo (1/8th Octagonal Drum Bay + Live ARRAY x8!)
    # ==================================================================
    # Local origin = (0, DOME_Y, 0); flat octagonal face sits at local y = -R_ap = -6.38 m facing -Y!
    bm = bmesh.new()
    R_ap = 6.38
    face_w = 2.0 * R_ap * math.tan(math.pi / 8.0)   # 5.285 m exact octagonal side length!

    # Octagonal Base Plinth (Z = 17.50 .. 18.25 m)
    _add_octagonal_profile_wedge(
        bm, 17.50,
        [(0.28, 0.00), (0.28, 0.45), (0.16, 0.62), (0.00, 0.75)],
        r_apothem=R_ap, mat_idx=M_TRIM
    )

    # Pure-Quad Semicircular-Arched Drum Wall Panel (Z = 18.25 .. 22.30 m, depth = 0.75 m)
    add_arched_wall_panel(
        bm, center=(0.0, -R_ap, 18.25), width=face_w, height=4.05, depth=0.75,
        arch_w=1.88, sill_z=0.22, spring_z=2.45,
        facing='-Y', n_arch=12,
        mat_wall=M_STUCCO, mat_trim=M_TRIM,
        open_through=True, half_neg_u=False,
        add_archivolt=True, archivolt_w=0.18, archivolt_proj=0.10,
        add_keystone=False, add_imposts=False,
    )
    # Recessed Multi-Pane Arched Drum Window inside the opening!
    add_mullioned_window(
        bm, center=(0.0, -R_ap, 18.47), width=1.84, rect_h=2.22, arch_r=0.92,
        depth=0.68, facing='-Y', cols=3, rows=4,
        mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=False
    )

    # Horizontal Mid-Impost Stringcourse Band at window springing (Z = 20.52 .. 20.84 m, matching crop_side & crop_back!)
    # Split cleanly left & right of window opening so it doesn't cross the glass!
    hw_f = 0.5 * face_w
    for xa, xb in [(-hw_f, -0.96), (0.96, hw_f)]:
        add_box(bm, xa, xb, -R_ap - 0.16, -R_ap + 0.04, 20.52, 20.84, mat_idx=M_TRIM)

    # Octagonal Corner Pilaster centered at theta = +22.5 deg (mitered along the radial corner!)
    ang_c = -math.pi * 0.5 + math.pi / 8.0
    ca, sa = math.cos(ang_c), math.sin(ang_c)
    tx_p, ty_p = -sa, ca
    r_c = R_ap / math.cos(math.pi / 8.0)   # 6.906 m
    pw_half = 0.34
    for za, zb, rp_out in [(18.25, 18.60, 0.28), (18.60, 21.90, 0.22), (21.90, 22.30, 0.30)]:
        r_in = r_c - 0.35
        r_out = r_c + rp_out
        pb = [
            (r_in*ca - pw_half*tx_p,  r_in*sa - pw_half*ty_p,  za),
            (r_out*ca - pw_half*tx_p, r_out*sa - pw_half*ty_p, za),
            (r_out*ca + pw_half*tx_p, r_out*sa + pw_half*ty_p, za),
            (r_in*ca + pw_half*tx_p,  r_in*sa + pw_half*ty_p,  za),
        ]
        pt = [(p[0], p[1], zb) for p in pb]
        add_quad_frustum(bm, pb, pt, mat_idx=M_TRIM, cap_bot=True, cap_top=True)

    # Bold Projecting Upper Octagonal Drum Entablature & Cornice (Z = 22.25 .. 23.15 m)
    drum_cornice_prof = [
        (0.00, 0.00),
        (0.14, 0.12),
        (0.14, 0.32),
        (0.32, 0.48),
        (0.54, 0.70),
        (0.58, 0.85),
        (0.42, 0.90),
        (-0.70, 0.90),
        (-0.70, 0.00),
    ]
    _add_octagonal_profile_wedge(bm, 22.25, drum_cornice_prof, r_apothem=R_ap, mat_idx=M_TRIM)

    objs["Cupula_Tambor_Geo"] = finalize_mesh(
        bm, "Cupula_Tambor_Geo", col_cup, parent=root_empty,
        location=(0.0, DOME_Y, 0.0),
        materials=mat_list,
        array_count=8, array_empty=arr_empty, array_merge=True,
        bevel_width=0.016, subsurf_levels=(1, 2)
    )

    # ==================================================================
    # 8. Cupula_Geo (1/8th Dome Gore + 1 Prominent White Rib + Live ARRAY x8!)
    # ==================================================================
    bm = bmesh.new()
    R_base = 6.68
    R_top = 1.46
    Z_base = 23.15
    H_dome = 7.05   # Dome crown collar at Z = 30.20 m
    shell_t = 0.36  # Real masonry dome thickness

    def dome_rz(t):
        """Slightly raised graceful Renaissance dome meridian profile (t in 0..1)."""
        phi = t * (math.pi * 0.5)
        r = R_top + (R_base - R_top) * (math.cos(phi) ** 0.90)
        z = Z_base + H_dome * (math.sin(phi) ** 0.86)
        return r, z

    # 8a. 1/8th Terracotta Dome Gore Shell (theta in [-22.5 deg .. +22.5 deg], 100% pure quads!)
    n_u = 8    # circumferential quads per gore (64 around full dome!)
    n_v = 12   # meridian quads from drum cornice to lantern collar
    ang_start = -math.pi * 0.5 - math.pi / 8.0
    ang_span = math.pi / 4.0

    outer_grid = []
    inner_grid = []
    for iv in range(n_v + 1):
        t = iv / n_v
        r_m, z_m = dome_rz(t)
        # Normal inward offset estimate for clean solid shell thickness
        r_prev, z_prev = dome_rz(max(0.0, t - 0.02))
        r_next, z_next = dome_rz(min(1.0, t + 0.02))
        dr, dz = r_next - r_prev, z_next - z_prev
        L = max(1e-5, math.hypot(dr, dz))
        # Outward radial/vertical normal: (dz/L, -dr/L)
        nr_in, nz_in = -dz / L, dr / L

        row_o, row_i = [], []
        for iu in range(n_u + 1):
            u = iu / n_u
            ang = ang_start + ang_span * u
            # Subtle convex barrel pillowing (+0.08 m at gore center) matching Andean masonry domes!
            pillow = 0.07 * math.sin(u * math.pi) * math.sin(t * math.pi)
            ro = r_m + pillow
            ri = max(0.35, r_m + nr_in * shell_t)
            zi = z_m + nz_in * shell_t
            row_o.append(bm.verts.new((ro * math.cos(ang), ro * math.sin(ang), z_m)))
            row_i.append(bm.verts.new((ri * math.cos(ang), ri * math.sin(ang), zi)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    for iv in range(n_v):
        for iu in range(n_u):
            # Outer terracotta shell (outward normal)
            _safe_face(bm, (outer_grid[iv][iu], outer_grid[iv][iu+1],
                            outer_grid[iv+1][iu+1], outer_grid[iv+1][iu]), M_TERRA)
            # Inner vault shell (inward normal)
            _safe_face(bm, (inner_grid[iv][iu+1], inner_grid[iv][iu],
                            inner_grid[iv+1][iu], inner_grid[iv+1][iu+1]), M_STUCCO)
    # Close base & top collar rims cleanly
    for iu in range(n_u):
        _safe_face(bm, (inner_grid[0][iu], inner_grid[0][iu+1], outer_grid[0][iu+1], outer_grid[0][iu]), M_TRIM)
        _safe_face(bm, (outer_grid[-1][iu], outer_grid[-1][iu+1], inner_grid[-1][iu+1], inner_grid[-1][iu]), M_TRIM)

    # 8b. Prominent White Structural Rib (Nervadura Blanca) centered along theta = +22.5 deg!
    ang_rib = -math.pi * 0.5 + math.pi / 8.0
    ca, sa = math.cos(ang_rib), math.sin(ang_rib)
    tx_r, ty_r = -sa, ca
    rib_rings = []
    for iv in range(n_v + 1):
        t = iv / n_v
        r_m, z_m = dome_rz(t)
        r_prev, z_prev = dome_rz(max(0.0, t - 0.02))
        r_next, z_next = dome_rz(min(1.0, t + 0.02))
        dr, dz = r_next - r_prev, z_next - z_prev
        L = max(1e-5, math.hypot(dr, dz))
        nr_out, nz_out = dz / L, -dr / L

        # Taper rib cleanly from 0.44m wide at base to 0.26m at lantern collar (matches ref_top.jpg!)
        hw_rib = 0.22 * (1.0 - 0.40 * t)
        hw_top = hw_rib * 0.78
        proj = 0.25 * (1.0 - 0.25 * t)
        embed = -0.08

        # 6-point chamfered white stone rib cross-section (pure quads along sweep!)
        pts_sec = [
            (r_m + nr_out*embed, z_m + nz_out*embed, -hw_rib),
            (r_m + nr_out*(proj*0.65), z_m + nz_out*(proj*0.65), -hw_rib),
            (r_m + nr_out*proj, z_m + nz_out*proj, -hw_top),
            (r_m + nr_out*proj, z_m + nz_out*proj, +hw_top),
            (r_m + nr_out*(proj*0.65), z_m + nz_out*(proj*0.65), +hw_rib),
            (r_m + nr_out*embed, z_m + nz_out*embed, +hw_rib),
        ]
        rib_rings.append([
            bm.verts.new((rr*ca + lat*tx_r, rr*sa + lat*ty_r, zz))
            for (rr, zz, lat) in pts_sec
        ])
    for iv in range(n_v):
        r0, r1 = rib_rings[iv], rib_rings[iv + 1]
        for s in range(len(r0) - 1):
            _safe_face(bm, (r0[s], r0[s+1], r1[s+1], r1[s]), M_TRIM)

    # 8c. Prominent White Base & Crown Circular Stone Rings (1/8th circular arc, seamless in Array!)
    def add_arc_ring(r_in, r_out, z0, z1, n_arc=8, mat=M_TRIM):
        # 4 corners of rectangular ring section swept along 45 deg arc
        rings_a = []
        for iu in range(n_arc + 1):
            ang = ang_start + ang_span * iu / n_arc
            c, s = math.cos(ang), math.sin(ang)
            rings_a.append([
                bm.verts.new((r_in*c,  r_in*s,  z0)),
                bm.verts.new((r_out*c, r_out*s, z0)),
                bm.verts.new((r_out*c, r_out*s, z1)),
                bm.verts.new((r_in*c,  r_in*s,  z1)),
            ])
        for iu in range(n_arc):
            a0v, a1v = rings_a[iu], rings_a[iu + 1]
            for s in range(4):
                ns = (s + 1) % 4
                _safe_face(bm, (a0v[s], a1v[s], a1v[ns], a0v[ns]), mat)

    # Lower white base ring (super prominent in ref_top.jpg!)
    add_arc_ring(R_base - 0.10, R_base + 0.34, Z_base - 0.05, Z_base + 0.44, n_arc=8, mat=M_TRIM)
    # Upper white oculus collar ring surrounding the lantern base (super prominent in ref_top.jpg!)
    add_arc_ring(R_top - 0.14, R_top + 0.28, Z_base + H_dome - 0.20, Z_base + H_dome + 0.22, n_arc=8, mat=M_TRIM)

    objs["Cupula_Geo"] = finalize_mesh(
        bm, "Cupula_Geo", col_cup, parent=root_empty,
        location=(0.0, DOME_Y, 0.0),
        materials=mat_list,
        array_count=8, array_empty=arr_empty, array_merge=True,
        bevel_width=0.015, subsurf_levels=(1, 2), uv_scale=0.32
    )

    # ==================================================================
    # 9. Cupula_Linterna_Geo (Lantern / Cupulin with 8 Arched Windows + Mini Cap Dome!)
    # ==================================================================
    bm = bmesh.new()
    lz0 = 30.25

    # Circular molded lantern base plinth (Z = 30.25 .. 30.65 m)
    add_cylinder_quad(bm, 0.0, DOME_Y, lz0, lz0 + 0.40, 1.56, 1.48, n_seg=24, mat_idx=M_TRIM, cap_top=True, cap_bot=True)

    # 8 Arched Lantern Window Bays + 8 Corner Mini Pilasters (Z = 30.65 .. 32.15 m)
    r_lan = 1.24
    lan_side = 2.0 * r_lan * math.tan(math.pi / 8.0)   # 1.027 m per face
    for k in range(8):
        ang = math.radians(k * 45.0)
        # Rotate each arched bay around (0, DOME_Y)
        rot_z = Matrix.Translation((0.0, DOME_Y, 0.0)) @ Matrix.Rotation(ang, 4, 'Z')
        # Build local arched bay in temporary bmesh and copy transformed, or compute directly!
        bm_tmp = bmesh.new()
        add_arched_wall_panel(
            bm_tmp, center=(0.0, -r_lan, lz0 + 0.40), width=lan_side, height=1.52, depth=0.34,
            arch_w=0.56, sill_z=0.14, spring_z=0.98,
            facing='-Y', n_arch=8,
            mat_wall=M_STUCCO, mat_trim=M_TRIM,
            open_through=True, half_neg_u=False,
            add_archivolt=True, archivolt_w=0.06, archivolt_proj=0.04,
            add_keystone=False, add_imposts=False,
        )
        add_mullioned_window(
            bm_tmp, center=(0.0, -r_lan, lz0 + 0.54), width=0.54, rect_h=0.82, arch_r=0.27,
            depth=0.30, facing='-Y', cols=2, rows=2,
            mat_frame=M_IRON, mat_glass=M_GLASS, mat_trim=M_TRIM, add_stone_frame=False
        )
        # Mini corner pilaster at +22.5 deg
        a_p = -math.pi*0.5 + math.pi/8.0
        rc_l = r_lan / math.cos(math.pi/8.0)
        cp, sp = math.cos(a_p), math.sin(a_p)
        txl, tyl = -sp, cp
        pb = [( (rc_l-0.15)*cp - 0.10*txl, (rc_l-0.15)*sp - 0.10*tyl, lz0 + 0.40),
              ( (rc_l+0.10)*cp - 0.10*txl, (rc_l+0.10)*sp - 0.10*tyl, lz0 + 0.40),
              ( (rc_l+0.10)*cp + 0.10*txl, (rc_l+0.10)*sp + 0.10*tyl, lz0 + 0.40),
              ( (rc_l-0.15)*cp + 0.10*txl, (rc_l-0.15)*sp + 0.10*tyl, lz0 + 0.40)]
        pt = [(p[0], p[1], lz0 + 1.92) for p in pb]
        add_quad_frustum(bm_tmp, pb, pt, mat_idx=M_TRIM, cap_bot=True, cap_top=True)

        # Transform verts into main lantern bmesh
        vmap = {}
        for v in bm_tmp.verts:
            vmap[v] = bm.verts.new(rot_z @ v.co)
        for f in bm_tmp.faces:
            _safe_face(bm, [vmap[v] for v in f.verts], f.material_index)
        bm_tmp.free()

    # Projecting Lantern Cornice Ring (Z = 32.15 .. 32.52 m)
    add_cylinder_quad(bm, 0.0, DOME_Y, 32.12, 32.30, 1.38, 1.56, n_seg=24, mat_idx=M_TRIM, cap_bot=True)
    add_cylinder_quad(bm, 0.0, DOME_Y, 32.30, 32.52, 1.56, 1.52, n_seg=24, mat_idx=M_TRIM, cap_top=True)

    # Mini Terracotta Cap Dome (Cupulin, clean circular-pole quad topology!)
    add_quad_dome(bm, 0.0, DOME_Y, 32.50, radius=1.24, height=1.12,
                  n_lon=24, n_lat=8, mat_idx=M_TERRA, cap_top=True,
                  rib_count=8, mat_rib=M_TRIM)

    # Molded Finial Orb & Pedestal atop Cupulin (Z = 33.58 .. 34.25 m)
    add_cylinder_quad(bm, 0.0, DOME_Y, 33.56, 33.84, 0.34, 0.24, n_seg=16, mat_idx=M_TRIM, cap_top=True)
    add_quad_dome(bm, 0.0, DOME_Y, 33.82, radius=0.22, height=0.20, n_lon=16, n_lat=4, mat_idx=M_TRIM, cap_top=True)
    add_cylinder_quad(bm, 0.0, DOME_Y, 34.00, 34.25, 0.14, 0.12, n_seg=16, mat_idx=M_TRIM, cap_top=True)

    objs["Cupula_Linterna_Geo"] = finalize_mesh(
        bm, "Cupula_Linterna_Geo", col_cup, parent=root_empty,
        materials=mat_list, mirror_x=False, bevel_width=0.01, subsurf_levels=(1, 2)
    )

    return objs
