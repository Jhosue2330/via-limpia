"""
Convierte "Mi Parque Wanka" (parque_wanka.blend, hecho en Blender con Antigravity) para el juego.

- Cada malla única (las casas, árboles, bancas... se repiten con duplicados enlazados) se exporta
  UNA sola vez; las posiciones de todas las copias van en parque_layout.json. Así el juego carga
  ~130 mil triángulos en vez de 400 mil.
- Los materiales procedurales (ladrillo, tejas, lajas, asfalto, follaje, franjas wanka...) se
  "hornean" en 9 texturas (atlas), con sombras suaves de oclusión ambiental.
- Los materiales especiales quedan aparte para que el juego los encienda de noche:
  Vidrio (ventanas), Foco (faroles), Letras (HUANCAYO) y Agua (pileta).
- Los 40 árboles de la biblioteca (8 especies x 5 etapas) se exportan a Resources/Arboles/<especie>.fbx
  con hijos <especie>_0 ... <especie>_4, usando el atlas de vegetación.
- Los árboles de las parcelas NO se exportan: en el juego los planta el jugador.

Uso (no modifica el .blend original):
  blender -b parque_wanka.blend --factory-startup -P ViaLimpia/Tools/parque_a_unity.py -- \
      <Resources/Parque> <Resources/Arboles> [escala_texturas=1.0] [atlas,a,hornear]
"""
import bpy
import json
import math
import os
import sys
import time

import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0])
ARB = os.path.abspath(argv[1])
TEX_SCALE = float(argv[2]) if len(argv) > 2 else 1.0
ONLY = set(argv[3].split(',')) if len(argv) > 3 and argv[3] else None
os.makedirs(OUT, exist_ok=True)
os.makedirs(ARB, exist_ok=True)
scene = bpy.context.scene
T0 = time.time()


def log(*a):
    print("[PARQUE %5.0fs]" % (time.time() - T0), *a, flush=True)


# ----------------------------------------------------------------------------
# 1. Qué se exporta y en qué atlas va cada malla
# ----------------------------------------------------------------------------
SPECIES = ['cantuta', 'molle', 'aliso', 'quishuar', 'chachacomo', 'tara', 'quenua', 'puya']
# atlas: (tamaño, en_su_sitio, sombras)
#  en_su_sitio=True -> se hornea en su lugar (suelos: reciben la sombra de casas y árboles)
#  en_su_sitio=False -> se hornea una copia aislada sobre un piso (mallas que se repiten)
ATLAS = {
    'suelo':      (4096, True,  False),
    'calles':     (4096, True,  False),
    'ciudad':     (4096, True,  False),
    'fondo':      (2048, True,  False),
    'mobiliario': (4096, False, True),
    'vegetacion': (4096, False, True),
    'ladrillo':   (4096, False, True),
    'andinas':    (4096, False, True),
    'edificios':  (4096, False, True),
}
COL_ATLAS = {
    '01_Suelo_y_Plaza': 'suelo', '02_Mobiliario': 'mobiliario', '03_Letras_Huancayo': 'mobiliario',
    '04_Vegetacion': 'vegetacion', '07_Casas_Ladrillo': 'ladrillo', '08_Casas_Andinas': 'andinas',
    '09_Edificios': 'edificios', '10_Vehiculos': 'mobiliario', '12_Fondo_Montanas_Cielo': 'fondo',
}


def atlas_of(ob):
    for c in ob.users_collection:
        if c.name == '06_Calles':
            if ob.data.name == 'Farola_Avenida':
                return 'mobiliario'
            return 'ciudad' if ob.data.name == 'Suelo_Urbano_y_Jardineras' else 'calles'
        if c.name in COL_ATLAS:
            return COL_ATLAS[c.name]
    return None


placed = []      # objetos de la escena que el juego coloca
for ob in scene.objects:
    if ob.type != 'MESH' or ob.library is not None:
        continue
    if ob.name.startswith('Arbol_Parcela_'):
        ob.hide_render = True   # los planta el jugador; tampoco deben dar sombra al hornear
        continue
    a = atlas_of(ob)
    if a:
        placed.append((ob, a))

mesh_atlas = {}
for ob, a in placed:
    prev = mesh_atlas.setdefault(ob.data.name, a)
    assert prev == a, (ob.name, prev, a)
for sp in SPECIES:
    for st in range(5):
        prev = mesh_atlas.setdefault('%s_%d' % (sp, st), 'vegetacion')
        assert prev == 'vegetacion'
log("objetos colocados:", len(placed), "mallas únicas:", len(mesh_atlas))

