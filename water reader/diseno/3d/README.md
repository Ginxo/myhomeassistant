# Caja y soporte de techo del lector de agua (OpenSCAD, PETG)

Soporte fijo al techo de la hornacina (placa con 3 ranuras en arco, columna y canal en cola de milano) y caja extraíble con la electrónica (cuerpo + tapa) que se desliza por el canal y se fija con un clip. Todo es paramétrico.

## Ficheros

| Fichero | Qué es |
|---|---|
| `params.scad` | Todos los parámetros (medidas, holguras, óptica). **Aquí se edita.** |
| `rail.scad` | Raíl en cola de milano y clip (macho en la caja, hembra en el soporte) |
| `soporte.scad` | Soporte de techo |
| `componentes.scad` | Marco de la caja y volúmenes de los componentes (fantasmas) |
| `caja.scad` | Cuerpo y tapa de la caja |
| `probeta.scad` | Trozo de raíl y clip para ajustar `holgura` antes de imprimir lo demás |
| `montaje.scad` | Vista de montaje con la hornacina de contexto |
| `check.py`, `test_geom.py` | Herramientas y pruebas de geometría |
| `exportar.sh` | Genera los STL en `stl/` |
| `stl/` | `soporte.stl`, `caja.stl`, `tapa.stl`, `probeta.stl`, ya en postura de impresión |

Comandos (desde `diseno/3d/`; hace falta `openscad` en el PATH):

```
openscad caja.scad            # vista de la caja con los componentes en gris (también soporte.scad, probeta.scad, montaje.scad)
python3 -m unittest test_geom -v   # pruebas de geometría (tardan unos minutos)
./exportar.sh                 # regenera stl/  (./exportar.sh otra_carpeta para otra salida)
```

Tras cambiar un parámetro: pasar las pruebas y volver a exportar.

## Antes de imprimir: medir

Los componentes de `params.scad` marcados `// MEDIR` son medidas provisionales. Medir cada uno con calibre y corregir:

- `esp32cam` (largo, ancho, alto), `lente_d`, `lente_alto`
- `esp32_pcb_z`: de la cara inferior del volumen de la ESP32-CAM a la cara superior de la placa
- `esp32_lente_x`: del eje de la lente al borde corto más cercano de la placa (posición de la lente en la placa)
- `portapilas` (largo, ancho, alto con la boca arriba); la celda 18650 es `celda`
- `tp4056` y `usb_hueco`: tamaño de la clavija USB (ancho, alto) con el enchufe real puesto
- `tpl5110`: tamaño y posición del botón Pwr y del potenciómetro Delay
- `mt3608` (y la posición de su potenciómetro), `c1`, `ao3401`
- `led_estrella_d`, `led_alto`
- `visera_ang`: semiángulo de la visera; con la lente de 160° poner `visera_ang` ≈ 80 para que no tape el campo

`d_lente` (65 por defecto, rango 50–80) sale de la prueba de enfoque con AI-on-the-edge: distancia de la punta de la lente al cristal con la que los rodillos salen nítidos.

## Orden de trabajo

1. Medir (arriba) y editar `params.scad`; pasar las pruebas.
2. **Imprimir la probeta primero** (`stl/probeta.stl`, dos piezas de 40 mm). Ajustar `holgura` (0,3 por defecto) hasta que:
   - el macho entra en la hembra con una mano, sin juego;
   - el clip salta al llegar al tope;
   - se suelta con un dedo.
   Si hay juego, bajar `holgura`; si hay que forzar, subirla (pasos de 0,05 mm).
3. Exportar de nuevo e imprimir soporte, caja y tapa.

### Ajustes de PETG

Capa de 0,2 mm, 4 perímetros, relleno del 30 % en el soporte (en la caja y la tapa basta lo mismo). Tapón del USB (rebaje en la cara +X): en TPU o silicona, no en PETG.

### Postura de impresión (la que ya traen los STL)

- **Caja**: apoyada en su cara −Y (la de la puerta). Raíl, paredes y columnas crecen en vertical; ventana, USB y SMA quedan como agujeros horizontales pequeños; la visera es un voladizo de 4 mm. La punta de la lengüeta del clip y su pulsador estriado apoyan en la cama. La cara recta del diente del clip (la que retiene la caja) mira a la cama: es un voladizo de 1,5 mm con un chaflán de sacrificio de 0,3 mm al pie; si sale colgando, repasarla con una cuchilla para que quede recta. Sin soportes. **Atención a la lengüeta del clip**: con esta postura crece a lo largo de Z (30 mm de largo, 2,4 mm de grosor) y al flexionarla se tira de las capas entre sí, que es el punto débil de la impresión FDM. Imprimir a temperatura alta de PETG (buena adhesión entre capas), poner 100 % de relleno o más perímetros localmente en la lengüeta (modificador en el laminador), probar el clip antes con la probeta y tener una caja de repuesto. La barra del TPL5110 es un puente de unos 25 mm: debe salir bien; si cuelga, bajar velocidad y subir ventilador.
- **Tapa**: plana, con la cara exterior en la cama. Sin soportes.
- **Soporte**: del revés, con la placa en la cama y la columna hacia arriba; el canal queda abierto por arriba. El bloque del raíl (57 mm en Y) es más largo que la columna (30 mm), así que una transición troncopiramidal a 45° (`transicion()` en `soporte.scad`) lo une a la columna: sin ella, la cara plana del bloque sería un voladizo de hasta 18 mm. El flanco de 60° de la cola de milano, los nervios y la boca abocinada tampoco tienen voladizos (las ranuras atraviesan la placa, sin rebaje): **no necesita soportes**; lo comprueba `test_sin_voladizos_al_imprimir`. Mide 80 x 80 x 75 mm.
- **Probeta**: tal cual. Hembra con la cara superior del canal en la cama, boca hacia arriba: bloque macizo sin partes en voladizo salvo el flanco de 60°. Macho **de pie sobre su extremo −Y, como la caja**: la placa queda vertical (40 mm de alto) y el raíl, la lengüeta y su pulsador crecen a lo largo, con las capas cruzando la flexión igual que en la caja; así la probeta prueba de verdad la lengüeta que se va a imprimir. Lleva un pie de 12 x 3 mm bajo la placa (lado −X) para apoyarse; conviene un brim. Sin soportes.

