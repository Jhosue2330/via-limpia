"""Biblioteca completa de materiales PBR procedurales para Mi Parque Wanka (Blender 5.3)."""
import bpy

from config import (
    MAT_VIDRIO_VENTANA,
    MAT_FOCO,
    MAT_AGUA,
    MAT_LETRAS_LUZ,
)


def _new_pbr_mat(name, base_rgba, roughness=0.65, metallic=0.0):
    """Crea o reinicia un material Principled BSDF con color de viewport sincronizado."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (650, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Colores de viewport para SOLID y MATERIAL
    mat.diffuse_color = base_rgba
    mat.roughness = roughness
    mat.metallic = metallic
    return mat, nt, bsdf, out


def _add_noise_pbr(name, col_a, col_b, scale=8.0, detail=6.0, roughness=0.72,
                   rough_var=0.12, metallic=0.0, bump_strength=0.18,
                   bump_scale=None, ao_strength=0.0):
    """Material procedural multi-escala con Noise + Bump en coordenadas de Objeto (optimizado para Cycles CPU)."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col_a, roughness=roughness, metallic=metallic)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-750, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-480, 160)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = min(detail, 5.0)
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = 'RGBA'
    mix_col.location = (-200, 180)
    mix_col.inputs["A"].default_value = col_a
    mix_col.inputs["B"].default_value = col_b
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    if rough_var > 0.005:
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (40, -40)
        mr.inputs["To Min"].default_value = max(0.05, roughness - rough_var)
        mr.inputs["To Max"].default_value = min(0.98, roughness + rough_var)
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.005:
        b_noise = noise
        if bump_scale is not None and abs(bump_scale - scale) > 1e-3:
            b_noise = nt.nodes.new("ShaderNodeTexNoise")
            b_noise.location = (-480, -180)
            b_noise.inputs["Scale"].default_value = bump_scale
            b_noise.inputs["Detail"].default_value = 8.0
            nt.links.new(tex_coord.outputs["Object"], b_noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (60, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(b_noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _add_brick_pbr(name, col1, col2, mortar_col, scale=2.6, mortar_size=0.025,
                   brick_w=0.45, row_h=0.18, roughness=0.78, bump_strength=0.35):
    """Material procedural de ladrillo o sillar de piedra con mortero y bump."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col1, roughness=roughness)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-800, 0)

    # Mezclar proyecciones X/Y/Z mediante vector rotado ligero o Object XY+Z
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-620, 80)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # X+Y como horizontal para que funcione en las 4 fachadas de una caja
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = 'ADD'
    add_xy.location = (-450, 140)
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb.location = (-300, 80)
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-100, 120)
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = col1
    brick.inputs["Color2"].default_value = col2
    brick.inputs["Mortar"].default_value = mortar_col
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Variación orgánica encima del ladrillo
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-300, -160)
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_dirty = nt.nodes.new("ShaderNodeMix")
    mix_dirty.data_type = 'RGBA'
    mix_dirty.blend_type = 'MULTIPLY'
    mix_dirty.location = (120, 140)
    mix_dirty.inputs["Factor"].default_value = 0.22
    nt.links.new(brick.outputs["Color"], mix_dirty.inputs["A"])
    nt.links.new(noise.outputs["Color"], mix_dirty.inputs["B"])
    nt.links.new(mix_dirty.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (120, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_wood_pbr(name, col_a, col_b, scale=4.0, roughness=0.58, bump_strength=0.16):
    """Madera procedural con vetas suaves."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col_a, roughness=roughness)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-720, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-540, 0)
    mapping.inputs["Scale"].default_value = (1.0, 5.5, 1.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-320, 100)
    wave.wave_type = 'BANDS'
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.location = (-60, 120)
    mix.inputs["A"].default_value = col_a
    mix.inputs["B"].default_value = col_b
    nt.links.new(wave.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_tile_roof_pbr(name, col1, col2, scale=4.2):
    """Tejas de arcilla andina con ondas acanaladas y variación cálida."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col1, roughness=0.68)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-500, 120)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 0.8
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -140)
    noise.inputs["Scale"].default_value = 2.5
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.location = (-160, 120)
    mix.inputs["A"].default_value = col1
    mix.inputs["B"].default_value = col2
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])

    # Oscurecer ligeramente los valles de las tejas
    mix_v = nt.nodes.new("ShaderNodeMix")
    mix_v.data_type = 'RGBA'
    mix_v.blend_type = 'MULTIPLY'
    mix_v.location = (80, 140)
    mix_v.inputs["Factor"].default_value = 0.30
    nt.links.new(mix.outputs["Result"], mix_v.inputs["A"])
    nt.links.new(wave.outputs["Color"], mix_v.inputs["B"])
    nt.links.new(mix_v.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (80, -140)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_wanka_textile_pbr(name, col_main, col_accent, col_gold):
    """Material festivo con franjas y grecas textiles del Valle del Mantaro (Wanka)."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col_main, roughness=0.38)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-560, 140)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.wave_profile = 'SAW'
    wave.inputs["Scale"].default_value = 2.2
    wave.inputs["Distortion"].default_value = 1.6
    wave.inputs["Detail"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 160)
    ramp.color_ramp.interpolation = 'CONSTANT'
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = col_main
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.56
    e1.color = col_accent
    e2 = ramp.color_ramp.elements.new(0.80)
    e2.color = col_gold
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Leve recubrimiento lacado festivo
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -140)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_special_materials():
    """Construye los 4 materiales especiales con nombre FIJO exigido por el juego."""
    # 1. Mat_Vidrio_Ventana (vidrio reflectivo de día; emisión cálida controlada de noche)
    mat_v, nt, bsdf, _ = _new_pbr_mat(
        MAT_VIDRIO_VENTANA, (0.12, 0.22, 0.32, 1.0), roughness=0.08, metallic=0.10
    )
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.50
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.75
        bsdf.inputs["Coat Roughness"].default_value = 0.04

    # Variación por objeto/espacio para que de noche algunas ventanas brillen más cálidas que otras
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-680, -140)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -320)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-440, -260)
    vor.inputs["Scale"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    # Color cálido interior (ámbar / crema)
    ramp_em = nt.nodes.new("ShaderNodeValToRGB")
    ramp_em.location = (-180, -240)
    ramp_em.color_ramp.elements[0].position = 0.22
    ramp_em.color_ramp.elements[0].color = (0.10, 0.08, 0.05, 1.0)  # ventana apagada/tenue
    ramp_em.color_ramp.elements[1].position = 0.42
    ramp_em.color_ramp.elements[1].color = (1.00, 0.76, 0.40, 1.0)  # luz cálida encendida
    nt.links.new(vor.outputs["Distance"], ramp_em.inputs["Fac"])

    em_strength = nt.nodes.new("ShaderNodeValue")
    em_strength.name = "Emision_Noche"
    em_strength.location = (-180, -440)
    em_strength.outputs[0].default_value = 0.0  # Día = 0.0; Atardecer = 1.2; Noche = 4.2

    nt.links.new(ramp_em.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(em_strength.outputs[0], bsdf.inputs["Emission Strength"])

    # 2. Mat_Foco (focos de faroles: brillan de noche)
    mat_f, nt, bsdf, _ = _new_pbr_mat(
        MAT_FOCO, (1.0, 0.94, 0.78, 1.0), roughness=0.18, metallic=0.0
    )
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.80, 0.42, 1.0)
    val_f = nt.nodes.new("ShaderNodeValue")
    val_f.name = "Emision_Foco"
    val_f.location = (0, -200)
    val_f.outputs[0].default_value = 0.4  # Día = 0.4; Atardecer = 6.0; Noche = 22.0
    nt.links.new(val_f.outputs[0], bsdf.inputs["Emission Strength"])

    # 3. Mat_Agua (agua cristalina de la pileta con ondas suaves)
    mat_a, nt, bsdf, _ = _new_pbr_mat(
        MAT_AGUA, (0.08, 0.46, 0.56, 1.0), roughness=0.04, metallic=0.0
    )
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -100)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-420, -40)
    wave.wave_type = 'RINGS'
    wave.rings_direction = 'Z'
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 2.8
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-420, -260)
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMath")
    mix_h.operation = 'MULTIPLY_ADD'
    mix_h.location = (-160, -140)
    mix_h.inputs[1].default_value = 0.6
    nt.links.new(wave.outputs["Fac"], mix_h.inputs[0])
    nt.links.new(noise.outputs["Fac"], mix_h.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -140)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(mix_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 4. Mat_Letras_Luz (luz de las letras HUANCAYO)
    mat_l, nt, bsdf, _ = _new_pbr_mat(
        MAT_LETRAS_LUZ, (1.0, 0.96, 0.85, 1.0), roughness=0.22, metallic=0.0
    )
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.56, 1.0)
    val_l = nt.nodes.new("ShaderNodeValue")
    val_l.name = "Emision_Letras"
    val_l.location = (0, -200)
    val_l.outputs[0].default_value = 0.35  # Día = 0.35; Atardecer = 3.5; Noche = 9.5
    nt.links.new(val_l.outputs[0], bsdf.inputs["Emission Strength"])

    return {
        MAT_VIDRIO_VENTANA: mat_v,
        MAT_FOCO: mat_f,
        MAT_AGUA: mat_a,
        MAT_LETRAS_LUZ: mat_l,
    }


