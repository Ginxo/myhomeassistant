package mqttclient

import (
	"testing"

	mqtt "github.com/eclipse/paho.mqtt.golang"

	"ha-power-agent/internal/agent"
	"ha-power-agent/internal/config"
)

func TestOptionsLWTAndSession(t *testing.T) {
	cfg, err := config.Load(func(k string) string {
		return map[string]string{
			config.EnvBrokerURL: "tcp://broker.example:1883", config.EnvUsername: "ha_agent", config.EnvPassword: "pw",
			config.EnvNodeID: "test_pc", config.EnvTopicPrefix: "ha-power-agent",
			config.EnvDeviceName: "Test PC", config.EnvSuggestedArea: "Test Area",
		}[k]
	})
	if err != nil {
		t.Fatal(err)
	}
	c := mqtt.NewClient(Options(cfg, "ha-power-agent/test_pc/status", agent.Hooks{}))
	r := c.OptionsReader()

	if !r.WillEnabled() || r.WillTopic() != "ha-power-agent/test_pc/status" ||
		string(r.WillPayload()) != "OFF" || r.WillQos() != 1 || !r.WillRetained() {
		t.Fatalf("LWT misconfigured: enabled=%v topic=%s payload=%s qos=%d retained=%v",
			r.WillEnabled(), r.WillTopic(), r.WillPayload(), r.WillQos(), r.WillRetained())
	}
	if !r.CleanSession() || !r.AutoReconnect() || r.ConnectRetry() {
		t.Fatalf("session flags: clean=%v autoreconnect=%v connectRetry=%v", r.CleanSession(), r.AutoReconnect(), r.ConnectRetry())
	}
	if r.ClientID() != "ha-power-agent-test_pc" || r.Username() != "ha_agent" || r.Password() != "pw" {
		t.Fatalf("identity: client=%s user=%s", r.ClientID(), r.Username())
	}
}
