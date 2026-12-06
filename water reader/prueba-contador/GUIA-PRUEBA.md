# Prueba rápida: ESP32-CAM + AI-on-the-edge sobre el contador

Prueba desechable. Solo responde a tres preguntas antes de diseñar el resto:

1. **Tiempo** desde que se da corriente hasta que la lectura llega por MQTT.
2. **Cobertura Wi-Fi** (RSSI) en la arqueta con la tapa de hierro cerrada.
3. **Iluminación**: ¿se leen bien los rodillos rojos y la aguja con LED blanco? ¿Y con IR de 850 nm?

En esta prueba no intervienen el C3, el MOSFET ni la batería. La CAM se alimenta por USB a 5 V, con una powerbank o un cargador.

Versión de referencia: **AI-on-the-edge-device v16.1.0** (11-01-2026).

---

## 1. Tarjeta microSD

- Usa una tarjeta de **4–16 GB** de una marca conocida. Con las de 32/64 GB y las genéricas hay problemas.
- Formatéala como **MBR, una sola partición, FAT32**. No sirve exFAT ni GPT. Lo más fácil en Fedora es la aplicación *Discos*: Formatear disco → «Compatible con todos los sistemas (MBR/DOS)» → crear partición FAT.
- Descarga de GitHub (Releases → v16.1.0) el fichero `AI-on-the-edge-device__manual-setup__v16.1.0.zip`, de unos 5 MB.
- Dentro hay un `sd-card.zip`: descomprímelo **en la raíz** de la tarjeta.
- Edita `wlan.ini` en la tarjeta:

```ini
ssid = "TU_WIFI"
password = "TU_CLAVE"
hostname = "contador-agua"
ip = "192.168.1.60"        ; IP fija libre de tu red
gateway = "192.168.1.1"
netmask = "255.255.255.0"
dns = "192.168.1.1"
```

## 2. Grabar el firmware

- Pon la ESP32-CAM en la placa programadora (ESP32-CAM-MB) y conéctala por USB.
- Abre el instalador web en **Chrome o Edge**: <https://jomjol.github.io/AI-on-the-edge-device/>, y elige el puerto, que aparecerá como `/dev/ttyUSB0`.
- Si no entra en modo de grabación, mantén pulsado **IO0** (en la MB), pulsa y suelta **RST**, y suelta IO0.
- Si Linux no te deja abrir el puerto, añade tu usuario al grupo `dialout` y cierra sesión.
- Mete la SD y arranca. Primero verás 3 parpadeos; luego parpadeos rápidos mientras se conecta al Wi-Fi y 3 lentos cuando ya está conectada.
- Comprueba que responde en `http://192.168.1.60`.

## 3. Montaje provisional en la arqueta

- Deja **abierta la tapa del contador**.
- Coloca la cámara **perpendicular al cristal**. Con la lente de 160° tendrá que estar a unos 5–8 cm para que los 8 rodillos y la aguja ocupen casi toda la imagen.
- Vale cartón, bridas o cinta, **pero no debe moverse** entre fotos: la alineación depende de ello.
- Enfoca girando la lente; si está pegada, rompe con cuidado el punto de pegamento. Comprueba que los rodillos de los extremos no salen demasiado curvados.

## 4. Configuración en la web (Settings → Configuration)

| Sección | Parámetro | Valor para la prueba |
|---|---|---|
| Asistente inicial | Imagen de referencia, marcas de alineación | Dos marcas con contraste que no se muevan, por ejemplo el texto «TU1M2» o el número de serie |
| Digits | ROIs | **8**: los 5 negros + los 3 rojos. Modelo `dig-cont` (el de serie) |
| Analog | ROIs | **1**: la aguja ×0,0001. Modelo `ana-cont` |
| PostProcessing | `DecimalShift` | `-4` → debe salir algo como `4087.6761` |
| PostProcessing | `PreValueUse` / `AllowNegativeRates` | `true` / `false` |
| TakeImage | `WaitBeforeTakingPicture` | `2` (por defecto es 5 s y alarga el arranque) |
| TakeImage | `LEDIntensity` | Empieza en `15`. El flash va pegado a la lente y hace reflejos |
| MQTT | `Uri` | `mqtt://IP_DE_HOME_ASSISTANT:1883` |
| MQTT | `user` / `password` | Usuario creado para la cámara en Mosquitto/HA |
| MQTT | `MainTopic` | `contador-agua` |
| MQTT | `RetainMessages` / `HomeassistantDiscovery` | `true` / `true` |
| MQTT | `MeterType` | `water_m3` |
| Registro | Guardar imágenes (ImageLogging) | Desactivado (menos escrituras en la SD) |

En la pestaña **Recognition** se ven el recorte de cada zona y lo que ha leído. Ahí es donde se juzga la iluminación.

## 5. Mediciones

Desde el PC, con `mosquitto_sub` instalado:

```bash
MQTT_PASS='clave' ./medir_arranque.sh -h IP_DE_HOME_ASSISTANT -u usuario -t contador-agua -l flash-tapa-abierta
```

El script espera a que pulses Enter **en el mismo momento en que conectas el USB** de la CAM. Después muestra cada mensaje con los segundos transcurridos y añade una línea a `resultados.csv`. Ignora las lecturas antiguas que estén retenidas.

Haz estas pruebas, cada una 3 veces, desconectando y conectando la alimentación (etiqueta `-l` entre paréntesis):

1. **Flash blanco, tapa abierta** (`flash-abierta`). Sirve de referencia.
2. **Flash blanco, tapa de hierro cerrada** (`flash-cerrada`). Mide el RSSI real; por debajo de −80 dBm habrá que mejorar la cobertura.
3. **Infrarrojo** (`ir-cerrada`): pon `LEDIntensity` = 0 y conecta los LED IR directamente a los 5 V del USB.
   - Cada LED con su propia resistencia de **68–100 Ω, ½ W** (unos 35–50 mA).
   - Colócalos a unos 45° del cristal.
   - Compara en *Recognition* los recortes de los **rodillos rojos y de la aguja** con los de la prueba 1.

**Prueba de fuga simulada:** deja que haga unas 10 rondas sin gastar agua; el valor no debe cambiar. Luego abre un grifo apenas un hilo; la aguja y el último rodillo rojo deben avanzar entre una ronda y la siguiente. Para esta prueba deja `Interval` en 2–3 min.

## 6. Qué traer de vuelta

- El fichero `resultados.csv`.
- Qué iluminación lee bien los rojos y la aguja, y una captura de *Recognition* de cada una.
- Cuántas lecturas fallidas o raras hubo en las ~10 rondas.
- Si la lente de 160° deforma los rodillos de los extremos.

> Ojo para el diseño final: la documentación de AI-on-the-edge avisa de problemas cuando la CAM se alimenta **solo a 3,3 V**. En la prueba usamos 5 V por USB a propósito. Lo de los 3,3 V se resuelve después, al elegir el regulador.
