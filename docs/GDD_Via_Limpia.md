# Vía Limpia – Huancayo, una ciudad limpia
## Documento de Diseño del Juego (GDD) – Versión final 1.0

**Curso:** Desarrollo de Videojuegos – Universidad Continental, 2026
**Motor:** Unity 6 (6000.6) con URP, C#
**Plataformas:** PC (Linux/Windows) y WebGL
**Repositorio:** https://github.com/Jhosue2330/via-limpia
**Tráiler:** https://youtu.be/Ik_2D9muHng

**Equipo**

| Integrante | Rol |
|---|---|
| Meza Miranda Jhosue Alejandro | **Líder del proyecto.** Diseño y desarrollo del juego: programación en C#, modelado 3D, integración, pruebas y publicación en GitHub |
| Castro Inga Angeli Eliana | Armado de la presentación y redacción del GDD |
| Limache Cunyas Cielo Noemí | Armado de la presentación y redacción del GDD |

**Apoyo de herramientas de IA:** Claude Code (programación, pruebas y documentación), Antigravity (modelado del parque y la Catedral en Blender) y Gemini (imágenes de los árboles).

---

## 1. Concepto

**Vía Limpia** es un videojuego 3D de carrera por carriles con una meta educativa: concientizar sobre la basura en Huancayo y cuidar sus áreas verdes. El jugador acompaña a **Piru**, un perrito trabajador de limpieza, que corre por las vías del Ferrocarril Central recogiendo basura y llevándola al botadero. Con lo recogido gana monedas que gasta en **Mi Parque Wanka**, un parque que Piru recorre en tercera persona, donde compra árboles nativos, los planta y los riega.

**Frase de venta:** *Limpia la ciudad corriendo y haz que florezca plantando.*

**ODS:** ODS 11, Ciudades y Comunidades Sostenibles.

## 2. Pilares de diseño

1. **Aprender jugando.** Cada acción tiene un sentido ambiental: recoger basura, no ensuciar, plantar y regar.
2. **Identidad huancaína.** Niveles basados en lugares reales y árboles nativos con su nombre científico.
3. **Control claro y respuesta inmediata.** Pocos botones, animaciones y efectos que confirmen cada acción (el "juice").
4. **Recompensa visible.** Lo que se gana corriendo se ve crecer en el parque.

## 3. Público objetivo

Estudiantes y jóvenes desde 10 años, partidas cortas de 1 a 3 minutos, sin necesidad de experiencia previa. Se juega con teclado.

## 4. Bucle de juego

```
Menú -> elegir nivel -> correr y recoger basura -> llegar al botadero -> estrellas y monedas
   ^                                                                          |
   |                       Mi Parque Wanka: comprar, plantar y regar <---------+
   +---------------------------- nuevo nivel desbloqueado (2 estrellas) -------+
```

## 5. Mecánicas

### 5.1 Carrera (modo principal)
- Tres carriles; cambio de carril con **A/D** o flechas, salto con **W/Espacio**, rodar con **S**, tabla (hoverboard) con **E**.
- **Obstáculos:** trenes en movimiento, barreras bajas que se saltan, obstáculos altos que se pasan rodando.
- **Recolección:** la basura da puntos y monedas; recogerla seguida forma un **combo** con multiplicador.
- **Condición de victoria:** llegar al botadero. Se evalúan de 1 a 3 estrellas según la basura recogida; con 2 estrellas se abre el nivel siguiente.
- **Condición de derrota:** chocar con un obstáculo sin protección. Se puede reintentar de inmediato.
- **19 niveles** con dificultad creciente (velocidad, densidad de trenes, tamaño de la meta de estrellas).

### 5.2 Poderes
| Poder | Efecto |
|---|---|
| Imán de monedas | Atrae la basura cercana |
| Jetpack | Vuelo corto sobre los obstáculos |
| Zapatillas súper | Salto más alto |
| Multiplicador | Duplica los puntos |
| Tabla (hoverboard) | Escudo contra un choque |

