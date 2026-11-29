# Piru dentro de Mi Parque Wanka (diseño aprobado el 2026-11-28)

**Para qué:** controlar a Piru tipo GTA dentro del parque e ir a comprar y plantar con él.

## Enfoques considerados
1. Control propio sobre el modelo de Piru, con choques sencillos (círculos) y cámara detrás. **Elegido:**
   liviano en WebGL y no depende de colisionadores de malla.
2. CharacterController y colisionadores de física: más preparación y mallas legibles (pesa más).
3. Solo clic para caminar: no es lo que se pidió.

## Cómo funciona
- WASD/flechas caminar, Shift correr, Espacio saltar, C agacharse, E usar, mouse girar, rueda acercar,
  Tab cambia a la vista libre anterior.
- Puesto "Vivero" junto al arco: E abre la lista, se paga, Piru carga la maceta (se guarda si sales),
  la lleva a una parcela libre y con E se agacha y planta. E junto a un árbol lo riega.
- No atraviesa pileta, árboles, bancas, faroles ni letras; se mueve dentro del parque hasta la pista.
- Solo teclado y mouse.

## Fuera de alcance
Calles de la ciudad, controles táctiles, animaciones nuevas (agacharse y cargar se posan por código).
