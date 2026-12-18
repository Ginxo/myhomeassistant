# Water reader: plan de implementación de la caja y el soporte 3D

> **Para agentes:** SUB-SKILL REQUERIDA: usa superpowers:subagent-driven-development (recomendado) o superpowers:executing-plans para ejecutar este plan tarea a tarea. Los pasos usan casillas (`- [ ]`) para el seguimiento.

**Objetivo:** modelos paramétricos en OpenSCAD de un soporte de techo y una caja deslizante para el lector del contador de agua, con los STL listos para imprimir en PETG.

**Arquitectura:**
- Un fichero de parámetros compartido, un módulo de raíl en cola de milano con clip, y dos piezas (soporte y caja con su tapa), cada una en su `.scad`.
- Un script Python sin dependencias externas renderiza con la línea de órdenes de OpenSCAD. Comprueba las medidas leyendo las cajas envolventes de los STL ASCII y las interferencias renderizando `intersection()`: un resultado vacío significa que las piezas no chocan.
- La posición de la lente se comprueba con `echo`.

**Herramientas:** OpenSCAD 2021.01 o posterior (`openscad` en el PATH), Python 3 (solo la biblioteca estándar, `unittest` y `subprocess`).

**Especificación:** `docs/superpowers/specs/2026-12-06-water-reader-caja-3d-design.md`

## Restricciones globales

- **Sistema de coordenadas** en mm. El origen está en el centro del cristal del contador.
  - Z hacia arriba. El techo está en `z = 180`.
  - −Y apunta hacia la puerta. +Y apunta hacia el fondo.
- Distancia de la lente al cristal: `d_lente = 65`, variable entre 50 y 80. La punta de la lente está en `[0, 0, d_lente]`.
- La placa del techo cabe en 100 × 100 mm. Valor por defecto: 80 × 80 × 6.
- La placa lleva 3 ranuras en arco **centradas en el eje Z que pasa por el origen**, que es el eje de la lente. Recorrido de ±20°. Tornillos de 4 mm con tacos de 6 mm.
- Caja exterior de 120 × 70 × 50 mm como máximo.
- La caja entra deslizándose en +Y hasta un tope. Se saca en −Y, hacia la puerta, apretando un clip situado en la cara −Y.
- Material PETG. Holgura del raíl `holgura = 0.3` por lado, como parámetro.
- Los ficheros viven en `water reader/diseno/3d/`. No tocar `water reader/diseno/gen/` ni `hardware.html`, que tienen cambios sin commit de otra tarea.
- Las medidas de los componentes son variables de `params.scad` con el comentario `// MEDIR`. Hay que comprobarlas con calibre antes de imprimir la caja.

## Puntos de revisión

1. **Caja metida al revés** (girada 180°). Debe ser imposible encajarla. Prueba en la Tarea 4: la caja girada en su sitio choca con el soporte.
2. **Holgura del raíl real.** La impresora puede dejar el raíl demasiado duro o demasiado flojo. Se imprime antes la probeta de la Tarea 1 y se ajusta `holgura`. Lista de prueba física en la Tarea 5.
3. **Sacar la caja hacia la puerta.** Al deslizarla `recorrido` en −Y no debe tocar el soporte. Prueba en la Tarea 4.
4. **Componentes que no caben o chocan.** Todos los volúmenes de los componentes quedan dentro de la cavidad y no se solapan. Prueba en la Tarea 3.
5. **`d_lente` en los extremos.** Con 50 y con 80 todo sigue cuadrando: la lente queda en su sitio y el soporte llega al techo. Prueba en la Tarea 4, repetida para cada valor.

---

### Task 0: Herramientas y parámetros

**Ficheros:**
- Crear: `water reader/diseno/3d/params.scad`
- Crear: `water reader/diseno/3d/check.py`
- Crear: `water reader/diseno/3d/test_geom.py`

