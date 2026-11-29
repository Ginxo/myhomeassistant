package agent

import (
	"context"
	"strings"
	"syscall"
	"testing"
	"time"

	"ha-power-agent/internal/backoff"
	"ha-power-agent/internal/discovery"
)

var testTopics = discovery.NewTopics("ha-power-agent", "workstation_main", "homeassistant")

func newTestAgent(t *testing.T, b *fakeBroker, p *fakePower, s SleepWatcher) *Agent {
	t.Helper()
	msgs, err := discovery.Build(discovery.Params{
		NodeID: "workstation_main", DiscoveryPrefix: "homeassistant", DeviceName: "Workstation Main",
		SuggestedArea: "Office Room", Version: "test", Topics: testTopics, IncludeLastBoot: true,
	})
	if err != nil {
		t.Fatal(err)
	}
	opts := Options{
		Topics:         testTopics,
		Discovery:      msgs,
		LastBoot:       "2026-11-29T08:00:00Z",
		NewClient:      b.factory,
		Power:          p,
		Logger:         discardLogger(),
		Backoff:        backoff.Config{Min: time.Millisecond, Max: 5 * time.Millisecond, Jitter: 0},
		PublishTimeout: 200 * time.Millisecond,
	}
	if s != nil {
		opts.Sleep = s
	}
	a, err := New(opts)
	if err != nil {
		t.Fatal(err)
	}
	return a
}

// connectedAgent wires a client through onConnect so subscriptions exist.
func connectedAgent(t *testing.T) (*Agent, *fakeBroker, *fakePower, *fakeClient) {
	b := newFakeBroker(0)
	p := newFakePower()
	a := newTestAgent(t, b, p, nil)
	c := b.factory(Hooks{OnConnect: a.onConnect}).(*fakeClient)
	a.setActive(c)
	c.Connect()
	return a, b, p, c
}

func eventually(t *testing.T, what string, cond func() bool) {
	t.Helper()
	deadline := time.Now().Add(2 * time.Second)
	for time.Now().Before(deadline) {
		if cond() {
			return
		}
		time.Sleep(2 * time.Millisecond)
	}
	t.Fatalf("timed out waiting for: %s", what)
}

func waitConnected(t *testing.T, b *fakeBroker) int {
	t.Helper()
	select {
	case id := <-b.connected:
		return id
	case <-time.After(2 * time.Second):
		t.Fatal("client never connected")
		return 0
	}
}

func lastStatus(pubs []published) (published, bool) {
	for i := len(pubs) - 1; i >= 0; i-- {
		if pubs[i].Topic == testTopics.Status {
			return pubs[i], true
		}
	}
	return published{}, false
}

// ---------------------------------------------------------------------------
// Anti-loop: retained messages on BOTH command topics must be ignored.
// ---------------------------------------------------------------------------

func TestRetainedCommandsAreRejectedOnBothTopics(t *testing.T) {
	for _, topic := range []string{testTopics.CmdPowerOff, testTopics.CmdSuspend} {
		t.Run(topic, func(t *testing.T) {
			_, b, p, _ := connectedAgent(t)

			h := b.handler(topic)
			if h == nil {
				t.Fatalf("no subscription on %s", topic)
			}
			h(nil, fakeMessage{topic: topic, payload: []byte("PRESS"), retained: true})

			// Give a (wrongly) spawned goroutine the chance to run.
			select {
			case got := <-p.called:
				t.Fatalf("retained PRESS on %s triggered %s", topic, got)
			case <-time.After(50 * time.Millisecond):
			}
			if po, su := p.counts(); po != 0 || su != 0 {
				t.Fatalf("power called: poweroff=%d suspend=%d", po, su)
			}

			// The stale retained message must be cleared (empty retained payload).
			_, pubs := b.snapshot()
			cleared := false
			for _, pub := range pubs {
				if pub.Topic == topic && pub.Retained && pub.Payload == "" {
					cleared = true
				}
			}
			if !cleared {
				t.Fatalf("retained message on %s was not cleared", topic)
			}
		})
	}
}

