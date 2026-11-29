"""Fase 9: Iluminación completa de Día, Atardecer y Noche + exportación de iluminacion.json."""
import json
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
    LIGHTING_JSON,
    PARK_LAMP_RADIUS,
    PARK_LAMP_ANGLES,
    PARK_LAMP_BULB_Z,
    AVE_LAMP_RADIUS,
    AVE_LAMP_ANGLES,
    LETTERS_RADIUS,
    LETTERS_ANGLE_CENTER,
    MAT_VIDRIO_VENTANA,
    MAT_FOCO,
    MAT_LETRAS_LUZ,
    polar_to_xy,
)
from geo_core import (
    ensure_collections,
    clear_collection_objects,
    link_to_collection,
    save_blend,
    update_progreso,
)


# Parámetros maestros de los 3 esquemas (se sincronizan exactamente con Blender y iluminacion.json)
LIGHTING_PRESETS = {
    "dia": {
        "descripcion": "Mañana andina luminosa de Huancayo (3,259 msnm) con cielo azul profundo y sombras nítidas",
        "sol": {
            "color_rgb": [1.0, 0.96, 0.88],
            "intensidad_w_m2": 4.8,
            "elevacion_deg": 42.0,
            "azimut_deg": 130.0,
            "angulo_disco_deg": 0.65,
        },
        "cielo": {
            "color_arriba_rgb": [0.055, 0.240, 0.720],
            "color_medio_rgb": [0.240, 0.540, 0.900],
            "color_horizonte_rgb": [0.660, 0.820, 0.960],
            "intensidad_ambiental": 1.15,
            "estrellas": False,
        },
        "niebla": {
            "color_rgb": [0.68, 0.80, 0.94],
            "inicio_m": 150.0,
            "fin_m": 420.0,
            "densidad": 0.0012,
        },
        "emisivos": {
            "faroles_color_rgb": [1.0, 0.85, 0.52],
            "faroles_emision": 0.4,
            "faroles_luz_w": 0.0,
            "ventanas_color_rgb": [1.0, 0.78, 0.44],
            "ventanas_emision": 0.0,
            "letras_color_rgb": [1.0, 0.90, 0.62],
            "letras_emision": 0.35,
            "catedral_uplights_w": 0.0,
        },
        "exposicion_ev": -0.25,
    },
    "atardecer": {
        "descripcion": "Atardecer andino cálido naranja/rosado con luces del parque comenzando a encenderse",
        "sol": {
            "color_rgb": [1.0, 0.56, 0.26],
            "intensidad_w_m2": 3.4,
            "elevacion_deg": 11.5,
            "azimut_deg": 252.0,
            "angulo_disco_deg": 1.4,
        },
        "cielo": {
            "color_arriba_rgb": [0.140, 0.160, 0.400],
            "color_medio_rgb": [0.760, 0.340, 0.420],
            "color_horizonte_rgb": [0.990, 0.500, 0.200],
            "intensidad_ambiental": 0.85,
            "estrellas": False,
        },
        "niebla": {
            "color_rgb": [0.92, 0.54, 0.36],
            "inicio_m": 120.0,
            "fin_m": 380.0,
            "densidad": 0.0020,
        },
        "emisivos": {
            "faroles_color_rgb": [1.0, 0.78, 0.38],
            "faroles_emision": 9.0,
            "faroles_luz_w": 240.0,
            "ventanas_color_rgb": [1.0, 0.76, 0.40],
            "ventanas_emision": 2.2,
            "letras_color_rgb": [1.0, 0.86, 0.50],
            "letras_emision": 5.5,
            "catedral_uplights_w": 6000.0,
        },
        "exposicion_ev": -0.15,
    },
    "noche": {
        "descripcion": "Noche estrellada andina con faroles, ventanas, letras HUANCAYO y Catedral iluminada",
        "sol": {
            "color_rgb": [0.48, 0.62, 0.95],
            "intensidad_w_m2": 0.25,
            "elevacion_deg": 38.0,
            "azimut_deg": 215.0,
            "angulo_disco_deg": 1.2,
            "nota": "Luz de luna suave azulada",
        },
        "cielo": {
            "color_arriba_rgb": [0.008, 0.015, 0.052],
            "color_medio_rgb": [0.018, 0.034, 0.095],
            "color_horizonte_rgb": [0.045, 0.072, 0.155],
            "intensidad_ambiental": 0.45,
            "estrellas": True,
        },
        "niebla": {
            "color_rgb": [0.03, 0.05, 0.11],
            "inicio_m": 110.0,
            "fin_m": 360.0,
            "densidad": 0.0022,
        },
        "emisivos": {
            "faroles_color_rgb": [1.0, 0.76, 0.36],
            "faroles_emision": 26.0,
            "faroles_luz_w": 950.0,
            "ventanas_color_rgb": [1.0, 0.76, 0.38],
            "ventanas_emision": 5.8,
            "letras_color_rgb": [1.0, 0.88, 0.54],
            "letras_emision": 14.0,
            "catedral_uplights_w": 28000.0,
        },
        "exposicion_ev": 0.45,
    },
}


