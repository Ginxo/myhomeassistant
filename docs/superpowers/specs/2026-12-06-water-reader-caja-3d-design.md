# Water reader: caja y soporte impresos en 3D

Fecha: 2026-12-06 · Estado: revisado; pendiente de aprobación del usuario

## Intención

El lector del contador de agua (ver `water reader/README.md`, hardware v0.3) funciona con una batería 18650 que se recarga fuera de la arqueta. Toda la electrónica va en una **caja** que se quita de un **soporte fijo**: cuando se agota la batería, el usuario saca la caja, la carga dentro de casa por el USB del TP4056 y la vuelve a colocar. El soporte se atornilla una sola vez en el techo de la arqueta, encima del contador.

## Medidas del sitio (dadas por el usuario)

Vista desde arriba. Todas las distancias se miden desde el **borde** del contador.

- El contador es un Itron Flodis con el cristal hacia arriba, de **Ø 85 mm**.
- Distancias al borde: **260 mm** a una pared lateral, **250 mm** a la otra, **155 mm** a la pared del fondo y **65 mm** a la puerta, que está en el lado opuesto al fondo.
- **Del cristal al techo hay 180 mm.**
- El techo es de **hormigón, cemento y ladrillo** y es irregular. Solo es plano en una zona de **100 × 100 mm**, centrada encima del contador y paralela al cristal.
- La **puerta** es la típica metálica de contador, en la pared frontal y **centrada respecto al contador**.
  - Hueco de **347 mm de ancho × 227 mm de alto**.
  - Bisagra a la izquierda: se abre hacia ese lado y la cerradura queda a la derecha.
  - A través de ella se pone y se quita la caja con una mano y viendo poco.

## Objetivos

1. **Posición repetible.** La caja vuelve siempre a la misma distancia del cristal y con el mismo ángulo, para que no cambien el enfoque ni el encuadre. El software tolera desplazamientos de pocos milímetros gracias a las marcas de alineación. La distancia y la inclinación no las corrige.
2. **Quitar y poner a ciegas, con una mano, sin herramientas.** La caja entra deslizándose hasta un tope y queda bloqueada por un clip. Para sacarla se aprieta el clip y se tira **hacia la puerta**.
3. **Cargar sin abrir la caja.** El USB del TP4056 queda accesible por fuera, con un tapón.
4. **Ajuste inicial de giro.** El soporte se gira para que los rodillos salgan rectos en la foto (unos ±20°). Se fija con los tornillos y no se vuelve a tocar.
5. **Diseño paramétrico.** Lo que todavía no está decidido debe ser una variable, sobre todo la distancia de la lente al cristal.

## No objetivos

- Estanqueidad IP67. La caja protege de goteos y salpicaduras, no de una inmersión.
- Acceso a la electrónica sin herramientas. La caja se abre con tornillos solo para montarla o repararla.
- Ajustes de orientación aparte del giro (nada de rótula).

## Lo que haría fracasar el diseño aunque funcione

- La cámara cambia de distancia o de inclinación de una vez a otra, o con el tiempo por fluencia o flexión del material.
- Se empaña la lente, o el LED se refleja en el cristal del contador y tapa los rodillos.
- Para meter o sacar la caja hay que hacer fuerza contra el soporte, y con los meses se afloja la fijación del techo.
- Hay que desmontar algo para cargar.

## Restricciones

- **Material: PETG**, por la humedad y el calor de la arqueta. No usar PLA.
- **Placa del techo** de 100 × 100 mm como máximo. Mi propuesta son unos 80 × 80 mm.
  - El giro de ±20° se hace sobre el **eje de la lente**: las ranuras en arco tienen su centro en ese eje.
  - Se fija con **tacos de 6 mm y tornillos de 4 mm** en ladrillo u hormigón (decisión mía). Lleva al menos 3 ranuras, con grosor suficiente alrededor de las cabezas para que meter y sacar la caja muchas veces no las afloje.
