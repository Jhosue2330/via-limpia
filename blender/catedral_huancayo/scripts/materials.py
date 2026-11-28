"""
Procedural PBR architectural material library for the Catedral de Huancayo.
All shaders are built with Cycles/EEVEE compatible Principled BSDF nodes so the
.blend file renders photorealistically out of the box and stays UV-ready for
custom PBR image textures.
"""
import bpy


def _new_mat(name):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def _base_setup(mat):
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf, out


def create_ashlar_limestone(name="Mat_Piedra_Sillar_Huancayo",
                            color_a=(0.56, 0.50, 0.40, 1.0),
                            color_b=(0.43, 0.38, 0.30, 1.0),
                            mortar=(0.25, 0.22, 0.18, 1.0),
                            roughness=0.82, bump_strength=0.28):
    """Warm Huancayo dressed ashlar limestone blocks for main facade & towers."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-700, 0)
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    # Combine X+Y into horizontal coordinate so brick courses wrap cleanly on all 4 facades
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 150)
    nt.links.new(mapping.outputs["Vector"], sep.inputs["Vector"])

    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    add_xy.location = (-360, 220)
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-200, 180)
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-30, 200)
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = color_a
    brick.inputs["Color2"].default_value = color_b
    brick.inputs["Mortar"].default_value = mortar
    brick.inputs["Scale"].default_value = 1.35
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 0.95
    brick.inputs["Row Height"].default_value = 0.42
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Fine stone grain noise
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-320, -150)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.location = (120, 200)
    mix_col.inputs["Factor"].default_value = 0.16
    nt.links.new(brick.outputs["Color"], mix_col.inputs[6])
    nt.links.new(noise.outputs["Fac"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variation
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-40, -150)
    mr.inputs["To Min"].default_value = max(0.2, roughness - 0.10)
    mr.inputs["To Max"].default_value = min(0.98, roughness + 0.10)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Combined mortar + stone grain bump
    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.location = (0, -320)
    bump1.inputs["Strength"].default_value = bump_strength
    bump1.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.location = (130, -320)
    bump2.inputs["Strength"].default_value = 0.08
    bump2.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

    # Viewport Solid-mode display color (visible even outside Material Preview / Rendered)
    mat.diffuse_color = (
        0.5 * (color_a[0] + color_b[0]),
        0.5 * (color_a[1] + color_b[1]),
        0.5 * (color_a[2] + color_b[2]),
        1.0,
    )
    mat.roughness = roughness
    return mat


def create_carved_stone_trim(name="Mat_Piedra_Moldura_Blanca",
                             base_color=(0.73, 0.68, 0.59, 1.0),
                             roughness=0.72):
    """Lighter dressed limestone for pilasters, cornices, dome ribs, and moldings."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base_color[0]*0.90, base_color[1]*0.89, base_color[2]*0.87, 1.0)
    ramp.color_ramp.elements[1].color = base_color
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = base_color
    mat.roughness = roughness
    return mat