**Interfaces:**
- Produce el módulo `check.py`:
  - `render(scad: str, defs: dict = {}, top: str | None = None) -> Render`, con `Render = {stl_path: str | None, empty: bool, echoes: list[str]}`. Llama a `openscad -o <tmp>.stl --export-format asciistl -D k=v ...`. Si se pasa `top`, crea un `.scad` temporal que hace `include <params.scad>` del fichero y llama a `top`. `empty` es True cuando OpenSCAD avisa de que el objeto de nivel superior está vacío.
  - `bbox(stl_path: str) -> tuple[tuple[float, float, float], tuple[float, float, float]]`, que devuelve `(min, max)`.
  - `echo_vec(echoes: list[str], tag: str) -> list[float]`, que interpreta líneas como `ECHO: "LENTE", [0, 0, 65]`.
- Produce `params.scad`, con estas variables:
  - `h_techo = 180`, `d_lente = 65`, `placa = [80, 80, 6]`, `r_ranuras = 30`, `ancho_ranura = 4.5`, `giro = 20`.
  - `caja_max = [120, 70, 50]`, `pared = 2.4`, `holgura = 0.3`, `recorrido` (lo fija la Tarea 1).
  - Medidas de componentes con `// MEDIR`: `esp32cam = [40, 27, 12]`, `lente_d = 8`, `lente_alto = 5`, `portapilas = [77, 21, 19]`, `tp4056 = [26, 17, 5]`, `tpl5110 = [20, 18, 5]`, `mt3608 = [37, 17, 6]`, `c1 = [10, 20]` (Ø, alto), `led_estrella_d = 20`.

- [ ] **Paso 1:** el usuario instala OpenSCAD. Necesita sudo, así que hay que pedírselo y esperar.

```bash
sudo dnf install openscad
```

Comprobación: `openscad --version` devuelve una versión 2021.01 o posterior.

- [ ] **Paso 2: prueba que falla.** En `test_geom.py`, `test_render_cubo` renderiza `cube([10, 20, 30]);` y comprueba que `bbox == ((0, 0, 0), (10, 20, 30))`. `test_echo` comprueba que `echo_vec` lee `[0, 0, 65]`.
- [ ] **Paso 3:** ejecutar `cd "water reader/diseno/3d" && python3 -m unittest test_geom -v`. Debe FALLAR con `ModuleNotFoundError: check`.
- [ ] **Paso 4:** implementar `check.py` y `params.scad` con las firmas de arriba.
- [ ] **Paso 5:** el mismo comando. Debe PASAR.
- [ ] **Paso 6:** commit de `water reader/diseno/3d/{params.scad,check.py,test_geom.py}` con el mensaje «water reader 3d: parámetros y comprobaciones».

### Task 1: Raíl en cola de milano, clip y probeta

**Ficheros:**
- Crear: `water reader/diseno/3d/rail.scad`
- Crear: `water reader/diseno/3d/probeta.scad`
- Modificar: `test_geom.py`

**Interfaces:**
- Consume `params.scad`.
- Produce:
  - `module rail_macho(largo)`, que va en la cara superior de la caja.
  - `module rail_hembra(largo)`, el canal del soporte, abierto por −Y y cerrado por un tope en +Y.
  - `module clip_macho()` y `module clip_hembra()`.
  - El valor de `recorrido` en `params.scad`: la distancia en −Y que hay que deslizar la caja para soltarla.
- Detalles fijos:
  - El perfil es **asimétrico** para que la caja no entre girada 180°. Por ejemplo, un flanco a 60° y el otro a 90°, o un ancho distinto a cada lado.
  - El rail_hembra mide lo mismo que el macho más `holgura` por cada lado.
  - El clip es una lengüeta flexible en la caja, en el extremo −Y, con una rampa que se mete sola y un diente que encaja en una muesca del soporte. Para soltarlo se aprieta hacia arriba con un dedo.

- [ ] **Paso 1: pruebas que fallan.**
  - `test_rail_encaja`: render de `intersection(){rail_hembra(L); rail_macho(L);}` → `empty == True`.
  - `test_rail_sin_holgura_choca`: lo mismo con `-D holgura=-0.2` → `empty == False`.
  - `test_probeta_cabe`: la probeta cabe en 60 × 60 × 30 mm.