func TestHandleCommandDecisions(t *testing.T) {
	cases := []struct {
		name     string
		action   Action
		topic    string
		payload  string
		retained bool
		want     Decision
	}{
		{"poweroff retained PRESS", ActionPowerOff, testTopics.CmdPowerOff, "PRESS", true, DecisionRetained},
		{"suspend retained PRESS", ActionSuspend, testTopics.CmdSuspend, "PRESS", true, DecisionRetained},
		{"poweroff retained empty", ActionPowerOff, testTopics.CmdPowerOff, "", true, DecisionRetained},
		{"poweroff lowercase", ActionPowerOff, testTopics.CmdPowerOff, "press", false, DecisionBadPayload},
		{"suspend trailing newline", ActionSuspend, testTopics.CmdSuspend, "PRESS\n", false, DecisionBadPayload},
		{"suspend empty", ActionSuspend, testTopics.CmdSuspend, "", false, DecisionBadPayload},
		{"poweroff ON", ActionPowerOff, testTopics.CmdPowerOff, "ON", false, DecisionBadPayload},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			a, _, p, c := connectedAgent(t)
			got := a.HandleCommand(c, tc.action, fakeMessage{tc.topic, []byte(tc.payload), tc.retained})
			if got != tc.want {
				t.Fatalf("decision = %s, want %s", got, tc.want)
			}
			time.Sleep(20 * time.Millisecond)
			if po, su := p.counts(); po+su != 0 {
				t.Fatalf("power must not be called (poweroff=%d suspend=%d)", po, su)
			}
		})
	}
}

func TestLivePressExecutesTheRightAction(t *testing.T) {
	for _, tc := range []struct {
		topic, want string
	}{
		{testTopics.CmdPowerOff, "poweroff"},
		{testTopics.CmdSuspend, "suspend"},
	} {
		t.Run(tc.want, func(t *testing.T) {
			_, b, p, _ := connectedAgent(t)
			b.handler(tc.topic)(nil, fakeMessage{topic: tc.topic, payload: []byte("PRESS")})
			select {
			case got := <-p.called:
				if got != tc.want {
					t.Fatalf("called %s, want %s", got, tc.want)
				}
			case <-time.After(time.Second):
				t.Fatal("power action not executed")
			}
		})
	}
}

func TestConcurrentCommandIsRejectedWhileBusy(t *testing.T) {
	a, _, p, c := connectedAgent(t)
	p.block = make(chan struct{})
	defer close(p.block)

	msg := fakeMessage{topic: testTopics.CmdSuspend, payload: []byte("PRESS")}
	if d := a.HandleCommand(c, ActionSuspend, msg); d != DecisionExecuted {
		t.Fatalf("first: %s", d)
	}
	<-p.called
	if d := a.HandleCommand(c, ActionPowerOff, fakeMessage{topic: testTopics.CmdPowerOff, payload: []byte("PRESS")}); d != DecisionBusy {
		t.Fatalf("second: %s, want %s", d, DecisionBusy)
	}
}

// ---------------------------------------------------------------------------
// OnConnect contract.
// ---------------------------------------------------------------------------

func TestOnConnectPublishesDiscoveryStatusAndLastBootRetained(t *testing.T) {
	_, b, _, _ := connectedAgent(t)
	_, pubs := b.snapshot()

	var discoveryCount int
	var sawOn, sawBoot bool
	for _, p := range pubs {
		if !p.Retained || p.QoS != 1 {
			t.Errorf("publish %s must be QoS1 retained (qos=%d retained=%v)", p.Topic, p.QoS, p.Retained)
		}
		switch {
		case strings.HasPrefix(p.Topic, "homeassistant/") && strings.HasSuffix(p.Topic, "/config"):
			discoveryCount++
		case p.Topic == testTopics.Status && p.Payload == "ON":
			sawOn = true
		case p.Topic == testTopics.LastBoot && p.Payload == "2026-11-29T08:00:00Z":
			sawBoot = true
		}
	}
	if discoveryCount != 4 || !sawOn || !sawBoot {
		t.Fatalf("discovery=%d on=%v last_boot=%v; pubs=%+v", discoveryCount, sawOn, sawBoot, pubs)
	}
	for _, topic := range []string{testTopics.CmdPowerOff, testTopics.CmdSuspend, testTopics.HABirth} {
		if b.handler(topic) == nil {
			t.Errorf("missing subscription: %s", topic)
		}
	}
}

func TestHABirthRepublishesDiscovery(t *testing.T) {
	_, b, _, _ := connectedAgent(t)
	_, before := b.snapshot()
	b.handler(testTopics.HABirth)(nil, fakeMessage{topic: testTopics.HABirth, payload: []byte("online")})
	eventually(t, "republish after HA birth", func() bool {
		_, after := b.snapshot()
		return len(after) >= 2*len(before)
	})
}

// ---------------------------------------------------------------------------
// Full lifecycle: backoff -> ON -> suspend (OFF, disconnect, Ready) ->
// resume (reconnect, ON) -> shutdown (OFF, disconnect).
// ---------------------------------------------------------------------------

