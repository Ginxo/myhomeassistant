# ha-power-agent

Micro-agente en Go (binario estático, `CGO_ENABLED=0`) que expone el estado de
este PC a Home Assistant por MQTT Auto-Discovery y permite **apagarlo** y
**suspenderlo** en remoto. Arranca con `systemd` en el boot (sin sesión gráfica),
corre como usuario de sistema sin privilegios y ejecuta las acciones vía
D-Bus/logind autorizadas por una regla **polkit** mínima. SELinux sigue en
*Enforcing*.

## Estructura

```
cmd/ha-power-agent/      main: config, D-Bus, señales, wiring
internal/config/         carga/validación de variables de entorno
internal/discovery/      topics + payloads de HA Discovery
internal/agent/          máquina de estados MQTT, anti-bucle, suspend/resume, SIGTERM
internal/mqttclient/     adaptador paho (LWT, clean session, auto-reconnect)
internal/logind/         PowerOff / Suspend / PrepareForSleep + inhibidor "delay"
internal/backoff/        backoff exponencial con jitter
internal/sysinfo/        boot time (/proc/stat btime)
deploy/                  env.example, regla polkit, unidad systemd
scripts/install.sh       instalación idempotente
scripts/verify.sh        verificación end-to-end de la instalación real
e2e/                     harness E2E (broker embebido + binario real en dry-run; módulo Go aparte)
```

## Contrato MQTT

Los topics usan `MQTT_PREFIX` y `NODE_ID` del env; los ejemplos de este README usan los valores de `deploy/env.example` (`ha-power-agent` y `my_pc`).

| Topic | Payload | QoS / retain | Quién |
|---|---|---|---|
| `ha-power-agent/my_pc/status` | `ON` / `OFF` | 1 / retained (también es el LWT `OFF`) | agente |
| `ha-power-agent/my_pc/command/poweroff` | `PRESS` | 1 / **nunca retained** | HA |
| `ha-power-agent/my_pc/command/suspend` | `PRESS` | 1 / **nunca retained** | HA |
| `ha-power-agent/my_pc/last_boot` | RFC 3339 | 1 / retained | agente |
| `homeassistant/status` | `online` | — | HA (birth): el agente re-publica Discovery |
| `homeassistant/{binary_sensor,button,sensor}/my_pc/*/config` | JSON | 1 / retained | agente |

Ciclo de vida:

- **Conectar**: reintenta indefinidamente con backoff exponencial (1 s → 60 s, ±20 % jitter), cancelable por `context`. En cada conexión (y en cada auto-reconexión de paho): Discovery + `ON` + `last_boot`, todos retenidos, y suscripción a los comandos.
- **SIGTERM/SIGINT** (`systemctl stop`, apagado del PC): `OFF` retenido → `DISCONNECT` → salida 0.
- **Caída abrupta** (kill -9, cable, cuelgue): el broker publica el LWT `OFF` retenido.
- **`PrepareForSleep(true)`** (desde HA o desde GNOME): `OFF` con timeout 1,5 s → `DISCONNECT` → libera el inhibidor *delay* de logind para que la suspensión continúe. Si no hay red, como mucho se retrasa la suspensión unos 3 s (después el inhibidor se libera solo).
- **`PrepareForSleep(false)`**: vuelve a coger el inhibidor, reconecta enseguida (con backoff mientras vuelve el Wi-Fi/DHCP) y re-publica `ON` + Discovery.
- **Anti-bucle**: en ambos topics de comando se ignora cualquier mensaje con `Retained() == true` (y se borra del broker publicando un retenido vacío); solo se acepta el payload exacto `PRESS`, y solo una acción a la vez.

Entidades (un solo dispositivo, `HA_DEVICE_NAME`, área sugerida `HA_SUGGESTED_AREA`):

- `binary_sensor.my_pc_power`: `device_class: power`, **sin `availability_topic`** → con el PC apagado o suspendido muestra `off`, no `unavailable`.
- `button.my_pc_shutdown` y `button.my_pc_suspend`: disponibilidad atada a `status` → se deshabilitan con el PC en `OFF`.
- `sensor.my_pc_last_boot`: `timestamp`, categoría diagnóstico.

---

## 1. Requisitos previos (una vez)

```bash
sudo dnf install -y golang make mosquitto
```

