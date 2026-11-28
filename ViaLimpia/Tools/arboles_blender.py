"""
Generador de los árboles de "Mi Parque Wanka" (Vía Limpia) para Blender 5.x.

Construye 8 especies nativas del Perú, cada una con 5 etapas de crecimiento
(0 semilla, 1 brote, 2 arbolito, 3 joven, 4 adulto), en estilo low-poly de
facetas planas, a partir de las referencias de referencias/arboles/.

Uso (sin abrir la interfaz):
  blender -b --factory-startup -P ViaLimpia/Tools/arboles_blender.py -- \
      <carpeta_fbx> <carpeta_previas> <archivo.blend> [especies,separadas,por,coma] [--sin-render]

Salida:
  <carpeta_fbx>/<especie>.fbx        objetos <especie>_0 ... <especie>_4 (base en el origen, Y arriba)
  <carpeta_previas>/<especie>.png    las 5 etapas en fila, para comparar con la referencia
  <archivo.blend>                    todas las especies ordenadas en filas

Los materiales se llaman <Parte>_<RRGGBB> (color sRGB): el juego lee el color del nombre.
"""
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Matrix, Quaternion, Vector

UP = Vector((0.0, 0.0, 1.0))
GOLD = 2.39996323  # ángulo áureo, para repartir ramas y hojas sin patrones


# ----------------------------------------------------------------------------
# Utilidades
def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rvec(rng):
    return Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))


def rotate_dir(d, ang, az):
    """Inclina la dirección d un ángulo 'ang' y luego la gira 'az' alrededor de d."""
    d = d.normalized()
    a = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    n = d.cross(a).normalized()
    v = Quaternion(n, ang) @ d
    return (Quaternion(d, az) @ v).normalized()


def look(d):
    return d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def horiz(d, rng):
    h = Vector((d.x, d.y, 0.0))
    if h.length < 1e-3:
        a = rng.uniform(0, 2 * math.pi)
        h = Vector((math.cos(a), math.sin(a), 0.0))
    return h.normalized()


def lerp(a, b, t):
    return a + (b - a) * t


def get_mat(part, hexcol):
    name = "%s_%s" % (part, hexcol.upper())
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    lc = [to_linear(c) for c in hex_rgb(hexcol)]
    m.diffuse_color = (lc[0], lc[1], lc[2], 1.0)
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except Exception:
        pass
    if m.node_tree:
        for nd in m.node_tree.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                nd.inputs['Base Color'].default_value = (lc[0], lc[1], lc[2], 1.0)
                nd.inputs['Roughness'].default_value = 0.75
    return m


# ----------------------------------------------------------------------------
class Builder:
    """Acumula toda la geometría de una etapa en un solo bmesh, con un material por parte."""

    def __init__(self, palette):
        self.bm = bmesh.new()
        self.pal = palette
        self.ix = {n: i for i, (n, _) in enumerate(palette)}
        self.clumps = []   # (centro, tamaño xyz) de cada mata de hojas, para colocar flores

    def tag(self, verts, part):
        i = self.ix[part]
        fs = set()
        for v in verts:
            fs.update(v.link_faces)
        for f in fs:
            f.material_index = i

    def tube(self, pts, radii, part, sides=5, jitter=0.0, twist=0.0, rng=None, cap=True):
        rings = []
        prev_n = None
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            t.normalize()
            if prev_n is None:
                a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                n = t.cross(a).normalized()
            else:
                n = prev_n - t * prev_n.dot(t)
                if n.length < 1e-6:
                    n = t.cross(Vector((1, 0, 0)))
                n.normalize()
            prev_n = n
            bn = t.cross(n)
            ring = []
            for k in range(sides):
                ang = 2 * math.pi * k / sides + twist * i
                rr = radii[i]
                if rng is not None and jitter > 0 and 0 < i:
                    rr *= 1.0 + rng.uniform(-jitter, jitter)
                ring.append(self.bm.verts.new(p + (n * math.cos(ang) + bn * math.sin(ang)) * rr))
            rings.append(ring)
        allv = []
        for i in range(len(rings) - 1):
            for k in range(sides):
                a = rings[i][k]
                b = rings[i][(k + 1) % sides]
                c = rings[i + 1][(k + 1) % sides]
                d = rings[i + 1][k]
                self.bm.faces.new((a, b, c, d))
        if cap:
            self.bm.faces.new(rings[-1])
            self.bm.faces.new(list(reversed(rings[0])))
        for r in rings:
            allv.extend(r)
        self.tag(allv, part)

    def blob(self, c, size, part, rng, sub=2, jit=0.14, rot=None, record=True):
        if not hasattr(size, '__len__'):
            size = (size, size, size)
        sx, sy, sz = size
        if rot is None:
            # Se gira la esfera antes de escalarla: cambia el dibujo de las facetas sin torcer la forma.
            rnd_rot = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @
                       Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'X') @
                       Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Y'))
            mtx = Matrix.Translation(c) @ Matrix.Diagonal((sx, sy, sz, 1.0)) @ rnd_rot
        else:
            mtx = Matrix.Translation(c) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=1.0, matrix=mtx, calc_uvs=False)
        vs = res['verts']
        avg = (sx + sy + sz) / 3.0
        for v in vs:
            off = v.co - c
            if off.length > 1e-6:
                v.co += off.normalized() * rng.uniform(-jit, jit) * avg
        self.tag(vs, part)
        if record:
            self.clumps.append((c.copy(), (sx, sy, sz)))

    def cone(self, base, d, length, r1, r2, part, seg=6):
        mtx = Matrix.Translation(base + d.normalized() * length * 0.5) @ look(d)
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=seg,
                                    radius1=r1, radius2=r2, depth=length, matrix=mtx, calc_uvs=False)
        self.tag(res['verts'], part)

    def box(self, c, size, rotm, part):
        mtx = Matrix.Translation(c) @ rotm @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mtx, calc_uvs=False)
        self.tag(res['verts'], part)

    def surface(self, rng, zmin=-1.0, zmax=1.0, scale=0.92):
        """Punto al azar sobre la superficie de alguna mata de hojas."""
        c, s = self.clumps[rng.randrange(len(self.clumps))]
        for _ in range(20):
            d = rvec(rng)
            if d.length < 1e-3:
                continue
            d.normalize()
            if zmin <= d.z <= zmax:
                break
        return c + Vector((d.x * s[0], d.y * s[1], d.z * s[2])) * scale, d, (c, s)

    def to_object(self, name, collection):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        used = sorted({p.material_index for p in me.polygons})
        remap = {old: new for new, old in enumerate(used)}
        for p in me.polygons:
            p.material_index = remap[p.material_index]
            p.use_smooth = False
        for old in used:
            n, h = self.pal[old]
            me.materials.append(get_mat(n, h))
        me.update()
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        return ob


