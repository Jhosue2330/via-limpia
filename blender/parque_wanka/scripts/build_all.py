"""Script maestro: reconstruye Mi Parque Wanka completo de principio a fin (Fases 2 a 12)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from geo_core import clear_scene_completely, ensure_collections, save_blend, update_progreso
from materials_pbr import build_all_materials
from phase2_park_floor import build_park_floor
from phase3_park_kit import build_all_park_kit
from phase4_city_buildings import build_all_city_variants
from phase5_vegetation_and_trees import build_all_native_trees, build_park_vegetation_variants
from phase6_streets_and_backdrop import (
    build_farola_avenida_variant,
    build_streets_and_city_ground,
    build_andean_backdrop,
)
from phase7_8_assemble import phase7_refresh_materials_and_uvs, assemble_scene
from phase9_lighting import build_lighting_rig, export_lighting_json, apply_lighting_mode
from phase10_renders import render_all
from phase11_qa import run_qa
from phase12_write_readme import build_final_readme


def main():
    do_renders = "--skip-renders" not in sys.argv

    print("=== MI PARQUE WANKA: RECONSTRUCCIÓN COMPLETA ===")
    clear_scene_completely()
    ensure_collections()
    mats = build_all_materials()

    # Fase 2
    build_park_floor(mats)
    save_blend()
    update_progreso(2)

    # Fase 3
    build_all_park_kit(mats)
    save_blend()
    update_progreso(3)

    # Fase 4
    build_all_city_variants(mats)
    save_blend()
    update_progreso(4)

    # Fase 5
    build_all_native_trees(mats)
    build_park_vegetation_variants(mats)
    save_blend()
    update_progreso(5)

    # Fase 6
    build_farola_avenida_variant(mats)
    build_streets_and_city_ground(mats)
    build_andean_backdrop(mats)
    save_blend()
    update_progreso(6)

    # Fases 7 y 8
    phase7_refresh_materials_and_uvs()
    update_progreso(7)
    assemble_scene()
    save_blend()
    update_progreso(8)

    # Fase 9
    build_lighting_rig()
    export_lighting_json()
    apply_lighting_mode("dia")
    save_blend()
    update_progreso(9)

    # Fase 11 (QA previo a renders)
    rep = run_qa(check_renders=False)
    if rep["status"] != "PASS":
        raise RuntimeError(f"QA falló con {rep['errores_count']} errores.")

    # Fase 10 (13 Renders)
    if do_renders:
        render_all()
        save_blend()
        update_progreso(10)

    # Fase 11 (QA final con verificación de renders si se ejecutaron)
    rep = run_qa(check_renders=do_renders)
    if rep["status"] != "PASS":
        raise RuntimeError(f"QA final falló con {rep['errores_count']} errores.")
    update_progreso(11)

    # Fase 12 (README técnico final)
    build_final_readme()
    update_progreso(12)

    print("=== RECONSTRUCCIÓN COMPLETA FINALIZADA CON ÉXITO ===")


if __name__ == "__main__":
    main()