# Suelos y calles superpuestos casi a la misma altura: en el juego se alternaban al girar la
# cámara y se veían parches negros (la capa de abajo queda a oscuras al hornear). Se separan.
SUBIR = {'Caminos_Rectos_Piedra': 0.035, 'Avenidas_Radiales_y_Veredas': -0.008}
for ob, _ in placed:
    ob.location.z += SUBIR.get(ob.data.name, 0.0)
pradera = bpy.data.meshes.get('Pradera_Natural')
if pradera is not None:
    for v in pradera.vertices:   # lomas más suaves: no deben atravesar los caminos
        if v.co.z > -0.12:
            v.co.z *= 0.2
bpy.context.view_layer.update()

# Nombres libres para los objetos de exportación (= nombre de la malla).
for ob in list(bpy.data.objects):
    if ob.library is None:
        ob.name = "orig_" + ob.name

# ----------------------------------------------------------------------------
# 2. Materiales: sin metal ni transparencia para hornear el color real
# ----------------------------------------------------------------------------
for mat in bpy.data.materials:
    if mat.library is not None or mat.node_tree is None:
        continue
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            for key in ('Metallic', 'Transmission Weight', 'Coat Weight', 'Sheen Weight'):
                if key in n.inputs:
                    n.inputs[key].default_value = 0.0
            if 'Alpha' in n.inputs:
                n.inputs['Alpha'].default_value = 1.0
    tn = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tn.name = 'BAKE_TGT'

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = False
if scene.world is None:
    scene.world = bpy.data.worlds.new("Mundo")
scene.world.light_settings.distance = 2.0
# Las colecciones de biblioteca no deben tapar nada al hornear.
for cname in ('05_Biblioteca_Arboles', '99_Biblioteca_Variantes', '00_Referencias', '14_Camaras_Render'):
    if cname in bpy.data.collections:
        bpy.data.collections[cname].hide_render = True


def deselect_all():
    for o in scene.objects:
        o.select_set(False)


def kind_of(mat_name):
    if 'Vidrio' in mat_name:
        return 'Vidrio'
    if mat_name == 'Mat_Foco':
        return 'Foco'
    if 'Letras_Luz' in mat_name:
        return 'Letras'
    if mat_name == 'Mat_Agua':
        return 'Agua'
    return None


# ----------------------------------------------------------------------------
# 3. Hornear cada atlas
# ----------------------------------------------------------------------------
TEMP_X = 6000.0
temp_objs = []


def representatives(a):
    """Objetos sobre los que se hornea: el original (suelos) o una copia aislada sobre un piso."""
    insitu = ATLAS[a][1]
    names = sorted(m for m, aa in mesh_atlas.items() if aa == a)
    reps = []
    if insitu:
        for ob, aa in placed:
            if aa == a:
                reps.append(ob)
        return reps
    global TEMP_X
    for n in names:
        me = bpy.data.meshes[n]
        o = bpy.data.objects.new("tmp_" + n, me)
        scene.collection.objects.link(o)
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        w = (max(xs) - min(xs)) if xs else 1
        o.location = (TEMP_X - min(xs), 6000.0, 0.0)
        TEMP_X += w + 20.0
        # Piso para la sombra de contacto (no se hornea).
        pm = bpy.data.meshes.new("tmp_piso_" + n)
        x0, x1 = min(xs) - 3, max(xs) + 3
        y0, y1 = min(ys) - 3, max(ys) + 3
        pm.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
        po = bpy.data.objects.new("tmp_piso_" + n, pm)
        po.location = o.location
        scene.collection.objects.link(po)
        temp_objs.extend([o, po])
        reps.append(o)
    return reps


BASE_OBJECTS = [o for o in scene.objects if o.type in ('MESH', 'EMPTY')]
BASE_HIDDEN = {o.name: o.hide_render for o in BASE_OBJECTS}


def set_visibility(a, reps):
    """Para hornear rápido, Cycles solo carga lo necesario:
    suelos -> la escena (sin la Catedral, que pesa ~450 mil triángulos); copias aisladas -> solo ellas."""
    insitu = ATLAS[a][1]
    keep = set(reps)
    for o in BASE_OBJECTS:
        if not insitu:
            o.hide_render = True
        elif o.instance_type == 'COLLECTION':
            o.hide_render = True
        elif a != 'fondo' and atlas_of_safe(o) == 'fondo':
            o.hide_render = True
        else:
            o.hide_render = BASE_HIDDEN[o.name]
    for o in temp_objs:
        o.hide_render = o not in keep
    for o in reps:
        o.hide_render = False
        floor = bpy.data.objects.get("tmp_piso_" + o.data.name)
        if floor is not None and not insitu:
            floor.hide_render = False


def atlas_of_safe(o):
    return atlas_of(o) if o.type == 'MESH' and o.library is None else None