# ----------------------------------------------------------------------------
# Ramas
def path(start, d, length, segs, wiggle, up, rng):
    pts = [start.copy()]
    dd = d.normalized()
    for _ in range(segs):
        dd = (dd + rvec(rng) * wiggle + Vector((0, 0, up))).normalized()
        pts.append(pts[-1] + dd * (length / segs))
    return pts, dd


def branch(b, rng, start, d, length, radius, depth, P, tips, nodes, part='Tronco'):
    pts, dd = path(start, d, length, P.get('segs', 3), P['wiggle'], P['up'], rng)
    r_end = max(0.006, radius * P['taper'])
    n = len(pts) - 1
    radii = [radius + (r_end - radius) * i / n for i in range(n + 1)]
    sides = P.get('sides', 5) if radius > 0.04 else max(3, P.get('sides', 5) - 1)
    b.tube(pts, radii, part, sides=sides, jitter=P.get('jitter', 0.0), twist=P.get('twist', 0.0), rng=rng)
    nodes.extend((p.copy(), radius) for p in pts[1:-1])
    if depth <= 0:
        tips.append((pts[-1].copy(), dd.copy(), radius))
        return
    cnt = rng.randint(*P['splits'])
    az0 = rng.uniform(0, 2 * math.pi)
    for j in range(cnt):
        az = az0 + 2 * math.pi * j / cnt + rng.uniform(-0.35, 0.35)
        cd = rotate_dir(dd, rng.uniform(*P['angle']), az)
        branch(b, rng, pts[-1], cd, length * P['lf'] * rng.uniform(0.85, 1.15),
               r_end * P.get('rf', 0.85), depth - 1, P, tips, nodes, part)


def roots(b, rng, k, r, n=5, part='Tronco'):
    for i in range(n):
        az = i * 2 * math.pi / n + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(az), math.sin(az), -0.45)).normalized()
        s = Vector((0, 0, 0.32 * k))
        b.tube([s, s + d * 0.3 * k, s + d * 0.62 * k], [r * 0.55, r * 0.3, r * 0.08], part, sides=4)


def crown_fill(b, rng, tips, parts, zbias=0.0, flat=0.7, shrink=0.85):
    """Una mata grande al centro de la copa para que no se vean huecos."""
    if not tips:
        return
    c = Vector((0, 0, 0))
    for p, _, _ in tips:
        c += p
    c /= len(tips)
    R = sum((Vector((p.x - c.x, p.y - c.y, 0)).length for p, _, _ in tips)) / len(tips)
    R = max(R, 0.2)
    b.blob(c + Vector((0, 0, zbias)), (R * shrink, R * shrink, R * flat * shrink), parts[0], rng, sub=2)


