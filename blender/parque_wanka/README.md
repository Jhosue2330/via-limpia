# Mi Parque Wanka — Entorno 3D Completo (Huancayo, Perú)

Entorno 3D completo de calidad profesional estilo **estilizado-realista** para videojuego educativo en navegador sobre el cuidado ambiental de Huancayo, modelado y texturizado **100 % proceduralmente** en **Blender 5.3** mediante scripts Python (`bpy`/`bmesh`).

---

## 1. Resumen Ejecutivo y Control de Calidad

- **Estado del Control de Calidad (`scripts/phase11_qa.py`)**: **`PASS`** (`0` errores, `0` advertencias).
- **Mallas únicas (biblioteca + piezas únicas)**: `97` mallas · **`127,072` triángulos**.
- **Escena ensamblada instanciada** (sin contar la Catedral enlazada): **`402,172` triángulos** · **`366` objetos colocados** mediante duplicados enlazados (`Alt+D`).
- **Catedral de Huancayo enlazada (`Link`)**: **`450,414` triángulos** (instancia directa de `01_Estructura` desde `catedral_huancayo.blend`, archivo original intacto).
- **Estado guardado del `.blend`**: Mundo `Mundo_Dia`, cámara `Cam_01_Aerea_Dia`, exposición `-0.25 EV`, unidades `METRIC (scale=1.0)`.
- **Estándares técnicos cumplidos al 100 %**:
  - Unidades métricas (`scale_length = 1.0`), escala aplicada `(1, 1, 1)` en todos los objetos.
  - Topología limpia basada en quads (`100.0 %`), **0 n-gones**, **0 vértices sueltos**, **0 caras duplicadas**, **0 mallas con normales invertidas**.
  - **Versión de juego**: sin Subdivision Surface (`SUBSURF`), sin biseles mayores a 1 segmento.
  - Mapa UV limpio sin solapes (`UVMap` vía Smart UV Project) en cada malla.
  - `99` materiales PBR `Principled BSDF` procedurales (`Mat_<Nombre>`) + los 4 materiales especiales de nombre fijo: `Mat_Vidrio_Ventana`, `Mat_Foco`, `Mat_Agua`, `Mat_Letras_Luz`.
  - Pivotes en el centro de la base (`z = 0`); en casas y edificios en el centro de la línea de fachada mirando hacia `-Y`.
  - Empties marcadores de luz en todos los focos: `Luz_Farol_Parque_01..08` (8) y `Luz_Farola_Avenida_01..24` (24).
  - Renders finales verificados: `13/13` tomas en Cycles CPU con OpenImageDenoise a `1920×1080`.

---

## 2. Referencias Visuales Utilizadas y Qué se Tomó de Cada Una

Las fotografías descargadas se guardaron en `references/` con sus enlaces completos en `references/FUENTES.md`. Se usaron **solo como referencia visual** (no como texturas ni modelos descargados).

