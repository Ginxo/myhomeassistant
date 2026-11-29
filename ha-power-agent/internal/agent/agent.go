// Package agent implements the MQTT lifecycle of ha-power-agent:
//
//	connect (infinite exponential backoff, ctx-cancellable)
//	  -> OnConnect: discovery + status ON + last_boot + subscriptions
//	  -> wait for shutdown (ctx) or PrepareForSleep(true)
//	       shutdown: publish OFF, disconnect, return
//	       sleep:    publish OFF (short timeout), disconnect, release delay
//	                 inhibitor, wait for PrepareForSleep(false), reconnect.
//
// The MQTT client, power backend and sleep watcher are interfaces so the whole
// state machine is unit-testable without a broker or D-Bus.
package agent

import (
	"context"
	"errors"
	"log/slog"
	"sync"
	"sync/atomic"
	"time"

	mqtt "github.com/eclipse/paho.mqtt.golang"

	"ha-power-agent/internal/backoff"
	"ha-power-agent/internal/discovery"
)

// Client is the subset of mqtt.Client used by the agent.
type Client interface {
	Connect() mqtt.Token
	Disconnect(quiesce uint)
	Publish(topic string, qos byte, retained bool, payload interface{}) mqtt.Token
	Subscribe(topic string, qos byte, callback mqtt.MessageHandler) mqtt.Token
}

// Hooks are wired into every new client by the factory.
type Hooks struct {
	OnConnect        func(Client)
	OnConnectionLost func(error)
}

// ClientFactory creates a fresh, not yet connected, client.
type ClientFactory func(Hooks) Client

// PowerController executes power actions.
type PowerController interface {
	PowerOff(ctx context.Context) error
	Suspend(ctx context.Context) error
}

// SleepWatcher reports logind PrepareForSleep transitions.
type SleepWatcher interface {
	// Events yields true right before sleeping and false after resuming.
	// It is closed only if the underlying bus connection is lost.
	Events() <-chan bool
	// Ready signals that pre-sleep work is done (releases the delay lock).
	Ready()
}

// Action identifies a remote command.
type Action string

const (
	ActionPowerOff Action = "poweroff"
	ActionSuspend  Action = "suspend"
)

// Options configures an Agent.
type Options struct {
	Topics    discovery.Topics
	Discovery []discovery.Message
	LastBoot  string // RFC 3339; empty disables the last_boot publish

	NewClient ClientFactory
	Power     PowerController
	Sleep     SleepWatcher // optional
	Logger    *slog.Logger

	Backoff             backoff.Config
	PublishTimeout      time.Duration // normal publishes / shutdown OFF (default 2s)
	SleepPublishTimeout time.Duration // OFF before suspend (default 1.5s)
	DisconnectQuiesce   uint          // ms (default 250)
	CommandTimeout      time.Duration // D-Bus call timeout (default 15s)
}

// Agent is the long-running service.
type Agent struct {
	o    Options
	log  *slog.Logger
	busy atomic.Bool // a power command is in flight

	// mu serialises announcements and goOffline so that an OnConnect running
	// concurrently (paho calls it in its own goroutine) can never publish ON
	// after we have published OFF for a suspend/shutdown.
	mu     sync.Mutex
	active Client // the client of the current session; nil once offline
}

var (
	errSleeping    = errors.New("system is going to sleep")
	errWatcherGone = errors.New("sleep watcher channel closed (D-Bus connection lost)")
)

// New validates options and applies defaults.
func New(o Options) (*Agent, error) {
	if o.NewClient == nil || o.Power == nil {
		return nil, errors.New("agent: NewClient and Power are required")
	}
	if o.Logger == nil {
		o.Logger = slog.Default()
	}
	if o.PublishTimeout <= 0 {
		o.PublishTimeout = 2 * time.Second
	}
	if o.SleepPublishTimeout <= 0 {
		o.SleepPublishTimeout = 1500 * time.Millisecond
	}
	if o.DisconnectQuiesce == 0 {
		o.DisconnectQuiesce = 250
	}
	if o.CommandTimeout <= 0 {
		o.CommandTimeout = 15 * time.Second
	}
	return &Agent{o: o, log: o.Logger}, nil
}

func (a *Agent) sleepEvents() <-chan bool {
	if a.o.Sleep == nil {
		return nil // receiving from nil blocks forever: sleep handling disabled
	}
	return a.o.Sleep.Events()
}

func (a *Agent) sleepReady() {
	if a.o.Sleep != nil {
		a.o.Sleep.Ready()
	}
}

