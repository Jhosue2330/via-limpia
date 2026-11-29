"""Herramientas geométricas puramente en quads (BMesh) para versión de juego (Blender 5.3)."""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

from config import COLLECTIONS, BLEND_PATH, PROGRESO_MD


# ---------------------------------------------------------------------------
# Escena y colecciones
# ---------------------------------------------------------------------------

def setup_scene_metric():
    """Configura escena métrica, escala 1.0 y limpieza inicial."""
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def clear_scene_completely():
    """Limpia todos los objetos, mallas y colecciones de la escena."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_scene_metric()


def ensure_collections():
    """Crea todas las colecciones exactas del proyecto si no existen."""
    scene = bpy.context.scene
    root = scene.collection
    col_map = {}
    for name in COLLECTIONS:
        col = bpy.data.collections.get(name)
        if col is None:
            col = bpy.data.collections.new(name)
            root.children.link(col)
        elif col.name not in root.children:
            root.children.link(col)
        col_map[name] = col
    return col_map


def get_collection(name: str):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_collection(obj, col_name: str):
    """Mueve un objeto exclusivamente a la colección indicada."""
    col = get_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def clear_collection_objects(col_name: str):
    """Elimina los objetos actuales de una colección (útil al reconstruir una fase)."""
    col = bpy.data.collections.get(col_name)
    if not col:
        return
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def save_blend(path: str = BLEND_PATH):
    """Guarda el archivo .blend maestro."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print(f"[SAVE] Guardado: {path}")


def update_progreso(phase_num: int):
    """Marca la fase `phase_num` como completada [x] en PROGRESO.md."""
    if not os.path.exists(PROGRESO_MD):
        return
    with open(PROGRESO_MD, "r", encoding="utf-8") as f:
        lines = f.readlines()
    target = f"**Fase {phase_num}**:"
    out = []
    for line in lines:
        if target in line and "- [ ]" in line:
            line = line.replace("- [ ]", "- [x]", 1)
        out.append(line)
    with open(PROGRESO_MD, "w", encoding="utf-8") as f:
        f.writelines(out)


# ---------------------------------------------------------------------------
# Primitivas BMesh 100 % QUADS (0 n-gones, 0 triángulos degenerados)
# ---------------------------------------------------------------------------

def _safe_face(bm, verts, mat_idx=0, smooth=False):
    if len(verts) < 3:
        return None
    # Verificar vértices únicos
    if len(set(verts)) != len(verts):
        return None
    try:
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.smooth = smooth
        return f
    except ValueError:
        return None


