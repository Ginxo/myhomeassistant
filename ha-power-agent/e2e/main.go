// E2E harness: embedded MQTT broker + the real agent binary in dry-run mode.
// Run from the repo root:  make e2e
package main

import (
	"bytes"
	"fmt"
	"io"
	"log/slog"
	"os"
	"os/exec"
	"strings"
	"sync"
	"syscall"
	"time"

	mqtt "github.com/mochi-mqtt/server/v2"
	"github.com/mochi-mqtt/server/v2/hooks/auth"
	"github.com/mochi-mqtt/server/v2/listeners"
	"github.com/mochi-mqtt/server/v2/packets"
)

type ev struct {
	topic, payload string
	retain         bool
}

var (
	mu     sync.Mutex
	events []ev
	fails  int
)

func check(ok bool, msg string) {
	if ok {
		fmt.Println("  [PASS]", msg)
	} else {
		fmt.Println("  [FAIL]", msg)
		fails++
	}
}

func last(topic string) (string, bool) {
	mu.Lock()
	defer mu.Unlock()
	for i := len(events) - 1; i >= 0; i-- {
		if events[i].topic == topic {
			return events[i].payload, true
		}
	}
	return "", false
}

func count(pred func(ev) bool) int {
	mu.Lock()
	defer mu.Unlock()
	n := 0
	for _, e := range events {
		if pred(e) {
			n++
		}
	}
	return n
}

type syncBuf struct {
	mu sync.Mutex
	b  bytes.Buffer
}

func (s *syncBuf) Write(p []byte) (int, error) { s.mu.Lock(); defer s.mu.Unlock(); return s.b.Write(p) }
func (s *syncBuf) String() string              { s.mu.Lock(); defer s.mu.Unlock(); return s.b.String() }

func startAgent(bin string, out io.Writer) *exec.Cmd {
	cmd := exec.Command(bin)
	cmd.Env = []string{
		"MQTT_BROKER=tcp://127.0.0.1:18830", "MQTT_USER=e2e", "MQTT_PASSWORD=e2e",
		"NODE_ID=e2e_pc", "MQTT_PREFIX=ha-power-agent",
		"HA_DEVICE_NAME=E2E PC", "HA_SUGGESTED_AREA=Lab",
		"AGENT_DRY_RUN=true", "AGENT_LOG_LEVEL=debug",
	}
	cmd.Stdout, cmd.Stderr = out, out
	if err := cmd.Start(); err != nil {
		panic(err)
	}
	return cmd
}

func main() {
	bin := os.Args[1]
	const (
		status  = "ha-power-agent/e2e_pc/status"
		cmdOff  = "ha-power-agent/e2e_pc/command/poweroff"
		cmdSusp = "ha-power-agent/e2e_pc/command/suspend"
	)

	srv := mqtt.New(&mqtt.Options{InlineClient: true, Logger: slog.New(slog.NewTextHandler(io.Discard, nil))})
	_ = srv.AddHook(new(auth.AllowHook), nil)
	_ = srv.AddListener(listeners.NewTCP(listeners.Config{ID: "t", Address: "127.0.0.1:18830"}))
	go srv.Serve()
	defer srv.Close()
	time.Sleep(200 * time.Millisecond)

	_ = srv.Subscribe("#", 1, func(_ *mqtt.Client, _ packets.Subscription, pk packets.Packet) {
		mu.Lock()
		events = append(events, ev{pk.TopicName, string(pk.Payload), pk.FixedHeader.Retain})
		mu.Unlock()
	})

	fmt.Println("== stale retained PRESS on both command topics BEFORE agent starts")
	_ = srv.Publish(cmdOff, []byte("PRESS"), true, 1)
	_ = srv.Publish(cmdSusp, []byte("PRESS"), true, 1)

	out := &syncBuf{}
	agent := startAgent(bin, out)
	time.Sleep(2 * time.Second)

	fmt.Println("== startup")
	s, _ := last(status)
	check(s == "ON", "status ON after connect (got "+s+")")
	check(count(func(e ev) bool {
		return strings.HasPrefix(e.topic, "homeassistant/") && strings.HasSuffix(e.topic, "/config")
	}) == 4, "4 discovery configs published")
	log := out.String()
	check(strings.Count(log, "ignoring retained command") == 2, "retained PRESS ignored on both topics")
	check(!strings.Contains(log, "DRY RUN"), "no power action triggered by retained messages")
	check(count(func(e ev) bool { return (e.topic == cmdOff || e.topic == cmdSusp) && e.payload == "" }) == 2, "agent cleared both retained command messages")
	check(strings.Contains(log, "took sleep delay inhibitor"), "logind sleep delay inhibitor acquired over real D-Bus")

	fmt.Println("== live PRESS")
	_ = srv.Publish(cmdOff, []byte("PRESS"), false, 1)
	time.Sleep(500 * time.Millisecond)
	_ = srv.Publish(cmdSusp, []byte("PRESS"), false, 1)
	_ = srv.Publish(cmdSusp, []byte("press"), false, 1)
	time.Sleep(500 * time.Millisecond)
	log = out.String()
	check(strings.Contains(log, "would call org.freedesktop.login1.Manager.PowerOff"), "live PRESS -> PowerOff (dry run)")
	check(strings.Contains(log, "would call org.freedesktop.login1.Manager.Suspend"), "live PRESS -> Suspend (dry run)")
	check(strings.Contains(log, "unexpected payload"), "lowercase 'press' rejected")

	fmt.Println("== HA birth")
	before := count(func(e ev) bool { return strings.HasSuffix(e.topic, "/config") })
	_ = srv.Publish("homeassistant/status", []byte("online"), false, 1)
	time.Sleep(500 * time.Millisecond)
	after := count(func(e ev) bool { return strings.HasSuffix(e.topic, "/config") })
	check(after == before+4, fmt.Sprintf("discovery re-published on HA birth (%d -> %d)", before, after))

	fmt.Println("== SIGTERM")
	_ = agent.Process.Signal(syscall.SIGTERM)
	err := agent.Wait()
	check(err == nil, fmt.Sprintf("clean exit 0 (err=%v)", err))
	s, _ = last(status)
	check(s == "OFF", "status OFF after SIGTERM (got "+s+")")

	fmt.Println("== SIGKILL -> LWT")
	out2 := &syncBuf{}
	agent = startAgent(bin, out2)
	time.Sleep(1500 * time.Millisecond)
	s, _ = last(status)
	check(s == "ON", "status ON after restart")
	_ = agent.Process.Kill()
	_ = agent.Wait()
	time.Sleep(500 * time.Millisecond)
	s, _ = last(status)
	check(s == "OFF", "LWT published OFF after SIGKILL (got "+s+")")

	fmt.Println("\n---- agent log (run 1) ----")
	fmt.Print(log)
	fmt.Printf("\n== E2E failures: %d\n", fails)
	if fails > 0 {
		os.Exit(1)
	}
}