### 5.3 Mi Parque Wanka (modo parque)
- Piru camina, corre (Shift), salta (Espacio) y se agacha (C) en tercera persona; cámara con el mouse.
- En el **Vivero** compra un árbol (se descuentan monedas), lo **carga** en las manos, lo **planta** en una de las 12 parcelas libres con **E** y lo **riega**.
- Hay **8 especies nativas** (cantuta, molle, aliso, quishuar, chachacomo, tara, queñua y puya) que crecen en 5 etapas con el tiempo real.
- Ciclo de **día, atardecer y noche**, con luces y ventanas que se encienden.
- **Palomas** (NPC) que picotean y huyen cuando Piru corre hacia ellas (ver sección 8.3).

## 6. Niveles y progresión

Los niveles usan lugares de Huancayo y el valle del Mantaro, con la hora del día cambiando por tramo:

| Tramo | Hora | Ejemplos |
|---|---|---|
| 1 al 3 | Día | Barrio San Carlos, Parque de la Identidad Wanka, Cerrito de la Libertad |
| 4 al 8 | Tarde | El Tambo, Torre Torre, Puente Breña, Río Mantaro, Pilcomayo |
| 9 al 12 | Atardecer | Sapallanga, Convento de Ocopa, Concepción, Laguna de Paca |
| 13 al 15+ | Noche | Jauja, Valle del Mantaro, Nevado Huaytapallana |

El progreso (estrellas por nivel, nivel máximo, monedas, árboles plantados) se guarda con `PlayerPrefs`.

## 7. Interfaz y experiencia de usuario

- **Menú principal** con escenario 3D animado, selección de nivel con estrellas y acceso al parque.
- **HUD:** puntos, monedas, combo, poderes activos y barra de avance al botadero.
- **Pausa** y **pantallas finales** (victoria con estrellas y baile de Piru, derrota con reintento).
- **Retroalimentación:** sacudida de cámara, partículas, sonidos al recoger, botones con animación.
- **Parque:** aviso contextual ("Presiona E para plantar"), tienda con imagen y precio de cada árbol, y mensajes de "te faltan N monedas".

## 8. Aspectos técnicos

### 8.1 Arquitectura y patrones