## Montaje de la electrónica (orden)

1. **ESP32-CAM enfocada ANTES de instalarla**: la lente no se alcanza una vez montada. Hacer el enfoque con la placa fuera de la caja.
2. Encajar la ESP32-CAM en las dos pestañas elásticas y las guías, con la lente en la ventana.
3. TP4056 sobre su apoyo, contra el tope.
4. TPL5110 de pie en su cuna (pared −Y delante, topes detrás); el botón Pwr queda bajo el pulsador flexible y el potenciómetro Delay frente al agujero de 3 mm.
5. MT3608 contra la pared −Y: su potenciómetro se alcanza con la tapa quitada. **Ajustar a 5,0 V con el polímetro antes de conectar la cámara.**
6. AO3401 sobre su placa, elevado sobre la columna del tornillo.
7. LED en su asiento inclinado, tras la pared que lo separa de la cámara.
8. Portapilas 18650 el último: fijarlo con cinta de doble cara o una gota de pegamento (para sacar la ESP32-CAM hay que quitarlo antes).
9. Antena SMA de mampara en la pared −X; cola u.FL a la ESP32-CAM.
10. Bolsita de gel de sílice en su hueco.
11. Tapa con 4 tornillos M2.5 (rosca directa en el PETG, agujero piloto de 2,2 mm): apretar sin pasarse.

## Instalación

Tornillería (×3): taco de 6 mm, tornillo de 4 x 40 de **cabeza alomada** (no avellanada) y **arandela ancha DIN 9021 M4 (Ø12)**. La placa no tiene rebaje: la arandela apoya en su cara inferior plana, con los 6 mm de placa entre la cabeza y el techo. Las ranuras están a 30°, 150° y 270° (la de 270° hacia la puerta, delante de la boca del canal), fuera del bloque del raíl: el destornillador sube recto hasta cada tornillo.

La caja tapa los tres tornillos, así que el orden es este:

1. Presentar el soporte en el techo, centrado sobre el contador (el eje de la lente sobre el centro del cristal) y con la boca del canal hacia la puerta. Marcar el centro de las tres ranuras.
2. Taladrar y poner los tacos.
3. Poner los tornillos con su arandela, **flojos**: la placa tiene que poder girar.
4. Meter la caja hasta que el clip haga clic.
5. Hacer una foto y girar el soporte con la caja (±20°) hasta que los rodillos salgan rectos.
6. **Marcar a lápiz en el techo el borde de la placa** (dos esquinas como mínimo): es la referencia del ángulo.
7. Quitar la caja.
8. Apretar del todo los tres tornillos, comprobando que la placa sigue en las marcas.
9. Volver a meter la caja y repetir la foto para confirmar.

## Uso diario

- **Quitar la caja**: apretar con un dedo el pulsador estriado de la punta de la lengüeta del clip (asoma delante del soporte, en el lado +X del raíl) hacia ABAJO, desde el lado de la puerta, y tirar de la caja hacia la puerta.
- Cargar por el USB (tapón de TPU/silicona fuera) y volver a taparlo.
- **Poner la caja**: apoyar la cara superior contra el soporte y empujar hacia el fondo hasta oír el clic. La boca del canal está abocinada (2,5 mm por lado) y la punta del raíl tiene chaflán, así que entra aunque llegue desviada un par de milímetros. Girada 180° no entra (el perfil es asimétrico).

## Prueba física

- [ ] El clip entra solo (salta al llegar al tope).
- [ ] Se suelta con un dedo.
- [ ] No hay holgura apreciable al agitar la caja.
- [ ] Entra a ciegas: con la caja desviada un par de mm, la boca la guía.
- [ ] **Posición repetible**: la cola de milano es de un solo flanco (60° en −X, vertical en +X), así que dentro de la holgura la caja se asienta por gravedad con un pequeño balanceo, siempre hacia el mismo lado (≈1–1,5°). Sacar y meter la caja tres veces y comparar las fotos: el encuadre debe ser idéntico. Si cambia, bajar `holgura`.
- [ ] La foto sale nítida y los rodillos rectos.

## Riesgos a comprobar en el sitio

- **Reflejo del LED en el cristal**: cae a unos 16 mm del centro. Si tapa los rodillos, cambiar `led_dist` y `led_angulo` y reimprimir la caja.
- **Condensación**: el gel de sílice ayuda; revisar la lente de vez en cuando y cambiar la bolsita.