def _build_world(mode_key: str):
    """Construye el datablock World procedural para 'dia', 'atardecer' o 'noche'."""
    cfg = LIGHTING_PRESETS[mode_key]["cielo"]
    wname = f"Mundo_{mode_key.capitalize()}"
    world = bpy.data.worlds.get(wname)
    if world is None:
        world = bpy.data.worlds.new(wname)
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (760, 0)

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (480, 0)
    bg.inputs["Strength"].default_value = cfg["intensidad_ambiental"]
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-620, 120)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Rampa vertical cielo: horizonte (z=0.0) -> medio (z=0.22) -> zenit (z=0.65)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-400, 140)
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.62
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-140, 180)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*cfg["color_horizonte_rgb"], 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*cfg["color_arriba_rgb"], 1.0)
    mid_el = ramp.color_ramp.elements.new(0.28)
    mid_el.color = (*cfg["color_medio_rgb"], 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    if cfg["estrellas"]:
        # Estrellas nítidas procedurales en el hemisferio superior del cielo nocturno
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.location = (-400, -180)
        vor.inputs["Scale"].default_value = 115.0
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])

        star_lt = nt.nodes.new("ShaderNodeMath")
        star_lt.operation = 'LESS_THAN'
        star_lt.location = (-160, -160)
        star_lt.inputs[1].default_value = 0.088
        nt.links.new(vor.outputs["Distance"], star_lt.inputs[0])

        # Solo sobre el horizonte (Z > 0.04)
        above = nt.nodes.new("ShaderNodeMath")
        above.operation = 'GREATER_THAN'
        above.location = (-160, -320)
        above.inputs[1].default_value = 0.04
        nt.links.new(sep.outputs["Z"], above.inputs[0])

        mask = nt.nodes.new("ShaderNodeMath")
        mask.operation = 'MULTIPLY'
        mask.location = (60, -220)
        nt.links.new(star_lt.outputs["Value"], mask.inputs[0])
        nt.links.new(above.outputs["Value"], mask.inputs[1])

        mix_s = nt.nodes.new("ShaderNodeMix")
        mix_s.data_type = 'RGBA'
        mix_s.location = (260, 40)
        mix_s.inputs["B"].default_value = (7.5, 8.2, 10.0, 1.0)
        nt.links.new(mask.outputs["Value"], mix_s.inputs["Factor"])
        nt.links.new(ramp.outputs["Color"], mix_s.inputs["A"])
        nt.links.new(mix_s.outputs["Result"], bg.inputs["Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    return world


def _sun_rotation_from_elev_az(elev_deg: float, azimut_deg: float):
    """Convierte elevación y azimut horario desde +Y (Norte) a rotación Euler para luz SUN."""
    # En Blender, una luz SUN sin rotar apunta hacia -Z (desde +Z arriba).
    # Rotar X por (90 - elev) inclina la dirección desde la cual viene el sol; rotar Z por -azimut la orienta.
    rx = math.radians(90.0 - elev_deg)
    rz = -math.radians(azimut_deg)
    return Euler((rx, 0.0, rz), 'XYZ')


def build_lighting_rig():
    """Crea el rig de iluminación reutilizable en `13_Iluminacion` y los 3 Worlds."""
    ensure_collections()
    col_name = "13_Iluminacion"
    clear_collection_objects(col_name)

    # Construir los 3 Worlds y marcar fake user para que se conserven siempre en parque_wanka.blend
    for m in ("dia", "atardecer", "noche"):
        w = _build_world(m)
        w.use_fake_user = True

    # 1. Sol / Luna principal
    sun_data = bpy.data.lights.new("Sol_Principal", type='SUN')
    sun_obj = bpy.data.objects.new("Sol_Principal", sun_data)
    sun_obj.location = (0.0, 0.0, 80.0)
    link_to_collection(sun_obj, col_name)

    # 2. Luces puntuales de los 8 Faroles del Parque (apagadas de día, encendidas en atardecer/noche)
    for i, a_deg in enumerate(PARK_LAMP_ANGLES, 1):
        lx, ly = polar_to_xy(PARK_LAMP_RADIUS, a_deg)
        ld = bpy.data.lights.new(f"Punto_Farol_Parque_{i:02d}", type='POINT')
        ld.shadow_soft_size = 0.35
        ld.color = (1.0, 0.78, 0.40)
        ld.energy = 0.0
        lo = bpy.data.objects.new(f"Punto_Farol_Parque_{i:02d}", ld)
        lo.location = (lx, ly, PARK_LAMP_BULB_Z + 0.05)
        link_to_collection(lo, col_name)

    # 3. Luces puntuales en farolas de avenida (cada 2a farola = 12 luces limpias y rápidas + foco emisivo en todas las 24!)
    for i, a_deg in enumerate(AVE_LAMP_ANGLES, 1):
        if i % 2 == 1:
            bx, by = polar_to_xy(AVE_LAMP_RADIUS - 1.68, a_deg)
            ld = bpy.data.lights.new(f"Punto_Farola_Avenida_{i:02d}", type='POINT')
            ld.shadow_soft_size = 0.45
            ld.color = (1.0, 0.80, 0.46)
            ld.energy = 0.0
            lo = bpy.data.objects.new(f"Punto_Farola_Avenida_{i:02d}", ld)
            lo.location = (bx, by, 7.10)
            link_to_collection(lo, col_name)

    # 4. Reflectores arquitectónicos nocturnos para la Catedral de Huancayo (apuntando exactamente a fachada y cúpula!)
    cat_lights = [
        # (name, loc, target)
        ("Luz_Catedral_Fachada_Izq", (-13.0, 74.0, 3.5), ( -7.5, 92.0, 15.0)),
        ("Luz_Catedral_Fachada_Der", ( 13.0, 74.0, 3.5), (  7.5, 92.0, 15.0)),
        ("Luz_Catedral_Central",     (  0.0, 72.0, 4.0), (  0.0, 92.0, 13.5)),
        ("Luz_Catedral_Cupula",      (  0.0, 98.0, 36.0), ( 0.0, 102.0, 22.0)),
    ]
    for lname, loc, target in cat_lights:
        ld = bpy.data.lights.new(lname, type='AREA')
        ld.shape = 'RECTANGLE'
        ld.size = 11.0
        ld.size_y = 6.5
        ld.color = (1.0, 0.80, 0.48)
        ld.energy = 0.0
        lo = bpy.data.objects.new(lname, ld)
        lo.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_to_collection(lo, col_name)

    # 5. Luz cálida rasante de apoyo para las Letras HUANCAYO y Pileta de noche
    lx, ly = polar_to_xy(LETTERS_RADIUS - 3.5, LETTERS_ANGLE_CENTER)
    ld_let = bpy.data.lights.new("Luz_Acento_Letras", type='POINT')
    ld_let.shadow_soft_size = 1.8
    ld_let.color = (1.0, 0.86, 0.54)
    ld_let.energy = 0.0
    lo_let = bpy.data.objects.new("Luz_Acento_Letras", ld_let)
    lo_let.location = (lx, ly, 2.8)
    link_to_collection(lo_let, col_name)

    ld_pil = bpy.data.lights.new("Luz_Acento_Pileta", type='POINT')
    ld_pil.shadow_soft_size = 1.2
    ld_pil.color = (0.72, 0.92, 1.0)
    ld_pil.energy = 0.0
    lo_pil = bpy.data.objects.new("Luz_Acento_Pileta", ld_pil)
    lo_pil.location = (0.0, 0.0, 2.4)
    link_to_collection(lo_pil, col_name)

    print("[FASE 9] Rig de iluminación construido en `13_Iluminacion`.")


def _set_mat_value(mat_name: str, node_name: str, val: float):
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node and hasattr(node, "outputs"):
        node.outputs[0].default_value = val


def apply_lighting_mode(mode_key: str):
    """Aplica instantáneamente la iluminación completa de 'dia', 'atardecer' o 'noche'."""
    cfg = LIGHTING_PRESETS[mode_key]
    scene = bpy.context.scene

    # World activo
    wname = f"Mundo_{mode_key.capitalize()}"
    world = bpy.data.worlds.get(wname)
    if world is None:
        world = _build_world(mode_key)
    scene.world = world

    # Sol / Luna
    sun_obj = bpy.data.objects.get("Sol_Principal")
    if sun_obj and sun_obj.type == 'LIGHT':
        s = cfg["sol"]
        sun_obj.data.color = tuple(s["color_rgb"])
        sun_obj.data.energy = s["intensidad_w_m2"]
        sun_obj.data.angle = math.radians(s["angulo_disco_deg"])
        sun_obj.rotation_euler = _sun_rotation_from_elev_az(s["elevacion_deg"], s["azimut_deg"])

    # Luces artificiales (faroles, avenida, Catedral, acentos)
    em = cfg["emisivos"]
    for obj in bpy.data.objects:
        if obj.type != 'LIGHT':
            continue
        if obj.name.startswith("Punto_Farol_Parque_"):
            obj.data.energy = em["faroles_luz_w"]
            obj.data.color = tuple(em["faroles_color_rgb"])
        elif obj.name.startswith("Punto_Farola_Avenida_"):
            obj.data.energy = em["faroles_luz_w"] * 1.65
            obj.data.color = tuple(em["faroles_color_rgb"])
        elif obj.name.startswith("Luz_Catedral_"):
            obj.data.energy = em["catedral_uplights_w"]
        elif obj.name == "Luz_Acento_Letras":
            obj.data.energy = 1200.0 if mode_key == "noche" else (300.0 if mode_key == "atardecer" else 0.0)
        elif obj.name == "Luz_Acento_Pileta":
            obj.data.energy = 450.0 if mode_key == "noche" else (120.0 if mode_key == "atardecer" else 0.0)

    # Materiales especiales emisivos
    _set_mat_value(MAT_VIDRIO_VENTANA, "Emision_Noche", em["ventanas_emision"])
    _set_mat_value(MAT_FOCO, "Emision_Foco", em["faroles_emision"])
    _set_mat_value(MAT_LETRAS_LUZ, "Emision_Letras", em["letras_emision"])

    # Ajustar emisión suave de nubes según hora del día (brillantes de día, doradas al atardecer, apagadas de noche)
    mat_nubes = bpy.data.materials.get("Mat_Nubes")
    if mat_nubes and mat_nubes.use_nodes:
        bsdf_n = mat_nubes.node_tree.nodes.get("Principled BSDF")
        if bsdf_n:
            if mode_key == "dia":
                bsdf_n.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
                bsdf_n.inputs["Emission Strength"].default_value = 0.22
            elif mode_key == "atardecer":
                bsdf_n.inputs["Emission Color"].default_value = (1.0, 0.58, 0.36, 1.0)
                bsdf_n.inputs["Emission Strength"].default_value = 0.20
            else:
                bsdf_n.inputs["Emission Color"].default_value = (0.12, 0.16, 0.28, 1.0)
                bsdf_n.inputs["Emission Strength"].default_value = 0.02

    # Gestión de color AgX cinematográfico y exposición
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = cfg["exposicion_ev"]
    print(f"[ILUMINACION] Aplicado modo '{mode_key}' (EV={cfg['exposicion_ev']}).")


def export_lighting_json():
    with open(LIGHTING_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "proyecto": "Mi Parque Wanka — Huancayo, Perú",
                "altitud_ref_m": 3259,
                "modos": LIGHTING_PRESETS,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"[FASE 9] Exportado: {LIGHTING_JSON}")


if __name__ == "__main__":
    mode_arg = "dia"
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra and extra[0] in LIGHTING_PRESETS:
            mode_arg = extra[0]
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    build_lighting_rig()
    export_lighting_json()
    apply_lighting_mode(mode_arg)
    save_blend()
    update_progreso(9)
    print(f"[FASE 9] COMPLETADA (modo activo: {mode_arg}).")