// Run blocks until ctx is cancelled (returns nil) or an unrecoverable error
// occurs (non-nil; systemd restarts the service).
func (a *Agent) Run(ctx context.Context) error {
	events := a.sleepEvents()
	for {
		c, err := a.connect(ctx, events)
		switch {
		case ctx.Err() != nil:
			return nil
		case errors.Is(err, errSleeping):
			a.sleepReady()
			if err := a.waitResume(ctx, events); err != nil {
				return err
			}
			if ctx.Err() != nil {
				return nil
			}
			continue
		case err != nil:
			return err
		}

		// Connected: paho auto-reconnects on transient drops; OnConnect
		// re-publishes everything each time.
		err = a.connected(ctx, c, events)
		if err != nil || ctx.Err() != nil {
			return err
		}
		// Resumed from sleep: loop and reconnect immediately.
	}
}

// connected waits while the session is up.
func (a *Agent) connected(ctx context.Context, c Client, events <-chan bool) error {
	for {
		select {
		case <-ctx.Done():
			a.goOffline(c, "shutdown", a.o.PublishTimeout)
			return nil
		case sleeping, ok := <-events:
			if !ok {
				a.goOffline(c, "d-bus lost", a.o.PublishTimeout)
				return errWatcherGone
			}
			if !sleeping {
				continue // spurious resume while awake
			}
			a.log.Info("PrepareForSleep(true): going offline before suspend")
			a.goOffline(c, "suspend", a.o.SleepPublishTimeout)
			a.sleepReady()
			if err := a.waitResume(ctx, events); err != nil {
				return err
			}
			return nil
		}
	}
}

// waitResume blocks until PrepareForSleep(false) or ctx cancellation.
func (a *Agent) waitResume(ctx context.Context, events <-chan bool) error {
	for {
		select {
		case <-ctx.Done():
			return nil
		case sleeping, ok := <-events:
			if !ok {
				return errWatcherGone
			}
			if !sleeping {
				a.log.Info("PrepareForSleep(false): resumed, reconnecting to broker")
				return nil
			}
		}
	}
}

// connect retries forever with exponential backoff until connected, ctx is
// cancelled, or the system starts going to sleep.
func (a *Agent) connect(ctx context.Context, events <-chan bool) (Client, error) {
	b := backoff.New(a.o.Backoff)
	hooks := Hooks{
		OnConnect: a.onConnect,
		OnConnectionLost: func(err error) {
			a.log.Warn("mqtt connection lost; paho will auto-reconnect", "err", err)
		},
	}
	for attempt := 1; ; attempt++ {
		c := a.o.NewClient(hooks)
		a.setActive(c)
		tok := c.Connect()

	waitToken:
		for {
			select {
			case <-ctx.Done():
				c.Disconnect(0)
				return nil, ctx.Err()
			case sleeping, ok := <-events:
				if !ok {
					c.Disconnect(0)
					return nil, errWatcherGone
				}
				if sleeping {
					c.Disconnect(0)
					return nil, errSleeping
				}
			case <-tok.Done():
				break waitToken
			}
		}
		if err := tok.Error(); err == nil {
			a.log.Info("connected to mqtt broker", "attempt", attempt)
			return c, nil
		} else {
			delay := b.Next()
			a.log.Warn("mqtt connect failed; retrying", "attempt", attempt, "retry_in", delay.Round(time.Millisecond), "err", err)
			t := time.NewTimer(delay)
		wait:
			for {
				select {
				case <-ctx.Done():
					t.Stop()
					return nil, ctx.Err()
				case sleeping, ok := <-events:
					if !ok {
						t.Stop()
						return nil, errWatcherGone
					}
					if sleeping {
						t.Stop()
						return nil, errSleeping
					}
					// Resume while retrying: network is likely back, retry now.
					t.Stop()
					b.Reset()
					break wait
				case <-t.C:
					break wait
				}
			}
		}
	}
}

func (a *Agent) setActive(c Client) {
	a.mu.Lock()
	a.active = c
	a.mu.Unlock()
}

// onConnect runs on every (re)connection: announce, mark ON, subscribe.
func (a *Agent) onConnect(c Client) {
	a.publishAnnouncement(c)

	subs := []struct {
		topic   string
		handler mqtt.MessageHandler
	}{
		{a.o.Topics.CmdPowerOff, a.commandHandler(c, ActionPowerOff)},
		{a.o.Topics.CmdSuspend, a.commandHandler(c, ActionSuspend)},
		{a.o.Topics.HABirth, a.birthHandler(c)},
	}
	for _, s := range subs {
		if s.topic == "" {
			continue
		}
		tok := c.Subscribe(s.topic, 1, s.handler)
		if !tok.WaitTimeout(a.o.PublishTimeout) {
			a.log.Error("subscribe timed out", "topic", s.topic)
		} else if err := tok.Error(); err != nil {
			a.log.Error("subscribe failed", "topic", s.topic, "err", err)
		}
	}
}