| Referencia | Qué se tomó para el modelado y dirección de arte |
|---|---|
| `plaza_pileta_03.jpg` (Pileta central de la Plaza de la Constitución y Catedral de noche) | Diseño octogonal abocinado de la `Pileta_Colonial` con reborde claro, paneles rehundidos y ménsulas esquineras; fuste central de bronce con dos copas escalonadas y remate escultórico; atmósfera nocturna con iluminación cálida ascendente sobre la Catedral. |
| `plaza_constitucion_02.jpg` (Mobiliario, pisos y entorno de la Plaza de la Constitución) | Bancas coloniales de hierro forjado y madera; faroles coloniales de fuste estriado bronce con doble linterna acristalada; pisos de laja gris enmarcados con piedra terracota rosada; banderines triangulares festivos; casonas de tonos ocres/crema con tejas de arcilla; combis blancas y mototaxis azules. |
| `plaza_constitucion_01.jpg` (Edificios modernos y veredas) | Composición de fachadas contemporáneas de 4 a 8 pisos con ventanales corridos y franjas terracota/blanco, veredas de concreto con sardineles amarillos y jardineras florales. |
| `jiron_real_huancayo_01.jpg` (Calle / Jirón Real histórico) | Ritmo de casonas coloniales-republicanas con zócalo de piedra, balcones corridos y de cajón en madera oscura, portones y techos de teja a dos aguas con aleros. |
| `identidad_wanka_01.jpg` y `identidad_wanka_02.jpg` (Parque de la Identidad Wanka) | Estética festiva de identidad wanka, combinaciones cromáticas textiles del valle del Mantaro aplicadas a las letras `HUANCAYO` y al arco de entrada, y perfil de casas de ladrillo expuesto al fondo. |
| `huaytapallana_01.jpg` y `huaytapallana_02.jpg` (Cordillera y Nevado Huaytapallana) | Capas cromáticas del horizonte: valle verde, cerros cercanos ocres/oliva (`r ≈ 175 m`), cordillera media gris-parda (`r ≈ 280 m`) y picos escarpados del Nevado Huaytapallana cubiertos de nieve hacia el noreste bajo cielo azul andino intenso. |
| Catedral de Huancayo local (`catedral_huancayo.blend`) | Referencia de calidad mínima y colección enlazada `01_Estructura` en `(0, 98, 0)` mirando a `-Y`. |
| Referencias locales de árboles (`referencias/arboles/`, 8 especies × 5 etapas) | Arquitectura orgánica, proporciones, cortezas, copas, flores y frutos de `cantuta`, `molle`, `aliso`, `quishuar`, `chachacomo`, `tara`, `quenua` y `puya` a lo largo de las etapas 0 a 4. |

---

## 3. Medidas Exactas de la Distribución

Centro de la pileta = `(0, 0, 0)` · `+Y` = Norte (hacia la Catedral) · Ángulos horarios desde `+Y` hacia `+X`: `(r·sin a, r·cos a, 0)`.

| Zona / Elemento | Medidas y Coordenadas Exactas |
|---|---|
| Plaza central de piedra | Círculo `r = 9.0 m` con franja decorativa terracota (`r = 8.15..8.75 m`) y borde (`r = 8.75..9.0 m`) |
| Pileta colonial central | Centro `(0, 0, 0)`, tazón octogonal `r = 4.6 m`, alto tazón `0.74 m`, alto total `2.92 m` |
| 4 caminos rectos de piedra | Ángulos `0°, 90°, 180°, 270°`, ancho `2.6 m`, desde `r = 4.5 m` hasta `r = 38.5 m` |
| Camino circular | Radio `16.9 m`, ancho `1.4 m` (`r = 16.2..17.6 m`) con bordes interrumpidos en cruces |
| 12 parcelas para árboles | Radio `13.5 m`, ángulos `15° + 30°·i` (`i = 0..11`); tierra Ø `3.0 m`, borde madera `r = 1.6 m`, ancho `0.22 m`, alto `0.12 m` |
| 4 bancas coloniales | Radio `6.5 m`, ángulos `45°, 135°, 225°, 315°`, mirando a la pileta |
| 8 faroles del parque | Radio `18.7 m`, ángulos `22.5° + 45°·i`, foco y Empty `Luz_Farol_Parque_01..08` a `z = 4.6 m` + banderines festivos |
| Césped y pradera | Césped cuidado `r = 9.0..24.0 m`; pradera natural ondulada `r = 24.0..38.5 m` |
| Letras 3D `HUANCAYO` | Arco en pradera NE a `r = 32.0 m`, de `25°` a `65°` (centradas en `45°`), mirando a la pileta; altura letras `2.2 m`, grosor `0.5 m`, sobre base jardinera de `0.48 m` |
| Arco de entrada y reciclaje | `Arco_Mi_Parque_Wanka` en camino sur (`180°`, `y = -35.8 m`, luz libre `3.6 m`); 4 estaciones `Tachos_Reciclaje` (verde, amarillo, azul, rojo) cerca de las bancas |
| Calles y veredas | Vereda interior `r = 38.5..40.0 m`, avenida circular de asfalto `r = 40.0..47.0 m` (línea amarilla `r = 43.5 m`), vereda exterior `r = 47.0..49.0 m`, sardineles, rampas, sumideros y pasos de cebra en los 4 cruces |
| 4 avenidas radiales | `0°, 90°, 180°, 270°`, ancho `9.8 m`, desde `r = 49.0 m` hasta `r = 135.0 m`, con veredas de `2.2 m` a ambos lados |
| 24 farolas de avenida | Radio `48.2 m`, ángulos `7.5° + 15°·i`, brazo hacia la pista circular + Empties `Luz_Farola_Avenida_01..24` |
| Vehículos estacionados | `11` vehículos genéricos sin marcas (`8` en la avenida circular y `3` en las avenidas radiales): `Vehiculo_Auto`, `Vehiculo_Combi`, `Vehiculo_Mototaxi` |
| Anillo 1 ciudad (`r = 52 m`) | `20` casas de ladrillo (`2–3` pisos, con tanques azules) + `4` casas andinas mezcladas, fachadas mirando al parque |
| Anillo 2 ciudad (`r = 70 m`) | `32` casas andinas coloniales (`3–4` pisos, balcones de madera, techos de teja), fachadas mirando al parque |
| Anillo 3 ciudad (`r = 98 m`) | `22` edificios modernos (`4–8` pisos), dejando libre `±22°` alrededor de `0°` para la Catedral |
| Catedral de Huancayo | Enlazada (`Link`) a `0°`, fachada en `(0, 98, 0)` mirando al parque (`-Y`) |
| Fondo andino | Cerros a `r ≈ 175 m` (`9–28 m` alto), cordillera a `r ≈ 280 m` (`32–100 m`) con el Nevado Huaytapallana nevado al noreste y 14 cúmulos de nubes 3D |

