"""Fase 10: Renderizado completo de las 13 vistas (Cycles CPU con denoise, 1920x1080)."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Vector, Euler

from config import (
    BLEND_PATH,
    RENDERS_DIR,
    TREE_SPECIES,
)
from geo_core import (
    ensure_collections,
    clear_collection_objects,
    link_to_collection,
    save_blend,
    update_progreso,
)
from phase9_lighting import apply_lighting_mode


def configure_cycles_cpu(samples=18, res_x=1920, res_y=1080, threshold=0.05):
    """Configura Cycles CPU con OpenImageDenoise y muestreo adaptativo rápido y limpio."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = threshold
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception:
        pass
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 1
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 5.0
    if hasattr(scene.cycles, "use_fast_gi"):
        scene.cycles.use_fast_gi = True
        if hasattr(scene.cycles, "fast_gi_method"):
            scene.cycles.fast_gi_method = 'REPLACE'
        if hasattr(scene.cycles, "ao_bounces_render"):
            scene.cycles.ao_bounces_render = 1

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'


def _aim_camera(cam_obj, loc, target):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def create_scene_cameras():
    """Crea todas las cámaras nombradas en `14_Camaras_Render`."""
    ensure_collections()
    col_name = "14_Camaras_Render"
    clear_collection_objects(col_name)

    cam_specs = [
        # (name, type, loc, target, lens_or_ortho, clip_end)
        ("Cam_01_Aerea_Dia",            'PERSP', (-46.0, -76.0, 40.0), ( 8.0,  26.0, 12.0),  26.0, 900.0),
        ("Cam_02_Plaza_Catedral",       'PERSP', (  2.6,  -7.9,  2.2), ( 0.0,  60.0, 13.0),  26.0, 900.0),
        ("Cam_03_Letras_Huancayo",      'PERSP', ( 20.2,   4.2,  2.8), (23.0,  21.8,  2.3),  25.0, 900.0),
        ("Cam_04_Altura_Avenida",       'PERSP', (-30.5, -31.0,  2.4), ( 4.0, -41.5,  3.5),  28.0, 900.0),
        ("Cam_05_Atardecer",            'PERSP', (-44.0, -64.0, 22.0), ( 6.0,  24.0, 11.5),  26.0, 900.0),
        ("Cam_06_Noche",                'PERSP', (-34.0, -52.0, 16.5), ( 6.0,  24.0, 11.0),  26.0, 900.0),
        ("Cam_07_Planta_Ortografica",   'ORTHO', (  0.0,  12.0, 220.0), ( 0.0,  12.0,  0.0), 360.0, 600.0),
        ("Cam_13_Wireframe",            'PERSP', (-18.0, -24.0, 13.5), ( 6.0,   8.0,  2.2),  32.0, 900.0),
    ]

    cams = {}
    for name, ctype, loc, target, val, clip_end in cam_specs:
        cd = bpy.data.cameras.new(name)
        cd.type = ctype
        cd.clip_start = 0.2
        cd.clip_end = clip_end
        if ctype == 'ORTHO':
            cd.ortho_scale = val
        else:
            cd.lens = val
        co = bpy.data.objects.new(name, cd)
        if ctype == 'ORTHO':
            co.location = Vector(loc)
            co.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        else:
            _aim_camera(co, loc, target)
        link_to_collection(co, col_name)
        cams[name] = co

    bpy.context.scene.camera = cams["Cam_01_Aerea_Dia"]
    return cams


def _render_file(cam_obj, filename, samples=32):
    os.makedirs(RENDERS_DIR, exist_ok=True)
    path = os.path.join(RENDERS_DIR, filename)
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.cycles.samples = samples
    scene.render.filepath = path
    print(f"[RENDER] Iniciando {filename} ({samples} samples, 1920x1080)...")
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Guardado {path}")


def _set_park_collections_render(visible: bool):
    park_cols = [
        "01_Suelo_y_Plaza", "02_Mobiliario", "03_Letras_Huancayo",
        "04_Vegetacion", "06_Calles", "07_Casas_Ladrillo",
        "08_Casas_Andinas", "09_Edificios", "10_Vehiculos",
        "11_Catedral_Enlazada", "12_Fondo_Montanas_Cielo",
    ]
    for cn in park_cols:
        c = bpy.data.collections.get(cn)
        if c:
            c.hide_render = not visible