def join_for_bake(reps):
    """Une las copias en un solo objeto: Cycles prepara la escena una vez por objeto horneado,
    así que hornear 50 mallas por separado es muchísimo más lento."""
    verts, faces, smooth, midx, mats, uv_bake, uv_orig = [], [], [], [], [], [], []
    for o in reps:
        me = o.data
        base = len(verts)
        mx = o.matrix_basis
        verts.extend([tuple(mx @ v.co) for v in me.vertices])
        slot = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            slot.append(mats.index(m))
        bake = me.uv_layers["Bake"].data
        other = next((u.data for u in me.uv_layers if u.name != "Bake"), None)
        for p in me.polygons:
            faces.append([base + i for i in p.vertices])
            smooth.append(p.use_smooth)
            midx.append(slot[p.material_index] if slot else 0)
            for li in p.loop_indices:
                uv_bake.extend(bake[li].uv)
                uv_orig.extend(other[li].uv if other is not None else (0.0, 0.0))
    jm = bpy.data.meshes.new("unido")
    jm.from_pydata(verts, [], faces)
    for m in mats:
        jm.materials.append(m)
    jm.polygons.foreach_set("material_index", midx)
    jm.polygons.foreach_set("use_smooth", smooth)
    u0 = jm.uv_layers.new(name="UVMap")
    u0.data.foreach_set("uv", uv_orig)
    u1 = jm.uv_layers.new(name="Bake")
    u1.data.foreach_set("uv", uv_bake)
    jm.uv_layers["UVMap"].active_render = True
    jm.uv_layers.active = jm.uv_layers["Bake"]
    jo = bpy.data.objects.new("unido", jm)
    scene.collection.objects.link(jo)
    return jo


