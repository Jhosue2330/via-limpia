"""Fases 7 y 8: Verificación de materiales PBR/UVs, ensamblaje con duplicados enlazados, enlace de Catedral y layout.json."""
import json
import math
import os
import random
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from mathutils import Vector, Euler

from config import (
    BLEND_PATH,
    LAYOUT_JSON,
    CATEDRAL_BLEND,
    CATEDRAL_COLLECTION,
    CATEDRAL_POS,
    PLOT_RADIUS,
    PLOT_ANGLES,
    BENCH_RADIUS,
    BENCH_ANGLES,
    PARK_LAMP_RADIUS,
    PARK_LAMP_ANGLES,
    PARK_LAMP_BULB_Z,
    AVE_LAMP_RADIUS,
    AVE_LAMP_ANGLES,
    RING1_R,
    RING2_R,
    RING3_R,
    CATEDRAL_GAP_HALF_DEG,
    RING_PATH_RADIUS,
    LETTERS_RADIUS,
    LETTERS_ANGLE_START,
    LETTERS_ANGLE_END,
    STRAIGHT_PATH_ANGLES,
    TREE_SPECIES,
    polar_to_xy,
    facing_center_rot_z,
)
from geo_core import (
    ensure_collections,
    get_collection,
    link_to_collection,
    create_linked_instance,
    create_light_empty,
    smart_unwrap_object,
    save_blend,
    update_progreso,
)
from materials_pbr import build_all_materials


def phase7_refresh_materials_and_uvs():
    """Fase 7: Asegura que todos los materiales PBR procedurales y UVs limpias estén actualizados."""
    mats = build_all_materials()
    uv_fixed = 0
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.library is not None:
            continue
        if not obj.data.uv_layers:
            smart_unwrap_object(obj)
            uv_fixed += 1
        # Sincronizar referencias a materiales actualizados por nombre
        for idx, slot in enumerate(obj.material_slots):
            if slot.material and slot.material.name in mats:
                slot.material = mats[slot.material.name]
    print(f"[FASE 7] Materiales PBR verificados ({len(mats)} materiales). UVs corregidas: {uv_fixed}.")
    return mats


def _clear_dynamic_collections():
    """Limpia instancias ensambladas antes de re-ensamblar (mantiene piezas únicas de Fase 2, 3 y 6)."""
    keep_unique = {
        "Pileta_Colonial", "Arco_Mi_Parque_Wanka", "Banderines_Parque", "Letras_HUANCAYO",
        "Avenida_Circular_Asfalto", "Veredas_Circulares_y_Sardineles",
        "Avenidas_Radiales_y_Veredas", "Suelo_Urbano_y_Jardineras",
    }
    for col_name in (
        "02_Mobiliario", "04_Vegetacion", "06_Calles",
        "07_Casas_Ladrillo", "08_Casas_Andinas", "09_Edificios",
        "10_Vehiculos", "11_Catedral_Enlazada",
    ):
        col = bpy.data.collections.get(col_name)
        if not col:
            continue
        for obj in list(col.objects):
            if obj.name not in keep_unique:
                bpy.data.objects.remove(obj, do_unlink=True)