- [ ] **Paso 2:** ejecutar `python3 -m unittest test_geom -v`. Debe FALLAR porque `rail.scad` no existe.
- [ ] **Paso 3:** implementar `rail.scad`. En `probeta.scad`, dos piezas de unos 40 mm de largo: un trozo de raíl hembra con el tope y la muesca, y otro de raíl macho con el clip. Se imprimen una al lado de la otra.
- [ ] **Paso 4:** el mismo comando. Debe PASAR.
- [ ] **Paso 5:** commit con el mensaje «water reader 3d: raíl con clip y probeta».

### Task 2: Soporte de techo

**Ficheros:**
- Crear: `water reader/diseno/3d/soporte.scad`
- Modificar: `test_geom.py`

**Interfaces:**
- Consume `rail_hembra`, `clip_hembra` y `params.scad`.
- Produce:
  - `module soporte()`, colocado en coordenadas del mundo: la cara superior de la placa en `z = h_techo`.
  - La variable `z_rail`: la cota de la base del raíl, que es la cara superior de la caja. Se calcula como `d_lente + alto_caja`, y `alto_caja` sale de la Tarea 3. Mientras tanto, fijar `alto_caja = 45` en `params.scad`.
- Detalles fijos:
  - La columna une la placa con el raíl y lleva nervios. Debe ser rígida: sección de 30 × 30 mm como mínimo.
  - Las 3 ranuras en arco quedan a 90°, 210° y 330°, sobre `r_ranuras`, con recorrido ±`giro`. Llevan rebaje para la cabeza del tornillo y dejan 3 mm de material bajo la cabeza.

- [ ] **Paso 1: pruebas que fallan.**
  - `test_soporte_techo`: `bbox.max.z == 180` y la huella en XY es como mucho 100 × 100.
  - `test_soporte_base`: `bbox.min.z` está a ±0,01 de `z_rail`.
  - `test_ranuras_centradas`: el echo `RANURAS_CENTRO` vale `[0, 0]`.
  - `test_soporte_cabe_en_hueco`: con `d_lente = 80`, `z_rail` es menor que `h_techo − placa.z − 10`, es decir, quedan al menos 10 mm de columna.
- [ ] **Paso 2:** ejecutar las pruebas. Deben FALLAR.
- [ ] **Paso 3:** implementar `soporte.scad`.
- [ ] **Paso 4:** ejecutar las pruebas. Deben PASAR.
- [ ] **Paso 5:** commit con el mensaje «water reader 3d: soporte de techo».

### Task 3: Caja, tapa y volúmenes de los componentes

**Ficheros:**
- Crear: `water reader/diseno/3d/componentes.scad`
- Crear: `water reader/diseno/3d/caja.scad`
- Modificar: `params.scad` (`alto_caja` real), `test_geom.py`

**Interfaces:**
- Consume `rail_macho`, `clip_macho` y `params.scad`.
- Produce:
  - `module caja()`: el cuerpo, colocado en el mundo y ya encajado. La punta de la lente está en `[0, 0, d_lente]` y el echo `LENTE` da ese punto.
  - `module tapa()`.
  - `module cavidad()`: el volumen interior útil.
  - `module fantasmas()`: los volúmenes de los componentes colocados en su sitio.
  - `module fantasma(i)`: el componente número i, para las pruebas por parejas.
  - `n_fantasmas`.
- Detalles fijos:
  - La cámara mira hacia abajo, con la lente en una ventana de la cara inferior y una visera alrededor.
  - El LED está desplazado unos 20 mm o más de la lente e inclinado hacia el centro del cristal. Su ángulo es un parámetro, `led_angulo`, con valor por defecto 20°. Una pared separa el LED de la lente.
  - El USB del TP4056 asoma por una cara lateral que **no** sea la −Y del clip, con un hueco para un tapón de TPU o de silicona.
  - El botón Pwr del TPL5110 se pulsa desde fuera con un pulsador flexible impreso o un agujero de 3 mm.
  - Hay un pasacables o una rosca SMA para la antena, un hueco de unos 30 × 20 × 8 mm para el gel de sílice, y la tapa se cierra con tornillos M2.5 y un labio contra goteo.
  - La forma de colocar los componentes por dentro queda a criterio de quien lo haga.