- **Paso por la puerta.** La caja sale en horizontal, perpendicular a la puerta, a unos 110 mm por debajo del techo. El hueco de 347 × 227 mm no limita: la caja medirá menos de 120 × 70 × 50 mm.
- **Geometría vertical.** La lente queda a la distancia `d_lente` del cristal, entre 50 y 80 mm. El valor inicial es **65 mm**, porque la prueba de enfoque sigue pendiente (README → Pendiente). El conjunto de placa, columna, raíl y caja tiene que caber en los 180 mm, con la lente a `d_lente`.
- **Componentes de la caja** (hardware v0.3):
  - ESP32-CAM AI-Thinker con la OV2640, sin la placa MB. Unos 40 × 27 × 12 mm, más la lente.
  - Portapilas de una 18650. Unos 77 × 21 × 19 mm; medir el modelo real.
  - TP4056 con protección y USB (unos 26 × 17 mm).
  - TPL5110, módulo clon de Adafruit (unos 20 × 18 mm). Su potenciómetro y el botón **Pwr** son útiles desde fuera, al menos el botón.
  - MT3608 (unos 37 × 17 mm), con el potenciómetro accesible solo con la caja abierta.
  - C1 de 1000 µF electrolítico (unos Ø10 × 20 mm), el AO3401 en su placa adaptadora y las resistencias.
  - LED de 3 W a 850 nm en placa estrella de unos 20 mm. Disipa poco calor porque va a unos 100 mA y solo durante segundos.
  - Antena de 2,4 GHz con cable u.FL, que sale de la caja: pasacables o rosca SMA.
- La cámara mira hacia abajo por la cara inferior, a través de una ventana o un hueco con protector.

## Enfoques considerados

| Enfoque | Qué supone | Veredicto |
|---|---|---|
| **A. Techo + raíl en cola de milano + clip** | Placa en el techo con agujeros en ranura de arco para girarla, una columna corta y un raíl horizontal. La caja entra deslizándose hacia el fondo hasta el tope y se saca hacia la puerta. | **Elegido.** La palanca es corta y rígida, es fácil de imprimir, la posición se repite y se saca por el lado de la puerta. |
| B. Brazo en L desde la pared del fondo | Unos 200 mm de vuelo hasta el centro del cristal. | Descartado: un brazo impreso se dobla y se deforma con el tiempo, y eso cambia el enfoque. |
| C. Techo con rótula | Orientación libre. | Descartado: la rótula impresa puede ceder y solo hace falta el giro. |

## Lo que se ha decidido

- Enfoque A, en PETG y con OpenSCAD como herramienta (decisión mía: paramétrico y en texto, para que viva en el repo).
- Hay dos piezas principales: el **soporte** (placa, columna y raíl hembra) y la **caja** (cuerpo y tapa, con el raíl macho en la cara de arriba).
- La caja se mete hacia el fondo y se saca hacia la puerta.

## Lo que queda al constructor

- Perfil exacto de la cola de milano, holguras de impresión y diseño del clip (pestaña flexible con rampa).
- Distribución interior de los componentes y cómo se sujetan (columnas con tornillos M2/M2.5, ranuras, bridas).
- Cómo se cierra la caja: tornillos y una junta o un labio contra goteo.
- Posición y ángulo del LED IR respecto a la lente, para evitar reflejos en el cristal. Por ejemplo, desplazado e inclinado, con una pequeña visera entre el LED y la lente.
- Medida y forma de la ventana de la cámara.
- Por dónde sale la antena y cómo se ve el USB con su tapón.
- Una bolsita de gel de sílice o un hueco para ella, contra la condensación.
- Si el botón Pwr se puede pulsar desde fuera.
- Pieza de prueba: una plantilla pequeña de raíl y clip para comprobar las holguras antes de imprimir las piezas enteras.

## Pendiente de la prueba con AI-on-the-edge

`d_lente`, el tipo de lente (160° u otra) y la luz (IR o blanca) siguen abiertos. El diseño los deja como parámetros y la versión 1 sale con los valores iniciales.
