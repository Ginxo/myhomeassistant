#!/usr/bin/env bash
# Mide cuánto tarda la ESP32-CAM (AI-on-the-edge-device) desde que recibe
# alimentación hasta que publica la lectura por MQTT.
#
# Uso:
#   MQTT_PASS='...' ./medir_arranque.sh -h 192.168.1.10 -u usuario -t contador-agua -l flash-blanco
#
# Opciones:
#   -h host del broker (obligatorio)      -p puerto (1883)
#   -u usuario MQTT                       -t tema principal de la CAM (contador-agua)
#   -l etiqueta de la prueba (sin-etiqueta), p. ej. "flash-blanco", "ir", "tapa-cerrada"
#   -T tiempo máximo de espera en segundos (300)
#   -o fichero CSV donde se acumulan los resultados (resultados.csv)
#   -y no esperar a Enter (para pruebas automáticas)
#
# La contraseña se lee de la variable MQTT_PASS (o se pide por teclado si hay usuario
# y no está definida), para que no aparezca en la lista de procesos ni en el historial.

set -euo pipefail

HOST="" PORT=1883 USER_MQTT="" TOPIC="contador-agua" LABEL="sin-etiqueta"
TIMEOUT=300 CSV="resultados.csv" NOWAIT=0

while getopts "h:p:u:t:l:T:o:y" opt; do
  case "$opt" in
    h) HOST="$OPTARG" ;;  p) PORT="$OPTARG" ;;  u) USER_MQTT="$OPTARG" ;;
    t) TOPIC="$OPTARG" ;; l) LABEL="$OPTARG" ;; T) TIMEOUT="$OPTARG" ;;
    o) CSV="$OPTARG" ;;   y) NOWAIT=1 ;;
    *) sed -n '2,20p' "$0"; exit 2 ;;
  esac
done
[[ -n "$HOST" ]] || { echo "Falta -h <host del broker>"; exit 2; }
command -v mosquitto_sub >/dev/null || { echo "Falta mosquitto_sub (paquete mosquitto)"; exit 2; }

AUTH=()
if [[ -n "$USER_MQTT" ]]; then
  if [[ -z "${MQTT_PASS:-}" ]]; then read -rsp "Contraseña MQTT de $USER_MQTT: " MQTT_PASS; echo; fi
  AUTH=(-u "$USER_MQTT" -P "$MQTT_PASS")
fi

FIFO="$(mktemp -u)"; mkfifo "$FIFO"
SUB_PID=""
cleanup() { [[ -n "$SUB_PID" ]] && kill "$SUB_PID" 2>/dev/null || true; rm -f "$FIFO"; }
trap cleanup EXIT

# -R: ignora los mensajes retenidos antiguos; solo cuenta lo que publique en este arranque.
mosquitto_sub -h "$HOST" -p "$PORT" "${AUTH[@]}" -R -t "$TOPIC/#" \
  -F '@s.@N	%t	%p' >"$FIFO" 2>&1 &
SUB_PID=$!
exec 3<"$FIFO"
sleep 1
kill -0 "$SUB_PID" 2>/dev/null || { echo "mosquitto_sub no pudo conectar:"; cat <&3; exit 1; }

if (( NOWAIT )); then
  echo "Escuchando $TOPIC/# en $HOST:$PORT ..."
else
  read -rp "Pulsa Enter JUSTO al conectar la alimentación de la ESP32-CAM... "
fi
T0=$(date +%s.%N)
echo "t=0 → esperando mensajes (máx. ${TIMEOUT}s)"

T_FIRST="" T_VALUE="" RSSI="" VALUE="" ERROR=""
el() { awk -v a="$1" -v b="$T0" 'BEGIN{printf "%.1f", a-b}'; }

while true; do
  REMAIN=$(awk -v t0="$T0" -v now="$(date +%s.%N)" -v to="$TIMEOUT" 'BEGIN{r=to-(now-t0); print (r>0)?r:0}')
  if ! IFS=$'\t' read -r -t "$REMAIN" TS TOP PAY <&3; then
    echo "!! Tiempo agotado sin recibir la lectura"; break
  fi
  E=$(el "$TS")
  printf '%7ss  %-40s %s\n' "$E" "$TOP" "${PAY:0:80}"
  [[ -z "$T_FIRST" ]] && T_FIRST="$E"
  case "$TOP" in
    "$TOPIC/wifiRSSI")   RSSI="$PAY" ;;
    "$TOPIC/main/error") ERROR="$PAY" ;;
    "$TOPIC/main/value") VALUE="$PAY"; T_VALUE="$E" ;;
  esac
  # La CAM publica error y value en la misma ronda; esperamos ambos (o 3 s tras value).
  if [[ -n "$T_VALUE" && -n "$ERROR" ]]; then break; fi
  if [[ -n "$T_VALUE" ]] && awk -v a="$(el "$(date +%s.%N)")" -v b="$T_VALUE" 'BEGIN{exit !(a-b>3)}'; then break; fi
done

echo
echo "== Resumen ($LABEL) =="
echo "Primer mensaje MQTT (Wi-Fi + MQTT conectados): ${T_FIRST:-—} s"
echo "Lectura publicada:                             ${T_VALUE:-—} s"
echo "Valor: ${VALUE:-—}   Error: ${ERROR:-—}   RSSI: ${RSSI:-—} dBm"

[[ -f "$CSV" ]] || echo "fecha,etiqueta,t_primer_mensaje_s,t_lectura_s,valor,error,rssi_dbm" >"$CSV"
printf '%s,%s,%s,%s,%s,"%s",%s\n' "$(date -Iseconds)" "$LABEL" "${T_FIRST}" "${T_VALUE}" \
  "${VALUE}" "${ERROR//\"/\'}" "${RSSI}" >>"$CSV"
echo "Guardado en $CSV"