# ----------------------------------------------------------------------------
# Etapas 0 y 1 (comunes): semilla germinada y brote
def seedling(b, rng, stage, leaf='Hojas', leaf2='HojasB'):
    b.blob(Vector((0, 0, 0.0)), (0.24, 0.24, 0.07), 'Tierra', rng, sub=1, jit=0.12, record=False)
    h = 0.26 if stage == 0 else 0.62
    pts, dd = path(Vector((0, 0, 0.03)), UP, h, 3, 0.08, 0.05, rng)
    b.tube(pts, [0.02, 0.017, 0.014, 0.011], 'Tallo', sides=4)
    top = pts[-1]

    def leaf_at(p, az, L, W, tilt, part):
        rot = Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'Y')
        c = p + (rot @ Vector((L, 0, 0, 0))).to_3d()
        b.blob(c, (L, W, 0.014), part, rng, sub=1, jit=0.05, rot=rot, record=False)

    if stage == 0:
        az = rng.uniform(0, math.pi)
        leaf_at(top, az, 0.07, 0.04, 0.35, leaf2)
        leaf_at(top, az + math.pi, 0.07, 0.04, 0.35, leaf2)
        b.blob(Vector((0.09, 0.06, 0.05)), (0.035, 0.03, 0.03), 'Semilla', rng, sub=1, jit=0.05, record=False)
    else:
        az = rng.uniform(0, math.pi)
        for i, t in enumerate((0.35, 0.6, 0.82)):
            p = pts[0].lerp(top, t)
            L = 0.11 - i * 0.015
            leaf_at(p, az + i * math.pi / 2, L, L * 0.5, 0.3, leaf if i % 2 == 0 else leaf2)
            leaf_at(p, az + i * math.pi / 2 + math.pi, L, L * 0.5, 0.3, leaf2 if i % 2 == 0 else leaf)
        leaf_at(top, az + 0.8, 0.06, 0.03, 0.9, leaf2)
        leaf_at(top, az + 0.8 + math.pi, 0.06, 0.03, 0.9, leaf2)


COMMON = [('Tierra', '5C3F28'), ('Tallo', '5E8E3A'), ('Semilla', '8A5A3A')]


# ----------------------------------------------------------------------------
# 1. Cantuta: arbusto de tallos arqueados con campanas rojas colgantes
def cantuta(b, rng, st):
    k = {2: 0.5, 3: 0.75, 4: 1.0}[st]
    P = dict(segs=4, wiggle=0.16, up=0.02, taper=0.55, splits=(2, 3), angle=(0.35, 0.75),
             lf=0.65, rf=0.85, sides=4)
    tips, nodes = [], []
    nst = 3 if st == 2 else 6
    for i in range(nst):
        az = i * 2 * math.pi / nst + rng.uniform(-0.3, 0.3)
        d = rotate_dir(UP, rng.uniform(0.15, 0.5), az)
        base = Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0))
        branch(b, rng, base, d, 0.75 * k * rng.uniform(0.85, 1.15), 0.024 * k + 0.01,
               1 if st == 2 else 2, P, tips, nodes)
    # Hojas pequeñas a lo largo de las ramas: el arbusto se ve liviano, con las ramas a la vista.
    for j, (p, _r) in enumerate(nodes):
        if p.z > 0.2 * k:
            s = 0.055 + 0.025 * k
            b.blob(p + rvec(rng) * 0.03, (s, s, s * 0.75), ('Hojas', 'HojasB')[j % 2], rng, sub=1, jit=0.1)
    for j, (p, d, _r) in enumerate(tips):
        s = 0.07 + 0.03 * k
        b.blob(p, (s, s, s * 0.8), ('HojasB', 'Hojas')[j % 2], rng, sub=1, jit=0.1)

    def trumpet(p, L):
        d = (Vector((0, 0, -1)) + rvec(rng) * 0.3).normalized()
        b.cone(p, d, L * 0.72, 0.014, 0.036, 'Flor', seg=6)
        b.cone(p + d * L * 0.7, d, L * 0.22, 0.036, 0.062, 'FlorB', seg=6)

    if st == 4:
        for p, d, _r in tips:
            for _ in range(rng.randint(1, 3)):
                trumpet(p + rvec(rng) * 0.08 - Vector((0, 0, 0.05)), rng.uniform(0.17, 0.21))
        for p, _r in nodes:
            if p.z > 0.55 and rng.random() < 0.3:
                trumpet(p + rvec(rng) * 0.05 - Vector((0, 0, 0.05)), rng.uniform(0.15, 0.19))
    elif st == 3:
        for p, d, _r in tips:
            b.cone(p, (Vector((0, 0, -1)) + rvec(rng) * 0.4).normalized(), 0.08, 0.01, 0.022, 'Flor', seg=5)


