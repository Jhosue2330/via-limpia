# Huancayo: Una Ciudad Limpia

Documento informativo y técnico del videojuego desarrollado en **Unity** y publicado en **Unity Play**.

---

## 1. Ficha General y Metadatos de Publicación

| Campo | Detalle |
| :--- | :--- |
| **Título del juego** | Huancayo Una Ciudad Limpia |
| **Plataforma de publicación** | Unity Play |
| **URL del juego** | [https://play.unity.com/es/games/7e7397ed-7765-4af0-8310-65f0f860349f/huancayo-una-ciudad-limpia](https://play.unity.com/es/games/7e7397ed-7765-4af0-8310-65f0f860349f/huancayo-una-ciudad-limpia) |
| **Identificador único (UUID)** | `7e7397ed-7765-4af0-8310-65f0f860349f` |
| **Slug en plataforma** | `huancayo-una-ciudad-limpia` |
| **Usuario / Creador** | `unity_70517687` (ID: `524fadd9-1a7a-42cc-bec1-36493d950665`) |
| **Fecha de creación** | 6 de octubre de 2026 (15:03:50 UTC) |
| **Última actualización** | 14 de noviembre de 2026 (05:56:12 UTC) |
| **Vistas registradas (Views)** | 138 |
| **Partidas jugadas (Plays)** | 10 |
| **Likes / Valoraciones** | 0 |
| **Comentarios** | 0 (Sección activa con límite de 200 caracteres) |

---

## 2. Descripción Oficial en Unity Play

> *"Corre con Piru por las vías de Huancayo, esquiva trenes y recoge la basura hasta llegar al botadero. ¡Gana estrellas y limpia tu ciudad! (ODS 11) Controles: A/D, W o Espacio, S."*

---

## 3. Temática, Idea Central y Propósito Social

* **Contexto Geográfico y Cultural:**
  El videojuego se sitúa en la ciudad andina de **Huancayo (Junín, Perú)**. Toma como escenario icónico las vías y rieles del Ferrocarril Central que cruzan la urbe, reconociendo un elemento distintivo del paisaje huancaíno.
* **El Protagonista ("Piru"):**
  Representa al ciudadano activo y consciente. Su misión es recuperar los espacios públicos, asumiendo la responsabilidad directa de la limpieza de su entorno en lugar de ser un espectador pasivo.
* **Alineación con los ODS (Agenda 2030):**
  El juego está enfocado explícitamente en el **ODS 11: Ciudades y Comunidades Sostenibles**. Aborda de forma lúdica la problemática de la acumulación de residuos sólidos en la vía pública, promoviendo el hábito de depositar la basura en el botadero municipal y cuidar el medio ambiente urbano.

---

## 4. Jugabilidad y Mecánicas (Gameplay)

* **Género:** *3D Runner* en rieles / vías (carril triple).
* **Mecánica de Obstáculos:**
  * Trenes en movimiento que exigen cambios de carril rápidos.
  * Residuos acumulados y barreras a nivel de suelo que requieren saltos precisos.
  * Elementos en altura que demandan deslizarse o agacharse.
* **Mecánica de Recolección y Recompensas:**
  * Recoger basura esparcida a lo largo del trayecto.
  * Obtención de **estrellas** como puntuación e indicador de eficiencia en la limpieza.
  * La meta final de la carrera es el **botadero**.
* **Controles (Teclado PC):**
  * **`A` / `D`**: Desplazarse a la izquierda o derecha entre vías/carriles.
  * **`W`** o **`Espacio`**: Saltar obstáculos bajos y montículos de basura.
  * **`S`**: Agacharse o deslizarse bajo obstáculos altos.

---

## 5. Especificaciones Técnicas y Arquitectura

* **Motor de Videojuegos:** **Unity 6000.6.0f1 (Unity 6.6)**, según el build. Unity Play mostraba 2019.3.15f1, pero ese dato era incorrecto.
* **Formato de compilación:** **Unity WebGL** (`unity-web`)
* **Compresión:** Algoritmo **Brotli** (`game.data.br`, `framework.js.br`), optimizado para carga web rápida.
* **Resolución base:** lienzo `unity-canvas` de 960 × 600 px, que el iframe estira a pantalla completa (`100vw` × `100vh`).
* **ID de Proyecto Unity:** `515100f1-e181-4a11-8427-dfeab7732170`
* **ID de Compilación (Build):** `1c0a4816-f95c-45af-adf8-be197b1d8504`
* **URL de iframe del juego:** `https://play-prod.struckd.com/api/v1/games/game/7e7397ed-7765-4af0-8310-65f0f860349f/build/latest/frame`
* **Controles táctiles / móviles:** Desactivados (`hasMobileControls: false`), diseñado exclusivamente para teclado. La página muestra «Este juego no es compatible con dispositivos móviles».
* **Estado de acceso:** Público y moderado (`visibility: public`, `moderation: public`).

### Pipeline de ejecución WebGL (CDN)

El iframe carga el `loader.js` de Unity desde el CDN de Unity Play y descarga los archivos compilados, todos comprimidos con Brotli. Las URLs del CDN llevan una firma temporal (`Expires`, `Signature`), así que aquí solo se anota la ruta base:

`https://cdn.play.unity.com/games/7e7397ed-7765-4af0-8310-65f0f860349f/1c0a4816-f95c-45af-adf8-be197b1d8504/`

| Archivo | Función |
| :--- | :--- |
| `loader.js` | Cargador de Unity WebGL |
| `framework.js.br` | Framework JavaScript de Unity |
| `game.data.br` | Datos y recursos del juego |
| `game.wasm.br` | Binario WebAssembly del juego |

---

## 6. Recursos Multimedia en Unity Play

| Recurso | URL |
| :--- | :--- |
| **Miniatura / Portada** (`og:image`) | [0b934221-a775-4977-aca9-66435812c1a3](https://play.unity.com/api/v1/files/file/0b934221-a775-4977-aca9-66435812c1a3/content) |
| **Video de previsualización / gameplay** | [6da25eb1-a9c1-406b-b12d-9dfeeac25635](https://play.unity.com/api/v1/files/file/6da25eb1-a9c1-406b-b12d-9dfeeac25635/content) |
| **Póster del video** | [3221f8d3-d4f0-45d9-9ab4-32cadb8cd710](https://play.unity.com/api/v1/files/file/3221f8d3-d4f0-45d9-9ab4-32cadb8cd710/content) |

---

## 7. Importancia y Valor del Proyecto

1. **Gamificación con Sentido Comunitario:** Transforma una problemática tangible de Huancayo (gestión de residuos en vías públicas) en una mecánica interactiva entretenida y educativa.
2. **Potencial Educativo e Institucional:** Por su apego al ODS 11, sirve como material de divulgación para colegios, universidades, ferias científicas/tecnológicas o campañas municipales de concientización ambiental.
3. **Identidad Regional:** Genera empatía y cercanía al emplear la identidad local de Huancayo y su entorno ferroviario tradicional.
