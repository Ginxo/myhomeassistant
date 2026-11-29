package agent

import (
	"context"
	"log/slog"
	"os"
	"os/signal"
	"syscall"
)

// ShutdownSignals are the signals that trigger a clean shutdown (OFF + DISCONNECT).
var ShutdownSignals = []os.Signal{syscall.SIGTERM, syscall.SIGINT}

// SignalContext returns a context cancelled on SIGTERM/SIGINT. systemd sends
// SIGTERM on `systemctl stop` and during poweroff.
func SignalContext(parent context.Context) (context.Context, context.CancelFunc) {
	return signal.NotifyContext(parent, ShutdownSignals...)
}

// DryRunPower logs instead of powering off / suspending. Useful to validate the
// MQTT contract (e.g. retained-message rejection) on a real machine safely.
type DryRunPower struct{ Log *slog.Logger }

func (d DryRunPower) PowerOff(context.Context) error {
	d.Log.Warn("DRY RUN: would call org.freedesktop.login1.Manager.PowerOff(false)")
	return nil
}

func (d DryRunPower) Suspend(context.Context) error {
	d.Log.Warn("DRY RUN: would call org.freedesktop.login1.Manager.Suspend(false)")
	return nil
}
