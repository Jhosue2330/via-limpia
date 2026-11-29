"""Fase 11: Control de calidad automatizado completo sobre parque_wanka.blend."""
import json
import math
import os
import struct
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector

from config import (
    BLEND_PATH,
    CATEDRAL_BLEND,
    QA_JSON,
    RENDERS_DIR,
    LAYOUT_JSON,
    LIGHTING_JSON,
    COLLECTIONS,
    SPECIAL_MATERIALS,
    TREE_SPECIES,
    BUDGETS,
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
    CATEDRAL_POS,
    CATEDRAL_GAP_HALF_DEG,
    LETTERS_RADIUS,
    LETTERS_ANGLE_CENTER,
    RADIAL_AVE_WIDTH,
    polar_to_xy,
)
from geo_core import update_progreso

EXPECTED_RENDERS = [
    "01_aerea_dia.png",
    "02_plaza_hacia_catedral.png",
    "03_letras_huancayo.png",
    "04_altura_avenida.png",
    "05_atardecer.png",
    "06_noche.png",
    "07_planta_ortografica.png",
    "08_hoja_casas.png",
    "09_hoja_edificios.png",
    "10_hoja_mobiliario_letras.png",
    "11_hoja_arboles.png",
    "12_hoja_vegetacion.png",
    "13_wireframe.png",
]


def _classify_budget_by_name(mesh_name: str):
    """Devuelve (categoria, presupuesto_individual_o_None) a partir del nombre canónico de la malla."""
    n = mesh_name
    if n == "Pileta_Colonial":
        return ("pileta", BUDGETS["pileta"])
    if n == "Letras_HUANCAYO":
        return ("letras_huancayo", BUDGETS["letras_huancayo"])
    if n == "Arco_Mi_Parque_Wanka":
        return ("arco_entrada", BUDGETS["arco_entrada"])
    if n == "Parcela":
        return ("parcela", BUDGETS["parcela"])
    if n == "Banca_Parque":
        return ("banca", BUDGETS["banca"])
    if n == "Farol_Parque":
        return ("farol_parque", BUDGETS["farol_parque"])
    if n == "Farola_Avenida":
        return ("farola_avenida", BUDGETS["farola_avenida"])
    if n == "Tachos_Reciclaje":
        return ("tachos_reciclaje", BUDGETS["tachos_reciclaje"])
    if n.startswith("Casa_Ladrillo_"):
        return ("casa_ladrillo", BUDGETS["casa_ladrillo"])
    if n.startswith("Casa_Andina_"):
        return ("casa_andina", BUDGETS["casa_andina"])
    if n.startswith("Edificio_Moderno_") or n.startswith("Edificio_"):
        return ("edificio", BUDGETS["edificio"])
    if n.startswith("Vehiculo_"):
        return ("vehiculo", BUDGETS["vehiculo"])
    for sp in TREE_SPECIES:
        for st in range(5):
            if n == f"{sp}_{st}":
                return (f"arbol_etapa_{st}", BUDGETS[f"arbol_etapa_{st}"])
    if any(n.startswith(p) for p in ("Arbusto_", "Seto_", "Macizo_Flores_", "Mata_Ichu_", "Roca_Decorativa_", "Arbol_Calle_")):
        return ("vegetacion_item", BUDGETS["vegetacion_item"])
    if n in ("Plaza_Central_Piedra", "Caminos_Rectos_Piedra", "Camino_Circular_Piedra", "Cesped_Cuidado", "Pradera_Natural"):
        return ("piso_parque", None)
    if n in ("Avenida_Circular_Asfalto", "Veredas_Circulares_y_Sardineles", "Avenidas_Radiales_y_Veredas", "Suelo_Urbano_y_Jardineras"):
        return ("calles_y_suelo", None)
    if n in ("Cerros_Andinos", "Cordillera_Huaytapallana", "Nubes_3D_Andinas", "Suelo_Valle_Mantaro"):
        return ("fondo_montanas_nubes", None)
    if n == "Banderines_Parque":
        return ("mobiliario_extra", None)
    return ("otros", None)


def _check_closed_island_normals(bm) -> int:
    """Cuenta cuántas islas cerradas (manifold) tienen volumen con signo negativo (normales invertidas)."""
    bm.faces.ensure_lookup_table()
    visited = set()
    inverted_islands = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        island = []
        visited.add(f.index)
        is_closed = True
        while stack:
            cur = stack.pop()
            island.append(cur)
            for e in cur.edges:
                if len(e.link_faces) != 2:
                    is_closed = False
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        if is_closed:
            vol = 0.0
            for fi in island:
                v0 = fi.verts[0].co
                for k in range(1, len(fi.verts) - 1):
                    v1 = fi.verts[k].co
                    v2 = fi.verts[k + 1].co
                    vol += v0.dot(v1.cross(v2)) / 6.0
            if vol < -1e-6:
                inverted_islands += 1
    return inverted_islands