func TestRunLifecycleWithBackoffSuspendResumeAndShutdown(t *testing.T) {
	b := newFakeBroker(3) // first 3 connects fail -> exercises backoff
	p := newFakePower()
	s := newFakeSleep()
	a := newTestAgent(t, b, p, s)

	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- a.Run(ctx) }()

	first := waitConnected(t, b)
	if first != 4 {
		t.Fatalf("expected 4th client to connect after 3 failures, got #%d", first)
	}

	// Suspend.
	s.ch <- true
	select {
	case <-s.ready:
	case <-time.After(2 * time.Second):
		t.Fatal("Ready() not called before sleep")
	}
	events, pubs := b.snapshot()
	if st, _ := lastStatus(pubs); st.Payload != "OFF" || !st.Retained || st.QoS != 1 {
		t.Fatalf("before sleep last status = %+v, want OFF qos1 retained", st)
	}
	if events[len(events)-1] != "disconnect#4" {
		t.Fatalf("expected clean disconnect before sleep, events=%v", events)
	}

	// Resume.
	s.ch <- false
	second := waitConnected(t, b)
	if second == first {
		t.Fatal("expected a fresh client after resume")
	}
	_, pubs = b.snapshot()
	if st, _ := lastStatus(pubs); st.Payload != "ON" {
		t.Fatalf("after resume last status = %+v, want ON", st)
	}

	// Shutdown.
	cancel()
	select {
	case err := <-done:
		if err != nil {
			t.Fatalf("Run returned %v", err)
		}
	case <-time.After(2 * time.Second):
		t.Fatal("Run did not return after cancel")
	}
	events, pubs = b.snapshot()
	if st, _ := lastStatus(pubs); st.Payload != "OFF" {
		t.Fatalf("after shutdown last status = %+v, want OFF", st)
	}
	if !strings.HasPrefix(events[len(events)-1], "disconnect#") {
		t.Fatalf("expected final disconnect, events=%v", events)
	}
	if po, su := p.counts(); po+su != 0 {
		t.Fatal("no power action expected")
	}
}

func TestSleepWhileBrokerUnreachableReleasesInhibitor(t *testing.T) {
	b := newFakeBroker(1 << 30) // broker never reachable
	s := newFakeSleep()
	a := newTestAgent(t, b, newFakePower(), s)
	a.o.Backoff = backoff.Config{Min: 50 * time.Millisecond, Max: 50 * time.Millisecond}

	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- a.Run(ctx) }()

	eventually(t, "a failed attempt", func() bool { e, _ := b.snapshot(); return len(e) > 0 })
	s.ch <- true
	select {
	case <-s.ready:
	case <-time.After(2 * time.Second):
		t.Fatal("Ready() must be called even if the broker is unreachable")
	}
	cancel()
	if err := <-done; err != nil {
		t.Fatalf("Run returned %v", err)
	}
}

// ---------------------------------------------------------------------------
// Signal handling: SIGTERM -> OFF (QoS1 retained) -> DISCONNECT -> Run returns nil.
// ---------------------------------------------------------------------------

func TestSIGTERMPublishesOffAndExitsCleanly(t *testing.T) {
	for _, sig := range []syscall.Signal{syscall.SIGTERM, syscall.SIGINT} {
		t.Run(sig.String(), func(t *testing.T) {
			b := newFakeBroker(0)
			a := newTestAgent(t, b, newFakePower(), newFakeSleep())

			ctx, stop := SignalContext(context.Background())
			defer stop()
			done := make(chan error, 1)
			go func() { done <- a.Run(ctx) }()
			waitConnected(t, b)

			if err := syscall.Kill(syscall.Getpid(), sig); err != nil {
				t.Fatal(err)
			}
			select {
			case err := <-done:
				if err != nil {
					t.Fatalf("Run returned %v", err)
				}
			case <-time.After(2 * time.Second):
				t.Fatalf("Run did not stop on %s", sig)
			}

			events, pubs := b.snapshot()
			st, ok := lastStatus(pubs)
			if !ok || st.Payload != "OFF" || st.QoS != 1 || !st.Retained {
				t.Fatalf("last status = %+v, want OFF qos1 retained", st)
			}
			if events[len(events)-1] != "disconnect#1" || events[len(events)-2] != "publish "+testTopics.Status+" OFF" {
				t.Fatalf("expected OFF then DISCONNECT at the end, events=%v", events)
			}
		})
	}
}

func TestNewRequiresDependencies(t *testing.T) {
	if _, err := New(Options{}); err == nil {
		t.Fatal("expected error")
	}
}
