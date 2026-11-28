# Catedral de Huancayo (Perú) — Modelo 3D de Producción en Blender

Modelo arquitectónico 3D a escala real de la **Catedral de Huancayo**, construido en **Blender 5.3** con topología limpia en Quads, flujo de trabajo completamente no destructivo y listo para UV mapping / texturizado PBR, animación, renderizado fotorrealista o exportación a motores en tiempo real.

## Archivo Principal
- `catedral_huancayo.blend` (con las vistas ortográficas de referencia empaquetadas).

## Estándares de Producción
- **Unidades**: Sistema Métrico (`METERS`), Escala de unidad `1.0`.
- **Dimensiones reales**: `45.83 m` (ancho total incl. capillas/anexos laterales) × `59.50 m` (largo) × `37.65 m` (altura total de las torres con cruz).
- **Punto de pivote**: `Catedral_Root` ubicado exactamente en `(0.0, 0.0, 0.0)` — centro de la base de la fachada principal (orientada hacia `-Y`).
- **Topología limpia**:
  - **Malla base (Mid-Poly)**: `15,373` polígonos — **99.83% Quads**, `0` N-gones.
  - **Malla evaluada (con modificadores)**: `223,412` polígonos — **99.11% Quads**.
  - **Normales hacia afuera**, `Merge by Distance` aplicado, `Scale = (1, 1, 1)` en todos los objetos, UVs arquitectónicas limpias y atributo `crease_edge` configurado en todas las aristas.
- **Flujo No Destructivo**:
  - `Mirror_X`: fachada central, pilastras corintias, entablamento, frontón, puertas, techo de la nave, crucero, ábside y sacristías traseras.
  - `Array_Radial` + `Cupula_Array_Empty` (45° × 8): tambor octogonal, 8 gajos de la cúpula central y 8 nervaduras blancas prominentes.
  - `Solidify`: muros de la nave (`0.85 m`) y cubierta inclinada a dos aguas (`0.38 m`).
  - `Subdivision Surface` (`use_creases=True`): nivel `1` en visor / `1–2` en render; se puede bajar a `0` para uso en tiempo real.
  - `Bevel` (limitado por ángulo `32°`, `2` segmentos, `MITER_ARC`) + `Weighted Normal` (`keep_sharp=True`).

## Estructura del Outliner
- `Catedral_Huancayo`
  - `00_Referencias`: Empties de referencia ortográfica (`Frontal`, `Lateral`, `Posterior`, `Superior`), ocultos por defecto para no obstruir la vista.
  - `01_Estructura` (todo emparentado a `Catedral_Root`):
    - `Fachada_Principal`: `Fachada_Central_Geo`, `Fachada_Pilastras_Corintias_Geo`, `Fachada_Entablamento_Fronton_Geo`, `Fachada_Puerta_Principal_Geo`, `Fachada_Puertas_Laterales_Geo`, `Fachada_Oculo_Geo`
    - `Torres`: `Torre_Izq_Geo`, `Torre_Der_Geo`, `Torre_Izq_Reloj_Geo`, `Torre_Der_Campana_Geo`
    - `Nave_y_Crucero`: `Nave_Geo`, `Nave_Ventanas_y_Zocalo_Geo`, `Nave_Techo_Geo`, `Crucero_y_Abside_Geo`, `Anexos_Laterales_Geo`
    - `Cupula_Central`: `Cupula_Array_Empty`, `Cupula_Tambor_Geo`, `Cupula_Geo`, `Cupula_Linterna_Geo`
    - `Detalles_Ornamento`: `Cruz_Torre_Izq_Geo`, `Cruz_Torre_Der_Geo`, `Cruz_Fachada_Geo`, `Cruz_Cupula_Geo`, `Molduras_y_Remates_Geo`
  - `02_Escena_Render`:
    - `Camaras`: 9 cámaras (Perspectiva Principal, Izquierda, Aérea, 4 Ortográficas y 2 de Detalle)
    - `Luces`: `Sol_Principal` + cielo físico a la altitud real de Huancayo (`3,259 m`)

## Reconstrucción desde Scripts
```bash
SKIP_RENDER=1 blender -b --python scripts/build_catedral.py
```
