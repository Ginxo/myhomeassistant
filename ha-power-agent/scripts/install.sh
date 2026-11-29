#!/usr/bin/env bash
# Idempotent installer for ha-power-agent on Fedora (SELinux Enforcing).
# Run from the project root AFTER `make build`:   sudo ./scripts/install.sh
# Re-running is safe: it never overwrites an existing /etc/ha-power-agent/env.
set -euo pipefail

SVC_USER=ha-power-agent
BIN_SRC=bin/ha-power-agent
BIN_DST=/usr/local/bin/ha-power-agent
ENV_DIR=/etc/ha-power-agent
ENV_FILE=$ENV_DIR/env
UNIT_DST=/etc/systemd/system/ha-power-agent.service
RULE_DST=/etc/polkit-1/rules.d/50-ha-power-agent.rules

[[ $EUID -eq 0 ]] || { echo "run with sudo (installation only; the service itself runs unprivileged)" >&2; exit 1; }
[[ -x $BIN_SRC ]] || { echo "missing $BIN_SRC — run 'make build' first" >&2; exit 1; }

echo "==> SELinux mode: $(getenforce)"
[[ $(getenforce) == Enforcing ]] || echo "WARNING: SELinux is not Enforcing; this installer never changes it."

echo "==> system user $SVC_USER"
if ! id -u "$SVC_USER" &>/dev/null; then
  useradd --system --user-group --no-create-home --home-dir / \
          --shell /usr/sbin/nologin --comment "Home Assistant power agent" "$SVC_USER"
fi
id "$SVC_USER"

echo "==> binary -> $BIN_DST"
install -D -o root -g root -m 0755 "$BIN_SRC" "$BIN_DST"

echo "==> config dir $ENV_DIR"
install -d -o root -g root -m 0755 "$ENV_DIR"
install -o root -g root -m 0644 deploy/env.example "$ENV_DIR/env.example"
if [[ ! -e $ENV_FILE ]]; then
  install -o root -g root -m 0600 deploy/env.example "$ENV_FILE"
  echo "    created $ENV_FILE from template — EDIT all required values (MQTT_BROKER, MQTT_USER, MQTT_PASSWORD, NODE_ID, ...)"
else
  echo "    keeping existing $ENV_FILE"
fi
chown root:root "$ENV_FILE"; chmod 0600 "$ENV_FILE"

echo "==> polkit rule -> $RULE_DST"
install -o root -g root -m 0644 deploy/50-ha-power-agent.rules "$RULE_DST"

echo "==> systemd unit -> $UNIT_DST"
install -o root -g root -m 0644 deploy/ha-power-agent.service "$UNIT_DST"

echo "==> restorecon (SELinux contexts)"
restorecon -Fv "$BIN_DST" "$UNIT_DST" "$RULE_DST"
restorecon -RFv "$ENV_DIR"
ls -Z "$BIN_DST" "$UNIT_DST" "$RULE_DST" "$ENV_FILE"

echo "==> validate config as the service user"
CONFIG_OK=1
# Transient unit: systemd parses the EnvironmentFile exactly like the real unit.
if ! systemd-run --quiet --wait --pipe --collect \
     -p User="$SVC_USER" -p EnvironmentFile="$ENV_FILE" -p NoNewPrivileges=true \
     "$BIN_DST" -check-config; then
  echo "    config check failed — fix $ENV_FILE" >&2
  CONFIG_OK=0
fi

echo "==> enable + (re)start"
systemctl daemon-reload
systemctl enable ha-power-agent.service
if grep -qE '^[A-Z_]+="?CHANGE_ME' "$ENV_FILE" || [[ $CONFIG_OK -ne 1 ]]; then
  systemctl stop ha-power-agent.service 2>/dev/null || true
  echo "    NOT starting: fix credentials/config in $ENV_FILE (see env.example), then: sudo systemctl restart ha-power-agent"
else
  systemctl restart ha-power-agent.service
  sleep 2
  systemctl --no-pager --lines=15 status ha-power-agent.service || true
fi
echo "==> done"