# 2. Molle: tronco grueso y nudoso, copa llorona y racimos de bayas rosadas
def molle(b, rng, st):
    k = {2: 0.42, 3: 0.7, 4: 1.0}[st]
    if st >= 3:
        roots(b, rng, k, 0.3 * k)
    pts, dd = path(Vector((0, 0, 0)), rotate_dir(UP, 0.08, rng.uniform(0, 6.28)), 1.9 * k, 5, 0.12, 0.18, rng)
    b.tube(pts, [lerp(0.32, 0.2, i / 5) * k for i in range(6)], 'Tronco', sides=7, jitter=0.14, twist=0.25, rng=rng)
    P = dict(segs=3, wiggle=0.15, up=0.04, taper=0.6, splits=(2, 3), angle=(0.45, 0.8),
             lf=0.68, rf=0.85, sides=5, jitter=0.08)
    tips, nodes = [], []
    n = 3 if st == 2 else 4
    az0 = rng.uniform(0, 6.28)
    for i in range(n):
        d = rotate_dir(UP, rng.uniform(0.55, 0.85), az0 + i * 2 * math.pi / n)
        branch(b, rng, pts[-2].lerp(pts[-1], 0.6), d, 1.5 * k, 0.17 * k, 1 if st == 2 else 2, P, tips, nodes)
    crown_fill(b, rng, tips, ['Hojas'], zbias=0.2 * k, flat=0.55)
    fronds = []
    for j, (p, d, _r) in enumerate(tips):
        b.blob(p + Vector((0, 0, 0.12 * k)), (0.62 * k + 0.1, 0.62 * k + 0.1, 0.4 * k + 0.06),
               'Hojas' if j % 2 else 'HojasB', rng, sub=2)
        out = horiz(d, rng)
        for s in (-1, 1):
            side = Vector((-out.y, out.x, 0)) * s * 0.25 * k
            c = p + out * 0.32 * k + side + Vector((0, 0, -0.55 * k))
            sz = (0.26 * k + 0.05, 0.26 * k + 0.05, 0.75 * k + 0.08)
            b.blob(c, sz, 'HojasB' if (j + s) % 2 else 'HojasC', rng, sub=2, jit=0.18)
            fronds.append((c, out, sz))
    if st == 4:
        for c, out, sz in fronds:
            for _ in range(2):
                if rng.random() > 0.85:
                    continue
                a = rng.uniform(-1.2, 1.2)
                dirh = Vector((out.x * math.cos(a) - out.y * math.sin(a), out.x * math.sin(a) + out.y * math.cos(a), 0))
                cc = c + dirh * sz[0] * 0.98 + Vector((0, 0, rng.uniform(-0.45, 0.1) * sz[2]))
                for q in range(7):
                    t = q / 6.0
                    w = 0.11 * (1 - t * 0.65)
                    pos = cc + Vector((rng.uniform(-w, w), rng.uniform(-w, w), -t * 0.55)) + dirh * 0.06
                    b.blob(pos, 0.085, 'Fruto' if q % 3 else 'FrutoB', rng, sub=1, jit=0.05, record=False)