---

## 4. Decisiones Técnicas y de Diseño

1. **Topología 100 % Quads sin N-gones**: Todas las primitivas (`scripts/geo_core.py`) emplean cierre de anillos pares por tiras paralelas de quads (`cap_even_ring_quads`) y esferas cúbicas subdivididas (`add_quad_sphere`), logrando 0 n-gones sin necesidad de `SUBSURF` ni biseles pesados.
2. **UVs limpias + Shaders PBR en espacio de Objeto**: Cada malla posee una capa `UVMap` empaquetada con Smart UV Project (lista para horneado de lightmaps o exportación glTF/WebGL), mientras los shaders procedurales operan en espacio de objeto (`Object`) para evitar costuras visibles.
3. **Despeje visual de hitos**: En las parcelas cercanas a los ejes `0°` (`15°`, `345°`) y `45°` se plantaron especies de porte bajo (`cantuta_4`, `cantuta_3`, `quishuar_2`) y se dejó libre el pasillo del bosque exterior frente a la Catedral y a las letras `HUANCAYO` para garantizar líneas de visión limpias.
4. **Letreros 100 % libres de marcas comerciales**: Todo comercio en casas de ladrillo utiliza toldos y frisos geométricos coloridos genéricos, y los letreros temáticos del parque corresponden únicamente al juego (`Mi Parque Wanka`, `HUANCAYO`, `Recicla`).
5. **Iluminación diurna, atardecer y nocturna conmutables**: Los 3 mundos (`Mundo_Dia`, `Mundo_Atardecer`, `Mundo_Noche`) y todo el rig de `13_Iluminacion` se guardan dentro del `.blend` (con `Mundo_Dia` activo por defecto) y sus parámetros exactos se exportan a `iluminacion.json`.

---

## 5. Presupuestos y Triángulos por Categoría

### 5.1 Resumen por Categoría / Colección

