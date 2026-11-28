"""
Prepara la Catedral de Huancayo (modelo de Blender hecho con Antigravity) para el juego.

- Quita la subdivisión y los biseles (de 1-2 cm, invisibles desde el parque): ~44 mil triángulos.
- Aplica los modificadores (espejo, arreglo radial de la cúpula, grosor) y une todo en una malla.
- "Hornea" los materiales procedurales (sillar, tejas, madera, estuco, reloj...) en una sola
  textura de 4096 px, con sombras suaves de oclusión ambiental en las esquinas.
- Exporta catedral.fbx con 2 materiales: Catedral y Vidrio (los vitrales brillan de noche).

Uso (no modifica el .blend original: trabaja en memoria):
  blender -b catedral_huancayo.blend --factory-startup -P ViaLimpia/Tools/catedral_a_unity.py -- <carpeta_salida> [tam_textura]
"""
import bpy
import math
import os
import sys

import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0])
SIZE = int(argv[1]) if len(argv) > 1 else 4096
AO_SIZE = SIZE // 2
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

# 1. Sin subdivisión ni biseles.
for ob in bpy.data.objects:
    for m in getattr(ob, 'modifiers', []):
        if m.type == 'SUBSURF':
            m.levels = 0
            m.render_levels = 0
        elif m.type == 'BEVEL':
            m.show_viewport = False
            m.show_render = False

# 2. Aplicar modificadores en copias, en coordenadas del mundo.
dg = bpy.context.evaluated_depsgraph_get()
parts = []
for ob in list(bpy.data.objects):
    if ob.type != 'MESH' or ob.name == 'Plaza_Base_Ground' or ob.hide_render:
        continue
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    me.transform(ob.matrix_world)
    me.name = ob.name + "_aplicado"
    parts.append(me)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

objs = []
for me in parts:
    o = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(o)
    objs.append(o)
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
cat = bpy.context.view_layer.objects.active
cat.name = "Catedral"
me = cat.data
print("[CATEDRAL] triángulos:", sum(len(p.vertices) - 2 for p in me.polygons))

# 3. UV nueva para la textura horneada (la original se mantiene para el patrón de las tejas).
orig_uv = me.uv_layers[0]
bake_uv = me.uv_layers.new(name="Bake")
me.uv_layers.active = bake_uv
orig_uv.active_render = True
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015, area_weight=0.0,
                         correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')

# 4. Preparar materiales: sin metal ni transparencia para hornear el color real.
albedo = bpy.data.images.new("catedral_color", SIZE, SIZE, alpha=False)
ao_img = bpy.data.images.new("catedral_ao", AO_SIZE, AO_SIZE, alpha=False, is_data=True)
tex_nodes = []
for slot in cat.material_slots:
    mat = slot.material
    if mat is None or mat.node_tree is None:
        continue
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            for key in ('Metallic', 'Transmission Weight', 'Transmission', 'Coat Weight', 'Emission Strength'):
                if key in n.inputs:
                    n.inputs[key].default_value = 0.0
    tn = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tn.image = albedo
    mat.node_tree.nodes.active = tn
    tex_nodes.append(tn)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.render.bake.margin = 12
if scene.world is None:
    scene.world = bpy.data.worlds.new("Mundo")
scene.world.light_settings.distance = 2.5
for o in scene.objects:
    o.select_set(False)
cat.select_set(True)
bpy.context.view_layer.objects.active = cat

scene.cycles.samples = 4
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=12, use_clear=True)
print("[CATEDRAL] color horneado")

for tn in tex_nodes:
    tn.image = ao_img
scene.cycles.samples = 24
bpy.ops.object.bake(type='AO', margin=12, use_clear=True)
print("[CATEDRAL] oclusión ambiental horneada")

# 5. Color × oclusión (suave) -> una sola textura.
col = np.array(albedo.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)
ao = np.array(ao_img.pixels[:], dtype=np.float32).reshape(AO_SIZE, AO_SIZE, 4)[:, :, 0]
ao = np.repeat(np.repeat(ao, 2, axis=0), 2, axis=1)
shade = 0.42 + 0.58 * np.clip(ao, 0.0, 1.0)
col[:, :, 0:3] *= shade[:, :, None]
col[:, :, 3] = 1.0
final = bpy.data.images.new("catedral", SIZE, SIZE, alpha=False)
final.pixels.foreach_set(col.ravel())
final.filepath_raw = os.path.join(OUT, "catedral.png")
final.file_format = 'PNG'
final.save()
print("[CATEDRAL] textura guardada", final.filepath_raw)

# 6. Dos materiales: el edificio y los vitrales (que se encienden de noche).
glass_idx = {i for i, s in enumerate(cat.material_slots) if s.material and 'Vidrio' in s.material.name}
for p in me.polygons:
    p.material_index = 1 if p.material_index in glass_idx else 0
me.materials.clear()
m_cat = bpy.data.materials.new("Catedral")
m_vid = bpy.data.materials.new("Vidrio")
me.materials.append(m_cat)
me.materials.append(m_vid)
me.uv_layers.remove(me.uv_layers[0])  # quedarse solo con la UV horneada

bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT, "catedral.fbx"), use_selection=True, object_types={'MESH'},
    use_mesh_modifiers=False, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False,
    axis_forward='-Z', axis_up='Y', apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
    bake_space_transform=True, path_mode='AUTO', use_custom_props=False)
dims = cat.dimensions
print("[CATEDRAL] exportada: %.1f x %.1f x %.1f m" % (dims.x, dims.y, dims.z))
