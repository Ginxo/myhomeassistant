#!/usr/bin/env bash
# End-to-end verification of an installed ha-power-agent.
#
#   sudo ./scripts/verify.sh                      # service, SELinux, polkit, MQTT, retained rejection
#   sudo ./scripts/verify.sh --suspend-cycle 45   # + real suspend, RTC auto-wake after 45 s
#
# Needs: mosquitto clients (sudo dnf install -y mosquitto).
# MQTT credentials are read from /etc/ha-power-agent/env and handed to
# mosquitto_pub/sub through a private options file, never via argv.
set -uo pipefail

ENV_FILE=/etc/ha-power-agent/env
UNIT=ha-power-agent.service
SVC_USER=ha-power-agent
SUSPEND_SECS=0
ASSUME_YES=0

while [[ $# -gt 0 ]]; do
  case $1 in
    --suspend-cycle) SUSPEND_SECS=${2:?seconds}; shift 2 ;;
    --yes|-y)        ASSUME_YES=1; shift ;;
    *) echo "usage: $0 [--yes] [--suspend-cycle SECONDS]" >&2; exit 2 ;;
  esac
done

[[ $EUID -eq 0 ]] || { echo "run with sudo (reads $ENV_FILE and the journal)" >&2; exit 1; }

PASS=0; FAIL=0
ok()   { echo "  [PASS] $*"; PASS=$((PASS+1)); }
ko()   { echo "  [FAIL] $*"; FAIL=$((FAIL+1)); }
step() { echo; echo "== $*"; }