# 3. Aliso: tronco recto y claro, copa ovalada alta, amentos colgantes
def aliso(b, rng, st):
    k = {2: 0.42, 3: 0.7, 4: 1.0}[st]
    H = 7.4 * k
    pts, _ = path(Vector((0, 0, 0)), UP, H * 0.93, 6, 0.03, 0.0, rng)
    b.tube(pts, [lerp(0.26, 0.06, i / 6) * k + 0.012 for i in range(7)], 'Tronco', sides=6)

    def trunk_at(z):
        for i in range(len(pts) - 1):
            if pts[i].z <= z <= pts[i + 1].z:
                t = (z - pts[i].z) / max(1e-6, pts[i + 1].z - pts[i].z)
                return pts[i].lerp(pts[i + 1], t)
        return pts[-1].copy()

    z0 = H * 0.27
    Rmax = 1.85 * k
    prof_max = 0.39 ** 0.55 * 0.61 ** 0.85
    nb = {2: 9, 3: 14, 4: 20}[st]
    P = dict(segs=2, wiggle=0.1, up=0.1, taper=0.5, splits=(2, 2), angle=(0.3, 0.5), lf=0.5, rf=0.85, sides=4)
    tips, nodes = [], []
    az0 = rng.uniform(0, 6.28)
    for i in range(nb):
        t = (i + 0.5) / nb
        z = z0 + t * (H * 0.93 - z0)
        w = Rmax * (t ** 0.55) * ((1 - t) ** 0.85) / prof_max
        ang = lerp(1.1, 0.55, t)
        L = max(0.3 * k, w / math.sin(ang) * 0.75)
        d = Vector((math.cos(az0 + i * GOLD) * math.sin(ang), math.sin(az0 + i * GOLD) * math.sin(ang), math.cos(ang)))
        branch(b, rng, trunk_at(z), d, L, 0.045 * k + 0.012, 1, P, tips, nodes)
    for j in range(6):
        t = (j + 0.5) / 6
        z = z0 + t * (H - z0)
        w = Rmax * (t ** 0.55) * ((1 - t) ** 0.85) / prof_max
        b.blob(trunk_at(min(z, H * 0.92)), (w * 0.68 + 0.1, w * 0.68 + 0.1, (H - z0) / 6 * 1.35 + 0.1), 'Hojas', rng, sub=2, jit=0.2)
    for j, (p, d, _r) in enumerate(tips):
        s = 0.36 * k + 0.1
        b.blob(p, (s, s, s * 1.1), ('Hojas', 'HojasB', 'HojasC')[j % 3], rng, sub=2, jit=0.2)
    b.blob(pts[-1] + Vector((0, 0, 0.15 * k)), (0.35 * k + 0.08, 0.35 * k + 0.08, 0.55 * k), 'HojasB', rng, sub=2)
    if st == 4:
        for _ in range(80):
            pos, dvec, _c = b.surface(rng, zmin=-0.7, zmax=0.5, scale=0.97)
            L = rng.uniform(0.26, 0.34)
            b.tube([pos, pos + Vector((0, 0, -L * 0.5)) + rvec(rng) * 0.03, pos + Vector((0, 0, -L))],
                   [0.045, 0.04, 0.025], 'Fruto' if rng.random() < 0.7 else 'FrutoB', sides=5)


# 4 y 5. Quishuar y Chachacomo: copa redonda con flores en la superficie
def round_tree(b, rng, st, cfg):
    k = {2: 0.42, 3: 0.7, 4: 1.0}[st]
    if st >= 3:
        roots(b, rng, k, cfg['r'] * k, n=4)
    pts, dd = path(Vector((0, 0, 0)), rotate_dir(UP, 0.06, rng.uniform(0, 6.28)), cfg['trunk'] * k, 4, 0.1, 0.2, rng)
    b.tube(pts, [lerp(cfg['r'], cfg['r'] * 0.7, i / 4) * k for i in range(5)], 'Tronco', sides=6, jitter=0.1, twist=0.2, rng=rng)
    P = dict(segs=3, wiggle=0.14, up=0.12, taper=0.6, splits=(2, 3), angle=(0.35, 0.7),
             lf=0.65, rf=0.85, sides=5)
    tips, nodes = [], []
    n = 3 if st == 2 else cfg['limbs']
    az0 = rng.uniform(0, 6.28)
    for i in range(n):
        d = rotate_dir(UP, rng.uniform(0.45, 0.8), az0 + i * 2 * math.pi / n)
        branch(b, rng, pts[-1], d, cfg['limb'] * k, cfg['r'] * 0.6 * k, 1 if st == 2 else 2, P, tips, nodes)
    crown_fill(b, rng, tips, ['Hojas'], zbias=0.25 * k, flat=0.75, shrink=0.95)
    for j, (p, d, _r) in enumerate(tips):
        s = cfg['clump'] * k + 0.1
        b.blob(p + Vector((0, 0, 0.1 * k)), (s, s, s * 0.82), ('Hojas', 'HojasB', 'HojasC')[j % 3], rng, sub=2)
    if st == 4:
        for _ in range(cfg['flowers']):
            pos, dvec, _c = b.surface(rng, zmin=-0.25, zmax=1.0, scale=0.96)
            for q in range(cfg['per']):
                b.blob(pos + rvec(rng) * cfg['fs'] * 0.9, cfg['fs'], 'Flor' if q % 2 == 0 else 'FlorB',
                       rng, sub=1, jit=0.08, record=False)


def quishuar(b, rng, st):
    round_tree(b, rng, st, dict(trunk=1.55, r=0.22, limbs=4, limb=1.25, clump=0.62,
                                flowers=140, per=2, fs=0.1))


def chachacomo(b, rng, st):
    round_tree(b, rng, st, dict(trunk=1.35, r=0.24, limbs=5, limb=1.2, clump=0.66,
                                flowers=130, per=3, fs=0.075))