`mosquitto` solo se usa por sus clientes (`mosquitto_pub`/`mosquitto_sub`) para verificar; el servicio local de mosquitto no hace falta (no lo habilites).

En Home Assistant, crea un usuario MQTT para el agente (Ajustes → Personas → Usuarios, o `logins` del add-on Mosquitto).

## 2. Compilar y probar

```bash
make check
```

Ejecuta `go vet`, `gofmt`, los tests con `-race` y compila `bin/ha-power-agent` (estático, `-trimpath`).

Prueba end-to-end sin instalar nada (binario real + D-Bus del sistema + broker MQTT embebido en `127.0.0.1:18830`, en dry-run: no apaga ni suspende):

```bash
make e2e
```

Cubre: `PRESS` retenido ignorado y borrado en ambos topics, `PRESS` en vivo aceptado, payload en minúsculas rechazado, re-publicación de Discovery con el birth de HA, `OFF` tras `SIGTERM`, LWT `OFF` tras `kill -9` e inhibidor de logind adquirido.

Comprobación del binario:

```bash
file bin/ha-power-agent
```

## 3. Instalar (idempotente)

```bash
sudo ./scripts/install.sh
```

Qué hace (seguro de repetir):

1. Crea el usuario `ha-power-agent` (`useradd --system --user-group --no-create-home --shell /usr/sbin/nologin`) si no existe.
2. Instala `/usr/local/bin/ha-power-agent` (0755 root:root).
3. Crea `/etc/ha-power-agent/env` (0600 root:root) a partir de la plantilla **solo si no existe**; nunca pisa tus credenciales. Rellena todas las variables obligatorias (`MQTT_BROKER`, `MQTT_USER`, `MQTT_PASSWORD`, `NODE_ID`, `MQTT_PREFIX`, `HA_DEVICE_NAME`, `HA_SUGGESTED_AREA`): sin ellas el agente no arranca.
4. Instala `/etc/polkit-1/rules.d/50-ha-power-agent.rules` y `/etc/systemd/system/ha-power-agent.service`.
5. `restorecon -Fv` sobre todo lo instalado (el binario queda `bin_t` y el proceso corre como `unconfined_service_t`). No toca `setenforce`.
6. Valida la config como usuario del servicio (`systemd-run ... -check-config`), `daemon-reload` y `enable`. Solo hace `restart` si la validación pasa y no queda ningún `CHANGE_ME`; si no, deja el servicio parado y te dice qué corregir.

Pon las credenciales y arranca:

```bash
sudoedit /etc/ha-power-agent/env
```

```bash
sudo systemctl restart ha-power-agent
```

> **Primera prueba recomendada:** pon `AGENT_DRY_RUN=true` en el env, reinicia el servicio, pasa la verificación y luego vuelve a `false`. En dry-run el agente registra en el log `DRY RUN: would call ...PowerOff/Suspend` en lugar de ejecutar la acción.

## 4. Verificar

### Automático

```bash
sudo ./scripts/verify.sh
```

Comprueba: servicio enabled/active, que corre como `ha-power-agent`, que no se ve ningún secreto en `ps`, que `/proc/<pid>/environ` no lo pueden leer otros usuarios, permisos del env, SELinux Enforcing con contextos correctos y sin AVCs, polkit (las 6 acciones permitidas para el usuario del servicio y `reboot`/`hibernate` denegadas, con `pkcheck`, sin ejecutar nada), `status=ON` retenido, Discovery presente, `binary_sensor` sin availability y **rechazo de retained en ambos topics** (y que se borran). En dry-run también comprueba que un `PRESS` en vivo sí se acepta.

Ciclo real de suspensión con autodespertar por RTC a los 45 s:

```bash
sudo ./scripts/verify.sh --suspend-cycle 45
```

### Manual

Logs en vivo:

```bash
journalctl -u ha-power-agent -f
```

Logs del arranque actual:

```bash
journalctl -u ha-power-agent -b --no-pager
```

Para no exponer la contraseña en `ps`, los clientes mosquitto leen opciones de `~/.config/mosquitto_pub` y `~/.config/mosquitto_sub`:

```bash
install -m 0600 /dev/null ~/.config/mosquitto_sub && printf -- '-h homeassistant.local\n-p 1883\n-u TU_USUARIO\n-P TU_PASSWORD\n' > ~/.config/mosquitto_sub && cp -p ~/.config/mosquitto_sub ~/.config/mosquitto_pub
```

