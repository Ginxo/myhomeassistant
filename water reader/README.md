# Lector del contador de agua

Dispositivo con batería que fotografía el contador de agua (Itron Flodis, en la arqueta) y manda la foto a Home Assistant por MQTT. Un complemento de HA lee la cifra. El objetivo es **detectar fugas**: dos lecturas de noche, separadas una hora, con precisión de litro.

## Arquitectura (decidida)

1. Un temporizador despierta la ESP32-CAM cada hora más o menos. La cámara cuenta las horas y solo hace foto en la ventana de noche: la primera vez después de las 3:00 y la siguiente.
2. La ESP32-CAM hace la foto y la publica por MQTT (Mosquitto en HA). En esa misma conexión se pone en hora por NTP.
3. Un complemento local en la Raspberry Pi 4 (HA OS, aarch64), escrito en Python con TFLite (modelos `dig-cont` y `ana-cont`) y OpenCV, alinea la foto, lee los rodillos y la aguja y valida el resultado: nunca negativo y sin rodillos a medio girar. Publica la lectura con discovery y retain.
4. HA calcula el consumo de 3:00 a 4:00. Si pasa de 1 L dos noches seguidas, avisa de fuga.
5. Las fotos se guardan 30 días y después se borran.

La cámara no procesa la imagen. Enviar la foto gasta parecido a leerla en el propio ESP32 y permite mejorar el reconocimiento sin tocar el dispositivo.

## Hardware v0.3 (con lo que ya hay)

La guía ilustrada (`diseno/hardware.html`) ya está en la v0.3: el TPL5110 sustituye al ESP32-C3 y se aprovechan las piezas que ya tenemos. Numeración de piezas: U1 TP4056, U2 TPL5110, U3 MT3608, U4 ESP32-CAM; R1 pull-down de Done, R2/R3 divisor, R4 220 Ω, R5 10 k, R6 18 Ω; C1 1000 µF, C2 100 nF.

Cadena de alimentación: **celda 18650 → TP4056 → TPL5110 → MT3608 a 5 V → pin 5V de la ESP32-CAM**.

| # | Desde | Hasta | Notas |
|---|---|---|---|
| 1 | Celda + / − | TP4056 **B+ / B−** | El TP4056 lleva protección (confirmado) |
| 2 | TP4056 **OUT+** | TPL5110 **VDD** | |
| 3 | TP4056 **OUT−** | GND común | |
| 4 | TPL5110 **DRV** | MT3608 **VIN+** | En esta placa DRV es la salida ya conmutada |
| 5 | MT3608 **VOUT+** | ESP32-CAM **5V** | **Ajustar el MT3608 a 5,0 V antes de conectar la cámara** |
| 6 | C1 1000 µF | Entre 5V y GND de la cámara | Pata larga a 5V |
| 7 | ESP32-CAM **IO13** | TPL5110 **Done** | Más una resistencia de 100 k de Done a GND |
| 8 | TPL5110 **DRV** → R2 100 k → **IO14** → R3 100 k → GND | | Más 100 nF entre IO14 y GND (medida de la batería) |
| 9 | ESP32-CAM **3V3** | AO3401 **S** | Interruptor del LED |
| 10 | AO3401 **D** → 18 Ω ½ W → LED 3 W + | LED − → GND | Unos 100 mA. Vale también dos de 39 Ω en paralelo |
| 11 | ESP32-CAM **IO2** → 220 Ω → AO3401 **G** | 10 k entre G y S | IO2 a nivel bajo enciende el LED |

Pines de la ESP32-CAM que **no se conectan**: IO12 (si recibe tensión al arrancar, la placa no arranca), IO0, U0T y U0R (solo se usan en el programador), IO4 (flash blanco de la placa) e IO16 (PSRAM).

### Puntos a cuidar

- **MT3608.** Solo sube la tensión, no la baja. No puede dar 3,3 V a partir de una Li-ion, porque con la batería por encima de 3,3 V la tensión de la batería pasaría directamente a la salida. Por eso va a **5 V al pin 5V**, y el regulador de la propia cámara (AMS1117) baja a 3,3 V. Suelen venir ajustados muy por encima de 5 V: gira el tornillo del potenciómetro hacia la izquierda y mide la salida antes de conectar nada.
- **TPL5110**, el módulo clónico de Adafruit con pines VDD, GND, Delay, DRV y Done:
  - El intervalo se ajusta con el potenciómetro, entre 1 s y 2 h. Ponlo hacia 1 h; la cifra exacta da igual, porque la cámara mide el intervalo real cada noche contra NTP.
  - El botón **Pwr** enciende la cámara a mano. Cómo usarlo para «leer ahora» queda pendiente en el firmware.
  - Conviene cortar el puente **LED Enable** de la cara de abajo, para que el LED de la placa no se vea en la foto.
  - Prueba: con la celda puesta, pulsa Pwr. DRV debe marcar la tensión de la batería.
- **Energía.** En reposo gasta unos 5 µA (TP4056, protección y TPL5110). Las 24 veces al día que despierta sin Wi-Fi gastan unos 0,2 mAh, y las 2 lecturas, unos 0,8 mAh contando las pérdidas del MT3608 y del AMS1117. En total, unos 1–1,5 mAh al día: **una celda de 3000 mAh dura más de un año**, y lo que más gasta es su propia autodescarga. Se carga sin sacarla, por el USB del TP4056.
- **Bloqueos.** Si la cámara se cuelga sin activar Done, el TPL5110 la apaga y la vuelve a encender al acabar el intervalo. Para que un bloqueo no cueste una hora de batería, el firmware tendrá además su propio límite de tiempo.

### Piezas

| Ya las tenemos | Faltan |
|---|---|
| ESP32-CAM AI-Thinker con OV2640 y el programador MB | 1 celda 18650 de marca, de 3000–3500 mAh |
| TPL5110 (clon de Adafruit) | Portapilas para una 18650 |
| TP4056 con protección | Antena de 2,4 GHz con cable u.FL (y mover el puente de 0 Ω de la antena) |
| MT3608 | Placa adaptadora SOT-23 para el AO3401, si no la tenemos |
| AO3401 | Resistencia de 18 Ω ½ W (o dos de 39 Ω) |
| LED 3 W 850 nm 120° | |
| Resistencias y condensadores (1000 µF, 100 nF, 100 k, 10 k, 220 Ω) | |

El ESP32-C3 queda libre. La caja será una pieza impresa en 3D, a medida.

## Pendiente

- [ ] **Prueba con AI-on-the-edge** (`prueba-contador/`): IR o luz blanca, lente de 160° o normal, y distancia al cristal.
- [ ] Diseñar la caja en 3D.
- [ ] Firmware de la ESP32-CAM: contar las horas, ventana de noche, NTP, MQTT, Done y límite de tiempo.
- [ ] Complemento de HA: lectura, validación, MQTT discovery y rotación de fotos.
- [ ] Automatización de fuga en HA.

## Archivos

- `prueba-contador/GUIA-PRUEBA.md`: guía de la prueba con AI-on-the-edge v16.1.0.
- `prueba-contador/medir_arranque.sh`: mide el tiempo de arranque y la cobertura por MQTT. La contraseña se pasa en la variable `MQTT_PASS`.
- `diseno/hardware.html`: guía de montaje ilustrada (v0.3), publicada en <https://claude.ai/artifact/LXCd3UddeHB6644Fopaxz8>.
- `diseno/gen/`: el generador de esa página. Se ejecuta con `python3 gen.py ../hardware.html` desde `diseno/gen`.