| Categoría / Colección | Triángulos Evaluados | Presupuesto Máximo | Estado |
|---|---:|---:|:---:|
| Piso completo del parque (`01_Suelo_y_Plaza`) | 4,302 | 40,000 | PASS |
| Pileta colonial central (`Pileta_Colonial`) | 2,426 | 12,000 | PASS |
| Letras `HUANCAYO` con base (`03_Letras_Huancayo`) | 2,976 | 10,000 | PASS |
| Arco de entrada (`Arco_Mi_Parque_Wanka`) | 880 | 5,000 | PASS |
| Calles, veredas y suelo urbano (sin farolas) | 5,000 | 60,000 | PASS |
| Calles completo con 24 farolas (`06_Calles`) | 7,976 | farola ≤ 1,500 c/u | PASS |
| Fondo: cerros, cordillera, nevado y nubes (`12_Fondo_Montanas_Cielo`) | 13,256 | 50,000 | PASS |
| Mobiliario total instanciado (`02_Mobiliario`) | 14,034 | por pieza (ver tabla 6) | PASS |
| Vegetación y bosque instanciado (`04_Vegetacion`) | 147,608 | por pieza (ver tabla 6) | PASS |
| Biblioteca de 40 árboles nativos (`05_Biblioteca_Arboles`, oculta en render) | 36,044 | por etapa (ver 5.2) | PASS |
| Casas de ladrillo instanciadas (`07_Casas_Ladrillo`) | 25,812 | ≤ 8,000 c/u | PASS |
| Casas andinas instanciadas (`08_Casas_Andinas`) | 88,020 | ≤ 10,000 c/u | PASS |
| Edificios modernos instanciados (`09_Edificios`) | 93,048 | ≤ 12,000 c/u | PASS |
| Vehículos instanciados (`10_Vehiculos`) | 5,140 | ≤ 3,000 c/u | PASS |
| **TOTAL mallas únicas (97 assets)** | **127,072** | — | **PASS** |
| **TOTAL escena instanciada (sin Catedral)** | **402,172** | — | **PASS** |
| *Referencia informativa: Catedral de Huancayo enlazada (`11_Catedral_Enlazada`)* | *450,414* | *modelo externo enlazado* | *LINK* |

### 5.2 Árboles Nativos por Etapa (8 especies × 5 etapas = 40 modelos)

| Etapa | Descripción | Máximo entre 8 especies | Suma 8 especies | Presupuesto c/u | Estado |
|---|---|---:|---:|---:|:---:|
| Etapa 0 | Semilla / montículo (`<especie>_0`) | 124 | 928 | 1,000 | PASS |
| Etapa 1 | Brote (`<especie>_1`) | 136 | 872 | 1,000 | PASS |
| Etapa 2 | Arbolito (`<especie>_2`) | 952 | 5,528 | 4,000 | PASS |
| Etapa 3 | Joven (`<especie>_3`) | 3,108 | 10,260 | 8,000 | PASS |
| Etapa 4 | Adulto con flores/frutos (`<especie>_4`) | 3,756 | 18,456 | 12,000 | PASS |

---

## 6. Inventario Completo y Triángulos por Objeto Único