def cap_even_ring_quads(bm, ring, mat_idx=0, flip=False, smooth=False):
    """Cierra cualquier anillo cerrado de longitud par >= 4 usando solo quads (tira paralela)."""
    n = len(ring)
    if n < 4 or (n % 2 != 0):
        raise ValueError(f"cap_even_ring_quads requiere anillo par >= 4, recibido {n}")
    verts = list(reversed(ring)) if flip else list(ring)
    faces = []
    for i in range(0, n // 2 - 1):
        q = [verts[i], verts[i + 1], verts[n - 2 - i], verts[n - 1 - i]]
        f = _safe_face(bm, q, mat_idx=mat_idx, smooth=smooth)
        if f:
            faces.append(f)
    return faces


def add_quad(bm, p0, p1, p2, p3, mat_idx=0, smooth=False):
    vs = [bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
    return _safe_face(bm, vs, mat_idx=mat_idx, smooth=smooth)


def add_box(bm, center, size, mat_idx=0, rot_euler=None, smooth=False,
            skip_bottom=False, skip_top=False):
    """Caja 100 % quads centrada en `center` con dimensiones (sx, sy, sz)."""
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local = [
        Vector((-sx, -sy, -sz)), Vector((sx, -sy, -sz)),
        Vector((sx,  sy, -sz)), Vector((-sx,  sy, -sz)),
        Vector((-sx, -sy,  sz)), Vector((sx, -sy,  sz)),
        Vector((sx,  sy,  sz)), Vector((-sx,  sy,  sz)),
    ]
    mat = Euler(rot_euler, 'XYZ').to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    c = Vector(center)
    v = [bm.verts.new(c + (mat @ p)) for p in local]
    quads = [
        (0, 1, 5, 4),  # -Y front
        (1, 2, 6, 5),  # +X right
        (2, 3, 7, 6),  # +Y back
        (3, 0, 4, 7),  # -X left
    ]
    if not skip_bottom:
        quads.append((0, 3, 2, 1))
    if not skip_top:
        quads.append((4, 5, 6, 7))
    faces = []
    for q in quads:
        f = _safe_face(bm, [v[i] for i in q], mat_idx=mat_idx, smooth=smooth)
        if f:
            faces.append(f)
    return faces


def add_box_z0(bm, cx, cy, z0, sx, sy, sz, mat_idx=0, rot_z=0.0, smooth=False,
               skip_bottom=False, skip_top=False):
    """Caja apoyada en z = z0 (base en z0, techo en z0 + sz)."""
    rot = (0.0, 0.0, rot_z) if abs(rot_z) > 1e-6 else None
    return add_box(bm, (cx, cy, z0 + sz * 0.5), (sx, sy, sz),
                   mat_idx=mat_idx, rot_euler=rot, smooth=smooth,
                   skip_bottom=skip_bottom, skip_top=skip_top)


def add_frustum(bm, center_base, r_bot, r_top, height, segs=12, mat_idx=0,
                rot_euler=None, cap_bot=True, cap_top=True, smooth=True,
                phase_rad=0.0, scale_xy=(1.0, 1.0)):
    """Cilindro o tronco de cono 100 % quads. `segs` se fuerza a par >= 4."""
    segs = max(4, segs + (segs % 2))
    r_bot = max(1e-4, r_bot)
    r_top = max(1e-4, r_top)
    mat = Euler(rot_euler, 'XYZ').to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    base = Vector(center_base)
    sx, sy = scale_xy

    ring_b, ring_t = [], []
    for i in range(segs):
        a = phase_rad + 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        pb = base + (mat @ Vector((r_bot * ca * sx, r_bot * sa * sy, 0.0)))
        pt = base + (mat @ Vector((r_top * ca * sx, r_top * sa * sy, height)))
        ring_b.append(bm.verts.new(pb))
        ring_t.append(bm.verts.new(pt))

    faces = []
    for i in range(segs):
        ni = (i + 1) % segs
        f = _safe_face(bm, [ring_b[i], ring_b[ni], ring_t[ni], ring_t[i]],
                       mat_idx=mat_idx, smooth=smooth)
        if f:
            faces.append(f)
    if cap_bot:
        faces.extend(cap_even_ring_quads(bm, ring_b, mat_idx=mat_idx, flip=True, smooth=False))
    if cap_top:
        faces.extend(cap_even_ring_quads(bm, ring_t, mat_idx=mat_idx, flip=False, smooth=False))
    return faces


def add_lathe(bm, center_base, profile_rz, segs=16, mat_idx=0,
              cap_bot=True, cap_top=True, smooth=True, phase_rad=0.0):
    """Sólido de revolución 100 % quads desde lista de tuplas (r, z)."""
    segs = max(4, segs + (segs % 2))
    base = Vector(center_base)
    rings = []
    for r, z in profile_rz:
        r_safe = max(0.002, r)
        ring = []
        for i in range(segs):
            a = phase_rad + 2.0 * math.pi * i / segs
            p = base + Vector((r_safe * math.cos(a), r_safe * math.sin(a), z))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            f = _safe_face(bm, [r0[i], r0[ni], r1[ni], r1[i]],
                           mat_idx=mat_idx, smooth=smooth)
            if f:
                faces.append(f)
    if cap_bot and rings:
        faces.extend(cap_even_ring_quads(bm, rings[0], mat_idx=mat_idx, flip=True, smooth=False))
    if cap_top and rings:
        faces.extend(cap_even_ring_quads(bm, rings[-1], mat_idx=mat_idx, flip=False, smooth=False))
    return faces


def add_annulus_solid(bm, center_base, r_in, r_out, height, segs=32, mat_idx=0,
                      a_start=0.0, a_end=2.0 * math.pi, smooth=False,
                      cap_ends=True, skip_bottom=False):
    """Anillo sólido o arco de anillo 100 % quads. Ángulos desde +Y horario si usas polar, aquí estándar +X CCW."""
    full = abs((a_end - a_start) - 2.0 * math.pi) < 1e-4
    n_pts = segs if full else segs + 1
    base = Vector(center_base)

    in_b, out_b, in_t, out_t = [], [], [], []
    for i in range(n_pts):
        t = i / segs
        a = a_start + (a_end - a_start) * t
        ca, sa = math.cos(a), math.sin(a)
        in_b.append(bm.verts.new(base + Vector((r_in * ca, r_in * sa, 0.0))))
        out_b.append(bm.verts.new(base + Vector((r_out * ca, r_out * sa, 0.0))))
        in_t.append(bm.verts.new(base + Vector((r_in * ca, r_in * sa, height))))
        out_t.append(bm.verts.new(base + Vector((r_out * ca, r_out * sa, height))))

    faces = []
    for i in range(segs):
        ni = (i + 1) % n_pts if full else i + 1
        # Top
        faces.append(_safe_face(bm, [in_t[i], out_t[i], out_t[ni], in_t[ni]], mat_idx, smooth))
        # Outer wall
        faces.append(_safe_face(bm, [out_b[i], out_b[ni], out_t[ni], out_t[i]], mat_idx, smooth))
        # Inner wall
        faces.append(_safe_face(bm, [in_b[ni], in_b[i], in_t[i], in_t[ni]], mat_idx, smooth))
        if not skip_bottom:
            faces.append(_safe_face(bm, [in_b[ni], out_b[ni], out_b[i], in_b[i]], mat_idx, smooth))

    if (not full) and cap_ends:
        faces.append(_safe_face(bm, [in_b[0], out_b[0], out_t[0], in_t[0]], mat_idx, False))
        faces.append(_safe_face(bm, [out_b[-1], in_b[-1], in_t[-1], out_t[-1]], mat_idx, False))
    return [f for f in faces if f]


def add_quad_sphere(bm, center, radius, subdivs=2, mat_idx=0, scale=(1.0, 1.0, 1.0),
                    smooth=True, jitter_fn=None):
    """Esfera 100 % quads (cubo subdividido proyectado a esfera).
    subdivs=1 -> 24 quads (48 tris)
    subdivs=2 -> 96 quads (192 tris)
    subdivs=3 -> 384 quads (768 tris)
    """
    n = max(1, 2 ** (subdivs - 1) if subdivs >= 1 else 1)
    # Use grid n x n on each of 6 faces, welded via rounded coord dict
    if subdivs == 1:
        n = 2
    elif subdivs == 2:
        n = 3
    elif subdivs == 3:
        n = 4
    else:
        n = max(2, subdivs)

    c = Vector(center)
    sx, sy, sz = scale
    vert_cache = {}

    def get_v(x, y, z):
        key = (round(x, 4), round(y, 4), round(z, 4))
        v = vert_cache.get(key)
        if v is None:
            vec = Vector((x, y, z)).normalized()
            r = radius
            if jitter_fn is not None:
                r = radius * jitter_fn(vec)
            pos = c + Vector((vec.x * r * sx, vec.y * r * sy, vec.z * r * sz))
            v = bm.verts.new(pos)
            vert_cache[key] = v
        return v

    # 6 caras del cubo con orientación hacia afuera
    face_defs = [
        (lambda u, w: ( u, -1,  w)),  # -Y
        (lambda u, w: ( 1,  u,  w)),  # +X
        (lambda u, w: (-u,  1,  w)),  # +Y
        (lambda u, w: (-1, -u,  w)),  # -X
        (lambda u, w: ( u,  w,  1)),  # +Z
        (lambda u, w: ( u, -w, -1)),  # -Z
    ]
    faces = []
    for fn in face_defs:
        grid = []
        for j in range(n + 1):
            w = -1.0 + 2.0 * j / n
            row = []
            for i in range(n + 1):
                u = -1.0 + 2.0 * i / n
                row.append(get_v(*fn(u, w)))
            grid.append(row)
        for j in range(n):
            for i in range(n):
                f = _safe_face(
                    bm,
                    [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]],
                    mat_idx=mat_idx,
                    smooth=smooth,
                )
                if f:
                    faces.append(f)
    return faces


def add_tube_along_path(bm, points, radii, segs=6, mat_idx=0, cap_start=True,
                        cap_end=True, smooth=True):
    """Tubo 100 % quads a lo largo de una polilínea 3D con radios variables (troncos, ramas, arcos)."""
    segs = max(4, segs + (segs % 2))
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return []
    rings = []
    prev_n = None
    for idx, p in enumerate(pts):
        if idx == 0:
            t = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[idx + 1] - pts[idx - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        if prev_n is None:
            ref = Vector((1, 0, 0)) if abs(t.x) < 0.85 else Vector((0, 1, 0))
            n_vec = t.cross(ref).normalized()
        else:
            # Transporte paralelo para evitar torsión
            n_vec = prev_n - t * prev_n.dot(t)
            if n_vec.length < 1e-5:
                ref = Vector((1, 0, 0)) if abs(t.x) < 0.85 else Vector((0, 1, 0))
                n_vec = t.cross(ref).normalized()
            else:
                n_vec.normalize()
        b_vec = t.cross(n_vec).normalized()
        prev_n = n_vec
        r = max(0.002, radii[idx])
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            offset = (n_vec * math.cos(a) + b_vec * math.sin(a)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = _safe_face(bm, [r0[s], r0[ns], r1[ns], r1[s]], mat_idx=mat_idx, smooth=smooth)
            if f:
                faces.append(f)
    if cap_start:
        faces.extend(cap_even_ring_quads(bm, rings[0], mat_idx=mat_idx, flip=True, smooth=False))
    if cap_end:
        faces.extend(cap_even_ring_quads(bm, rings[-1], mat_idx=mat_idx, flip=False, smooth=False))
    return faces


def add_gable_roof_solid(bm, cx, cy, z_eave, width_x, depth_y, ridge_h,
                         overhang_x=0.35, overhang_y=0.40, thickness=0.16,
                         mat_roof=0, mat_gable=1, ridge_along_x=True):
    """Techo a dos aguas 100 % quads (dos faldones sólidos + tímpanos triangulares divididos en quads)."""
    faces = []
    if ridge_along_x:
        # Cumbrera corre a lo largo de X (paralela a fachada -Y)
        hx = width_x * 0.5 + overhang_x
        hy = depth_y * 0.5 + overhang_y
        # Faldón sur (-Y) y norte (+Y)
        slope_len = math.hypot(hy, ridge_h)
        nx_n, nz_n = 0.0, 1.0
        # Normal perpendicular hacia arriba en cada faldón
        for sign in (-1.0, 1.0):
            # Puntos inferiores del faldón (alero y cumbrera)
            y_eave = cy + sign * hy
            y_ridge = cy
            # Normal externa
            ny = sign * ridge_h / slope_len
            nz = hy / slope_len
            off = Vector((0.0, ny * thickness, nz * thickness))
            p0 = Vector((cx - hx, y_eave, z_eave))
            p1 = Vector((cx + hx, y_eave, z_eave))
            p2 = Vector((cx + hx, y_ridge, z_eave + ridge_h))
            p3 = Vector((cx - hx, y_ridge, z_eave + ridge_h))
            if sign < 0:
                bot = [p0, p1, p2, p3]
            else:
                bot = [p3, p2, p1, p0]
            top = [p + off for p in bot]
            vb = [bm.verts.new(p) for p in bot]
            vt = [bm.verts.new(p) for p in top]
            faces.append(_safe_face(bm, vt, mat_roof))
            faces.append(_safe_face(bm, list(reversed(vb)), mat_roof))
            for i in range(4):
                ni = (i + 1) % 4
                faces.append(_safe_face(bm, [vb[i], vb[ni], vt[ni], vt[i]], mat_roof))

        # Cumbrera (teja cumbrera)
        add_box(bm, (cx, cy, z_eave + ridge_h + thickness * 0.85),
                (width_x + overhang_x * 2.0 + 0.06, 0.24, 0.18), mat_idx=mat_roof)

        # Tímpanos (gables) en los costados -X y +X construidos en 2 quads (trapecio + remate plano de 2cm en cumbrera)
        w_half = width_x * 0.5
        d_half = depth_y * 0.5
        for side in (-1.0, 1.0):
            x = cx + side * w_half
            # Dividimos el triángulo en 2 quads usando punto medio en y=cy, z=z_eave y dos puntos muy juntos en cumbrera
            # O mejor: 2 quads con ligera meseta de 0.04 m en cumbrera (oculta dentro de la cumbrera) -> 100 % quad limpio!
            p_bl = Vector((x, cy - d_half, z_eave))
            p_bm = Vector((x, cy,          z_eave))
            p_br = Vector((x, cy + d_half, z_eave))
            p_tl = Vector((x, cy - 0.04,   z_eave + ridge_h))
            p_tm = Vector((x, cy,          z_eave + ridge_h))
            p_tr = Vector((x, cy + 0.04,   z_eave + ridge_h))
            if side > 0:
                faces.append(add_quad(bm, p_bl, p_bm, p_tm, p_tl, mat_gable))
                faces.append(add_quad(bm, p_bm, p_br, p_tr, p_tm, mat_gable))
            else:
                faces.append(add_quad(bm, p_bm, p_bl, p_tl, p_tm, mat_gable))
                faces.append(add_quad(bm, p_br, p_bm, p_tm, p_tr, mat_gable))
    return [f for f in faces if f]


def add_diamond_leaf_quad(bm, origin, direction, up_vec, length, width,
                          mat_idx=0, bend=0.15):
    """Hoja o pétalo de 2 quads doblados (sin triángulos, 0 n-gones, volumen 3D)."""
    d = Vector(direction).normalized()
    u = Vector(up_vec)
    side = d.cross(u)
    if side.length < 1e-5:
        side = d.cross(Vector((1, 0, 0)))
    side.normalize()
    u = side.cross(d).normalized()

    o = Vector(origin)
    w0 = width * 0.14
    w1 = width * 0.50
    w2 = width * 0.10
    p_b0 = o - side * w0
    p_b1 = o + side * w0
    p_m0 = o + d * (length * 0.48) - side * w1 + u * (length * bend * 0.5)
    p_m1 = o + d * (length * 0.48) + side * w1 + u * (length * bend * 0.5)
    p_t0 = o + d * length - side * w2 - u * (length * bend * 0.4)
    p_t1 = o + d * length + side * w2 - u * (length * bend * 0.4)

    vb0, vb1 = bm.verts.new(p_b0), bm.verts.new(p_b1)
    vm0, vm1 = bm.verts.new(p_m0), bm.verts.new(p_m1)
    vt0, vt1 = bm.verts.new(p_t0), bm.verts.new(p_t1)
    f1 = _safe_face(bm, [vb0, vb1, vm1, vm0], mat_idx=mat_idx, smooth=True)
    f2 = _safe_face(bm, [vm0, vm1, vt1, vt0], mat_idx=mat_idx, smooth=True)
    return [f for f in (f1, f2) if f]


# ---------------------------------------------------------------------------
# Finalización, limpieza, UV sin solapes y chequeo de presupuestos
# ---------------------------------------------------------------------------

def assign_materials(obj, materials):
    obj.data.materials.clear()
    for m in materials:
        obj.data.materials.append(m)


def _generate_clean_uvs_bmesh(bm):
    """Genera una proyección UV cúbica limpia (sin caras degeneradas) en BMesh."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * 0.25, co.y * 0.25
            elif ax >= ay and ax >= az:
                u, v = co.y * 0.25, co.z * 0.25
            else:
                u, v = co.x * 0.25, co.z * 0.25
            loop[uv_layer].uv = (u, v)


def smart_unwrap_object(obj, angle_deg=66.0, margin=0.008):
    """Empaqueta UVs limpias sin solapes en [0, 1] usando Smart UV Project."""
    view_layer = bpy.context.view_layer
    # Asegurar que el objeto es visible y seleccionable temporalmente
    col_hidden = []
    for c in obj.users_collection:
        if c.hide_viewport:
            col_hidden.append(c)
            c.hide_viewport = False
    was_hide = obj.hide_viewport
    obj.hide_viewport = False

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    view_layer.objects.active = obj

    try:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(angle_deg),
            island_margin=margin,
            area_weight=0.0,
            correct_aspect=True,
            scale_to_bounds=True,
        )
        bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as e:
        print(f"[WARN] smart_project falló en {obj.name}: {e}")
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass
    finally:
        obj.hide_viewport = was_hide
        for c in col_hidden:
            c.hide_viewport = True


def finalize_game_mesh(name, bm, materials, col_name, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0), merge_dist=1e-4,
                       smart_uv=True, budget=None, recalc_normals=True):
    """Limpia BMesh (0 vértices sueltos, 0 duplicados, normales afuera, 0 n-gones),
    crea objeto en colección con escala (1,1,1), UV limpia y valida presupuesto."""
    # Eliminar vértices duplicados y sueltos
    if merge_dist and merge_dist > 0.0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
    # Eliminar caras degeneradas
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    # Eliminar vértices sueltos
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')

    bm.faces.ensure_lookup_table()
    # Verificar 0 n-gones: si alguno apareció por dissolve, triangular ese n-gón o avisar
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    if recalc_normals and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    _generate_clean_uvs_bmesh(bm)

    mesh = bpy.data.meshes.new(name)
    # IMPORTANTE (Blender 5.3): agregar los slots de material ANTES de bm.to_mesh(),
    # de lo contrario bm.to_mesh() trunca todos los f.material_index a 0!
    for m in materials:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()

    # Asegurar capa UV nombrada "UVMap"
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    else:
        mesh.uv_layers[0].name = "UVMap"

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, 'XYZ')
    obj.scale = Vector((1.0, 1.0, 1.0))

    link_to_collection(obj, col_name)

    if smart_uv and len(mesh.polygons) > 0:
        smart_unwrap_object(obj)

    tris = count_eval_tris(obj)
    if budget is not None and tris > budget:
        print(f"[BUDGET EXCEEDED] {name}: {tris} tris > presupuesto {budget}!")
    return obj


def count_eval_tris(obj) -> int:
    """Cuenta triángulos evaluados (con modificadores) de un objeto mesh."""
    if obj.type != 'MESH':
        return 0
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    me = obj_eval.to_mesh()
    tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
    obj_eval.to_mesh_clear()
    return tris


def create_linked_instance(source_obj, new_name, col_name, location,
                           rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    """Crea un duplicado enlazado (equivalente a Alt+D, comparte `data`)."""
    inst = bpy.data.objects.new(new_name, source_obj.data)
    inst.location = Vector(location)
    inst.rotation_euler = Euler(rotation, 'XYZ')
    inst.scale = Vector(scale)
    link_to_collection(inst, col_name)
    return inst


def create_light_empty(name, location, col_name, parent=None):
    """Crea un Empty marcador para focos de faroles (`Luz_<objeto>_<nn>`)."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = 'SPHERE'
    emp.empty_display_size = 0.22
    emp.location = Vector(location)
    emp.scale = Vector((1.0, 1.0, 1.0))
    link_to_collection(emp, col_name)
    if parent is not None:
        emp.parent = parent
    return emp