# 6. Tara: copa ancha en forma de paraguas, vainas rojas y espigas amarillas
def tara(b, rng, st):
    k = {2: 0.42, 3: 0.7, 4: 1.0}[st]
    pts, dd = path(Vector((0, 0, 0)), rotate_dir(UP, 0.1, rng.uniform(0, 6.28)), 1.45 * k, 4, 0.08, 0.1, rng)
    b.tube(pts, [lerp(0.17, 0.12, i / 4) * k + 0.01 for i in range(5)], 'Tronco', sides=6, jitter=0.08, rng=rng)
    P = dict(segs=3, wiggle=0.14, up=0.04, taper=0.6, splits=(2, 3), angle=(0.4, 0.8),
             lf=0.6, rf=0.85, sides=5)
    tips, nodes = [], []
    n = 3 if st == 2 else 4
    az0 = rng.uniform(0, 6.28)
    for i in range(n):
        d = rotate_dir(UP, rng.uniform(0.75, 1.0), az0 + i * 2 * math.pi / n)
        branch(b, rng, pts[-1], d, 1.5 * k, 0.1 * k + 0.01, 1 if st == 2 else 2, P, tips, nodes)
    crown_fill(b, rng, tips, ['Hojas'], zbias=0.15 * k, flat=0.28, shrink=0.9)
    for j, (p, d, _r) in enumerate(tips):
        s = 0.7 * k + 0.12
        b.blob(p + Vector((0, 0, 0.08 * k)), (s, s, s * 0.42), ('Hojas', 'HojasB')[j % 2], rng, sub=2)
    if st == 4:
        for _ in range(34):
            pos, dvec, (c, s) = b.surface(rng, zmin=-0.9, zmax=-0.1, scale=0.9)
            for q in range(rng.randint(2, 3)):
                p0 = pos + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), -0.17))
                rot = Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, 'X')
                b.box(p0 + Vector((0, 0, -0.06)), (0.085, 0.03, 0.46), rot, 'Fruto' if q % 2 == 0 else 'FrutoB')
        for _ in range(50):
            pos, dvec, _c = b.surface(rng, zmin=0.0, zmax=1.0, scale=0.97)
            b.blob(pos + Vector((0, 0, 0.08)), (0.08, 0.08, 0.17), 'Flor', rng, sub=1, jit=0.12, record=False)


# 7. Queñua: troncos retorcidos de corteza rojiza que se descascara
def quenua(b, rng, st):
    k = {2: 0.42, 3: 0.7, 4: 1.0}[st]
    if st >= 3:
        roots(b, rng, k, 0.26 * k)
    P = dict(segs=3, wiggle=0.35, up=0.08, taper=0.6, splits=(2, 3), angle=(0.45, 0.85),
             lf=0.7, rf=0.85, sides=5, jitter=0.12, twist=0.3)
    tips, nodes, trunks = [], [], []
    nt = 1 if st == 2 else 2
    az0 = rng.uniform(0, 6.28)
    for j in range(nt):
        d = rotate_dir(UP, 0.12 + 0.12 * j, az0 + j * math.pi)
        base = Vector((math.cos(az0 + j * math.pi), math.sin(az0 + j * math.pi), 0)) * 0.08 * k * (1 if nt > 1 else 0)
        pts, dd = path(base, d, (1.55 - 0.2 * j) * k, 6, 0.22, 0.1, rng)
        radii = [lerp(0.23, 0.14, i / 6) * k + 0.01 for i in range(7)]
        b.tube(pts, radii, 'Tronco', sides=7, jitter=0.18, twist=0.5, rng=rng)
        trunks.append((pts, radii))
        nl = rng.randint(2, 3)
        for i in range(nl):
            cd = rotate_dir(dd, rng.uniform(0.45, 0.85), rng.uniform(0, 6.28) + i * 2 * math.pi / nl)
            branch(b, rng, pts[-1], cd, 1.15 * k, radii[-1] * 0.85, 1 if st == 2 else 2, P, tips, nodes)
    for j, (p, d, _r) in enumerate(tips):
        for q in range(3):
            c = p + rvec(rng) * 0.16 * k + Vector((0, 0, 0.1 * k))
            s = 0.33 * k + 0.08
            b.blob(c, (s, s, s * 0.7), ('Hojas', 'HojasB')[(j + q) % 2], rng, sub=1 if st == 2 else 2, jit=0.2)
    if st >= 3:
        for _ in range(int(45 * k)):
            pts, radii = trunks[rng.randrange(len(trunks))]
            i = rng.randrange(1, len(pts) - 1)
            t = (pts[i + 1] - pts[i - 1]).normalized()
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            n = t.cross(a).normalized()
            n = (Quaternion(t, rng.uniform(0, 6.28)) @ n).normalized()
            bn = t.cross(n)
            rotm = Matrix((bn, n, t)).transposed().to_4x4() @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, 'X')
            c = pts[i] + n * (radii[i] * 1.02 + 0.01)
            b.box(c, (0.13 * k + 0.04, 0.022, 0.2 * k + 0.05), rotm, 'Corteza')