// publishAnnouncement (re)publishes discovery configs, status ON and last_boot,
// all retained so they survive HA restarts.
func (a *Agent) publishAnnouncement(c Client) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.active != c {
		return // session already went offline (or was superseded)
	}
	for _, m := range a.o.Discovery {
		a.publish(c, m.Topic, m.Payload, a.o.PublishTimeout)
	}
	a.publish(c, a.o.Topics.Status, []byte(discovery.PayloadOn), a.o.PublishTimeout)
	if a.o.LastBoot != "" && a.o.Topics.LastBoot != "" {
		a.publish(c, a.o.Topics.LastBoot, []byte(a.o.LastBoot), a.o.PublishTimeout)
	}
	a.log.Info("published discovery and status", "status", discovery.PayloadOn, "configs", len(a.o.Discovery))
}

// publish sends a retained QoS 1 message and waits up to timeout.
func (a *Agent) publish(c Client, topic string, payload []byte, timeout time.Duration) bool {
	tok := c.Publish(topic, 1, true, payload)
	if !tok.WaitTimeout(timeout) {
		a.log.Warn("publish timed out", "topic", topic, "timeout", timeout)
		return false
	}
	if err := tok.Error(); err != nil {
		a.log.Warn("publish failed", "topic", topic, "err", err)
		return false
	}
	return true
}

// goOffline publishes OFF (bounded wait) and disconnects cleanly. A clean
// DISCONNECT makes the broker discard the LWT, hence the explicit OFF.
func (a *Agent) goOffline(c Client, reason string, timeout time.Duration) {
	a.mu.Lock()
	defer a.mu.Unlock()
	a.active = nil
	ok := a.publish(c, a.o.Topics.Status, []byte(discovery.PayloadOff), timeout)
	c.Disconnect(a.o.DisconnectQuiesce)
	a.log.Info("went offline", "reason", reason, "status_published", ok)
}

// birthHandler re-announces when Home Assistant comes back online.
func (a *Agent) birthHandler(c Client) mqtt.MessageHandler {
	return func(_ mqtt.Client, m mqtt.Message) {
		if string(m.Payload()) != discovery.PayloadOnline {
			return
		}
		a.log.Info("home assistant came online; re-publishing discovery")
		go a.publishAnnouncement(c)
	}
}

// commandHandler returns the subscriber for a command topic.
func (a *Agent) commandHandler(c Client, action Action) mqtt.MessageHandler {
	return func(_ mqtt.Client, m mqtt.Message) {
		a.HandleCommand(c, action, m)
	}
}

// Decision is the outcome of HandleCommand (exposed for tests and logs).
type Decision string

const (
	DecisionExecuted   Decision = "executed"
	DecisionRetained   Decision = "rejected_retained"
	DecisionBadPayload Decision = "rejected_payload"
	DecisionBusy       Decision = "rejected_busy"
)

// HandleCommand applies the anti-loop rules and, if accepted, runs the action
// asynchronously so the MQTT router is never blocked.
//
// Rules:
//  1. msg.Retained() == true is ALWAYS ignored (a stale retained PRESS must
//     never power off/suspend the machine at boot or resume). The retained
//     message is also cleared from the broker with an empty retained publish.
//  2. Only the exact payload "PRESS" is accepted.
//  3. Only one power command may be in flight at a time.
func (a *Agent) HandleCommand(c Client, action Action, m mqtt.Message) Decision {
	log := a.log.With("action", string(action), "topic", m.Topic())

	if m.Retained() {
		log.Warn("ignoring retained command message (anti-loop protection)", "payload_len", len(m.Payload()))
		if len(m.Payload()) > 0 && c != nil {
			// Clear the retained message; an empty payload is not "PRESS" so
			// its live delivery back to us is ignored by rule 2.
			c.Publish(m.Topic(), 1, true, []byte{})
		}
		return DecisionRetained
	}
	if string(m.Payload()) != discovery.PayloadPress {
		log.Warn("ignoring command with unexpected payload", "payload_len", len(m.Payload()))
		return DecisionBadPayload
	}
	if !a.busy.CompareAndSwap(false, true) {
		log.Warn("ignoring command: another power action is in progress")
		return DecisionBusy
	}

	log.Info("accepted command")
	go func() {
		defer a.busy.Store(false)
		ctx, cancel := context.WithTimeout(context.Background(), a.o.CommandTimeout)
		defer cancel()
		var err error
		switch action {
		case ActionPowerOff:
			err = a.o.Power.PowerOff(ctx)
		case ActionSuspend:
			err = a.o.Power.Suspend(ctx)
		}
		if err != nil {
			log.Error("power action failed", "err", err)
			return
		}
		log.Info("power action dispatched")
	}()
	return DecisionExecuted
}