| Patrón | Dónde se usa |
|---|---|
| **Singleton** | `GameManager`, `UIManager`, `AudioManager`, `MusicManager`, `ObjectPooler`, `ParkManager` |
| **Observer** (eventos C#) | El juego avisa cambios de estado, monedas y estrellas a la interfaz y al audio sin que se conozcan entre sí |
| **Object Pool** | `ObjectPooler` y `PooledObject` reutilizan trozos de pista, basura y partículas para no crear ni destruir objetos en plena carrera |
| **Máquina de estados** | `GameManager.GameState` (menú, jugando, pausa, derrota, nivel completo) y la IA de las palomas |

### 8.2 Física y colisiones
Colisiones con triggers para basura, poderes, obstáculos y meta; en el parque, colisión propia por círculos en el plano del suelo (`ParkObstacles`) para pileta, bancas, árboles y letras.

### 8.3 IA de NPC: palomas del parque
Cada paloma (`ParkBird`) es una máquina de estados finita:

```
Picotear --(timer)--> Caminar --(llegó)--> Picotear
   |                     |
   +--(Piru cerca o corriendo)--> Huir --> Volar --> Aterrizar --> Picotear
```

Piru dispara la huida si está a menos de 5,5 m, o a menos de 9 m si corre. Las palomas respetan los mismos obstáculos que Piru cuando están en el suelo.

### 8.4 Arte, iluminación y audio
- **3D:** Catedral de Huancayo, parque con calles, casas, pileta, letras HUANCAYO y fondo andino modelados en **Blender** y optimizados (Catedral de 223 mil a 44 mil triángulos) con texturas horneadas en atlas.
- **Iluminación:** URP, ciclo día/atardecer/noche, emisivos y luces puntuales de noche, niebla y partículas.
- **Audio:** música de menú y de juego, efectos al recoger, saltar y chocar.

### 8.5 Rendimiento
- Object Pool para todo lo que aparece y desaparece en la pista.
- Mallas del parque unidas por atlas para reducir draw calls; sombras desactivadas en objetos pequeños.
- Texturas comprimidas y WebGL con compresión Brotli.
- Revisión con el Profiler (ver anexo A).

### 8.6 Herramientas
Unity 6, C#, Blender, Git y GitHub, y asistentes de IA para apoyar el modelado y la programación (Antigravity, Gemini y Claude Code).

## 9. Evolución del proyecto

| Etapa | Contenido |
|---|---|
| Parcial | Carrera con trenes, basura, estrellas y niveles; publicado en Unity Play |
| Incidente | Se perdió el proyecto al formatear la laptop; se recuperó el arte y se reescribió el código |
| Reconstrucción | Mejoras de menú, dificultad, botones, iluminación y efectos |
| Final | Mi Parque Wanka con Piru controlable, tienda, árboles que crecen, palomas, Catedral modelada, tráiler y presentación |

## 10. Reflexión
Aprendimos que guardar el proyecto en GitHub desde el inicio evita perderlo todo, que optimizar modelos pesados es parte del diseño y que un buen "juice" hace que acciones simples sean satisfactorias. Como mejora futura queda un modo móvil con controles táctiles y más NPC en el parque.

## Anexo A. Prueba de rendimiento

**Cómo se midió:** prueba automática en Unity (Play Mode, modo batch, `PerfDriver.cs`). Piru juega solo con un bot que esquiva obstáculos y recoge basura; en el parque camina y corre. Se registró el tiempo de cada fotograma durante 10 a 20 segundos por escenario.

**Equipo de prueba (modesto, de gama baja):** AMD FX-4100 de 4 núcleos, 11 GB de RAM, NVIDIA GeForce GT 1030, ventana de 640×480, dentro del editor de Unity (que consume más que una build).

| Escenario | FPS promedio | Tiempo de frame promedio | Percentil 95 | Memoria total | Memoria de scripts (heap) | Recolecciones de basura (GC) |
|---|---|---|---|---|---|---|
| Carrera, nivel 3 (día) | 51,2 | 19,5 ms | 31,5 ms | 384 MB | 22 MB | 1 en 20 s |
| Carrera, nivel 15 (noche) | 51,3 | 19,5 ms | 31,3 ms | 385 MB | 24 MB | 1 en 20 s |
| Parque, Piru caminando | 48,5 | 20,6 ms | 29,5 ms | 425 MB | 24 MB | 0 en 15 s |
| Parque, vista libre | 58,8 | 17,0 ms | 22,1 ms | 425 MB | 24 MB | 0 en 10 s |

**Lectura de los resultados**
- El juego se mantiene **cerca de 50 FPS en un equipo de gama baja y dentro del editor**; en una build y con una tarjeta más reciente el rendimiento será mayor.
- Las caídas bruscas (FPS mínimos de 6 a 8) aparecen en el cambio de nivel y al abrir el parque, por la carga de recursos; el percentil 99 muestra que no ocurren durante el juego.
- **Las recolecciones de basura casi no ocurren** (una en 20 s de carrera, ninguna en el parque), lo que confirma el efecto del **Object Pool**: no se crean ni destruyen objetos durante la carrera.
- La memoria es estable entre niveles (384 a 385 MB), sin fugas visibles.

**Medidas que ayudaron al rendimiento:** Object Pool para tramos, basura y partículas; mallas del parque unidas por atlas de texturas; sombras desactivadas en objetos pequeños; texturas comprimidas; palomas y árboles construidos una sola vez al abrir el parque.

> No se incluyen las llamadas de dibujo (draw calls) porque el contador del editor no es fiable en modo batch. Para presentarlas, abrir el Profiler de Unity (Window > Analysis > Profiler) en una partida y capturar la pantalla.
