# AGENTS.md — ha-power-agent

Go MQTT agent that reports this PC's power state to Home Assistant and runs
remote Shutdown/Suspend through logind + polkit. Usage and install: README.md.
This file lists what the code alone does not tell you.

## Invariants (do not break)

- **Retained commands are always ignored.** `HandleCommand` rejects
  `msg.Retained()` on both `command/poweroff` and `command/suspend` (and clears
  the retained message). Removing it can cause a shutdown or re-suspend loop at
  every boot/resume. Only the exact payload `PRESS` is accepted.
- **The `Power` binary_sensor has no `availability_topic` on purpose**, so HA
  shows `off` (not `unavailable`) when the PC is off or asleep. The buttons DO
  use `status` as availability. Tests enforce both.
- **Do not rename `unique_id`, `node_id`, device `identifiers` or topics.** HA
  would create new entities and break existing automations.
- **No root at runtime.** Never fix a permission problem with root, sudo, SUID
  or capabilities. Power actions go through logind D-Bus and the polkit rule in
  `deploy/50-ha-power-agent.rules`; keep its action list in sync with what
  `internal/logind` calls. SELinux stays Enforcing; never `setenforce 0`.
- **Secrets only in `/etc/ha-power-agent/env`** (`EnvironmentFile=`), never in
  argv, the unit, the binary or logs.
- **No machine-specific defaults in the repo.** `MQTT_BROKER`, `MQTT_USER`,
  `MQTT_PASSWORD`, `NODE_ID`, `MQTT_PREFIX`, `HA_DEVICE_NAME` and
  `HA_SUGGESTED_AREA` are required (`config.Required`); `Load` fails if any is
  empty. Never add a default IP, user, node id or area back; docs and tests use
  neutral example values (`homeassistant.local`, `my_pc`, `test_pc`).
- **Every status/discovery publish is QoS 1 + retained.** Status `OFF` is also
  the LWT. Shutdown and pre-sleep paths publish `OFF` before `Disconnect`
  (a clean DISCONNECT discards the LWT).

## Non-obvious design

- paho calls `OnConnect` in its own goroutine. `Agent.mu`/`active` serialise
  announcements with `goOffline`, so `ON` can never land after the pre-sleep
  `OFF`. Keep that guarantee if you touch the lifecycle.
- The sleep watcher holds a logind `delay` inhibitor and releases it via
  `Ready()` (or after 3 s). Every sleep path in `agent.Run` must call `Ready()`,
  including when the broker is unreachable.
- Initial connect retries are ours (backoff + ctx); after the first success
  paho's auto-reconnect takes over and `OnConnect` re-announces each time.

## Workflow

- Never trigger real power actions while developing: use the fakes in
  `internal/agent/fakes_test.go` or `AGENT_DRY_RUN=true`.
- Before committing: `make check` (vet, gofmt, `-race` tests, static build)
  and `make e2e` (real binary + system D-Bus + embedded broker, dry run).
- `e2e/` is a separate Go module; `./...` does not include it, but
  `make check`'s gofmt step does.
- Keep it a single static binary: `CGO_ENABLED=0`, no new runtime deps.
- After changing anything under `deploy/`, reinstall with
  `sudo ./scripts/install.sh` (idempotent, runs `restorecon`) and check with
  `sudo ./scripts/verify.sh`.
