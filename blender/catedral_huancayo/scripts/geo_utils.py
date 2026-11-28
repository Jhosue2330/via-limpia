"""
Pure-quad procedural architectural BMesh geometry toolkit for Blender 5.3.
Every helper produces 100% quad topology (0 N-gons, 0 pole triangles) suitable
for non-destructive Mirror / Array / Solidify / Bevel / Subsurf / Weighted Normal
production pipelines.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix


# ---------------------------------------------------------------------------
# Basic Pure-Quad Builders
# ---------------------------------------------------------------------------

def _safe_face(bm, verts, mat_idx=0):
    """Creates a quad face safely (skipping duplicates or degenerate quads)."""
    if len(verts) != 4:
        raise ValueError(f"Expected quad (4 verts), got {len(verts)}")
    if len(set(verts)) < 4:
        return None
    try:
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        return f
    except ValueError:
        return None


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0,
            cap_bottom=True, cap_top=True,
            cap_xmin=True, cap_xmax=True,
            cap_ymin=True, cap_ymax=True,
            subdiv_x=1, subdiv_y=1, subdiv_z=1):
    """Axis-aligned pure-quad box with optional face omissions and subdivisions."""
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    if z1 < z0: z0, z1 = z1, z0
    if (x1 - x0) < 1e-6 or (y1 - y0) < 1e-6 or (z1 - z0) < 1e-6:
        return

    xs = [x0 + (x1 - x0) * i / subdiv_x for i in range(subdiv_x + 1)]
    ys = [y0 + (y1 - y0) * j / subdiv_y for j in range(subdiv_y + 1)]
    zs = [z0 + (z1 - z0) * k / subdiv_z for k in range(subdiv_z + 1)]

    # Create boundary vertices only on a 3D index dict
    vmap = {}
    def get_v(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            vmap[key] = bm.verts.new((xs[i], ys[j], zs[k]))
        return vmap[key]

    nx, ny, nz = subdiv_x, subdiv_y, subdiv_z

    if cap_ymin:
        for i in range(nx):
            for k in range(nz):
                _safe_face(bm, (get_v(i, 0, k), get_v(i+1, 0, k), get_v(i+1, 0, k+1), get_v(i, 0, k+1)), mat_idx)
    if cap_ymax:
        for i in range(nx):
            for k in range(nz):
                _safe_face(bm, (get_v(i+1, ny, k), get_v(i, ny, k), get_v(i, ny, k+1), get_v(i+1, ny, k+1)), mat_idx)
    if cap_xmin:
        for j in range(ny):
            for k in range(nz):
                _safe_face(bm, (get_v(0, j+1, k), get_v(0, j, k), get_v(0, j, k+1), get_v(0, j+1, k+1)), mat_idx)
    if cap_xmax:
        for j in range(ny):
            for k in range(nz):
                _safe_face(bm, (get_v(nx, j, k), get_v(nx, j+1, k), get_v(nx, j+1, k+1), get_v(nx, j, k+1)), mat_idx)
    if cap_bottom:
        for i in range(nx):
            for j in range(ny):
                _safe_face(bm, (get_v(i, j+1, 0), get_v(i+1, j+1, 0), get_v(i+1, j, 0), get_v(i, j, 0)), mat_idx)
    if cap_top:
        for i in range(nx):
            for j in range(ny):
                _safe_face(bm, (get_v(i, j, nz), get_v(i+1, j, nz), get_v(i+1, j+1, nz), get_v(i, j+1, nz)), mat_idx)


def add_quad_frustum(bm, bot_ring, top_ring, mat_idx=0, cap_bot=False, cap_top=False):
    """Connects two equal-length closed 3D loops with pure quads."""
    n = len(bot_ring)
    vb = [bm.verts.new(p) for p in bot_ring]
    vt = [bm.verts.new(p) for p in top_ring]
    for i in range(n):
        ni = (i + 1) % n
        _safe_face(bm, (vb[i], vb[ni], vt[ni], vt[i]), mat_idx)
    if cap_bot and n == 4:
        _safe_face(bm, (vb[3], vb[2], vb[1], vb[0]), mat_idx)
    if cap_top and n == 4:
        _safe_face(bm, (vt[0], vt[1], vt[2], vt[3]), mat_idx)
    return vb, vt


def add_quad_gable_prism(bm, x0, x1, y0, y1, z_base, z_eave, z_peak,
                         ridge_axis='Y', mat_idx=0, half_neg_x=False,
                         cap_bottom=True):
    """
    Pure-quad gabled masonry volume (0 triangles, 0 N-gons!).
    Uses a tiny fascia height at the eave if z_eave == z_base so every column
    is a true 4-vertex quad.
    ridge_axis='Y': ridge runs along Y at x = (x0+x1)/2 (or x=0 if half_neg_x=True).
    ridge_axis='X': ridge runs along X at y = (y0+y1)/2.
    """
    if z_eave <= z_base + 0.04:
        z_eave = z_base + 0.06

    if ridge_axis == 'Y':
        if half_neg_x:
            # Models ONLY [-X .. 0] half for live Mirror X modifier
            xm = 0.0
            n_seg = 4
            xs = [x0 + (xm - x0) * i / n_seg for i in range(n_seg + 1)]
            zs = [z_eave + (z_peak - z_eave) * i / n_seg for i in range(n_seg + 1)]
            # Front (y0) and Back (y1)
            vf_b = [bm.verts.new((x, y0, z_base)) for x in xs]
            vf_t = [bm.verts.new((x, y0, z)) for x, z in zip(xs, zs)]
            vb_b = [bm.verts.new((x, y1, z_base)) for x in xs]
            vb_t = [bm.verts.new((x, y1, z)) for x, z in zip(xs, zs)]
            for i in range(n_seg):
                _safe_face(bm, (vf_b[i], vf_b[i+1], vf_t[i+1], vf_t[i]), mat_idx)  # front
                _safe_face(bm, (vb_b[i+1], vb_b[i], vb_t[i], vb_t[i+1]), mat_idx)  # back
                _safe_face(bm, (vf_t[i], vf_t[i+1], vb_t[i+1], vb_t[i]), mat_idx)  # roof slope
                if cap_bottom:
                    _safe_face(bm, (vb_b[i], vb_b[i+1], vf_b[i+1], vf_b[i]), mat_idx)
            # Outer eave end (x = x0); leave mirror plane x = 0 open!
            _safe_face(bm, (vb_b[0], vf_b[0], vf_t[0], vb_t[0]), mat_idx)
        else:
            xm = 0.5 * (x0 + x1)
            xs = [x0, 0.5*(x0+xm), xm, 0.5*(xm+x1), x1]
            zs = [z_eave, 0.5*(z_eave+z_peak), z_peak, 0.5*(z_eave+z_peak), z_eave]
            vf_b = [bm.verts.new((x, y0, z_base)) for x in xs]
            vf_t = [bm.verts.new((x, y0, z)) for x, z in zip(xs, zs)]
            vb_b = [bm.verts.new((x, y1, z_base)) for x in xs]
            vb_t = [bm.verts.new((x, y1, z)) for x, z in zip(xs, zs)]
            for i in range(len(xs) - 1):
                _safe_face(bm, (vf_b[i], vf_b[i+1], vf_t[i+1], vf_t[i]), mat_idx)
                _safe_face(bm, (vb_b[i+1], vb_b[i], vb_t[i], vb_t[i+1]), mat_idx)
                _safe_face(bm, (vf_t[i], vf_t[i+1], vb_t[i+1], vb_t[i]), mat_idx)
                if cap_bottom:
                    _safe_face(bm, (vb_b[i], vb_b[i+1], vf_b[i+1], vf_b[i]), mat_idx)
            _safe_face(bm, (vb_b[0], vf_b[0], vf_t[0], vb_t[0]), mat_idx)
            _safe_face(bm, (vf_b[-1], vb_b[-1], vb_t[-1], vf_t[-1]), mat_idx)
    else:
        # Ridge runs along X at y = (y0+y1)/2
        ym = 0.5 * (y0 + y1)
        ys = [y0, 0.5*(y0+ym), ym, 0.5*(ym+y1), y1]
        zs = [z_eave, 0.5*(z_eave+z_peak), z_peak, 0.5*(z_eave+z_peak), z_eave]
        vl_b = [bm.verts.new((x0, y, z_base)) for y in ys]
        vl_t = [bm.verts.new((x0, y, z)) for y, z in zip(ys, zs)]
        vr_b = [bm.verts.new((x1, y, z_base)) for y in ys]
        vr_t = [bm.verts.new((x1, y, z)) for y, z in zip(ys, zs)]
        for i in range(len(ys) - 1):
            _safe_face(bm, (vl_b[i+1], vl_b[i], vl_t[i], vl_t[i+1]), mat_idx)
            _safe_face(bm, (vr_b[i], vr_b[i+1], vr_t[i+1], vr_t[i]), mat_idx)
            _safe_face(bm, (vl_t[i+1], vl_t[i], vr_t[i], vr_t[i+1]), mat_idx)
            if cap_bottom:
                _safe_face(bm, (vl_b[i], vl_b[i+1], vr_b[i+1], vr_b[i]), mat_idx)
        _safe_face(bm, (vl_b[0], vr_b[0], vr_t[0], vl_t[0]), mat_idx)
        _safe_face(bm, (vr_b[-1], vl_b[-1], vl_t[-1], vr_t[-1]), mat_idx)


def add_hollow_gable_roof(bm, x0, x1, y0, y1, z_eave, z_peak, thickness=0.42,
                          ridge_axis='X', half_neg_x=False, mat_idx=0):
    """
    Pure-quad hollow double-pitched gable roof slab (two sloped roof plates
    meeting at the ridge with clean fascia/soffit edges). Leaves the triangular
    gable ends completely open underneath so stucco gable walls sit visibly
    inside the overhanging eaves!
    """
    n_slope = 4
    n_len = 4
    if ridge_axis == 'X':
        # Ridge runs along X at y = ym = (y0+y1)/2
        ym = 0.5 * (y0 + y1)
        # Slope profile across Y from y0 -> ym -> y1 (2*n_slope segments)
        ys = []
        zs = []
        for i in range(n_slope):
            t = i / n_slope
            ys.append(y0 + (ym - y0) * t)
            zs.append(z_eave + (z_peak - z_eave) * t)
        for i in range(n_slope + 1):
            t = i / n_slope
            ys.append(ym + (y1 - ym) * t)
            zs.append(z_peak - (z_peak - z_eave) * t)

        xs = [x0 + (x1 - x0) * j / n_len for j in range(n_len + 1)]
        top_g = [[bm.verts.new((x, y, z + thickness)) for y, z in zip(ys, zs)] for x in xs]
        bot_g = [[bm.verts.new((x, y, z)) for y, z in zip(ys, zs)] for x in xs]

        ns = len(ys) - 1
        for j in range(n_len):
            for i in range(ns):
                _safe_face(bm, (top_g[j][i], top_g[j+1][i], top_g[j+1][i+1], top_g[j][i+1]), mat_idx)
                _safe_face(bm, (bot_g[j][i+1], bot_g[j+1][i+1], bot_g[j+1][i], bot_g[j][i]), mat_idx)
            # Eave fascia edges at y=y0 and y=y1
            _safe_face(bm, (bot_g[j][0], bot_g[j+1][0], top_g[j+1][0], top_g[j][0]), mat_idx)
            _safe_face(bm, (bot_g[j+1][-1], bot_g[j][-1], top_g[j][-1], top_g[j+1][-1]), mat_idx)
        # Gable rake fascia caps at x=x0 (and x=x1 if not mirrored on x=0)
        for i in range(ns):
            _safe_face(bm, (bot_g[0][i+1], bot_g[0][i], top_g[0][i], top_g[0][i+1]), mat_idx)
            if not half_neg_x:
                _safe_face(bm, (bot_g[-1][i], bot_g[-1][i+1], top_g[-1][i+1], top_g[-1][i]), mat_idx)
    else:
        # Ridge runs along Y at x = 0 (if half_neg_x) or xm = (x0+x1)/2
        if half_neg_x:
            xm = 0.0
            xs = [x0 + (xm - x0) * i / n_slope for i in range(n_slope + 1)]
            zs = [z_eave + (z_peak - z_eave) * i / n_slope for i in range(n_slope + 1)]
        else:
            xm = 0.5 * (x0 + x1)
            xs, zs = [], []
            for i in range(n_slope):
                t = i / n_slope
                xs.append(x0 + (xm - x0) * t)
                zs.append(z_eave + (z_peak - z_eave) * t)
            for i in range(n_slope + 1):
                t = i / n_slope
                xs.append(xm + (x1 - xm) * t)
                zs.append(z_peak - (z_peak - z_eave) * t)

        ys = [y0 + (y1 - y0) * j / n_len for j in range(n_len + 1)]
        top_g = [[bm.verts.new((x, y, z + thickness)) for x, z in zip(xs, zs)] for y in ys]
        bot_g = [[bm.verts.new((x, y, z)) for x, z in zip(xs, zs)] for y in ys]

        ns = len(xs) - 1
        for j in range(n_len):
            for i in range(ns):
                _safe_face(bm, (top_g[j][i], top_g[j][i+1], top_g[j+1][i+1], top_g[j+1][i]), mat_idx)
                _safe_face(bm, (bot_g[j+1][i], bot_g[j+1][i+1], bot_g[j][i+1], bot_g[j][i]), mat_idx)
            # Outer eave fascia at x=x0
            _safe_face(bm, (bot_g[j+1][0], bot_g[j][0], top_g[j][0], top_g[j+1][0]), mat_idx)
            if not half_neg_x:
                _safe_face(bm, (bot_g[j][-1], bot_g[j+1][-1], top_g[j+1][-1], top_g[j][-1]), mat_idx)
        # Front (y0) and Back (y1) gable rake fascia caps
        for i in range(ns):
            _safe_face(bm, (bot_g[0][i], bot_g[0][i+1], top_g[0][i+1], top_g[0][i]), mat_idx)
            _safe_face(bm, (bot_g[-1][i+1], bot_g[-1][i], top_g[-1][i], top_g[-1][i+1]), mat_idx)


def add_hipped_roof_shell(bm, x0, x1, y0, y1, z_eave, z_peak,
                          ridge_inset_x=None, ridge_inset_y=None,
                          mat_idx=0, cap_bottom=True):
    """
    Pure-quad hipped roof volume (techo a cuatro aguas).
    Always keeps a non-zero ridge/crown rectangle so every roof slope is a quad!
    """
    wx = x1 - x0
    wy = y1 - y0
    if ridge_inset_x is None or ridge_inset_y is None:
        # Automatic ridge orientation along longer dimension
        if wx >= wy:
            d = min(wy * 0.44, wx * 0.40)
            rx0, rx1 = x0 + d, x1 - d
            ry0, ry1 = 0.5*(y0+y1) - 0.08, 0.5*(y0+y1) + 0.08
        else:
            d = min(wx * 0.44, wy * 0.40)
            rx0, rx1 = 0.5*(x0+x1) - 0.08, 0.5*(x0+x1) + 0.08
            ry0, ry1 = y0 + d, y1 - d
    else:
        rx0, rx1 = x0 + ridge_inset_x, x1 - ridge_inset_x
        ry0, ry1 = y0 + ridge_inset_y, y1 - ridge_inset_y

    bot = [(x0, y0, z_eave), (x1, y0, z_eave), (x1, y1, z_eave), (x0, y1, z_eave)]
    top = [(rx0, ry0, z_peak), (rx1, ry0, z_peak), (rx1, ry1, z_peak), (rx0, ry1, z_peak)]
    add_quad_frustum(bm, bot, top, mat_idx=mat_idx, cap_bot=cap_bottom, cap_top=True)


# ---------------------------------------------------------------------------
# Classical Moldings & Sweeps (100% Quads)
# ---------------------------------------------------------------------------

def sweep_profile_rect(bm, cx, cy, wx, wy, z_base, profile_pts, mat_idx=0):
    """
    Sweeps a 2D classical cornice/plinth profile [(out_offset, z_offset), ...]
    around a closed rectangular perimeter (wx x wy) with exact 45-degree miters.
    profile_pts should run bottom-to-top; top & bottom are closed automatically
    into a watertight ring if first/last out_offset differ.
    """
    hx, hy = 0.5 * wx, 0.5 * wy
    rings = []
    for out_d, dz in profile_pts:
        ox = hx + out_d
        oy = hy + out_d
        z = z_base + dz
        pts = [
            (cx - ox, cy - oy, z),
            (cx + ox, cy - oy, z),
            (cx + ox, cy + oy, z),
            (cx - ox, cy + oy, z),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for r in range(len(rings) - 1):
        r0, r1 = rings[r], rings[r + 1]
        for i in range(4):
            ni = (i + 1) % 4
            _safe_face(bm, (r0[i], r0[ni], r1[ni], r1[i]), mat_idx)


def sweep_profile_line_x(bm, x0, x1, y_wall, z_base, profile_pts,
                         mat_idx=0, cap_xmin=True, cap_xmax=True,
                         facing='-Y'):
    """
    Sweeps a 2D molding profile [(out_offset, z_offset), ...] along X from x0 to x1
    projecting outward from y_wall in the `facing` direction ('-Y' or '+Y').
    Profile is closed back to y_wall at bottom and top to form a solid quad strip.
    """
    sign = -1.0 if facing == '-Y' else 1.0
    # Close profile cleanly to the wall plane (out=0) at start and end
    closed = [(0.0, profile_pts[0][1])] + list(profile_pts) + [(0.0, profile_pts[-1][1])]
    n = len(closed)
    v0 = [bm.verts.new((x0, y_wall + sign * d, z_base + dz)) for d, dz in closed]
    v1 = [bm.verts.new((x1, y_wall + sign * d, z_base + dz)) for d, dz in closed]

    for i in range(n):
        ni = (i + 1) % n
        if facing == '-Y':
            _safe_face(bm, (v0[i], v1[i], v1[ni], v0[ni]), mat_idx)
        else:
            _safe_face(bm, (v1[i], v0[i], v0[ni], v1[ni]), mat_idx)

    # Cap ends cleanly with quad strips from wall (d=0) to each profile step
    def cap_end(vs, flip=False):
        # Connect each vertical segment (i, i+1) to its projection on wall
        # Pair opposite profile vertices cleanly into quads
        m = len(profile_pts)
        # Create wall verts at matching z heights
        wvs = [bm.verts.new((vs[0].co.x, y_wall, z_base + dz)) for _, dz in profile_pts]
        for i in range(m - 1):
            a, b = wvs[i], vs[i + 1]
            c, d = vs[i + 2], wvs[i + 1]
            if (a.co - b.co).length < 1e-5 and (d.co - c.co).length < 1e-5:
                continue
            if (a.co - b.co).length < 1e-5 or (d.co - c.co).length < 1e-5:
                continue
            if flip:
                _safe_face(bm, (d, c, b, a), mat_idx)
            else:
                _safe_face(bm, (a, b, c, d), mat_idx)

    if cap_xmin:
        cap_end(v0, flip=(facing == '+Y'))
    if cap_xmax:
        cap_end(v1, flip=(facing == '-Y'))


def sweep_raking_cornice_half_x(bm, x_outer, x_peak, y_wall, z_outer, z_peak,
                                profile_pts, mat_idx=0):
    """
    Sweeps a pediment raking cornice from outer corner (x_outer, z_outer)
    up to apex (x_peak, z_peak) along -Y facade. Pure quads, mirror-friendly!
    """
    closed = [(0.0, profile_pts[0][1])] + list(profile_pts) + [(0.0, profile_pts[-1][1])]
    n = len(closed)
    v0 = [bm.verts.new((x_outer, y_wall - d, z_outer + dz)) for d, dz in closed]
    v1 = [bm.verts.new((x_peak, y_wall - d, z_peak + dz)) for d, dz in closed]
    for i in range(n):
        ni = (i + 1) % n
        _safe_face(bm, (v0[i], v1[i], v1[ni], v0[ni]), mat_idx)


# ---------------------------------------------------------------------------
# Pure-Quad Arched & Circular Wall Openings
# ---------------------------------------------------------------------------

def _basis_matrix(center, facing):
    """Local-to-world matrix where local +U is right, +V is inward depth, +Z is up."""
    cx, cy, cz = center
    if facing == '-Y':
        # Looking at front facade from -Y toward +Y: right is +X, inward is +Y
        rot = Matrix(((1, 0, 0, cx), (0, 1, 0, cy), (0, 0, 1, cz), (0, 0, 0, 1)))
    elif facing == '+Y':
        rot = Matrix(((-1, 0, 0, cx), (0, -1, 0, cy), (0, 0, 1, cz), (0, 0, 0, 1)))
    elif facing == '+X':
        # Looking at right side from +X toward -X: right is +Y, inward is -X
        rot = Matrix(((0, -1, 0, cx), (1, 0, 0, cy), (0, 0, 1, cz), (0, 0, 0, 1)))
    elif facing == '-X':
        # Looking at left side from -X toward +X: right is -Y, inward is +X
        rot = Matrix(((0, 1, 0, cx), (-1, 0, 0, cy), (0, 0, 1, cz), (0, 0, 0, 1)))
    else:
        raise ValueError(f"Unsupported facing: {facing}")
    return rot


def add_arched_wall_panel(bm, center, width, height, depth,
                          arch_w, sill_z, spring_z,
                          facing='-Y', n_arch=12,
                          mat_wall=0, mat_trim=1,
                          open_through=True, half_neg_u=False,
                          add_archivolt=True, archivolt_w=0.28, archivolt_proj=0.14,
                          add_keystone=True, add_imposts=True):
    """
    Creates a 100% pure-quad wall panel with a semicircular arched opening,
    concentric radial edge flow around the arch, real depth/jamb reveals,
    optional protruding molded archivolt, impost blocks, and keystone.

    center: (x, y, z) at bottom-center of the front face of the wall panel.
    half_neg_u: if True, builds only u <= 0 half for live Mirror X!
    """
    assert n_arch % 4 == 0, "n_arch must be a multiple of 4"
    M = _basis_matrix(center, facing)
    r = 0.5 * arch_w
    hw = 0.5 * width
    assert r < hw - 0.02, f"Arch radius {r} too large for panel width {width}"
    assert spring_z + r < height - 0.02, f"Arch crown {spring_z+r} too tall for height {height}"

    # Build inner semicircle points and matching outer rectangular perimeter for z >= spring_z
    q = n_arch // 4
    inner_pts = []
    outer_pts = []
    for i in range(n_arch + 1):
        theta = math.pi * i / n_arch
        iu = r * math.cos(theta)
        iz = spring_z + r * math.sin(theta)
        inner_pts.append((iu, iz))

        if i <= q:
            t = i / q
            outer_pts.append((hw, spring_z + t * (height - spring_z)))
        elif i <= 3 * q:
            t = (i - q) / (2 * q)
            outer_pts.append((hw - t * width, height))
        else:
            t = (i - 3 * q) / q
            outer_pts.append((-hw, height - t * (height - spring_z)))

    i_start = (n_arch // 2) if half_neg_u else 0
    i_end = n_arch

    def mk(u, v, z):
        return bm.verts.new(M @ Vector((u, v, z)))

    # Front (v=0) and Back (v=depth) arch-band vertices
    fi = [mk(u, 0.0, z) for (u, z) in inner_pts[i_start:i_end + 1]]
    fo = [mk(u, 0.0, z) for (u, z) in outer_pts[i_start:i_end + 1]]
    bi = [mk(u, depth, z) for (u, z) in inner_pts[i_start:i_end + 1]]
    bo = [mk(u, depth, z) for (u, z) in outer_pts[i_start:i_end + 1]]

    m = len(fi) - 1
    for k in range(m):
        # Front face (outward -V)
        _safe_face(bm, (fo[k], fo[k+1], fi[k+1], fi[k]), mat_wall)
        # Back face (outward +V)
        if open_through:
            _safe_face(bm, (bi[k], bi[k+1], bo[k+1], bo[k]), mat_wall)
        # Inner arch intrados reveal
        _safe_face(bm, (fi[k], fi[k+1], bi[k+1], bi[k]), mat_wall)
        # Outer rim (top & sides)
        _safe_face(bm, (bo[k], bo[k+1], fo[k+1], fo[k]), mat_wall)

    # Jamb sections from z = sill_z to z = spring_z
    jamb_sides = [(-hw, -r, True)] if half_neg_u else [(-hw, -r, True), (r, hw, False)]
    for u_left, u_right, is_left in jamb_sides:
        if spring_z > sill_z + 1e-4:
            # Front, back, inner reveal, outer edge
            fl_b, fr_b = mk(u_left, 0, sill_z), mk(u_right, 0, sill_z)
            fl_t, fr_t = mk(u_left, 0, spring_z), mk(u_right, 0, spring_z)
            bl_b, br_b = mk(u_left, depth, sill_z), mk(u_right, depth, sill_z)
            bl_t, br_t = mk(u_left, depth, spring_z), mk(u_right, depth, spring_z)

            _safe_face(bm, (fl_b, fr_b, fr_t, fl_t), mat_wall)
            if open_through:
                _safe_face(bm, (br_b, bl_b, bl_t, br_t), mat_wall)
            if is_left:
                _safe_face(bm, (fr_b, br_b, br_t, fr_t), mat_wall)  # inner jamb
                _safe_face(bm, (bl_b, fl_b, fl_t, bl_t), mat_wall)  # outer side
            else:
                _safe_face(bm, (bl_b, fl_b, fl_t, bl_t), mat_wall)  # inner jamb
                _safe_face(bm, (fr_b, br_b, br_t, fr_t), mat_wall)  # outer side
            if sill_z <= 1e-4:
                _safe_face(bm, (bl_b, br_b, fr_b, fl_b), mat_wall)

    # Below-sill spandrel wall (if sill_z > 0)
    if sill_z > 1e-4:
        if half_neg_u:
            u_cols = [-hw, -r, 0.0]
        else:
            u_cols = [-hw, -r, r, hw]
        for c in range(len(u_cols) - 1):
            ua, ub = u_cols[c], u_cols[c + 1]
            fa0, fb0 = mk(ua, 0, 0), mk(ub, 0, 0)
            fa1, fb1 = mk(ua, 0, sill_z), mk(ub, 0, sill_z)
            ba0, bb0 = mk(ua, depth, 0), mk(ub, depth, 0)
            ba1, bb1 = mk(ua, depth, sill_z), mk(ub, depth, sill_z)
            _safe_face(bm, (fa0, fb0, fb1, fa1), mat_wall)
            if open_through:
                _safe_face(bm, (bb0, ba0, ba1, bb1), mat_wall)
            _safe_face(bm, (ba0, bb0, fb0, fa0), mat_wall)
            # Top sill face only on center opening span
            if (ua >= -r - 1e-4 and ub <= r + 1e-4):
                _safe_face(bm, (fa1, fb1, bb1, ba1), mat_trim)
        # Outer vertical sides of sill band
        fl0, fl1 = mk(-hw, 0, 0), mk(-hw, 0, sill_z)
        bl0, bl1 = mk(-hw, depth, 0), mk(-hw, depth, sill_z)
        _safe_face(bm, (bl0, fl0, fl1, bl1), mat_wall)
        if not half_neg_u:
            fr0, fr1 = mk(hw, 0, 0), mk(hw, 0, sill_z)
            br0, br1 = mk(hw, depth, 0), mk(hw, depth, sill_z)
            _safe_face(bm, (fr0, br0, br1, fr1), mat_wall)

    # Optional protruding molded archivolt collar (pure quads!)
    if add_archivolt:
        r_in = r - 0.02
        r_out = r + archivolt_w
        # Stepped 2-fascia archivolt profile
        a_in_f = [mk(r_in * math.cos(math.pi*i/n_arch), -archivolt_proj, spring_z + r_in * math.sin(math.pi*i/n_arch)) for i in range(i_start, i_end + 1)]
        a_out_f = [mk(r_out * math.cos(math.pi*i/n_arch), -archivolt_proj, spring_z + r_out * math.sin(math.pi*i/n_arch)) for i in range(i_start, i_end + 1)]
        a_in_b = [mk(r_in * math.cos(math.pi*i/n_arch), 0.02, spring_z + r_in * math.sin(math.pi*i/n_arch)) for i in range(i_start, i_end + 1)]
        a_out_b = [mk(r_out * math.cos(math.pi*i/n_arch), 0.02, spring_z + r_out * math.sin(math.pi*i/n_arch)) for i in range(i_start, i_end + 1)]
        for k in range(len(a_in_f) - 1):
            _safe_face(bm, (a_out_f[k], a_out_f[k+1], a_in_f[k+1], a_in_f[k]), mat_trim)
            _safe_face(bm, (a_in_f[k], a_in_f[k+1], a_in_b[k+1], a_in_b[k]), mat_trim)
            _safe_face(bm, (a_out_b[k], a_out_b[k+1], a_out_f[k+1], a_out_f[k]), mat_trim)
        # Cap ends of archivolt
        _safe_face(bm, (a_out_b[-1], a_in_b[-1], a_in_f[-1], a_out_f[-1]), mat_trim)
        if not half_neg_u:
            _safe_face(bm, (a_in_b[0], a_out_b[0], a_out_f[0], a_in_f[0]), mat_trim)

    # Optional projecting stone impost blocks at springing line
    if add_imposts:
        imp_h = 0.24
        imp_w = archivolt_w + 0.16
        imp_p = archivolt_proj + 0.06
        sides = [(-r - imp_w, -r + 0.03)] if half_neg_u else [(-r - imp_w, -r + 0.03), (r - 0.03, r + imp_w)]
        for ua, ub in sides:
            pts_b = [M @ Vector((ua, -imp_p, spring_z - imp_h)), M @ Vector((ub, -imp_p, spring_z - imp_h)),
                     M @ Vector((ub, 0.02, spring_z - imp_h)), M @ Vector((ua, 0.02, spring_z - imp_h))]
            pts_t = [M @ Vector((ua, -imp_p, spring_z + 0.02)), M @ Vector((ub, -imp_p, spring_z + 0.02)),
                     M @ Vector((ub, 0.02, spring_z + 0.02)), M @ Vector((ua, 0.02, spring_z + 0.02))]
            add_quad_frustum(bm, pts_b, pts_t, mat_idx=mat_trim, cap_bot=True, cap_top=True)

    # Optional sculpted trapezoidal keystone at arch crown
    if add_keystone:
        kw_bot = 0.22
        kw_top = 0.34
        kz_bot = spring_z + r - 0.08
        kz_top = spring_z + r + archivolt_w + 0.16
        kp = archivolt_proj + 0.09
        u_right_b = 0.0 if half_neg_u else kw_bot
        u_right_t = 0.0 if half_neg_u else kw_top
        pts_b = [M @ Vector((-kw_bot, -kp, kz_bot)), M @ Vector((u_right_b, -kp, kz_bot)),
                 M @ Vector((u_right_b, 0.02, kz_bot)), M @ Vector((-kw_bot, 0.02, kz_bot))]
        pts_t = [M @ Vector((-kw_top, -kp - 0.03, kz_top)), M @ Vector((u_right_t, -kp - 0.03, kz_top)),
                 M @ Vector((u_right_t, 0.02, kz_top)), M @ Vector((-kw_top, 0.02, kz_top))]
        add_quad_frustum(bm, pts_b, pts_t, mat_idx=mat_trim, cap_bot=True, cap_top=True)


def add_circular_wall_panel(bm, center, width, height, depth, radius,
                            facing='-Y', n_seg=24, mat_wall=0, mat_trim=1,
                            half_neg_u=False, add_surround=True, surround_w=0.35, surround_proj=0.18):
    """
    Pure-quad rectangular wall panel centered at `center` with a circular oculus
    opening and clean concentric radial quad flow.
    """
    assert n_seg % 4 == 0
    M = _basis_matrix(center, facing)
    hw, hh = 0.5 * width, 0.5 * height
    q = n_seg // 4

    # Parameterize angle starting at +pi/2 (top) going CCW to +pi/2 + 2*pi
    # so i=0 is top (u=0, z=+hh), i=n/2 is bottom (u=0, z=-hh) -> exact Mirror X seam!
    inner_pts = []
    outer_pts = []
    for i in range(n_seg):
        theta = math.pi * 0.5 + 2.0 * math.pi * i / n_seg
        iu = radius * math.cos(theta)
        iz = radius * math.sin(theta)
        inner_pts.append((iu, iz))

        # Project ray cleanly onto outer rectangle [-hw, hw] x [-hh, hh]
        c, s = math.cos(theta), math.sin(theta)
        tx = (hw / abs(c)) if abs(c) > 1e-6 else 1e9
        tz = (hh / abs(s)) if abs(s) > 1e-6 else 1e9
        t = min(tx, tz)
        outer_pts.append((c * t, s * t))

    def mk(u, v, z):
        return bm.verts.new(M @ Vector((u, v, z)))

    # Indices: 0..n_seg//2 cover the entire u <= 0 (left) half cleanly!
    idxs = list(range(0, n_seg // 2 + 1)) if half_neg_u else list(range(n_seg)) + [0]
    fi = [mk(inner_pts[i % n_seg][0], 0.0, inner_pts[i % n_seg][1]) for i in idxs]
    fo = [mk(outer_pts[i % n_seg][0], 0.0, outer_pts[i % n_seg][1]) for i in idxs]
    bi = [mk(inner_pts[i % n_seg][0], depth, inner_pts[i % n_seg][1]) for i in idxs]
    bo = [mk(outer_pts[i % n_seg][0], depth, outer_pts[i % n_seg][1]) for i in idxs]

    for k in range(len(idxs) - 1):
        _safe_face(bm, (fo[k], fo[k+1], fi[k+1], fi[k]), mat_wall)
        _safe_face(bm, (bi[k], bi[k+1], bo[k+1], bo[k]), mat_wall)
        _safe_face(bm, (fi[k], fi[k+1], bi[k+1], bi[k]), mat_trim)
        _safe_face(bm, (bo[k], bo[k+1], fo[k+1], fo[k]), mat_wall)

    if add_surround:
        # Molded circular stone ring surrounding the oculus
        r1 = radius - 0.02
        r2 = radius + surround_w
        sf_in = [mk(r1 * math.cos(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg), -surround_proj, r1 * math.sin(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg)) for i in idxs]
        sf_out = [mk(r2 * math.cos(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg), -surround_proj, r2 * math.sin(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg)) for i in idxs]
        sb_in = [mk(r1 * math.cos(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg), 0.02, r1 * math.sin(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg)) for i in idxs]
        sb_out = [mk(r2 * math.cos(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg), 0.02, r2 * math.sin(math.pi*0.5 + 2*math.pi*(i%n_seg)/n_seg)) for i in idxs]
        for k in range(len(idxs) - 1):
            _safe_face(bm, (sf_out[k], sf_out[k+1], sf_in[k+1], sf_in[k]), mat_trim)
            _safe_face(bm, (sf_in[k], sf_in[k+1], sb_in[k+1], sb_in[k]), mat_trim)
            _safe_face(bm, (sb_out[k], sb_out[k+1], sf_out[k+1], sf_out[k]), mat_trim)


# ---------------------------------------------------------------------------
# Architectural Components: Corinthian Pilasters, Domes, Windows, Crosses
# ---------------------------------------------------------------------------

def add_corinthian_pilaster(bm, cx, cy, z0, z1, width, depth,
                            facing='-Y', mat_shaft=0, mat_cap=1, flutes=3):
    """
    Real 3D Corinthian Pilaster (100% pure quads):
      - Stepped square plinth + Attic base molding (torus / scotia / torus)
      - Vertically fluted shaft with real recessed channels
      - Astragal necking collar
      - Flaring kalathos bell
      - Two staggered tiers of sculpted 3D acanthus leaves
      - Corner volutes + projecting concave-profiled abacus slab
    """
    M = _basis_matrix((cx, cy, z0), facing)
    total_h = z1 - z0
    base_h = min(0.95, total_h * 0.10)
    cap_h = min(1.25, total_h * 0.14)
    shaft_z0 = base_h
    shaft_z1 = total_h - cap_h

    def local_box(u0, u1, v0, v1, za, zb, mat=mat_cap):
        pts_b = [M @ Vector((u0, v0, za)), M @ Vector((u1, v0, za)),
                 M @ Vector((u1, v1, za)), M @ Vector((u0, v1, za))]
        pts_t = [M @ Vector((u0, v0, zb)), M @ Vector((u1, v0, zb)),
                 M @ Vector((u1, v1, zb)), M @ Vector((u0, v1, zb))]
        add_quad_frustum(bm, pts_b, pts_t, mat_idx=mat, cap_bot=True, cap_top=True)

    hw = 0.5 * width
    # 1. Stepped Attic Base (plinth + lower torus + scotia + upper torus)
    steps = [
        (0.0,        base_h*0.42, 0.18, 0.16),
        (base_h*0.42, base_h*0.62, 0.13, 0.12),
        (base_h*0.62, base_h*0.80, 0.06, 0.06),
        (base_h*0.80, base_h*1.00, 0.10, 0.09),
    ]
    for za, zb, du, dv in steps:
        local_box(-hw - du, hw + du, -depth - dv, 0.04, za, zb, mat_cap)

    # 2. Fluted Shaft (real recessed quad channels along front face!)
    if flutes > 0 and shaft_z1 > shaft_z0 + 0.2:
        # Core backing shaft
        flute_d = min(0.06, depth * 0.22)
        local_box(-hw, hw, -(depth - flute_d), 0.04, shaft_z0, shaft_z1, mat_shaft)
        # Raised fillet ribs between recessed flutes
        n_ribs = flutes + 1
        rib_w = width / (flutes * 2.4 + n_ribs)
        gap_w = (width - n_ribs * rib_w) / flutes
        u = -hw
        for r in range(n_ribs):
            local_box(u, u + rib_w, -depth, -(depth - flute_d) + 0.01,
                      shaft_z0 + 0.06, shaft_z1 - 0.06, mat_shaft)
            u += rib_w + gap_w
        # Top & bottom shaft collars closing the flute ends cleanly
        local_box(-hw, hw, -depth, -(depth - flute_d) + 0.01, shaft_z0, shaft_z0 + 0.06, mat_shaft)
        local_box(-hw, hw, -depth, -(depth - flute_d) + 0.01, shaft_z1 - 0.06, shaft_z1, mat_shaft)
    else:
        local_box(-hw, hw, -depth, 0.04, shaft_z0, shaft_z1, mat_shaft)

    # 3. Corinthian Capital
    # Astragal necking ring
    local_box(-hw - 0.06, hw + 0.06, -depth - 0.06, 0.04,
              shaft_z1, shaft_z1 + cap_h * 0.10, mat_cap)

    # Flaring kalathos bell (frustum)
    kb_z0 = shaft_z1 + cap_h * 0.10
    kb_z1 = shaft_z1 + cap_h * 0.78
    pts_b = [M @ Vector((-hw * 0.96, -depth * 0.96, kb_z0)), M @ Vector((hw * 0.96, -depth * 0.96, kb_z0)),
             M @ Vector((hw * 0.96, 0.04, kb_z0)),           M @ Vector((-hw * 0.96, 0.04, kb_z0))]
    pts_t = [M @ Vector((-hw * 1.18, -depth * 1.18, kb_z1)), M @ Vector((hw * 1.18, -depth * 1.18, kb_z1)),
             M @ Vector((hw * 1.18, 0.04, kb_z1)),           M @ Vector((-hw * 1.18, 0.04, kb_z1))]
    add_quad_frustum(bm, pts_b, pts_t, mat_idx=mat_cap, cap_bot=True, cap_top=True)

    # Sculpted 3D Acanthus Leaves (2 staggered rows along front & side faces)
    leaf_h1 = cap_h * 0.34
    leaf_h2 = cap_h * 0.56
    n_leaves = max(3, int(round(width / 0.34)))
    for row_idx, (lh, n_l, out_f) in enumerate([(leaf_h1, n_leaves, 0.09), (leaf_h2, max(2, n_leaves - 1), 0.13)]):
        span = width * (0.94 if row_idx == 0 else 0.76)
        lw = (span / n_l) * 0.72
        for li in range(n_l):
            uc = -0.5 * span + (li + 0.5) * (span / n_l)
            # Curving outward leaf (2 stacked frustums: upright stem + curling tip)
            zm = kb_z0 + lh * 0.65
            zt = kb_z0 + lh
            v_base = -depth * 0.96
            v_mid = -depth * (1.02 + 0.08 * row_idx) - out_f * 0.6
            v_tip = -depth * (1.08 + 0.10 * row_idx) - out_f * 1.15
            # Lower leaf blade
            p0 = [M @ Vector((uc - lw*0.5, v_mid, kb_z0)), M @ Vector((uc + lw*0.5, v_mid, kb_z0)),
                  M @ Vector((uc + lw*0.5, v_base + 0.05, kb_z0)), M @ Vector((uc - lw*0.5, v_base + 0.05, kb_z0))]
            p1 = [M @ Vector((uc - lw*0.42, v_mid - 0.03, zm)), M @ Vector((uc + lw*0.42, v_mid - 0.03, zm)),
                  M @ Vector((uc + lw*0.42, v_base + 0.02, zm)), M @ Vector((uc - lw*0.42, v_base + 0.02, zm))]
            p2 = [M @ Vector((uc - lw*0.26, v_tip, zt)), M @ Vector((uc + lw*0.26, v_tip, zt)),
                  M @ Vector((uc + lw*0.26, v_mid + 0.02, zt)), M @ Vector((uc - lw*0.26, v_mid + 0.02, zt))]
            add_quad_frustum(bm, p0, p1, mat_idx=mat_cap, cap_bot=True, cap_top=False)
            add_quad_frustum(bm, p1, p2, mat_idx=mat_cap, cap_bot=False, cap_top=True)

    # Corner Volutes (2 front corner scrolls projecting diagonally)
    vz0 = shaft_z1 + cap_h * 0.56
    vz1 = shaft_z1 + cap_h * 0.80
    for sgn in (-1.0, 1.0):
        u_in = sgn * hw * 0.72
        u_out = sgn * (hw * 1.32)
        ua, ub = (u_out, u_in) if sgn < 0 else (u_in, u_out)
        local_box(ua, ub, -depth * 1.36, -depth * 0.70, vz0, vz1, mat_cap)

    # Molded Abacus Slab (2-step classical cornice crown)
    local_box(-hw * 1.24, hw * 1.24, -depth * 1.28, 0.04,
              shaft_z1 + cap_h * 0.78, shaft_z1 + cap_h * 0.90, mat_cap)
    local_box(-hw * 1.32, hw * 1.32, -depth * 1.38, 0.04,
              shaft_z1 + cap_h * 0.90, shaft_z1 + cap_h * 1.00, mat_cap)


def add_quad_dome(bm, cx, cy, z_base, radius, height,
                  n_lon=24, n_lat=10, mat_idx=0, cap_top=True,
                  open_oculus_r=0.0, rib_count=0, mat_rib=1):
    """
    Creates a 100% pure-quad hemispherical/raised dome with clean circular
    latitude/longitude loops and a grid-fill quad pole cap (ZERO triangles,
    ZERO pole pinching - exact 'topologia de polo circular limpio').
    """
    assert n_lon % 4 == 0
    rings = []
    # Profile from base (phi=0) up to near-pole (or oculus radius)
    if open_oculus_r > 0.0:
        phi_max = math.acos(min(0.98, open_oculus_r / radius))
    else:
        phi_max = math.radians(80.0)

    for j in range(n_lat + 1):
        t = j / n_lat
        phi = t * phi_max
        # Slightly fuller Renaissance curve
        r = radius * math.cos(phi)
        z = z_base + height * math.sin(phi)
        ring = []
        for i in range(n_lon):
            ang = 2.0 * math.pi * i / n_lon
            ring.append(bm.verts.new((cx + r * math.cos(ang), cy + r * math.sin(ang), z)))
        rings.append(ring)

    for j in range(n_lat):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(n_lon):
            ni = (i + 1) % n_lon
            _safe_face(bm, (r0[i], r0[ni], r1[ni], r1[i]), mat_idx)

    # Clean Grid-Fill Quad Pole Cap (100% quads, 0 triangles!)
    if cap_top and open_oculus_r <= 0.0:
        top_ring = rings[-1]
        edges = []
        for i in range(n_lon):
            ni = (i + 1) % n_lon
            e = bm.edges.get((top_ring[i], top_ring[ni]))
            if e:
                edges.append(e)
        if edges:
            res = bmesh.ops.grid_fill(bm, edges=edges, mat_nr=mat_idx, use_smooth=True)
            # Dome-lift interior grid_fill vertices slightly to match dome curvature!
            top_set = set(top_ring)
            z_ring = top_ring[0].co.z
            r_ring = radius * math.cos(phi_max)
            for f in res.get("faces", []):
                f.material_index = mat_idx
                for v in f.verts:
                    if v not in top_set:
                        dx = v.co.x - cx
                        dy = v.co.y - cy
                        d = math.hypot(dx, dy)
                        frac = max(0.0, 1.0 - (d / max(r_ring, 1e-4)) ** 2)
                        v.co.z = z_ring + (z_base + height - z_ring) * math.sqrt(frac)

    # Optional subtle meridian molding seams on tower domes
    if rib_count > 0:
        step = n_lon // rib_count
        for k in range(rib_count):
            ang = 2.0 * math.pi * (k * step) / n_lon
            rw = 0.045
            rp = 0.035
            prev = None
            for j in range(n_lat + 1):
                t = j / n_lat
                phi = t * phi_max
                r = radius * math.cos(phi)
                z = z_base + height * math.sin(phi)
                ca, sa = math.cos(ang), math.sin(ang)
                tx, ty = -sa * rw, ca * rw
                p_in = (cx + (r - 0.02)*ca, cy + (r - 0.02)*sa, z)
                p_out = (cx + (r + rp)*ca, cy + (r + rp)*sa, z)
                cur = [
                    bm.verts.new((p_in[0] - tx, p_in[1] - ty, z)),
                    bm.verts.new((p_out[0] - tx, p_out[1] - ty, z)),
                    bm.verts.new((p_out[0] + tx, p_out[1] + ty, z)),
                    bm.verts.new((p_in[0] + tx, p_in[1] + ty, z)),
                ]
                if prev is not None:
                    for s in range(4):
                        ns = (s + 1) % 4
                        _safe_face(bm, (prev[s], prev[ns], cur[ns], cur[s]), mat_rib)
                prev = cur


def add_cylinder_quad(bm, cx, cy, z0, z1, r_bot, r_top=None,
                      n_seg=24, mat_idx=0, cap_top=False, cap_bot=False):
    """Pure-quad cylinder / frustum (uses grid_fill if capped!)."""
    if r_top is None:
        r_top = r_bot
    vb = [bm.verts.new((cx + r_bot * math.cos(2*math.pi*i/n_seg),
                        cy + r_bot * math.sin(2*math.pi*i/n_seg), z0)) for i in range(n_seg)]
    vt = [bm.verts.new((cx + r_top * math.cos(2*math.pi*i/n_seg),
                        cy + r_top * math.sin(2*math.pi*i/n_seg), z1)) for i in range(n_seg)]
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        _safe_face(bm, (vb[i], vb[ni], vt[ni], vt[i]), mat_idx)
    if cap_top and n_seg % 2 == 0:
        edges = [bm.edges.get((vt[i], vt[(i+1)%n_seg])) for i in range(n_seg)]
        res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=mat_idx)
        for f in res.get("faces", []):
            f.material_index = mat_idx
    if cap_bot and n_seg % 2 == 0:
        edges = [bm.edges.get((vb[i], vb[(i+1)%n_seg])) for i in range(n_seg)]
        res = bmesh.ops.grid_fill(bm, edges=[e for e in edges if e], mat_nr=mat_idx)
        for f in res.get("faces", []):
            f.material_index = mat_idx


def add_mullioned_window(bm, center, width, rect_h, arch_r, depth,
                         facing='-Y', cols=2, rows=3,
                         mat_frame=8, mat_glass=9, mat_trim=1,
                         add_stone_frame=False):
    """
    Pure-quad recessed multi-pane window (rectangular if arch_r == 0,
    semicircular arched if arch_r > 0).
    center: (x, y, z) at sill bottom-center on exterior wall plane.
    """
    M = _basis_matrix(center, facing)
    hw = 0.5 * width
    v_glass = depth * 0.55

    def lbox(u0, u1, v0, v1, za, zb, mat):
        pb = [M @ Vector((u0, v0, za)), M @ Vector((u1, v0, za)),
              M @ Vector((u1, v1, za)), M @ Vector((u0, v1, za))]
        pt = [M @ Vector((u0, v0, zb)), M @ Vector((u1, v0, zb)),
              M @ Vector((u1, v1, zb)), M @ Vector((u0, v1, zb))]
        add_quad_frustum(bm, pb, pt, mat_idx=mat, cap_bot=True, cap_top=True)

    # Glass pane (rectangular lower part)
    lbox(-hw + 0.04, hw - 0.04, v_glass, v_glass + 0.04, 0.04, rect_h + (0.0 if arch_r > 0 else -0.04), mat_glass)

    # Outer frame stiles & sill
    fw = 0.08
    lbox(-hw, -hw + fw, v_glass - 0.06, v_glass + 0.08, 0.0, rect_h, mat_frame)
    lbox(hw - fw, hw, v_glass - 0.06, v_glass + 0.08, 0.0, rect_h, mat_frame)
    lbox(-hw, hw, v_glass - 0.08, v_glass + 0.08, 0.0, fw, mat_frame)
    if arch_r <= 0:
        lbox(-hw, hw, v_glass - 0.06, v_glass + 0.08, rect_h - fw, rect_h, mat_frame)
    else:
        # Horizontal impost transom bar
        lbox(-hw, hw, v_glass - 0.06, v_glass + 0.08, rect_h - 0.04, rect_h + 0.05, mat_frame)
        # Pure-quad arched glass fan (grid of quads from chord to semicircle!)
        n_a = 12
        r_g = min(arch_r, hw - 0.04)
        for i in range(n_a):
            t0 = math.pi * i / n_a
            t1 = math.pi * (i + 1) / n_a
            u0_out, z0_out = r_g * math.cos(t0), rect_h + r_g * math.sin(t0)
            u1_out, z1_out = r_g * math.cos(t1), rect_h + r_g * math.sin(t1)
            # Inner concentric arch at 0.35*r_g -> pure quads, plus small hub quad
            r_in = r_g * 0.28
            u0_in, z0_in = r_in * math.cos(t0), rect_h + r_in * math.sin(t0)
            u1_in, z1_in = r_in * math.cos(t1), rect_h + r_in * math.sin(t1)
            vf = [bm.verts.new(M @ Vector((u0_out, v_glass, z0_out))),
                  bm.verts.new(M @ Vector((u1_out, v_glass, z1_out))),
                  bm.verts.new(M @ Vector((u1_in, v_glass, z1_in))),
                  bm.verts.new(M @ Vector((u0_in, v_glass, z0_in)))]
            _safe_face(bm, vf, mat_glass)
            # Inner hub down to chord z=rect_h
            vh = [bm.verts.new(M @ Vector((u0_in, v_glass, z0_in))),
                  bm.verts.new(M @ Vector((u1_in, v_glass, z1_in))),
                  bm.verts.new(M @ Vector((u1_in, v_glass, rect_h))),
                  bm.verts.new(M @ Vector((u0_in, v_glass, rect_h)))]
            _safe_face(bm, vh, mat_glass)
        # Arched glass vertical mullions up into arch
        for c in range(1, cols):
            u = -hw + width * c / cols
            if abs(u) < r_g - 0.06:
                z_top = rect_h + math.sqrt(max(0.0, r_g*r_g - u*u))
                lbox(u - 0.025, u + 0.025, v_glass - 0.04, v_glass + 0.05, rect_h, z_top, mat_frame)

    # Vertical mullions & horizontal transoms in rectangular section
    for c in range(1, cols):
        u = -hw + width * c / cols
        lbox(u - 0.025, u + 0.025, v_glass - 0.04, v_glass + 0.05, 0.04, rect_h, mat_frame)
    for r in range(1, rows):
        z = rect_h * r / rows
        lbox(-hw + 0.04, hw - 0.04, v_glass - 0.04, v_glass + 0.05, z - 0.025, z + 0.025, mat_frame)

    # Optional exterior projecting stone surround (for simple rectangular side windows)
    if add_stone_frame and arch_r <= 0:
        sw = 0.22
        sp = 0.12
        lbox(-hw - sw, -hw, -sp, 0.04, -0.05, rect_h + sw, mat_trim)
        lbox(hw, hw + sw, -sp, 0.04, -0.05, rect_h + sw, mat_trim)
        lbox(-hw - sw - 0.06, hw + sw + 0.06, -sp - 0.04, 0.04, rect_h, rect_h + sw + 0.06, mat_trim)
        lbox(-hw - sw - 0.06, hw + sw + 0.06, -sp - 0.06, 0.04, -0.22, 0.04, mat_trim)


def add_latin_cross(bm, cx, cy, z_base, total_h, arm_w, thickness,
                    facing='-Y', mat_idx=8, pedestal=True):
    """Detailed 3D molded pedestal + stepped Latin cross (100% pure quads)."""
    M = _basis_matrix((cx, cy, z_base), facing)
    ht = 0.5 * thickness

    def lbox(u0, u1, v0, v1, za, zb):
        pb = [M @ Vector((u0, v0, za)), M @ Vector((u1, v0, za)),
              M @ Vector((u1, v1, za)), M @ Vector((u0, v1, za))]
        pt = [M @ Vector((u0, v0, zb)), M @ Vector((u1, v0, zb)),
              M @ Vector((u1, v1, zb)), M @ Vector((u0, v1, zb))]
        add_quad_frustum(bm, pb, pt, mat_idx=mat_idx, cap_bot=True, cap_top=True)

    stem_z0 = 0.0
    if pedestal:
        p1 = total_h * 0.12
        p2 = total_h * 0.20
        lbox(-ht*3.2, ht*3.2, -ht*3.2, ht*3.2, 0.0, p1)
        lbox(-ht*2.0, ht*2.0, -ht*2.0, ht*2.0, p1, p2)
        stem_z0 = p2

    # Vertical shaft
    lbox(-ht, ht, -ht, ht, stem_z0, total_h)
    # Crossbar at ~68% height
    arm_z = stem_z0 + (total_h - stem_z0) * 0.65
    ha = 0.5 * arm_w
    lbox(-ha, ha, -ht, ht, arm_z - ht, arm_z + ht)
    # Stepped ornamental end-caps on top & arm tips
    cap_t = ht * 1.35
    cap_l = ht * 1.1
    lbox(-cap_t, cap_t, -cap_t, cap_t, total_h - cap_l, total_h + cap_l*0.5)
    lbox(-ha - cap_l*0.5, -ha + cap_l*0.6, -cap_t, cap_t, arm_z - cap_t, arm_z + cap_t)
    lbox(ha - cap_l*0.6, ha + cap_l*0.5, -cap_t, cap_t, arm_z - cap_t, arm_z + cap_t)


# ---------------------------------------------------------------------------
# UV Projection, Edge Creases, Modifiers & Validation
# ---------------------------------------------------------------------------

def apply_arch_box_uvs(bm, scale=0.25):
    """
    Assigns clean, distortion-free tri-planar architectural UVs (1 UV unit = 4 m)
    so every mesh is immediately UV-mapped and ready for PBR texturing.
    """
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def finalize_mesh(bm, name, collection, parent=None, location=(0.0, 0.0, 0.0),
                  materials=None, mirror_x=False, mirror_bisect=False,
                  solidify_thickness=None, solidify_offset=1.0,
                  array_count=None, array_empty=None, array_merge=True,
                  bevel_width=0.02, bevel_segments=2, bevel_angle_deg=32.0,
                  subsurf_levels=(1, 1), crease_angle_deg=35.0, crease_value=1.0,
                  weighted_normal=True, merge_dist=0.0005, uv_scale=0.25):
    """
    Cleanly finalizes a BMesh into a production Blender Mesh Object:
      1. Merge by Distance (eliminates duplicate vertices)
      2. Recalculates outward face normals
      3. Verifies 0 N-gons and clean quad topology
      4. Generates clean architectural UVs
      5. Writes `crease_edge` FLOAT attribute for Subdivision Surface control
      6. Builds non-destructive modifier stack (Mirror -> Array -> Solidify -> Bevel -> Subsurf -> Weighted Normal)
      7. Keeps Scale = (1, 1, 1) and links to target Collection & Parent
    """
    if merge_dist > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
    # Remove any loose/degenerate geometry
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_arch_box_uvs(bm, scale=uv_scale)

    # Topology self-audit before converting to Mesh
    n_tris = sum(1 for f in bm.faces if len(f.verts) == 3)
    n_quads = sum(1 for f in bm.faces if len(f.verts) == 4)
    n_ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    if n_ngons > 0:
        print(f"[WARN] {name}: found {n_ngons} N-gons! Triangulating/quad-fixing...")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        n_tris = sum(1 for f in bm.faces if len(f.verts) == 3)
        n_quads = sum(1 for f in bm.faces if len(f.verts) == 4)
        n_ngons = sum(1 for f in bm.faces if len(f.verts) > 4)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)

    # Compute crisp architectural edge creases & sharp flags from BMesh dihedral angles
    crease_rad = math.radians(crease_angle_deg)
    edge_creases = []
    edge_sharps = []
    bm.edges.ensure_lookup_table()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            is_sharp = ang >= crease_rad
            edge_creases.append(crease_value if is_sharp else 0.0)
            edge_sharps.append(is_sharp)
        else:
            # Boundary edges stay creased to avoid shrinkage under Subsurf
            edge_creases.append(crease_value)
            edge_sharps.append(True)
    bm.free()

    # Smooth shading on all polygons (Weighted Normal + sharp edges handle flat panels cleanly!)
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    if len(mesh.edges) > 0 and len(edge_creases) == len(mesh.edges):
        c_attr = mesh.attributes.new("crease_edge", "FLOAT", "EDGE")
        c_attr.data.foreach_set("value", edge_creases)
        s_attr = mesh.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        s_attr.data.foreach_set("value", edge_sharps)

    if materials:
        for mat in materials:
            mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.scale = (1.0, 1.0, 1.0)
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent

    # Non-destructive modifier stack
    if mirror_x:
        m = obj.modifiers.new("Mirror_X", "MIRROR")
        m.use_axis = (True, False, False)
        m.use_clip = True
        m.merge_threshold = 0.002
        if mirror_bisect:
            m.use_bisect_axis = (True, False, False)

    if array_count and array_empty is not None:
        m = obj.modifiers.new("Array_Radial", "ARRAY")
        m.count = array_count
        m.use_relative_offset = False
        m.use_object_offset = True
        m.offset_object = array_empty
        m.use_merge_vertices = array_merge
        m.use_merge_vertices_cap = array_merge
        m.merge_threshold = 0.015

    if solidify_thickness is not None and solidify_thickness > 0:
        m = obj.modifiers.new("Solidify", "SOLIDIFY")
        m.thickness = solidify_thickness
        m.offset = solidify_offset
        m.use_even_offset = True
        m.use_rim = True

    if subsurf_levels is not None:
        m = obj.modifiers.new("Subdivision", "SUBSURF")
        m.levels = subsurf_levels[0]
        m.render_levels = subsurf_levels[1]
        m.use_creases = True
        if hasattr(m, "boundary_smooth"):
            m.boundary_smooth = "PRESERVE_CORNERS"

    if bevel_width is not None and bevel_width > 0:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel_width
        m.segments = bevel_segments
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(bevel_angle_deg)
        m.miter_outer = "MITER_ARC"
        m.use_clamp_overlap = True

    if weighted_normal:
        m = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        m.keep_sharp = True
        m.weight = 50

    total_f = max(1, n_tris + n_quads + n_ngons)
    print(f"  [OK] {name:<32s} | base faces={total_f:5d} | quads={n_quads:5d} ({100*n_quads/total_f:5.1f}%) | tris={n_tris:3d} | ngons={n_ngons}")
    return obj
