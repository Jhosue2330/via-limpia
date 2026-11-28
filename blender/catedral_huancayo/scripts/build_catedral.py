"""
Master Build, Production QA Audit & Multi-View Verification Render Script
for the Catedral de Huancayo (Peru) 3D Production Asset.

Run headless:
    blender -b --python /home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/scripts/build_catedral.py
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REF_DIR = os.path.join(PROJECT_DIR, "references")
RENDER_DIR = os.path.join(PROJECT_DIR, "renders")
BLEND_PATH = os.path.join(PROJECT_DIR, "catedral_huancayo.blend")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import create_all_materials
from build_facade_and_towers import build_facade_and_towers
from build_nave_and_dome import build_nave_and_dome
from build_ornaments_and_scene import (
    build_ornaments,
    setup_reference_empties,
    setup_cameras_lights_and_ground,
)


def make_collection(name, parent_col):
    col = bpy.data.collections.new(name)
    parent_col.children.link(col)
    return col


def setup_scene_standards():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Metric real-world units (Meters, Scale 1.0)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    # Cycles photorealistic render defaults (CPU, AgX color management)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # AgX color management (modern Blender 4/5 standard)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -1.00

    return scene


def setup_outliner():
    root_scene_col = bpy.context.scene.collection
    c_master = make_collection("Catedral_Huancayo", root_scene_col)

    cols = {
        "Catedral_Huancayo": c_master,
        "00_Referencias": make_collection("00_Referencias", c_master),
        "01_Estructura": make_collection("01_Estructura", c_master),
        "02_Escena_Render": make_collection("02_Escena_Render", c_master),
    }
    cols["Fachada_Principal"] = make_collection("Fachada_Principal", cols["01_Estructura"])
    cols["Torres"] = make_collection("Torres", cols["01_Estructura"])
    cols["Nave_y_Crucero"] = make_collection("Nave_y_Crucero", cols["01_Estructura"])
    cols["Cupula_Central"] = make_collection("Cupula_Central", cols["01_Estructura"])
    cols["Detalles_Ornamento"] = make_collection("Detalles_Ornamento", cols["01_Estructura"])
    cols["Camaras"] = make_collection("Camaras", cols["02_Escena_Render"])
    cols["Luces"] = make_collection("Luces", cols["02_Escena_Render"])

    # Catedral_Root Empty at (0, 0, 0) = Center of base of main facade
    root_empty = bpy.data.objects.new("Catedral_Root", None)
    root_empty.empty_display_type = "PLAIN_AXES"
    root_empty.empty_display_size = 4.0
    root_empty.location = (0.0, 0.0, 0.0)
    root_empty.scale = (1.0, 1.0, 1.0)
    cols["01_Estructura"].objects.link(root_empty)

    return cols, root_empty


def run_qa_audit(root_empty):
    """Comprehensive topology, scale, UV, modifier, and real-world dimension audit."""
    print("\n" + "=" * 88)
    print("PRODUCTION QA AUDIT - CATEDRAL DE HUANCAYO")
    print("=" * 88)

    scene = bpy.context.scene
    print(f"Units: {scene.unit_settings.system} | Length: {scene.unit_settings.length_unit} | Scale: {scene.unit_settings.scale_length}")
    print(f"Root Pivot ({root_empty.name}): {tuple(round(v, 4) for v in root_empty.location)}")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_base_f = total_base_q = total_base_t = total_base_n = 0
    total_eval_f = total_eval_q = total_eval_t = total_eval_n = 0
    bb_min = Vector((1e9, 1e9, 1e9))
    bb_max = Vector((-1e9, -1e9, -1e9))
    scale_issues = []
    uv_issues = []

    arch_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == root_empty]
    for obj in sorted(arch_objs, key=lambda o: o.name):
        me = obj.data
        bq = sum(1 for p in me.polygons if len(p.vertices) == 4)
        bt = sum(1 for p in me.polygons if len(p.vertices) == 3)
        bn = sum(1 for p in me.polygons if len(p.vertices) > 4)
        bf = len(me.polygons)
        total_base_f += bf
        total_base_q += bq
        total_base_t += bt
        total_base_n += bn

        if any(abs(s - 1.0) > 1e-4 for s in obj.scale):
            scale_issues.append((obj.name, tuple(obj.scale)))
        if len(me.uv_layers) == 0:
            uv_issues.append(obj.name)

        # Evaluated mesh (viewport subsurf level)
        obj_eval = obj.evaluated_get(depsgraph)
        me_eval = obj_eval.to_mesh()
        eq = sum(1 for p in me_eval.polygons if len(p.vertices) == 4)
        et = sum(1 for p in me_eval.polygons if len(p.vertices) == 3)
        en = sum(1 for p in me_eval.polygons if len(p.vertices) > 4)
        ef = len(me_eval.polygons)
        total_eval_f += ef
        total_eval_q += eq
        total_eval_t += et
        total_eval_n += en

        mat_w = obj_eval.matrix_world
        for v in me_eval.vertices:
            wp = mat_w @ v.co
            bb_min.x = min(bb_min.x, wp.x)
            bb_min.y = min(bb_min.y, wp.y)
            bb_min.z = min(bb_min.z, wp.z)
            bb_max.x = max(bb_max.x, wp.x)
            bb_max.y = max(bb_max.y, wp.y)
            bb_max.z = max(bb_max.z, wp.z)

        mods = ",".join(m.type for m in obj.modifiers)
        print(f"  {obj.name:<34s} | base={bf:5d} (Q:{100*bq/max(1,bf):5.1f}%, N:{bn}) | eval={ef:6d} (Q:{100*eq/max(1,ef):5.1f}%, N:{en}) | [{mods}]")
        obj_eval.to_mesh_clear()

    dims = bb_max - bb_min
    print("-" * 88)
    print(f"TOTAL BASE MESH : {total_base_f:7d} faces | Quads: {total_base_q:7d} ({100*total_base_q/max(1,total_base_f):6.2f}%) | Tris: {total_base_t:5d} | N-gons: {total_base_n}")
    print(f"TOTAL EVAL MESH : {total_eval_f:7d} faces | Quads: {total_eval_q:7d} ({100*total_eval_q/max(1,total_eval_f):6.2f}%) | Tris: {total_eval_t:5d} | N-gons: {total_eval_n}")
    print(f"WORLD BBOX MIN  : ({bb_min.x:.2f}, {bb_min.y:.2f}, {bb_min.z:.2f}) m")
    print(f"WORLD BBOX MAX  : ({bb_max.x:.2f}, {bb_max.y:.2f}, {bb_max.z:.2f}) m")
    print(f"DIMENSIONS (W×L×H): {dims.x:.2f} m (X) × {dims.y:.2f} m (Y) × {dims.z:.2f} m (Z)")
    print(f"Scale Issues    : {len(scale_issues)} {scale_issues}")
    print(f"Missing UVs     : {len(uv_issues)} {uv_issues}")
    print("=" * 88 + "\n")


def render_verification_views(cams, ground, render_samples=32, res=(960, 540), views=None):
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.cycles.samples = render_samples

    all_views = [
        ("01_ortho_front.png",      cams["front_ortho"],  (900, 900),  True),
        ("02_ortho_side.png",       cams["side_ortho"],   (1200, 750), True),
        ("03_ortho_back.png",       cams["back_ortho"],   (900, 900),  True),
        ("04_ortho_top.png",        cams["top_ortho"],    (960, 960),  True),
        ("05_hero_perspective.png", cams["hero"],         res,         False),
        ("06_aerial_perspective.png", cams["aerial"],     res,         False),
        ("07_detail_facade.png",    cams["detail_facade"], res,        False),
        ("08_detail_dome.png",      cams["detail_dome"],  res,         False),
    ]
    if views is not None:
        all_views = [v for v in all_views if v[0] in views]

    for fname, cam, (rx, ry), is_ortho in all_views:
        scene.camera = cam
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        # Hide plaza ground on orthographic blueprint comparisons so silhouette is crystal clear
        ground.hide_render = is_ortho
        scene.render.film_transparent = False
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        print(f"Rendering {fname} ({rx}x{ry}, {render_samples} samples)...")
        bpy.ops.render.render(write_still=True)

    # Restore default hero camera & ground visible in saved .blend
    ground.hide_render = False
    scene.camera = cams["hero"]
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.cycles.samples = 96


def setup_viewport_for_color():
    """Configures 3D viewports so opening the .blend shows full color & clean framing immediately."""
    from mathutils import Euler
    # Aim 3D viewport nicely at the 3/4 front-right view of the entire cathedral
    view_rot = Euler((math.radians(72.0), 0.0, math.radians(38.0)), "XYZ").to_quaternion()
    for ws in bpy.data.workspaces:
        for scr in ws.screens:
            for area in scr.areas:
                if area.type == "VIEW_3D":
                    sp = area.spaces.active
                    sp.clip_start = 0.2
                    sp.clip_end = 2000.0
                    sp.shading.color_type = "MATERIAL"
                    sp.shading.show_cavity = True
                    if ws.name in ("Layout", "Shading", "Rendering"):
                        sp.shading.type = "MATERIAL"
                        sp.shading.use_scene_lights = True
                        sp.shading.use_scene_world = False
                    if sp.region_3d is not None:
                        sp.region_3d.view_perspective = "PERSP"
                        sp.region_3d.view_location = Vector((0.0, 22.0, 16.5))
                        sp.region_3d.view_distance = 82.0
                        sp.region_3d.view_rotation = view_rot


def main():
    scene = setup_scene_standards()
    collections, root_empty = setup_outliner()

    mats_dict = create_all_materials()
    mat_list = [
        mats_dict["ashlar"],      # 0
        mats_dict["trim"],        # 1
        mats_dict["stucco"],      # 2
        mats_dict["socle"],       # 3
        mats_dict["terracotta"],  # 4
        mats_dict["tower_dome"],  # 5
        mats_dict["wood"],        # 6
        mats_dict["bronze"],      # 7
        mats_dict["iron"],        # 8
        mats_dict["glass"],       # 9
        mats_dict["clock_dial"],  # 10
        mats_dict["plaza"],       # 11
    ]

    print("\n--- Phase 2: Building Main Facade & Twin Towers ---")
    build_facade_and_towers(collections, root_empty, mat_list)

    print("\n--- Phase 3: Building Nave, Transept, Apse, Annexes & Central Dome ---")
    build_nave_and_dome(collections, root_empty, mat_list)

    print("\n--- Phase 4: Building Ornaments, Crosses, Reference Empties & Scene ---")
    build_ornaments(collections, root_empty, mat_list)
    setup_reference_empties(collections, REF_DIR)
    cams, ground = setup_cameras_lights_and_ground(collections, mat_list)

    setup_viewport_for_color()
    run_qa_audit(root_empty)

    # Pack reference images into the .blend file & save cleanly
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print(f"[INFO] pack_all note: {e}")

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved production .blend: {BLEND_PATH}")

    # Render fast visual verification views if requested (default: render all 8)
    do_render = os.environ.get("SKIP_RENDER", "0") != "1"
    if do_render:
        samples = int(os.environ.get("RENDER_SAMPLES", "24"))
        render_verification_views(cams, ground, render_samples=samples, res=(1024, 640))


if __name__ == "__main__":
    main()
