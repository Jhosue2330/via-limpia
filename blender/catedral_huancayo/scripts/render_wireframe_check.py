"""
Renders clean clay + dark wireframe overlay views of the base Mid-Poly mesh
(and evaluated Subsurf mesh) using Blender's Wireframe shader node in Cycles
so quad topology and edge flow can be visually audited directly.
"""
import os
import bpy

BLEND_PATH = "/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/catedral_huancayo.blend"
RENDER_DIR = "/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/renders"


def make_wireframe_clay_material():
    mat = bpy.data.materials.new("Mat_Audit_Wireframe")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.75

    # Use Blender Freestyle for crisp quad-only edges (Cycles Wireframe node shows triangulated edges!)
    bsdf.inputs["Base Color"].default_value = (0.82, 0.80, 0.76, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def render_quad_wireframe():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.max_bounces = 2

    # Turn off Subsurf & Bevel temporarily to show the clean Mid-Poly base quad topology
    # (keeping Mirror, Array, Solidify active so the full structure is shown!)
    mat_clay = make_wireframe_clay_material()
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name != "Plaza_Base_Ground":
            for m in obj.modifiers:
                if m.type in ("SUBSURF", "BEVEL"):
                    m.show_render = False
            obj.data.materials.clear()
            obj.data.materials.append(mat_clay)

    # Enable Freestyle Edge Mark / Crease + Silhouette + Edge-face lines for pure-quad visualization!
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = 0.01  # draw ALL quad edges cleanly!
    ls = fs.linesets.new("QuadWire")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_edge_mark = False
    ls.linestyle.color = (0.08, 0.12, 0.18)
    ls.linestyle.thickness = 0.65

    os.makedirs(RENDER_DIR, exist_ok=True)
    for fname, cname, (rx, ry) in [
        ("09_wireframe_hero.png", "Cam_Perspectiva_Principal", (1024, 640)),
        ("10_wireframe_facade.png", "Cam_Detalle_Fachada", (960, 640)),
    ]:
        scene.camera = bpy.data.objects[cname]
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {fname}")


if __name__ == "__main__":
    render_quad_wireframe()
