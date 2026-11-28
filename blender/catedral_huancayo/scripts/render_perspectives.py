"""
Renders the 4 photorealistic perspective & architectural close-up views
of the Catedral de Huancayo directly from catedral_huancayo.blend.
"""
import os
import time
import bpy

BLEND_PATH = "/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/catedral_huancayo.blend"
RENDER_DIR = "/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/renders"


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(os.environ.get("RENDER_SAMPLES", "32"))
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    ground = bpy.data.objects.get("Plaza_Base_Ground")
    if ground:
        ground.hide_render = False

    views = [
        ("05_hero_perspective.png",   "Cam_Perspectiva_Principal", (1280, 800)),
        ("06_aerial_perspective.png", "Cam_Perspectiva_Aerea",     (1280, 800)),
        ("07_detail_facade.png",      "Cam_Detalle_Fachada",       (1120, 760)),
        ("08_detail_dome.png",        "Cam_Detalle_Cupula",        (1120, 760)),
    ]

    for fname, cname, (rx, ry) in views:
        t0 = time.time()
        scene.camera = bpy.data.objects[cname]
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {fname} in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
