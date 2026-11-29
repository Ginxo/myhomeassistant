// Package logind talks to systemd-logind over the system D-Bus.
//
// Power actions are plain method calls with interactive=false; authorization
// is decided by polkit (see deploy/50-ha-power-agent.rules), so the process
// needs no root, no sudo, no SUID and no capabilities.
package logind

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"

	"github.com/godbus/dbus/v5"
)

const (
	busName   = "org.freedesktop.login1"
	objPath   = dbus.ObjectPath("/org/freedesktop/login1")
	managerIf = "org.freedesktop.login1.Manager"
)

// Manager implements agent.PowerController via logind.
type Manager struct {
	obj dbus.BusObject
}

// NewManager binds to logind on an existing system bus connection.
func NewManager(conn *dbus.Conn) *Manager {
	return &Manager{obj: conn.Object(busName, objPath)}
}

// PowerOff calls org.freedesktop.login1.Manager.PowerOff(false).
// polkit actions: power-off, power-off-multiple-sessions, power-off-ignore-inhibit.
func (m *Manager) PowerOff(ctx context.Context) error {
	if err := m.obj.CallWithContext(ctx, managerIf+".PowerOff", 0, false).Err; err != nil {
		return fmt.Errorf("logind PowerOff: %w", err)
	}
	return nil
}

// Suspend calls org.freedesktop.login1.Manager.Suspend(false).
// polkit actions: suspend, suspend-multiple-sessions, suspend-ignore-inhibit.
func (m *Manager) Suspend(ctx context.Context) error {
	if err := m.obj.CallWithContext(ctx, managerIf+".Suspend", 0, false).Err; err != nil {
		return fmt.Errorf("logind Suspend: %w", err)
	}
	return nil
}

// SleepWatcher implements agent.SleepWatcher.
//
// It holds a logind "delay" inhibitor lock for "sleep" (polkit action
// org.freedesktop.login1.inhibit-delay-sleep, allowed to any user by default,
// so no extra polkit rule is needed). logind then waits — up to
// InhibitDelayMaxSec, 5s by default — until we close the lock FD, giving the
// agent time to publish OFF and disconnect before the network goes down.
type SleepWatcher struct {
	obj      dbus.BusObject
	log      *slog.Logger
	events   chan bool
	maxDelay time.Duration

	mu     sync.Mutex
	lock   *os.File
	safety *time.Timer
}

// WatchSleep subscribes to PrepareForSleep and takes the first delay lock.
// The watcher stops when ctx is cancelled; Events() is closed only if the bus
// connection is lost.
func WatchSleep(ctx context.Context, conn *dbus.Conn, log *slog.Logger) (*SleepWatcher, error) {
	if err := conn.AddMatchSignal(
		dbus.WithMatchObjectPath(objPath),
		dbus.WithMatchInterface(managerIf),
		dbus.WithMatchMember("PrepareForSleep"),
	); err != nil {
		return nil, fmt.Errorf("subscribe PrepareForSleep: %w", err)
	}
	sigs := make(chan *dbus.Signal, 16)
	conn.Signal(sigs)

	w := &SleepWatcher{
		obj:      conn.Object(busName, objPath),
		log:      log,
		events:   make(chan bool, 4),
		maxDelay: 3 * time.Second, // below logind's default 5s cap
	}
	w.acquire()

	go func() {
		defer conn.RemoveSignal(sigs)
		for {
			select {
			case <-ctx.Done():
				w.Ready()
				return
			case s, ok := <-sigs:
				if !ok {
					w.Ready()
					close(w.events)
					return
				}
				if s.Name != managerIf+".PrepareForSleep" || len(s.Body) != 1 {
					continue
				}
				sleeping, ok := s.Body[0].(bool)
				if !ok {
					continue
				}
				if sleeping {
					w.armSafety()
				} else {
					w.acquire() // re-arm for the next sleep cycle
				}
				select {
				case w.events <- sleeping:
				case <-ctx.Done():
					w.Ready()
					return
				}
			}
		}
	}()
	return w, nil
}

// Events implements agent.SleepWatcher.
func (w *SleepWatcher) Events() <-chan bool { return w.events }

// Ready releases the delay lock so logind can proceed with the suspend.
func (w *SleepWatcher) Ready() {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.safety != nil {
		w.safety.Stop()
		w.safety = nil
	}
	if w.lock != nil {
		_ = w.lock.Close()
		w.lock = nil
		w.log.Debug("released sleep delay inhibitor")
	}
}

// armSafety guarantees we never hold up the suspend longer than maxDelay.
func (w *SleepWatcher) armSafety() {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.safety != nil {
		w.safety.Stop()
	}
	w.safety = time.AfterFunc(w.maxDelay, func() {
		w.log.Warn("pre-sleep work took too long; releasing inhibitor")
		w.Ready()
	})
}

func (w *SleepWatcher) acquire() {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.lock != nil {
		return
	}
	var fd dbus.UnixFD
	err := w.obj.Call(managerIf+".Inhibit", 0,
		"sleep", "ha-power-agent", "Publish offline state to Home Assistant before sleeping", "delay",
	).Store(&fd)
	if err != nil {
		w.log.Warn("could not take sleep delay inhibitor; OFF before suspend is best-effort", "err", err)
		return
	}
	w.lock = os.NewFile(uintptr(fd), "logind-sleep-inhibitor")
	w.log.Debug("took sleep delay inhibitor")
}