# Read KEY from a systemd EnvironmentFile (last wins, surrounding quotes stripped).
envval() {
  local v
  v=$(sed -n "s/^[[:space:]]*$1=//p" "$ENV_FILE" | tail -n1)
  v=${v%\"}; v=${v#\"}; v=${v%\'}; v=${v#\'}
  printf '%s' "${v:-$2}"
}

# Required in the env file (no defaults, the agent refuses to start without them).
for key in MQTT_BROKER MQTT_USER MQTT_PASSWORD NODE_ID MQTT_PREFIX HA_DEVICE_NAME HA_SUGGESTED_AREA; do
  [[ -n $(envval $key "") ]] || { echo "$ENV_FILE: missing required $key" >&2; exit 1; }
done
BROKER=$(envval MQTT_BROKER "")
MQTT_USER=$(envval MQTT_USER "")
MQTT_PASS=$(envval MQTT_PASSWORD "")
PREFIX=$(envval MQTT_PREFIX "")
NODE=$(envval NODE_ID "")
DISC=$(envval HA_DISCOVERY_PREFIX homeassistant)
DRY=$(envval AGENT_DRY_RUN false)
HOSTPORT=${BROKER#*://}; MQTT_HOST=${HOSTPORT%%:*}; MQTT_PORT=${HOSTPORT##*:}
[[ $MQTT_PORT == "$MQTT_HOST" ]] && MQTT_PORT=1883

STATUS_T=$PREFIX/$NODE/status
POWEROFF_T=$PREFIX/$NODE/command/poweroff
SUSPEND_T=$PREFIX/$NODE/command/suspend

# ---------------------------------------------------------------------------
step "1. systemd service"
systemctl is-enabled --quiet $UNIT && ok "enabled at boot" || ko "not enabled"
systemctl is-active  --quiet $UNIT && ok "active"          || ko "not active"
PID=$(systemctl show -p MainPID --value $UNIT)
if [[ ${PID:-0} -gt 0 ]]; then
  RUSER=$(ps -o user= -p "$PID")
  [[ $RUSER == "$SVC_USER" ]] && ok "runs as $RUSER (not root)" || ko "runs as $RUSER"
  ps -o args= -p "$PID" | grep -qiE 'pass|MQTT_' && ko "argv leaks secrets" || ok "argv: $(ps -o args= -p "$PID")"
  if runuser -u nobody -- cat /proc/"$PID"/environ &>/dev/null; then ko "/proc/$PID/environ readable by others"
  else ok "/proc/$PID/environ not readable by other users"; fi
  echo "  memory: $(systemctl show -p MemoryCurrent --value $UNIT) bytes (MemoryMax=$(systemctl show -p MemoryMax --value $UNIT))"
fi
st=$(stat -c '%U:%G %a' "$ENV_FILE")
[[ $st == "root:root 600" ]] && ok "$ENV_FILE is $st" || ko "$ENV_FILE is $st (want root:root 600)"

# ---------------------------------------------------------------------------
step "2. SELinux"
[[ $(getenforce) == Enforcing ]] && ok "Enforcing" || ko "SELinux is $(getenforce)"
for f in /usr/local/bin/ha-power-agent /etc/systemd/system/$UNIT /etc/polkit-1/rules.d/50-ha-power-agent.rules "$ENV_FILE"; do
  cur=$(stat -c %C "$f"); want=$(matchpathcon -n "$f" 2>/dev/null)
  [[ $cur == "$want" ]] && ok "$f  $cur" || ko "$f is $cur, policy wants $want (run restorecon -Fv $f)"
done
[[ ${PID:-0} -gt 0 ]] && echo "  process domain: $(ps -o label= -p "$PID")"
ausearch -m AVC -ts recent -c ha-power-agent &>/dev/null && ko "recent AVC denials (ausearch -m AVC -ts recent)" || ok "no recent AVC denials"

# ---------------------------------------------------------------------------
step "3. polkit (as $SVC_USER, nothing is executed)"
for a in power-off power-off-multiple-sessions power-off-ignore-inhibit suspend suspend-multiple-sessions suspend-ignore-inhibit; do
  if runuser -u $SVC_USER -- sh -c "pkcheck --action-id org.freedesktop.login1.$a --process \$\$" &>/dev/null
  then ok "allowed: $a"; else ko "NOT allowed: $a"; fi
done
for a in reboot hibernate set-wall-message; do
  if runuser -u $SVC_USER -- sh -c "pkcheck --action-id org.freedesktop.login1.$a --process \$\$" &>/dev/null
  then ko "unexpectedly allowed: $a"; else ok "denied (as expected): $a"; fi
done

# ---------------------------------------------------------------------------
step "4. journal"
journalctl -u $UNIT -b --no-pager -n 8 -o cat
journalctl -u $UNIT -b --no-pager -o cat | grep -q 'published discovery and status' \
  && ok "agent announced itself this boot" || ko "no 'published discovery and status' in this boot's journal"

# ---------------------------------------------------------------------------
if ! command -v mosquitto_sub &>/dev/null; then
  echo; echo "mosquitto clients missing: sudo dnf install -y mosquitto  (skipping MQTT checks)"
else
  CFG=$(mktemp -d); chmod 700 "$CFG"; trap 'rm -rf "$CFG"' EXIT
  for tool in mosquitto_sub mosquitto_pub; do
    { echo "-h $MQTT_HOST"; echo "-p $MQTT_PORT"
      [[ -n $MQTT_USER ]] && echo "-u $MQTT_USER"
      [[ -n $MQTT_PASS ]] && echo "-P $MQTT_PASS"; } > "$CFG/$tool"
    chmod 600 "$CFG/$tool"
  done
  export XDG_CONFIG_HOME=$CFG
  sub() { mosquitto_sub "$@"; }
  pub() { mosquitto_pub "$@"; }

  step "5. MQTT contract on $MQTT_HOST:$MQTT_PORT"
  s=$(sub -t "$STATUS_T" -C 1 -W 5 2>/dev/null)
  [[ $s == ON ]] && ok "$STATUS_T = ON (retained)" || ko "$STATUS_T = '${s:-<none>}'"
  n=$(sub -t "$DISC/+/$NODE/+/config" --retained-only -W 3 -v 2>/dev/null | wc -l)
  [[ $n -ge 3 ]] && ok "$n retained discovery configs under $DISC/+/$NODE/" || ko "found $n discovery configs"
  sub -t "$DISC/binary_sensor/$NODE/power/config" -C 1 -W 3 2>/dev/null | grep -q availability \
    && ko "binary_sensor has availability (would show unavailable)" || ok "binary_sensor has no availability_topic"

  step "6. anti-loop: retained PRESS on both command topics must be ignored"
  if [[ $DRY != true && $ASSUME_YES -ne 1 ]]; then
    echo "  AGENT_DRY_RUN=false: if the protection were broken this PC would power off."
    read -r -p "  Continue? [y/N] " ans; [[ $ans == [yY] ]] || { echo "  skipped"; SKIP_RET=1; }
  fi
  if [[ ${SKIP_RET:-0} -ne 1 ]]; then
    since=$(date '+%Y-%m-%d %H:%M:%S')
    for t in "$POWEROFF_T" "$SUSPEND_T"; do pub -t "$t" -m PRESS -q 1 -r; done
    sleep 3
    log=$(journalctl -u $UNIT --since "$since" --no-pager -o cat)
    for t in "$POWEROFF_T" "$SUSPEND_T"; do
      grep -F "topic=$t" <<<"$log" | grep -q 'ignoring retained command' \
        && ok "retained PRESS ignored on $t" || ko "no rejection logged for $t"
      left=$(sub -t "$t" --retained-only -C 1 -W 2 2>/dev/null)
      [[ -z $left ]] && ok "retained message on $t was cleared" || ko "retained '$left' still on $t (clear: mosquitto_pub -t $t -r -n)"
    done
    grep -q 'accepted command' <<<"$log" && ko "a command was ACCEPTED (see journal)" || ok "no command executed"
    systemctl is-active --quiet $UNIT && ok "service still running" || ko "service died"

    if [[ $DRY == true ]]; then
      step "6b. dry-run: live (non-retained) PRESS must be accepted"
      since=$(date '+%Y-%m-%d %H:%M:%S')
      pub -t "$POWEROFF_T" -m PRESS -q 1; sleep 1; pub -t "$SUSPEND_T" -m PRESS -q 1; sleep 2
      log=$(journalctl -u $UNIT --since "$since" --no-pager -o cat)
      grep -q 'would call org.freedesktop.login1.Manager.PowerOff' <<<"$log" && ok "poweroff accepted (dry run)" || ko "poweroff not accepted"
      grep -q 'would call org.freedesktop.login1.Manager.Suspend'  <<<"$log" && ok "suspend accepted (dry run)"  || ko "suspend not accepted"
    fi
  fi
fi

# ---------------------------------------------------------------------------
if [[ $SUSPEND_SECS -gt 0 ]]; then
  step "7. suspend/resume cycle (RTC wake in ${SUSPEND_SECS}s)"
  since=$(date '+%Y-%m-%d %H:%M:%S')
  rtcwake -m no -s "$SUSPEND_SECS" >/dev/null   # arm RTC alarm only
  systemctl suspend                              # goes through logind -> PrepareForSleep
  sleep $((SUSPEND_SECS + 20))                   # resumes here, then give the agent time to reconnect
  log=$(journalctl -u $UNIT --since "$since" --no-pager -o cat)
  echo "$log" | sed 's/^/  | /'
  grep -q 'PrepareForSleep(true)'               <<<"$log" && ok "saw PrepareForSleep(true)"          || ko "no PrepareForSleep(true)"
  grep -q 'reason=suspend status_published=true' <<<"$log" && ok "OFF published before sleep"         || ko "OFF not confirmed before sleep"
  grep -q 'PrepareForSleep(false)'              <<<"$log" && ok "saw PrepareForSleep(false)"         || ko "no PrepareForSleep(false)"
  grep -q 'published discovery and status'       <<<"$log" && ok "ON + discovery re-published on wake" || ko "no re-announce after wake"
  if command -v mosquitto_sub &>/dev/null; then
    s=$(mosquitto_sub -t "$STATUS_T" -C 1 -W 5 2>/dev/null)
    [[ $s == ON ]] && ok "status back to ON" || ko "status is '${s:-<none>}'"
  fi
fi

echo; echo "== summary: $PASS passed, $FAIL failed"
[[ $FAIL -eq 0 ]]