| Objeto / Variante | Categoría | Triángulos | Presupuesto | % Quads |
|---|---|---:|---:|---:|
| `aliso_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `aliso_1` | `arbol_etapa_1` | 104 | 1,000 | 100.0 % |
| `aliso_2` | `arbol_etapa_2` | 768 | 4,000 | 100.0 % |
| `aliso_3` | `arbol_etapa_3` | 3,108 | 8,000 | 100.0 % |
| `aliso_4` | `arbol_etapa_4` | 3,756 | 12,000 | 100.0 % |
| `Arbol_Calle_01` | `vegetacion_item` | 448 | 1,500 | 100.0 % |
| `Arbusto_01` | `vegetacion_item` | 432 | 1,500 | 100.0 % |
| `Arbusto_02` | `vegetacion_item` | 804 | 1,500 | 100.0 % |
| `Arco_Mi_Parque_Wanka` | `arco_entrada` | 880 | 5,000 | 100.0 % |
| `Avenida_Circular_Asfalto` | `calles_y_suelo` | 1,552 | agregado | 100.0 % |
| `Avenidas_Radiales_y_Veredas` | `calles_y_suelo` | 680 | agregado | 100.0 % |
| `Banca_Parque` | `banca` | 468 | 1,500 | 100.0 % |
| `Banderines_Parque` | `mobiliario_extra` | 800 | agregado | 100.0 % |
| `Camino_Circular_Piedra` | `piso_parque` | 1,088 | agregado | 100.0 % |
| `Caminos_Rectos_Piedra` | `piso_parque` | 336 | agregado | 100.0 % |
| `cantuta_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `cantuta_1` | `arbol_etapa_1` | 104 | 1,000 | 100.0 % |
| `cantuta_2` | `arbol_etapa_2` | 624 | 4,000 | 100.0 % |
| `cantuta_3` | `arbol_etapa_3` | 1,168 | 8,000 | 100.0 % |
| `cantuta_4` | `arbol_etapa_4` | 2,100 | 12,000 | 100.0 % |
| `Casa_Andina_01` | `casa_andina` | 1,780 | 10,000 | 100.0 % |
| `Casa_Andina_02` | `casa_andina` | 2,056 | 10,000 | 100.0 % |
| `Casa_Andina_03` | `casa_andina` | 3,232 | 10,000 | 100.0 % |
| `Casa_Andina_04` | `casa_andina` | 2,044 | 10,000 | 100.0 % |
| `Casa_Andina_05` | `casa_andina` | 3,256 | 10,000 | 100.0 % |
| `Casa_Andina_06` | `casa_andina` | 1,576 | 10,000 | 100.0 % |
| `Casa_Andina_07` | `casa_andina` | 3,388 | 10,000 | 100.0 % |
| `Casa_Andina_08` | `casa_andina` | 2,128 | 10,000 | 100.0 % |
| `Casa_Ladrillo_01` | `casa_ladrillo` | 948 | 8,000 | 100.0 % |
| `Casa_Ladrillo_02` | `casa_ladrillo` | 1,536 | 8,000 | 100.0 % |
| `Casa_Ladrillo_03` | `casa_ladrillo` | 1,080 | 8,000 | 100.0 % |
| `Casa_Ladrillo_04` | `casa_ladrillo` | 1,380 | 8,000 | 100.0 % |
| `Casa_Ladrillo_05` | `casa_ladrillo` | 1,800 | 8,000 | 100.0 % |
| `Casa_Ladrillo_06` | `casa_ladrillo` | 936 | 8,000 | 100.0 % |
| `Cerros_Andinos` | `fondo_montanas_nubes` | 1,920 | agregado | 100.0 % |
| `Cesped_Cuidado` | `piso_parque` | 1,024 | agregado | 100.0 % |
| `chachacomo_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `chachacomo_1` | `arbol_etapa_1` | 104 | 1,000 | 100.0 % |
| `chachacomo_2` | `arbol_etapa_2` | 728 | 4,000 | 100.0 % |
| `chachacomo_3` | `arbol_etapa_3` | 968 | 8,000 | 100.0 % |
| `chachacomo_4` | `arbol_etapa_4` | 1,628 | 12,000 | 100.0 % |
| `Cordillera_Huaytapallana` | `fondo_montanas_nubes` | 3,584 | agregado | 100.0 % |
| `Edificio_Moderno_01` | `edificio` | 2,262 | 12,000 | 100.0 % |
| `Edificio_Moderno_02` | `edificio` | 3,222 | 12,000 | 100.0 % |
| `Edificio_Moderno_03` | `edificio` | 4,410 | 12,000 | 100.0 % |
| `Edificio_Moderno_04` | `edificio` | 6,222 | 12,000 | 100.0 % |
| `Edificio_Moderno_05` | `edificio` | 3,510 | 12,000 | 100.0 % |
| `Edificio_Moderno_06` | `edificio` | 6,018 | 12,000 | 100.0 % |
| `Farol_Parque` | `farol_parque` | 566 | 2,000 | 100.0 % |
| `Farola_Avenida` | `farola_avenida` | 124 | 1,500 | 100.0 % |
| `Letras_HUANCAYO` | `letras_huancayo` | 2,976 | 10,000 | 100.0 % |
| `Macizo_Flores_01` | `vegetacion_item` | 1,008 | 1,500 | 100.0 % |
| `Macizo_Flores_02` | `vegetacion_item` | 960 | 1,500 | 100.0 % |
| `Macizo_Flores_03` | `vegetacion_item` | 658 | 1,500 | 100.0 % |
| `Mata_Ichu_01` | `vegetacion_item` | 136 | 1,500 | 100.0 % |
| `Mata_Ichu_02` | `vegetacion_item` | 168 | 1,500 | 100.0 % |
| `molle_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `molle_1` | `arbol_etapa_1` | 108 | 1,000 | 100.0 % |
| `molle_2` | `arbol_etapa_2` | 952 | 4,000 | 100.0 % |
| `molle_3` | `arbol_etapa_3` | 1,592 | 8,000 | 100.0 % |
| `molle_4` | `arbol_etapa_4` | 3,160 | 12,000 | 100.0 % |
| `Nubes_3D_Andinas` | `fondo_montanas_nubes` | 7,560 | agregado | 100.0 % |
| `Parcela` | `parcela` | 142 | 600 | 100.0 % |
| `Pileta_Colonial` | `pileta` | 2,426 | 12,000 | 100.0 % |
| `Plaza_Central_Piedra` | `piso_parque` | 574 | agregado | 100.0 % |
| `Pradera_Natural` | `piso_parque` | 1,280 | agregado | 100.0 % |
| `puya_0` | `arbol_etapa_0` | 60 | 1,000 | 100.0 % |
| `puya_1` | `arbol_etapa_1` | 136 | 1,000 | 100.0 % |
| `puya_2` | `arbol_etapa_2` | 248 | 4,000 | 100.0 % |
| `puya_3` | `arbol_etapa_3` | 392 | 8,000 | 100.0 % |
| `puya_4` | `arbol_etapa_4` | 2,016 | 12,000 | 100.0 % |
| `quenua_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `quenua_1` | `arbol_etapa_1` | 100 | 1,000 | 100.0 % |
| `quenua_2` | `arbol_etapa_2` | 760 | 4,000 | 100.0 % |
| `quenua_3` | `arbol_etapa_3` | 1,088 | 8,000 | 100.0 % |
| `quenua_4` | `arbol_etapa_4` | 1,344 | 12,000 | 100.0 % |
| `quishuar_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `quishuar_1` | `arbol_etapa_1` | 108 | 1,000 | 100.0 % |
| `quishuar_2` | `arbol_etapa_2` | 708 | 4,000 | 100.0 % |
| `quishuar_3` | `arbol_etapa_3` | 948 | 8,000 | 100.0 % |
| `quishuar_4` | `arbol_etapa_4` | 2,796 | 12,000 | 100.0 % |
| `Roca_Decorativa_01` | `vegetacion_item` | 108 | 1,500 | 100.0 % |
| `Roca_Decorativa_02` | `vegetacion_item` | 180 | 1,500 | 100.0 % |
| `Seto_01` | `vegetacion_item` | 202 | 1,500 | 100.0 % |
| `Seto_02` | `vegetacion_item` | 324 | 1,500 | 100.0 % |
| `Suelo_Urbano_y_Jardineras` | `calles_y_suelo` | 896 | agregado | 100.0 % |
| `Suelo_Valle_Mantaro` | `fondo_montanas_nubes` | 192 | agregado | 100.0 % |
| `Tachos_Reciclaje` | `tachos_reciclaje` | 456 | 1,500 | 100.0 % |
| `tara_0` | `arbol_etapa_0` | 124 | 1,000 | 100.0 % |
| `tara_1` | `arbol_etapa_1` | 108 | 1,000 | 100.0 % |
| `tara_2` | `arbol_etapa_2` | 740 | 4,000 | 100.0 % |
| `tara_3` | `arbol_etapa_3` | 996 | 8,000 | 100.0 % |
| `tara_4` | `arbol_etapa_4` | 1,656 | 12,000 | 100.0 % |
| `Vehiculo_Auto` | `vehiculo` | 468 | 3,000 | 100.0 % |
| `Vehiculo_Combi` | `vehiculo` | 540 | 3,000 | 100.0 % |
| `Vehiculo_Mototaxi` | `vehiculo` | 412 | 3,000 | 100.0 % |
| `Veredas_Circulares_y_Sardineles` | `calles_y_suelo` | 1,872 | agregado | 100.0 % |