# 8. Puya Raimondii: roseta de hojas espinosas y la espiga gigante
def puya(b, rng, st):
    b.blob(Vector((0, 0, 0.0)), (0.3, 0.3, 0.07), 'Tierra', rng, sub=1, jit=0.12, record=False)
    if st == 0:
        for i in range(4):
            d = rotate_dir(UP, rng.uniform(0.15, 0.45), i * math.pi / 2 + rng.uniform(-0.3, 0.3))
            pts, _ = path(Vector((0, 0, 0.03)), d, rng.uniform(0.18, 0.26), 3, 0.05, -0.02, rng)
            b.tube(pts, [0.018, 0.014, 0.008, 0.002], 'HojasB', sides=3)
        return
    R, nleaf, zc = {1: (0.34, 34, 0.12), 2: (0.8, 100, 0.55), 3: (1.3, 170, 1.0), 4: (1.4, 180, 1.12)}[st]
    if st >= 2:
        b.blob(Vector((0, 0, zc * 0.6)), (R * 0.32, R * 0.32, zc * 0.65), 'Seca', rng, sub=2, record=False)
    c0 = Vector((0, 0, zc))
    zmin = -0.85 if st >= 2 else -0.1
    for i in range(nleaf):
        t = (i + 0.5) / nleaf
        z = lerp(zmin, 0.97, t)
        az = i * GOLD
        rr = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((math.cos(az) * rr, math.sin(az) * rr, z))
        L = R * rng.uniform(0.88, 1.08) * (0.85 if z > 0.75 else 1.0)
        pts, _ = path(c0 + d * 0.1 * R, d, L, 3, 0.04, -0.06, rng)
        r0 = 0.07 * R / 1.35 + 0.018
        part = 'Seca' if (z < -0.45 and st >= 3) else ('Hojas' if i % 3 else 'HojasB')
        b.tube(pts, [r0, r0 * 0.7, r0 * 0.4, 0.003], part, sides=3)
    if st == 4:
        zs = zc + 0.55
        Ls = 8.0 - zs
        b.tube([Vector((0, 0, zc)), Vector((0, 0, zs + 0.05))], [0.17, 0.17], 'HojasB', sides=7)
        prof = lambda t: 0.58 * (1 - t) ** 0.8 * min(1.0, (t + 0.08) / 0.25)
        segs = 14
        b.tube([Vector((0, 0, zs + Ls * i / segs)) for i in range(segs + 1)],
               [max(0.01, prof(i / segs) * 0.92) for i in range(segs + 1)], 'FlorB', sides=8)
        nb = 280
        for i in range(nb):
            t = (i + 0.5) / nb
            r = prof(t)
            az = i * GOLD
            pos = Vector((math.cos(az) * r, math.sin(az) * r, zs + t * Ls))
            s = 0.055 + 0.095 * (r / 0.58)
            b.blob(pos, (s, s, s * 1.15), 'Flor' if i % 3 else 'FlorC', rng, sub=1, jit=0.1, record=False)


# ----------------------------------------------------------------------------
SPECIES = [
    ('cantuta', cantuta, [('Tronco', '6B4A2E'), ('Hojas', '3F7A2E'), ('HojasB', '5C9A3A'),
                          ('Flor', 'C8102E'), ('FlorB', 'E8385C')]),
    ('molle', molle, [('Tronco', '6E5440'), ('Hojas', '5F8A38'), ('HojasB', '74A046'), ('HojasC', '86B04F'),
                      ('Fruto', 'D0466E'), ('FrutoB', 'A82E52')]),
    ('aliso', aliso, [('Tronco', 'C9C3B5'), ('Hojas', '2F6B2A'), ('HojasB', '45863A'), ('HojasC', '5C9A44'),
                      ('Fruto', '7A4A22'), ('FrutoB', '5A3418')]),
    ('quishuar', quishuar, [('Tronco', '6E4E33'), ('Hojas', '6B8762'), ('HojasB', '86A07A'), ('HojasC', '5A7552'),
                            ('Flor', 'F2A21E'), ('FlorB', 'E07A12')]),
    ('chachacomo', chachacomo, [('Tronco', '8A3B28'), ('Hojas', '2C6A2A'), ('HojasB', '3F8A35'), ('HojasC', '24572A'),
                                ('Flor', 'F6F4E8'), ('FlorB', 'E6E8C8')]),
    ('tara', tara, [('Tronco', '6A5640'), ('Hojas', '5E9A3A'), ('HojasB', '7AAE4A'),
                    ('Fruto', 'C2411F'), ('FrutoB', '9E2F18'), ('Flor', 'F2C12E')]),
    ('quenua', quenua, [('Tronco', 'A0502C'), ('Corteza', 'D08A5A'), ('Hojas', '3F6E3A'), ('HojasB', '5B8C48')]),
    ('puya', puya, [('Hojas', '6F9C8C'), ('HojasB', '93B8A6'), ('Seca', '8E7048'),
                    ('Flor', 'DDE2B6'), ('FlorB', 'B8C68E'), ('FlorC', 'C9D49C')]),
]