def create_stucco(name="Mat_Estuco_Marfil",
                  color_dark=(0.74, 0.70, 0.61, 1.0),
                  color_light=(0.85, 0.81, 0.72, 1.0),
                  roughness=0.85):
    """Warm colonial ivory lime plaster for nave, transept, apse, drum, and annexes."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = color_dark
    ramp.color_ramp.elements[1].color = color_light
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = color_light
    mat.roughness = roughness
    return mat


def create_terracotta_tiles(name="Mat_Teja_Terracota"):
    """Weathered Andean terracotta clay roof tiles for roofs and main dome gores."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = tc.outputs["UV"]

    # Procedural barrel-tile wave ridges + horizontal courses
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])

    wave_u = nt.nodes.new("ShaderNodeTexWave")
    wave_u.wave_type = "BANDS"
    wave_u.bands_direction = "X"
    wave_u.wave_profile = "SIN"
    wave_u.inputs["Scale"].default_value = 2.2
    wave_u.inputs["Distortion"].default_value = 0.35
    nt.links.new(uv, wave_u.inputs["Vector"])

    wave_v = nt.nodes.new("ShaderNodeTexWave")
    wave_v.wave_type = "BANDS"
    wave_v.bands_direction = "Y"
    wave_v.wave_profile = "SAW"
    wave_v.inputs["Scale"].default_value = 1.4
    wave_v.inputs["Distortion"].default_value = 0.2
    nt.links.new(uv, wave_v.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Combine waves for bump height
    math_add = nt.nodes.new("ShaderNodeMath")
    math_add.operation = "MULTIPLY_ADD"
    math_add.inputs[1].default_value = 0.65
    nt.links.new(wave_u.outputs["Fac"], math_add.inputs[0])
    nt.links.new(wave_v.outputs["Fac"], math_add.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.24, 0.11, 0.06, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.5)
    e_mid.color = (0.39, 0.18, 0.11, 1.0)
    ramp.color_ramp.elements[2].color = (0.50, 0.25, 0.15, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix_shade = nt.nodes.new("ShaderNodeMix")
    mix_shade.data_type = "RGBA"
    mix_shade.blend_type = "MULTIPLY"
    mix_shade.inputs["Factor"].default_value = 0.25
    nt.links.new(ramp.outputs["Color"], mix_shade.inputs[6])
    nt.links.new(wave_u.outputs["Fac"], mix_shade.inputs[7])
    nt.links.new(mix_shade.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.78

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(math_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.45, 0.21, 0.13, 1.0)
    mat.roughness = 0.78
    return mat


def create_tower_dome_plaster(name="Mat_Cupula_Torre_Gris"):
    """Weathered cool slate-grey plaster/lead finish for the two bell-tower domes."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.28, 0.30, 0.34, 1.0)
    ramp.color_ramp.elements[1].color = (0.44, 0.47, 0.51, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Metallic"].default_value = 0.08

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.38, 0.41, 0.46, 1.0)
    mat.roughness = 0.62
    return mat


def create_carved_wood(name="Mat_Madera_Tallada"):
    """Dark weathered colonial timber for cathedral portals and side doors."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 1.5, 6.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.16, 0.09, 0.05, 1.0)
    ramp.color_ramp.elements[1].color = (0.32, 0.19, 0.11, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.68

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (0.26, 0.15, 0.08, 1.0)
    mat.roughness = 0.68
    return mat


def create_metal(name, color, metallic=0.92, roughness=0.38):
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = color
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def create_glass(name="Mat_Vidrio_Vitral"):
    """Architectural dark leaded glass with crisp sky reflections."""
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)
    bsdf.inputs["Base Color"].default_value = (0.025, 0.038, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.6
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    mat.diffuse_color = (0.06, 0.09, 0.13, 1.0)
    mat.roughness = 0.10
    return mat


def create_clock_dial(name="Mat_Reloj_Esfera"):
    mat = _new_mat(name)
    nt, bsdf, _ = _base_setup(mat)
    bsdf.inputs["Base Color"].default_value = (0.93, 0.92, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    mat.diffuse_color = (0.95, 0.94, 0.90, 1.0)
    mat.roughness = 0.35
    return mat


def create_all_materials():
    """Returns ordered list and dict of all architectural materials."""
    mats = {
        "ashlar": create_ashlar_limestone("Mat_Piedra_Sillar_Huancayo"),
        "trim": create_carved_stone_trim("Mat_Piedra_Moldura_Blanca"),
        "stucco": create_stucco("Mat_Estuco_Marfil"),
        "socle": create_stucco(
            "Mat_Zocalo_Piedra_Oscura",
            color_dark=(0.30, 0.19, 0.13, 1.0),
            color_light=(0.40, 0.27, 0.19, 1.0),
            roughness=0.86,
        ),
        "terracotta": create_terracotta_tiles("Mat_Teja_Terracota"),
        "tower_dome": create_tower_dome_plaster("Mat_Cupula_Torre_Gris"),
        "wood": create_carved_wood("Mat_Madera_Tallada"),
        "bronze": create_metal("Mat_Bronce_Campana", (0.42, 0.31, 0.17, 1.0), metallic=0.90, roughness=0.40),
        "iron": create_metal("Mat_Hierro_Forjado", (0.11, 0.11, 0.12, 1.0), metallic=0.88, roughness=0.42),
        "glass": create_glass("Mat_Vidrio_Vitral"),
        "clock_dial": create_clock_dial("Mat_Reloj_Esfera"),
        "plaza": create_ashlar_limestone(
            "Mat_Plaza_Adoquin",
            color_a=(0.55, 0.53, 0.49, 1.0),
            color_b=(0.48, 0.46, 0.43, 1.0),
            mortar=(0.30, 0.29, 0.27, 1.0),
            roughness=0.88,
            bump_strength=0.14,
        ),
    }
    return mats