---

## 7. Esquemas de Iluminación (`iluminacion.json`)

| Modo | Sol (W/m², Elev/Azim) | Cielo (Ambiente / Estrellas) | Emisivos (Faroles / Ventanas / Letras) | Exposición |
|---|---|---|---|---:|
| `dia` | `4.8` W/m², `42.0° / 130.0°` | `1.15` / Estrellas: No | `0.4` / `0.0` / `0.35` | `-0.25 EV` |
| `atardecer` | `3.4` W/m², `11.5° / 252.0°` | `0.85` / Estrellas: No | `9.0` / `2.2` / `5.5` | `-0.15 EV` |
| `noche` | `0.25` W/m², `38.0° / 215.0°` | `0.45` / Estrellas: Sí | `26.0` / `5.8` / `14.0` | `0.45 EV` |

---

## 8. Entregables en `/home/alejandro/.gemini/antigravity/scratch/parque_wanka/`

- `parque_wanka.blend`: Archivo maestro con las 16 colecciones exactas, `99` materiales PBR procedurales, los 3 esquemas de iluminación y la Catedral de Huancayo enlazada.
- `layout.json`: Registro completo de los objetos colocados (nombre, variante, colección, posición, rotación y escala).
- `iluminacion.json`: Parámetros completos de Día, Atardecer y Noche (sol, cielo, ambiente, niebla y emisivos).
- `qa_report.json`: Reporte estructurado del control de calidad automatizado.
- `PROGRESO.md`: Registro de avance de las 12 fases completadas.
- `references/` y `references/FUENTES.md`: Fotografías de referencia visual y enlaces fuente.
- `renders/`: 13 renders en Cycles CPU con OpenImageDenoise a `1920×1080`:
  - `01_aerea_dia.png` — Vista aérea completa de día
  - `02_plaza_hacia_catedral.png` — Desde la plaza central hacia la Catedral de Huancayo
  - `03_letras_huancayo.png` — Letras 3D `HUANCAYO` con el parque detrás
  - `04_altura_avenida.png` — Vista a altura de persona en la avenida (casas, calle y vehículos)
  - `05_atardecer.png` — Atardecer andino cálido
  - `06_noche.png` — Noche estrellada con faroles, ventanas, letras y Catedral iluminados
  - `07_planta_ortografica.png` — Vista cenital ortográfica del parque, anillos y Catedral
  - `08_hoja_casas.png` — Catálogo de 6 casas de ladrillo y 8 casas andinas
  - `09_hoja_edificios.png` — Catálogo de 6 edificios modernos
  - `10_hoja_mobiliario_letras.png` — Catálogo de mobiliario, pileta, letras `HUANCAYO`, arco y vehículos
  - `11_hoja_arboles.png` — Catálogo de las 8 especies nativas × 5 etapas (40 modelos)
  - `12_hoja_vegetacion.png` — Catálogo de arbustos, setos, flores, ichu, rocas y árbol de calle
  - `13_wireframe.png` — Render wireframe demostrando topología limpia 100 % quads