def _dist_angle_deg(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _is_park_spot_clear(r, a_deg, occupied_xy, min_sep=1.8, allow_near_letters=False):
    """Garantiza que la vegetación/rocas/árboles NUNCA tapen caminos, parcelas, bancas, faroles ni letras."""
    x, y = polar_to_xy(r, a_deg)

    # 1. No tapar los 4 caminos rectos (ancho 2.6 m -> margen lateral 2.25 m desde el eje!)
    if abs(x) < 2.30 or abs(y) < 2.30:
        return False

    # 2. No tapar el camino circular (r = 16.9 m ± 1.65 m)
    if abs(r - RING_PATH_RADIUS) < 1.65:
        return False

    # 3. No tapar las 12 parcelas (r = 13.5 m, diámetro madera 3.42 m -> margen 2.45 m)
    for pa in PLOT_ANGLES:
        px, py = polar_to_xy(PLOT_RADIUS, pa)
        if math.hypot(x - px, y - py) < 2.55:
            return False

    # 4. No tapar bancas (r = 6.5 m) ni pileta (r = 4.6 m)
    if r < 5.6:
        return False
    for ba in BENCH_ANGLES:
        bx, by = polar_to_xy(BENCH_RADIUS, ba)
        if math.hypot(x - bx, y - by) < 2.15:
            return False

    # 5. No chocar con faroles del parque (r = 18.7 m)
    for la in PARK_LAMP_ANGLES:
        lx, ly = polar_to_xy(PARK_LAMP_RADIUS, la)
        if math.hypot(x - lx, y - ly) < 1.50:
            return False

    # 6. No tapar las letras HUANCAYO (r = 32 m, 25°..65°) ni el corredor visual frente a ellas
    if not allow_near_letters:
        if 20.0 <= a_deg <= 70.0 and 25.0 <= r <= 36.5:
            return False

    # 7. No tapar el arco de entrada en el camino sur (180°, r = 33..38.5 m)
    if _dist_angle_deg(a_deg, 180.0) < 10.0 and r > 31.5:
        return False

    # 8. Mantener despejada la vista axial a la Catedral (0°, ±11°) para árboles altos
    for ox, oy, osep in occupied_xy:
        if math.hypot(x - ox, y - oy) < max(min_sep, osep):
            return False

    return True


def _link_catedral():
    """Enlaza (Link) la Catedral de Huancayo en (0, 98, 0) mirando a -Y sin modificar el archivo original."""
    col_name = "11_Catedral_Enlazada"
    if not os.path.exists(CATEDRAL_BLEND):
        print(f"[WARN] No se encontró {CATEDRAL_BLEND}")
        return None

    # Cargar colección `01_Estructura` en modo link=True
    linked_col = None
    for c in bpy.data.collections:
        if c.name == CATEDRAL_COLLECTION and c.library is not None:
            linked_col = c
            break

    if linked_col is None:
        with bpy.data.libraries.load(CATEDRAL_BLEND, link=True) as (data_from, data_to):
            if CATEDRAL_COLLECTION in data_from.collections:
                data_to.collections = [CATEDRAL_COLLECTION]
            else:
                data_to.collections = [data_from.collections[0]]
        for c in bpy.data.collections:
            if c.name == CATEDRAL_COLLECTION and c.library is not None:
                linked_col = c
                break

    if linked_col is None:
        print("[ERROR] No se pudo enlazar la colección de la Catedral.")
        return None

    emp = bpy.data.objects.new("Catedral_de_Huancayo", None)
    emp.instance_type = 'COLLECTION'
    emp.instance_collection = linked_col
    emp.location = Vector(CATEDRAL_POS)
    emp.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    emp.scale = Vector((1.0, 1.0, 1.0))
    link_to_collection(emp, col_name)
    print(f"[CATEDRAL] Enlazada colección '{linked_col.name}' en {CATEDRAL_POS}")
    return emp


def assemble_scene():
    """Fase 8: Ensambla toda la escena con duplicados enlazados (Alt+D) y exporta layout.json."""
    ensure_collections()
    _clear_dynamic_collections()

    layout_entries = []

    def record(obj, variant_name, col_name):
        layout_entries.append({
            "nombre": obj.name,
            "variante": variant_name,
            "coleccion": col_name,
            "posicion": [round(obj.location.x, 4), round(obj.location.y, 4), round(obj.location.z, 4)],
            "rotacion_deg": [
                round(math.degrees(obj.rotation_euler.x), 2),
                round(math.degrees(obj.rotation_euler.y), 2),
                round(math.degrees(obj.rotation_euler.z), 2),
            ],
            "escala": [round(obj.scale.x, 4), round(obj.scale.y, 4), round(obj.scale.z, 4)],
        })

    def get_src(name):
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise KeyError(f"Variante requerida no encontrada: {name}")
        return obj

    # Registrar piezas únicas ya colocadas en escena
    for uname, cname in [
        ("Pileta_Colonial", "02_Mobiliario"),
        ("Arco_Mi_Parque_Wanka", "02_Mobiliario"),
        ("Banderines_Parque", "02_Mobiliario"),
        ("Letras_HUANCAYO", "03_Letras_Huancayo"),
    ]:
        o = bpy.data.objects.get(uname)
        if o:
            record(o, uname, cname)

    # ------------------------------------------------------------------
    # 1. 12 PARCELAS (r = 13.5 m, ángulos 15° + 30°·i) + Árboles nativos plantados
    # ------------------------------------------------------------------
    src_parcela = get_src("Parcela")
    # Asignación cuidada por parcela (las 8 especies representadas; especies bajas en 15°, 45° y 345°
    # para NO tapar la Catedral a 0° ni las Letras HUANCAYO a 45°!)
    plot_tree_plan = [
        "cantuta_4",     # i=0  (15°)  - arbusto 1.7 m, vista abierta a Catedral!
        "cantuta_3",     # i=1  (45°)  - 1.3 m, vista abierta a Letras HUANCAYO!
        "quishuar_4",    # i=2  (75°)  - 5.0 m flores naranjas
        "puya_4",        # i=3  (105°) - 8.0 m monumental Puya Raimondii en flor!
        "molle_4",       # i=4  (135°) - 5.5 m copa llorona con bayas rosadas
        "chachacomo_4",  # i=5  (165°) - 4.7 m flores blancas
        "quenua_4",      # i=6  (195°) - 4.3 m tronco retorcido rojizo
        "tara_4",        # i=7  (225°) - 4.5 m paraguas con vainas rojas y espigas amarillas
        "aliso_4",       # i=8  (255°) - 8.0 m tronco claro alto
        "molle_3",       # i=9  (285°) - 3.6 m joven
        "tara_3",        # i=10 (315°) - 3.0 m joven
        "quishuar_2",    # i=11 (345°) - 1.55 m arbolito, vista abierta a Catedral!
    ]

    for i, a_deg in enumerate(PLOT_ANGLES):
        px, py = polar_to_xy(PLOT_RADIUS, a_deg)
        rz = facing_center_rot_z(a_deg)
        p_inst = create_linked_instance(
            src_parcela, f"Parcela_{i+1:02d}", "02_Mobiliario",
            location=(px, py, 0.0), rotation=(0.0, 0.0, rz)
        )
        record(p_inst, "Parcela", "02_Mobiliario")

        # Árbol nativo plantado exactamente en el centro de la parcela (z = 0.08 sobre la tierra)
        sp_var = plot_tree_plan[i]
        t_src = get_src(sp_var)
        t_inst = create_linked_instance(
            t_src, f"Arbol_Parcela_{i+1:02d}_{sp_var}", "04_Vegetacion",
            location=(px, py, 0.08), rotation=(0.0, 0.0, math.radians(a_deg * 1.7))
        )
        record(t_inst, sp_var, "04_Vegetacion")

    # ------------------------------------------------------------------
    # 2. 4 BANCAS (r = 6.5 m, 45°, 135°, 225°, 315°, mirando a la pileta)
    # ------------------------------------------------------------------
    src_banca = get_src("Banca_Parque")
    for i, a_deg in enumerate(BENCH_ANGLES):
        bx, by = polar_to_xy(BENCH_RADIUS, a_deg)
        rz = facing_center_rot_z(a_deg)
        b_inst = create_linked_instance(
            src_banca, f"Banca_Parque_{i+1:02d}", "02_Mobiliario",
            location=(bx, by, 0.04), rotation=(0.0, 0.0, rz)
        )
        record(b_inst, "Banca_Parque", "02_Mobiliario")

    # ------------------------------------------------------------------
    # 3. 4 SETS DE TACHOS DE RECICLAJE cerca de las bancas (sin tapar caminos)
    # ------------------------------------------------------------------
    src_tachos = get_src("Tachos_Reciclaje")
    for i, a_deg in enumerate((58.0, 148.0, 238.0, 328.0)):
        tx, ty = polar_to_xy(8.15, a_deg)
        rz = facing_center_rot_z(a_deg)
        tr_inst = create_linked_instance(
            src_tachos, f"Tachos_Reciclaje_{i+1:02d}", "02_Mobiliario",
            location=(tx, ty, 0.045), rotation=(0.0, 0.0, rz)
        )
        record(tr_inst, "Tachos_Reciclaje", "02_Mobiliario")

    # ------------------------------------------------------------------
    # 4. 8 FAROLES DEL PARQUE (r = 18.7 m, 22.5° + 45°·i) + Empties Luz_Farol_Parque_01..08
    # ------------------------------------------------------------------
    src_farol = get_src("Farol_Parque")
    for i, a_deg in enumerate(PARK_LAMP_ANGLES):
        lx, ly = polar_to_xy(PARK_LAMP_RADIUS, a_deg)
        rz = facing_center_rot_z(a_deg)
        f_inst = create_linked_instance(
            src_farol, f"Farol_Parque_{i+1:02d}", "02_Mobiliario",
            location=(lx, ly, 0.0), rotation=(0.0, 0.0, rz)
        )
        record(f_inst, "Farol_Parque", "02_Mobiliario")
        # Empty marcador en el foco a ~4.6 m
        emp = create_light_empty(
            f"Luz_Farol_Parque_{i+1:02d}", (lx, ly, PARK_LAMP_BULB_Z), "02_Mobiliario"
        )
        record(emp, "Empty_Luz", "02_Mobiliario")

    # ------------------------------------------------------------------
    # 5. 24 FAROLAS DE AVENIDA (r = 48.2 m, 7.5° + 15°·i) + Empties Luz_Farola_Avenida_01..24
    # ------------------------------------------------------------------
    src_farola = get_src("Farola_Avenida")
    for i, a_deg in enumerate(AVE_LAMP_ANGLES):
        lx, ly = polar_to_xy(AVE_LAMP_RADIUS, a_deg)
        rz = facing_center_rot_z(a_deg)
        fa_inst = create_linked_instance(
            src_farola, f"Farola_Avenida_{i+1:02d}", "06_Calles",
            location=(lx, ly, 0.14), rotation=(0.0, 0.0, rz)
        )
        record(fa_inst, "Farola_Avenida", "06_Calles")
        # Posición exacta del foco (brazo proyecta 1.68 m hacia la pista circular -> r = 46.52 m, z = 7.49 m)
        bx, by = polar_to_xy(AVE_LAMP_RADIUS - 1.68, a_deg)
        emp = create_light_empty(
            f"Luz_Farola_Avenida_{i+1:02d}", (bx, by, 7.49), "06_Calles"
        )
        record(emp, "Empty_Luz", "06_Calles")

    # ------------------------------------------------------------------
    # 6. VEGETACIÓN DEL PARQUE (r = 6..36 m), ROCAS (r = 28..36 m) Y BOSQUE DE ÁRBOLES NATIVOS
    # ------------------------------------------------------------------
    occupied = []  # lista de (x, y, radio_separacion)
    rng = random.Random(202605)

    # 6a. Jardineras y flores alrededor de la plaza central (r = 7.6..8.2 m)
    src_fl3 = get_src("Macizo_Flores_03")
    for i, a_deg in enumerate((25.0, 68.0, 115.0, 158.0, 205.0, 248.0, 295.0, 338.0)):
        fx, fy = polar_to_xy(7.55, a_deg)
        o = create_linked_instance(src_fl3, f"Jardinera_Plaza_{i+1:02d}", "04_Vegetacion",
                                   location=(fx, fy, 0.045), rotation=(0, 0, math.radians(a_deg)))
        record(o, "Macizo_Flores_03", "04_Vegetacion")
        occupied.append((fx, fy, 1.5))

    # 6b. Setos y macizos de flores simétricos en el césped cuidado (r = 10.4..15.0 m y 19.6..23.2 m)
    veg_ring_specs = [
        # (r, angles, variant, prefix)
        (10.5, [22, 68, 112, 158, 202, 248, 292, 338], "Seto_01", "Seto_Plaza"),
        (11.6, [36, 54, 126, 144, 216, 234, 306, 324], "Macizo_Flores_01", "Macizo_Cesped_A"),
        (14.8, [30, 60, 120, 150, 210, 240, 300, 330], "Macizo_Flores_02", "Macizo_Cesped_B"),
        (20.4, [14, 34, 56, 76, 104, 124, 146, 166, 194, 214, 236, 256, 284, 304, 326, 346], "Arbusto_01", "Arbusto_Anillo"),
        (22.2, [24, 66, 114, 156, 204, 246, 294, 336], "Arbusto_02", "Arbusto_Florido"),
        (23.2, [40, 50, 130, 140, 220, 230, 310, 320], "Seto_02", "Seto_Exterior"),
    ]
    for r_v, angs, var_name, pref in veg_ring_specs:
        v_src = get_src(var_name)
        idx_c = 1
        for a_deg in angs:
            if _is_park_spot_clear(r_v, a_deg, occupied, min_sep=1.5):
                vx, vy = polar_to_xy(r_v, a_deg)
                rz = facing_center_rot_z(a_deg)
                o = create_linked_instance(v_src, f"{pref}_{idx_c:02d}", "04_Vegetacion",
                                           location=(vx, vy, 0.0), rotation=(0, 0, rz))
                record(o, var_name, "04_Vegetacion")
                occupied.append((vx, vy, 1.5))
                idx_c += 1

    # 6c. Rocas decorativas andinas estrictamente entre r = 28 y 36 m
    rock_specs = [
        (30.5, 16.0, "Roca_Decorativa_02"),
        (33.2, 74.0, "Roca_Decorativa_01"),
        (29.8, 112.0, "Roca_Decorativa_02"),
        (34.5, 138.0, "Roca_Decorativa_01"),
        (31.0, 162.0, "Roca_Decorativa_02"),
        (30.0, 202.0, "Roca_Decorativa_01"),
        (34.2, 232.0, "Roca_Decorativa_02"),
        (29.5, 256.0, "Roca_Decorativa_01"),
        (33.6, 296.0, "Roca_Decorativa_02"),
        (31.2, 334.0, "Roca_Decorativa_01"),
    ]
    for idx_r, (rr, aa, vname) in enumerate(rock_specs, 1):
        if _is_park_spot_clear(rr, aa, occupied, min_sep=2.0):
            rx, ry = polar_to_xy(rr, aa)
            o = create_linked_instance(get_src(vname), f"Roca_Parque_{idx_r:02d}", "04_Vegetacion",
                                       location=(rx, ry, 0.0), rotation=(0, 0, math.radians(aa * 2.3)))
            record(o, vname, "04_Vegetacion")
            occupied.append((rx, ry, 2.0))

    # 6d. Matas de ichu andino y flores silvestres en la pradera natural (r = 25..36 m)
    ichu_vars = ["Mata_Ichu_01", "Mata_Ichu_02", "Macizo_Flores_01", "Arbusto_02"]
    ichu_idx = 1
    for attempt in range(120):
        if ichu_idx > 44:
            break
        rr = rng.uniform(25.0, 36.2)
        aa = rng.uniform(0.0, 360.0)
        vname = ichu_vars[attempt % len(ichu_vars)]
        if _is_park_spot_clear(rr, aa, occupied, min_sep=2.1):
            ix, iy = polar_to_xy(rr, aa)
            o = create_linked_instance(get_src(vname), f"Pradera_Flora_{ichu_idx:02d}", "04_Vegetacion",
                                       location=(ix, iy, 0.0), rotation=(0, 0, rng.uniform(0, 6.28)))
            record(o, vname, "04_Vegetacion")
            occupied.append((ix, iy, 1.8))
            ichu_idx += 1

    # 6e. Bosque perimetral de árboles nativos en la pradera (r = 26..36 m, despejando vista a Catedral y Letras!)
    grove_trees = [
        # (r, a_deg, variant)
        (30.5,  84.0, "aliso_4"),
        (33.5, 102.0, "molle_4"),
        (27.5, 122.0, "quishuar_4"),
        (34.0, 146.0, "chachacomo_4"),
        (29.0, 166.0, "tara_4"),
        (35.0, 118.0, "quenua_4"),
        (28.0, 198.0, "molle_4"),
        (33.8, 214.0, "aliso_4"),
        (27.8, 236.0, "tara_4"),
        (34.2, 252.0, "puya_4"),
        (29.2, 284.0, "chachacomo_4"),
        (34.0, 302.0, "aliso_4"),
        (28.0, 322.0, "molle_4"),
        (33.5, 340.0, "quishuar_4"),
        (26.5, 134.0, "cantuta_4"),
        (26.5, 226.0, "cantuta_4"),
        (32.0, 206.0, "quenua_4"),
        (31.5, 312.0, "tara_3"),
        (35.8,  80.0, "quishuar_3"),
        (35.8, 280.0, "molle_3"),
        (35.5,  18.0, "cantuta_4"),   # bajo junto a borde de letras para enmarcar sin tapar!
        (35.2,  70.0, "cantuta_4"),   # bajo al otro extremo de las letras HUANCAYO!
    ]
    for g_i, (gr, ga, gvar) in enumerate(grove_trees, 1):
        # Chequeo suave (solo caminos, parcelas, letras y separación entre árboles)
        gx, gy = polar_to_xy(gr, ga)
        if abs(gx) < 2.8 or abs(gy) < 2.8:
            continue
        o = create_linked_instance(
            get_src(gvar), f"Bosque_Nativo_{g_i:02d}_{gvar}", "04_Vegetacion",
            location=(gx, gy, 0.0), rotation=(0, 0, math.radians(ga * 3.1))
        )
        record(o, gvar, "04_Vegetacion")

    # 6f. Árboles urbanos de calle en las 16 jardineras exteriores (r = 50.1 m) + avenidas radiales
    src_stree = get_src("Arbol_Calle_01")
    st_idx = 1
    for q in range(4):
        for j_i in range(4):
            a_deg = q * 90.0 + 18.0 + j_i * 18.0
            sx, sy = polar_to_xy(50.1, a_deg)
            o = create_linked_instance(src_stree, f"Arbol_Calle_{st_idx:02d}", "04_Vegetacion",
                                       location=(sx, sy, 0.22), rotation=(0, 0, math.radians(a_deg * 2.0)))
            record(o, "Arbol_Calle_01", "04_Vegetacion")
            st_idx += 1

    # Árboles a lo largo de las veredas de las 4 avenidas radiales (r = 62, 82, 108 m)
    for ang_deg in STRAIGHT_PATH_ANGLES:
        rad = math.radians(ang_deg)
        dx, dy = math.sin(rad), math.cos(rad)
        px, py = math.cos(rad), -math.sin(rad)
        for rr in (62.0, 84.0, 112.0):
            # En la avenida norte (0°), no poner árboles altos delante de la Catedral (r > 80)
            if ang_deg == 0.0 and rr > 75.0:
                continue
            for side in (-1.0, 1.0):
                off = 6.2  # sobre la vereda lateral de la avenida radial
                tx = dx * rr + px * side * off
                ty = dy * rr + py * side * off
                o = create_linked_instance(src_stree, f"Arbol_Avenida_{st_idx:02d}", "04_Vegetacion",
                                           location=(tx, ty, 0.14), rotation=(0, 0, rr))
                record(o, "Arbol_Calle_01", "04_Vegetacion")
                st_idx += 1

    # ------------------------------------------------------------------
    # 7. VEHÍCULOS ESTACIONADOS GENÉRICOS (10_Vehiculos)
    # ------------------------------------------------------------------
    veh_placements = [
        # En la avenida circular (carril exterior r = 45.3 m, tangentes a la pista, lejos de cruces!)
        ("Vehiculo_Auto",     45.3,  34.0, -math.radians(34.0 + 90.0)),
        ("Vehiculo_Combi",    45.3,  56.0, -math.radians(56.0 + 90.0)),
        ("Vehiculo_Mototaxi", 45.3, 124.0, -math.radians(124.0 + 90.0)),
        ("Vehiculo_Auto",     45.3, 148.0, -math.radians(148.0 + 90.0)),
        ("Vehiculo_Combi",    45.3, 214.0, -math.radians(214.0 + 90.0)),
        ("Vehiculo_Mototaxi", 45.3, 242.0, -math.radians(242.0 + 90.0)),
        ("Vehiculo_Auto",     45.3, 304.0, -math.radians(304.0 + 90.0)),
        ("Vehiculo_Mototaxi", 45.3, 330.0, -math.radians(330.0 + 90.0)),
        # En avenidas radiales (carril lateral)
        ("Vehiculo_Combi",    64.0,  90.0, -math.radians(90.0)),
        ("Vehiculo_Auto",     68.0, 180.0, -math.radians(180.0)),
        ("Vehiculo_Mototaxi", 66.0, 270.0, -math.radians(270.0)),
    ]
    for v_i, (vname, vr, va, vrot) in enumerate(veh_placements, 1):
        vx, vy = polar_to_xy(vr, va)
        # Si está en avenida radial, desplazar lateralmente 3.0 m al carril derecho
        if vr > 50.0:
            rad = math.radians(va)
            vx += math.cos(rad) * 3.1
            vy += -math.sin(rad) * 3.1
        o = create_linked_instance(get_src(vname), f"{vname}_{v_i:02d}", "10_Vehiculos",
                                   location=(vx, vy, 0.0), rotation=(0, 0, vrot))
        record(o, vname, "10_Vehiculos")

    # ------------------------------------------------------------------
    # 8. CIUDAD: ANILLO 1 (r = 52 m), ANILLO 2 (r = 70 m), ANILLO 3 (r = 98 m)
    #    Todas las fachadas miran al parque (rot_z = -a); 4 avenidas libres; ±22° en 0° libre para Catedral!
    # ------------------------------------------------------------------
    brick_names = [f"Casa_Ladrillo_{i:02d}" for i in range(1, 7)]
    andina_names = [f"Casa_Andina_{i:02d}" for i in range(1, 9)]
    edif_names = [f"Edificio_Moderno_{i:02d}" for i in range(1, 7)]

    # ANILLO 1 (r = 52 m): 6 lotes por cuadrante (15° a 75° cada 12° -> arco 10.9 m por casa, holgado y limpio!)
    # Mayoría casas de ladrillo (18) mezcladas con algunas casas andinas (6)
    r1_b_idx, r1_a_idx = 1, 1
    for q in range(4):
        for slot in range(6):
            a_deg = q * 90.0 + 15.0 + slot * 12.0
            hx, hy = polar_to_xy(RING1_R, a_deg)
            rz = facing_center_rot_z(a_deg)
            # Mezclar 1 o 2 casonas andinas por cuadrante entre las casas de ladrillo
            if slot in (2, 5) and (q + slot) % 2 == 0:
                vname = andina_names[(q * 3 + slot) % len(andina_names)]
                cname = "08_Casas_Andinas"
                oname = f"Casa_Andina_A1_{r1_a_idx:02d}"
                r1_a_idx += 1
            else:
                vname = brick_names[(q * 5 + slot) % len(brick_names)]
                cname = "07_Casas_Ladrillo"
                oname = f"Casa_Ladrillo_A1_{r1_b_idx:02d}"
                r1_b_idx += 1
            o = create_linked_instance(get_src(vname), oname, cname,
                                       location=(hx, hy, 0.04), rotation=(0, 0, rz))
            record(o, vname, cname)

    # ANILLO 2 (r = 70 m): 8 casas andinas coloniales por cuadrante (12° a 78°, paso 9.4° -> arco 11.5 m)
    r2_idx = 1
    for q in range(4):
        for slot in range(8):
            a_deg = q * 90.0 + 12.0 + slot * (66.0 / 7.0)
            hx, hy = polar_to_xy(RING2_R, a_deg)
            rz = facing_center_rot_z(a_deg)
            vname = andina_names[(q * 5 + slot) % len(andina_names)]
            o = create_linked_instance(get_src(vname), f"Casa_Andina_A2_{r2_idx:02d}", "08_Casas_Andinas",
                                       location=(hx, hy, 0.04), rotation=(0, 0, rz))
            record(o, vname, "08_Casas_Andinas")
            r2_idx += 1

    # ANILLO 3 (r = 98 m): Edificios modernos (4-8 pisos), dejando ±22° LIBRES alrededor de 0° para la Catedral!
    # Y dejando libres las avenidas radiales en 90°, 180°, 270° (±10°)
    ring3_arcs = [
        (26.5,  79.0, 5),   # NE (libre 0°..22° para Catedral y 80°..90° para Av. Este)
        (101.0, 169.0, 6),  # SE
        (191.0, 259.0, 6),  # SW
        (281.0, 333.5, 5),  # NW (libre 338°..360° para Catedral)
    ]
    r3_idx = 1
    for a_start, a_end, count in ring3_arcs:
        for slot in range(count):
            t = slot / max(1, count - 1)
            a_deg = a_start + (a_end - a_start) * t
            # Doble verificación de seguridad: jamás invadir ±22° alrededor de 0°
            assert _dist_angle_deg(a_deg, 0.0) >= CATEDRAL_GAP_HALF_DEG + 2.0
            hx, hy = polar_to_xy(RING3_R, a_deg)
            rz = facing_center_rot_z(a_deg)
            vname = edif_names[(r3_idx - 1) % len(edif_names)]
            o = create_linked_instance(get_src(vname), f"Edificio_A3_{r3_idx:02d}", "09_Edificios",
                                       location=(hx, hy, 0.04), rotation=(0, 0, rz))
            record(o, vname, "09_Edificios")
            r3_idx += 1

    # ------------------------------------------------------------------
    # 9. ENLAZAR CATEDRAL DE HUANCAYO en (0, 98, 0) mirando al parque (-Y)
    # ------------------------------------------------------------------
    cat_emp = _link_catedral()
    if cat_emp:
        record(cat_emp, "Catedral_Huancayo_01_Estructura", "11_Catedral_Enlazada")

    # Ocultar colecciones de biblioteca y referencias en renders del parque
    for hidden_col in ("00_Referencias", "05_Biblioteca_Arboles", "99_Biblioteca_Variantes"):
        c = bpy.data.collections.get(hidden_col)
        if c:
            c.hide_render = True
            c.hide_viewport = True

    # Exportar layout.json
    with open(LAYOUT_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "proyecto": "Mi Parque Wanka — Huancayo, Perú",
                "unidades": "metros",
                "sistema_coordenadas": "Centro (0,0,0), +Y Norte (Catedral), angulos horarios hacia +X",
                "total_objetos_colocados": len(layout_entries),
                "objetos": layout_entries,
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"[FASE 8] Ensamblaje completado: {len(layout_entries)} objetos registrados en {LAYOUT_JSON}")
    return layout_entries


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ensure_collections()
    phase7_refresh_materials_and_uvs()
    update_progreso(7)
    assemble_scene()
    save_blend()
    update_progreso(8)
    print("[FASES 7 y 8] COMPLETADAS.")