def _add_paving_pbr(name, col1, col2, mortar_col, scale=1.4, mortar_size=0.02,
                    brick_w=0.65, row_h=0.45, roughness=0.72, bump_strength=0.22):
    """Material procedural de lajas/baldosas en plano horizontal XY (sin franjas diagonales)."""
    mat, nt, bsdf, _ = _new_pbr_mat(name, col1, roughness=roughness)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-260, 120)
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = col1
    brick.inputs["Color2"].default_value = col2
    brick.inputs["Mortar"].default_value = mortar_col
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar_size
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-260, -160)
    noise.inputs["Scale"].default_value = 0.8
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_dirty = nt.nodes.new("ShaderNodeMix")
    mix_dirty.data_type = 'RGBA'
    mix_dirty.blend_type = 'MULTIPLY'
    mix_dirty.location = (80, 140)
    mix_dirty.inputs["Factor"].default_value = 0.16
    nt.links.new(brick.outputs["Color"], mix_dirty.inputs["A"])
    nt.links.new(noise.outputs["Color"], mix_dirty.inputs["B"])
    nt.links.new(mix_dirty.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (80, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_all_materials():
    """Construye y retorna el diccionario completo de materiales PBR procedurales."""
    mats = {}
    mats.update(_build_special_materials())

    # --- Suelos del parque ---
    mats["Mat_Cesped_Cuidado"] = _add_noise_pbr(
        "Mat_Cesped_Cuidado", (0.14, 0.44, 0.10, 1.0), (0.24, 0.56, 0.14, 1.0),
        scale=0.35, detail=7.0, roughness=0.86, bump_strength=0.22, bump_scale=4.5, ao_strength=0.0
    )
    mats["Mat_Pradera_Natural"] = _add_noise_pbr(
        "Mat_Pradera_Natural", (0.24, 0.46, 0.12, 1.0), (0.48, 0.50, 0.16, 1.0),
        scale=0.22, detail=8.0, roughness=0.90, bump_strength=0.26, bump_scale=3.8, ao_strength=0.0
    )
    mats["Mat_Laja_Plaza"] = _add_paving_pbr(
        "Mat_Laja_Plaza", (0.62, 0.60, 0.56, 1.0), (0.50, 0.48, 0.45, 1.0),
        (0.32, 0.30, 0.28, 1.0), scale=0.85, mortar_size=0.02, brick_w=0.65,
        row_h=0.45, roughness=0.72, bump_strength=0.20
    )
    mats["Mat_Piedra_Camino"] = _add_paving_pbr(
        "Mat_Piedra_Camino", (0.68, 0.63, 0.55, 1.0), (0.56, 0.51, 0.44, 1.0),
        (0.35, 0.32, 0.29, 1.0), scale=1.1, mortar_size=0.022, brick_w=0.55,
        row_h=0.36, roughness=0.74, bump_strength=0.22
    )
    mats["Mat_Piedra_Terracota"] = _add_noise_pbr(
        "Mat_Piedra_Terracota", (0.74, 0.38, 0.26, 1.0), (0.60, 0.28, 0.20, 1.0),
        scale=1.5, detail=6.0, roughness=0.68, bump_strength=0.18, ao_strength=0.0
    )
    mats["Mat_Piedra_Borde"] = _add_noise_pbr(
        "Mat_Piedra_Borde", (0.76, 0.72, 0.64, 1.0), (0.64, 0.60, 0.52, 1.0),
        scale=2.0, detail=6.0, roughness=0.74, bump_strength=0.20, ao_strength=0.0
    )

    # --- Pileta y mobiliario ---
    mats["Mat_Piedra_Pileta"] = _add_noise_pbr(
        "Mat_Piedra_Pileta", (0.78, 0.72, 0.62, 1.0), (0.62, 0.56, 0.46, 1.0),
        scale=4.0, detail=7.0, roughness=0.62, bump_strength=0.24
    )
    mats["Mat_Piedra_Pileta_Oscura"] = _add_noise_pbr(
        "Mat_Piedra_Pileta_Oscura", (0.42, 0.36, 0.30, 1.0), (0.30, 0.26, 0.22, 1.0),
        scale=4.5, detail=7.0, roughness=0.68, bump_strength=0.28
    )
    mats["Mat_Bronce_Colonial"] = _add_noise_pbr(
        "Mat_Bronce_Colonial", (0.32, 0.22, 0.14, 1.0), (0.20, 0.14, 0.09, 1.0),
        scale=6.0, detail=5.0, roughness=0.36, metallic=0.82, bump_strength=0.08
    )
    mats["Mat_Hierro_Forjado"] = _add_noise_pbr(
        "Mat_Hierro_Forjado", (0.10, 0.11, 0.12, 1.0), (0.16, 0.17, 0.18, 1.0),
        scale=8.0, detail=5.0, roughness=0.40, metallic=0.85, bump_strength=0.10
    )
    mats["Mat_Metal_Poste"] = _add_noise_pbr(
        "Mat_Metal_Poste", (0.26, 0.30, 0.34, 1.0), (0.19, 0.22, 0.26, 1.0),
        scale=6.0, detail=4.0, roughness=0.35, metallic=0.82, bump_strength=0.06
    )
    mats["Mat_Madera_Banca"] = _add_wood_pbr(
        "Mat_Madera_Banca", (0.42, 0.22, 0.10, 1.0), (0.28, 0.14, 0.06, 1.0),
        scale=4.5, roughness=0.52
    )
    mats["Mat_Madera_Balcon"] = _add_wood_pbr(
        "Mat_Madera_Balcon", (0.30, 0.15, 0.07, 1.0), (0.18, 0.09, 0.04, 1.0),
        scale=3.8, roughness=0.56
    )
    mats["Mat_Madera_Parcela"] = _add_wood_pbr(
        "Mat_Madera_Parcela", (0.46, 0.28, 0.14, 1.0), (0.32, 0.18, 0.09, 1.0),
        scale=3.2, roughness=0.72
    )
    mats["Mat_Tierra_Parcela"] = _add_noise_pbr(
        "Mat_Tierra_Parcela", (0.24, 0.15, 0.09, 1.0), (0.15, 0.09, 0.05, 1.0),
        scale=5.5, detail=9.0, roughness=0.92, bump_strength=0.45, bump_scale=16.0
    )

    # --- Tachos de reciclaje (verde, amarillo, azul, rojo) ---
    mats["Mat_Reciclaje_Verde"] = _add_noise_pbr(
        "Mat_Reciclaje_Verde", (0.08, 0.56, 0.20, 1.0), (0.06, 0.46, 0.16, 1.0),
        scale=5.0, roughness=0.36, bump_strength=0.05
    )
    mats["Mat_Reciclaje_Amarillo"] = _add_noise_pbr(
        "Mat_Reciclaje_Amarillo", (0.92, 0.74, 0.08, 1.0), (0.82, 0.64, 0.06, 1.0),
        scale=5.0, roughness=0.36, bump_strength=0.05
    )
    mats["Mat_Reciclaje_Azul"] = _add_noise_pbr(
        "Mat_Reciclaje_Azul", (0.08, 0.36, 0.78, 1.0), (0.06, 0.28, 0.66, 1.0),
        scale=5.0, roughness=0.36, bump_strength=0.05
    )
    mats["Mat_Reciclaje_Rojo"] = _add_noise_pbr(
        "Mat_Reciclaje_Rojo", (0.78, 0.12, 0.12, 1.0), (0.66, 0.09, 0.09, 1.0),
        scale=5.0, roughness=0.36, bump_strength=0.05
    )

    # --- Letras HUANCAYO (colores alegres con motivos textiles wanka del valle del Mantaro) ---
    wanka_palettes = [
        ("Mat_Wanka_Rojo",      (0.84, 0.10, 0.16, 1.0), (0.96, 0.72, 0.10, 1.0), (0.98, 0.94, 0.82, 1.0)),
        ("Mat_Wanka_Turquesa",  (0.05, 0.62, 0.68, 1.0), (0.96, 0.46, 0.12, 1.0), (0.98, 0.88, 0.20, 1.0)),
        ("Mat_Wanka_Dorado",    (0.95, 0.68, 0.08, 1.0), (0.78, 0.12, 0.28, 1.0), (0.12, 0.56, 0.52, 1.0)),
        ("Mat_Wanka_Esmeralda", (0.08, 0.56, 0.26, 1.0), (0.95, 0.76, 0.12, 1.0), (0.86, 0.14, 0.24, 1.0)),
        ("Mat_Wanka_Magenta",   (0.76, 0.10, 0.46, 1.0), (0.10, 0.68, 0.66, 1.0), (0.98, 0.82, 0.16, 1.0)),
        ("Mat_Wanka_Azul",      (0.10, 0.34, 0.78, 1.0), (0.96, 0.74, 0.12, 1.0), (0.92, 0.20, 0.24, 1.0)),
        ("Mat_Wanka_Naranja",   (0.92, 0.38, 0.08, 1.0), (0.14, 0.42, 0.76, 1.0), (0.98, 0.86, 0.22, 1.0)),
        ("Mat_Wanka_Purpura",   (0.46, 0.14, 0.64, 1.0), (0.95, 0.68, 0.10, 1.0), (0.12, 0.68, 0.56, 1.0)),
    ]
    for mname, c1, c2, c3 in wanka_palettes:
        mats[mname] = _add_wanka_textile_pbr(mname, c1, c2, c3)

    # --- Calles, veredas y suelo urbano ---
    mats["Mat_Asfalto"] = _add_noise_pbr(
        "Mat_Asfalto", (0.14, 0.15, 0.16, 1.0), (0.20, 0.21, 0.22, 1.0),
        scale=1.2, detail=8.0, roughness=0.84, bump_strength=0.18, bump_scale=8.0, ao_strength=0.0
    )
    mats["Mat_Linea_Amarilla"] = _add_noise_pbr(
        "Mat_Linea_Amarilla", (0.94, 0.72, 0.08, 1.0), (0.84, 0.62, 0.06, 1.0),
        scale=4.0, roughness=0.65, bump_strength=0.05, ao_strength=0.0
    )
    mats["Mat_Paso_Cebra"] = _add_noise_pbr(
        "Mat_Paso_Cebra", (0.92, 0.92, 0.90, 1.0), (0.80, 0.80, 0.78, 1.0),
        scale=4.0, roughness=0.68, bump_strength=0.06, ao_strength=0.0
    )
    mats["Mat_Vereda_Concreto"] = _add_paving_pbr(
        "Mat_Vereda_Concreto", (0.70, 0.69, 0.66, 1.0), (0.62, 0.61, 0.58, 1.0),
        (0.42, 0.41, 0.39, 1.0), scale=0.80, mortar_size=0.015, brick_w=0.85,
        row_h=0.85, roughness=0.78, bump_strength=0.14
    )
    mats["Mat_Sardinel"] = _add_noise_pbr(
        "Mat_Sardinel", (0.86, 0.70, 0.14, 1.0), (0.72, 0.58, 0.12, 1.0),
        scale=3.0, roughness=0.72, bump_strength=0.12, ao_strength=0.0
    )
    mats["Mat_Suelo_Urbano"] = _add_noise_pbr(
        "Mat_Suelo_Urbano", (0.50, 0.49, 0.46, 1.0), (0.42, 0.41, 0.38, 1.0),
        scale=0.15, detail=6.0, roughness=0.84, bump_strength=0.12, bump_scale=2.5, ao_strength=0.0
    )

    # --- Arquitectura Huancayo: ladrillo, casonas andinas, edificios ---
    mats["Mat_Ladrillo_Rojo"] = _add_brick_pbr(
        "Mat_Ladrillo_Rojo", (0.64, 0.25, 0.14, 1.0), (0.52, 0.19, 0.11, 1.0),
        (0.56, 0.53, 0.48, 1.0), scale=2.8, mortar_size=0.032, brick_w=0.45,
        row_h=0.16, roughness=0.82, bump_strength=0.38
    )
    mats["Mat_Ladrillo_Naranja"] = _add_brick_pbr(
        "Mat_Ladrillo_Naranja", (0.72, 0.34, 0.16, 1.0), (0.58, 0.26, 0.12, 1.0),
        (0.58, 0.55, 0.50, 1.0), scale=2.8, mortar_size=0.030, brick_w=0.45,
        row_h=0.16, roughness=0.80, bump_strength=0.35
    )
    mats["Mat_Concreto_Gris"] = _add_noise_pbr(
        "Mat_Concreto_Gris", (0.56, 0.55, 0.52, 1.0), (0.44, 0.43, 0.41, 1.0),
        scale=3.2, detail=6.0, roughness=0.82, bump_strength=0.20
    )
    mats["Mat_Teja_Arcilla"] = _add_tile_roof_pbr(
        "Mat_Teja_Arcilla", (0.66, 0.24, 0.12, 1.0), (0.48, 0.16, 0.08, 1.0), scale=4.2
    )
    mats["Mat_Teja_Oscura"] = _add_tile_roof_pbr(
        "Mat_Teja_Oscura", (0.52, 0.18, 0.10, 1.0), (0.36, 0.12, 0.07, 1.0), scale=4.5
    )
    mats["Mat_Zocalo_Piedra"] = _add_brick_pbr(
        "Mat_Zocalo_Piedra", (0.48, 0.45, 0.41, 1.0), (0.38, 0.36, 0.33, 1.0),
        (0.28, 0.26, 0.24, 1.0), scale=2.2, mortar_size=0.025, brick_w=0.60,
        row_h=0.30, roughness=0.78, bump_strength=0.32
    )
    mats["Mat_Tanque_Azul"] = _add_noise_pbr(
        "Mat_Tanque_Azul", (0.06, 0.34, 0.76, 1.0), (0.04, 0.26, 0.62, 1.0),
        scale=4.0, roughness=0.34, bump_strength=0.06
    )
    mats["Mat_Tanque_Negro"] = _add_noise_pbr(
        "Mat_Tanque_Negro", (0.10, 0.11, 0.12, 1.0), (0.06, 0.07, 0.08, 1.0),
        scale=4.0, roughness=0.38, bump_strength=0.06
    )
    mats["Mat_Calamina"] = _add_tile_roof_pbr(
        "Mat_Calamina", (0.62, 0.64, 0.66, 1.0), (0.48, 0.50, 0.52, 1.0), scale=7.5
    )
    mats["Mat_Calamina"].metallic = 0.65

    # Estucos pastel coloniales y andinos
    stuccos = [
        ("Mat_Estuco_Crema",    (0.92, 0.87, 0.74, 1.0), (0.84, 0.78, 0.65, 1.0)),
        ("Mat_Estuco_Ocre",     (0.88, 0.68, 0.34, 1.0), (0.78, 0.58, 0.26, 1.0)),
        ("Mat_Estuco_Celeste",  (0.62, 0.78, 0.86, 1.0), (0.52, 0.68, 0.78, 1.0)),
        ("Mat_Estuco_Rosa",     (0.88, 0.64, 0.58, 1.0), (0.78, 0.54, 0.48, 1.0)),
        ("Mat_Estuco_Salvia",   (0.66, 0.78, 0.64, 1.0), (0.56, 0.68, 0.54, 1.0)),
        ("Mat_Estuco_Amarillo", (0.94, 0.82, 0.44, 1.0), (0.84, 0.72, 0.34, 1.0)),
        ("Mat_Estuco_Coral",    (0.86, 0.50, 0.38, 1.0), (0.74, 0.40, 0.30, 1.0)),
        ("Mat_Estuco_Marfil",   (0.94, 0.91, 0.84, 1.0), (0.85, 0.82, 0.74, 1.0)),
        ("Mat_Cornisa_Blanca",  (0.95, 0.93, 0.88, 1.0), (0.86, 0.84, 0.78, 1.0)),
    ]
    for mname, ca, cb in stuccos:
        mats[mname] = _add_noise_pbr(
            mname, ca, cb, scale=2.8, detail=6.0, roughness=0.76, bump_strength=0.14
        )

    # Edificios modernos
    bld_cols = [
        ("Mat_Edificio_Blanco",    (0.88, 0.88, 0.86, 1.0), (0.78, 0.79, 0.78, 1.0)),
        ("Mat_Edificio_Terracota", (0.74, 0.32, 0.22, 1.0), (0.62, 0.25, 0.17, 1.0)),
        ("Mat_Edificio_AzulGris",  (0.42, 0.52, 0.62, 1.0), (0.34, 0.43, 0.52, 1.0)),
        ("Mat_Edificio_Beige",     (0.84, 0.77, 0.66, 1.0), (0.74, 0.67, 0.56, 1.0)),
        ("Mat_Edificio_VerdeAgua", (0.48, 0.68, 0.64, 1.0), (0.38, 0.58, 0.54, 1.0)),
        ("Mat_Edificio_Grafito",   (0.28, 0.30, 0.34, 1.0), (0.22, 0.24, 0.27, 1.0)),
    ]
    for mname, ca, cb in bld_cols:
        mats[mname] = _add_noise_pbr(
            mname, ca, cb, scale=2.4, detail=5.0, roughness=0.62, bump_strength=0.10
        )

    # --- Vehículos genéricos ---
    veh_cols = [
        ("Mat_Auto_Rojo",     (0.76, 0.14, 0.14, 1.0), 0.24, 0.35),
        ("Mat_Auto_Azul",     (0.14, 0.34, 0.72, 1.0), 0.24, 0.35),
        ("Mat_Combi_Blanca",  (0.92, 0.92, 0.90, 1.0), 0.28, 0.15),
        ("Mat_Combi_Franja",  (0.10, 0.52, 0.42, 1.0), 0.30, 0.15),
        ("Mat_Moto_Azul",     (0.10, 0.38, 0.78, 1.0), 0.28, 0.25),
        ("Mat_Moto_Toldo",    (0.86, 0.18, 0.18, 1.0), 0.62, 0.0),
        ("Mat_Caucho",        (0.08, 0.08, 0.09, 1.0), 0.82, 0.0),
        ("Mat_Cromo",         (0.82, 0.84, 0.86, 1.0), 0.16, 0.92),
        ("Mat_Faro_Rojo",     (0.82, 0.08, 0.06, 1.0), 0.18, 0.0),
    ]
    for mname, rgba, rgh, met in veh_cols:
        mat, _, _, _ = _new_pbr_mat(mname, rgba, roughness=rgh, metallic=met)
        mats[mname] = mat

    # --- Vegetación del parque y 8 especies de árboles ---
    barks = [
        ("Mat_Corteza_Comun",      (0.32, 0.21, 0.13, 1.0), (0.20, 0.13, 0.08, 1.0)),
        ("Mat_Corteza_Aliso",      (0.72, 0.68, 0.62, 1.0), (0.52, 0.49, 0.44, 1.0)),
        ("Mat_Corteza_Chachacomo", (0.48, 0.22, 0.14, 1.0), (0.32, 0.14, 0.09, 1.0)),
        ("Mat_Corteza_Quenua",     (0.62, 0.28, 0.14, 1.0), (0.40, 0.16, 0.08, 1.0)),
        ("Mat_Corteza_Tara",       (0.40, 0.34, 0.26, 1.0), (0.28, 0.23, 0.18, 1.0)),
    ]
    for mname, ca, cb in barks:
        mats[mname] = _add_wood_pbr(mname, ca, cb, scale=5.0, roughness=0.86, bump_strength=0.35)

    foliages = [
        ("Mat_Follaje_Verde",       (0.14, 0.42, 0.12, 1.0), (0.24, 0.54, 0.16, 1.0)),
        ("Mat_Follaje_Oscuro",      (0.09, 0.30, 0.10, 1.0), (0.16, 0.42, 0.14, 1.0)),
        ("Mat_Follaje_Molle",       (0.18, 0.46, 0.14, 1.0), (0.30, 0.56, 0.18, 1.0)),
        ("Mat_Follaje_Quishuar",    (0.28, 0.44, 0.24, 1.0), (0.42, 0.54, 0.34, 1.0)),
        ("Mat_Follaje_Tara",        (0.22, 0.48, 0.14, 1.0), (0.34, 0.58, 0.20, 1.0)),
        ("Mat_Follaje_Quenua",      (0.18, 0.38, 0.14, 1.0), (0.30, 0.46, 0.18, 1.0)),
        ("Mat_Follaje_Puya",        (0.24, 0.44, 0.38, 1.0), (0.36, 0.54, 0.46, 1.0)),
        ("Mat_Puya_Seca",           (0.54, 0.40, 0.22, 1.0), (0.40, 0.28, 0.15, 1.0)),
        ("Mat_Ichu",                (0.68, 0.58, 0.24, 1.0), (0.48, 0.46, 0.18, 1.0)),
        ("Mat_Seto",                (0.10, 0.36, 0.10, 1.0), (0.18, 0.48, 0.14, 1.0)),
        ("Mat_Roca_Andina",         (0.46, 0.44, 0.40, 1.0), (0.32, 0.30, 0.28, 1.0)),
    ]
    for mname, ca, cb in foliages:
        mats[mname] = _add_noise_pbr(
            mname, ca, cb, scale=6.0, detail=6.0, roughness=0.72, bump_strength=0.18
        )

    flowers = [
        ("Mat_Flor_Cantuta",    (0.88, 0.10, 0.18, 1.0), (0.98, 0.78, 0.10, 1.0)),
        ("Mat_Baya_Molle",      (0.86, 0.22, 0.34, 1.0), (0.72, 0.14, 0.26, 1.0)),
        ("Mat_Amento_Aliso",    (0.56, 0.40, 0.18, 1.0), (0.42, 0.28, 0.12, 1.0)),
        ("Mat_Flor_Quishuar",   (0.96, 0.56, 0.06, 1.0), (0.98, 0.72, 0.12, 1.0)),
        ("Mat_Flor_Chachacomo", (0.96, 0.95, 0.88, 1.0), (0.86, 0.88, 0.76, 1.0)),
        ("Mat_Vaina_Tara",      (0.82, 0.22, 0.12, 1.0), (0.68, 0.16, 0.08, 1.0)),
        ("Mat_Espiga_Tara",     (0.96, 0.80, 0.10, 1.0), (0.86, 0.66, 0.08, 1.0)),
        ("Mat_Flor_Puya",       (0.86, 0.90, 0.74, 1.0), (0.72, 0.78, 0.58, 1.0)),
        ("Mat_Flor_Roja",       (0.88, 0.14, 0.18, 1.0), (0.76, 0.10, 0.14, 1.0)),
        ("Mat_Flor_Amarilla",   (0.96, 0.78, 0.10, 1.0), (0.88, 0.64, 0.08, 1.0)),
        ("Mat_Flor_Violeta",    (0.56, 0.18, 0.76, 1.0), (0.44, 0.12, 0.62, 1.0)),
    ]
    for mname, ca, cb in flowers:
        mats[mname] = _add_noise_pbr(
            mname, ca, cb, scale=10.0, detail=4.0, roughness=0.52, bump_strength=0.10
        )

    # --- Fondo andino: cerros, cordillera, Nevado Huaytapallana y nubes 3D ---
    mats["Mat_Cerros_Andinos"] = _add_noise_pbr(
        "Mat_Cerros_Andinos", (0.34, 0.42, 0.22, 1.0), (0.56, 0.46, 0.30, 1.0),
        scale=0.04, detail=8.0, roughness=0.92, bump_strength=0.35, bump_scale=0.25, ao_strength=0.0
    )

    # Cordillera con mezcla procedural de roca y nieve en cumbres altas (por altura Z!)
    mat_nev, nt, bsdf, _ = _new_pbr_mat(
        "Mat_Cordillera_Nevado", (0.46, 0.44, 0.42, 1.0), roughness=0.86
    )
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 120)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-660, 140)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    noise_m = nt.nodes.new("ShaderNodeTexNoise")
    noise_m.location = (-660, -120)
    noise_m.inputs["Scale"].default_value = 0.045
    noise_m.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], noise_m.inputs["Vector"])

    # Roca base gris-parda-azulada andina
    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = 'RGBA'
    mix_rock.location = (-360, -100)
    mix_rock.inputs["A"].default_value = (0.34, 0.36, 0.40, 1.0)
    mix_rock.inputs["B"].default_value = (0.54, 0.48, 0.40, 1.0)
    nt.links.new(noise_m.outputs["Fac"], mix_rock.inputs["Factor"])

    # Máscara de nieve para alturas > 58 m con ruido natural en la línea de nieve
    mul_n = nt.nodes.new("ShaderNodeMath")
    mul_n.operation = 'MULTIPLY'
    mul_n.location = (-440, 260)
    mul_n.inputs[1].default_value = 14.0
    nt.links.new(noise_m.outputs["Fac"], mul_n.inputs[0])

    add_z = nt.nodes.new("ShaderNodeMath")
    add_z.operation = 'ADD'
    add_z.location = (-260, 220)
    nt.links.new(sep.outputs["Z"], add_z.inputs[0])
    nt.links.new(mul_n.outputs["Value"], add_z.inputs[1])

    mr_snow = nt.nodes.new("ShaderNodeMapRange")
    mr_snow.location = (-80, 220)
    mr_snow.inputs["From Min"].default_value = 50.0
    mr_snow.inputs["From Max"].default_value = 60.0
    nt.links.new(add_z.outputs["Value"], mr_snow.inputs["Value"])

    mix_snow = nt.nodes.new("ShaderNodeMix")
    mix_snow.data_type = 'RGBA'
    mix_snow.location = (120, 120)
    mix_snow.inputs["B"].default_value = (0.94, 0.96, 0.99, 1.0)
    nt.links.new(mr_snow.outputs["Result"], mix_snow.inputs["Factor"])
    nt.links.new(mix_rock.outputs["Result"], mix_snow.inputs["A"])
    nt.links.new(mix_snow.outputs["Result"], bsdf.inputs["Base Color"])

    bump_m = nt.nodes.new("ShaderNodeBump")
    bump_m.location = (120, -140)
    bump_m.inputs["Strength"].default_value = 0.40
    bump_m.inputs["Distance"].default_value = 0.8
    nt.links.new(noise_m.outputs["Fac"], bump_m.inputs["Height"])
    nt.links.new(bump_m.outputs["Normal"], bsdf.inputs["Normal"])
    mats["Mat_Cordillera_Nevado"] = mat_nev

    # Nubes 3D estilizadas (blancas suaves y luminosas, rápidas en Cycles sin Random Walk SSS)
    mat_c, _, bsdf_c, _ = _new_pbr_mat(
        "Mat_Nube_Estilizada", (0.98, 0.98, 0.99, 1.0), roughness=0.92
    )
    bsdf_c.inputs["Emission Color"].default_value = (0.96, 0.97, 1.0, 1.0)
    bsdf_c.inputs["Emission Strength"].default_value = 0.22
    mats["Mat_Nube_Estilizada"] = mat_c

    return mats