- [ ] **Paso 1: pruebas que fallan.**
  - `test_caja_maximo`: las medidas de la caja con la tapa son como mucho 120 × 70 × 50.
  - `test_lente`: el echo `LENTE` está a ±0,01 de `[0, 0, 65]`. Repetir con `d_lente = 50` y con `d_lente = 80`.
  - `test_fantasmas_dentro`: `difference(){fantasmas(); cavidad();}` → `empty`.
  - `test_fantasmas_sin_solape`: para cada par i<j, `intersection(){fantasma(i); fantasma(j);}` → `empty`.
  - `test_cara_superior`: `bbox.max.z` de la caja sin el raíl coincide con `z_rail`.
- [ ] **Paso 2:** ejecutar las pruebas. Deben FALLAR.
- [ ] **Paso 3:** implementar `componentes.scad` y `caja.scad`, y actualizar `alto_caja`.
- [ ] **Paso 4:** ejecutar todas las pruebas. Deben PASAR, también las de la Tarea 2.
- [ ] **Paso 5:** commit con el mensaje «water reader 3d: caja y tapa».

### Task 4: Montaje e interferencias

**Ficheros:**
- Crear: `water reader/diseno/3d/montaje.scad`, que muestra el contador como un cilindro de Ø85, el soporte, la caja, la tapa y el techo en semitransparente.
- Modificar: `test_geom.py`

**Interfaces:** consume `soporte()`, `caja()`, `tapa()` y `recorrido`.

- [ ] **Paso 1: pruebas que fallan.** Cada una se repite con `d_lente` igual a 50, 65 y 80.
  - `test_encajada_no_choca`: `intersection(){soporte(); union(){caja(); tapa();}}` → `empty`.
  - `test_al_reves_choca`: la caja y la tapa giradas 180° sobre el eje Z de la lente → `empty == False`.
  - `test_sale_hacia_puerta`: con la caja desplazada `[0, -recorrido - 1, 0]`, la intersección con el soporte está vacía. Además, la cara −Y del conjunto en esa posición queda en Y ≥ −(42,5 + 65 + 60), es decir, sale por el hueco de la puerta y no pasa del plano de la pared más 60 mm.
  - `test_no_toca_contador`: la cota mínima en Z de la caja es mayor que 0.
- [ ] **Paso 2:** ejecutar las pruebas. Deben FALLAR.
- [ ] **Paso 3:** implementar `montaje.scad`, corrigiendo las tareas 1 a 3 si alguna prueba lo exige.
- [ ] **Paso 4:** ejecutar todas las pruebas. Deben PASAR.
- [ ] **Paso 5:** commit con el mensaje «water reader 3d: montaje y comprobación de interferencias».

### Task 5: STL, guía y README

**Ficheros:**
- Crear: `water reader/diseno/3d/exportar.sh`, que genera `stl/soporte.stl`, `stl/caja.stl`, `stl/tapa.stl` y `stl/probeta.stl`, cada pieza girada a la postura de impresión que necesite menos soportes.
- Crear: `water reader/diseno/3d/README.md`. Contenido:
  - Orden de trabajo: medir los componentes con calibre, imprimir la probeta, ajustar `holgura`, imprimir el resto.
  - Ajustes de PETG: 0,2 mm de capa, 4 perímetros y 30 % de relleno en el soporte.
  - Instalación: marcar las ranuras centradas encima del contador, tacos de 6 mm, apretar sin forzar, girar hasta que los rodillos salgan rectos en la foto y apretar del todo.
  - Lista de prueba física: el clip entra solo, se suelta con un dedo y no hay holgura.
- Modificar: `water reader/README.md`. Marcar «Diseñar la caja en 3D» como hecho y añadir `diseno/3d/` a Archivos.

- [ ] **Paso 1:** ejecutar `./exportar.sh`. Se crean los 4 STL, cada uno de más de 1 KB, sin errores de OpenSCAD.
- [ ] **Paso 2:** ejecutar `python3 -m unittest test_geom -v`. Todas deben PASAR.
- [ ] **Paso 3:** commit de `diseno/3d/` con `exportar.sh`, `README.md` y `stl/`, más `water reader/README.md`, con el mensaje «water reader 3d: STL y guía».
