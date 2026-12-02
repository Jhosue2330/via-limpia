# Guiones de los videos – Evaluación final

Regla del profesor: **el integrante que no aparezca en el video técnico, o que no explique su propia parte, obtiene 0 en ese criterio.** Cada quien debe explicar lo que realmente desarrolló. Si el reparto de abajo no coincide con lo que hizo cada una, se cambia, pero cada integrante debe poder explicar su código con sus propias palabras.

---

# VIDEO 1 – Demostración (3 a 5 minutos, una partida completa)

**Cómo grabarlo:** OBS o grabador de pantalla, 1080p, con el micrófono. Una sola toma seguida, sin cortes. Abrir antes el juego (Unity Play o el editor) y tener el volumen listo. Narra en vivo, con calma.

| Tiempo | Qué se ve | Qué se dice |
|---|---|---|
| 0:00 – 0:20 | Menú principal | "Hola, somos [nombres]. Esta es nuestra demostración de **Vía Limpia: Huancayo, una ciudad limpia**. Vamos a jugar una partida completa, desde el menú hasta el parque." |
| 0:20 – 0:45 | Selección de nivel y controles | "El juego tiene 19 niveles. Se juega con A y D para cambiar de carril, W o Espacio para saltar, S para rodar y E para la tabla." |
| 0:45 – 2:15 | **Nivel 1 completo**, de principio a fin | Narrar lo que pasa: "Piru recoge basura y suma combo… aquí esquivo un tren cambiando de carril… salto esta barrera… tomo un poder, el imán, que atrae la basura…". Mostrar un poder (jetpack o tabla). |
| 2:15 – 2:40 | **Chocar una vez** a propósito | "Si choco, pierdo la partida y puedo reintentar al instante. Esa es la condición de derrota." |
| 2:40 – 3:05 | Llegada al botadero y pantalla de victoria | "Al llegar al botadero Piru baila y obtengo de 1 a 3 estrellas. Con 2 estrellas se desbloquea el siguiente nivel." |
| 3:05 – 3:20 | Pausa (Esc) y volver al menú | "Con Escape se pausa el juego y se puede continuar o salir." |
| 3:20 – 4:30 | **Mi Parque Wanka** | "Las monedas se gastan en el parque. Piru camina y corre. Voy al Vivero, compro un árbol, lo cargo, lo planto en una parcela libre con E y lo riego. Los árboles crecen con el tiempo, y aquí cambio entre día, tarde y noche." Correr hacia las **palomas** para que vuelen. |
| 4:30 – 4:50 | Volver al menú | "Con esto completamos el ciclo: limpiar la ciudad corriendo y hacerla florecer plantando. Muchas gracias." |

**Consejos:** ensayar el nivel 1 dos veces antes. Tener monedas suficientes para comprar un árbol (si no, jugar antes un nivel). Mantener el total entre 4:00 y 4:50 para no pasarse de 5 minutos.

---

# VIDEO 2 – Técnico (cada integrante, con el rostro visible, explica su código)

**Cómo grabarlo:** videollamada de Meet o Zoom grabando la pantalla, con la **cámara encendida** de cada integrante mientras habla, o grabaciones separadas que se unen después. Cada quien comparte el editor con su código en pantalla y **señala líneas concretas**. Duración sugerida: 2 a 3 minutos por persona, unos 8 minutos en total.

Estructura para cada integrante: **1) quién soy y qué parte hice, 2) mostrar el archivo, 3) explicar 2 o 3 fragmentos clave, 4) mostrarlo funcionando en el juego, 5) qué aprendí.**

## Intro (cualquiera, 15 s)
"Somos el equipo de Vía Limpia. En este video cada uno explica la parte que desarrolló, mostrando su código."

## Parte A – Alejandro: núcleo del juego, parque y NPC (3 min)
- **GameManager.cs** (`SubwaySurfers/Core/`): patrón **Singleton** (`Instance`) y patrón **Observer** con eventos (`OnGameStateChanged`, `OnScoreUpdated`, `OnCoinsUpdated`, `OnLevelArrived`). Explicar que la interfaz y el audio se suscriben sin que el GameManager los conozca. Mostrar el enum `GameState` (máquina de estados del juego).
- **ParkBirds.cs** (`ViaLimpia/Park/`): **IA de NPC con máquina de estados**. Mostrar el enum `State` (Picotear, Caminar, Huir, Volar, Aterrizar), el `switch` de `Tick` y la condición de huida (distancia a Piru y si corre). Demostrar corriendo hacia las palomas.
- **ParkPlayer.cs**: control de Piru en tercera persona (movimiento relativo a la cámara, correr, saltar, agacharse) y **ParkObstacles.cs**: colisiones por círculos.
- Decir: "Aprendí a separar el código por responsabilidades y a usar eventos en lugar de referencias directas."

## Parte B – Angeli: interfaz y experiencia de usuario (2–3 min)
> Ajustar según lo que ella haya hecho de verdad.
- **UIManager.cs** y **UIManager.Wow.cs** (`SubwaySurfers/UI/`): cómo se construyen el menú, el HUD, la pausa y las pantallas de victoria y derrota; cómo la interfaz se **suscribe a los eventos** del GameManager (puntos, monedas).
- **UIManager.Park.cs**: la tienda del Vivero (imagen del árbol, precio, "te faltan N monedas").
- Mostrar un botón con su animación (`ButtonFX.cs`) y la pantalla de victoria con estrellas.

## Parte C – Cielo: pista, obstáculos, poderes y rendimiento (2–3 min)
> Ajustar según lo que ella haya hecho de verdad.
- **ObjectPooler.cs** (`SubwaySurfers/Core/`): patrón **Object Pool**. Mostrar `SpawnFromPool` y `ReturnToPool`, y explicar por qué se reutilizan objetos en vez de crear y destruir (rendimiento).
- **PowerUpManager.cs**: los poderes (`CoinMagnet`, `Jetpack`, `SuperSneakers`, `ScoreMultiplier`, `Hoverboard`) y cómo funciona el temporizador de cada uno.
- **LevelSpawner.cs** / **Obstacle.cs**: cómo se generan los trozos de pista y los obstáculos, y qué pasa al chocar.
- Mostrar el **Profiler** de Unity durante una partida y comentar los FPS.

## Cierre (cualquiera, 15 s)
"Todo el proyecto está en GitHub, versión v1.0, con commits de cada etapa. Gracias."

---

## Lista de verificación antes de grabar
- [ ] Cada integrante sale **con el rostro visible** y habla.
- [ ] Cada uno muestra **su código en pantalla** y lo explica con sus palabras.
- [ ] Se menciona Singleton, Observer, Object Pool y la IA de NPC (máquina de estados), que pide la rúbrica.
- [ ] Se muestra el Profiler al menos una vez.
- [ ] El video de demostración dura entre 3 y 5 minutos y la partida es completa.