Ver estado y Discovery:

```bash
mosquitto_sub -v -t 'ha-power-agent/my_pc/#' -t 'homeassistant/+/my_pc/+/config'
```

**Prueba anti-bucle (ambos topics)**: publica un `PRESS` **retenido**. El PC NO debe apagarse ni suspenderse; en el journal aparece `ignoring retained command message (anti-loop protection)` para cada topic y el retenido se borra:

```bash
mosquitto_pub -t ha-power-agent/my_pc/command/poweroff -m PRESS -q 1 -r
```

```bash
mosquitto_pub -t ha-power-agent/my_pc/command/suspend -m PRESS -q 1 -r
```

```bash
journalctl -u ha-power-agent --since -1min --no-pager | grep 'ignoring retained'
```

```bash
mosquitto_sub -t 'ha-power-agent/my_pc/command/#' --retained-only -W 2 -v
```

(lo último no debe imprimir nada).

**Ciclo suspend/resume** (local, por logind, igual que GNOME):

```bash
sudo rtcwake -m no -s 45 && systemctl suspend
```

Al despertar:

```bash
journalctl -u ha-power-agent --since -3min --no-pager
```

Debe verse `PrepareForSleep(true)` → `went offline reason=suspend status_published=true` → `PrepareForSleep(false)` → `connected to mqtt broker` → `published discovery and status`. Desde otro equipo, `mosquitto_sub -t ha-power-agent/my_pc/status` muestra `OFF` durante la suspensión.

**Comprobar el endurecimiento**:

```bash
systemd-analyze security ha-power-agent.service
```

### En Home Assistant

1. Ajustes → Dispositivos y servicios → MQTT → tu dispositivo (`HA_DEVICE_NAME`, área `HA_SUGGESTED_AREA`).
2. Con el PC encendido: `Power` = *Encendido*, y los botones `Shutdown` y `Suspend` habilitados.
3. Pulsa **Suspend**: `Power` pasa a *Apagado* en 1–2 s y los botones se deshabilitan (no `unavailable` en el sensor). Despierta el PC: vuelve a *Encendido*.
4. Pulsa **Shutdown**: el PC se apaga; `Power` = *Apagado*.
5. Reinicia HA o el add-on Mosquitto: el dispositivo y el estado se recuperan solos (retained + birth `homeassistant/status`).

Plantilla rápida (Herramientas para desarrolladores → Plantilla):

```
{{ states('binary_sensor.my_pc_power') }} / {{ states('button.my_pc_shutdown') }}
```

Con el PC suspendido debe dar `off / unavailable`.

---

## Notas de seguridad

- **Sin root en ejecución**: `User=ha-power-agent`, `NoNewPrivileges=true`, `CapabilityBoundingSet=` vacío, sin SUID ni sudo. logind recibe la llamada D-Bus y polkit decide con la regla, que solo cubre a ese usuario y a las 6 acciones pedidas; todo lo demás sigue la política por defecto.
- **Inhibidor de suspensión**: el agente toma un inhibidor `delay` de `sleep` (`org.freedesktop.login1.inhibit-delay-sleep`, permitido a cualquier usuario por la política por defecto de logind). Por eso la regla polkit no necesita acciones extra. Nunca bloquea: logind lo limita a `InhibitDelayMaxSec` (5 s) y el agente lo suelta como mucho a los 3 s.
- **Credenciales**: solo en `/etc/ha-power-agent/env` (0600 root:root), que PID 1 lee vía `EnvironmentFile=`; nunca en argv ni en el binario. El agente hace `unsetenv` de `MQTT_PASSWORD` al arrancar. Ojo: `/proc/<pid>/environ` conserva la copia inicial del kernel, pero solo la pueden leer root y el propio usuario del servicio (verify.sh lo comprueba).
- **Mosquitto** sin TLS en LAN: la contraseña viaja en claro por la red local. Si lo necesitas, usa `MQTT_BROKER=ssl://...:8883` (soportado por paho).
- **Encender el PC** queda fuera del alcance (el agente no corre con el PC apagado); para eso usa la integración Wake on LAN de HA.

## Desinstalar

```bash
make uninstall
```

Conserva `/etc/ha-power-agent` y el usuario. Para eliminarlos también:

```bash
sudo rm -rf /etc/ha-power-agent && sudo userdel ha-power-agent
```