- `scripts/`: Pipeline Python modular reproducible (`build_all.py`, `config.py`, `geo_core.py`, `materials_pbr.py`, `fetch_refs.py`, `phase2_park_floor.py` .. `phase12_write_readme.py`).

---

## 9. Cómo Reconstruir Todo Desde Cero

```bash
# Reconstrucción total del parque, ciudad, árboles, iluminación, 13 renders, QA y README:
/usr/bin/blender -b --factory-startup --python /home/alejandro/.gemini/antigravity/scratch/parque_wanka/scripts/build_all.py

# Reconstruir solo el .blend + QA + README sin volver a renderizar las 13 imágenes:
/usr/bin/blender -b --factory-startup --python /home/alejandro/.gemini/antigravity/scratch/parque_wanka/scripts/build_all.py -- --skip-renders

# Ejecutar solo el control de calidad sobre parque_wanka.blend:
/usr/bin/blender -b --factory-startup --python /home/alejandro/.gemini/antigravity/scratch/parque_wanka/scripts/phase11_qa.py

# Cambiar el modo de iluminación guardado en parque_wanka.blend (dia | atardecer | noche):
/usr/bin/blender -b --factory-startup --python /home/alejandro/.gemini/antigravity/scratch/parque_wanka/scripts/phase9_lighting.py -- noche

# Renderizar tomas específicas (ej. solo atardecer y noche):
/usr/bin/blender -b --factory-startup --python /home/alejandro/.gemini/antigravity/scratch/parque_wanka/scripts/phase10_renders.py -- 05 06
```