def _check_renders_on_disk():
    """Verifica existencia y resolución 1920x1080 de los 13 renders finales."""
    renders_info = {}
    missing = []
    bad_res = []
    for fname in EXPECTED_RENDERS:
        fpath = os.path.join(RENDERS_DIR, fname)
        if not os.path.exists(fpath) or os.path.getsize(fpath) == 0:
            missing.append(fname)
            continue
        with open(fpath, "rb") as f:
            hdr = f.read(24)
        if len(hdr) < 24 or hdr[:8] != b"\x89PNG\r\n\x1a\n":
            bad_res.append(f"{fname} (PNG inválido)")
            continue
        w, h = struct.unpack(">II", hdr[16:24])
        renders_info[fname] = {"width": w, "height": h, "bytes": os.path.getsize(fpath)}
        if (w, h) != (1920, 1080):
            bad_res.append(f"{fname} ({w}x{h} != 1920x1080)")
    return renders_info, missing, bad_res


def run_qa(check_renders: bool = True):
    """Ejecuta todas las auditorías técnicas y devuelve reporte detallado."""
    errors = []
    warnings = []
    scene = bpy.context.scene

    # 1. Unidades métricas y escala 1.0
    if scene.unit_settings.system != 'METRIC' or abs(scene.unit_settings.scale_length - 1.0) > 1e-5:
        errors.append(f"Unidades incorrectas: {scene.unit_settings.system}, scale={scene.unit_settings.scale_length}")

    # 2. Colecciones exactas, bibliotecas ocultas en render y cero residuos temporales
    missing_cols = [c for c in COLLECTIONS if bpy.data.collections.get(c) is None]
    if missing_cols:
        errors.append(f"Colecciones faltantes: {missing_cols}")

    for hidden_col in ("99_Biblioteca_Variantes", "05_Biblioteca_Arboles"):
        cobj = bpy.data.collections.get(hidden_col)
        if cobj is not None and not cobj.hide_render:
            errors.append(f"La colección de biblioteca {hidden_col} debe estar oculta en render (hide_render=True)")

    temp_cols = [c.name for c in bpy.data.collections if c.library is None and ("_Temp" in c.name or "Studio" in c.name)]
    if temp_cols:
        errors.append(f"Colecciones temporales residuales: {temp_cols}")

    orphan_meshes = [m.name for m in bpy.data.meshes if m.library is None and m.users == 0]
    orphan_mats = [m.name for m in bpy.data.materials if m.library is None and m.users == 0]
    if orphan_meshes:
        warnings.append(f"Mallas huérfanas sin usuarios: {len(orphan_meshes)}")
    if orphan_mats:
        warnings.append(f"Materiales huérfanos sin usuarios: {len(orphan_mats)}")

    # 3. Materiales locales nombrados Mat_<Nombre> y materiales especiales fijos presentes y asignados
    local_mats = [m for m in bpy.data.materials if m.library is None]
    bad_mat_names = [m.name for m in local_mats if not m.name.startswith("Mat_")]
    if bad_mat_names:
        errors.append(f"Materiales sin prefijo 'Mat_': {bad_mat_names}")

    special_mat_usage = {}
    for sm in SPECIAL_MATERIALS:
        m = bpy.data.materials.get(sm)
        if m is None:
            errors.append(f"Material especial faltante: {sm}")
            special_mat_usage[sm] = 0
        else:
            users = sum(
                1 for o in bpy.data.objects
                if o.library is None and o.type == 'MESH' and any(s.material == m for s in o.material_slots)
            )
            special_mat_usage[sm] = users
            if users == 0:
                errors.append(f"Material especial {sm} existe pero no está asignado a ningún objeto")

    # 4. Auditar todas las mallas únicas (indexadas por nombre canónico de Mesh datablock)
    checked_meshes = {}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    unique_stats = {}
    col_tris = {c: 0 for c in COLLECTIONS}
    total_scene_tris = 0
    total_unique_tris = 0
    inverted_normal_meshes = 0
    total_ngons = 0
    total_loose_verts = 0
    total_dup_faces = 0

    for obj in bpy.data.objects:
        if obj.library is not None:
            continue
        if obj.type == 'MESH':
            # Escala aplicada (1,1,1)
            sx, sy, sz = obj.scale
            if max(abs(sx - 1.0), abs(sy - 1.0), abs(sz - 1.0)) > 1e-4:
                errors.append(f"Escala sin aplicar en {obj.name}: {(sx, sy, sz)}")

            # Modificadores prohibidos en versión de juego
            for mod in obj.modifiers:
                if mod.type == 'SUBSURF' and (mod.levels > 0 or mod.render_levels > 0):
                    errors.append(f"SUBSURF activo en {obj.name}")
                if mod.type == 'BEVEL' and mod.segments > 1:
                    errors.append(f"BEVEL > 1 segmento en {obj.name}: {mod.segments}")

            # Análisis de malla (una vez por datablock Mesh, usando mdata.name canónico)
            mdata = obj.data
            if mdata.name not in checked_meshes:
                oe = obj.evaluated_get(depsgraph)
                me = oe.to_mesh()
                ngons = sum(1 for p in me.polygons if len(p.vertices) > 4)
                tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
                quads = sum(1 for p in me.polygons if len(p.vertices) == 4)
                polys = len(me.polygons)
                oe.to_mesh_clear()

                bm = bmesh.new()
                bm.from_mesh(mdata)
                loose_v = sum(1 for v in bm.verts if not v.link_faces)
                face_keys = set()
                dup_faces = 0
                for f in bm.faces:
                    key = tuple(sorted(v.index for v in f.verts))
                    if key in face_keys:
                        dup_faces += 1
                    else:
                        face_keys.add(key)
                inv_islands = _check_closed_island_normals(bm)
                bm.free()

                has_uv = len(mdata.uv_layers) > 0
                has_mats = len(mdata.materials) > 0
                checked_meshes[mdata.name] = {
                    "tris": tris,
                    "polys": polys,
                    "quads": quads,
                    "ngons": ngons,
                    "loose_verts": loose_v,
                    "dup_faces": dup_faces,
                    "inverted_islands": inv_islands,
                    "has_uv": has_uv,
                    "has_mats": has_mats,
                }
                total_unique_tris += tris
                total_ngons += ngons
                total_loose_verts += loose_v
                total_dup_faces += dup_faces
                if inv_islands > 0:
                    inverted_normal_meshes += 1

                if ngons > 0:
                    errors.append(f"N-gones ({ngons}) en malla {mdata.name}")
                if loose_v > 0:
                    errors.append(f"Vértices sueltos ({loose_v}) en malla {mdata.name}")
                if dup_faces > 0:
                    errors.append(f"Caras duplicadas ({dup_faces}) en malla {mdata.name}")
                if inv_islands > 0:
                    errors.append(f"Normales invertidas ({inv_islands} islas cerradas) en malla {mdata.name}")
                if not has_uv:
                    errors.append(f"Sin mapa UV en malla {mdata.name}")
                if not has_mats:
                    errors.append(f"Sin material asignado en {mdata.name}")

                cat, bmax = _classify_budget_by_name(mdata.name)
                unique_stats[mdata.name] = {
                    "mesh": mdata.name,
                    "tris": tris,
                    "quad_pct": round(100.0 * quads / max(1, polys), 2),
                    "categoria": cat,
                    "presupuesto": bmax,
                }
                if bmax is not None and tris > bmax:
                    errors.append(f"Presupuesto excedido en {mdata.name}: {tris} > {bmax}")

            # Acumular triángulos por colección
            st_tris = checked_meshes[mdata.name]["tris"]
            for c in obj.users_collection:
                if c.name in col_tris:
                    col_tris[c.name] += st_tris
                if c.name not in ("99_Biblioteca_Variantes", "05_Biblioteca_Arboles", "00_Referencias"):
                    total_scene_tris += st_tris

    # Calcular triángulos informativos de la Catedral enlazada (sin mezclar con presupuestos propios)
    catedral_linked_tris = 0
    for obj in bpy.data.objects:
        if obj.library is not None and obj.type == 'MESH':
            oe = obj.evaluated_get(depsgraph)
            me = oe.to_mesh()
            catedral_linked_tris += sum(max(0, len(p.vertices) - 2) for p in me.polygons)
            oe.to_mesh_clear()

    # 5. Verificar presupuestos agregados por categoría
    if col_tris["01_Suelo_y_Plaza"] > BUDGETS["park_floor"]:
        errors.append(f"Piso del parque excede presupuesto: {col_tris['01_Suelo_y_Plaza']} > {BUDGETS['park_floor']}")

    calles_suelo_tris = sum(
        checked_meshes[o.data.name]["tris"]
        for o in bpy.data.collections["06_Calles"].objects
        if o.type == 'MESH' and not o.name.startswith("Farola_Avenida_")
    )
    if calles_suelo_tris > BUDGETS["calles_y_suelo"]:
        errors.append(f"Calles y suelo exceden presupuesto: {calles_suelo_tris} > {BUDGETS['calles_y_suelo']}")

    if col_tris["12_Fondo_Montanas_Cielo"] > BUDGETS["fondo_montanas_nubes"]:
        errors.append(f"Fondo excede presupuesto: {col_tris['12_Fondo_Montanas_Cielo']} > {BUDGETS['fondo_montanas_nubes']}")

    # 6. Verificar los 40 árboles exactos (<especie>_0..4) en 05_Biblioteca_Arboles y sus pivotes
    tree_col = bpy.data.collections.get("05_Biblioteca_Arboles")
    tree_names = {o.name for o in tree_col.objects} if tree_col else set()
    for sp in TREE_SPECIES:
        for st in range(5):
            tn = f"{sp}_{st}"
            if tn not in tree_names:
                errors.append(f"Árbol faltante en 05_Biblioteca_Arboles: {tn}")

    # 7. Verificar pivotes y orientación de fachadas (-Y) en 99_Biblioteca_Variantes
    lib_col = bpy.data.collections.get("99_Biblioteca_Variantes")
    if lib_col:
        for o in lib_col.objects:
            if o.type != 'MESH':
                continue
            bb = [Vector(c) for c in o.bound_box]
            min_z = min(v.z for v in bb)
            min_y = min(v.y for v in bb)
            max_y = max(v.y for v in bb)
            min_x = min(v.x for v in bb)
            max_x = max(v.x for v in bb)
            if abs(min_z) > 0.15:
                errors.append(f"Pivote Z desplazado en biblioteca {o.name}: min_z={min_z:.3f}")
            if any(o.name.startswith(p) for p in ("Casa_Ladrillo_", "Casa_Andina_", "Edificio_Moderno_")):
                if min_y < -2.0 or max_y < 3.0 or abs(min_x + max_x) > 0.5:
                    errors.append(
                        f"Fachada/pivote incorrecto en {o.name}: x=[{min_x:.2f},{max_x:.2f}], y=[{min_y:.2f},{max_y:.2f}]"
                    )

    # 8. Verificar que TODAS las casas y edificios usan Mat_Vidrio_Ventana
    for obj in bpy.data.objects:
        if obj.library is None and obj.type == 'MESH' and any(
            obj.name.startswith(p) for p in ("Casa_Ladrillo_", "Casa_Andina_", "Edificio_")
        ):
            mnames = {s.material.name for s in obj.material_slots if s.material}
            if "Mat_Vidrio_Ventana" not in mnames:
                errors.append(f"Falta Mat_Vidrio_Ventana en {obj.name}")

    # 9. Auditoría de coordenadas EXACTAS de la distribución y enlace de Catedral
    def check_pos(obj_name, exp_xy, tol=0.05):
        o = bpy.data.objects.get(obj_name)
        if o is None:
            errors.append(f"Objeto esperado faltante: {obj_name}")
            return None
        d = math.hypot(o.location.x - exp_xy[0], o.location.y - exp_xy[1])
        if d > tol:
            errors.append(
                f"Posición desviada en {obj_name}: actual=({o.location.x:.2f},{o.location.y:.2f}) "
                f"esperado=({exp_xy[0]:.2f},{exp_xy[1]:.2f})"
            )
        return o

    check_pos("Pileta_Colonial", (0.0, 0.0))
    check_pos("Letras_HUANCAYO", polar_to_xy(LETTERS_RADIUS, LETTERS_ANGLE_CENTER))

    arco = bpy.data.objects.get("Arco_Mi_Parque_Wanka")
    if arco is None:
        errors.append("Objeto esperado faltante: Arco_Mi_Parque_Wanka")
    elif abs(arco.location.x) > 0.1 or arco.location.y > -30.0:
        errors.append(f"Arco_Mi_Parque_Wanka fuera del camino sur (180°): {tuple(arco.location)}")

    cat_obj = check_pos("Catedral_de_Huancayo", (CATEDRAL_POS[0], CATEDRAL_POS[1]))
    if cat_obj is not None:
        if cat_obj.instance_type != 'COLLECTION' or cat_obj.instance_collection is None:
            errors.append("Catedral_de_Huancayo no es una instancia de colección enlazada")
        elif cat_obj.instance_collection.library is None:
            errors.append("La colección de Catedral_de_Huancayo no proviene de un enlace externo (Link)")
        else:
            lib_fp = bpy.path.abspath(cat_obj.instance_collection.library.filepath)
            if os.path.normpath(lib_fp) != os.path.normpath(CATEDRAL_BLEND):
                errors.append(f"Biblioteca enlazada de Catedral inesperada: {lib_fp}")

    for i, a in enumerate(PLOT_ANGLES, 1):
        check_pos(f"Parcela_{i:02d}", polar_to_xy(PLOT_RADIUS, a))
    for i, a in enumerate(BENCH_ANGLES, 1):
        check_pos(f"Banca_Parque_{i:02d}", polar_to_xy(BENCH_RADIUS, a))
    for i, a in enumerate(PARK_LAMP_ANGLES, 1):
        xy = polar_to_xy(PARK_LAMP_RADIUS, a)
        check_pos(f"Farol_Parque_{i:02d}", xy)
        emp = check_pos(f"Luz_Farol_Parque_{i:02d}", xy)
        if emp is not None and abs(emp.location.z - PARK_LAMP_BULB_Z) > 0.15:
            errors.append(f"Altura de foco {emp.name} fuera de z≈{PARK_LAMP_BULB_Z}: z={emp.location.z:.2f}")
    for i, a in enumerate(AVE_LAMP_ANGLES, 1):
        check_pos(f"Farola_Avenida_{i:02d}", polar_to_xy(AVE_LAMP_RADIUS, a))
        emp = bpy.data.objects.get(f"Luz_Farola_Avenida_{i:02d}")
        if emp is None:
            errors.append(f"Falta Empty Luz_Farola_Avenida_{i:02d}")

    # Verificar anillos 1 (r=52 m), 2 (r=70 m), 3 (r=98 m) y pasillos libres
    anillo_counts = {
        "anillo_1_ladrillo": 0,
        "anillo_1_andinas": 0,
        "anillo_2_andinas": 0,
        "anillo_3_edificios": 0,
        "vehiculos_avenida_circular": 0,
        "vehiculos_avenidas_radiales": 0,
    }
    half_ave_clear = RADIAL_AVE_WIDTH * 0.5

    for obj in bpy.data.collections["07_Casas_Ladrillo"].objects:
        r = math.hypot(obj.location.x, obj.location.y)
        if abs(r - RING1_R) > 0.5:
            errors.append(f"Casa ladrillo {obj.name} fuera de r=52 m: r={r:.2f}")
        else:
            anillo_counts["anillo_1_ladrillo"] += 1
        if min(abs(obj.location.x), abs(obj.location.y)) < half_ave_clear:
            errors.append(f"Casa ladrillo {obj.name} invade una avenida radial")

    for obj in bpy.data.collections["08_Casas_Andinas"].objects:
        r = math.hypot(obj.location.x, obj.location.y)
        if abs(r - RING1_R) <= 0.5:
            anillo_counts["anillo_1_andinas"] += 1
        elif abs(r - RING2_R) <= 0.5:
            anillo_counts["anillo_2_andinas"] += 1
        else:
            errors.append(f"Casa andina {obj.name} fuera de r=52/70 m: r={r:.2f}")
        if min(abs(obj.location.x), abs(obj.location.y)) < half_ave_clear:
            errors.append(f"Casa andina {obj.name} invade una avenida radial")

    for obj in bpy.data.collections["09_Edificios"].objects:
        r = math.hypot(obj.location.x, obj.location.y)
        if abs(r - RING3_R) > 0.5:
            errors.append(f"Edificio {obj.name} fuera de r=98 m: r={r:.2f}")
        else:
            anillo_counts["anillo_3_edificios"] += 1
        ang = (math.degrees(math.atan2(obj.location.x, obj.location.y))) % 360.0
        dist0 = abs(((ang + 180.0) % 360.0) - 180.0)
        if dist0 < CATEDRAL_GAP_HALF_DEG:
            errors.append(f"Edificio {obj.name} invade pasillo ±22° de la Catedral: ang={ang:.1f}°")
        if min(abs(obj.location.x), abs(obj.location.y)) < half_ave_clear:
            errors.append(f"Edificio {obj.name} invade una avenida radial")

    for obj in bpy.data.collections["10_Vehiculos"].objects:
        r = math.hypot(obj.location.x, obj.location.y)
        if 40.0 <= r <= 48.0:
            anillo_counts["vehiculos_avenida_circular"] += 1
        else:
            anillo_counts["vehiculos_avenidas_radiales"] += 1

    # 10. Verificar renders y JSONs en disco
    renders_info, missing_renders, bad_res_renders = _check_renders_on_disk()
    if check_renders:
        if missing_renders:
            errors.append(f"Renders faltantes: {missing_renders}")
        if bad_res_renders:
            errors.append(f"Renders con resolución/formato incorrecto: {bad_res_renders}")
    if not os.path.exists(LAYOUT_JSON) or os.path.getsize(LAYOUT_JSON) == 0:
        errors.append("Falta layout.json")
    if not os.path.exists(LIGHTING_JSON) or os.path.getsize(LIGHTING_JSON) == 0:
        errors.append("Falta iluminacion.json")

    # Resúmenes por categoría de variantes únicas
    cat_unique_tris = {}
    for v in unique_stats.values():
        c = v["categoria"]
        cat_unique_tris[c] = cat_unique_tris.get(c, 0) + v["tris"]

    status = "PASS" if len(errors) == 0 else "FAIL"
    report = {
        "status": status,
        "errores_count": len(errors),
        "warnings_count": len(warnings),
        "errores": errors,
        "warnings": warnings,
        "escena_activa": {
            "mundo": scene.world.name if scene.world else None,
            "camara": scene.camera.name if scene.camera else None,
            "exposicion_ev": round(scene.view_settings.exposure, 3),
            "unidades": f"{scene.unit_settings.system} (scale={scene.unit_settings.scale_length})",
        },
        "calidad_topologia": {
            "ngons_totales": total_ngons,
            "vertices_sueltos_totales": total_loose_verts,
            "caras_duplicadas_totales": total_dup_faces,
            "mallas_normales_invertidas": inverted_normal_meshes,
            "materiales_locales_count": len(local_mats),
            "materiales_especiales_uso": special_mat_usage,
        },
        "distribucion_anillos": anillo_counts,
        "renders_verificados": {
            "total": len(renders_info),
            "esperados": len(EXPECTED_RENDERS),
            "archivos": renders_info,
        },
        "totales": {
            "mallas_unicas": len(checked_meshes),
            "triangulos_mallas_unicas": total_unique_tris,
            "triangulos_escena_instanciada": total_scene_tris,
            "triangulos_catedral_enlazada": catedral_linked_tris,
            "calles_y_suelo_tris": calles_suelo_tris,
            "por_coleccion": col_tris,
            "mallas_unicas_por_categoria": dict(sorted(cat_unique_tris.items())),
        },
        "variantes": dict(sorted(unique_stats.items())),
    }

    with open(QA_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("=" * 68)
    print(f"[QA] RESULTADO: {status} | Errores: {len(errors)} | Warnings: {len(warnings)}")
    print(f"[QA] Topología: ngons={total_ngons}, sueltos={total_loose_verts}, dup={total_dup_faces}, "
          f"normales_inv={inverted_normal_meshes}")
    print(f"[QA] Materiales locales: {len(local_mats)} | Especiales: {special_mat_usage}")
    print(f"[QA] Mallas únicas: {len(checked_meshes)} ({total_unique_tris:,} tris)")
    print(f"[QA] Escena instanciada (sin Catedral): {total_scene_tris:,} tris | Catedral enlazada: {catedral_linked_tris:,} tris")
    print(f"[QA] Anillos: {anillo_counts}")
    print(f"[QA] Renders 1920x1080 verificados: {len(renders_info)}/{len(EXPECTED_RENDERS)}")
    print(f"[QA] Por colección:")
    for c, t in col_tris.items():
        if t > 0:
            print(f"     - {c:28s}: {t:>7,} tris")
    if errors:
        print("[QA] ERRORES DETECTADOS:")
        for e in errors:
            print("  *", e)
    if warnings:
        print("[QA] WARNINGS:")
        for w in warnings:
            print("  !", w)
    print("=" * 68)
    return report


if __name__ == "__main__":
    skip_renders = "--skip-render-check" in sys.argv
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    rep = run_qa(check_renders=not skip_renders)
    if rep["status"] == "PASS":
        update_progreso(11)
        if rep["renders_verificados"]["total"] == len(EXPECTED_RENDERS):
            update_progreso(10)
    else:
        sys.exit(1)
