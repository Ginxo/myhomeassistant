package discovery

import (
	"encoding/json"
	"testing"
)

func build(t *testing.T, lastBoot bool) map[string]map[string]any {
	t.Helper()
	topics := NewTopics("ha-power-agent", "workstation_main", "homeassistant")
	msgs, err := Build(Params{
		NodeID: "workstation_main", DiscoveryPrefix: "homeassistant",
		DeviceName: "Workstation Main", SuggestedArea: "Office Room",
		Version: "1.2.3", Topics: topics, IncludeLastBoot: lastBoot,
	})
	if err != nil {
		t.Fatal(err)
	}
	out := map[string]map[string]any{}
	for _, m := range msgs {
		var v map[string]any
		if err := json.Unmarshal(m.Payload, &v); err != nil {
			t.Fatalf("%s: invalid JSON: %v", m.Topic, err)
		}
		out[m.Topic] = v
	}
	return out
}

const (
	topicPower    = "homeassistant/binary_sensor/workstation_main/power/config"
	topicShutdown = "homeassistant/button/workstation_main/shutdown/config"
	topicSuspend  = "homeassistant/button/workstation_main/suspend/config"
	topicLastBoot = "homeassistant/sensor/workstation_main/last_boot/config"
)

func TestTopics(t *testing.T) {
	tp := NewTopics("ha-power-agent", "workstation_main", "homeassistant")
	want := Topics{
		Status:      "ha-power-agent/workstation_main/status",
		CmdPowerOff: "ha-power-agent/workstation_main/command/poweroff",
		CmdSuspend:  "ha-power-agent/workstation_main/command/suspend",
		LastBoot:    "ha-power-agent/workstation_main/last_boot",
		HABirth:     "homeassistant/status",
	}
	if tp != want {
		t.Fatalf("got %+v\nwant %+v", tp, want)
	}
}

func TestDiscoveryTopicsAndCount(t *testing.T) {
	if got := build(t, true); len(got) != 4 {
		t.Fatalf("want 4 configs, got %d", len(got))
	}
	got := build(t, false)
	if len(got) != 3 {
		t.Fatalf("want 3 configs without last_boot, got %d", len(got))
	}
	for _, topic := range []string{topicPower, topicShutdown, topicSuspend} {
		if _, ok := got[topic]; !ok {
			t.Errorf("missing %s", topic)
		}
	}
}

func TestPowerBinarySensorHasNoAvailability(t *testing.T) {
	p := build(t, true)[topicPower]
	expect := map[string]any{
		"name":         "Power",
		"device_class": "power",
		"state_topic":  "ha-power-agent/workstation_main/status",
		"payload_on":   "ON",
		"payload_off":  "OFF",
		"unique_id":    "workstation_main_power",
	}
	for k, v := range expect {
		if p[k] != v {
			t.Errorf("%s = %v, want %v", k, p[k], v)
		}
	}
	for _, k := range []string{"availability_topic", "availability", "payload_available", "payload_not_available", "availability_mode"} {
		if _, ok := p[k]; ok {
			t.Errorf("binary_sensor must NOT contain %q (would show unavailable instead of off)", k)
		}
	}
}

func TestButtonsUseStatusAsAvailability(t *testing.T) {
	all := build(t, true)
	for topic, want := range map[string]struct{ name, cmd, uid string }{
		topicShutdown: {"Shutdown", "ha-power-agent/workstation_main/command/poweroff", "workstation_main_shutdown"},
		topicSuspend:  {"Suspend", "ha-power-agent/workstation_main/command/suspend", "workstation_main_suspend"},
	} {
		b := all[topic]
		checks := map[string]any{
			"name":                  want.name,
			"unique_id":             want.uid,
			"command_topic":         want.cmd,
			"payload_press":         "PRESS",
			"availability_topic":    "ha-power-agent/workstation_main/status",
			"payload_available":     "ON",
			"payload_not_available": "OFF",
		}
		for k, v := range checks {
			if b[k] != v {
				t.Errorf("%s: %s = %v, want %v", topic, k, b[k], v)
			}
		}
		if _, ok := b["retain"]; ok && b["retain"] != false {
			t.Errorf("%s: button commands must never be retained", topic)
		}
	}
}

func TestLastBootSensor(t *testing.T) {
	s := build(t, true)[topicLastBoot]
	if s["device_class"] != "timestamp" || s["entity_category"] != "diagnostic" ||
		s["state_topic"] != "ha-power-agent/workstation_main/last_boot" {
		t.Fatalf("unexpected last_boot config: %v", s)
	}
}

func TestAllEntitiesShareOneDevice(t *testing.T) {
	seenUID := map[string]bool{}
	for topic, e := range build(t, true) {
		dev, ok := e["device"].(map[string]any)
		if !ok {
			t.Fatalf("%s: missing device", topic)
		}
		ids, _ := dev["identifiers"].([]any)
		if len(ids) != 1 || ids[0] != "ha_power_agent_workstation_main" {
			t.Errorf("%s: identifiers = %v", topic, ids)
		}
		if dev["name"] != "Workstation Main" || dev["suggested_area"] != "Office Room" || dev["sw_version"] != "1.2.3" {
			t.Errorf("%s: device = %v", topic, dev)
		}
		if o, _ := e["origin"].(map[string]any); o["name"] != "ha-power-agent" {
			t.Errorf("%s: origin = %v", topic, e["origin"])
		}
		uid := e["unique_id"].(string)
		if seenUID[uid] {
			t.Errorf("duplicate unique_id %s", uid)
		}
		seenUID[uid] = true
	}
}

func TestBuildRejectsIncompleteParams(t *testing.T) {
	if _, err := Build(Params{}); err == nil {
		t.Fatal("expected error")
	}
}