def _render_catalog_sheet(filename, items, cam_loc, cam_target, cam_lens=38.0,
                          ortho_scale=None, floor_center=(0, 0), floor_size=(160, 160),
                          samples=24):
    """Renderiza una hoja de catálogo limpia en estudio usando instancias temporales."""
    scene = bpy.context.scene
    _set_park_collections_render(False)

    # Colección temporal de estudio
    studio_col = bpy.data.collections.new("_Temp_Studio")
    scene.collection.children.link(studio_col)

    # Suelo limpio de estudio (gris cálido claro)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(floor_center[0], floor_center[1], 0.0))
    floor = bpy.context.active_object
    floor.scale = (floor_size[0], floor_size[1], 1.0)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    studio_col.objects.link(floor)
    mat_floor = bpy.data.materials.new("_Mat_Studio_Floor")
    mat_floor.use_nodes = True
    bsdf = mat_floor.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.80, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(mat_floor)

    # Mundo limpio neutro brillante para hojas de catálogo
    prev_world = scene.world
    w_st = bpy.data.worlds.new("_World_Studio")
    w_st.use_nodes = True
    bg = w_st.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.86, 0.90, 0.95, 1.0)
        bg.inputs["Strength"].default_value = 0.95
    scene.world = w_st

    # Instancias temporales de los objetos de la hoja
    temp_objs = [floor]
    for src_name, loc, rot_deg, scale in items:
        src = bpy.data.objects.get(src_name)
        if src is None:
            print(f"[WARN] Hoja {filename}: no se encontró {src_name}")
            continue
        inst = bpy.data.objects.new(f"_cat_{src_name}", src.data)
        inst.location = Vector(loc)
        inst.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
        inst.scale = Vector(scale)
        studio_col.objects.link(inst)
        temp_objs.append(inst)

    # Cámara temporal de estudio
    cd = bpy.data.cameras.new("_Cam_Studio")
    cd.clip_end = 1000.0
    if ortho_scale is not None:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.type = 'PERSP'
        cd.lens = cam_lens
    co = bpy.data.objects.new("_Cam_Studio", cd)
    _aim_camera(co, cam_loc, cam_target)
    studio_col.objects.link(co)

    apply_lighting_mode("dia")
    scene.world = w_st
    scene.view_settings.exposure = -0.10

    _render_file(co, filename, samples=samples)

    # Limpieza total del estudio temporal
    scene.world = prev_world
    bpy.data.worlds.remove(w_st)
    for o in list(studio_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.cameras.remove(cd)
    bpy.data.materials.remove(mat_floor)
    bpy.data.collections.remove(studio_col)
    _set_park_collections_render(True)


def _render_wireframe_view(cam_obj, filename="13_wireframe.png", samples=20):
    """Render wireframe limpio usando Material Override con ShaderNodeWireframe sobre arcilla clara."""
    scene = bpy.context.scene
    mat_wf = bpy.data.materials.new("_Mat_Wireframe_Override")
    mat_wf.use_nodes = True
    nt = mat_wf.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    bsdf.inputs["Roughness"].default_value = 0.72
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.25
    wf.location = (-340, 80)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.location = (-100, 80)
    mix.inputs["A"].default_value = (0.86, 0.87, 0.89, 1.0)  # arcilla clara
    mix.inputs["B"].default_value = (0.06, 0.14, 0.24, 1.0)  # líneas de malla azul-oscuro nítidas
    nt.links.new(wf.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    vl = bpy.context.view_layer
    prev_override = vl.material_override
    vl.material_override = mat_wf
    apply_lighting_mode("dia")
    _render_file(cam_obj, filename, samples=samples)
    vl.material_override = prev_override
    bpy.data.materials.remove(mat_wf)


def render_all(only_list=None):
    """Renderiza las 13 imágenes 1920x1080 en Cycles CPU con denoise."""
    configure_cycles_cpu(samples=24, res_x=1920, res_y=1080)
    cams = create_scene_cameras()

    def want(tag):
        return (only_list is None) or (tag in only_list)

    # --- Vistas principales del parque y la ciudad ---
    if want("01"):
        apply_lighting_mode("dia")
        _render_file(cams["Cam_01_Aerea_Dia"], "01_aerea_dia.png", samples=18)

    if want("02"):
        apply_lighting_mode("dia")
        _render_file(cams["Cam_02_Plaza_Catedral"], "02_plaza_hacia_catedral.png", samples=18)

    if want("03"):
        apply_lighting_mode("dia")
        _render_file(cams["Cam_03_Letras_Huancayo"], "03_letras_huancayo.png", samples=18)

    if want("04"):
        apply_lighting_mode("dia")
        _render_file(cams["Cam_04_Altura_Avenida"], "04_altura_avenida.png", samples=18)

    if want("05"):
        apply_lighting_mode("atardecer")
        _render_file(cams["Cam_05_Atardecer"], "05_atardecer.png", samples=18)

    if want("06"):
        apply_lighting_mode("noche")
        _render_file(cams["Cam_06_Noche"], "06_noche.png", samples=28)

    if want("07"):
        apply_lighting_mode("dia")
        _render_file(cams["Cam_07_Planta_Ortografica"], "07_planta_ortografica.png", samples=16)

    # --- Hojas de catálogo en estudio limpio ---
    if want("08"):
        # 6 casas de ladrillo (fila delantera) + 8 casas andinas (fila trasera)
        items = []
        for i in range(6):
            items.append((f"Casa_Ladrillo_{i+1:02d}", (-27.5 + i * 11.0, -10.0, 0.0), (0, 0, -16), (1, 1, 1)))
        for i in range(8):
            items.append((f"Casa_Andina_{i+1:02d}", (-38.5 + i * 11.0, 10.0, 0.0), (0, 0, -16), (1, 1, 1)))
        _render_catalog_sheet(
            "08_hoja_casas.png", items,
            cam_loc=(0.0, -86.0, 35.0), cam_target=(0.0, 1.5, 5.5),
            cam_lens=34.0, floor_center=(0, 2), floor_size=(260, 180), samples=16
        )

    if want("09"):
        # 6 edificios modernos
        items = []
        for i in range(6):
            items.append((f"Edificio_Moderno_{i+1:02d}", (-40.0 + i * 16.0, 0.0, 0.0), (0, 0, -18), (1, 1, 1)))
        _render_catalog_sheet(
            "09_hoja_edificios.png", items,
            cam_loc=(0.0, -98.0, 28.0), cam_target=(0.0, 0.0, 10.0),
            cam_lens=32.0, floor_center=(0, 4), floor_size=(280, 180), samples=16
        )

    if want("10"):
        # Mobiliario, Pileta, Letras HUANCAYO, Arco, Parcela, Faroles, Tachos y 3 Vehículos
        items = [
            # Fila trasera: piezas grandes (Letras HUANCAYO mirando al frente -Y, Pileta, Arco)
            ("Letras_HUANCAYO",      ( -7.5, 13.0, 0.0), (0, 0, 45.0), (1, 1, 1)),
            ("Pileta_Colonial",      ( 10.0, 11.5, 0.0), (0, 0, 0.0),  (1, 1, 1)),
            ("Arco_Mi_Parque_Wanka", ( 19.0, 11.5, 0.0), (0, 0, 0.0),  (1, 1, 1)),
            # Fila delantera: mobiliario medio + vehículos
            ("Parcela",              (-17.0, -3.5, 0.0), (0, 0, 0.0),  (1, 1, 1)),
            ("Banca_Parque",         (-12.5, -3.5, 0.0), (0, 0, -18),  (1, 1, 1)),
            ("Tachos_Reciclaje",     ( -8.5, -3.5, 0.0), (0, 0, -15),  (1, 1, 1)),
            ("Farol_Parque",         ( -4.2, -3.5, 0.0), (0, 0, 0.0),  (1, 1, 1)),
            ("Farola_Avenida",       (  0.0, -3.5, 0.0), (0, 0, 35.0), (1, 1, 1)),
            ("Vehiculo_Auto",        (  5.2, -3.5, 0.0), (0, 0, -35),  (1, 1, 1)),
            ("Vehiculo_Combi",       ( 10.5, -3.5, 0.0), (0, 0, -35),  (1, 1, 1)),
            ("Vehiculo_Mototaxi",    ( 15.2, -3.5, 0.0), (0, 0, -35),  (1, 1, 1)),
        ]
        _render_catalog_sheet(
            "10_hoja_mobiliario_letras.png", items,
            cam_loc=(1.0, -37.0, 14.0), cam_target=(1.0, 4.0, 2.2),
            cam_lens=33.0, floor_center=(0, 4), floor_size=(180, 140), samples=16
        )

    if want("11"):
        # Hoja de árboles: 8 especies × 5 etapas = 40 modelos ordenadas por altura (bajas adelante, altas atrás)
        # 4 filas × 2 bloques (izq/der) para 0 solapamiento y silueta nítida de los 40 árboles!
        ordered_pairs = [
            ("cantuta",    "tara"),        # fila 0 (adelante, más bajas)
            ("quenua",     "chachacomo"),  # fila 1
            ("quishuar",   "molle"),       # fila 2
            ("aliso",      "puya"),        # fila 3 (atrás, más altas: 9-10 m)
        ]
        stage_offsets = [0.0, 3.0, 6.8, 11.6, 17.4]
        row_ys = [-17.0, -5.5, 6.0, 17.5]
        items = []
        for row_idx, (sp_l, sp_r) in enumerate(ordered_pairs):
            y = row_ys[row_idx]
            for st, dx in enumerate(stage_offsets):
                items.append((f"{sp_l}_{st}", (-23.0 + dx, y, 0.0), (0, 0, 0.0), (1, 1, 1)))
                items.append((f"{sp_r}_{st}", (  5.0 + dx, y, 0.0), (0, 0, 0.0), (1, 1, 1)))
        _render_catalog_sheet(
            "11_hoja_arboles.png", items,
            cam_loc=(0.0, -64.0, 46.0), cam_target=(0.0, 1.0, 2.5),
            cam_lens=35.0, floor_center=(0, 0), floor_size=(220, 160), samples=16
        )

    if want("12"):
        # Hoja de vegetación (12 variantes en 2 filas compactas)
        veg_row1 = ["Arbusto_01", "Arbusto_02", "Seto_01", "Seto_02", "Macizo_Flores_01", "Macizo_Flores_02"]
        veg_row2 = ["Macizo_Flores_03", "Mata_Ichu_01", "Mata_Ichu_02", "Roca_Decorativa_01", "Roca_Decorativa_02", "Arbol_Calle_01"]
        items = []
        for i, vn in enumerate(veg_row1):
            items.append((vn, (-8.5 + i * 3.4, -2.5, 0.0), (0, 0, -15), (1, 1, 1)))
        for i, vn in enumerate(veg_row2):
            items.append((vn, (-8.5 + i * 3.4,  2.8, 0.0), (0, 0, -15), (1, 1, 1)))
        _render_catalog_sheet(
            "12_hoja_vegetacion.png", items,
            cam_loc=(0.0, -23.0, 9.0), cam_target=(0.0, 0.5, 1.4),
            cam_lens=34.0, floor_center=(0, 0), floor_size=(100, 100), samples=16
        )

    if want("13"):
        _render_wireframe_view(cams["Cam_13_Wireframe"], "13_wireframe.png", samples=14)

    # Restaurar iluminación de Día y cámara principal antes de guardar el .blend
    apply_lighting_mode("dia")
    bpy.context.scene.camera = cams["Cam_01_Aerea_Dia"]


if __name__ == "__main__":
    only = None
    if "--" in sys.argv:
        idx = sys.argv.index("--")
        extra = sys.argv[idx + 1:]
        if extra:
            only = set(extra)

    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    render_all(only_list=only)
    save_blend()
    if only is None:
        update_progreso(10)
    print("[FASE 10] COMPLETADA.")