def bake_atlas(a):
    size = max(256, int(ATLAS[a][0] * TEX_SCALE))
    reps = representatives(a)
    set_visibility(a, reps)
    meshes = []
    for o in reps:
        if o.data not in meshes:
            meshes.append(o.data)
    tris = sum(sum(len(p.vertices) - 2 for p in me.polygons) for me in meshes)
    log("atlas %s: %d mallas, %d triángulos, %d px" % (a, len(meshes), tris, size))

    # UV nueva, sin solapes, empaquetada entre todas las mallas del atlas.
    for me in meshes:
        orig = me.uv_layers[0] if len(me.uv_layers) else None
        uv = me.uv_layers.new(name="Bake")
        me.uv_layers.active = uv
        if orig is not None:
            orig.active_render = True
    deselect_all()
    for o in reps:
        o.select_set(True)
    bpy.context.view_layer.objects.active = reps[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    joined = join_for_bake(reps)
    for o in reps:
        o.hide_render = True
    deselect_all()
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined

    # Imágenes con un color "centinela" donde no se hornea nada.
    col_img = bpy.data.images.new("atlas_" + a, size, size, alpha=False)
    col_img.generated_color = (1.0, 0.0, 1.0, 1.0)
    ao_size = size // 2
    ao_img = bpy.data.images.new("ao_" + a, ao_size, ao_size, alpha=False, is_data=True)
    ao_img.generated_color = (1.0, 1.0, 1.0, 1.0)

    mats = set()
    for me in meshes:
        for m in me.materials:
            if m is not None:
                mats.add(m)
    for m in mats:
        tn = m.node_tree.nodes['BAKE_TGT']
        tn.image = col_img
        m.node_tree.nodes.active = tn

    margin = max(4, size // 512)
    scene.render.bake.margin = margin
    scene.render.bake.margin_type = 'EXTEND'
    scene.cycles.samples = 2
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=margin, use_clear=False)
    log("  color horneado")
    for m in mats:
        m.node_tree.nodes['BAKE_TGT'].image = ao_img
    scene.cycles.samples = 12
    bpy.ops.object.bake(type='AO', margin=margin // 2, use_clear=False)
    log("  oclusión horneada")
    jm = joined.data
    bpy.data.objects.remove(joined, do_unlink=True)
    bpy.data.meshes.remove(jm)
    for o in reps:
        o.hide_render = False   # vuelven a dar sombra en los siguientes grupos

    col = np.array(col_img.pixels[:], dtype=np.float32).reshape(size, size, 4)
    ao = np.array(ao_img.pixels[:], dtype=np.float32).reshape(ao_size, ao_size, 4)[:, :, 0]
    ao = np.repeat(np.repeat(ao, 2, axis=0), 2, axis=1)[:size, :size]
    empty = (col[:, :, 0] > 0.99) & (col[:, :, 1] < 0.01) & (col[:, :, 2] > 0.99)
    base = 0.62 if ATLAS[a][1] else 0.45     # en los suelos, sombras de contacto más suaves
    shade = base + (1.0 - base) * np.clip(ao, 0.0, 1.0)
    col[:, :, 0:3] *= shade[:, :, None]
    if (~empty).any():
        mean = col[~empty][:, 0:3].mean(axis=0)
        col[empty, 0:3] = mean
    col[:, :, 3] = 1.0
    final = bpy.data.images.new("final_" + a, size, size, alpha=False)
    final.pixels.foreach_set(col.ravel())
    final.filepath_raw = os.path.join(OUT, a + ".png")
    final.file_format = 'PNG'
    final.save()
    log("  guardado", final.filepath_raw, "(%.0f%% vacío)" % (100.0 * empty.mean()))
    for img in (col_img, ao_img, final):
        bpy.data.images.remove(img)

    # Materiales finales: PQ_<atlas> y los especiales PQ_<atlas>__<tipo>.
    for me in meshes:
        names = [m.name if m else '' for m in me.materials]
        kinds = []
        for p in me.polygons:
            k = kind_of(names[p.material_index]) if p.material_index < len(names) else None
            kinds.append(k)
        order = [None] + sorted({k for k in kinds if k})
        idx = {k: i for i, k in enumerate(order)}
        me.materials.clear()
        for k in order:
            mn = "PQ_" + a + ("__" + k if k else "")
            me.materials.append(bpy.data.materials.get(mn) or bpy.data.materials.new(mn))
        for p, k in zip(me.polygons, kinds):
            p.material_index = idx[k]
        for uv in list(me.uv_layers):
            if uv.name != "Bake":
                me.uv_layers.remove(uv)
        me.uv_layers["Bake"].name = "UVMap"
    return meshes


baked = {}
for a in ATLAS:
    if ONLY and a not in ONLY:
        continue
    baked[a] = bake_atlas(a)

for o in temp_objs:
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me.name.startswith("tmp_piso_"):
        bpy.data.meshes.remove(me)

# ----------------------------------------------------------------------------
# 4. Exportar: un FBX por atlas con cada malla única en el origen
# ----------------------------------------------------------------------------
def export_fbx(path, meshes_and_names):
    deselect_all()
    objs = []
    for name, me in meshes_and_names:
        o = bpy.data.objects.new(name, me)
        scene.collection.objects.link(o)
        o.select_set(True)
        objs.append(o)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH'},
        use_mesh_modifiers=False, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False,
        axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
        bake_space_transform=True, path_mode='AUTO', use_custom_props=False)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


for a, meshes in baked.items():
    if a == 'vegetacion':
        lib = {'%s_%d' % (sp, st) for sp in SPECIES for st in range(5)}
        used = {ob.data.name for ob, aa in placed if aa == a}
        meshes = [me for me in meshes if me.name not in lib or me.name in used]
    export_fbx(os.path.join(OUT, a + ".fbx"), [(me.name, me) for me in meshes])
    log("exportado", a + ".fbx", len(meshes), "mallas")

if 'vegetacion' in baked:
    for sp in SPECIES:
        export_fbx(os.path.join(ARB, sp + ".fbx"),
                   [('%s_%d' % (sp, st), bpy.data.meshes['%s_%d' % (sp, st)]) for st in range(5)])
    log("árboles exportados a", ARB)

# ----------------------------------------------------------------------------
# 5. Distribución (posiciones de Blender -> Unity: x, z, y) y luces
# ----------------------------------------------------------------------------
def to_unity(v):
    return [round(v.x, 4), round(v.z, 4), round(v.y, 4)]


layout = {"grupos": [], "luces": []}
for a in ATLAS:
    insts = []
    for ob, aa in placed:
        if aa != a:
            continue
        m = ob.matrix_world
        r = m.to_3x3().normalized()
        s = ob.matrix_world.to_scale()
        insts.append({
            "m": ob.data.name,
            "p": to_unity(m.translation),
            "f": to_unity(r.col[1]),     # +Y de Blender = adelante (+Z) en Unity
            "u": to_unity(r.col[2]),     # +Z de Blender = arriba (+Y) en Unity
            "s": [round(s.x, 4), round(s.z, 4), round(s.y, 4)],
        })
    layout["grupos"].append({"atlas": a, "sombras": ATLAS[a][2], "inst": insts})
for ob in scene.objects:
    if ob.type == 'EMPTY' and ob.name.startswith('orig_Luz_'):
        layout["luces"].append({"n": ob.name[5:], "p": to_unity(ob.matrix_world.translation)})
with open(os.path.join(OUT, "parque_layout.json"), "w") as f:
    json.dump(layout, f, separators=(',', ':'))
log("layout:", sum(len(g["inst"]) for g in layout["grupos"]), "objetos,", len(layout["luces"]), "luces")
log("LISTO")