def build_species(sid, fn, pal, coll):
    objs = []
    for st in range(5):
        rng = random.Random(sum(map(ord, sid)) * 131 + st * 17)
        b = Builder(pal + COMMON)
        if sid == 'puya' or st >= 2:
            fn(b, rng, st)
        else:
            seedling(b, rng, st, 'Hojas', 'HojasB')
        ob = b.to_object("%s_%d" % (sid, st), coll)
        objs.append(ob)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        dims = ob.dimensions
        print("[ARBOL] %-12s etapa %d  %6d triángulos  alto %.2f m  ancho %.2f m" % (sid, st, tris, dims.z, max(dims.x, dims.y)))
    return objs


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def setup_render(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 570
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass
    world = bpy.data.worlds.new("Mundo")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs['Color'].default_value = (0.92, 0.92, 0.9, 1)
        bg.inputs['Strength'].default_value = 0.75
    sun = bpy.data.lights.new("Sol", 'SUN')
    sun.energy = 2.6
    sun.angle = math.radians(6)
    so = bpy.data.objects.new("Sol", sun)
    so.rotation_euler = (math.radians(50), math.radians(8), math.radians(-35))
    scene.collection.objects.link(so)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    pl = bpy.context.active_object
    pl.name = "Suelo"
    pl.data.materials.append(get_mat("SueloPrevia", "D9CDB8"))
    cam = bpy.data.cameras.new("Camara")
    cam.type = 'ORTHO'
    co = bpy.data.objects.new("Camara", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    return co


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    fbx_dir, prev_dir, blend = argv[0], argv[1], argv[2]
    only = [s for s in argv[3].split(',') if s] if len(argv) > 3 and not argv[3].startswith('--') else None
    do_render = '--sin-render' not in argv
    os.makedirs(fbx_dir, exist_ok=True)
    os.makedirs(prev_dir, exist_ok=True)

    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    cam = setup_render(scene) if do_render else None

    rows = []
    for idx, (sid, fn, pal) in enumerate(SPECIES):
        if only and sid not in only:
            continue
        coll = bpy.data.collections.new(sid)
        scene.collection.children.link(coll)
        objs = build_species(sid, fn, pal, coll)
        rows.append((idx, sid, objs, coll))

    # Exportar cada especie a FBX con todas sus etapas en el origen.
    for idx, sid, objs, coll in rows:
        for ob in scene.objects:
            ob.select_set(False)
        for ob in objs:
            ob.location = (0, 0, 0)
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(fbx_dir, sid + ".fbx"), use_selection=True, object_types={'MESH'},
            use_mesh_modifiers=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False,
            axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
            bake_space_transform=True, path_mode='AUTO', use_custom_props=False)
        print("[ARBOL] exportado", sid + ".fbx")

    # Ordenar en filas (una por especie) para el .blend y las vistas previas.
    for idx, sid, objs, coll in rows:
        x = 0.0
        for ob in objs:
            w = max(ob.dimensions.x, 0.6)
            ob.location = (x + w / 2, idx * 14.0, 0)
            x += w + 0.8

    if do_render:
        for idx, sid, objs, coll in rows:
            for _i, _s, o2, c2 in rows:
                c2.hide_render = (c2 is not coll)
            xs = [ob.location.x for ob in objs]
            minx = min(ob.location.x - ob.dimensions.x / 2 for ob in objs)
            maxx = max(ob.location.x + ob.dimensions.x / 2 for ob in objs)
            maxh = max(ob.dimensions.z for ob in objs)
            aspect = scene.render.resolution_x / scene.render.resolution_y
            cam.data.ortho_scale = max((maxx - minx) * 1.1, maxh * 1.18 * aspect)
            elev = math.radians(6)
            cx = (minx + maxx) / 2
            cam.location = (cx, idx * 14.0 - 60 * math.cos(elev), maxh * 0.5 + 60 * math.sin(elev))
            cam.rotation_euler = (math.radians(90) - elev, 0, 0)
            scene.render.filepath = os.path.join(prev_dir, sid + ".png")
            bpy.ops.render.render(write_still=True)
            print("[ARBOL] vista previa", sid)
        for _i, _s, o2, c2 in rows:
            c2.hide_render = False

    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend))
    print("[ARBOL] listo")


main()
