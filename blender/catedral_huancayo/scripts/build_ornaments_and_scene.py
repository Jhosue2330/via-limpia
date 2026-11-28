"""
Phase 4 & Scene Assembly:
- Separate ornamental objects (4 crosses + dentil moldings + ceramic roof ridge caps)
  in `Detalles_Ornamento`
- Calibrated Orthographic Reference Empties in `00_Referencias` (packed in .blend)
- Production Cameras (`Camaras`) & Physical Andean Daylight (`Luces`)
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

from geo_utils import (
    add_box,
    add_cylinder_quad,
    add_latin_cross,
    finalize_mesh,
)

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
M_PLAZA = 11


def build_ornaments(collections, root_empty, mat_list):
    """Creates all Phase 4 ornamental meshes as clean separate objects."""
    col_orn = collections["Detalles_Ornamento"]
    objs = {}

    # 1. Left Tower Cross (Z = 34.10 .. 37.60 m -> total tower height = 37.60 m!)
    bm = bmesh.new()
    add_latin_cross(bm, cx=-12.0, cy=4.25, z_base=34.10,
                    total_h=3.50, arm_w=2.10, thickness=0.14,
                    facing='-Y', mat_idx=M_IRON, pedestal=True)
    objs["Cruz_Torre_Izq_Geo"] = finalize_mesh(
        bm, "Cruz_Torre_Izq_Geo", col_orn, parent=root_empty,
        materials=mat_list, bevel_width=0.008, subsurf_levels=(1, 2)
    )

    # 2. Right Tower Cross (Z = 34.10 .. 37.60 m)
    bm = bmesh.new()
    add_latin_cross(bm, cx=+12.0, cy=4.25, z_base=34.10,
                    total_h=3.50, arm_w=2.10, thickness=0.14,
                    facing='-Y', mat_idx=M_IRON, pedestal=True)
    objs["Cruz_Torre_Der_Geo"] = finalize_mesh(
        bm, "Cruz_Torre_Der_Geo", col_orn, parent=root_empty,
        materials=mat_list, bevel_width=0.008, subsurf_levels=(1, 2)
    )

    # 3. Central Facade Stone Cross (Z = 21.48 .. 23.85 m)
    bm = bmesh.new()
    add_latin_cross(bm, cx=0.0, cy=1.45, z_base=21.48,
                    total_h=2.40, arm_w=1.48, thickness=0.28,
                    facing='-Y', mat_idx=M_ASHLAR, pedestal=True)
    objs["Cruz_Fachada_Geo"] = finalize_mesh(
        bm, "Cruz_Fachada_Geo", col_orn, parent=root_empty,
        materials=mat_list, bevel_width=0.012, subsurf_levels=(1, 2)
    )

    # 4. Central Dome Lantern Cross (Z = 34.20 .. 36.65 m)
    bm = bmesh.new()
    add_latin_cross(bm, cx=0.0, cy=43.50, z_base=34.20,
                    total_h=2.45, arm_w=1.48, thickness=0.12,
                    facing='-Y', mat_idx=M_IRON, pedestal=True)
    objs["Cruz_Cupula_Geo"] = finalize_mesh(
        bm, "Cruz_Cupula_Geo", col_orn, parent=root_empty,
        materials=mat_list, bevel_width=0.008, subsurf_levels=(1, 2)
    )

    # 5. Molduras_y_Remates_Geo: Classical Dentils + Ceramic Roof Ridge Caps + Corner Urns
    bm = bmesh.new()

    # 5a. Classical Dentil Course under Main Entablature Cornice (Z = 15.42 .. 15.66 m)
    # Front of both towers & central facade
    for tx in (-12.0, +12.0):
        # Front & Back tower dentils
        for y_d, sgn in [(-0.48, -1), (8.98, 1)]:
            ya = y_d - 0.16 if sgn < 0 else y_d
            yb = y_d if sgn < 0 else y_d + 0.16
            x = tx - 4.10
            while x <= tx + 4.05:
                add_box(bm, x, x + 0.22, ya, yb, 15.42, 15.66, mat_idx=M_TRIM)
                x += 0.44
        # Left & Right tower dentils
        for x_d, sgn in [(tx - 4.68, -1), (tx + 4.68, 1)]:
            xa = x_d - 0.16 if sgn < 0 else x_d
            xb = x_d if sgn < 0 else x_d + 0.16
            y = 0.15
            while y <= 8.20:
                add_box(bm, xa, xb, y, y + 0.22, 15.42, 15.66, mat_idx=M_TRIM)
                y += 0.44

    # Central facade dentils (side bays at Y = 0.42, central risalit at Y = -0.03)
    for x0_d, x1_d, y_d in [(-7.80, -3.60, 0.42), (3.60, 7.80, 0.42), (-3.50, 3.50, -0.03)]:
        x = x0_d
        while x <= x1_d - 0.20:
            add_box(bm, x, x + 0.22, y_d - 0.16, y_d, 15.42, 15.66, mat_idx=M_TRIM)
            x += 0.44

    # 5b. Ceramic Roof Ridge Caps (Cumbrera de Teja) on Nave, Transept & Apse
    # Nave ridge (X = 0, Y = 2.25 .. 36.20, Z = 17.22 .. 17.44)
    add_box(bm, -0.22, 0.22, 2.25, 36.20, 17.16, 17.44, mat_idx=M_TERRA, subdiv_y=12)
    # Transept ridge (Y = 43.50, X = -16.40 .. +16.40, Z = 17.50 .. 17.78)
    add_box(bm, -16.40, -7.20, 43.28, 43.72, 17.48, 17.76, mat_idx=M_TERRA, subdiv_x=4)
    add_box(bm, 7.20, 16.40, 43.28, 43.72, 17.48, 17.76, mat_idx=M_TERRA, subdiv_x=4)
    # Apse ridge (X = 0, Y = 50.80 .. 58.20, Z = 17.16 .. 17.44)
    add_box(bm, -0.22, 0.22, 50.80, 58.20, 17.14, 17.42, mat_idx=M_TERRA, subdiv_y=4)
    # Left Wing ridge (Y = 33.70, X = -22.70 .. -9.00, Z = 12.10 .. 12.34)
    add_box(bm, -22.70, -9.00, 33.52, 33.88, 12.08, 12.34, mat_idx=M_TERRA, subdiv_x=6)

    # 5c. Decorative Finial Balls on the 8 Tower Belfry Corner Acroteria Piers!
    for tx in (-12.0, +12.0):
        for sx in (-1, 1):
            for sy in (-1, 1):
                ax = tx + sx * (3.70 - 0.28)
                ay = 4.25 + sy * (3.70 - 0.28)
                add_cylinder_quad(bm, ax, ay, 29.70, 29.96, 0.26, 0.18, n_seg=12, mat_idx=M_TRIM, cap_top=True)
                add_cylinder_quad(bm, ax, ay, 29.96, 30.22, 0.22, 0.14, n_seg=12, mat_idx=M_TRIM, cap_top=True)

    objs["Molduras_y_Remates_Geo"] = finalize_mesh(
        bm, "Molduras_y_Remates_Geo", col_orn, parent=root_empty,
        materials=mat_list, bevel_width=0.01, subsurf_levels=(1, 1)
    )

    return objs


def setup_reference_empties(collections, ref_dir):
    """
    Sets up calibrated Orthographic Reference Image Empties in `00_Referencias`
    (hidden in renders, ready to toggle in Blender viewport for Phase 1 verification).
    """
    col_ref = collections["00_Referencias"]
    specs = [
        ("Ref_Frontal_Orto",   "crop_front.png", (0.0, 62.0, 18.8),  (math.radians(90), 0.0, 0.0),               38.5),
        ("Ref_Lateral_Orto",   "crop_side.png",  (-28.0, 29.0, 18.8),(math.radians(90), 0.0, math.radians(90)),  64.0),
        ("Ref_Posterior_Orto", "crop_back.png",  (0.0, -8.0, 18.8),  (math.radians(90), 0.0, math.radians(180)), 36.0),
        ("Ref_Superior_Orto",  "ref_top.jpg",    (0.0, 29.0, -0.05), (0.0, 0.0, 0.0),                            64.0),
    ]
    created = []
    for name, fname, loc, rot, size in specs:
        fpath = os.path.join(ref_dir, fname)
        if not os.path.exists(fpath):
            continue
        img = bpy.data.images.load(fpath, check_existing=True)
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "IMAGE"
        emp.data = img
        emp.empty_display_size = size
        emp.location = loc
        emp.rotation_euler = rot
        emp.use_empty_image_alpha = True
        emp.color = (1.0, 1.0, 1.0, 0.30)
        emp.hide_render = True
        col_ref.objects.link(emp)
        created.append(emp)

    # Hide reference collection in viewport by default so clean 3D mesh is unobstructed
    # (user can enable it in Outliner with 1 click!)
    col_ref.hide_viewport = True
    return created


def _create_camera(name, col, location, target, lens=35.0, ortho=False, ortho_scale=50.0):
    cam_data = bpy.data.cameras.new(name + "_Data")
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = 1000.0
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = location
    direction = Vector(target) - Vector(location)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    return cam


def setup_cameras_lights_and_ground(collections, mat_list):
    """Creates production cameras, Andean sunlight & sky, and ground plaza plane."""
    col_cam = collections["Camaras"]
    col_lux = collections["Luces"]
    col_env = collections["02_Escena_Render"]

    # Subtle architectural ground plaza (hidden/clean at Z = -0.02 m so Z=0 base sits flush)
    bm = bmesh.new()
    add_box(bm, -65.0, 65.0, -40.0, 95.0, -0.30, 0.00, mat_idx=M_PLAZA, subdiv_x=8, subdiv_y=8)
    ground = finalize_mesh(
        bm, "Plaza_Base_Ground", col_env, parent=None,
        materials=mat_list, bevel_width=None, subsurf_levels=None, weighted_normal=False, uv_scale=0.15
    )

    # Cameras
    cams = {}
    cams["hero"] = _create_camera(
        "Cam_Perspectiva_Principal", col_cam,
        location=(52.0, -54.0, 15.5), target=(-1.0, 18.0, 18.5), lens=34.0
    )
    cams["hero_left"] = _create_camera(
        "Cam_Perspectiva_Izquierda", col_cam,
        location=(-50.0, -52.0, 15.5), target=(1.0, 18.0, 18.5), lens=34.0
    )
    cams["aerial"] = _create_camera(
        "Cam_Perspectiva_Aerea", col_cam,
        location=(58.0, -30.0, 48.0), target=(0.0, 29.0, 14.0), lens=35.0
    )
    cams["front_ortho"] = _create_camera(
        "Cam_Frontal_Orto", col_cam,
        location=(0.0, -70.0, 19.0), target=(0.0, 0.0, 19.0), ortho=True, ortho_scale=46.0
    )
    cams["side_ortho"] = _create_camera(
        "Cam_Lateral_Orto", col_cam,
        location=(85.0, 29.0, 19.0), target=(0.0, 29.0, 19.0), ortho=True, ortho_scale=68.0
    )
    cams["back_ortho"] = _create_camera(
        "Cam_Posterior_Orto", col_cam,
        location=(0.0, 120.0, 19.0), target=(0.0, 58.0, 19.0), ortho=True, ortho_scale=46.0
    )
    cams["top_ortho"] = _create_camera(
        "Cam_Superior_Orto", col_cam,
        location=(0.0, 29.0, 110.0), target=(0.0, 29.0, 0.0), ortho=True, ortho_scale=68.0
    )
    cams["top_ortho"].rotation_euler = (0.0, 0.0, 0.0)
    cams["detail_facade"] = _create_camera(
        "Cam_Detalle_Fachada", col_cam,
        location=(15.0, -25.0, 12.0), target=(-1.5, 0.5, 11.5), lens=45.0
    )
    cams["detail_dome"] = _create_camera(
        "Cam_Detalle_Cupula", col_cam,
        location=(26.0, 16.0, 31.0), target=(0.0, 43.5, 26.0), lens=50.0
    )

    bpy.context.scene.camera = cams["hero"]

    # Warm Raking Andean Sun Light (rich sculptural architectural shadows!)
    sun_data = bpy.data.lights.new("Sol_Principal_Data", type="SUN")
    sun_data.energy = 3.8
    sun_data.angle = math.radians(1.0)
    sun_data.color = (1.0, 0.93, 0.82)
    sun = bpy.data.objects.new("Sol_Principal", sun_data)
    sun.location = (35.0, -35.0, 55.0)
    sun.rotation_euler = (math.radians(52.0), math.radians(15.0), math.radians(-42.0))
    col_lux.objects.link(sun)

    # Physical Multiple-Scattering Sky World Shader (Blender 5.3 compatible!)
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("Mundo_Huancayo")
        bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False   # Use dedicated Sol_Principal for crisp, controllable archviz shadows
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(138.0)
    sky.altitude = 3259.0  # Real altitude of Huancayo, Peru (3,259 m above sea level!)
    if hasattr(sky, "air_density"):
        sky.air_density = 0.85
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 0.65
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 0.65
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    return cams, ground
