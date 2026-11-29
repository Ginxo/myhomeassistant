package config

import (
	"log/slog"
	"strings"
	"testing"
	"time"
)

// valid returns a complete env (all required variables) with overrides applied.
func valid(over map[string]string) func(string) string {
	m := map[string]string{
		EnvBrokerURL: "tcp://broker.example:1883", EnvUsername: "test_user", EnvPassword: "pw",
		EnvNodeID: "test_pc", EnvTopicPrefix: "test-prefix",
		EnvDeviceName: "Test PC", EnvSuggestedArea: "Test Area",
	}
	for k, v := range over {
		m[k] = v
	}
	return func(k string) string { return m[k] }
}

func TestRequiredValuesAndOptionalDefaults(t *testing.T) {
	cfg, err := Load(valid(nil))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.BrokerURL != "tcp://broker.example:1883" || cfg.Username != "test_user" || cfg.NodeID != "test_pc" ||
		cfg.TopicPrefix != "test-prefix" || cfg.DeviceName != "Test PC" || cfg.SuggestedArea != "Test Area" ||
		cfg.DiscoveryPrefix != "homeassistant" || cfg.ClientID != "ha-power-agent-test_pc" ||
		cfg.KeepAlive != 30*time.Second || cfg.DryRun || cfg.LogLevel != slog.LevelInfo {
		t.Fatalf("unexpected config: %+v", cfg)
	}
}

func TestMissingRequiredFails(t *testing.T) {
	_, err := Load(func(string) string { return "" })
	if err == nil {
		t.Fatal("expected error with an empty environment")
	}
	for _, key := range Required {
		if !strings.Contains(err.Error(), key) {
			t.Errorf("error must name %s: %v", key, err)
		}
	}
	for _, key := range Required {
		t.Run(key, func(t *testing.T) {
			if _, err := Load(valid(map[string]string{key: "  "})); err == nil || !strings.Contains(err.Error(), key) {
				t.Fatalf("blank %s must fail naming it, err = %v", key, err)
			}
		})
	}
}

func TestOldVariableNamesAreIgnored(t *testing.T) {
	old := map[string]string{
		"MQTT_BROKER_URL": "tcp://x:1883", "MQTT_USERNAME": "u", "MQTT_PASSWORD": "pw",
		"HA_NODE_ID": "n", "HA_TOPIC_PREFIX": "p", "HA_DEVICE_NAME": "d", "HA_SUGGESTED_AREA": "a",
	}
	if _, err := Load(func(k string) string { return old[k] }); err == nil {
		t.Fatal("old variable names must not satisfy the required set")
	}
}

func TestOverridesAndPasswordPreserved(t *testing.T) {
	cfg, err := Load(valid(map[string]string{
		EnvBrokerURL: "mqtt://broker.lan:1884", EnvPassword: " s3cr et ",
		EnvTopicPrefix: "/pc/", EnvDryRun: "true", EnvLogLevel: "debug", EnvKeepAlive: "15",
	}))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.Password != " s3cr et " {
		t.Errorf("password must be kept verbatim, got %q", cfg.Password)
	}
	if cfg.TopicPrefix != "pc" || !cfg.DryRun || cfg.LogLevel != slog.LevelDebug || cfg.KeepAlive != 15*time.Second {
		t.Errorf("unexpected: %+v", cfg)
	}
}

func TestValidationErrors(t *testing.T) {
	cases := map[string]map[string]string{
		"bad node id":       {EnvNodeID: "work station"},
		"wildcard prefix":   {EnvTopicPrefix: "pc/#"},
		"slash-only prefix": {EnvTopicPrefix: "/"},
		"bad scheme":        {EnvBrokerURL: "http://x:1883"},
		"creds in url":      {EnvBrokerURL: "tcp://u:p@x:1883"},
		"bad bool":          {EnvDryRun: "maybe"},
		"bad level":         {EnvLogLevel: "verbose"},
		"keepalive too low": {EnvKeepAlive: "1"},
	}
	for name, m := range cases {
		t.Run(name, func(t *testing.T) {
			if _, err := Load(valid(m)); err == nil {
				t.Fatalf("expected error for %v", m)
			}
		})
	}
}

func TestErrorDoesNotLeakPassword(t *testing.T) {
	_, err := Load(valid(map[string]string{EnvPassword: "topsecret", EnvNodeID: "bad id"}))
	if err == nil || strings.Contains(err.Error(), "topsecret") {
		t.Fatalf("err = %v", err)
	}
}
